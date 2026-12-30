"""competition/metric.py が「公式の定義を手計算した値」と一致することを確かめる。

コンペ開始時に metric.py を書き換えたら、このテストの期待値も公式の説明から
手計算した値に更新する（実装を写して期待値を作らない）。
"""

import numpy as np
import pytest

from competition import metric


def test_score_matches_hand_calculation():
    # 誤差は [1, -1, 2] → 二乗平均は (1 + 1 + 4) / 3 = 2 → RMSE は sqrt(2)
    assert metric.score([1.0, 2.0, 3.0], [2.0, 1.0, 5.0]) == pytest.approx(2**0.5)


def test_perfect_prediction_is_the_best_possible_value():
    y = np.array([0.5, 1.5, -2.0])
    perfect = metric.score(y, y)
    worse = metric.score(y, y + 1.0)
    assert metric.is_improvement(perfect, worse)
    assert not metric.is_improvement(worse, perfect)
    assert metric.best([worse, perfect]) == perfect


def test_min_delta_blocks_tiny_gains():
    old = 1.0
    tiny = old - 1e-6 if not metric.GREATER_IS_BETTER else old + 1e-6
    assert metric.is_improvement(tiny, old)
    assert not metric.is_improvement(tiny, old, min_delta=1e-3)


@pytest.mark.parametrize(
    ("y_true", "y_pred"),
    [
        ([1.0, 2.0], [1.0]),  # 行数が違う
        ([], []),  # 空
        ([1.0, 2.0], [1.0, float("nan")]),  # NaN
        ([1.0, 2.0], [1.0, float("inf")]),  # inf
    ],
)
def test_bad_inputs_raise_instead_of_returning_a_number(y_true, y_pred):
    with pytest.raises(ValueError):
        metric.score(y_true, y_pred)
