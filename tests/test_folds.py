from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from utils import folds as F


def test_kfold_assigns_every_row_once_and_is_reproducible():
    ids = np.arange(103)
    a = F.make_folds(ids, n_splits=5, seed=1)
    b = F.make_folds(ids, n_splits=5, seed=1)
    c = F.make_folds(ids, n_splits=5, seed=2)
    assert list(a.columns) == ["id", "fold"]
    assert sorted(a["fold"].unique()) == [0, 1, 2, 3, 4]
    assert a["fold"].value_counts().max() - a["fold"].value_counts().min() <= 1
    pd.testing.assert_frame_equal(a, b)
    assert not a["fold"].equals(c["fold"])


def test_stratified_keeps_class_ratio():
    y = np.array([0] * 80 + [1] * 20)
    out = F.make_folds(np.arange(100), y=y, n_splits=5, seed=0, strategy="stratified")
    for _, part in pd.DataFrame({"fold": out["fold"], "y": y}).groupby("fold"):
        assert part["y"].sum() == 4


def test_stratified_with_bins_balances_a_continuous_target():
    rng = np.random.default_rng(0)
    y = rng.normal(size=500)
    out = F.make_folds(np.arange(500), y=y, n_splits=5, seed=0, strategy="stratified", stratify_bins=10)
    means = pd.DataFrame({"fold": out["fold"], "y": y}).groupby("fold")["y"].mean()
    assert means.abs().max() < 0.1


@pytest.mark.parametrize("strategy", ["group", "stratified_group"])
def test_group_strategies_never_split_a_group(strategy):
    rng = np.random.default_rng(0)
    groups = rng.integers(0, 30, size=300)
    y = rng.integers(0, 2, size=300)
    out = F.make_folds(np.arange(300), y=y, groups=groups, n_splits=5, seed=0, strategy=strategy)
    F.assert_no_group_overlap(out["fold"], groups)
    assert out["fold"].nunique() == 5


def test_group_kfold_is_reproducible_and_seed_dependent():
    groups = np.repeat(np.arange(20), 5)  # 同じ大きさの group が20個
    a = F.make_folds(np.arange(100), groups=groups, n_splits=5, seed=0, strategy="group")
    b = F.make_folds(np.arange(100), groups=groups, n_splits=5, seed=0, strategy="group")
    c = F.make_folds(np.arange(100), groups=groups, n_splits=5, seed=1, strategy="group")
    pd.testing.assert_frame_equal(a, b)
    assert not a["fold"].equals(c["fold"])


def test_group_overlap_is_detected():
    with pytest.raises(F.FoldError, match="複数 fold"):
        F.assert_no_group_overlap([0, 1, 0, 1], ["a", "a", "b", "b"])


@pytest.mark.parametrize(
    ("kwargs", "message"),
    [
        ({"ids": [1, 1, 2]}, "重複"),
        ({"ids": [1, 2, 3], "n_splits": 2, "strategy": "stratified"}, "y が必要"),
        ({"ids": [1, 2, 3], "n_splits": 2, "strategy": "group"}, "groups が必要"),
        ({"ids": [1, 2, 3], "strategy": "magic"}, "strategy"),
        ({"ids": [1, 2, 3], "n_splits": 5}, "n_splits"),
        ({"ids": [1, 2, 3, 4], "strategy": "group", "groups": ["a", "a", "a", "a"], "n_splits": 2}, "group の種類"),
    ],
)
def test_bad_requests_are_rejected(kwargs, message):
    with pytest.raises(F.FoldError, match=message):
        F.make_folds(**kwargs)


def test_align_follows_id_order_not_row_order():
    table = pd.DataFrame({"id": ["a", "b", "c", "d"], "fold": [0, 1, 2, 3]})
    assert F.align_folds(table, ["d", "a", "c"]).tolist() == [3, 0, 2]


def test_align_rejects_unknown_and_duplicate_ids():
    table = pd.DataFrame({"id": [1, 2, 3], "fold": [0, 1, 0]})
    with pytest.raises(F.FoldError, match="fold 表に無い id"):
        F.align_folds(table, [1, 2, 99])
    with pytest.raises(F.FoldError, match="重複"):
        F.align_folds(table, [1, 1, 2])


def test_fingerprint_ignores_row_order_but_sees_assignment_changes():
    table = pd.DataFrame({"id": [1, 2, 3, 4], "fold": [0, 1, 0, 1]})
    shuffled = table.sample(frac=1.0, random_state=0)
    changed = table.assign(fold=[1, 0, 0, 1])
    assert F.fold_fingerprint(table) == F.fold_fingerprint(shuffled)
    assert F.fold_fingerprint(table) != F.fold_fingerprint(changed)


def test_save_and_load_roundtrip_with_meta(tmp_path):
    table = F.make_folds(np.arange(20), n_splits=4, seed=3)
    path = F.save_folds(table, tmp_path / "folds" / "default.csv", meta={"strategy": "kfold", "seed": 3})
    loaded = F.load_folds(path)
    meta = F.load_folds_meta(path)
    assert F.fold_fingerprint(loaded) == F.fold_fingerprint(table) == meta["fingerprint"]
    assert meta["n_rows"] == 20 and meta["n_folds"] == 4 and meta["seed"] == 3


def test_load_or_make_reuses_the_saved_table(tmp_path):
    path = tmp_path / "default.csv"
    ids = np.arange(50)
    first = F.load_or_make_folds(path, ids, n_splits=5, seed=0)
    # 行を並べ替えて読み直しても、同じ id には同じ fold が返る
    order = np.random.default_rng(1).permutation(50)
    second = F.load_or_make_folds(path, ids[order], n_splits=5, seed=0)
    assert first.fingerprint == second.fingerprint
    assert (first.folds[order] == second.folds).all()
    assert (first.created, second.created) == (True, False)
    assert first.n_table == second.n_table == 50


def test_groups_with_a_non_group_strategy_are_rejected_instead_of_ignored(tmp_path):
    # groups を渡したのに kfold で分割すると、同じ group が学習側と検証側に分かれる
    groups = np.repeat(np.arange(10), 5)
    with pytest.raises(F.FoldError, match="group を見ません"):
        F.make_folds(np.arange(50), groups=groups, n_splits=5)
    path = tmp_path / "default.csv"
    with pytest.raises(F.FoldError, match="group を見ません"):
        F.load_or_make_folds(path, np.arange(50), groups=groups, n_splits=5)
    assert not path.exists()
    # 既にある kfold の表を、groups 付きで使い回すのも止める
    F.load_or_make_folds(path, np.arange(50), n_splits=5)
    with pytest.raises(F.FoldError, match="group を見ません"):
        F.load_or_make_folds(path, np.arange(50), groups=groups, n_splits=5)


def test_missing_group_values_are_rejected():
    groups = np.array(["a", "a", None, "b", "b", "c"], dtype=object)
    with pytest.raises(F.FoldError, match="欠損"):
        F.make_folds(np.arange(6), groups=groups, n_splits=2, strategy="group")


def test_reused_group_table_is_checked_against_the_groups_passed_now(tmp_path):
    path = tmp_path / "g.csv"
    groups = np.repeat(np.arange(10), 5)
    F.load_or_make_folds(path, np.arange(50), groups=groups, n_splits=5, strategy="group")
    F.load_or_make_folds(path, np.arange(50), groups=groups, n_splits=5, strategy="group")  # 同じ group なら通る
    shifted = np.roll(groups, 1)  # group の定義が変わった（列を取り違えた、など）
    with pytest.raises(F.FoldError, match="複数 fold"):
        F.load_or_make_folds(path, np.arange(50), groups=shifted, n_splits=5, strategy="group")


@pytest.mark.parametrize("ids", [["001", "002", "010", "100", "NA", "null"], [1.5, 2.0, 3.25, 4.0, 5.0, 6.0]])
def test_ids_survive_the_csv_roundtrip_unchanged(tmp_path, ids):
    # "001" が 1 に、"NA" が欠損に変わると、2回目の実行で「fold 表に無い id」になる
    path = tmp_path / "default.csv"
    first = F.load_or_make_folds(path, ids, n_splits=2, seed=0)
    second = F.load_or_make_folds(path, ids, n_splits=2, seed=0)
    assert (first.folds == second.folds).all() and first.fingerprint == second.fingerprint
    assert F.load_folds(path)["id"].tolist() == [str(i) for i in ids]


def test_ids_that_collide_as_text_are_rejected(tmp_path):
    table = pd.DataFrame({"id": np.array([1, "1", 2], dtype=object), "fold": [0, 1, 0]})
    with pytest.raises(F.FoldError, match="重複"):
        F.save_folds(table, tmp_path / "x.csv")


def test_rows_dropped_before_cv_are_reported_unless_allowed(tmp_path):
    # 前処理で行が落ちたまま CV を回すと、少ない行で採点したスコアが他の実験と並んでしまう
    path = tmp_path / "default.csv"
    F.load_or_make_folds(path, np.arange(50), n_splits=5, seed=0)
    with pytest.raises(F.FoldError, match="50 行のうち 10 行"):
        F.load_or_make_folds(path, np.arange(40), n_splits=5, seed=0)
    subset = F.load_or_make_folds(path, np.arange(40), n_splits=5, seed=0, allow_subset=True)
    assert len(subset.folds) == 40 and subset.n_table == 50


def test_table_edited_after_creation_is_rejected(tmp_path):
    path = tmp_path / "default.csv"
    F.load_or_make_folds(path, np.arange(20), n_splits=4, seed=0)
    table = F.load_folds(path)
    table.loc[0, "fold"] = (table.loc[0, "fold"] + 1) % 4  # 1行だけ別の fold に動かす
    table.to_csv(path, index=False)
    with pytest.raises(F.FoldError, match="書き換えられています"):
        F.load_or_make_folds(path, np.arange(20), n_splits=4, seed=0)


def test_stratify_bins_is_part_of_the_creation_conditions(tmp_path):
    path = tmp_path / "default.csv"
    y = np.random.default_rng(0).normal(size=60)
    F.load_or_make_folds(path, np.arange(60), y=y, n_splits=3, strategy="stratified", stratify_bins=5)
    with pytest.raises(F.FoldError, match="stratify_bins"):
        F.load_or_make_folds(path, np.arange(60), y=y, n_splits=3, strategy="stratified", stratify_bins=10)


def test_load_or_make_refuses_silent_resplit(tmp_path):
    path = tmp_path / "default.csv"
    F.load_or_make_folds(path, np.arange(50), n_splits=5, seed=0)
    with pytest.raises(F.FoldError, match="作成条件"):
        F.load_or_make_folds(path, np.arange(50), n_splits=4, seed=0)
    with pytest.raises(F.FoldError, match="作成条件"):
        F.load_or_make_folds(path, np.arange(50), n_splits=5, seed=1)


def test_custom_fold_column_with_train_only_rows_can_be_saved(tmp_path):
    table = pd.DataFrame({"row_id": list("abcdef"), "fold": [-1, -1, 0, 0, 1, 1]})
    path = F.save_folds(table, tmp_path / "ts.csv", meta={"strategy": "custom-time"})
    assert F.load_folds_meta(path)["n_folds"] == 2
    assert F.align_folds(F.load_folds(path), ["f", "a"]).tolist() == [1, -1]


def test_fold_summary_reports_size_and_target_mean():
    out = F.fold_summary([0, 0, 1, 1], y=[1.0, 3.0, 5.0, 7.0])
    assert out["n"].tolist() == [2, 2]
    assert out["y_mean"].tolist() == [2.0, 6.0]


def test_fold_summary_counts_classes_for_text_labels():
    out = F.fold_summary([0, 0, 1, 1], y=["cat", "dog", "cat", "cat"])
    assert out["n"].tolist() == [2, 2]
    assert out["cat"].tolist() == [1, 2] and out["dog"].tolist() == [1, 0]


def test_a_row_subset_cannot_create_the_table(tmp_path):
    with pytest.raises(F.FoldError, match="まだありません"):
        F.load_or_make_folds(tmp_path / "default.csv", np.arange(30), n_splits=5, allow_subset=True)
    assert not (tmp_path / "default.csv").exists()


def test_hand_made_tables_accept_groups_and_still_check_the_overlap(tmp_path):
    # 時系列などで自分で作った表（strategy は自由な名前）。group を渡せば、実際の重なりを確かめる
    groups = np.repeat(np.arange(6), 2)
    table = pd.DataFrame({"id": np.arange(12), "fold": np.repeat([0, 1, 2], 4)})
    path = F.save_folds(table, tmp_path / "time.csv", meta={"strategy": "custom-time"})
    done = F.load_or_make_folds(path, np.arange(12), groups=groups, strategy="custom-time")
    assert done.folds.tolist() == table["fold"].tolist() and not done.created
    with pytest.raises(F.FoldError, match="複数 fold"):
        F.load_or_make_folds(path, np.arange(12), groups=np.arange(12) % 2, strategy="custom-time")


def test_removing_a_table_removes_its_meta_too(tmp_path):
    path = tmp_path / "default.csv"
    F.load_or_make_folds(path, np.arange(20), n_splits=4)
    assert path.exists() and Path(str(path) + ".meta.json").exists()
    F.remove_folds(path)
    assert list(tmp_path.iterdir()) == []
    F.remove_folds(path)  # 無くてもエラーにしない


def test_a_table_without_its_metadata_is_an_error_naming_the_file(tmp_path):
    # 再発防止: meta が無いと、作成条件と書き換えの検査が両方とも黙って飛ばされていた
    path = tmp_path / "default.csv"
    F.load_or_make_folds(path, np.arange(20), n_splits=4, seed=0)
    meta = Path(str(path) + ".meta.json")
    kept = meta.read_text()
    meta.unlink()
    with pytest.raises(F.FoldError, match="default.csv.meta.json"):
        F.load_or_make_folds(path, np.arange(20), n_splits=4, seed=0)
    meta.write_text('{"strategy": "kfold"}')  # 照合する値が無い meta も、書き換えの検査を通ったことにしない
    with pytest.raises(F.FoldError, match="fingerprint"):
        F.load_or_make_folds(path, np.arange(20), n_splits=4, seed=0)
    meta.write_text(kept)
    assert not F.load_or_make_folds(path, np.arange(20), n_splits=4, seed=0).created


@pytest.mark.parametrize("as_times", [np.asarray, lambda days: pd.Timestamp("2027-01-01") + pd.to_timedelta(days, "D")])
def test_fold_numbers_must_follow_time(as_times):
    fold = np.repeat([-1, 0, 1], 3)
    F.assert_folds_follow_time(fold, as_times(np.arange(9)))
    F.assert_folds_follow_time(fold, as_times([0, 1, 2, 2, 3, 4, 4, 5, 6]))  # 境目の同じ時刻は「未来」ではない
    with pytest.raises(F.FoldError, match="fold 1"):
        F.assert_folds_follow_time(fold, as_times([0, 1, 2, 3, 4, 8, 6, 7, 5]))
    with pytest.raises(F.FoldError, match="fold 0"):  # 常に学習側の行（-1）が、検証より未来にある
        F.assert_folds_follow_time(fold, as_times([0, 1, 9, 3, 4, 5, 6, 7, 8]))


@pytest.mark.parametrize(
    ("times", "message"),
    [
        ([1.0, np.nan, 3.0, 4.0], "欠損"),
        ([1, 2, 3], "長さ"),
        (["9/1/2026", "10/1/2026", "11/1/2026", "12/1/2026"], "datetime"),  # 文字列のまま比べると順番が狂う
    ],
)
def test_times_that_cannot_be_ordered_are_rejected(times, message):
    with pytest.raises(F.FoldError, match=message):
        F.assert_folds_follow_time([0, 0, 1, 1], times)


def test_groups_on_both_sides_of_a_validation_fold_are_found_in_always_train_rows_too():
    # 再発防止: fold=-1（常に学習側）の行を除いてから重なりを数えていたので、同じ患者が学習側と検証側にいても通った
    with pytest.raises(F.FoldError, match="'A'"):
        F.assert_no_group_overlap([-1, 0, 1], ["A", "A", "B"])
    F.assert_no_group_overlap([-1, -1, 0, 1], ["X", "X", "A", "B"])  # 学習側だけにいる group は問題ない


def test_missing_groups_are_rejected_when_a_table_is_reused(tmp_path):
    # groupby は欠損の group を黙って外すので、重なりの検査をすり抜ける
    path = tmp_path / "g.csv"
    groups = np.repeat(np.arange(10), 5).astype(float)
    F.load_or_make_folds(path, np.arange(50), groups=groups, n_splits=5, strategy="group")
    groups[3] = np.nan
    with pytest.raises(F.FoldError, match="欠損"):
        F.load_or_make_folds(path, np.arange(50), groups=groups, n_splits=5, strategy="group")


@pytest.mark.parametrize("missing", [np.nan, None, pd.NA])
def test_missing_groups_are_found_among_text_groups(tmp_path, missing):
    # 再発防止: np.asarray が ["A", nan] の nan を文字列の "nan" に変えるので、欠損の検査を通っていた
    groups = ["A", missing, "B", "C"]
    with pytest.raises(F.FoldError, match="欠損"):
        F.assert_no_group_overlap([0, 0, 1, 1], groups)
    path = tmp_path / "g.csv"
    with pytest.raises(F.FoldError, match="欠損"):
        F.load_or_make_folds(path, np.arange(4), groups=groups, n_splits=2, strategy="group")
    F.load_or_make_folds(path, np.arange(4), groups=list("AABC"), n_splits=2, strategy="group")
    with pytest.raises(F.FoldError, match="欠損"):  # 既にある表を使い回すとき
        F.load_or_make_folds(path, np.arange(4), groups=groups, n_splits=2, strategy="group")
