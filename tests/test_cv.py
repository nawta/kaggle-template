import numpy as np
import pytest

from utils.cv import CVError, run_cv


def rmse(y_true, y_pred):
    return float(np.sqrt(np.mean((np.asarray(y_true) - np.asarray(y_pred)) ** 2)))


@pytest.fixture
def data():
    rng = np.random.default_rng(0)
    y = rng.normal(size=60)
    folds = np.arange(60) % 3
    return y, folds


def test_oof_is_complete_and_score_is_computed_on_the_pooled_oof(data):
    y, folds = data
    seen = []

    def fit_predict(train_idx, valid_idx, fold):
        assert set(train_idx).isdisjoint(valid_idx)
        seen.append(fold)
        return np.full(len(valid_idx), y[train_idx].mean())

    res = run_cv(y, folds, fit_predict, metric_fn=rmse, greater_is_better=False)
    assert seen == [0, 1, 2]
    assert np.isfinite(res.oof).all() and res.oof.shape == (60,)
    assert res.cv_score == pytest.approx(rmse(y, res.oof))
    assert not res.is_partial and res.n_scored == 60
    assert set(res.fold_scores) == {0, 1, 2}
    assert res.to_dict()["fold_scores"].keys() == {"0", "1", "2"}


def test_default_metric_comes_from_competition_metric(data):
    from competition import metric

    y, folds = data
    res = run_cv(y, folds, lambda tr, va, k: np.zeros(len(va)))
    assert res.metric_name == metric.METRIC_NAME
    assert res.greater_is_better == metric.GREATER_IS_BETTER
    assert res.cv_score == pytest.approx(metric.score(y, np.zeros(60)))


def test_partial_run_is_flagged_and_unvalidated_rows_stay_empty(data):
    y, folds = data
    res = run_cv(y, folds, lambda tr, va, k: np.zeros(len(va)), metric_fn=rmse, greater_is_better=False, use_folds=[0])
    assert res.is_partial and res.used_folds == [0] and res.all_folds == [0, 1, 2]
    assert res.n_scored == 20
    assert np.isnan(res.oof[folds != 0]).all()
    assert res.cv_score == pytest.approx(rmse(y[folds == 0], np.zeros(20)))


def test_test_predictions_are_averaged_over_folds(data):
    y, folds = data

    def fit_predict(train_idx, valid_idx, fold):
        return np.zeros(len(valid_idx)), np.full(4, float(fold))

    res = run_cv(y, folds, fit_predict, metric_fn=rmse, greater_is_better=False)
    assert res.test_pred.tolist() == [1.0] * 4


def test_multi_column_predictions_are_supported():
    y = np.eye(3)[np.arange(30) % 3]
    folds = np.arange(30) % 2

    def fit_predict(train_idx, valid_idx, fold):
        return np.full((len(valid_idx), 3), 1 / 3)

    res = run_cv(y, folds, fit_predict, metric_fn=rmse, greater_is_better=False)
    assert res.oof.shape == (30, 3)


def test_short_prediction_is_an_error_not_a_shorter_oof(data):
    y, folds = data
    with pytest.raises(CVError, match="行が落ちて"):
        run_cv(y, folds, lambda tr, va, k: np.zeros(len(va) - 1), metric_fn=rmse, greater_is_better=False)


def test_nan_prediction_is_an_error(data):
    y, folds = data

    def fit_predict(train_idx, valid_idx, fold):
        out = np.zeros(len(valid_idx))
        out[0] = np.nan
        return out

    with pytest.raises(CVError, match="NaN"):
        run_cv(y, folds, fit_predict, metric_fn=rmse, greater_is_better=False)


def test_inconsistent_test_predictions_are_errors(data):
    y, folds = data

    def sometimes(train_idx, valid_idx, fold):
        return (np.zeros(len(valid_idx)), np.zeros(3)) if fold == 0 else np.zeros(len(valid_idx))

    def missing_first(train_idx, valid_idx, fold):
        return np.zeros(len(valid_idx)) if fold == 0 else (np.zeros(len(valid_idx)), np.zeros(3))

    def different_shape(train_idx, valid_idx, fold):
        return np.zeros(len(valid_idx)), np.zeros(3 + fold)

    for bad in (sometimes, missing_first, different_shape):
        with pytest.raises(CVError):
            run_cv(y, folds, bad, metric_fn=rmse, greater_is_better=False)


def test_train_only_rows_are_never_validated():
    y = np.arange(12, dtype=float)
    folds = np.array([-1] * 4 + [0] * 4 + [1] * 4)
    trains = {}

    def fit_predict(train_idx, valid_idx, fold):
        trains[fold] = set(train_idx.tolist())
        return np.zeros(len(valid_idx))

    res = run_cv(y, folds, fit_predict, metric_fn=rmse, greater_is_better=False)
    assert {0, 1, 2, 3} <= trains[0] and {0, 1, 2, 3} <= trains[1]
    assert np.isnan(res.oof[:4]).all() and np.isfinite(res.oof[4:]).all()
    assert res.n_scored == 8 and not res.is_partial


def test_past_mode_trains_only_on_earlier_blocks():
    y = np.arange(12, dtype=float)
    folds = np.array([-1] * 4 + [0] * 4 + [1] * 4)
    trains = {}

    def fit_predict(train_idx, valid_idx, fold):
        trains[fold] = train_idx.tolist()
        return np.zeros(len(valid_idx))

    run_cv(y, folds, fit_predict, metric_fn=rmse, greater_is_better=False, train_on="past")
    assert trains[0] == [0, 1, 2, 3]
    assert trains[1] == [0, 1, 2, 3, 4, 5, 6, 7]


def test_past_mode_without_a_warmup_block_is_rejected():
    y = np.arange(8, dtype=float)
    folds = np.array([0] * 4 + [1] * 4)
    with pytest.raises(CVError, match="学習データが0行"):
        run_cv(y, folds, lambda tr, va, k: np.zeros(len(va)), metric_fn=rmse, greater_is_better=False, train_on="past")


@pytest.mark.parametrize(
    ("kwargs", "message"),
    [
        ({"folds": np.zeros(5, dtype=int)}, "shape"),
        ({"folds": np.zeros(60)}, "整数"),
        ({"folds": np.zeros(60, dtype=int)}, "2つ以上"),
        ({"use_folds": [7]}, "存在しない fold"),
        ({"use_folds": []}, "空"),
        ({"train_on": "future"}, "train_on"),
    ],
)
def test_bad_arguments_are_rejected(data, kwargs, message):
    y, folds = data
    args = {"folds": folds, "metric_fn": rmse, "greater_is_better": False, **kwargs}
    with pytest.raises(CVError, match=message):
        run_cv(y, args.pop("folds"), lambda tr, va, k: np.zeros(len(va)), **args)


def test_custom_metric_requires_a_direction(data):
    y, folds = data
    with pytest.raises(CVError, match="greater_is_better"):
        run_cv(y, folds, lambda tr, va, k: np.zeros(len(va)), metric_fn=rmse)
