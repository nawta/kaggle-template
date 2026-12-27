"""tests/ 共通の設定。

テンプレートのテストは「仕組み」（fold・CV・台帳・アンサンブル・提出）を確かめるもので、期待値は
指標が RMSE であることを前提に書いてある。コンペ開始時に competition/metric.py を本番の指標に
置き換えても仕組みのテストが落ちないよう、tests/test_metric.py 以外では指標を RMSE に差し替える。
指標そのものは tests/test_metric.py（差し替えない）で、公式の定義から手計算した値と突き合わせる。
"""

import numpy as np
import pytest

from competition import metric

# 差し替える前の、実物の指標（サブプロセスで動かすテストは差し替えられないので、これを見て判断する）
REAL_METRIC = (metric.METRIC_NAME, metric.GREATER_IS_BETTER)


def _rmse(y_true, y_pred) -> float:
    true = np.asarray(y_true, dtype=float)
    pred = np.asarray(y_pred, dtype=float)
    if true.shape != pred.shape:
        raise ValueError(f"shape が一致しません: y_true={true.shape}, y_pred={pred.shape}")
    if true.size == 0:
        raise ValueError("空の配列は評価できません")
    if not np.isfinite(pred).all() or not np.isfinite(true).all():
        raise ValueError("NaN または inf が含まれています")
    return float(np.sqrt(np.mean((true - pred) ** 2)))


@pytest.fixture(autouse=True)
def template_metric(request, monkeypatch):
    """test_metric.py 以外のテストでは、指標を RMSE（小さいほど良い）に固定する。"""
    if request.module.__name__.rsplit(".", 1)[-1] == "test_metric":
        return
    monkeypatch.setattr(metric, "METRIC_NAME", "rmse")
    monkeypatch.setattr(metric, "GREATER_IS_BETTER", False)
    monkeypatch.setattr(metric, "score", _rmse)


@pytest.fixture
def real_rmse_metric():
    """別プロセスで実物の指標を使うテスト用。指標が RMSE でなくなったあとは実行しない。"""
    if REAL_METRIC != ("rmse", False):
        pytest.skip("competition/metric.py が RMSE 以外に置き換えられている（別プロセスでは差し替えられない）")
