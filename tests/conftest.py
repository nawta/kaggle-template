"""tests/ 共通の設定。

テンプレートのテストは「仕組み」（fold・CV・台帳・アンサンブル・提出）を確かめるもので、期待値は
指標が RMSE であることを前提に書いてある。コンペ開始時に competition/metric.py を本番の指標に
置き換えても仕組みのテストが落ちないよう、tests/test_metric.py 以外では指標を RMSE に差し替える。
指標そのものは tests/test_metric.py（差し替えない）で、公式の定義から手計算した値と突き合わせる。

同じ理由で、提出形式などのコンペ設定（competition/competition.toml）も、このリポジトリのファイルの
値ではなく既定値を使う。本番の id 列（PassengerId など）を書いたあとも、id 列が "id" の
サンプル実験を使うテストが落ちないようにするため。

このリポジトリを凍結（make freeze）したあとも同じように動くよう、凍結の記録も「無い」ものとして扱う。
"""

import copy
from pathlib import Path

import numpy as np
import pytest

from competition import metric
from utils import competition as competition_config
from utils import evaluator

REPO_ROOT = Path(__file__).resolve().parent.parent
# 差し替える前の、実物の指標と設定（サブプロセスで動かすテストは差し替えられないので、これを見て判断する）
REAL_METRIC = (metric.METRIC_NAME, metric.GREATER_IS_BETTER)
REAL_SUBMISSION = competition_config.load_competition(REPO_ROOT).get("submission", {})
REAL_VALIDATION = competition_config.load_competition(REPO_ROOT).get("validation", {})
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


def lock_reader(real, repo_root: Path):
    """`evaluator.read_lock` の差し替え。このリポジトリの凍結の記録だけを「無い」ことにする。

    ルートを差し替えたテスト（tmp のプロジェクト）は、実物の記録を読む。
    """

    def read(root=None):
        if (root or evaluator.project_root()).resolve() == repo_root.resolve():
            return None
        return real(root)

    return read


@pytest.fixture(autouse=True)
def template_is_not_frozen(monkeypatch):
    """このリポジトリを凍結しているかどうかに、テストの結果が左右されないようにする。

    凍結中は、凍結の対象に無い fold 表（テストが tmp に作るもの）で実験を回せないため。
    """
    monkeypatch.setattr(evaluator, "read_lock", lock_reader(evaluator.read_lock, REPO_ROOT))


@pytest.fixture
def unmodified_template():
    """別プロセスで、このリポジトリの実物の指標と設定を使うテスト用。

    別プロセスでは指標も設定も差し替えられない。指標が RMSE でなくなったあとや、提出形式の設定が
    サンプル実験（id 列が "id"）と合わなくなったあと、検証の切り方を書いたあと（サンプル実験は
    group も時刻も無い kfold）は実行しない。
    """
    if REAL_METRIC != ("rmse", False):
        pytest.skip("competition/metric.py が RMSE 以外に置き換えられている（別プロセスでは差し替えられない）")
    defaults = competition_config.DEFAULTS["submission"]
    if any(REAL_SUBMISSION.get(key) != defaults[key] for key in SAMPLE_SETTINGS):
        pytest.skip("competition/competition.toml の提出形式がサンプル実験と違う（別プロセスでは差し替えられない）")
    if REAL_VALIDATION != competition_config.DEFAULTS["validation"]:
        pytest.skip("competition/competition.toml に検証の切り方が書かれている（サンプル実験の kfold とは別）")


@pytest.fixture
def damaged_copies():
    """results.json の項目を1つずつ壊した写しを作る関数を返す。(項目の名前, 入れた値, 壊した記録) を順に返す。

    壊れた記録を読んだ検査が、例外で落ちたり、壊れた項目を見逃したりしないことを確かめるテストが使う。
    """
    replacements = (None, "x", 5, -1.5, True, [], {}, [1, "a"], {"a": 1}, float("nan"))
    removed = object()

    def fields(value, prefix=()):
        if prefix:
            yield prefix
        if isinstance(value, dict):
            for key, child in value.items():
                yield from fields(child, (*prefix, key))

    def copies(record):
        for path in fields(record):
            for value in (*replacements, removed):
                damaged = copy.deepcopy(record)
                node = damaged
                for key in path[:-1]:
                    node = node[key]
                if value is removed:
                    del node[path[-1]]
                elif type(node[path[-1]]) is type(value) and node[path[-1]] == value:
                    continue
                else:
                    node[path[-1]] = value
                yield ".".join(path), "（項目なし）" if value is removed else repr(value), damaged

    return copies
