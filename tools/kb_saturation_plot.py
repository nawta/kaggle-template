#!/usr/bin/env python3
"""Draw the two figures of the saturation record from a table that kb_saturation.py printed.

Design: docs/kaggle_kb_saturation.md (the figures of experiments 1 and 2).
Related: tools/kb_saturation.py prints the table; this script only reads a saved copy of it,
so a figure always shows the numbers of the commit that the table names in its first line.

Usage:
    python3 tools/kb_saturation_plot.py docs/kaggle_kb_saturation/series_<commit>.tsv docs/figs/kaggle_kb_saturation

Writes rules_growth.png and rules_per_competition.png into the folder. Needs matplotlib.
"""

from __future__ import annotations

import csv
import re
import sys
from dataclasses import dataclass
from pathlib import Path

STOP_LINE = 1 / 3
FIRST_WAVE_OF_THE_RATE_FIGURE = 3

SURFACE = "#ffffff"
INK = "#191919"
SECONDARY_INK = "#666666"
GRID = "#e7e7e7"
AXIS = "#c2c2c2"
BLUE = "#257de0"
ORANGE = "#f47230"

FIT = re.compile(r"rules = ([0-9.]+) \* competitions \*\* ([0-9.]+)")


@dataclass
class Series:
    commit: str
    rows: list[dict[str, float | None]]
    fit: tuple[float, float] | None


@dataclass
class UpdateRate:
    first_wave: int
    last_wave: int
    created_per_competition: float


def read_series(path: Path) -> Series:
    lines = path.read_text(encoding="utf-8").splitlines()
    notes = [line for line in lines if line.startswith("#")]
    table = [line for line in lines if line and not line.startswith("#")]
    commit = next((n.split()[2] for n in notes if n.startswith("# commit ")), "")
    fit = next((m for m in map(FIT.search, notes) if m), None)
    rows = [
        {name: float(cell) if cell else None for name, cell in row.items()}
        for row in csv.DictReader(table, delimiter="\t")
    ]
    if not rows or "rules_per_competition" not in rows[0]:
        raise ValueError(f"{path}: not a table of kb_saturation.py")
    return Series(commit, rows, (float(fit[1]), float(fit[2])) if fit else None)


def update_rates(rows: list[dict[str, float | None]]) -> list[UpdateRate]:
    """One entry per pattern update: the waves it read and the rules it created per competition."""
    rates: list[UpdateRate] = []
    waves_of: dict[float, list[int]] = {}
    for row in rows:
        if row["update"] is not None:
            waves_of.setdefault(row["update"], []).append(int(row["wave"]))
    for row in rows:
        if row["created_per_competition"] is not None:
            waves = waves_of[row["update"]]
            rates.append(UpdateRate(min(waves), max(waves), row["created_per_competition"]))
    return rates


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


def titles(axes, title: str, subtitle: str) -> None:
    axes.set_title(title, loc="left", color=INK, fontsize=11, fontweight="bold", pad=22)
    axes.text(0, 1.03, subtitle, transform=axes.transAxes, color=SECONDARY_INK, fontsize=8.5)


def draw_growth(series: Series, path: Path, plt) -> None:
    """Experiment 1: running total of rules against the running total of competitions."""
    counted = [r for r in series.rows if r["cum_rules"] is not None]
    xs = [r["cum_competitions"] for r in counted]
    ys = [r["cum_rules"] for r in counted]
    figure, axes = styled_axes(plt, 6.4, 4.0)
    if series.fit:
        a, b = series.fit
        grid = [xs[0] + (xs[-1] - xs[0]) * i / 200 for i in range(201)]
        axes.plot(grid, [a * x**b for x in grid], color=SECONDARY_INK, linewidth=1.5, dashes=(6, 4))
        axes.annotate(
            f"power law {a:.2f} x N^{b:.3f}",
            (grid[120], a * grid[120] ** b),
            xytext=(8, -16),
            textcoords="offset points",
            color=SECONDARY_INK,
            fontsize=8.5,
        )
    axes.plot(xs, ys, color=BLUE, linewidth=2, marker="o", markersize=7, markeredgecolor=SURFACE, markeredgewidth=1.5)
    axes.annotate(
        f"{ys[-1]:.0f} rules after wave {counted[-1]['wave']:.0f}",
        (xs[-1], ys[-1]),
        xytext=(-4, -18),
        textcoords="offset points",
        ha="right",
        color=INK,
        fontsize=9,
    )
    axes.set_xlim(0, xs[-1] * 1.04)
    axes.set_ylim(0, ys[-1] * 1.12)
    axes.set_xlabel("competitions surveyed (running total)", color=SECONDARY_INK, fontsize=9)
    axes.set_ylabel("rules with two or more competitions (running total)", color=SECONDARY_INK, fontsize=9)
    titles(axes, "Rules against competitions surveyed", f"one dot per survey wave; table at commit {series.commit[:7]}")
    figure.tight_layout()
    figure.savefig(path, facecolor=SURFACE)
    plt.close(figure)


def draw_rates(series: Series, path: Path, plt) -> None:
    """Experiment 2: new rules per competition by wave, against the line of the stop rule."""
    first = FIRST_WAVE_OF_THE_RATE_FIGURE
    shown = [r for r in series.rows if r["wave"] >= first and r["rules_per_competition"] is not None]
    hidden = [r for r in series.rows if r["wave"] < first and r["rules_per_competition"] is not None]
    last_wave = max(r["wave"] for r in series.rows)
    figure, axes = styled_axes(plt, 7.2, 4.2)
    axes.axhline(STOP_LINE, color=SECONDARY_INK, linewidth=1.5, dashes=(6, 4))
    axes.text(
        last_wave + 1.5, STOP_LINE + 0.015, "stop line 0.33", color=SECONDARY_INK, fontsize=8.5, ha="right", va="bottom"
    )
    rates = [u for u in update_rates(series.rows) if u.last_wave >= first]
    for index, update in enumerate(rates):
        axes.plot(
            [max(update.first_wave, first), update.last_wave],
            [update.created_per_competition] * 2,
            color=ORANGE,
            linewidth=2,
            solid_capstyle="round",
            label="created by the pattern update of these waves" if index == 0 else None,
        )
    axes.plot(
        [u.last_wave for u in rates],
        [u.created_per_competition for u in rates],
        linestyle="none",
        marker="s",
        markersize=7,
        color=ORANGE,
        markeredgecolor=SURFACE,
        markeredgewidth=1.5,
    )
    axes.plot(
        [r["wave"] for r in shown],
        [r["rules_per_competition"] for r in shown],
        color=BLUE,
        linewidth=2,
        marker="o",
        markersize=7,
        markeredgecolor=SURFACE,
        markeredgewidth=1.5,
        label="reached a second competition in this wave",
    )
    for row in shown[-2:]:
        axes.annotate(
            f"{row['rules_per_competition']:.2f}",
            (row["wave"], row["rules_per_competition"]),
            xytext=(0, -15),
            textcoords="offset points",
            ha="center",
            color=INK,
            fontsize=9,
        )
    for update in rates[-2:]:
        axes.annotate(
            f"{update.created_per_competition:.2f}",
            (update.last_wave, update.created_per_competition),
            xytext=(0, 9),
            textcoords="offset points",
            ha="center",
            color=INK,
            fontsize=9,
        )
    top = max([r["rules_per_competition"] for r in shown] + [u.created_per_competition for u in rates])
    axes.set_ylim(0, top * 1.18)
    axes.set_xlim(first - 0.5, last_wave + 1.6)
    axes.set_xticks(range(first, int(last_wave) + 1))
    axes.set_xlabel("survey wave", color=SECONDARY_INK, fontsize=9)
    axes.set_ylabel("new rules per competition with a checked insight", color=SECONDARY_INK, fontsize=9)
    legend = axes.legend(loc="upper right", frameon=False, fontsize=8.5)
    for text in legend.get_texts():
        text.set_color(SECONDARY_INK)
    earlier = ", ".join(f"{r['rules_per_competition']:.2f}" for r in hidden)
    titles(
        axes,
        "New rules per competition, by survey wave",
        f"waves 0 to {first - 1} are above this range ({earlier}); table at commit {series.commit[:7]}",
    )
    figure.tight_layout()
    figure.savefig(path, facecolor=SURFACE)
    plt.close(figure)


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(__doc__.strip(), file=sys.stderr)
        return 2
    table, folder = Path(argv[0]), Path(argv[1])
    try:
        series = read_series(table)
    except (OSError, ValueError, KeyError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    folder.mkdir(parents=True, exist_ok=True)
    draw_growth(series, folder / "rules_growth.png", plt)
    draw_rates(series, folder / "rules_per_competition.png", plt)
    print(
        f"wrote {folder / 'rules_growth.png'} and {folder / 'rules_per_competition.png'} from commit {series.commit[:7]}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
