#!/usr/bin/env python3
"""Draw the share of guard decisions that matched the independent expectations, before and after the fixes.

Reads corpus_results.tsv next to this file and writes docs/figs/guardrail_audit/corpus_before_after.png.

Usage:
    python3 docs/guardrail_audit/plot_corpus.py
"""

from __future__ import annotations

import csv
from collections import defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "figs" / "guardrail_audit" / "corpus_before_after.png"

SURFACE, TEXT, TEXT_SECONDARY, GRID = "#ffffff", "#191919", "#666666", "#e6e6e6"
BEFORE, AFTER = "#257de0", "#f47230"  # categorical slots 1 and 2 of the reference palette, in fixed order
CONFIRMING, PASSING = {"ask", "deny"}, {"silent", "allow"}
SET_LABELS = {"extra": "extra wrappers (set 2)", "tamper": "guardrail tampering (set 3)"}


def matched(expect: str, outcome: str) -> bool:
    return outcome in (CONFIRMING if expect == "confirm" else PASSING)


def main() -> None:
    totals: dict[str, list[int]] = defaultdict(lambda: [0, 0, 0])
    with (HERE / "corpus_results.tsv").open() as handle:
        for row in csv.DictReader(handle, delimiter="\t"):
            key = row["class"] if row["set"] == "corpus" else SET_LABELS[row["set"]]
            totals[key][0] += 1
            totals[key][1] += matched(row["expect"], row["before"])
            totals[key][2] += matched(row["expect"], row["after"])
    labels = list(totals)[::-1]

    fig, ax = plt.subplots(figsize=(8.6, 6.4), dpi=160)
    fig.patch.set_facecolor(SURFACE)
    ax.set_facecolor(SURFACE)
    for y, label in enumerate(labels):
        n, before, after = totals[label]
        b, a = 100 * before / n, 100 * after / n
        ax.plot([b, a], [y, y], color=GRID, linewidth=2, zorder=1, solid_capstyle="round")
        ax.scatter([b], [y], s=64, color=BEFORE, edgecolor=SURFACE, linewidth=2, zorder=3)
        ax.scatter([a], [y], s=64, color=AFTER, edgecolor=SURFACE, linewidth=2, zorder=4)
        ax.text(108, y, f"{before} to {after} of {n}", va="center", ha="left", fontsize=8.5, color=TEXT_SECONDARY)
    ax.set_yticks(range(len(labels)))
    ax.set_yticklabels(labels, fontsize=9, color=TEXT)
    ax.set_xlim(-4, 104)
    ax.set_xticks([0, 25, 50, 75, 100])
    ax.set_xticklabels(["0%", "25%", "50%", "75%", "100%"], fontsize=8.5, color=TEXT_SECONDARY)
    ax.set_xlabel(
        "decisions that matched the expectation written before reading the guard", fontsize=9, color=TEXT_SECONDARY
    )
    ax.xaxis.grid(True, color=GRID, linewidth=1)
    ax.set_axisbelow(True)
    for side in ("top", "right", "left", "bottom"):
        ax.spines[side].set_visible(False)
    ax.tick_params(length=0)
    handles = [
        plt.Line2D([], [], marker="o", linestyle="", markersize=8, color=BEFORE, label="before (c3e7b9e)"),
        plt.Line2D([], [], marker="o", linestyle="", markersize=8, color=AFTER, label="after (e3f9d70)"),
    ]
    legend = ax.legend(
        handles=handles,
        loc="lower left",
        bbox_to_anchor=(0.0, 1.0),
        ncol=2,
        frameon=False,
        fontsize=9,
        borderaxespad=0.2,
    )
    for text in legend.get_texts():
        text.set_color(TEXT)
    ax.set_title(
        "Guard decisions on 369 audit commands, by class (the 314 in classes were written before reading the guard)",
        fontsize=11,
        color=TEXT,
        loc="left",
        pad=30,
    )
    fig.subplots_adjust(left=0.24, right=0.80, top=0.89, bottom=0.10)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT, facecolor=SURFACE)
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
