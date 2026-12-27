"""tests/ 共通の設定。

テンプレートのテストは「仕組み」（fold・CV・台帳・アンサンブル・提出）を確かめるもので、期待値は
指標が RMSE であることを前提に書いてある。コンペ開始時に competition/metric.py を本番の指標に
置き換えても仕組みのテストが落ちないよう、tests/test_metric.py 以外では指標を RMSE に差し替える。
指標そのものは tests/test_metric.py（差し替えない）で、公式の定義から手計算した値と突き合わせる。

同じ理由で、提出形式などのコンペ設定（competition/competition.toml）も、このリポジトリのファイルの
値ではなく既定値を使う。本番の id 列（PassengerId など）を書いたあとも、id 列が "id" の
サンプル実験を使うテストが落ちないようにするため。
"""

import copy
from pathlib import Path

import numpy as np
import pytest

from competition import metric
from utils import competition as competition_config

REPO_ROOT = Path(__file__).resolve().parent.parent
# 差し替える前の、実物の指標と設定（サブプロセスで動かすテストは差し替えられないので、これを見て判断する）
REAL_METRIC = (metric.METRIC_NAME, metric.GREATER_IS_BETTER)
REAL_SUBMISSION = competition_config.load_competition(REPO_ROOT).get("submission", {})
SAMPLE_SETTINGS = ("id_column", "check_row_order")  # サンプル実験の提出ファイルの検査に効く設定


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


def settings_loader(real, repo_root: Path):
    """`load_competition` の差し替え。このリポジトリのルートを（暗黙に）読むときだけ既定値を返す。

    ルートを明示した呼び出しと、ルートを差し替えたテスト（tmp のプロジェクト）は、実物のファイルを読む。
    """

    def load(root=None):
        if root is None and competition_config.project_root().resolve() == repo_root.resolve():
            return copy.deepcopy(competition_config.DEFAULTS)
        return real(root)

    return load


@pytest.fixture(autouse=True)
def template_competition_settings(monkeypatch):
    """コンペ設定を既定値に固定する（このリポジトリの competition.toml の中身に左右されない）。"""
    monkeypatch.setattr(
        competition_config, "load_competition", settings_loader(competition_config.load_competition, REPO_ROOT)
    )


@pytest.fixture
def unmodified_template():
    """別プロセスで、このリポジトリの実物の指標と設定を使うテスト用。

    別プロセスでは指標も設定も差し替えられない。指標が RMSE でなくなったあとや、提出形式の設定が
    サンプル実験（id 列が "id"）と合わなくなったあとは実行しない。
    """
    if REAL_METRIC != ("rmse", False):
        pytest.skip("competition/metric.py が RMSE 以外に置き換えられている（別プロセスでは差し替えられない）")
    defaults = competition_config.DEFAULTS["submission"]
    if any(REAL_SUBMISSION.get(key) != defaults[key] for key in SAMPLE_SETTINGS):
        pytest.skip("competition/competition.toml の提出形式がサンプル実験と違う（別プロセスでは差し替えられない）")
