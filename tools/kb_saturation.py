#!/usr/bin/env python3
"""Per-wave saturation indicators of survey/kaggle_kb: how much each batch of competitions still adds.

Design doc: docs/kaggle_kb_saturation.md (what each indicator means, its biases, and the measured series)
Related: tools/kaggle_kb.py (loads and validates the records; this module reads the knowledge base through it),
    survey/kaggle_kb/waves.json (which competitions entered in which wave, whether the pattern update for the wave
    was accepted, and which patterns that update created; kept by hand, see the design doc),
    tests/test_kb_saturation.py (behavior tests), docs/kaggle_kb.md (the knowledge base itself)
Standard library only, like tools/kaggle_kb.py.

Two counts of new rules per wave. `new_rules` is retrospective: it takes the patterns as they are now and asks in which
wave each one first had two competitions behind it. `created_rules` is what happened: the patterns that the update for
that wave created and that still exist. Usage: python3 tools/kb_saturation.py [--root DIR]
"""

from __future__ import annotations

import argparse
import json
import math
import statistics
import subprocess
import sys
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kaggle_kb  # noqa: E402

CHECKED = ("supported", "partial")  # the verdicts that allow a pattern to cite an insight
MEASURED = ("competitions", "patterns", "verification", "waves.json")  # what the table is computed from


@dataclass(frozen=True)
class Wave:
    """One batch of competitions, as waves.json records it.

    `patterns_updated` says that a pattern update which was offered this wave's insights has been accepted.
    Until then the wave has no rule count. `created_patterns` holds the ids of the patterns that update created.
    """

    competitions: list[str]
    patterns_updated: bool
    created_patterns: list[str]


@dataclass(frozen=True)
class Insight:
    slug: str
    checked: bool


@dataclass(frozen=True)
class View:
    """What the indicators need from the knowledge base, as plain data.

    `patterns` maps a pattern id to the insight ids it cites. `stacks` maps a slug to the stack tokens of its solutions.
    """

    waves: list[Wave]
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
    patterns_updated: bool
    new_rules: int  # patterns whose second competition entered in this wave
    created_rules: int  # patterns that the update for this wave created and that still exist
    under_earlier_rule: int  # checked insights under a pattern that had two competitions before this wave
    under_new_rule: int  # checked insights under patterns that got their second competition in this wave or later
    unplaced: int  # checked insights under no pattern that has two competitions
    stack_tokens: int
    new_stack_tokens: int  # stack tokens that no earlier wave used


def rule_waves(view: View) -> dict[str, int | None]:
    """The wave in which each pattern first had two competitions among its checked citations, or None if it never had."""
    wave_of = {slug: number for number, wave in enumerate(view.waves) for slug in wave.competitions}
    result = {}
    for pattern_id, cited in view.patterns.items():
        slugs = {
            view.insights[insight_id].slug
            for insight_id in cited
            if insight_id in view.insights and view.insights[insight_id].checked
        }
        entered = sorted(wave_of[slug] for slug in slugs if slug in wave_of)
        result[pattern_id] = entered[1] if len(entered) >= 2 else None
    return result


def indicators(view: View) -> list[Row]:
    rule_wave = rule_waves(view)
    cited_by: dict[str, list[str]] = defaultdict(list)
    for pattern_id, cited in view.patterns.items():
        if rule_wave[pattern_id] is not None:
            for insight_id in cited:
                cited_by[insight_id].append(pattern_id)
    seen_tokens: set[str] = set()
    rows = []
    for number, wave in enumerate(view.waves):
        in_wave = set(wave.competitions)
        ids = [insight_id for insight_id, insight in view.insights.items() if insight.slug in in_wave]
        checked = [insight_id for insight_id in ids if view.insights[insight_id].checked]
        ruled = sum(1 for insight_id in checked if cited_by[insight_id])
        earlier = sum(1 for insight_id in checked if any(rule_wave[p] < number for p in cited_by[insight_id]))
        tokens = set().union(*(view.stacks.get(slug, set()) for slug in wave.competitions))
        rows.append(
            Row(
                wave=number,
                competitions=len(wave.competitions),
                insights=len(ids),
                checked=len(checked),
                patterns_updated=wave.patterns_updated,
                new_rules=sum(1 for entered in rule_wave.values() if entered == number),
                created_rules=sum(1 for pattern_id in set(wave.created_patterns) if pattern_id in view.patterns),
                under_earlier_rule=earlier,
                under_new_rule=ruled - earlier,
                unplaced=len(checked) - ruled,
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


def read_waves(root: Path) -> tuple[list[Wave], list[str]]:
    """The waves of waves.json and what is wrong with the file. A competition belongs to one wave."""
    path = root / "waves.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        return [], [f"{path}: {error}"]
    entries = data.get("waves") if isinstance(data, dict) else None
    if not isinstance(entries, list):
        return [], [f'{path}: expected an object with a "waves" list']
    waves, errors, seen = [], [], set()
    for number, entry in enumerate(entries):
        where = f"{path}: waves[{number}]"
        names = entry.get("competitions") if isinstance(entry, dict) else None
        created = entry.get("created_patterns") if isinstance(entry, dict) else None
        if not (isinstance(names, list) and names and all(isinstance(name, str) for name in names)):
            errors.append(f"{where}.competitions: expected a list of slugs that is not empty")
            continue
        if not isinstance(entry.get("patterns_updated"), bool):
            errors.append(f"{where}.patterns_updated: expected true or false")
            continue
        if not (isinstance(created, list) and all(isinstance(name, str) for name in created)):
            errors.append(f"{where}.created_patterns: expected a list of pattern ids")
            continue
        repeated = sorted(seen.intersection(names) | {name for name in names if names.count(name) > 1})
        if repeated:
            errors.append(f"{where}.competitions: listed more than once: {', '.join(repeated)}")
        seen.update(names)
        waves.append(Wave(competitions=names, patterns_updated=entry["patterns_updated"], created_patterns=created))
    return waves, errors


def uncommitted(root: Path) -> list[str] | None:
    """The files behind the table that differ from the last commit, or None when git cannot tell."""
    try:
        out = subprocess.run(
            ["git", "status", "--porcelain", "--untracked-files=all", "--", *MEASURED],
            cwd=root,
            capture_output=True,
            text=True,
            check=True,
        ).stdout
    except (OSError, subprocess.CalledProcessError):
        return None
    return [line[3:] for line in out.splitlines() if line.strip()]


def view_of(kb: kaggle_kb.Kb, waves: list[Wave]) -> View:
    return View(
        waves=waves,
        insights={
            insight["id"]: Insight(slug=slug, checked=kb.verdict(insight["id"]) in CHECKED)
            for slug, rec in kb.competitions.items()
            for insight in rec["insights"]
        },
        patterns={pattern_id: list(pattern["supporting_insights"]) for pattern_id, pattern in kb.patterns.items()},
        stacks={
            slug: {token for solution in rec["solutions"] for token in solution.get("stack", [])}
            for slug, rec in kb.competitions.items()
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
    "created_rules",
    "created_per_competition",
    "under_earlier_rule",
    "under_new_rule",
    "unplaced",
    "share_under_earlier_rule",
    "stack_tokens",
    "new_stack_tokens",
)
NEEDS_AN_UPDATE = COLUMNS[5:14]  # blank for a wave whose insights no accepted pattern update has seen


def render(rows: list[Row]) -> str:
    lines = ["\t".join(COLUMNS)]
    competitions = rules = 0
    for row in rows:
        competitions += row.competitions
        rules += row.new_rules
        cells = {
            **{name: getattr(row, name) for name in COLUMNS if hasattr(row, name)},
            "cum_competitions": competitions,
            "cum_rules": rules,
            "rules_per_competition": f"{row.new_rules / row.competitions:.2f}",
            "created_per_competition": f"{row.created_rules / row.competitions:.2f}",
            "share_under_earlier_rule": f"{row.under_earlier_rule / row.checked:.3f}" if row.checked else "",
        }
        if not row.patterns_updated:
            cells.update(dict.fromkeys(NEEDS_AN_UPDATE, ""))
        lines.append("\t".join(str(cells[name]) for name in COLUMNS))
    return "\n".join(lines)


def running_totals(rows: list[Row]) -> list[tuple[int, int]]:
    """(competitions, rules) after each wave, up to the last wave before one without an accepted pattern update."""
    points, competitions, rules = [], 0, 0
    for row in rows:
        if not row.patterns_updated:
            break
        competitions, rules = competitions + row.competitions, rules + row.new_rules
        points.append((competitions, rules))
    return points


def problems(root: Path, kb: kaggle_kb.Kb, waves: list[Wave], wave_errors: list[str]) -> list[str]:
    """Why the table would not describe the committed knowledge base. Empty when it would."""
    found = list(wave_errors)
    found += [f"{path}: {message}" for path, message in kb.errors]
    assigned = {slug for wave in waves for slug in wave.competitions}
    if not wave_errors:
        found += [f"waves.json: no wave lists the record {slug}" for slug in sorted(set(kb.recorded) - assigned)]
        found += [f"waves.json: {slug} has no valid record" for slug in sorted(assigned - set(kb.competitions))]
    found += [f"not committed: {name}" for name in uncommitted(root) or []]
    return found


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
    waves, wave_errors = read_waves(args.root)
    kb = kaggle_kb.load(args.root, vocab)
    found = problems(args.root, kb, waves, wave_errors)
    if found:
        print("\n".join(found), file=sys.stderr)
        print(
            "No table: it would not describe a committed knowledge base. Fix the lines above, "
            "or run this on a clean checkout of the commit to measure.",
            file=sys.stderr,
        )
        return 1
    if uncommitted(args.root) is None:
        print("note: git could not say whether the files are committed, so that was not checked", file=sys.stderr)
    rows = indicators(view_of(kb, waves))
    print(render(rows))
    points = running_totals(rows)
    try:
        scale, exponent = fit_power_law(points)
    except ValueError:
        return 0
    print(
        f"# power law through the running totals of {len(points)} waves: "
        f"rules = {scale:.2f} * competitions ** {exponent:.3f}; "
        f"if it holds, the next 24 competitions bring {forecast(points, 24):.1f} new rules"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
