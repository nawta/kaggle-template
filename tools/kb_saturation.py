#!/usr/bin/env python3
"""Per-wave saturation indicators of survey/kaggle_kb: how much each batch of competitions still adds.

Design doc: docs/kaggle_kb_saturation.md (what each indicator means, its biases, and the measured series)
Related: tools/kaggle_kb.py (loads and validates the records; this module reads the knowledge base through it),
    survey/kaggle_kb/waves.json (the waves, the accepted pattern updates and the patterns each one created;
    kept by hand, see the design doc), tests/test_kb_saturation.py (behavior tests),
    docs/kaggle_kb.md (the knowledge base itself)
Standard library only, like tools/kaggle_kb.py.

Two counts of new rules. `new_rules` is retrospective: it takes the patterns as they are now and asks in which wave
each one first had two competitions behind it. `created_rules` is what happened: the patterns that one accepted
pattern update created and that still exist. An update that offers no wave for the first time (a second pass over
insights of waves that earlier updates covered) belongs to no row, so a note under the table gives its count.
The table describes one commit, so the command prints none when the files it reads differ from the commit.
Usage: python3 tools/kb_saturation.py [--root DIR]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import statistics
import subprocess
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kaggle_kb  # noqa: E402

CHECKED = ("supported", "partial")  # the verdicts that allow a pattern to cite an insight
MEASURED = (
    "competitions",
    "patterns",
    "verification",
    "taxonomy.json",
    "waves.json",
)  # what the table is computed from


@dataclass(frozen=True)
class Update:
    """One accepted pattern update: the waves whose insights it was offered first, and the ids of the patterns it created.

    `waves` is empty for a second pass: an update that was offered only insights of waves that earlier updates covered.
    waves.json marks such an entry with `"second_pass": true`, and read_waves() refuses one that comes before any wave.
    """

    waves: list[int]
    created_patterns: list[str]

    def surviving(self, patterns: dict[str, list[str]]) -> int:
        """How many of the patterns that this update created still exist."""
        return len(set(self.created_patterns) & set(patterns))


@dataclass(frozen=True)
class Waves:
    """waves.json. A wave is a list of slugs; its number is its place in `competitions`.

    A wave counts as updated once an update lists it. `seed_patterns` are patterns written outside any update.
    `updates` are in the order in which they were accepted: the number of an update is its place, and the note of a
    second pass names the waves of the updates that come after it.
    """

    competitions: list[list[str]]
    updates: list[Update]
    seed_patterns: list[str]
    pending_patterns: list[str]  # created by an update that is committed and not accepted yet: no table until it is


@dataclass(frozen=True)
class Insight:
    slug: str
    checked: bool


@dataclass(frozen=True)
class View:
    """What the indicators need from the knowledge base, as plain data.

    `patterns` maps a pattern id to the insight ids it cites. `stacks` maps a slug to the stack tokens of its solutions.
    """

    waves: Waves
    insights: dict[str, Insight]
    patterns: dict[str, list[str]]
    stacks: dict[str, set[str]]


@dataclass(frozen=True)
class Row:
    """The indicators of one wave. Counts only; render() derives the shares and the running totals.

    `update` is the number of the update that covers the wave, or None while no accepted update does.
    `created_rules` is set on the last wave of an update and belongs to all `update_competitions` of that update.
    Rates divide by competitions with a checked insight: a competition whose check was stopped cannot add a rule.
    """

    wave: int
    competitions: int
    checked_competitions: int  # competitions with a checked insight: the ones that can add to a rule
    insights: int
    checked: int
    update: int | None
    new_rules: int  # patterns whose second competition entered in this wave
    created_rules: int | None  # patterns that the update created and that still exist
    update_competitions: int  # competitions with a checked insight in all waves of that update
    under_earlier_rule: int  # checked insights under a pattern that had two competitions before this wave
    under_new_rule: int  # checked insights under patterns that got their second competition in this wave or later
    unplaced: int  # checked insights under no pattern that has two competitions
    stack_tokens: int
    new_stack_tokens: int  # stack tokens that no earlier wave used


def rule_waves(view: View) -> dict[str, int | None]:
    """The wave in which each pattern first had two competitions among its checked citations, or None if it never had."""
    wave_of = {slug: number for number, slugs in enumerate(view.waves.competitions) for slug in slugs}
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
    update_of = {wave: number for number, update in enumerate(view.waves.updates) for wave in update.waves}
    seen_tokens: set[str] = set()
    with_a_check = {insight.slug for insight in view.insights.values() if insight.checked}
    rows = []
    for number, slugs in enumerate(view.waves.competitions):
        in_wave = set(slugs)
        ids = [insight_id for insight_id, insight in view.insights.items() if insight.slug in in_wave]
        checked = [insight_id for insight_id in ids if view.insights[insight_id].checked]
        ruled = sum(1 for insight_id in checked if cited_by[insight_id])
        earlier = sum(1 for insight_id in checked if any(rule_wave[p] < number for p in cited_by[insight_id]))
        tokens = set().union(*(view.stacks.get(slug, set()) for slug in slugs))
        update = view.waves.updates[update_of[number]] if number in update_of else None
        closes_update = update is not None and number == max(update.waves)
        rows.append(
            Row(
                wave=number,
                competitions=len(slugs),
                checked_competitions=len(with_a_check & in_wave),
                insights=len(ids),
                checked=len(checked),
                update=update_of.get(number),
                new_rules=sum(1 for entered in rule_wave.values() if entered == number),
                created_rules=update.surviving(view.patterns) if closes_update else None,
                update_competitions=(
                    len(with_a_check & {slug for wave in update.waves for slug in view.waves.competitions[wave]})
                    if update
                    else 0
                ),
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


def strings(value: object) -> bool:
    return isinstance(value, list) and all(isinstance(item, str) for item in value)


def read_waves(root: Path) -> tuple[Waves, list[str]]:
    """waves.json and what is wrong with it. A competition is in one wave, a wave in one update, a pattern listed once."""
    path = root / "waves.json"
    empty = Waves(competitions=[], updates=[], seed_patterns=[], pending_patterns=[])
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        return empty, [f"{path}: {error}"]
    if not (isinstance(data, dict) and isinstance(data.get("waves"), list) and data["waves"]):
        return empty, [f'{path}: expected an object with a "waves" list that is not empty']
    errors = []
    competitions = [entry.get("competitions") if isinstance(entry, dict) else None for entry in data["waves"]]
    for number, slugs in enumerate(competitions):
        if not (strings(slugs) and slugs):
            errors.append(f"{path}: waves[{number}].competitions: expected a list of slugs that is not empty")
    if not strings(data.get("seed_patterns")):
        errors.append(f"{path}: seed_patterns: expected a list of pattern ids")
    if not strings(data.get("pending_patterns", [])):
        errors.append(f"{path}: pending_patterns: expected a list of pattern ids")
    updates = []
    for number, entry in enumerate(data.get("updates") if isinstance(data.get("updates"), list) else [None]):
        waves = entry.get("waves") if isinstance(entry, dict) else None
        if not (isinstance(waves, list) and all(type(wave) is int and 0 <= wave < len(competitions) for wave in waves)):
            errors.append(f"{path}: updates[{number}].waves: expected a list of wave numbers below {len(competitions)}")
        elif not strings(entry.get("created_patterns")):
            errors.append(f"{path}: updates[{number}].created_patterns: expected a list of pattern ids")
        # A second pass says so in the file: an empty list alone could be a wave number that was left out.
        elif not waves and entry.get("second_pass") is not True:
            errors.append(f'{path}: updates[{number}]: an update without waves needs "second_pass": true')
        elif waves and entry.get("second_pass", False) is not False:
            errors.append(f'{path}: updates[{number}]: "second_pass" is true only for an update without waves')
        elif not waves and not any(update.waves for update in updates):
            errors.append(f"{path}: updates[{number}]: a second pass needs an earlier update that covers a wave")
        else:
            updates.append(Update(waves=waves, created_patterns=entry["created_patterns"]))
    if errors:
        return empty, errors
    waves = Waves(
        competitions=competitions,
        updates=updates,
        seed_patterns=data["seed_patterns"],
        pending_patterns=data.get("pending_patterns", []),
    )
    for what, names in (
        ("competition", [slug for slugs in competitions for slug in slugs]),
        ("wave in updates", [str(wave) for update in updates for wave in update.waves]),
        (
            "pattern",
            waves.seed_patterns
            + waves.pending_patterns
            + [name for update in updates for name in update.created_patterns],
        ),
    ):
        repeated = sorted(name for name, times in Counter(names).items() if times > 1)
        if repeated:
            errors.append(f"{path}: {what} listed more than once: {', '.join(repeated)}")
    return waves, errors


def git(root: Path, *args: str) -> tuple[str | None, str]:
    """The output of a git command, or None and why it failed."""
    try:
        return subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, check=True).stdout, ""
    except subprocess.CalledProcessError as error:
        return None, error.stderr.strip() or f"git {args[0]} exited with {error.returncode}"
    except OSError as error:
        return None, str(error)


def committed_state(root: Path) -> tuple[str, list[str]]:
    """The commit of the working tree, and why the files behind the table are not exactly that commit."""
    (commit, why), (status, _), (tracked, _) = (
        git(root, "rev-parse", "HEAD"),
        git(root, "status", "--porcelain", "--untracked-files=all", "--", *MEASURED),
        git(root, "ls-files", "-z", "--", *MEASURED),  # paths relative to root, not quoted
    )
    if commit is None or status is None or tracked is None:
        return "", [f"git could not name the commit of {root}, so the table would belong to no commit ({why})"]
    found = [f"not committed: {line[3:]}" for line in status.splitlines() if line.strip()]
    known = {(root / name).resolve() for name in tracked.split("\0") if name}
    on_disk = [root / name for name in MEASURED if (root / name).is_file()]
    on_disk += [path for name in MEASURED if (root / name).is_dir() for path in (root / name).glob("*.json")]
    found += [f"not tracked by git: {path}" for path in sorted(on_disk) if path.resolve() not in known]
    # A sparse checkout or a skip-worktree flag leaves a tracked file out of the tree without git status saying so.
    found += [f"in the commit and not on disk: {path}" for path in sorted(known - {path.resolve() for path in on_disk})]
    return commit.strip(), found


def blob_id(path: Path) -> str:
    """The id git gives the content of a file, so that a saved table says which code counted it."""
    content = path.read_bytes()
    return hashlib.sha1(b"blob %d\0" % len(content) + content).hexdigest()[:12]  # noqa: S324


def view_of(kb: kaggle_kb.Kb, waves: Waves) -> View:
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
    "checked_competitions",
    "cum_competitions",
    "insights",
    "checked",
    "update",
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
# Blank until an accepted pattern update covers the wave. The totals stay blank from the first such wave on.
NEEDS_AN_UPDATE = (
    "update",
    "new_rules",
    "cum_rules",
    "rules_per_competition",
    "created_rules",
    "created_per_competition",
    "under_earlier_rule",
    "under_new_rule",
    "unplaced",
    "share_under_earlier_rule",
)


def updated_prefix(rows: list[Row]) -> int:
    """How many waves from the start are covered by accepted updates, without a gap."""
    return next((row.wave for row in rows if row.update is None), len(rows))


def ratio(count: int, competitions: int) -> str:
    return f"{count / competitions:.2f}" if competitions else ""


def render(rows: list[Row]) -> str:
    lines = ["\t".join(COLUMNS)]
    competitions = rules = 0
    prefix = updated_prefix(rows)
    for row in rows:
        competitions += row.competitions
        rules += row.new_rules
        created = row.created_rules is not None
        cells = {
            **{name: getattr(row, name) for name in COLUMNS if hasattr(row, name)},
            "cum_competitions": competitions,
            "cum_rules": rules if row.wave < prefix else "",
            "rules_per_competition": ratio(row.new_rules, row.checked_competitions),
            "created_rules": row.created_rules if created else "",
            "created_per_competition": ratio(row.created_rules, row.update_competitions) if created else "",
            "share_under_earlier_rule": f"{row.under_earlier_rule / row.checked:.3f}" if row.checked else "",
        }
        if row.update is None:
            cells.update(dict.fromkeys(NEEDS_AN_UPDATE, ""))
        lines.append("\t".join(str(cells[name]) for name in COLUMNS))
    return "\n".join(lines)


def running_totals(rows: list[Row]) -> list[tuple[int, int]]:
    """(competitions, rules) after each wave of the updated prefix."""
    points, competitions, rules = [], 0, 0
    for row in rows[: updated_prefix(rows)]:
        competitions, rules = competitions + row.competitions, rules + row.new_rules
        points.append((competitions, rules))
    return points


def problems(kb: kaggle_kb.Kb, waves: Waves, wave_errors: list[str]) -> list[str]:
    """Why the files do not add up to a table. Empty when they do. The queue is not part of the table."""
    found = list(wave_errors)
    measured = [kb.root / name for name in MEASURED]
    found += [
        f"{path}: {message}" for path, message in kb.errors if any(part in (path, *path.parents) for part in measured)
    ]
    if waves.pending_patterns:
        found.append(
            "waves.json: pending_patterns holds patterns of an update that is not accepted yet: "
            + ", ".join(sorted(waves.pending_patterns))
        )
    if not wave_errors:
        assigned = {slug for slugs in waves.competitions for slug in slugs}
        listed = set(waves.seed_patterns + waves.pending_patterns).union(
            *(update.created_patterns for update in waves.updates)
        )
        found += [f"waves.json: no wave lists the record {slug}" for slug in sorted(set(kb.recorded) - assigned)]
        found += [f"waves.json: {slug} has no valid record" for slug in sorted(assigned - set(kb.competitions))]
        found += [
            f"waves.json: neither seed_patterns, pending_patterns nor an update lists the pattern {name}"
            for name in sorted(set(kb.patterns) - listed)
        ]
    return found


def notes(view: View, rows: list[Row]) -> list[str]:
    """Comment lines for the table: what a reader of the counts has to know and cannot see in them."""
    lines = [size_note(rows), *second_pass_notes(view)]
    listed = view.waves.seed_patterns + [name for update in view.waves.updates for name in update.created_patterns]
    gone = sorted(set(listed) - set(view.patterns))
    if gone:
        lines.append(f"# listed in waves.json and no longer a pattern, so not counted: {', '.join(gone)}")
    unchecked = Counter(insight.slug for insight in view.insights.values() if not insight.checked)
    for row in rows:
        slugs = [slug for slug in view.waves.competitions[row.wave] if unchecked[slug]]
        if slugs:
            parts = ", ".join(f"{slug} {unchecked[slug]}" for slug in sorted(slugs))
            lines.append(f"# wave {row.wave}: insights without a supported or partial verdict, not counted: {parts}")
    lines.append(fit_note(rows))
    return lines


def second_pass_notes(view: View) -> list[str]:
    """One line per second pass: what it created, which no row shows, and the waves that were updated after it.

    A second pass changes more than its own count. It adds older citations to rules that exist, so a rule can move to
    an earlier wave in a table printed after the pass. And a wave that is updated after it can find a rule already
    written that its own update would have created or completed, so neither count of that wave compares with the
    waves before the pass.
    """
    updates = view.waves.updates
    lines = []
    for number, update in enumerate(updates):
        if update.waves:
            continue
        later = sorted(wave for other in updates[number + 1 :] for wave in other.waves)
        lines.append(
            f"# update {number}: a second pass over insights of waves that earlier updates covered created "
            f"{update.surviving(view.patterns)} rules that still exist (in no created_rules cell above; new_rules "
            f"counts each one that cites checked insights of two competitions, in the wave of the second). It can also "
            f"move an older rule to an earlier wave. Waves updated after it, whose rule counts do not compare with "
            f"earlier waves: {', '.join(map(str, later)) or 'none'}"
        )
    return lines


def waves_after_a_second_pass(rows: list[Row]) -> list[int]:
    """The waves whose update came after a second pass, from the table alone, for kb_saturation_plot.py.

    Every update but a second pass covers a wave, so an update number that no row carries is a second pass, and the
    rows with a higher number were updated after it. A second pass after the last updated wave leaves no gap.
    """
    carried = {row.update for row in rows if row.update is not None}
    first = next((number for number in range(max(carried, default=0)) if number not in carried), None)
    return [] if first is None else [row.wave for row in rows if row.update is not None and row.update > first]


def size_note(rows: list[Row]) -> str:
    """How much the table holds, so that a saved copy with a line missing at the end can be told from a whole one."""
    return f"# {len(rows)} waves and {sum(row.competitions for row in rows)} competitions in the table above"


def fit_points(rows: list[Row]) -> list[tuple[int, int]]:
    """The running totals that the power law is fitted through: those with a competition and a rule."""
    return [(x, y) for x, y in running_totals(rows) if x > 0 and y > 0]


def fit_note(rows: list[Row]) -> str:
    """The comment line about the power law. kb_saturation_plot.py checks a saved table against it."""
    points = fit_points(rows)
    try:
        scale, exponent = fit_power_law(points)
    except ValueError:
        return "# no power law: fewer than two updated waves have a rule"
    return (
        f"# power law through the running totals of {len(points)} waves: "
        f"rules = {scale:.2f} * competitions ** {exponent:.3f}; if it holds, the 24 competitions "
        f"after the first {points[-1][0]} bring {forecast(points, 24):.1f} new rules"
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--root", type=Path, default=kaggle_kb.DEFAULT_ROOT, help="the knowledge base directory")
    args = parser.parse_args(argv)
    if not (args.root / "taxonomy.json").is_file():
        print(f"{args.root}/taxonomy.json not found. Pass the knowledge base directory with --root.", file=sys.stderr)
        return 2
    commit, found = committed_state(args.root)
    vocab, taxonomy_errors = kaggle_kb.read_taxonomy(args.root)
    if taxonomy_errors:
        print("\n".join(f"{args.root}/taxonomy.json: {message}" for message in taxonomy_errors), file=sys.stderr)
        return 2
    waves, wave_errors = read_waves(args.root)
    kb = kaggle_kb.load(args.root, vocab)
    found += problems(kb, waves, wave_errors)
    commit_after, found_after = committed_state(args.root)
    if not found and (commit_after, found_after) != (commit, []):
        found.append("the files changed while they were read")
    if found:
        print("\n".join(found), file=sys.stderr)
        print(
            "No table: it would not describe one commit of the knowledge base. Fix the lines above, "
            "or run this on a clean checkout of the commit to measure.",
            file=sys.stderr,
        )
        return 1
    view = view_of(kb, waves)
    rows = indicators(view)
    print(f"# commit {commit}")
    print("# code " + " ".join(f"{path.name} {blob_id(path)}" for path in (Path(__file__), Path(kaggle_kb.__file__))))
    print(render(rows))
    print("\n".join(notes(view, rows)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
