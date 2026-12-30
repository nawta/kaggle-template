import hashlib
import json
from dataclasses import replace

import numpy as np
import pandas as pd
import pytest

from utils import artifacts as A
from utils.cv import run_cv, target_dtype
from utils.folds import fold_fingerprint


def rmse(y_true, y_pred):
    return float(np.sqrt(np.mean((np.asarray(y_true) - np.asarray(y_pred)) ** 2)))


def make_cv(use_folds=None):
    y = np.arange(12, dtype=float)
    folds = np.arange(12) % 3

    def fit_predict(train_idx, valid_idx, fold):
        return np.full(len(valid_idx), y[train_idx].mean()), np.zeros(5)

    return y, folds, run_cv(y, folds, fit_predict, metric_fn=rmse, greater_is_better=False, use_folds=use_folds)


def test_oof_roundtrip_keeps_ids_folds_targets_and_predictions(tmp_path):
    y, folds, cv = make_cv()
    ids = [f"row{i}" for i in range(12)]
    path = A.save_oof(tmp_path, ids, y, cv.oof, folds)
    frame = A.load_oof(tmp_path)
    assert path.name == "oof.csv"
    assert list(frame.columns) == ["id", "fold", "target", "pred"]
    assert frame["id"].tolist() == ids
    np.testing.assert_allclose(frame["pred"], cv.oof)


def test_multi_column_predictions_get_numbered_columns(tmp_path):
    ids = np.arange(4)
    A.save_oof(tmp_path, ids, np.eye(4)[:, :2], np.full((4, 2), 0.5), [0, 1, 0, 1])
    frame = A.load_oof(tmp_path)
    assert A.pred_columns(frame) == ["pred_0", "pred_1"]
    assert A.target_columns(frame) == ["target_0", "target_1"]


def test_row_count_mismatch_and_duplicate_ids_are_errors(tmp_path):
    with pytest.raises(A.ArtifactError, match="行数"):
        A.save_oof(tmp_path, [1, 2, 3], [0.0, 1.0], [0.0, 1.0, 2.0], [0, 1, 0])
    with pytest.raises(A.ArtifactError, match="重複"):
        A.save_oof(tmp_path, [1, 1], [0.0, 1.0], [0.0, 1.0], [0, 1])
    with pytest.raises(A.ArtifactError, match="行数"):
        A.save_test_pred(tmp_path, [1, 2, 3], [0.1, 0.2])
    with pytest.raises(A.ArtifactError, match="NaN"):
        A.save_test_pred(tmp_path, [1, 2], [0.1, float("nan")])


def test_load_oof_rejects_other_csv_files(tmp_path):
    (tmp_path / "oof.csv").write_text("id,value\n1,2\n")
    with pytest.raises(A.ArtifactError, match="形式"):
        A.load_oof(tmp_path)


def test_results_json_records_everything_needed_to_compare_runs(tmp_path):
    y, folds, cv = make_cv()
    A.save_oof(tmp_path, np.arange(12), y, cv.oof, folds)
    A.save_test_pred(tmp_path, np.arange(5), cv.test_pred)
    path = A.save_results(
        tmp_path,
        exp_name="exp000_sample/000",
        cv=cv,
        config={"lr": np.float64(0.1), "folds": (0, 1)},
        seed=7,
        fold_fingerprint="abc",
        root=tmp_path,
    )
    rec = json.loads(path.read_text())
    assert rec["schema_version"] == A.SCHEMA_VERSION
    assert rec["exp_name"] == "exp000_sample/000"
    assert rec["cv"]["score"] == pytest.approx(cv.cv_score)
    assert rec["cv"]["is_partial"] is False and rec["comparable"] is True
    assert rec["metric"] == {"name": "rmse", "greater_is_better": False}
    assert rec["seed"] == 7 and rec["folds"]["fingerprint"] == "abc"
    assert rec["config"] == {"lr": 0.1, "folds": [0, 1]}
    assert rec["evaluator"]["status"] == "unfrozen"
    assert set(rec["artifacts"]) == {"oof.csv", "test_pred.csv"}
    assert set(rec["git"]) == {"commit", "branch", "dirty"}
    assert A.load_results(tmp_path) == rec


@pytest.mark.parametrize(("use_folds", "debug"), [([0], False), (None, True)])
def test_partial_or_debug_runs_are_marked_not_comparable(tmp_path, use_folds, debug):
    _, _, cv = make_cv(use_folds)
    rec = json.loads(A.save_results(tmp_path, exp_name="x/000", cv=cv, debug=debug, root=tmp_path).read_text())
    assert rec["comparable"] is False


def test_ids_are_read_back_as_text(tmp_path):
    # "001" が 1 に、"NA" が欠損に変わると、id での突き合わせと提出ファイルの id が壊れる
    path = tmp_path / "x.csv"
    path.write_text("id,value\n001,0.5\nNA,\n1e3,nan\n")
    frame = A.read_id_csv(path)
    assert frame["id"].tolist() == ["001", "NA", "1e3"]
    assert frame["value"].isna().tolist() == [False, True, True]  # 値の列は通常どおり欠損として読む
    assert A.read_id_csv(path, "id")["id"].tolist() == ["001", "NA", "1e3"]
    with pytest.raises(A.ArtifactError, match="id 列"):
        A.read_id_csv(path, "row_id")


def test_oof_ids_keep_leading_zeros(tmp_path):
    A.save_oof(tmp_path, ["001", "002", "010"], [0.0, 1.0, 2.0], [0.1, 0.9, 2.1], [0, 1, 0])
    assert A.load_oof(tmp_path)["id"].tolist() == ["001", "002", "010"]


def test_an_id_column_named_like_a_value_column_is_not_counted_as_one(tmp_path):
    A.save_oof(tmp_path, [1, 2], [0.0, 1.0], [0.1, 0.9], [0, 1], id_col="target_id")
    frame = A.load_oof(tmp_path)
    assert A.target_columns(frame) == ["target"] and A.pred_columns(frame) == ["pred"]


def test_target_fingerprint_identifies_the_labels_not_their_storage(tmp_path):
    ids = np.arange(6)
    y = np.array([0.1, 1.5, 2.25, 3.0, 4.75, 5.5])
    base = A.target_fingerprint(ids, y)
    order = np.array([3, 0, 5, 1, 4, 2])
    assert A.target_fingerprint(ids[order], y[order]) == base  # 行の順番
    assert A.target_fingerprint(ids, y.astype(np.float32)) == base  # float32 で読んだ実験
    assert A.target_fingerprint(ids, y.reshape(-1, 1)) == base  # (n, 1)
    assert A.target_fingerprint(ids.astype(str), y) == base  # id の型
    assert A.target_fingerprint(ids, np.array([0, 1, 2, 3, 4, 5])) == A.target_fingerprint(ids, np.arange(6.0))
    assert A.target_fingerprint(ids, np.log1p(y)) != base  # 変換した目的変数は別物
    assert A.target_fingerprint(ids, y[::-1]) != base  # 行と正解の対応が違う
    assert A.target_fingerprint(ids, np.array(list("aabbcc"))) != A.target_fingerprint(ids, np.array(list("ababcc")))
    # oof.csv から読み直した正解でも同じ値になる（アンサンブルがメンバーと同じ系列に並ぶ）
    A.save_oof(tmp_path, ids, y.astype(np.float32), np.zeros(6), [0, 1, 0, 1, 0, 1])
    frame = A.load_oof(tmp_path)
    assert A.target_fingerprint(frame["id"], frame["target"].to_numpy()) == base


def test_results_json_explains_why_a_run_is_not_comparable(tmp_path):
    _, _, cv = make_cv()

    def save(**kwargs):
        return json.loads(A.save_results(tmp_path, exp_name="x/000", cv=cv, root=tmp_path, **kwargs).read_text())

    ok = save(n_fold_table=12, target_fp="t", fold_fingerprint="f")
    assert ok["comparable"] is True and ok["not_comparable_reasons"] == []
    assert ok["folds"] == {"fingerprint": "f", "n_table": 12, "validation": None} and ok["target"] == {
        "fingerprint": "t"
    }
    assert len(ok["evaluator"]["digest"]) == 12

    changed = save(evaluator_state={"status": "changed", "generation": 1, "changed": ["utils/cv.py"], "missing": []})
    assert changed["comparable"] is False and "評価器" in changed["not_comparable_reasons"][0]
    subset = save(n_fold_table=20)  # fold 表は 20 行あるのに、12 行だけで CV を回した
    assert subset["comparable"] is False and "一部の行" in subset["not_comparable_reasons"][0]
    told = save(not_comparable=["メンバー a/000 が比較対象外"])
    assert told["comparable"] is False and told["not_comparable_reasons"] == ["メンバー a/000 が比較対象外"]


def test_state_captured_at_the_start_is_recorded_as_given(tmp_path):
    # 学習中のコミットや編集が、結果の記録に混ざらないようにする
    _, _, cv = make_cv()
    git = {"commit": "a" * 40, "branch": "exp", "dirty": False}
    state = {"status": "frozen", "generation": 3, "changed": [], "missing": [], "digest": "d" * 12}
    path = A.save_results(tmp_path, exp_name="x/000", cv=cv, git=git, evaluator_state=state, root=tmp_path)
    rec = json.loads(path.read_text())
    assert rec["git"] == git and rec["evaluator"] == state


def test_the_evaluator_is_not_read_again_when_its_digest_is_given(tmp_path, monkeypatch):
    monkeypatch.setattr(A.evaluator, "code_digest", lambda root=None: pytest.fail("渡された digest を使う"))
    state = {"status": "frozen", "generation": 2, "digest": "d2"}
    cv = make_cv()[-1]
    A.save_results(tmp_path, exp_name="x/0", cv=cv, git={}, evaluator_state=state)
    assert A.load_results(tmp_path)["evaluator"] == state
    monkeypatch.setattr(A.evaluator, "code_digest", lambda root=None: "now")
    A.save_results(tmp_path, exp_name="x/0", cv=cv, git={}, evaluator_state={"status": "frozen"})
    assert A.load_results(tmp_path)["evaluator"]["digest"] == "now"


def test_results_record_the_hash_of_the_submission_the_run_wrote(tmp_path):
    # 提出の事前検査（tools/submit.py）が、送るファイルとその実行の対応を確かめるのに使う
    _, _, cv = make_cv()

    def save():
        return json.loads(A.save_results(tmp_path, exp_name="x/000", cv=cv, root=tmp_path).read_text())

    assert save()["submission"] == {"sha256": None}  # 提出ファイルを作らなかった実行
    content = b"id,target\n1,0.5\n"
    (tmp_path / "submission.csv").write_bytes(content)
    assert save()["submission"] == {"sha256": hashlib.sha256(content).hexdigest()}


def test_values_read_back_from_csv_are_bit_identical(tmp_path):
    rng = np.random.default_rng(0)
    values = rng.normal(size=500) * 10.0 ** rng.integers(-8, 8, size=500)
    A.save_oof(tmp_path, np.arange(500), values, values / 3.0, np.arange(500) % 5)
    frame = A.load_oof(tmp_path)
    assert (frame["target"].to_numpy() == values).all() and (frame["pred"].to_numpy() == values / 3.0).all()


def test_target_fingerprint_reads_numbers_stored_as_objects():
    ids = np.arange(4)
    assert A.target_fingerprint(ids, np.array([0, 1, 1, 0], dtype=object)) == A.target_fingerprint(ids, [0, 1, 1, 0])
    assert A.target_fingerprint(ids, np.array([0.0, -0.0, np.nan, 1.0])) == A.target_fingerprint(
        ids, np.array([-0.0, 0.0, float("nan"), 1.0])
    )


def test_results_describe_the_saved_oof_when_the_caller_gives_no_fingerprints(tmp_path):
    # 自作のループも、使った分割と正解の系列に入る（空のままだと、どの表で採点したのかが分からない）
    y, folds, cv = make_cv()
    ids = np.array([f"{i:03d}" for i in range(12)])
    A.save_oof(tmp_path, ids, y, cv.oof, folds)
    rec = json.loads(A.save_results(tmp_path, exp_name="x/000", cv=cv, root=tmp_path).read_text())
    assert rec["schema_version"] == 5 and rec["cv"]["target_dtype"] == "float64"
    assert rec["folds"]["fingerprint"] == fold_fingerprint(pd.DataFrame({"id": ids, "fold": folds}))
    assert rec["target"]["fingerprint"] == A.target_fingerprint(ids, y)


@pytest.mark.parametrize(
    "y",
    [
        np.array([0.1, 1e8 + 1, -3.3]),
        np.array([0.1, 1e8, -3.3], dtype=np.float32),
        np.array([1, 0, 2], dtype=np.int64),
        np.array([True, False, True]),
        np.array(["001", "NA", "x"]),  # 既定の読み方だと、数値や欠損に変わるラベル
    ],
)
def test_targets_come_back_from_oof_exactly_as_they_were_scored(tmp_path, y):
    A.save_oof(tmp_path, [1, 2, 3], y, np.zeros(3), [0, 1, 0])
    back = A.oof_targets(tmp_path, target_dtype(y))
    assert back.tolist() == y.tolist() and (back.dtype == y.dtype or y.dtype.kind == "U")


@pytest.mark.parametrize("labels", [["01", "1", "01", "1"], ["1.0", "1", "2", "2"]])
def test_digit_only_text_labels_are_fingerprinted_as_text(tmp_path, labels):
    # 再発防止: 数字だけの文字列が、保存する前は文字列、読み直したあとは数値として扱われ、正しい実行が「正解が違う」になった
    ids = np.arange(4)
    base = A.target_fingerprint(ids, np.array(labels))
    assert A.target_fingerprint(ids, np.array(labels, dtype=object)) == base
    A.save_oof(tmp_path, ids, np.array(labels), np.zeros(4), [0, 1, 0, 1])
    assert A.target_fingerprint(ids, A.oof_targets(tmp_path, "str")) == base
    assert A.target_fingerprint(ids, np.array(labels, dtype=float)) != base


@pytest.mark.parametrize(("text", "dtype"), [("256", "uint8"), ("0.5", "int64"), ("2", "bool"), ("", "int64")])
def test_targets_that_do_not_fit_the_recorded_type_are_an_error(tmp_path, text, dtype):
    (tmp_path / "oof.csv").write_text(f"id,fold,target,pred\n1,0,{text},0\n2,1,0,0\n")
    with pytest.raises(A.ArtifactError, match=dtype):
        A.oof_targets(tmp_path, dtype)


def test_results_record_the_hash_of_the_saved_oof(tmp_path):
    y, folds, cv = make_cv()
    path = A.save_oof(tmp_path, np.arange(12), y, cv.oof, folds)
    rec = json.loads(A.save_results(tmp_path, exp_name="x/000", cv=cv, root=tmp_path).read_text())
    assert rec["oof"] == {"sha256": hashlib.sha256(path.read_bytes()).hexdigest()}


@pytest.mark.parametrize(
    "content",
    [
        "[]",
        '{"cv": null}',
        '{"cv": []}',
        '{"metric": "rmse"}',
        '{"cv": {"all_folds": null}}',
        '{"cv": {"used_folds": 3}}',
        '{"comparable": "false"}',
        '{"not_comparable_reasons": "debug"}',
        '{"not_comparable_reasons": [1, "debug"]}',
        '{"evaluator": 3}',
        '{"submission": {"sha256": 5}}',
        '{"oof": {"sha256": {"a": 1}}}',
        '{"cv": {"target_dtype": 5}}',
        '{"folds": {"validation": "group"}}',
        '{"debug": "false"}',
        '{"test_pred": {"sha256": 5}}',
    ],
)
def test_records_with_a_broken_inside_are_refused_when_read(tmp_path, content):
    (tmp_path / "results.json").write_text(content)
    with pytest.raises(A.ArtifactError, match="results.json"):
        A.load_results(tmp_path)


def test_a_run_that_wrote_only_its_record_still_reads(tmp_path):
    # 再発防止: 正解の型が未設定の実行（oof.csv を残さない自作ループ）の null を、壊れた記録として扱っていた
    cv = replace(make_cv()[-1], target_dtype="")
    A.save_results(tmp_path, exp_name="x/000", cv=cv, root=tmp_path)
    rec = A.load_results(tmp_path)
    assert rec["cv"]["target_dtype"] is None and rec["folds"]["validation"] is None
    assert rec["oof"] == rec["test_pred"] == rec["submission"] == {"sha256": None}


def test_results_record_the_hash_of_the_test_predictions(tmp_path):
    # アンサンブルが、混ぜるテスト予測が CV と同じ実行のものかを確かめるのに使う
    _, _, cv = make_cv()
    path = A.save_test_pred(tmp_path, np.arange(5), cv.test_pred)
    A.save_results(tmp_path, exp_name="x/000", cv=cv, root=tmp_path)
    assert A.load_results(tmp_path)["test_pred"] == {"sha256": hashlib.sha256(path.read_bytes()).hexdigest()}


@pytest.mark.parametrize(
    ("use_folds", "settings", "reason"),
    [
        (None, {"debug": True}, "debug 実行"),
        ([0], {}, "一部の fold だけ"),
        (None, {"evaluator_state": {"status": "changed", "digest": "d"}}, "評価器が凍結後に変更されている"),
        (None, {"n_fold_table": 20}, "学習データの一部の行だけ"),
        (None, {"n_fold_table": 12}, None),
    ],
)
def test_the_state_of_a_record_says_why_it_cannot_be_compared(tmp_path, use_folds, settings, reason):
    # comparable と理由の一覧を書き換えても、実行の状態（debug など）からは同じ理由が分かる
    cv = make_cv(use_folds)[-1]
    A.save_results(tmp_path, exp_name="x/000", cv=cv, root=tmp_path, **settings)
    rec = A.load_results(tmp_path)
    expected = [] if reason is None else [reason]
    assert rec["not_comparable_reasons"] == expected
    assert A.record_state_reasons(rec | {"comparable": True, "not_comparable_reasons": []}) == expected


def test_the_state_of_any_readable_record_can_be_asked(tmp_path, damaged_copies):
    # 提出の事前検査が、壊れた記録でも例外で落ちずに理由を出せるように
    A.save_results(tmp_path, exp_name="x/000", cv=make_cv()[-1], root=tmp_path)
    good = json.loads((tmp_path / "results.json").read_text())
    for _, _, damaged in damaged_copies(good):
        (tmp_path / "results.json").write_text(json.dumps(damaged))
        try:
            record = A.load_results(tmp_path)
        except A.ArtifactError:
            continue
        assert all(isinstance(reason, str) for reason in A.record_state_reasons(record))
    assert A.record_state_reasons({}) == []


@pytest.mark.parametrize("dtype", ["x", "float128x", "int", "<U0x"])
def test_a_recorded_target_type_that_is_not_a_type_is_refused(tmp_path, dtype):
    # 再発防止: 型の名前でない文字列を numpy に渡して TypeError で落ち、アンサンブルがトレースバックで終わった
    A.save_oof(tmp_path, [1, 2], np.array([0.0, 1.0]), np.array([0.1, 0.9]), np.array([0, 1]))
    if dtype == "int":
        assert A.oof_targets(tmp_path, dtype).dtype.kind == "i"  # 対照: 本物の型の名前は通る
    else:
        with pytest.raises(A.ArtifactError, match="正解の型"):
            A.oof_targets(tmp_path, dtype)
