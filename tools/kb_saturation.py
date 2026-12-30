#!/usr/bin/env python3
"""Per-wave saturation indicators of survey/kaggle_kb: how much each batch of competitions still adds.

Design doc: docs/kaggle_kb_saturation.md (what each indicator means, its biases, and the measured series)
Related: tools/kaggle_kb.py (loads and validates the records; this module reads the knowledge base through it),
    tests/test_kb_saturation.py (behavior tests), docs/kaggle_kb.md (the knowledge base itself)
Standard library only, like tools/kaggle_kb.py.

A wave is the set of competition records that one commit added. Waves are ordered as they entered.
The indicators are retrospective: they use the patterns as they are now and ask in which wave each one
first had two competitions behind it. Usage: python3 tools/kb_saturation.py [--root DIR]
"""

from __future__ import annotations

import argparse
import math
import statistics
import subprocess
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kaggle_kb  # noqa: E402

# Words that carry no idea. Ranks and teams are in nearly every insight.
STOPWORDS = frozenset(
    "the a an of to in and or for with on at by from as is are was were be it its this that than then not no only also "
    "each which who their they them one two three more most less very into over under between against per about after "
    "before when where while did do does had has have rank team winner".split()
)
CHECKED = ("supported", "partial")  # the verdicts that allow a pattern to cite an insight


@dataclass(frozen=True)
class Insight:
    slug: str
    checked: bool
    text: str  # title and transfer: the part of an insight that states the idea


@dataclass(frozen=True)
class View:
    """What the indicators need from the knowledge base, as plain data.

    `waves` holds the slugs of each wave in the order the waves entered. `patterns` maps a pattern id to the insight
    ids it cites. `stacks` maps a slug to the stack tokens of its solutions.
    """

    waves: list[list[str]]
    insights: dict[str, Insight]
    patterns: dict[str, list[str]]
    stacks: dict[str, set[str]]


@dataclass(frozen=True)
class Row:
    """The indicators of one wave. Counts only; render() derives the shares and the running totals."""

    wave: int
    competitions: int
    insights: int
    checked: int
    cited: int  # insights of this wave that some pattern cites, checked or not
    new_rules: int  # patterns whose second competition entered in this wave
    under_earlier_rule: int  # checked insights cited by a pattern that had two competitions before this wave
    under_new_rule: (
        int  # checked insights cited only by patterns that got their second competition in this wave or later
    )
    unplaced: int  # checked insights that no pattern cites
    nearest_similarity: (
        float | None
    )  # median similarity of this wave's insights to the nearest insight of an earlier wave
    stack_tokens: int
    new_stack_tokens: int  # stack tokens that no earlier wave used


def rule_waves(view: View) -> dict[str, int | None]:
    """The wave in which each pattern first had two competitions among its citations, or None if it never had."""
    wave_of = {slug: number for number, slugs in enumerate(view.waves) for slug in slugs}
    result = {}
    for pattern_id, cited in view.patterns.items():
        slugs = {view.insights[insight_id].slug for insight_id in cited if insight_id in view.insights}
        entered = sorted(wave_of[slug] for slug in slugs if slug in wave_of)
        result[pattern_id] = entered[1] if len(entered) >= 2 else None
    return result


def vectors(texts: dict[str, str]) -> dict[str, dict[str, float]]:
    """Unit TF-IDF vectors over stemmed words, with a smoothed inverse document frequency."""
    counts = {
        key: Counter(
            token
            for token in kaggle_kb.tokenize(text)
            if len(token) > 1 and not token.isdigit() and token not in STOPWORDS
        )
        for key, text in texts.items()
    }
    documents = Counter(token for count in counts.values() for token in count)
    result = {}
    for key, count in counts.items():
        weights = {
            token: (1 + math.log(times)) * (math.log((1 + len(counts)) / (1 + documents[token])) + 1)
            for token, times in count.items()
        }
        length = math.sqrt(sum(weight * weight for weight in weights.values())) or 1.0
        result[key] = {token: weight / length for token, weight in weights.items()}
    return result


def nearest_earlier(view: View) -> dict[str, float]:
    """For each insight after the first wave, the cosine similarity to the most similar insight of an earlier wave."""
    wave_of = {slug: number for number, slugs in enumerate(view.waves) for slug in slugs}
    by_wave: dict[int, list[str]] = defaultdict(list)
    for insight_id, insight in view.insights.items():
        if insight.slug in wave_of:
            by_wave[wave_of[insight.slug]].append(insight_id)
    vector = vectors({insight_id: view.insights[insight_id].text for ids in by_wave.values() for insight_id in ids})
    postings: dict[str, list[tuple[str, float]]] = defaultdict(
        list
    )  # token -> the insights of earlier waves that hold it
    result = {}
    for number in range(len(view.waves)):
        if number > 0:
            for insight_id in by_wave[number]:
                scores: dict[str, float] = defaultdict(float)
                for token, weight in vector[insight_id].items():
                    for other, other_weight in postings[token]:
                        scores[other] += weight * other_weight
                result[insight_id] = max(scores.values(), default=0.0)
        for insight_id in by_wave[number]:
            for token, weight in vector[insight_id].items():
                postings[token].append((insight_id, weight))
    return result


def indicators(view: View) -> list[Row]:
    rule_wave = rule_waves(view)
    cited_by: dict[str, list[str]] = defaultdict(list)
    for pattern_id, cited in view.patterns.items():
        for insight_id in cited:
            cited_by[insight_id].append(pattern_id)
    nearest = nearest_earlier(view)
    seen_tokens: set[str] = set()
    rows = []
    for number, slugs in enumerate(view.waves):
        in_wave = set(slugs)
        ids = [insight_id for insight_id, insight in view.insights.items() if insight.slug in in_wave]
        checked = [insight_id for insight_id in ids if view.insights[insight_id].checked]
        earlier = sum(
            1
            for insight_id in checked
            if any(rule_wave[p] is not None and rule_wave[p] < number for p in cited_by[insight_id])
        )
        placed = sum(1 for insight_id in checked if cited_by[insight_id])
        tokens = set().union(*(view.stacks.get(slug, set()) for slug in slugs))
        similarities = [nearest[insight_id] for insight_id in ids if insight_id in nearest]
        rows.append(
            Row(
                wave=number,
                competitions=len(slugs),
                insights=len(ids),
                checked=len(checked),
                cited=sum(1 for insight_id in ids if cited_by[insight_id]),
                new_rules=sum(1 for wave in rule_wave.values() if wave == number),
                under_earlier_rule=earlier,
                under_new_rule=placed - earlier,
                unplaced=len(checked) - placed,
                nearest_similarity=statistics.median(similarities) if similarities else None,
                stack_tokens=len(tokens),
                new_stack_tokens=len(tokens - seen_tokens),
            )
        )
        seen_tokens |= tokens
    return rows


def fit_power_law(points: list[tuple[float, float]]) -> tuple[float, float]:
    """Least squares of log y on log x. Returns (scale, exponent) of y = scale * x ** exponent."""
    usable = [(math.log(x), math.log(y)) for x, y in points if x > 0 and y > 0]
    if len({x for x, _ in usable}) < 2:
        raise ValueError("a power law needs two points with different positive x and positive y")
    mean_x, mean_y = statistics.fmean(x for x, _ in usable), statistics.fmean(y for _, y in usable)
    exponent = sum((x - mean_x) * (y - mean_y) for x, y in usable) / sum((x - mean_x) ** 2 for x, _ in usable)
    return math.exp(mean_y - exponent * mean_x), exponent


def forecast(points: list[tuple[float, float]], more: int) -> float:
    """How much y grows over `more` further x after the last point, if the fitted power law holds."""
    scale, exponent = fit_power_law(points)
    last = max(x for x, _ in points)
    return scale * (last + more) ** exponent - scale * last**exponent


def waves_from_git(root: Path) -> tuple[list[list[str]], list[str]]:
    """The waves, read from the commits that added each record file, and the slugs of records that no commit holds."""
    out = subprocess.run(
        ["git", "log", "--diff-filter=A", "--format=commit %H", "--name-only", "--reverse", "--", "competitions"],
        cwd=root,
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    wave_of_commit: dict[str, list[str]] = {}
    seen: set[str] = set()
    commit = ""
    for line in out.splitlines():
        if line.startswith("commit "):
            commit = line.split()[1]
        elif line.endswith(".json"):
            slug = Path(line).stem
            if slug not in seen and (root / "competitions" / f"{slug}.json").is_file():
                seen.add(slug)
                wave_of_commit.setdefault(commit, []).append(slug)
    uncommitted = sorted(path.stem for path in (root / "competitions").glob("*.json") if path.stem not in seen)
    return [sorted(slugs) for slugs in wave_of_commit.values()], uncommitted


def view_of(kb: kaggle_kb.Kb, waves: list[list[str]]) -> View:
    committed = {slug for slugs in waves for slug in slugs}
    records = {slug: rec for slug, rec in kb.competitions.items() if slug in committed}
    return View(
        waves=[[slug for slug in slugs if slug in records] for slugs in waves],
        insights={
            insight["id"]: Insight(
                slug=slug,
                checked=kb.verdict(insight["id"]) in CHECKED,
                text=f"{insight['title']} {insight.get('transfer') or ''}",
            )
            for slug, rec in records.items()
            for insight in rec["insights"]
        },
        patterns={pattern_id: list(pattern["supporting_insights"]) for pattern_id, pattern in kb.patterns.items()},
        stacks={
            slug: {token for solution in rec["solutions"] for token in solution.get("stack", [])}
            for slug, rec in records.items()
        },
    )


COLUMNS = (
    "wave",
    "competitions",
    "cum_competitions",
    "insights",
    "checked",
    "new_rules",
    "cum_rules",
    "rules_per_competition",
    "under_earlier_rule",
    "under_new_rule",
    "unplaced",
    "share_under_earlier_rule",
    "nearest_similarity",
    "stack_tokens",
    "new_stack_tokens",
)


def placed_waves(rows: list[Row]) -> int:
    """How many leading waves a pattern pass has seen: up to the last wave with an insight that a pattern cites.

    The waves after it have records but no pattern has been offered their insights, so they have no rule count yet.
    """
    seen = [row.wave for row in rows if row.cited > 0]
    return seen[-1] + 1 if seen else 0


def render(rows: list[Row]) -> str:
    lines = ["\t".join(COLUMNS)]
    competitions = rules = 0
    placed = placed_waves(rows)
    for row in rows:
        competitions += row.competitions
        rules += row.new_rules
        known = row.wave < placed
        cells = {
            **{name: getattr(row, name) for name in COLUMNS if hasattr(row, name)},
            "cum_competitions": competitions,
            "cum_rules": rules if known else "",
            "new_rules": row.new_rules if known else "",
            "rules_per_competition": f"{row.new_rules / row.competitions:.2f}" if known and row.competitions else "",
            "share_under_earlier_rule": f"{row.under_earlier_rule / row.checked:.3f}" if known and row.checked else "",
            "nearest_similarity": "" if row.nearest_similarity is None else f"{row.nearest_similarity:.3f}",
        }
        lines.append("\t".join(str(cells[name]) for name in COLUMNS))
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--root", type=Path, default=kaggle_kb.DEFAULT_ROOT, help="the knowledge base directory")
    args = parser.parse_args(argv)
    if not (args.root / "taxonomy.json").is_file():
        print(f"{args.root}/taxonomy.json not found. Pass the knowledge base directory with --root.", file=sys.stderr)
        return 2
    vocab, taxonomy_errors = kaggle_kb.read_taxonomy(args.root)
    if taxonomy_errors:
        print("\n".join(f"{args.root}/taxonomy.json: {message}" for message in taxonomy_errors), file=sys.stderr)
        return 2
    try:
        waves, uncommitted = waves_from_git(args.root)
    except (OSError, subprocess.CalledProcessError) as error:
        print(f"--root: cannot read the git history of {args.root}: {error}", file=sys.stderr)
        return 2
    if uncommitted:
        print(
            f"{len(uncommitted)} records are in no commit and are left out: {', '.join(uncommitted)}",
            file=sys.stderr,
        )
    kb = kaggle_kb.load(args.root, vocab)
    if kb.errors:
        files = len(kb.invalid_files())
        print(
            f"warning: skipped all or part of {files} invalid files. Run: python3 tools/kaggle_kb.py validate",
            file=sys.stderr,
        )
    rows = indicators(view_of(kb, waves))
    print(render(rows))
    points, total = [], [0, 0]
    for row in rows[: placed_waves(rows)]:
        total = [total[0] + row.competitions, total[1] + row.new_rules]
        points.append((total[0], total[1]))
    try:
        scale, exponent = fit_power_law(points)
    except ValueError:
        return 0
    print(
        f"# power law through the running totals: rules = {scale:.2f} * competitions ** {exponent:.3f}; "
        f"if it holds, the next 24 competitions bring {forecast(points, 24):.1f} new rules"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
