#!/usr/bin/env python3
"""Measure how optimistic the nested CV of the ensemble tool is when its members are ordinary K-fold models.

Record this belongs to: docs/guardrail_audit.md
Code it measures: tools/hill_climb.py (hill_climb, nested_oof, blend), scored with competition/metric.py

The nested CV picks fold k's weights on the other folds' out-of-fold (OOF) predictions. With train_on="rest", the
models behind those predictions were trained on fold k's labels, so the labels reach the weights. Each simulated
dataset gives four scores (RMSE, lower is better):

  naive    weights picked and scored on the same OOF rows
  nested   the nested CV as the tool reports it
  clean    the same, but fold k's weights come from inner OOF whose models never saw fold k
  holdout  fresh rows, for the blend a user ships: weights from all OOF rows, members refit on all rows

`nested - holdout` mixes the leak with K-fold pessimism (fold models train on 80% of the rows). To separate them,
the fold models and fold weights behind each CV score are also scored on the fresh rows (the `fresh_*` scores).
Same models, same weights, rows that cannot have leaked:

  leak                nested - fresh_nested
  K-fold pessimism    fresh_naive - holdout  (same weights, members trained on 80% and on 100% of the rows)

Most of the spread in a CV score is label noise in the training rows, which every score on those rows shares.
`clean - fresh_clean` holds that noise and little else: its weights never saw the rows they are scored on, so its
expected squared error is the same on both. The gaps named `*_paired` and `leak` subtract it. `placebo` tests that
zero against a blend with fixed weights, the mean of the weights shipped on the other seeds' datasets.

Usage (the full run takes 55 CPU minutes, 12 to 25 minutes on a shared 10-core machine):
    python3 docs/guardrail_audit/nested_cv_optimism.py
    python3 docs/guardrail_audit/nested_cv_optimism.py --seeds 8 --out /tmp/quick.json --fig /tmp/quick.png
"""

from __future__ import annotations

import argparse
import hashlib
import json
import multiprocessing
import os
import subprocess
import sys
import tempfile
from collections.abc import Callable
from dataclasses import dataclass
from itertools import combinations
from pathlib import Path
from unittest import mock

import numpy as np
import sklearn
from scipy import stats
from sklearn.compose import make_column_transformer
from sklearn.datasets import make_friedman1
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import Ridge
from sklearn.neighbors import KNeighborsRegressor
from sklearn.pipeline import make_pipeline
from sklearn.tree import DecisionTreeRegressor
from threadpoolctl import threadpool_limits

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(ROOT))
import tools.hill_climb as tool  # noqa: E402  the repo root is not on the path when this runs as a script
from competition import metric  # noqa: E402
from utils.folds import FOLD_COL, make_folds  # noqa: E402

OUT = HERE / "nested_cv_optimism_results.json"
FIG = HERE.parent / "figs" / "guardrail_audit" / "nested_cv_optimism.png"

N_FOLDS = 5
HOLDOUT_ROWS = 20_000
ROOT_SEED = 20261228
MEASURED_FILES = ("tools/hill_climb.py", "competition/metric.py", "utils/folds.py")

Preds = dict[str, np.ndarray]
Weights = dict[str, float]


def ordinary_members(seed: int, n_features: int) -> dict:
    return {
        "gbdt": HistGradientBoostingRegressor(
            max_iter=100, learning_rate=0.08, max_leaf_nodes=15, early_stopping=False, random_state=seed
        ),
        "ridge": Ridge(alpha=1.0),
        "knn15": KNeighborsRegressor(n_neighbors=15),
        "deep_tree": DecisionTreeRegressor(random_state=seed),
        "knn1": KNeighborsRegressor(n_neighbors=1),
    }


def memorising_members(seed: int, n_features: int) -> dict:
    """16 one-nearest-neighbour models, each on its own random pair of features.

    The largest leak among pilot settings that stay plausible (pilots used other seeds). 32 members leaked 4.2% where
    16 leaked 3.7%, so this is near the worst for 100 rows but not a bound.
    """
    rng = np.random.default_rng(seed)
    pairs = [rng.choice(n_features, size=2, replace=False) for _ in range(16)]
    return {
        f"knn1_{i:02d}": make_pipeline(
            make_column_transformer(("passthrough", pair)), KNeighborsRegressor(n_neighbors=1)
        )
        for i, pair in enumerate(pairs)
    }


@dataclass(frozen=True)
class Config:
    key: str
    label: str
    stream: int  # separates the random streams of the configurations
    seeds: int
    n_train: int
    n_features: int
    noise_sd: float  # the signal (Friedman 1) has a standard deviation of about 4.9
    members: Callable[[int, int], dict]


CONFIGS = (
    Config("ordinary_500", "Ordinary members, 500 rows", 1, 500, 500, 10, 5.0, ordinary_members),
    Config("ordinary_5000", "Ordinary members, 5,000 rows", 2, 200, 5_000, 10, 5.0, ordinary_members),
    Config("low_noise_500", "Ordinary members, 500 rows, low noise", 3, 200, 500, 10, 1.0, ordinary_members),
    Config("adversarial_100", "Adversarial: 16 memorising members, 100 rows", 4, 300, 100, 8, 5.0, memorising_members),
)


def rmse(y: np.ndarray, pred: np.ndarray) -> float:
    return metric.score(y[:, 0], pred[:, 0])


def pick_weights(y: np.ndarray, preds: Preds) -> tuple[Weights, float]:
    weights, score, _ = tool.hill_climb(y, preds, metric.score, metric.GREATER_IS_BETTER)
    return weights, score


def nested_with_weights(y: np.ndarray, folds: np.ndarray, preds: Preds) -> tuple[np.ndarray, list[Weights]]:
    """Run the tool's nested_oof and keep the per-fold weights, which it does not return."""
    kept: list[Weights] = []
    original = tool.hill_climb

    def recording(*args, **kwargs):
        result = original(*args, **kwargs)
        kept.append(result[0])
        return result

    with mock.patch.object(tool, "hill_climb", recording):
        blended = tool.nested_oof(y, folds, preds, metric.score, metric.GREATER_IS_BETTER)
    return blended, kept


def nested_from_inner(
    y: np.ndarray, folds: np.ndarray, oof: Preds, inner: list[Preds]
) -> tuple[np.ndarray, list[Weights]]:
    """nested_oof with a separate OOF table per outer fold: inner[k] picks fold k's weights, oof[fold k] is scored.

    The tool takes one OOF table for all folds, so this loop is the only part not run by the tool itself.
    With inner[k] = oof for every k it must return what nested_oof returns (checked on the first seed).
    """
    blended, kept = np.full_like(y, np.nan), []
    for k in range(N_FOLDS):
        other, own = folds != k, folds == k
        weights, _ = pick_weights(y[other], {m: p[other] for m, p in inner[k].items()})
        blended[own] = tool.blend({m: p[own] for m, p in oof.items()}, weights)
        kept.append(weights)
    return blended, kept


def simulate(config: Config, seed: int) -> dict:
    """Draw one dataset, train every member on it, and return the scores."""
    train_rng, fresh_rng, model_rng = (
        np.random.default_rng(s) for s in np.random.SeedSequence([ROOT_SEED, config.stream, seed]).spawn(3)
    )
    model_seed = int(model_rng.integers(2**31))

    def draw(rows: int, rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray]:
        x, signal = make_friedman1(rows, n_features=config.n_features, noise=0.0, random_state=int(rng.integers(2**32)))
        return x, (signal + rng.normal(scale=config.noise_sd, size=rows))[:, None]

    x, y = draw(config.n_train, train_rng)
    x_fresh, y_fresh = draw(HOLDOUT_ROWS, fresh_rng)
    folds = make_folds(np.arange(config.n_train), n_splits=N_FOLDS, seed=model_seed)[FOLD_COL].to_numpy()

    def fit_predict(rows: np.ndarray, *targets: np.ndarray) -> list[Preds]:
        models = config.members(model_seed, config.n_features)
        for model in models.values():
            model.fit(x[rows], y[rows, 0])
        return [{m: model.predict(t)[:, None] for m, model in models.items()} for t in targets]

    names = list(config.members(model_seed, config.n_features))
    oof: Preds = {m: np.full_like(y, np.nan) for m in names}
    inner: list[Preds] = [{m: np.full_like(y, np.nan) for m in names} for _ in range(N_FOLDS)]
    fresh_by_fold: list[Preds] = []
    for k in range(N_FOLDS):
        own, fresh = fit_predict(folds != k, x[folds == k], x_fresh)
        fresh_by_fold.append(fresh)
        for m in names:
            oof[m][folds == k] = own[m]
    # A model that skips folds a and b gives fold b's inner OOF for outer fold a, and the reverse.
    for a, b in combinations(range(N_FOLDS), 2):
        on_a, on_b = fit_predict((folds != a) & (folds != b), x[folds == a], x[folds == b])
        for m in names:
            inner[a][m][folds == b] = on_b[m]
            inner[b][m][folds == a] = on_a[m]
    (fresh_refit,) = fit_predict(np.ones(config.n_train, dtype=bool), x_fresh)

    shipped, naive = pick_weights(y, oof)
    nested, nested_weights = nested_with_weights(y, folds, oof)
    clean, clean_weights = nested_from_inner(y, folds, oof, inner)
    if seed == 0:
        replay, replay_weights = nested_from_inner(y, folds, oof, [oof] * N_FOLDS)
        assert np.array_equal(replay, nested) and replay_weights == nested_weights

    fold_share = np.bincount(folds, minlength=N_FOLDS) / config.n_train

    def fresh_score(weights_by_fold: list[Weights]) -> float:
        """Score each fold's blend on the fresh rows, pooled over folds the way the CV pools its rows."""
        squares = [rmse(y_fresh, tool.blend(p, w)) ** 2 for p, w in zip(fresh_by_fold, weights_by_fold, strict=True)]
        return float(np.sqrt(fold_share @ squares))

    def error_products(y_true: np.ndarray, preds: Preds) -> np.ndarray:
        """Mean products of member errors. A blend with weights w (sum 1) has squared RMSE w @ products @ w."""
        errors = np.hstack([preds[m] for m in names]) - y_true
        return errors.T @ errors / len(errors)

    member_oof = {m: rmse(y, oof[m]) for m in names}
    best = min(member_oof, key=member_oof.__getitem__)
    return {
        "naive": naive,
        "nested": rmse(y, nested),
        "clean": rmse(y, clean),
        "holdout": rmse(y_fresh, tool.blend(fresh_refit, shipped)),
        "fresh_naive": fresh_score([shipped] * N_FOLDS),
        "fresh_nested": fresh_score(nested_weights),
        "fresh_clean": fresh_score(clean_weights),
        "best_member_cv": member_oof[best],
        "best_member_holdout": rmse(y_fresh, fresh_refit[best]),
        "weights": shipped,
        "member_oof": member_oof,
        "products_cv": error_products(y, oof),
        "products_fresh": sum(f * error_products(y_fresh, p) for f, p in zip(fold_share, fresh_by_fold, strict=True)),
        "digests": [hashlib.sha256(a.tobytes()).hexdigest() for a in (x, y, x_fresh, y_fresh)],
    }


def _worker(config: Config, seeds: list[int], conn) -> None:
    with threadpool_limits(limits=1):
        conn.send([simulate(config, s) for s in seeds])
    conn.close()


def run(config: Config, n_seeds: int, jobs: int) -> list[dict]:
    """Spread the seeds over plain processes and pipes (process pools need semaphores, which some sandboxes deny)."""
    context = multiprocessing.get_context("spawn")
    started = []
    for j in range(jobs):
        receive, send = context.Pipe(duplex=False)
        process = context.Process(target=_worker, args=(config, list(range(n_seeds))[j::jobs], send))
        process.start()
        send.close()
        started.append((process, receive))
    rows: list = [None] * n_seeds
    for j, (process, receive) in enumerate(started):
        rows[j::jobs] = receive.recv()
        process.join()
    return rows


def summarise(config: Config, rows: list[dict]) -> dict:
    s = {key: np.array([r[key] for r in rows]) for key, value in rows[0].items() if isinstance(value, float)}
    row_noise = s["clean"] - s["fresh_clean"]
    shipped = np.array([list(r["weights"].values()) for r in rows])
    others = (shipped.sum(axis=0) - shipped) / (len(rows) - 1)  # row i: mean weights without seed i
    fixed_noise = np.array(
        [
            np.sqrt(w @ r["products_cv"] @ w) - np.sqrt(w @ r["products_fresh"] @ w)
            for w, r in zip(others, rows, strict=True)
        ]
    )
    gaps = {
        "naive_minus_holdout": s["naive"] - s["holdout"],
        "naive_minus_clean": s["naive"] - s["clean"],
        "nested_minus_holdout": s["nested"] - s["holdout"],
        "nested_minus_clean": s["nested"] - s["clean"],
        "naive_minus_holdout_paired": s["naive"] - s["holdout"] - row_noise,
        "nested_minus_holdout_paired": s["nested"] - s["holdout"] - row_noise,
        "leak": s["nested"] - s["fresh_nested"] - row_noise,
        "leak_unpaired": s["nested"] - s["fresh_nested"],
        "naive_optimism": s["naive"] - s["fresh_naive"] - row_noise,
        "kfold_pessimism": s["fresh_naive"] - s["holdout"],
        "weight_quality_nested_minus_clean": s["fresh_nested"] - s["fresh_clean"],
        "placebo": row_noise - fixed_noise,
        "ensemble_gain_fresh_rows": s["best_member_holdout"] - s["holdout"],
        "ensemble_gain_nested_cv": s["best_member_cv"] - s["nested"],
        "ensemble_gain_clean_cv": s["best_member_cv"] - s["clean"],
    }
    holdout = float(s["holdout"].mean())
    t = stats.t.ppf(0.975, len(rows) - 1)

    def describe(gap: np.ndarray) -> dict:
        mean, half = float(gap.mean()), float(t * gap.std(ddof=1) / np.sqrt(len(gap)))
        ci = [mean - half, mean + half]
        return {
            "rmse": round(mean, 6),
            "rmse_ci95": [round(v, 6) for v in ci],
            "pct_of_holdout": round(100 * mean / holdout, 4),
            "pct_ci95": [round(100 * v / holdout, 4) for v in ci],
            "pct_sd_across_seeds": round(100 * float(gap.std(ddof=1)) / holdout, 4),
        }

    members = list(rows[0]["weights"])
    fresh_better = s["holdout"] < s["best_member_holdout"]
    return {
        "label": config.label,
        "seeds": len(rows),
        "n_train": config.n_train,
        "n_features": config.n_features,
        "noise_sd": config.noise_sd,
        "holdout_rows": HOLDOUT_ROWS,
        "holdout_rmse_mean": round(holdout, 6),
        "gaps": {name: describe(gap) for name, gap in gaps.items()},
        "blend_adopted_but_worse_than_best_member_share": {
            cv: round(float(((s[cv] < s["best_member_cv"]) & ~fresh_better).mean()), 4) for cv in ("nested", "clean")
        },
        "members": {
            m: {
                "mean_shipped_weight": round(float(np.mean([r["weights"][m] for r in rows])), 4),
                "mean_oof_rmse": round(float(np.mean([r["member_oof"][m] for r in rows])), 4),
            }
            for m in members
        },
    }


def draw_figure(results: dict, path: Path) -> None:
    """One panel per gap, one row per configuration, on one shared percent axis."""
    with tempfile.TemporaryDirectory() as cache:  # the default matplotlib folder may not be writable
        os.environ["MPLCONFIGDIR"] = cache
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        surface, text, secondary, grid, hue = "#ffffff", "#191919", "#666666", "#e6e6e6", "#257de0"
        panels = (
            ("naive_minus_holdout_paired", "Naive CV − holdout", "weights scored on their own rows"),
            ("nested_minus_holdout_paired", "Nested CV − holdout", "the leak plus K-fold pessimism"),
            ("nested_minus_clean", "Nested CV − clean CV", "against the reviewers' remedy, same rows"),
        )
        configs = list(results["configs"].values())[::-1]
        fig, axes = plt.subplots(1, len(panels), figsize=(12.5, 4.2), dpi=160, sharex=True, sharey=True)
        fig.patch.set_facecolor(surface)
        for ax, (gap, title, note) in zip(axes, panels, strict=True):
            ax.set_facecolor(surface)
            ax.axvline(0, color=secondary, linewidth=1, zorder=1)
            for y, config in enumerate(configs):
                value, (low, high) = config["gaps"][gap]["pct_of_holdout"], config["gaps"][gap]["pct_ci95"]
                ax.plot([low, high], [y, y], color=hue, linewidth=2, zorder=2, solid_capstyle="round")
                ax.scatter([value], [y], s=50, color=hue, edgecolor=surface, linewidth=1.5, zorder=3)
                label = f"{value:+.2f}% [{low:+.2f}, {high:+.2f}]".replace("-", "−")
                ax.annotate(
                    label,
                    (value, y),
                    xytext=(0, 9),
                    textcoords="offset points",
                    ha="center",
                    fontsize=8,
                    color=text,
                    bbox={"facecolor": surface, "edgecolor": "none", "pad": 1},
                )
            ax.set_title(title, fontsize=10.5, color=text, loc="left", pad=20)
            ax.text(0, 1.03, note, transform=ax.transAxes, fontsize=8.5, color=secondary)
            ax.xaxis.grid(True, color=grid, linewidth=1)
            ax.set_axisbelow(True)
            ax.tick_params(length=0, labelsize=8.5, labelcolor=secondary)
            ax.xaxis.set_major_formatter(lambda v, _: f"{v:+.0f}%".replace("-", "−") if v else "0%")
            for side in ax.spines.values():
                side.set_visible(False)
        axes[0].set_yticks(range(len(configs)))
        axes[0].set_yticklabels([f"{c['label']}\n(n={c['seeds']} seeds)" for c in configs], fontsize=9, color=text)
        axes[0].set_ylim(-0.5, len(configs) - 0.35)
        ends = [end for config in configs for gap, _, _ in panels for end in config["gaps"][gap]["pct_ci95"]]
        axes[0].set_xlim(min(ends) - 7, max(ends) + 5)  # room for the centred labels
        fig.supxlabel(
            "Gap in percent of holdout RMSE, mean and 95% interval, with shared label noise removed. "
            "Below 0, the CV looks better than it should.",
            fontsize=9,
            color=secondary,
        )
        fig.tight_layout()
        path.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(path, facecolor=surface)
    print(f"wrote {path}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--seeds", type=int, help="seeds per configuration (default: the full-run counts in CONFIGS)")
    parser.add_argument("--jobs", type=int, default=max(1, (os.cpu_count() or 2) - 2))
    parser.add_argument("--only", nargs="+", choices=[c.key for c in CONFIGS], help="run only these configurations")
    parser.add_argument("--out", type=Path, default=OUT)
    parser.add_argument("--fig", type=Path, default=FIG)
    parser.add_argument("--plot-only", action="store_true", help="redraw the figure from --out without simulating")
    args = parser.parse_args()
    if args.plot_only:
        draw_figure(json.loads(args.out.read_text(encoding="utf-8")), args.fig)
        return

    commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True, check=True)
    results: dict = {
        "record": "docs/guardrail_audit.md",
        "git_commit": commit.stdout.strip(),
        "measured_files_sha256": {f: hashlib.sha256((ROOT / f).read_bytes()).hexdigest() for f in MEASURED_FILES},
        "versions": {"numpy": np.__version__, "scikit-learn": sklearn.__version__},
        "root_seed": ROOT_SEED,
        "n_folds": N_FOLDS,
        "gap_sign": "negative = the CV looks better than it should",
        "configs": {},
    }
    digests: list[str] = []
    for config in CONFIGS:
        if args.only and config.key not in args.only:
            continue
        n_seeds = args.seeds or config.seeds
        rows = run(config, n_seeds, min(args.jobs, n_seeds))
        digests += [d for r in rows for d in r["digests"]]
        assert len(set(digests)) == len(digests), "two simulated datasets share data"
        results["configs"][config.key] = summary = summarise(config, rows)
        print(f"{config.label}: n={len(rows)} seeds, holdout RMSE {summary['holdout_rmse_mean']:.4f}")
        for name, gap in summary["gaps"].items():
            low, high = gap["pct_ci95"]
            print(f"  {name:<34} {gap['pct_of_holdout']:+.3f}%  [{low:+.3f}, {high:+.3f}]", flush=True)
    results["distinct_data_arrays"] = len(set(digests))
    args.out.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {args.out}")
    draw_figure(results, args.fig)


if __name__ == "__main__":
    main()
