#!/usr/bin/env python3
"""Draw the two figures of the saturation record from a table that kb_saturation.py printed.

Design: docs/kaggle_kb_saturation.md (the figures of experiments 1 and 2).
Related: tools/kb_saturation.py prints the table and owns its columns; this script only reads a
saved copy of it, so a figure shows the numbers of the commit that the table names in its first line.

Usage:
    python3 tools/kb_saturation_plot.py docs/kaggle_kb_saturation/series_<commit>.tsv docs/figs/kaggle_kb_saturation

Writes rules_growth.png and rules_per_competition.png into the folder, both or neither. A table that
is cut short, edited or too short to draw is refused before any file is written. Needs matplotlib.
"""

from __future__ import annotations

import io
import math
import os
import re
import sys
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kb_saturation import COLUMNS  # noqa: E402

STOP_LINE = 1 / 3
FIRST_WAVE_OF_THE_RATE_FIGURE = 3
FIGURES = ("rules_growth.png", "rules_per_competition.png")

SURFACE = "#ffffff"
INK = "#191919"
SECONDARY_INK = "#666666"
GRID = "#e7e7e7"
AXIS = "#c2c2c2"
BLUE = "#257de0"
ORANGE = "#f47230"

COMMIT = re.compile(r"# commit ([0-9a-f]{40})$")
FIT = re.compile(r"# power law through .*: rules = ([0-9.]+) \* competitions \*\* ([0-9.]+);")
NO_FIT = "# no power law"
PRINTED_RATE_TOLERANCE = 0.0051


@dataclass(frozen=True)
class Wave:
    """One line of the table. The fields that need a pattern update are None until one covers the wave."""

    wave: int
    checked_competitions: int
    cum_competitions: int
    update: int | None
    new_rules: int | None
    cum_rules: int | None
    created_rules: int | None
    printed_rate: float | None
    printed_created_rate: float | None


@dataclass(frozen=True)
class Series:
    commit: str
    waves: list[Wave]
    fit: tuple[float, float] | None


@dataclass(frozen=True)
class UpdateRate:
    """Rules that one pattern update created, per competition with a checked insight in the waves it read."""

    waves: tuple[int, ...]
    rate: float


@dataclass(frozen=True)
class GrowthPlan:
    points: list[tuple[int, int]]
    last_wave: int
    subtitle: str


@dataclass(frozen=True)
class RatePlan:
    wave_runs: list[list[tuple[int, float]]]
    update_runs: list[tuple[list[int], float]]
    update_marks: list[tuple[int, float, str]]
    top: float
    last_wave: int
    subtitles: tuple[str, str]


def number(cell: str, kind, wave: str, column: str):
    if cell == "":
        return None
    try:
        value = kind(cell)
    except ValueError:
        raise ValueError(f"wave {wave}, column {column}: {cell!r} is not a number") from None
    if not math.isfinite(value):
        raise ValueError(f"wave {wave}, column {column}: {cell!r} is not a finite number")
    return value


def read_series(path: Path) -> Series:
    lines = path.read_text(encoding="utf-8").splitlines()
    notes = [line for line in lines if line.startswith("#")]
    table = [line for line in lines if line and not line.startswith("#")]
    commit = next((m[1] for m in map(COMMIT.match, notes) if m), None)
    if commit is None:
        raise ValueError(f"{path}: no '# commit <40 hex digits>' line, so the figures could not name their commit")
    if not table or table[0].split("\t") != list(COLUMNS):
        raise ValueError(f"{path}: not a table of kb_saturation.py (the header line differs)")
    waves = []
    for position, line in enumerate(table[1:]):
        cells = line.split("\t")
        if len(cells) != len(COLUMNS):
            raise ValueError(f"{path}: line {position + 1} of the table has {len(cells)} cells, not {len(COLUMNS)}")
        row = dict(zip(COLUMNS, cells, strict=True))
        name = row["wave"]
        wave = Wave(
            wave=number(row["wave"], int, name, "wave"),
            checked_competitions=number(row["checked_competitions"], int, name, "checked_competitions"),
            cum_competitions=number(row["cum_competitions"], int, name, "cum_competitions"),
            update=number(row["update"], int, name, "update"),
            new_rules=number(row["new_rules"], int, name, "new_rules"),
            cum_rules=number(row["cum_rules"], int, name, "cum_rules"),
            created_rules=number(row["created_rules"], int, name, "created_rules"),
            printed_rate=number(row["rules_per_competition"], float, name, "rules_per_competition"),
            printed_created_rate=number(row["created_per_competition"], float, name, "created_per_competition"),
        )
        if wave.wave != position or wave.checked_competitions is None or wave.cum_competitions is None:
            raise ValueError(f"{path}: line {position + 1} of the table is not wave {position} with its competitions")
        if (wave.update is None) != (wave.new_rules is None):
            raise ValueError(f"{path}: wave {position} has only one of update and new_rules")
        waves.append(wave)
    fit = next((m for m in map(FIT.match, notes) if m), None)
    if fit is None and not any(note.startswith(NO_FIT) for note in notes):
        raise ValueError(f"{path}: neither a power law line nor a '{NO_FIT}' line, so the table may be cut short")
    for wave in waves:
        rate = wave_rate(wave)
        if (rate is None) != (wave.printed_rate is None) or differs(rate, wave.printed_rate):
            raise ValueError(
                f"{path}: wave {wave.wave} prints {wave.printed_rate} new rules per competition, its counts give {rate}"
            )
    printed = [wave.printed_created_rate for wave in waves if wave.printed_created_rate is not None]
    rates = [update.rate for update in update_rates(waves)]
    if len(printed) != len(rates) or any(differs(a, b) for a, b in zip(rates, printed, strict=True)):
        raise ValueError(f"{path}: the created rules per competition print {printed}, the counts give {rates}")
    return Series(commit, waves, (float(fit[1]), float(fit[2])) if fit else None)


def differs(counted: float | None, printed: float | None) -> bool:
    return counted is not None and printed is not None and abs(counted - printed) > PRINTED_RATE_TOLERANCE


def wave_rate(wave: Wave) -> float | None:
    """New rules per competition with a checked insight, from the counts and not from the rounded column."""
    if wave.new_rules is None or not wave.checked_competitions:
        return None
    return wave.new_rules / wave.checked_competitions


def update_rates(waves: list[Wave]) -> list[UpdateRate]:
    """One entry per accepted pattern update whose waves hold a competition with a checked insight."""
    rates = []
    for last in waves:
        if last.created_rules is None:
            continue
        read = [wave for wave in waves if wave.update == last.update]
        competitions = sum(wave.checked_competitions for wave in read)
        if competitions:
            rates.append(UpdateRate(tuple(wave.wave for wave in read), last.created_rules / competitions))
    return rates


def runs(numbers: list[int]) -> list[list[int]]:
    """Split ascending numbers where one is missing: [3, 4, 6] gives [[3, 4], [6]]."""
    pieces: list[list[int]] = []
    for value in numbers:
        if pieces and value == pieces[-1][-1] + 1:
            pieces[-1].append(value)
        else:
            pieces.append([value])
    return pieces


def not_drawn(series: Series) -> str:
    pending = [str(wave.wave) for wave in series.waves if wave.update is None]
    if not pending:
        return ""
    return f"no accepted pattern update has read wave{'s' if len(pending) > 1 else ''} {', '.join(pending)} yet"


def growth_plan(series: Series) -> GrowthPlan:
    counted = [wave for wave in series.waves if wave.cum_rules is not None]
    if not counted:
        raise ValueError("no wave has a running total of rules yet, so there is nothing to draw")
    parts = ["one dot per survey wave", not_drawn(series), f"table at commit {series.commit[:7]}"]
    return GrowthPlan(
        points=[(wave.cum_competitions, wave.cum_rules) for wave in counted],
        last_wave=counted[-1].wave,
        subtitle="; ".join(part for part in parts if part),
    )


def rate_plan(series: Series) -> RatePlan:
    first = FIRST_WAVE_OF_THE_RATE_FIGURE
    rate = {wave.wave: wave_rate(wave) for wave in series.waves if wave_rate(wave) is not None}
    shown = sorted(wave for wave in rate if wave >= first)
    if not shown:
        raise ValueError(f"no wave from {first} on has a rate yet, so there is nothing to draw")
    update_runs, update_marks = [], []
    for update in update_rates(series.waves):
        visible = [wave for wave in update.waves if wave >= first]
        if not visible:
            continue
        update_runs += [(piece, update.rate) for piece in runs(visible)]
        note = f"waves {update.waves[0]} to {update.waves[-1]}" if update.waves[0] < first else ""
        update_marks.append((visible[-1], update.rate, note))
    earlier = [f"{rate[wave]:.2f}" for wave in sorted(rate) if wave < first]
    first_line = [f"waves 0 to {first - 1} are not drawn ({', '.join(earlier)})" if earlier else "", not_drawn(series)]
    return RatePlan(
        wave_runs=[[(wave, rate[wave]) for wave in piece] for piece in runs(shown)],
        update_runs=update_runs,
        update_marks=update_marks,
        top=max([STOP_LINE, *(rate[wave] for wave in shown), *(mark[1] for mark in update_marks)]) * 1.18,
        last_wave=series.waves[-1].wave,
        subtitles=(
            "; ".join(part for part in first_line if part),
            f"each wave as counted at commit {series.commit[:7]}; a later pattern update can raise an earlier wave",
        ),
    )


def styled_axes(plt, width: float, height: float):
    figure, axes = plt.subplots(figsize=(width, height), dpi=160)
    figure.patch.set_facecolor(SURFACE)
    axes.set_facecolor(SURFACE)
    for side in ("top", "right", "left"):
        axes.spines[side].set_visible(False)
    axes.spines["bottom"].set_color(AXIS)
    axes.spines["bottom"].set_linewidth(0.8)
    axes.grid(axis="y", color=GRID, linewidth=0.6)
    axes.set_axisbelow(True)
    axes.tick_params(colors=SECONDARY_INK, length=0, labelsize=9)
    return figure, axes


def png(figure, plt) -> bytes:
    buffer = io.BytesIO()
    figure.savefig(buffer, format="png", facecolor=SURFACE, bbox_inches="tight", pad_inches=0.15)
    plt.close(figure)
    return buffer.getvalue()


def draw_growth(plan: GrowthPlan, fit: tuple[float, float] | None, plt) -> bytes:
    """Experiment 1: running total of rules against the running total of competitions."""
    xs = [x for x, _ in plan.points]
    ys = [y for _, y in plan.points]
    figure, axes = styled_axes(plt, 6.4, 4.0)
    if fit and len(xs) > 1:
        a, b = fit
        curve = [xs[0] + (xs[-1] - xs[0]) * i / 200 for i in range(201)]
        axes.plot(curve, [a * x**b for x in curve], color=SECONDARY_INK, linewidth=1.5, dashes=(6, 4))
        axes.annotate(
            f"power law {a:.2f} x N^{b:.3f}",
            (curve[60], a * curve[60] ** b),
            xytext=(-10, 12),
            textcoords="offset points",
            ha="right",
            color=SECONDARY_INK,
            fontsize=8.5,
        )
    axes.plot(xs, ys, color=BLUE, linewidth=2, marker="o", markersize=7, markeredgecolor=SURFACE, markeredgewidth=1.5)
    axes.annotate(
        f"{ys[-1]} rules after wave {plan.last_wave}",
        (xs[-1], ys[-1]),
        xytext=(0, -46),
        textcoords="offset points",
        ha="right",
        arrowprops={"arrowstyle": "-", "color": AXIS, "linewidth": 0.8, "shrinkB": 6},
        color=INK,
        fontsize=9,
    )
    axes.set_xlim(0, xs[-1] * 1.04)
    axes.set_ylim(0, ys[-1] * 1.12)
    axes.set_xlabel("competitions surveyed (running total)", color=SECONDARY_INK, fontsize=9)
    axes.set_ylabel("rules with two or more competitions (running total)", color=SECONDARY_INK, fontsize=9)
    axes.set_title("Rules against competitions surveyed", loc="left", color=INK, fontsize=11, fontweight="bold", pad=22)
    axes.text(0, 1.03, plan.subtitle, transform=axes.transAxes, color=SECONDARY_INK, fontsize=8.5)
    return png(figure, plt)


def draw_rates(plan: RatePlan, plt) -> bytes:
    """Experiment 2: new rules per competition by wave, against the line of the stop rule."""
    first = FIRST_WAVE_OF_THE_RATE_FIGURE
    mark = {"markersize": 7, "markeredgecolor": SURFACE, "markeredgewidth": 1.5}
    figure, axes = styled_axes(plt, 7.2, 4.2)
    axes.axhline(STOP_LINE, color=SECONDARY_INK, linewidth=1.5, dashes=(6, 4))
    axes.text(first - 0.4, STOP_LINE + 0.012, "stop line 0.33", color=SECONDARY_INK, fontsize=8.5, va="bottom")
    for waves, rate in plan.update_runs:
        axes.plot([waves[0], waves[-1]], [rate, rate], color=ORANGE, linewidth=2, solid_capstyle="round")
    axes.plot(
        [wave for wave, _, _ in plan.update_marks],
        [rate for _, rate, _ in plan.update_marks],
        linestyle="none",
        color=ORANGE,
        marker="s",
        label="created by the pattern update that read these waves",
        **mark,
    )
    for wave, rate, note in plan.update_marks:
        if note:
            axes.annotate(
                note, (wave, rate), xytext=(9, -3), textcoords="offset points", color=SECONDARY_INK, fontsize=8.5
            )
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
    value = {"textcoords": "offset points", "ha": "center", "color": INK, "fontsize": 9}
    for wave, rate in [point for piece in plan.wave_runs for point in piece][-2:]:
        axes.annotate(f"{rate:.2f}", (wave, rate), xytext=(0, -15), **value)
    for wave, rate, _ in plan.update_marks[-2:]:
        axes.annotate(f"{rate:.2f}", (wave, rate), xytext=(9, -3), **{**value, "ha": "left"})
    axes.set_ylim(0, plan.top)
    axes.set_xlim(first - 0.5, plan.last_wave + 0.9)
    axes.set_xticks(range(first, plan.last_wave + 1))
    axes.set_xlabel("survey wave", color=SECONDARY_INK, fontsize=9)
    axes.set_ylabel("new rules per competition with a checked insight", color=SECONDARY_INK, fontsize=9)
    legend = axes.legend(loc="upper center", bbox_to_anchor=(0.5, -0.16), ncol=2, frameon=False, fontsize=8.5)
    for text in legend.get_texts():
        text.set_color(SECONDARY_INK)
    axes.set_title(
        "New rules per competition, by survey wave", loc="left", color=INK, fontsize=11, fontweight="bold", pad=36
    )
    axes.text(0, 1.085, plan.subtitles[0], transform=axes.transAxes, color=SECONDARY_INK, fontsize=8.5)
    axes.text(0, 1.03, plan.subtitles[1], transform=axes.transAxes, color=SECONDARY_INK, fontsize=8.5)
    return png(figure, plt)


def render(series: Series, growth: GrowthPlan, rates: RatePlan) -> dict[str, bytes]:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    return dict(zip(FIGURES, (draw_growth(growth, series.fit, plt), draw_rates(rates, plt)), strict=True))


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
    images = render(series, growth, rates)
    folder.mkdir(parents=True, exist_ok=True)
    for name, image in images.items():
        (folder / f"{name}.new").write_bytes(image)
    for name in images:
        os.replace(folder / f"{name}.new", folder / name)
    print(f"wrote {' and '.join(str(folder / name) for name in images)} from commit {series.commit[:7]}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
