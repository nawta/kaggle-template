"""utils/runner.py（実験1回ぶんの共通の流れ）のテスト。"""

import json

import numpy as np
import pandas as pd
import pytest

from utils import artifacts, evaluator
from utils import runner as R
from utils.cv import CVError
from utils.folds import FoldError

UNFROZEN = {"status": "unfrozen", "generation": 0, "changed": [], "missing": []}


@pytest.fixture(autouse=True)
def fixed_project_state(monkeypatch):
    """リポジトリの状態（凍結しているか、コミットがあるか）にテストの結果が左右されないようにする。"""
    monkeypatch.setattr(evaluator, "verify", lambda root=None: dict(UNFROZEN))
    monkeypatch.setattr(evaluator, "code_digest", lambda root=None: "digest000000")
    monkeypatch.setattr(artifacts, "git_info", lambda root=None: {"commit": "c0", "branch": "main", "dirty": False})
    monkeypatch.setattr(
        R.competition_config,
        "load_competition",
        lambda root=None: {"submission": {"id_column": "", "check_row_order": True}},
    )


def make_data(n=40, n_test=6, **kwargs):
    rng = np.random.default_rng(0)
    return R.ExperimentData(
        train_ids=np.arange(n),
        y=rng.normal(size=n),
        test_ids=np.arange(1000, 1000 + n_test),
        sample_submission=pd.DataFrame({"id": np.arange(1000, 1000 + n_test), "target": 0.0}),
        **kwargs,
    )


def mean_model(data):
    def fit_predict(train_idx, valid_idx, fold):
        mean = data.y[train_idx].mean()
        return np.full(len(valid_idx), mean), np.full(len(data.test_ids), mean)

    return fit_predict


def submission(test_ids, test_pred):
    return pd.DataFrame({"id": test_ids, "target": test_pred})


def run(tmp_path, data=None, **kwargs):
    data = data or make_data()
    args = {
        "exp_name": "exp001_x/001",
        "output_dir": tmp_path / "out",
        "data": data,
        "fit_predict": mean_model(data),
        "seed": 3,
        "fold_path": tmp_path / "folds" / "default.csv",
        "n_splits": 4,
        "make_submission": submission,
    }
    args.update(kwargs)
    return R.run_experiment(**args)


def results(tmp_path):
    return json.loads((tmp_path / "out" / "results.json").read_text())


# ---- 出力フォルダの名前 ----


@pytest.mark.parametrize(
    ("choice", "overrides", "expected"),
    [
        ("001", [], "001"),
        ("001", ["exp=001"], "001"),
        ("001", ["exp=001", "exp.seed=1"], "001_seed=1"),
        ("001", ["exp.seed=1", "exp.lr=0.1"], "001_lr=0.1_seed=1"),  # 指定の順番に依存しない
        ("001", ["exp.lr=0.1", "exp.seed=1"], "001_lr=0.1_seed=1"),
        ("001", ["exp.debug=true"], "001_debug"),
        ("001", ["exp.debug=True", "exp.seed=2"], "001_seed=2_debug"),
        ("001", ["exp.debug=false"], "001"),
        ("001", ["env.exp_output_dir=/tmp/x"], "001"),  # 出力先などの環境は名前に入れない
        ("001", ["+exp.note=a b/c"], "001_note=a-b-c"),  # フォルダ名に使えない文字は置き換える
        ("default", [], "default"),
    ],
)
def test_run_name_separates_overridden_and_debug_runs(choice, overrides, expected):
    assert R.run_name(choice, overrides) == expected


def test_run_name_stays_short_and_unique_for_many_overrides():
    many_a = [f"exp.param_{i}=value_{i}" for i in range(30)]
    many_b = [*many_a[:-1], "exp.param_29=other"]
    a, b = R.run_name("001", many_a), R.run_name("001", many_b)
    assert len(a) <= R.MAX_RUN_NAME and len(b) <= R.MAX_RUN_NAME and a != b


# ---- 実行 ----


def test_a_full_run_writes_every_artifact_and_is_comparable(tmp_path):
    cv = run(tmp_path)
    out = tmp_path / "out"
    assert {p.name for p in out.iterdir()} == {"oof.csv", "test_pred.csv", "submission.csv", "results.json"}
    rec = results(tmp_path)
    assert rec["comparable"] is True and rec["not_comparable_reasons"] == []
    assert rec["cv"]["score"] == pytest.approx(cv.cv_score) and rec["cv"]["train_on"] == "rest"
    assert rec["seed"] == 3 and rec["folds"]["n_table"] == 40
    assert rec["target"]["fingerprint"] == artifacts.target_fingerprint(np.arange(40), make_data().y)
    assert rec["evaluator"]["digest"] == "digest000000" and rec["git"]["commit"] == "c0"
    oof = artifacts.load_oof(out)
    assert oof["id"].tolist() == [str(i) for i in range(40)] and oof["pred"].notna().all()
    assert pd.read_csv(out / "submission.csv")["id"].tolist() == list(range(1000, 1006))


def test_debug_runs_one_fold_and_is_not_comparable(tmp_path):
    cv = run(tmp_path, debug=True)
    rec = results(tmp_path)
    assert cv.used_folds == [0] and cv.is_partial
    assert rec["comparable"] is False and "debug 実行" in rec["not_comparable_reasons"]


def test_model_seed_does_not_change_the_split(tmp_path):
    run(tmp_path, seed=1, output_dir=tmp_path / "a")
    run(tmp_path, seed=2, output_dir=tmp_path / "b")
    a, b = artifacts.load_oof(tmp_path / "a"), artifacts.load_oof(tmp_path / "b")
    assert a["fold"].tolist() == b["fold"].tolist()


def test_random_models_are_reproducible_per_fold(tmp_path):
    data = make_data()

    def noisy(train_idx, valid_idx, fold):
        return np.random.rand(len(valid_idx)), np.random.rand(len(data.test_ids))

    full = run(tmp_path, data=data, fit_predict=noisy, seed=9, output_dir=tmp_path / "a")
    again = run(tmp_path, data=data, fit_predict=noisy, seed=9, output_dir=tmp_path / "b")
    fold_2 = run(tmp_path, data=data, fit_predict=noisy, seed=9, output_dir=tmp_path / "c", use_folds=[2])
    np.testing.assert_array_equal(full.oof, again.oof)
    done = np.isfinite(fold_2.oof)
    np.testing.assert_array_equal(full.oof[done], fold_2.oof[done])


def test_a_failed_rerun_does_not_leave_the_previous_results_behind(tmp_path):
    run(tmp_path)
    assert (tmp_path / "out" / "results.json").exists()

    def broken(train_idx, valid_idx, fold):
        return np.zeros(len(valid_idx) - 1)  # 行が足りない

    with pytest.raises(CVError):
        run(tmp_path, fit_predict=broken)
    leftovers = {p.name for p in (tmp_path / "out").iterdir()}
    assert leftovers == set(), "落ちた再実行のあとに、前回の成果物が成功した結果のように残っている"


def test_groups_must_match_the_fold_strategy(tmp_path):
    data = make_data(groups=np.repeat(np.arange(10), 4))
    with pytest.raises(FoldError, match="group を見ません"):
        run(tmp_path, data=data)  # fold_strategy は既定の kfold
    run(tmp_path, data=data, fold_strategy="group")
    table = pd.read_csv(tmp_path / "folds" / "default.csv")
    assert (table.assign(g=data.groups).groupby("g")["fold"].nunique() == 1).all()


def test_dropped_rows_stop_the_run_unless_explicitly_allowed(tmp_path):
    run(tmp_path)  # 40 行ぶんの fold 表ができる
    fewer = make_data()
    fewer.train_ids, fewer.y = fewer.train_ids[:30], fewer.y[:30]
    with pytest.raises(FoldError, match="40 行のうち 10 行"):
        run(tmp_path, data=fewer)
    run(tmp_path, data=fewer, allow_row_subset=True)
    rec = results(tmp_path)
    assert rec["comparable"] is False and "学習データの一部の行だけ" in rec["not_comparable_reasons"]


def test_training_scope_is_passed_through_and_recorded(tmp_path):
    data = make_data()
    table = pd.DataFrame({"id": data.train_ids, "fold": np.repeat([-1, 0, 1, 2], 10)})
    path = tmp_path / "folds" / "time.csv"
    from utils.folds import save_folds

    save_folds(table, path)
    seen = {}

    def fit_predict(train_idx, valid_idx, fold):
        seen[fold] = int(train_idx.max())
        return np.zeros(len(valid_idx)), np.zeros(len(data.test_ids))

    run(tmp_path, data=data, fit_predict=fit_predict, fold_path=path, train_on="past")
    assert seen == {0: 9, 1: 19, 2: 29}  # それぞれ、自分より前のブロックだけで学習している
    assert results(tmp_path)["cv"]["train_on"] == "past"


def test_cv_results_are_saved_even_when_the_submission_file_is_wrong(tmp_path):
    def wrong_columns(test_ids, test_pred):
        return pd.DataFrame({"id": test_ids, "prediction": test_pred})

    with pytest.raises(ValueError, match="足りない列"):
        run(tmp_path, make_submission=wrong_columns)
    rec = results(tmp_path)
    assert "足りない列" in rec["extra"]["submission_error"]
    assert rec["cv"]["score"] > 0 and "submission.csv" not in rec["artifacts"]
    assert not (tmp_path / "out" / "submission.csv").exists()


def test_submission_check_uses_the_competition_settings(tmp_path, monkeypatch):
    def reversed_rows(test_ids, test_pred):
        return pd.DataFrame({"id": test_ids[::-1], "target": test_pred[::-1]})

    with pytest.raises(ValueError, match="並び"):
        run(tmp_path, make_submission=reversed_rows)
    monkeypatch.setattr(
        R.competition_config,
        "load_competition",
        lambda root=None: {"submission": {"id_column": "id", "check_row_order": False}},
    )
    run(tmp_path, make_submission=reversed_rows)  # 並び順を問わないコンペでは通る
    assert (tmp_path / "out" / "submission.csv").exists()


def test_git_and_evaluator_state_are_read_before_training_starts(tmp_path, monkeypatch):
    calls = {"git": 0, "verify": 0}

    def git_info(root=None):
        calls["git"] += 1
        return {"commit": f"commit{calls['git']}", "branch": "main", "dirty": False}

    def verify(root=None):
        calls["verify"] += 1
        status = "frozen" if calls["verify"] == 1 else "changed"  # 学習中に評価器が書き換えられた想定
        return {"status": status, "generation": 1, "changed": [], "missing": []}

    monkeypatch.setattr(artifacts, "git_info", git_info)
    monkeypatch.setattr(evaluator, "verify", verify)
    run(tmp_path)
    rec = results(tmp_path)
    assert rec["git"]["commit"] == "commit1" and rec["evaluator"]["status"] == "frozen"
    assert calls == {"git": 1, "verify": 1}


def test_run_started_with_a_changed_evaluator_is_not_comparable(tmp_path, monkeypatch):
    monkeypatch.setattr(
        evaluator,
        "verify",
        lambda root=None: {"status": "changed", "generation": 2, "changed": ["utils/cv.py"], "missing": []},
    )
    run(tmp_path)
    rec = results(tmp_path)
    assert rec["comparable"] is False and "評価器が凍結後に変更されている" in rec["not_comparable_reasons"]
