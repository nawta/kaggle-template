import json

import numpy as np
import pytest

from utils import artifacts as A
from utils.cv import run_cv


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
