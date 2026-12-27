"""コンペ評価指標の唯一の実装（single source of truth）。

設計ドキュメント: docs/agentic_kaggle.md（「評価コードの凍結」）
関連: utils/cv.py（CV スコアの計算）, tools/hill_climb.py（アンサンブル）,
      tools/evaluator_lock.py（凍結と検証）, tests/test_metric.py（手計算との一致）

使い方:
  1. コンペ開始時に `score` を公式の評価指標に置き換える。
  2. tests/test_metric.py の期待値を、公式の説明から手計算した値に更新する。
  3. `make freeze REASON="..."` で凍結する。以降、スコアを上げる目的で書き換えない。

CV・アンサンブル・レポートはすべてここを呼ぶ。別の場所に指標を書かないこと
（「balanced accuracy のコンペで accuracy を最適化していた」事故を防ぐため）。
"""

from __future__ import annotations

import numpy as np

# TODO(competition): コンペの指標に合わせて3つとも書き換える
METRIC_NAME = "rmse"
GREATER_IS_BETTER = False


def score(y_true, y_pred) -> float:
    """コンペ指標を計算する。テンプレートの既定は RMSE。"""
    true = np.asarray(y_true, dtype=float)
    pred = np.asarray(y_pred, dtype=float)
    if true.shape != pred.shape:
        raise ValueError(f"shape が一致しません: y_true={true.shape}, y_pred={pred.shape}")
    if true.size == 0:
        raise ValueError("空の配列は評価できません")
    if not np.isfinite(pred).all():
        raise ValueError("y_pred に NaN または inf が含まれています")
    if not np.isfinite(true).all():
        raise ValueError("y_true に NaN または inf が含まれています")
    return float(np.sqrt(np.mean((true - pred) ** 2)))


def is_improvement(new: float, old: float, min_delta: float = 0.0) -> bool:
    """`new` が `old` より `min_delta` を超えて良いかを、指標の向きに従って返す。"""
    if GREATER_IS_BETTER:
        return new > old + min_delta
    return new < old - min_delta


def best(values) -> float:
    """指標の向きに従って最良値を返す。"""
    arr = np.asarray(list(values), dtype=float)
    if arr.size == 0:
        raise ValueError("空の列から最良値は選べません")
    return float(arr.max() if GREATER_IS_BETTER else arr.min())
