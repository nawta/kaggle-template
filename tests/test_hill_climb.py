import numpy as np
import pytest
from click.testing import CliRunner

from tools import hill_climb as T
from utils import artifacts as A


def rmse(y_true, y_pred):
    return float(np.sqrt(np.mean((np.asarray(y_true) - np.asarray(y_pred)) ** 2)))


def neg_rmse(y_true, y_pred):
    return -rmse(y_true, y_pred)


@pytest.fixture
def problem():
    """誤差が独立な2モデルと、まったく役に立たない1モデル。"""
    rng = np.random.default_rng(0)
    n = 400
    y = rng.normal(size=n)
    preds = {
        "a": (y + rng.normal(scale=0.5, size=n))[:, None],
        "b": (y + rng.normal(scale=0.5, size=n))[:, None],
        # 大きく偏った予測。少しでも混ぜると悪化する
        "noise": 10.0 + rng.normal(scale=3.0, size=(n, 1)),
    }
    return y[:, None], np.arange(n) % 4, preds


def save_run(root, name, y, folds, pred, *, ids=None, with_test=True):
    run = root / "output" / "experiments" / name
    ids = np.arange(len(folds)) if ids is None else ids
    A.save_oof(run, ids, y[:, 0], pred[:, 0], folds)
    if with_test:
        A.save_test_pred(run, np.arange(7), np.full(7, float(len(name))))
    return run


def test_blend_beats_the_best_single_model_and_ignores_noise(problem):
    y, _, preds = problem
    weights, score, history = T.hill_climb(y, preds, rmse, greater_is_better=False)
    singles = {k: rmse(y[:, 0], v[:, 0]) for k, v in preds.items()}
    assert score < min(singles.values())
    assert weights["noise"] == 0.0
    assert sum(weights.values()) == pytest.approx(1.0)
    assert 0.3 < weights["a"] < 0.7
    assert history[0] == {
        "step": 0,
        "added": max(singles, key=lambda k: -singles[k]),
        "weight": 1.0,
        "score": min(singles.values()),
    }
    assert history[-1]["score"] == pytest.approx(score)
    assert rmse(y[:, 0], T.blend(preds, weights)[:, 0]) == pytest.approx(score)


def test_direction_of_the_metric_is_respected(problem):
    y, _, preds = problem
    low, _, _ = T.hill_climb(y, preds, rmse, greater_is_better=False)
    high, _, _ = T.hill_climb(y, preds, neg_rmse, greater_is_better=True)
    assert low == high


def test_a_small_share_of_a_weaker_model_is_found():
    """強いモデルに弱いモデルを少しだけ混ぜると良くなる場合（半々では悪化する）も見つける。"""
    rng = np.random.default_rng(1)
    y = rng.normal(size=2000)
    shared = rng.normal(size=2000)
    strong = y + 0.5 * shared + rng.normal(scale=0.2, size=2000)
    weak = y + 0.5 * shared + rng.normal(scale=0.9, size=2000)
    preds = {"strong": strong[:, None], "weak": weak[:, None]}
    assert rmse(y, (strong + weak) / 2) > rmse(y, strong)  # 半々のブレンドは単体より悪い
    weights, score, _ = T.hill_climb(y[:, None], preds, rmse, greater_is_better=False)
    assert score < rmse(y, strong)
    assert 0.0 < weights["weak"] < 0.2


def test_bad_weight_step_is_rejected(problem):
    y, _, preds = problem
    with pytest.raises(T.EnsembleError, match="weight_step"):
        T.hill_climb(y, preds, rmse, greater_is_better=False, weight_step=0.0)


def test_min_delta_stops_the_search_early(problem):
    y, _, preds = problem
    weights, _, history = T.hill_climb(y, preds, rmse, greater_is_better=False, min_delta=10.0)
    assert len(history) == 1 and sorted(weights.values()) == [0.0, 0.0, 1.0]


def test_nested_estimate_uses_weights_chosen_without_the_scored_fold(problem):
    y, folds, preds = problem
    nested = T.nested_oof(y, folds, preds, rmse, greater_is_better=False)
    assert np.isfinite(nested).all() and nested.shape == (400, 1)
    _, optimistic, _ = T.hill_climb(y, preds, rmse, greater_is_better=False)
    # 重み選びに使っていない行で測るので、楽観的な値より良くはならない（ほぼ同じか少し悪い）
    assert rmse(y, nested) >= optimistic - 1e-9
    assert rmse(y, nested) < min(rmse(y, v) for v in preds.values())


def test_runs_are_aligned_by_id_even_when_rows_are_shuffled(tmp_path, problem):
    y, folds, preds = problem
    a = save_run(tmp_path, "exp001_a/000", y, folds, preds["a"])
    order = np.random.default_rng(1).permutation(len(folds))
    b = save_run(tmp_path, "exp002_b/000", y[order], folds[order], preds["b"][order], ids=order)
    base, loaded = T.load_runs([a, b])
    assert list(loaded) == ["exp001_a/000", "exp002_b/000"]
    np.testing.assert_allclose(loaded["exp002_b/000"], preds["b"])
    assert base["id"].tolist() == list(range(len(folds)))


def test_mismatched_runs_are_rejected(tmp_path, problem):
    y, folds, preds = problem
    a = save_run(tmp_path, "exp001_a/000", y, folds, preds["a"])
    other_folds = save_run(tmp_path, "exp002_b/000", y, (folds + 1) % 4, preds["b"])
    other_ids = save_run(tmp_path, "exp003_c/000", y, folds, preds["b"], ids=np.arange(len(folds)) + 1)
    other_target = save_run(tmp_path, "exp004_d/000", y + 1.0, folds, preds["b"])
    partial_pred = preds["b"].copy()
    partial_pred[folds == 3] = np.nan
    partial = save_run(tmp_path, "exp005_e/000", y, folds, partial_pred)
    for bad, message in [
        (other_folds, "fold の割り当て"),
        (other_ids, "id の集合"),
        (other_target, "正解ラベル"),
        (partial, "未予測"),
    ]:
        with pytest.raises(T.EnsembleError, match=message):
            T.load_runs([a, bad])
    with pytest.raises(T.EnsembleError, match="2つ以上"):
        T.load_runs([a])
    with pytest.raises(T.EnsembleError, match="2回"):
        T.load_runs([a, a])


def test_cli_writes_an_ensemble_run_that_looks_like_any_other_experiment(tmp_path, problem, monkeypatch):
    y, folds, preds = problem
    a = save_run(tmp_path, "exp001_a/000", y, folds, preds["a"])
    b = save_run(tmp_path, "exp002_b/000", y, folds, preds["b"])
    monkeypatch.setattr(T.C, "project_root", lambda: tmp_path)

    result = CliRunner().invoke(T.main, [str(a), str(b), "--name", "v1"])
    assert result.exit_code == 0, result.output
    out = tmp_path / "output" / "experiments" / "ensemble" / "v1"
    record = A.load_results(out)
    assert record["exp_name"] == "ensemble/v1" and record["comparable"] is True
    assert record["cv"]["score"] == pytest.approx(record["extra"]["cv_nested"])
    assert record["extra"]["cv_nested"] >= record["extra"]["cv_optimistic"] - 1e-9
    assert sum(record["extra"]["weights"].values()) == pytest.approx(1.0)
    assert A.load_oof(out)["pred"].notna().all()
    test_pred = (out / "test_pred.csv").read_text().splitlines()
    assert len(test_pred) == 8  # ヘッダー + 7行
    # 両モデルの名前は同じ長さ（12文字）なので、どんな重みでもブレンド結果は 12.0
    assert float(test_pred[1].split(",")[1]) == pytest.approx(12.0)


def test_cli_reports_mismatch_with_exit_code_2(tmp_path, problem, monkeypatch):
    y, folds, preds = problem
    a = save_run(tmp_path, "exp001_a/000", y, folds, preds["a"])
    b = save_run(tmp_path, "exp002_b/000", y, (folds + 1) % 4, preds["b"])
    monkeypatch.setattr(T.C, "project_root", lambda: tmp_path)
    result = CliRunner().invoke(T.main, [str(a), str(b), "--name", "bad"])
    assert result.exit_code == 2 and "fold の割り当て" in result.output


def test_submission_files_can_be_blended_with_the_same_weights(tmp_path, problem, monkeypatch):
    y, folds, preds = problem
    a = save_run(tmp_path, "exp001_a/000", y, folds, preds["a"])
    b = save_run(tmp_path, "exp002_b/000", y, folds, preds["b"])
    ids = "id,target\n"
    (a / "submission.csv").write_text(ids + "1,10.0\n2,20.0\n")
    (b / "submission.csv").write_text(ids + "1,30.0\n2,40.0\n")
    out = T.blend_submission_files([a, b], ["a", "b"], {"a": 0.25, "b": 0.75})
    assert out["id"].tolist() == [1, 2] and out["target"].tolist() == [25.0, 35.0]

    monkeypatch.setattr(T.C, "project_root", lambda: tmp_path)
    result = CliRunner().invoke(T.main, [str(a), str(b), "--name", "sub", "--blend-submissions"])
    assert result.exit_code == 0, result.output
    record = A.load_results(tmp_path / "output/experiments/ensemble/sub")
    assert "submission.csv" in record["artifacts"]


def test_label_submissions_and_mismatched_ids_are_not_blended(tmp_path, problem):
    y, folds, preds = problem
    a = save_run(tmp_path, "exp001_a/000", y, folds, preds["a"])
    b = save_run(tmp_path, "exp002_b/000", y, folds, preds["b"])
    (a / "submission.csv").write_text("id,label\n1,cat\n2,dog\n")
    (b / "submission.csv").write_text("id,label\n1,dog\n2,dog\n")
    with pytest.raises(T.EnsembleError, match="数値でない列"):
        T.blend_submission_files([a, b], ["a", "b"], {"a": 0.5, "b": 0.5})
    (a / "submission.csv").write_text("id,target\n1,1.0\n2,2.0\n")
    (b / "submission.csv").write_text("id,target\n2,1.0\n1,2.0\n")
    with pytest.raises(T.EnsembleError, match="id の並び"):
        T.blend_submission_files([a, b], ["a", "b"], {"a": 0.5, "b": 0.5})
    (b / "submission.csv").unlink()
    with pytest.raises(T.EnsembleError, match="submission.csv がありません"):
        T.blend_submission_files([a, b], ["a", "b"], {"a": 0.5, "b": 0.5})
