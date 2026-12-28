"""utils/runner.py（実験1回ぶんの共通の流れ）のテスト。"""

import json

import numpy as np
import pandas as pd
import pytest

from utils import artifacts, evaluator
from utils import runner as R
from utils.cv import CVError
from utils.folds import FoldError, load_or_make_folds, save_folds

UNFROZEN = {"status": "unfrozen", "generation": 0, "changed": [], "missing": []}


@pytest.fixture(autouse=True)
def fixed_project_state(request, monkeypatch):
    """リポジトリの状態（凍結しているか、コミットがあるか）にテストの結果が左右されないようにする。"""
    if "frozen_project" not in request.fixturenames:  # 凍結を扱うテストは、本物の verify を使う
        monkeypatch.setattr(evaluator, "verify", lambda root=None: dict(UNFROZEN))
        monkeypatch.setattr(evaluator, "code_digest", lambda root=None: "digest000000")
    monkeypatch.setattr(artifacts, "git_info", lambda root=None: {"commit": "c0", "branch": "main", "dirty": False})
    # コンペ設定は tests/conftest.py が既定値に固定している（このリポジトリの competition.toml を読まない）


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
        ("001", ["exp.alpha=1e+3"], "001_alpha=1e+3"),
        ("001", ["exp.shift=-1"], "001_shift=-1"),
        ("default", [], "default"),
    ],
)
def test_run_name_separates_overridden_and_debug_runs(choice, overrides, expected):
    assert R.run_name(choice, overrides) == expected


def test_run_name_never_maps_two_settings_to_one_folder():
    # 同じ名前になると、後の実行が前の実行の成果物を消し、別の設定の CV として台帳に載る
    pairs = [
        (["exp.alpha=1e+3"], ["exp.alpha=1e-3"]),
        (["exp.shift=+1"], ["exp.shift=-1"]),
        (["+exp.note=a b/c"], ["+exp.note=a-b-c"]),  # フォルダ名に使えない文字を含む値
        (["exp.path=x/y"], ["exp.path=x y"]),
    ]
    for left, right in pairs:
        assert R.run_name("001", left) != R.run_name("001", right), (left, right)
    name = R.run_name("001", ["+exp.note=a b/c"])
    assert name.startswith("001_note=a-b-c-") and "/" not in name and " " not in name


@pytest.mark.parametrize("value", ["true", "True", "1", "yes", "on"])
def test_every_spelling_of_debug_gets_its_own_folder(value):
    # debug 実行が本番（001）の結果を消さないこと
    assert R.run_name("001", [f"exp.debug={value}"]) == "001_debug"


def test_run_name_trusts_the_resolved_debug_flag_over_the_override_text():
    assert R.run_name("000", [], debug=True) == "000_debug"  # yaml の中で debug: true にしている設定
    assert R.run_name("001", ["exp.debug=maybe"], debug=True) == "001_debug"
    assert R.run_name("001", ["exp.debug=true"], debug=False) == "001"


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
    assert rec["submission"]["sha256"] == artifacts.file_sha256(out / "submission.csv")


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
    # 残るのは「実行中」の印だけ。前回の成果物が、成功した結果のように残っていないこと
    assert leftovers == {artifacts.STATUS_FILE}
    assert json.loads((tmp_path / "out" / artifacts.STATUS_FILE).read_text())["status"] == "running"


def test_the_running_mark_is_removed_only_when_results_are_written(tmp_path):
    out = tmp_path / "out"
    artifacts.start_run(out, "exp001_x/001")
    assert {p.name for p in out.iterdir()} == {artifacts.STATUS_FILE}
    run(tmp_path)
    assert artifacts.STATUS_FILE not in {p.name for p in out.iterdir()}
    (out / "stale.txt").write_text("人が置いたメモ")
    artifacts.start_run(out, "exp001_x/001")  # 消すのは成果物だけ
    assert {p.name for p in out.iterdir()} == {artifacts.STATUS_FILE, "stale.txt"}


def test_groups_must_match_the_fold_strategy(tmp_path):
    data = make_data(groups=np.repeat(np.arange(10), 4))
    with pytest.raises(FoldError, match="group を見ません"):
        run(tmp_path, data=data)  # fold_strategy は既定の kfold
    run(tmp_path, data=data, fold_strategy="group")
    table = pd.read_csv(tmp_path / "folds" / "default.csv")
    assert (table.assign(g=data.groups).groupby("g")["fold"].nunique() == 1).all()


def test_a_row_subset_cannot_create_the_shared_fold_table(tmp_path):
    # 絞った行から共有の fold 表を作ると、以後の全行の実験が動かなくなる
    with pytest.raises(FoldError, match="まだありません"):
        run(tmp_path, allow_row_subset=True)
    assert not (tmp_path / "folds" / "default.csv").exists()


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
    save_folds(table, path)
    seen = {}

    def fit_predict(train_idx, valid_idx, fold):
        seen[fold] = int(train_idx.max())
        return np.zeros(len(valid_idx)), np.zeros(len(data.test_ids))

    run(tmp_path, data=data, fit_predict=fit_predict, fold_path=path, train_on="past")
    assert seen == {0: 9, 1: 19, 2: 29}  # それぞれ、自分より前のブロックだけで学習している
    assert results(tmp_path)["cv"]["train_on"] == "past"


def test_cv_results_are_saved_even_when_test_predictions_have_the_wrong_length(tmp_path):
    data = make_data()

    def short_test_pred(train_idx, valid_idx, fold):
        return np.zeros(len(valid_idx)), np.zeros(len(data.test_ids) - 1)

    with pytest.raises(artifacts.ArtifactError, match="行数"):
        run(tmp_path, data=data, fit_predict=short_test_pred)
    rec = results(tmp_path)
    assert rec["cv"]["score"] > 0 and "行数" in rec["extra"]["submission_error"]
    assert set(rec["artifacts"]) == {"oof.csv"}


def test_cv_results_are_saved_even_when_the_submission_file_is_wrong(tmp_path):
    def wrong_columns(test_ids, test_pred):
        return pd.DataFrame({"id": test_ids, "prediction": test_pred})

    with pytest.raises(ValueError, match="足りない列"):
        run(tmp_path, make_submission=wrong_columns)
    rec = results(tmp_path)
    assert "足りない列" in rec["extra"]["submission_error"]
    assert rec["cv"]["score"] > 0 and "submission.csv" not in rec["artifacts"]
    assert not (tmp_path / "out" / "submission.csv").exists()
    assert rec["submission"]["sha256"] is None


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

    run(tmp_path)  # fold 表を先に作っておく（表を作った実行では、凍結時との照合でもう一度読む）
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


@pytest.fixture
def frozen_project(tmp_path, monkeypatch):
    """評価器を凍結できる仮のプロジェクト（fold 表は output/folds/default.csv）。"""
    for rel in evaluator.DEFAULT_FILES:
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / rel).write_text(f"# {rel}\n")
    monkeypatch.setattr(evaluator, "project_root", lambda: tmp_path)
    return tmp_path


def test_fold_table_recreated_on_another_machine_must_match_the_frozen_one(frozen_project):
    root = frozen_project
    fold_path = root / "output" / "folds" / "default.csv"
    kwargs = {"fold_path": fold_path, "output_dir": root / "out"}
    run(root, **kwargs)
    evaluator.freeze(root)
    frozen_table = fold_path.read_bytes()

    # 別の環境に clone した直後: fold 表が無い。同じデータなら同じ表ができ、凍結中のまま比較できる
    R.remove_folds(fold_path)
    run(root, **kwargs)
    assert fold_path.read_bytes() == frozen_table
    rec = json.loads((root / "out" / "results.json").read_text())
    assert rec["evaluator"]["status"] == "frozen" and rec["comparable"] is True

    # 行の並びが違うデータから作り直すと、別の分割になる。学習の前に止め、作った表は残さない
    R.remove_folds(fold_path)
    reordered = make_data()
    order = np.arange(40)[::-1].copy()
    reordered.train_ids, reordered.y = reordered.train_ids[order], reordered.y[order]
    trained = []

    def fit_predict(train_idx, valid_idx, fold):
        trained.append(fold)
        return np.zeros(len(valid_idx)), np.zeros(6)

    with pytest.raises(FoldError, match="凍結したときの内容と違います"):
        run(root, data=reordered, fit_predict=fit_predict, **kwargs)
    assert trained == [] and not fold_path.exists()
    assert evaluator.verify(root)["status"] == "frozen"  # 「未生成」に戻っている


@pytest.mark.parametrize("already_made", [False, True])
def test_a_fold_table_outside_the_freeze_cannot_be_used(frozen_project, already_made):
    # 再発防止: 凍結後に設定の fold_name を変えると新しい表が黙って作られ、「凍結中・比較可能」の新しい系列ができた
    root = frozen_project
    folds = root / "output" / "folds"
    run(root, fold_path=folds / "default.csv")
    evaluator.freeze(root)
    if already_made:  # 凍結のあとに tools/make_folds.py で作った表も同じ
        load_or_make_folds(folds / "v2.csv", np.arange(40), n_splits=4, seed=7)
    with pytest.raises(FoldError, match="make refreeze"):
        run(root, fold_path=folds / "v2.csv", fold_seed=7)
    assert (folds / "v2.csv").exists() is already_made and not (root / "out" / "results.json").exists()

    if already_made:  # 理由を付けて凍結し直せば使える
        evaluator.freeze(root, refreeze=True, reason="分割を増やす")
        run(root, fold_path=folds / "v2.csv", fold_seed=7)
        assert results(root)["evaluator"]["status"] == "frozen" and results(root)["comparable"] is True


# ---- コンペの事実（competition.toml の [validation]）との照合 ----


@pytest.fixture
def validation(monkeypatch):
    def set_facts(**facts):
        monkeypatch.setattr(R.competition_config, "load_competition", lambda root=None: {"validation": facts})

    return set_facts


def test_a_split_other_than_the_required_strategy_is_refused(tmp_path, validation):
    # 再発防止: group 構造のあるデータを kfold で回しても、「比較可能」の良すぎる CV が台帳に載った
    run(tmp_path)  # 事実を書く前に作った kfold の表
    validation(strategy="group", group_column="patient_id", time_column="")
    with pytest.raises(FoldError, match="kfold"):
        run(tmp_path)
    grouped = make_data(groups=np.repeat(np.arange(10), 4))
    with pytest.raises(FoldError, match="kfold"):  # 設定だけ group に変えても、表が kfold のまま
        run(tmp_path, data=grouped, fold_strategy="group")
    new = tmp_path / "folds" / "new.csv"
    with pytest.raises(FoldError, match="kfold"):
        run(tmp_path, fold_path=new)
    assert not new.exists()
    run(tmp_path, data=grouped, fold_strategy="group", fold_path=new)
    assert results(tmp_path)["comparable"] is True


def test_a_misspelled_setting_stops_the_training_before_any_fold_is_made(tmp_path, monkeypatch):
    # 再発防止: [validation] の group_col（正しくは group_column）は黙って無視され、group の無い kfold が比較可能で残った
    monkeypatch.setattr(R.competition_config, "project_root", lambda: tmp_path)
    settings = tmp_path / R.competition_config.CONFIG_FILE
    settings.parent.mkdir()
    settings.write_text('[validation]\ngroup_col = "patient_id"\n')
    with pytest.raises(R.competition_config.CompetitionError, match="group_col.*group_column"):
        run(tmp_path, fit_predict=lambda *args: pytest.fail("学習してはいけない"))
    assert not (tmp_path / "folds").exists() and not (tmp_path / "out" / "results.json").exists()
    settings.write_text('[validation]\ngroup_column = "patient_id"\n')
    with pytest.raises(FoldError, match="patient_id"):  # 綴りが正しければ、分割の検査が働く
        run(tmp_path)


def test_the_conditions_a_run_was_checked_against_are_recorded(tmp_path, validation):
    # あとで条件を書いたり変えたりしたときに、確かめていない実行を集計・提出・アンサンブルが見分けるのに使う
    run(tmp_path)
    empty = {"strategy": "", "group_column": "", "time_column": ""}
    assert results(tmp_path)["folds"]["validation"] == empty
    facts = {"strategy": "group", "group_column": "patient_id", "time_column": ""}
    validation(**facts)
    grouped = make_data(groups=np.repeat(np.arange(10), 4))
    run(tmp_path, data=grouped, fold_strategy="group", fold_path=tmp_path / "folds" / "group.csv")
    assert results(tmp_path)["folds"]["validation"] == facts


def test_groups_must_be_passed_when_the_competition_has_groups(tmp_path, validation):
    grouped = make_data(groups=np.repeat(np.arange(10), 4))
    run(tmp_path, data=grouped, fold_strategy="group")
    validation(strategy="group", group_column="patient_id", time_column="")
    with pytest.raises(FoldError, match="patient_id"):  # 表は group でも、渡されなければ重なりを確かめられない
        run(tmp_path, fold_strategy="group")
    validation(strategy="", group_column="patient_id", time_column="")  # 分割方法を決める前でも、group の列だけで効く
    with pytest.raises(FoldError, match="patient_id"):
        run(tmp_path, fold_strategy="group")


def test_a_hand_made_table_must_record_the_required_strategy(tmp_path, validation):
    data = make_data(times=np.arange(40))
    table = pd.DataFrame({"id": data.train_ids, "fold": np.repeat([-1, 0, 1, 2], 10)})
    path = save_folds(table, tmp_path / "folds" / "time.csv")
    validation(strategy="time", group_column="", time_column="date")
    args = {"data": data, "fold_path": path, "fold_strategy": "time", "train_on": "past"}
    with pytest.raises(FoldError, match="記録なし"):
        run(tmp_path, **args)
    save_folds(table, path, meta={"strategy": "time"})
    run(tmp_path, **args)
    assert results(tmp_path)["comparable"] is True


def test_time_ordered_training_checks_that_folds_follow_time(tmp_path, validation):
    data = make_data()
    table = pd.DataFrame({"id": data.train_ids, "fold": np.repeat([-1, 0, 1, 2], 10)})
    path = save_folds(table, tmp_path / "folds" / "time.csv")
    args = {"data": data, "fold_path": path, "train_on": "past"}
    data.times = np.arange(40)[::-1]  # fold 番号が時間と逆。「過去だけで学習」のつもりで未来を学習に使う
    with pytest.raises(FoldError, match="時刻"):
        run(tmp_path, **args)
    data.times = None
    run(tmp_path, **args)  # 時刻の列を書いていないコンペでは、渡さなくても動く
    validation(strategy="", group_column="", time_column="date")
    with pytest.raises(FoldError, match="date"):
        run(tmp_path, **args)
    data.times = np.arange(40)
    run(tmp_path, **args)
    assert results(tmp_path)["comparable"] is True


def test_training_on_later_rows_is_refused_when_the_competition_has_a_time_column(tmp_path, validation):
    # 再発防止: 時刻の列を書いたコンペでも、train_on を書き忘れた実験（既定の "rest"）は未来の行で学習し、比較可能で残った
    data = make_data(times=np.arange(40))
    table = pd.DataFrame({"id": data.train_ids, "fold": np.repeat([-1, 0, 1, 2], 10)})
    path = save_folds(table, tmp_path / "folds" / "time.csv", meta={"strategy": "time"})
    validation(strategy="time", group_column="", time_column="date")
    trained = []

    def fit_predict(train_idx, valid_idx, fold):
        trained.append(fold)
        return np.zeros(len(valid_idx)), np.zeros(6)

    args = {"data": data, "fold_path": path, "fold_strategy": "time", "fit_predict": fit_predict}
    for train_on in ({}, {"train_on": "rest"}):
        with pytest.raises(FoldError, match="date.*past"):
            run(tmp_path, **args, **train_on)
    assert trained == [] and not (tmp_path / "out" / "results.json").exists()
    run(tmp_path, **args, train_on="past")
    assert results(tmp_path)["comparable"] is True


def test_a_group_shared_by_always_train_rows_and_a_fold_stops_the_run(tmp_path):
    data = make_data(groups=np.repeat(np.arange(10), 4))
    fold = np.repeat([-1, 0, 1, 2, 3], 8)  # group 0〜1 は常に学習側だけ
    path = save_folds(pd.DataFrame({"id": data.train_ids, "fold": fold}), tmp_path / "folds" / "own.csv")
    run(tmp_path, data=data, fold_path=path, fold_strategy="own")
    data.groups[8] = 0  # 常に学習側の group 0 の1行が、fold 0 にもいる
    with pytest.raises(FoldError, match="group"):
        run(tmp_path, data=data, fold_path=path, fold_strategy="own")
