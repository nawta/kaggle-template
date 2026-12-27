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
    first, fp1 = F.load_or_make_folds(path, ids, n_splits=5, seed=0)
    # 行を並べ替えて読み直しても、同じ id には同じ fold が返る
    order = np.random.default_rng(1).permutation(50)
    second, fp2 = F.load_or_make_folds(path, ids[order], n_splits=5, seed=0)
    assert fp1 == fp2
    assert (first[order] == second).all()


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
