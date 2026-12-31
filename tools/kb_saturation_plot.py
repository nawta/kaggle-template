#!/usr/bin/env python3
"""Draw the figure of the saturation record from a table that kb_saturation.py printed.

Design: docs/kaggle_kb_saturation.md (the figure of experiments 1 and 2).
Related: tools/kb_saturation.py prints the table and owns its format. This script reads a saved
copy, prints the same counts again with the code of kb_saturation.py and refuses the copy when a
line differs, so the figure shows the numbers of the table that names its commit in the first line.
It cannot tell whether that first line was swapped for another commit: it checks the table against
itself, not against the repository. For the same reason it takes the note of a second pass as it
stands: the waves that the note names as updated after the pass are named above the lower panel,
because their counts do not compare with the waves before it.

Usage:
    python3 tools/kb_saturation_plot.py docs/kaggle_kb_saturation/series_<commit>.tsv docs/figs/kaggle_kb_saturation

Writes kb_saturation.png into the folder: the running total of rules above, the new rules per
competition by wave below. Both panels are in one file, so a run that fails or two runs at once
cannot leave panels of two tables side by side. Needs matplotlib.
"""

from __future__ import annotations

import contextlib
import io
import os
import re
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kb_saturation  # noqa: E402
from kb_saturation import COLUMNS, Row  # noqa: E402

STOP_LINE = 1 / 3
FIRST_WAVE_OF_THE_RATE_FIGURE = 3
FIGURE = "kb_saturation.png"

SURFACE = "#ffffff"
INK = "#191919"
SECONDARY_INK = "#666666"
GRID = "#e7e7e7"
AXIS = "#c2c2c2"
BLUE = "#257de0"
ORANGE = "#f47230"

COMMIT = re.compile(r"# commit ([0-9a-f]{40})$")
CODE = re.compile(r"# code kb_saturation\.py [0-9a-f]{12} kaggle_kb\.py [0-9a-f]{12}$")
FIT_LINES = ("# power law", "# no power law")
ALWAYS_PRINTED = (
    "wave",
    "competitions",
    "checked_competitions",
    "insights",
    "checked",
    "stack_tokens",
    "new_stack_tokens",
)
PRINTED_AFTER_AN_UPDATE = ("update", "new_rules", "under_earlier_rule", "under_new_rule", "unplaced")


@dataclass(frozen=True)
class Series:
    commit: str
    rows: list[Row]
    after_second_pass: tuple[int, ...] = ()  # waves that a note of the table names as updated after a second pass


@dataclass(frozen=True)
class UpdateRate:
    """Rules that one pattern update created, per competition with a checked insight in the waves it read."""

    waves: tuple[int, ...]
    rate: float


@dataclass(frozen=True)
class GrowthPlan:
    points: list[tuple[int, int]]
    fit: tuple[float, float] | None
    top: float
    subtitle: str


@dataclass(frozen=True)
class RatePlan:
    wave_runs: list[list[tuple[int, float]]]
    wave_labels: list[tuple[int, float]]
    update_runs: list[tuple[list[int], float]]
    update_labels: list[tuple[int, float, str]]
    top: float
    last_wave: int
    subtitles: tuple[str, str]


def count(cells: dict[str, str], column: str, position: int) -> int | None:
    cell = cells[column]
    if cell == "":
        return None
    if not cell.isdecimal():
        raise ValueError(f"wave {position}, column {column}: {cell!r} is not a count")
    return int(cell)


def contradiction_in(counts: dict[str, int | None]) -> str:
    """What the counts of one wave cannot say together, or an empty string. A competition has at least one insight."""
    unchecked_competitions = counts["competitions"] - counts["checked_competitions"]
    if unchecked_competitions < 0:
        return "more competitions with a checked insight than competitions"
    if not counts["checked_competitions"] <= counts["checked"] <= counts["insights"]:
        return "the checked insights are fewer than the competitions that have one, or more than the insights"
    if unchecked_competitions > counts["insights"] - counts["checked"]:
        return "more competitions without a checked insight than insights without a check"
    if counts["new_stack_tokens"] > counts["stack_tokens"]:
        return "more new stack tokens than stack tokens"
    placed = [counts[name] for name in ("under_earlier_rule", "under_new_rule", "unplaced")]
    if None not in placed and sum(placed) != counts["checked"]:
        return (
            "the insights under an earlier rule, under a new rule and under none do not add up to the checked insights"
        )
    return ""


def rows_of(table: list[str]) -> list[Row]:
    """The counts of the table as kb_saturation.py holds them. The derived columns are checked by the caller."""
    parsed = []
    for position, line in enumerate(table):
        values = line.split("\t")
        if len(values) != len(COLUMNS):
            raise ValueError(f"wave {position}: the line has {len(values)} cells, not {len(COLUMNS)}")
        cells = dict(zip(COLUMNS, values, strict=True))
        counts = {
            name: count(cells, name, position) for name in (*ALWAYS_PRINTED, *PRINTED_AFTER_AN_UPDATE, "created_rules")
        }
        if any(counts[name] is None for name in ALWAYS_PRINTED) or counts["wave"] != position:
            raise ValueError(f"line {position + 1} of the table is not wave {position} with all its counts")
        contradiction = contradiction_in(counts)
        if contradiction:
            raise ValueError(f"wave {position}: {contradiction}")
        blank = [name for name in PRINTED_AFTER_AN_UPDATE if counts[name] is None]
        if blank and len(blank) != len(PRINTED_AFTER_AN_UPDATE):
            raise ValueError(f"wave {position}: {', '.join(blank)} blank, the other counts of a pattern update are not")
        parsed.append(counts)
    for counts in parsed:
        update = [other for other in parsed if other["update"] == counts["update"]]
        last = counts["update"] is not None and counts is update[-1]
        if last != (counts["created_rules"] is not None):
            raise ValueError(
                f"wave {counts['wave']}: the rules that an update created are printed on the last wave of the update, "
                "once, and nowhere else"
            )
    return [
        Row(
            **{name: counts[name] or 0 for name in (*ALWAYS_PRINTED, *PRINTED_AFTER_AN_UPDATE) if name != "update"},
            update=counts["update"],
            created_rules=counts["created_rules"],
            update_competitions=sum(
                other["checked_competitions"]
                for other in parsed
                if counts["update"] is not None and other["update"] == counts["update"]
            ),
        )
        for counts in parsed
    ]


def read_series(path: Path) -> Series:
    lines = path.read_text(encoding="utf-8").splitlines()
    notes = [line for line in lines if line.startswith("#")]
    table = [line for line in lines if line and not line.startswith("#")]
    commits = [match[1] for match in map(COMMIT.match, notes) if match]
    if len(commits) != 1 or not COMMIT.match(lines[0]):
        raise ValueError(f"{path}: the first line is not the only '# commit <40 hex digits>' line of the file")
    if len(lines) < 2 or not CODE.match(lines[1]):
        raise ValueError(f"{path}: the second line does not name the code that printed the table")
    if not table or table[0] != "\t".join(COLUMNS):
        raise ValueError(f"{path}: not a table of kb_saturation.py (the header line differs)")
    try:
        rows = rows_of(table[1:])
    except ValueError as error:
        raise ValueError(f"{path}: {error}") from None
    printed = kb_saturation.render(rows).split("\n")
    for position, (expected, found) in enumerate(zip(printed[1:], table[1:], strict=True)):
        if expected != found:
            cells = zip(COLUMNS, expected.split("\t"), found.split("\t"), strict=True)
            wrong = [f"{name} is {there!r}, the counts give {here!r}" for name, here, there in cells if here != there]
            raise ValueError(f"{path}: wave {position} is not what kb_saturation.py prints: {'; '.join(wrong)}")
    size, fit = kb_saturation.size_note(rows), kb_saturation.fit_note(rows)
    if size not in notes:
        raise ValueError(f"{path}: the line about the size of the table is missing or differs; the table gives: {size}")
    if [note for note in notes if note.startswith(FIT_LINES)] != [fit]:
        raise ValueError(f"{path}: the line about the power law is missing or differs; the table gives: {fit}")
    return Series(commits[0], rows, tuple(kb_saturation.waves_after_a_second_pass(notes)))


def wave_rate(row: Row) -> float | None:
    """New rules per competition with a checked insight, from the counts and not from the rounded column."""
    if row.update is None or not row.checked_competitions:
        return None
    return row.new_rules / row.checked_competitions


def update_rates(rows: list[Row]) -> list[UpdateRate]:
    """One entry per accepted pattern update whose waves hold a competition with a checked insight."""
    return [
        UpdateRate(
            tuple(row.wave for row in rows if row.update == last.update), last.created_rules / last.update_competitions
        )
        for last in rows
        if last.created_rules is not None and last.update_competitions
    ]


def runs(numbers: list[int]) -> list[list[int]]:
    """Split ascending numbers where one is missing: [3, 4, 6] gives [[3, 4], [6]]."""
    pieces: list[list[int]] = []
    for value in numbers:
        if pieces and value == pieces[-1][-1] + 1:
            pieces[-1].append(value)
        else:
            pieces.append([value])
    return pieces


def spans(numbers: list[int]) -> str:
    """[0, 1, 2, 3, 5] reads 'waves 0 to 3 and 5'."""
    parts = [str(piece[0]) if len(piece) == 1 else f"{piece[0]} to {piece[-1]}" for piece in runs(numbers)]
    return ("wave " if len(numbers) == 1 else "waves ") + " and ".join(parts)


def waiting(rows: list[Row]) -> str:
    pending = [row.wave for row in rows if row.update is None]
    return f"no accepted pattern update has read {spans(pending)} yet" if pending else ""


def growth_plan(series: Series) -> GrowthPlan:
    points = kb_saturation.running_totals(series.rows)
    if not points:
        raise ValueError("no wave has a running total of rules yet, so there is nothing to draw")
    try:
        fit = kb_saturation.fit_power_law(kb_saturation.fit_points(series.rows))
    except ValueError:
        fit = None
    left_out = [row.wave for row in series.rows[len(points) :]]
    parts = [
        f"one dot per survey wave up to wave {len(points) - 1}",
        f"the running total stops there because {waiting(series.rows)}" if left_out else "",
        f"table at commit {series.commit[:7]}",
    ]
    highest = max(points[-1][1], fit[0] * points[-1][0] ** fit[1] if fit else 0)
    return GrowthPlan(points, fit, highest * 1.12, "; ".join(part for part in parts if part))


def rate_plan(series: Series) -> RatePlan:
    first = FIRST_WAVE_OF_THE_RATE_FIGURE
    rate = {row.wave: wave_rate(row) for row in series.rows if wave_rate(row) is not None}
    shown = sorted(wave for wave in rate if wave >= first)
    if not shown:
        raise ValueError(f"no wave from {first} on has a rate yet, so there is nothing to draw")
    updates = [update for update in update_rates(series.rows) if update.waves[-1] >= first]
    update_runs, update_labels = [], []
    for position, update in enumerate(updates):
        pieces = runs([wave for wave in update.waves if wave >= first])
        update_runs += [(piece, update.rate) for piece in pieces]
        in_one_piece = len(runs(list(update.waves))) == 1 and update.waves[0] >= first
        words = [
            f"{update.rate:.2f}" if position >= len(updates) - 2 else "",
            "" if in_one_piece else spans(list(update.waves)),
        ]
        if any(words):
            update_labels.append((pieces[-1][-1], update.rate, ", ".join(word for word in words if word)))
    earlier = [
        f"wave {row.wave} {'no rate' if wave_rate(row) is None else format(wave_rate(row), '.2f')}"
        for row in series.rows[:first]
        if row.update is not None
    ]
    after = list(series.after_second_pass)
    first_line = [
        f"not drawn: {', '.join(earlier)}" if earlier else "",
        waiting(series.rows),
        f"{spans(after)} updated after a second pass: not comparable with earlier waves" if after else "",
    ]
    return RatePlan(
        wave_runs=[[(wave, rate[wave]) for wave in piece] for piece in runs(shown)],
        wave_labels=[(wave, rate[wave]) for wave in shown[-2:]],
        update_runs=update_runs,
        update_labels=update_labels,
        top=max([STOP_LINE, *(rate[wave] for wave in shown), *(update.rate for update in updates)]) * 1.18,
        last_wave=series.rows[-1].wave,
        subtitles=(
            "; ".join(part for part in first_line if part),
            f"each wave as counted at commit {series.commit[:7]}; a later pattern update can change an earlier wave",
        ),
    )


def style(axes) -> None:
    axes.set_facecolor(SURFACE)
    for side in ("top", "right", "left"):
        axes.spines[side].set_visible(False)
    axes.spines["bottom"].set_color(AXIS)
    axes.spines["bottom"].set_linewidth(0.8)
    axes.grid(axis="y", color=GRID, linewidth=0.6)
    axes.set_axisbelow(True)
    axes.tick_params(colors=SECONDARY_INK, length=0, labelsize=9)


def draw_growth(axes, plan: GrowthPlan) -> None:
    """Experiment 1: running total of rules against the running total of competitions."""
    xs = [x for x, _ in plan.points]
    ys = [y for _, y in plan.points]
    if plan.fit:
        a, b = plan.fit
        curve = [xs[0] + (xs[-1] - xs[0]) * i / 200 for i in range(201)]
        axes.plot(curve, [a * x**b for x in curve], color=SECONDARY_INK, linewidth=1.5, dashes=(6, 4))
        axes.annotate(
            f"power law {a:.2f} x N^{b:.3f}",
            (curve[80], a * curve[80] ** b),
            xytext=(10, -26),
            textcoords="offset points",
            color=SECONDARY_INK,
            fontsize=8.5,
        )
    axes.plot(xs, ys, color=BLUE, linewidth=2, marker="o", markersize=7, markeredgecolor=SURFACE, markeredgewidth=1.5)
    axes.annotate(
        f"{ys[-1]} rules after wave {len(xs) - 1}",
        (xs[-1], ys[-1]),
        xytext=(0, -46),
        textcoords="offset points",
        ha="right",
        color=INK,
        fontsize=9,
        arrowprops={"arrowstyle": "-", "color": AXIS, "linewidth": 0.8, "shrinkB": 6},
    )
    axes.set_xlim(0, xs[-1] * 1.04)
    axes.set_ylim(0, plan.top)
    axes.set_xlabel("competitions surveyed (running total)", color=SECONDARY_INK, fontsize=9)
    axes.set_ylabel("rules with two or more competitions\n(running total)", color=SECONDARY_INK, fontsize=9)
    axes.set_title(
        "(a) Rules against competitions surveyed", loc="left", color=INK, fontsize=11, fontweight="bold", pad=22
    )
    axes.text(0, 1.03, plan.subtitle, transform=axes.transAxes, color=SECONDARY_INK, fontsize=8.5)


def draw_rates(axes, plan: RatePlan) -> None:
    """Experiment 2: new rules per competition by wave, against the line of the stop rule."""
    first = FIRST_WAVE_OF_THE_RATE_FIGURE
    mark = {"markersize": 7, "markeredgecolor": SURFACE, "markeredgewidth": 1.5}
    text = {"textcoords": "offset points", "fontsize": 9}
    axes.axhline(STOP_LINE, color=SECONDARY_INK, linewidth=1.5, dashes=(6, 4))
    axes.text(first - 0.4, STOP_LINE + 0.012, "stop line 0.33", color=SECONDARY_INK, fontsize=8.5, va="bottom")
    for waves, rate in plan.update_runs:
        axes.plot([waves[0], waves[-1]], [rate, rate], color=ORANGE, linewidth=2, solid_capstyle="round")
    axes.plot(
        [waves[-1] for waves, _ in plan.update_runs],
        [rate for _, rate in plan.update_runs],
        linestyle="none",
        color=ORANGE,
        marker="s",
        label="created by the pattern update that read these waves",
        **mark,
    )
    for wave, rate, words in plan.update_labels:
        axes.annotate(words, (wave, rate), xytext=(9, -8), ha="left", color=INK, **text)
    for index, piece in enumerate(plan.wave_runs):
        axes.plot(
            [wave for wave, _ in piece],
            [rate for _, rate in piece],
            color=BLUE,
            linewidth=2,
            marker="o",
            label="reached a second competition in this wave" if index == 0 else None,
            **mark,
        )
    for wave, rate in plan.wave_labels:
        below = rate > 0.12 * plan.top
        axes.annotate(f"{rate:.2f}", (wave, rate), xytext=(0, -15 if below else 9), ha="center", color=INK, **text)
    axes.set_ylim(0, plan.top)
    axes.set_xlim(first - 0.5, plan.last_wave + 0.9)
    axes.set_xticks(range(first, plan.last_wave + 1))
    axes.set_xlabel("survey wave", color=SECONDARY_INK, fontsize=9)
    axes.set_ylabel("new rules per competition\nwith a checked insight", color=SECONDARY_INK, fontsize=9)
    legend = axes.legend(loc="upper center", bbox_to_anchor=(0.5, -0.17), ncol=2, frameon=False, fontsize=8.5)
    for entry in legend.get_texts():
        entry.set_color(SECONDARY_INK)
    axes.set_title(
        "(b) New rules per competition, by survey wave", loc="left", color=INK, fontsize=11, fontweight="bold", pad=36
    )
    axes.text(0, 1.085, plan.subtitles[0], transform=axes.transAxes, color=SECONDARY_INK, fontsize=8.5)
    axes.text(0, 1.03, plan.subtitles[1], transform=axes.transAxes, color=SECONDARY_INK, fontsize=8.5)


def render(growth: GrowthPlan, rates: RatePlan) -> bytes:
    """Both panels as one PNG."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    figure, (above, below) = plt.subplots(2, 1, figsize=(7.2, 8.8), dpi=160, gridspec_kw={"hspace": 0.5})
    figure.patch.set_facecolor(SURFACE)
    try:
        for axes in (above, below):
            style(axes)
        draw_growth(above, growth)
        draw_rates(below, rates)
        buffer = io.BytesIO()
        figure.savefig(buffer, format="png", facecolor=SURFACE, bbox_inches="tight", pad_inches=0.15)
    finally:
        plt.close(figure)
    return buffer.getvalue()


def put_in_place(folder: Path, image: bytes) -> Path:
    """Write the image under a working name of its own, then rename it, so that a reader never sees half a file."""
    folder.mkdir(parents=True, exist_ok=True)
    handle, working = tempfile.mkstemp(dir=folder, prefix=f"{FIGURE}.", suffix=".new")
    try:
        with os.fdopen(handle, "wb") as out:
            out.write(image)
        os.chmod(working, 0o644)
        os.replace(working, folder / FIGURE)
    finally:
        with contextlib.suppress(OSError):
            os.unlink(working)
    return folder / FIGURE


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(__doc__.strip(), file=sys.stderr)
        return 2
    table, folder = Path(argv[0]), Path(argv[1])
    try:
        series = read_series(table)
        growth, rates = growth_plan(series), rate_plan(series)
    except (OSError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    image = render(growth, rates)
    try:
        written = put_in_place(folder, image)
    except OSError as error:
        print(f"error: {error}; the figure in {folder} is unchanged", file=sys.stderr)
        return 1
    print(f"wrote {written} from commit {series.commit[:7]}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
