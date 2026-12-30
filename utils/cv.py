"""共有 fold を使った交差検証ループと、OOF の完全性チェック。

設計ドキュメント: docs/agentic_kaggle.md（「CV ループと OOF」）
関連: utils/folds.py（fold 表）, competition/metric.py（指標）, utils/artifacts.py（保存）,
      tests/test_cv.py

エージェントに任せた実験で実際に起きた失敗を、コードの検査で止めるための層:
  - 行が黙って落ちて OOF が短くなる          → 予測の行数と NaN を fold ごとに検査
  - 一部の fold だけ回した結果を全体として報告 → is_partial を立て、集計側で別扱いにする
  - 実験ごとに違う指標で評価する              → 既定で competition/metric.py を使う
  - 行を絞ったあと fold と行がずれる           → fold は id で突き合わせてから渡す（utils/folds.py）
  - 正解の欠損や計算不能な指標で NaN が出る     → スコアが有限でなければ止める
"""

from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from utils.folds import TRAIN_ONLY
from utils.seed import seed_everything


class CVError(RuntimeError):
    """CV ループの中で不整合が見つかったときのエラー。握りつぶさずに止める。"""


@dataclass
class CVResult:
    """交差検証の結果。配列は oof / test_pred、要約は to_dict() で取り出す。"""

    oof: np.ndarray
    test_pred: np.ndarray | None
    fold_scores: dict[int, float]
    cv_score: float
    used_folds: list[int]
    all_folds: list[int]
    n_rows: int
    n_scored: int
    metric_name: str
    greater_is_better: bool
    elapsed_sec: float
    fold_elapsed_sec: dict[int, float] = field(default_factory=dict)
    train_on: str = "rest"
    target_dtype: str = ""  # 採点した正解の型（target_dtype() の値）。oof.csv から同じ条件で採点し直すために残す

    @property
    def is_partial(self) -> bool:
        """全 fold を回していないとき True。partial のスコアは他の実験と比較しない。"""
        return set(self.used_folds) != set(self.all_folds)

    @property
    def fold_mean(self) -> float:
        return float(np.mean(list(self.fold_scores.values())))

    @property
    def fold_std(self) -> float:
        return float(np.std(list(self.fold_scores.values())))

    def to_dict(self) -> dict:
        return {
            "score": self.cv_score,
            "fold_scores": {str(k): v for k, v in self.fold_scores.items()},
            "fold_mean": self.fold_mean,
            "fold_std": self.fold_std,
            "used_folds": self.used_folds,
            "all_folds": self.all_folds,
            "is_partial": self.is_partial,
            "n_rows": self.n_rows,
            "n_scored": self.n_scored,
            "train_on": self.train_on,
            "target_dtype": self.target_dtype or None,
        }


def target_dtype(y) -> str:
    """正解の型の名前（"float32"、"int64"、文字列のラベルは "str" など）。"""
    values = np.asarray(y)
    if values.dtype.kind == "U" or (values.dtype == object and all(isinstance(v, str) for v in values.ravel())):
        return "str"
    return values.dtype.name


def _default_metric():
    from competition import metric

    return metric.score, metric.METRIC_NAME, metric.GREATER_IS_BETTER


def run_cv(
    y,
    folds,
    fit_predict: Callable,
    *,
    metric_fn: Callable | None = None,
    metric_name: str | None = None,
    greater_is_better: bool | None = None,
    use_folds=None,
    train_on: str = "rest",
    seed: int | None = None,
    logger=None,
) -> CVResult:
    """fold ごとに `fit_predict` を呼び、OOF とスコアをまとめて返す。

    Args:
        y: 目的変数。shape は (n,) または (n, k)。
        folds: 各行の fold 番号。y と同じ並び（utils.folds.align_folds で id から作る）。
        fit_predict: `(train_idx, valid_idx, fold) -> valid_pred` または
            `-> (valid_pred, test_pred)`。valid_pred は valid_idx と同じ行数・同じ並び。
        metric_fn: 省略時は competition/metric.py の `score`。
        use_folds: 回す fold の番号（デバッグ用）。省略時は全 fold。
        train_on: "rest" は検証 fold 以外の全行で学習。"past" は番号の小さい fold と
            fold=-1 の行だけで学習する（fold を時間順に振った時系列用）。
        seed: 指定すると、fold k の学習の直前に乱数を `seed + k` で固定する。
            1つの fold だけ回した結果が、全 fold を回したときの同じ fold の結果と一致する。

    スコアは fold スコアの平均ではなく、検証済みの全行の OOF をまとめて計算する。
    """
    if metric_fn is None:
        metric_fn, default_name, default_gib = _default_metric()
        metric_name = metric_name or default_name
        greater_is_better = default_gib if greater_is_better is None else greater_is_better
    metric_name = metric_name or getattr(metric_fn, "__name__", "metric")
    if greater_is_better is None:
        raise CVError("metric_fn を渡すときは greater_is_better も指定してください")
    if train_on not in ("rest", "past"):
        raise CVError(f"train_on は 'rest' か 'past' です: {train_on!r}")

    y = np.asarray(y)
    if y.ndim == 2 and y.shape[1] == 1:
        # (n, 1) の正解は (n,) として扱う。予測が (n,) のとき、形を確かめない指標だと
        # 引き算が (n, n) に広がって別の値になるため（下の検査と合わせて、どちら向きでも起きない）
        y = y[:, 0]
    folds = np.asarray(folds)
    n = len(y)
    y_is_numeric = np.issubdtype(y.dtype, np.number) or np.issubdtype(y.dtype, np.bool_)
    if folds.shape != (n,):
        raise CVError(f"folds の shape {folds.shape} が y の行数 {n} と合いません")
    if not np.issubdtype(folds.dtype, np.integer):
        raise CVError(f"folds は整数配列にしてください: dtype={folds.dtype}")
    all_folds = sorted(int(f) for f in np.unique(folds) if f != TRAIN_ONLY)
    if len(all_folds) < 2:
        raise CVError(f"検証 fold が2つ以上必要です: {all_folds}")
    used = all_folds if use_folds is None else sorted({int(f) for f in use_folds})
    unknown = set(used) - set(all_folds)
    if unknown:
        raise CVError(f"use_folds に存在しない fold があります: {sorted(unknown)}（存在: {all_folds}）")
    if not used:
        raise CVError("use_folds が空です")

    scored = np.isin(folds, used)
    if y_is_numeric:
        bad = int((~np.isfinite(y[scored].astype(float))).sum())
    else:  # 文字列などのラベル。None や NaN が混ざっていないかを見る
        bad = int(np.asarray(pd.isna(y[scored])).sum())
    if bad:
        raise CVError(f"正解に NaN/inf（欠損）が {bad} 個あります。欠損のある行をどう扱うかを決めてから渡してください")

    started = time.time()
    oof: np.ndarray | None = None
    test_preds: list[np.ndarray] = []
    fold_scores: dict[int, float] = {}
    fold_elapsed: dict[int, float] = {}
    index = np.arange(n)

    for fold in used:
        fold_started = time.time()
        valid_idx = index[folds == fold]
        if train_on == "rest":
            train_idx = index[folds != fold]
        else:
            train_idx = index[(folds < fold)]
        if len(train_idx) == 0:
            raise CVError(
                f"fold {fold} の学習データが0行です。train_on='past' のときは最初のブロックを fold=-1 にしてください"
            )

        if seed is not None:
            seed_everything(int(seed) + int(fold))
        out = fit_predict(train_idx, valid_idx, fold)
        valid_pred, test_pred = out if isinstance(out, tuple) else (out, None)
        valid_pred = np.asarray(valid_pred, dtype=float)
        if valid_pred.shape[0] != len(valid_idx):
            raise CVError(
                f"fold {fold}: 予測が {valid_pred.shape[0]} 行ですが、検証データは {len(valid_idx)} 行です。"
                "前処理で行が落ちていないか確認してください（黙って行を捨てない）"
            )
        if not np.isfinite(valid_pred).all():
            raise CVError(f"fold {fold}: 予測に NaN/inf が {int((~np.isfinite(valid_pred)).sum())} 個あります")
        if y.ndim == 1 and valid_pred.ndim == 2 and valid_pred.shape[1] == 1:
            raise CVError(
                f"fold {fold}: 正解は1次元ですが、予測の shape が {valid_pred.shape} です。"
                "予測を1次元（ravel）にして返してください（形の違いは、指標によっては黙って誤ったスコアになります）"
            )

        if oof is None:
            oof = np.full((n, *valid_pred.shape[1:]), np.nan, dtype=float)
        elif oof.shape[1:] != valid_pred.shape[1:]:
            raise CVError(f"fold {fold}: 予測の列数が他の fold と違います: {valid_pred.shape[1:]} vs {oof.shape[1:]}")
        oof[valid_idx] = valid_pred

        if test_pred is not None:
            test_pred = np.asarray(test_pred, dtype=float)
            if not np.isfinite(test_pred).all():
                raise CVError(f"fold {fold}: テスト予測に NaN/inf があります")
            if test_preds and test_preds[0].shape != test_pred.shape:
                raise CVError(f"fold {fold}: テスト予測の shape が他の fold と違います")
            test_preds.append(test_pred)
        elif test_preds:
            raise CVError(f"fold {fold}: 他の fold はテスト予測を返しましたが、この fold は返していません")

        fold_scores[fold] = float(metric_fn(y[valid_idx], valid_pred))
        if not np.isfinite(fold_scores[fold]):
            raise CVError(
                f"fold {fold}: スコアが {fold_scores[fold]} です。この fold の正解の分布"
                "（片方のクラスしか無いなど）と指標の計算を確認してください"
            )
        fold_elapsed[fold] = time.time() - fold_started
        if logger is not None:
            logger.info(
                f"fold {fold}: {metric_name}={fold_scores[fold]:.6g} "
                f"(train={len(train_idx)}, valid={len(valid_idx)}, {fold_elapsed[fold]:.1f}s)"
            )

    assert oof is not None
    row_done = np.isfinite(oof.reshape(n, -1)).all(axis=1)
    if not row_done[scored].all():
        raise CVError(f"OOF に未予測の行が {int((~row_done[scored]).sum())} 行あります")
    if row_done[~scored].any():
        raise CVError("検証していない fold の行に予測が入っています（インデックスのずれを確認してください）")
    if test_preds and len(test_preds) != len(used):
        raise CVError("テスト予測を返した fold と返していない fold が混ざっています")

    cv_score = float(metric_fn(y[scored], oof[scored]))
    if not np.isfinite(cv_score):
        raise CVError(f"CV スコアが {cv_score} です（正解の欠損や指標の計算を確認してください）")
    result = CVResult(
        oof=oof,
        test_pred=np.mean(test_preds, axis=0) if test_preds else None,
        fold_scores=fold_scores,
        cv_score=cv_score,
        used_folds=used,
        all_folds=all_folds,
        n_rows=n,
        n_scored=int(scored.sum()),
        metric_name=metric_name,
        greater_is_better=bool(greater_is_better),
        elapsed_sec=time.time() - started,
        fold_elapsed_sec=fold_elapsed,
        train_on=train_on,
        target_dtype=target_dtype(y),
    )
    if logger is not None:
        tag = "（一部の fold のみ・比較不可）" if result.is_partial else ""
        logger.info(
            f"CV {metric_name}={cv_score:.6g}{tag} "
            f"fold平均={result.fold_mean:.6g} ± {result.fold_std:.6g} ({result.elapsed_sec:.1f}s)"
        )
    return result
