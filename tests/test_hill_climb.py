import json

import numpy as np
import pandas as pd
import pytest
from click.testing import CliRunner

from tools import collect_results
from tools import hill_climb as T
from utils import artifacts as A
from utils.cv import CVResult, target_dtype
from utils.folds import fold_fingerprint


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


UNFROZEN = {"status": "unfrozen", "generation": 0, "changed": [], "missing": [], "digest": "digest000000"}


@pytest.fixture(autouse=True)
def fixed_project_state(monkeypatch):
    """リポジトリの状態（凍結しているか）にテストの結果が左右されないようにする。"""
    monkeypatch.setattr(A.evaluator, "verify", lambda root=None: dict(UNFROZEN))
    monkeypatch.setattr(A.evaluator, "code_digest", lambda root=None: "digest000000")


def save_run(
    root,
    name,
    y,
    folds,
    pred,
    *,
    ids=None,
    with_test=True,
    results=True,
    debug=False,
    test_ids=None,
    digest=None,
    metric_name="rmse",
    train_on="rest",
    target_dtype="",
):
    """実験1本ぶんの成果物（oof.csv / test_pred.csv / results.json）を、本物の実行と同じ形で置く。"""
    run = root / "output" / "experiments" / name
    ids = np.arange(len(folds)) if ids is None else ids
    y1, pred1 = _one(y), _one(pred)
    A.save_oof(run, ids, y1, pred1, folds)
    if with_test:
        A.save_test_pred(run, np.arange(7) if test_ids is None else test_ids, np.full(7, float(len(name))))
    if results:
        used = sorted(int(f) for f in np.unique(folds) if f >= 0)
        scored = np.asarray(folds) >= 0

        def score(rows):
            return 0.5 if pred1.ndim == 2 else rmse(y1[rows], pred1[rows])

        cv = CVResult(
            oof=pred1,
            test_pred=None,
            fold_scores={fold: score(np.asarray(folds) == fold) for fold in used},
            cv_score=score(scored),
            used_folds=used,
            all_folds=used,
            n_rows=len(folds),
            n_scored=int(scored.sum()),
            metric_name=metric_name,
            greater_is_better=False,
            elapsed_sec=0.0,
            train_on=train_on,
            target_dtype=target_dtype,
        )
        A.save_results(
            run,
            exp_name=name,
            cv=cv,
            fold_fingerprint=fold_fingerprint(pd.DataFrame({"id": ids, "fold": folds})),
            target_fp=A.target_fingerprint(ids, y1),
            n_fold_table=len(folds),
            debug=debug,
            git={"commit": "c0", "branch": "main", "dirty": False},
            evaluator_state=None if digest is None else dict(UNFROZEN, digest=digest),
            root=root,
        )
    return run


def write_submission(run, text):
    """提出ファイルを置き、その実行が書いたものとしてハッシュを記録する（本物の実行は save_results が記録する）。"""
    (run / "submission.csv").write_text(text)
    record = A.load_results(run)
    record["submission"] = {"sha256": A.file_sha256(run / "submission.csv")}
    (run / "results.json").write_text(json.dumps(record))


def _one(values):
    """(n, 1) は (n,) にして保存する（本物の実行と同じ）。(n, k) はそのまま。"""
    values = np.asarray(values)
    return values[:, 0] if values.ndim == 2 and values.shape[1] == 1 else values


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


def leaky_nested_oof(y, folds, preds, metric_fn, greater_is_better, **kwargs):
    """わざと誤った実装: 採点する fold の行も使って重みを選ぶ（下のテストが検出できることの確認用）。"""
    out = np.full_like(next(iter(preds.values())), np.nan)
    weights, _, _ = T.hill_climb(y, preds, metric_fn, greater_is_better, **kwargs)
    for fold in np.unique(folds):
        mask = folds == fold
        out[mask] = T.blend({k: v[mask] for k, v in preds.items()}, weights)
    return out


def test_nested_weights_never_see_the_rows_they_are_scored_on():
    """fold 0 の行でだけ正解を知っているモデルは、fold 0 のブレンドには入らない。

    fold 0 の重みは fold 0 以外の行で選ぶ。そこではこのモデルは honest より少し悪いだけなので、
    重みは付かない。重み選びに fold 0 の行が混ざると、正解を知っているぶん大きな重みが付く。
    """
    rng = np.random.default_rng(0)
    n = 300
    y = rng.normal(size=n)
    folds = np.arange(n) % 3
    honest = y + rng.normal(scale=0.3, size=n)
    cheat = honest + rng.normal(scale=0.1, size=n)
    cheat[folds == 0] = y[folds == 0]  # fold 0 の行でだけ正解そのもの
    preds = {"cheat": cheat[:, None], "honest": honest[:, None]}
    args = {"min_delta": 0.01}  # 誤差の範囲の改善では混ぜない

    nested = T.nested_oof(y[:, None], folds, preds, rmse, greater_is_better=False, **args)
    np.testing.assert_allclose(nested[folds == 0, 0], honest[folds == 0])

    # このテストが見張りとして働いていること: 漏れのある実装では、同じ確認が成り立たない
    leaked = leaky_nested_oof(y[:, None], folds, preds, rmse, greater_is_better=False, **args)
    assert not np.allclose(leaked[folds == 0, 0], honest[folds == 0])
    assert rmse(y[folds == 0], leaked[folds == 0, 0]) < rmse(y[folds == 0], nested[folds == 0, 0])


def test_a_metric_that_cannot_be_computed_stops_the_search(problem):
    # NaN は大小比較がすべて偽になるので、黙って「改善なし」として扱われてしまう
    y, _, preds = problem

    def broken(y_true, y_pred):
        return float("nan")

    with pytest.raises(T.EnsembleError, match="有限ではありません"):
        T.hill_climb(y, preds, broken, greater_is_better=False)


def test_runs_are_aligned_by_id_even_when_rows_are_shuffled(tmp_path, problem):
    y, folds, preds = problem
    a = save_run(tmp_path, "exp001_a/000", y, folds, preds["a"])
    order = np.random.default_rng(1).permutation(len(folds))
    b = save_run(tmp_path, "exp002_b/000", y[order], folds[order], preds["b"][order], ids=order)
    base, loaded = T.load_runs([a, b])
    assert list(loaded) == ["exp001_a/000", "exp002_b/000"]
    np.testing.assert_allclose(loaded["exp002_b/000"], preds["b"])
    assert base["id"].tolist() == [str(i) for i in range(len(folds))]


def test_text_labels_are_refused_with_an_explanation(tmp_path, problem):
    y, folds, preds = problem
    labels = np.where(y[:, 0] > 0, "pos", "neg")
    for name in ("exp001_a/000", "exp002_b/000"):
        A.save_oof(tmp_path / name, np.arange(len(folds)), labels, preds["a"][:, 0], folds)
    with pytest.raises(T.EnsembleError, match="数値でない列"):
        T.load_runs([tmp_path / "exp001_a/000", tmp_path / "exp002_b/000"])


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
    # fold 表・正解・学習範囲がメンバーと同じ形で記録され、台帳でメンバーと同じ系列に並ぶ
    assert collect_results.series_id(record) == collect_results.series_id(A.load_results(a))
    assert record["folds"]["fingerprint"] == A.load_results(a)["folds"]["fingerprint"]
    assert record["cv"]["score"] == pytest.approx(record["extra"]["cv_nested"])
    assert record["extra"]["cv_nested"] >= record["extra"]["cv_optimistic"] - 1e-9
    assert sum(record["extra"]["weights"].values()) == pytest.approx(1.0)
    assert A.load_oof(out)["pred"].notna().all()
    test_pred = (out / "test_pred.csv").read_text().splitlines()
    assert len(test_pred) == 8  # ヘッダー + 7行
    # 両モデルの名前は同じ長さ（12文字）なので、どんな重みでもブレンド結果は 12.0
    assert float(test_pred[1].split(",")[1]) == pytest.approx(12.0)


def test_ensemble_of_runs_that_must_not_be_compared_is_marked_the_same_way(tmp_path, problem, monkeypatch):
    y, folds, preds = problem
    a = save_run(tmp_path, "exp001_a/000", y, folds, preds["a"])
    debug = save_run(tmp_path, "exp002_b/000_debug", y, folds, preds["b"], debug=True)
    unknown = save_run(tmp_path, "exp003_c/000", y, folds, preds["b"], results=False)
    monkeypatch.setattr(T.C, "project_root", lambda: tmp_path)

    result = CliRunner().invoke(T.main, [str(a), str(debug), str(unknown), "--name", "mixed"])
    assert result.exit_code == 0, result.output
    record = A.load_results(tmp_path / "output/experiments/ensemble/mixed")
    assert record["comparable"] is False
    reasons = " / ".join(record["not_comparable_reasons"])
    assert "exp002_b/000_debug が比較対象外（debug 実行）" in reasons
    assert "exp003_c/000 に results.json が無い" in reasons
    assert "比較対象外として記録します" in result.output


def test_test_predictions_keep_their_ids_as_written(tmp_path, problem, monkeypatch):
    y, folds, preds = problem
    test_ids = [f"{i:03d}" for i in range(7)]  # 先頭に 0 が付く id
    a = save_run(tmp_path, "exp001_a/000", y, folds, preds["a"], test_ids=test_ids)
    b = save_run(tmp_path, "exp002_b/000", y, folds, preds["b"], test_ids=test_ids)
    monkeypatch.setattr(T.C, "project_root", lambda: tmp_path)
    assert CliRunner().invoke(T.main, [str(a), str(b), "--name", "ids"]).exit_code == 0
    lines = (tmp_path / "output/experiments/ensemble/ids/test_pred.csv").read_text().splitlines()
    assert [line.split(",")[0] for line in lines[1:]] == test_ids


def test_cli_stops_when_the_metric_cannot_be_computed(tmp_path, problem, monkeypatch):
    from competition import metric

    y, folds, preds = problem
    a = save_run(tmp_path, "exp001_a/000", y, folds, preds["a"])
    b = save_run(tmp_path, "exp002_b/000", y, folds, preds["b"])
    monkeypatch.setattr(T.C, "project_root", lambda: tmp_path)
    monkeypatch.setattr(metric, "score", lambda y_true, y_pred: float("nan"))
    result = CliRunner().invoke(T.main, [str(a), str(b), "--name", "nan"])
    assert result.exit_code == 2 and "有限ではありません" in result.output
    assert not (tmp_path / "output/experiments/ensemble/nan/results.json").exists()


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
    write_submission(a, ids + "001,10.0\n002,20.0\n")
    write_submission(b, ids + "001,30.0\n002,40.0\n")
    out = T.blend_submission_files([a, b], ["a", "b"], {"a": 0.25, "b": 0.75})
    # id は読んだとおりの表記で書き戻す（"001" を 1 にすると、提出先で id が一致しなくなる）
    assert out["id"].tolist() == ["001", "002"] and out["target"].tolist() == [25.0, 35.0]

    monkeypatch.setattr(T.C, "project_root", lambda: tmp_path)
    result = CliRunner().invoke(T.main, [str(a), str(b), "--name", "sub", "--blend-submissions"])
    assert result.exit_code == 0, result.output
    record = A.load_results(tmp_path / "output/experiments/ensemble/sub")
    assert "submission.csv" in record["artifacts"]


def test_label_submissions_and_mismatched_ids_are_not_blended(tmp_path, problem):
    y, folds, preds = problem
    a = save_run(tmp_path, "exp001_a/000", y, folds, preds["a"])
    b = save_run(tmp_path, "exp002_b/000", y, folds, preds["b"])
    write_submission(a, "id,label\n1,cat\n2,dog\n")
    write_submission(b, "id,label\n1,dog\n2,dog\n")
    with pytest.raises(T.EnsembleError, match="数値でない列"):
        T.blend_submission_files([a, b], ["a", "b"], {"a": 0.5, "b": 0.5})
    write_submission(a, "id,label\n1,0\n2,3\n")  # クラス番号や順位
    write_submission(b, "id,label\n1,2\n2,3\n")
    with pytest.raises(T.EnsembleError, match="整数だけ"):
        T.blend_submission_files([a, b], ["a", "b"], {"a": 0.5, "b": 0.5})
    write_submission(a, "id,target\n1,1.0\n2,2.0\n")
    write_submission(b, "id,target\n2,1.0\n1,2.0\n")
    with pytest.raises(T.EnsembleError, match="id の並び"):
        T.blend_submission_files([a, b], ["a", "b"], {"a": 0.5, "b": 0.5})
    (b / "submission.csv").unlink()
    with pytest.raises(T.EnsembleError, match="submission.csv がありません"):
        T.blend_submission_files([a, b], ["a", "b"], {"a": 0.5, "b": 0.5})


def test_rerunning_an_ensemble_leaves_no_files_from_the_previous_run(tmp_path, problem, monkeypatch):
    # 再発防止: 同じ名前で作り直すと、前回の submission.csv や test_pred.csv が残り、
    # 新しい results.json と古い提出ファイルが同じフォルダに混ざっていた
    y, folds, preds = problem
    a = save_run(tmp_path, "exp001_a/000", y, folds, preds["a"])
    b = save_run(tmp_path, "exp002_b/000", y, folds, preds["b"])
    for run in (a, b):
        write_submission(run, "id,target\n001,10.0\n002,20.0\n")
    monkeypatch.setattr(T.C, "project_root", lambda: tmp_path)
    out = tmp_path / "output/experiments/ensemble/v1"

    first = CliRunner().invoke(T.main, [str(a), str(b), "--name", "v1", "--blend-submissions"])
    assert first.exit_code == 0, first.output
    assert {p.name for p in out.iterdir()} == {
        "results.json",
        "oof.csv",
        "test_pred.csv",
        "submission.csv",
        "weights.json",
    }

    # メンバーを替えて作り直す（テスト予測が無い実験を含み、提出ファイルの平均も頼まない）
    c = save_run(tmp_path, "exp003_c/000", y, folds, preds["noise"], with_test=False)
    second = CliRunner().invoke(T.main, [str(a), str(c), "--name", "v1"])
    assert second.exit_code == 0, second.output
    assert {p.name for p in out.iterdir()} == {"results.json", "oof.csv", "weights.json"}
    record = A.load_results(out)
    assert set(record["artifacts"]) == {"oof.csv"} and set(record["extra"]["weights"]) == {
        "exp001_a/000",
        "exp003_c/000",
    }
    assert set(json.loads((out / "weights.json").read_text())) == {"exp001_a/000", "exp003_c/000"}


def test_failed_rerun_keeps_the_previous_ensemble_untouched(tmp_path, problem, monkeypatch):
    # 再発防止: 提出ファイルの平均で失敗すると、新しい oof.csv と古い results.json が混ざって残っていた
    y, folds, preds = problem
    a = save_run(tmp_path, "exp001_a/000", y, folds, preds["a"])
    b = save_run(tmp_path, "exp002_b/000", y, folds, preds["b"])
    c = save_run(tmp_path, "exp003_c/000", y, folds, preds["noise"])
    monkeypatch.setattr(T.C, "project_root", lambda: tmp_path)
    out = tmp_path / "output/experiments/ensemble/v1"
    assert CliRunner().invoke(T.main, [str(a), str(b), "--name", "v1"]).exit_code == 0
    before = {p.name: p.read_bytes() for p in out.iterdir()}

    failed = CliRunner().invoke(T.main, [str(a), str(c), "--name", "v1", "--blend-submissions"])
    assert failed.exit_code == 2 and "submission.csv がありません" in failed.output
    assert {p.name: p.read_bytes() for p in out.iterdir()} == before
    mismatch = save_run(tmp_path, "exp004_d/000", y, (folds + 1) % 4, preds["b"])
    assert CliRunner().invoke(T.main, [str(a), str(mismatch), "--name", "v1"]).exit_code == 2
    assert {p.name: p.read_bytes() for p in out.iterdir()} == before


def test_members_scored_by_different_evaluator_code_make_the_ensemble_incomparable(tmp_path, problem, monkeypatch):
    # 再発防止: 評価器を直す前に学習したメンバーを混ぜても、アンサンブルは「いまの系列」の比較可能な実験として
    # 記録されていた（メンバーの系列は別なのに、アンサンブルだけが新しい系列のベストになりうる）
    y, folds, preds = problem
    a = save_run(tmp_path, "exp001_a/000", y, folds, preds["a"])
    old = save_run(tmp_path, "exp002_b/000", y, folds, preds["b"], digest="olddigest000")
    other = save_run(tmp_path, "exp003_c/000", y, folds, preds["b"], metric_name="mae")
    monkeypatch.setattr(T.C, "project_root", lambda: tmp_path)

    result = CliRunner().invoke(T.main, [str(a), str(old), str(other), "--name", "mixed"])
    assert result.exit_code == 0, result.output
    record = A.load_results(tmp_path / "output/experiments/ensemble/mixed")
    reasons = " / ".join(record["not_comparable_reasons"])
    assert record["comparable"] is False
    assert "exp002_b/000 は評価器のコードが今と違う状態で学習されている" in reasons and "olddigest000" in reasons
    assert "exp003_c/000 の指標（mae）が今の指標（rmse）と違う" in reasons
    assert "exp001_a/000" not in reasons  # いまの評価器で学習したメンバーは理由に挙がらない

    same = CliRunner().invoke(
        T.main, [str(a), str(save_run(tmp_path, "exp004_d/000", y, folds, preds["b"])), "--name", "ok"]
    )
    assert same.exit_code == 0 and A.load_results(tmp_path / "output/experiments/ensemble/ok")["comparable"] is True


def test_integer_labels_reach_the_metric_with_their_own_type(tmp_path, monkeypatch):
    # 再発防止: 正解を float に直して指標へ渡していたので、正解をクラス番号として添字に使う指標
    # （多クラスの logloss など）が、単体の実験では動くのにアンサンブルでだけ落ちていた
    from competition import metric

    rng = np.random.default_rng(0)
    n, k = 240, 3
    y = rng.integers(0, k, size=n)
    folds = np.arange(n) % 4

    def proba(sharpness):
        logits = rng.normal(size=(n, k))
        logits[np.arange(n), y] += sharpness
        e = np.exp(logits)
        return e / e.sum(axis=1, keepdims=True)

    def logloss(y_true, y_pred):
        y_true = np.asarray(y_true)
        assert np.issubdtype(y_true.dtype, np.integer), y_true.dtype
        return float(-np.mean(np.log(y_pred[np.arange(len(y_true)), y_true])))

    a = save_run(tmp_path, "exp001_a/000", y, folds, proba(2.0), with_test=False)
    b = save_run(tmp_path, "exp002_b/000", y, folds, proba(1.5), with_test=False)
    monkeypatch.setattr(T.C, "project_root", lambda: tmp_path)
    monkeypatch.setattr(metric, "score", logloss)
    result = CliRunner().invoke(T.main, [str(a), str(b), "--name", "cls"])
    assert result.exit_code == 0, result.output
    out = tmp_path / "output/experiments/ensemble/cls"
    record = A.load_results(out)
    saved = A.load_oof(out)
    blended = saved[A.pred_columns(saved)].to_numpy()
    assert record["cv"]["score"] == pytest.approx(logloss(y, blended))
    assert record["extra"]["cv_optimistic"] <= min(record["extra"]["single_scores"].values()) + 1e-12
    assert saved["target"].tolist() == y.tolist() and len(A.pred_columns(saved)) == k
    assert record["target"]["fingerprint"] == A.load_results(a)["target"]["fingerprint"]
    # 書いたアンサンブルは、台帳の検査（fold ごとのスコアも）を通る
    assert collect_results.cv_problem(record, out) == ""


def test_rows_that_are_never_validated_stay_out_of_the_weights_and_the_score(tmp_path, problem, monkeypatch):
    # 時系列の分割などで、検証に一度も回らない行（fold = -1）を持つ OOF
    y, folds, preds = problem
    folds = folds.copy()
    folds[:40] = -1
    a_pred, b_pred = preds["a"].copy(), preds["b"].copy()
    a_pred[:40] = np.nan
    b_pred[:40] = np.nan
    a = save_run(tmp_path, "exp001_a/000", y, folds, a_pred, train_on="past")
    b = save_run(tmp_path, "exp002_b/000", y, folds, b_pred, train_on="past")
    monkeypatch.setattr(T.C, "project_root", lambda: tmp_path)
    result = CliRunner().invoke(T.main, [str(a), str(b), "--name", "ts"])
    assert result.exit_code == 0, result.output
    out = tmp_path / "output/experiments/ensemble/ts"
    record, saved = A.load_results(out), A.load_oof(out)
    assert saved["pred"].isna().tolist() == (folds == -1).tolist()  # 未検証の行は空のまま
    assert (record["cv"]["n_rows"], record["cv"]["n_scored"]) == (len(folds), len(folds) - 40)
    assert record["cv"]["used_folds"] == [0, 1, 2, 3] and set(record["cv"]["fold_scores"]) == {"0", "1", "2", "3"}
    assert collect_results.cv_problem(record, out) == ""
    scored = folds != -1
    assert record["cv"]["score"] == pytest.approx(rmse(y[scored, 0], saved["pred"].to_numpy()[scored]))
    # 学習範囲もメンバーと同じ値で記録され、台帳で同じ系列に並ぶ
    assert record["cv"]["train_on"] == "past" and record["comparable"] is True
    assert collect_results.series_id(record) == collect_results.series_id(A.load_results(a))


def test_members_with_different_training_ranges_make_the_ensemble_incomparable(tmp_path, problem, monkeypatch):
    y, folds, preds = problem
    a = save_run(tmp_path, "exp001_a/000", y, folds, preds["a"], train_on="past")
    b = save_run(tmp_path, "exp002_b/000", y, folds, preds["b"], train_on="rest")
    monkeypatch.setattr(T.C, "project_root", lambda: tmp_path)
    result = CliRunner().invoke(T.main, [str(a), str(b), "--name", "ranges"])
    assert result.exit_code == 0, result.output
    record = A.load_results(tmp_path / "output/experiments/ensemble/ranges")
    assert record["comparable"] is False
    assert any("学習範囲" in reason and "past" in reason for reason in record["not_comparable_reasons"])


def test_name_must_be_a_plain_folder_name_and_the_output_cannot_be_a_member(tmp_path, problem, monkeypatch):
    y, folds, preds = problem
    a = save_run(tmp_path, "exp001_a/000", y, folds, preds["a"])
    b = save_run(tmp_path, "exp002_b/000", y, folds, preds["b"])
    monkeypatch.setattr(T.C, "project_root", lambda: tmp_path)
    for bad in ("../escape", "a/b", ".hidden", ""):
        # フォルダを掘ると台帳（output/experiments/<exp>/<run>）から見えなくなり、結果が黙って消える
        result = CliRunner().invoke(T.main, [str(a), str(b), "--name", bad])
        assert result.exit_code == 2 and "--name" in result.output, bad
    assert not (tmp_path / "output/experiments/escape").exists()
    assert CliRunner().invoke(T.main, [str(a), str(b), "--name", "v1"]).exit_code == 0
    own = tmp_path / "output/experiments/ensemble/v1"
    again = CliRunner().invoke(T.main, [str(a), str(own), "--name", "v1"])
    assert again.exit_code == 2 and "メンバーに入っています" in again.output
    assert (own / "results.json").exists()


def test_broken_test_predictions_stop_before_anything_is_written(tmp_path, problem, monkeypatch):
    y, folds, preds = problem
    a = save_run(tmp_path, "exp001_a/000", y, folds, preds["a"])
    b = save_run(tmp_path, "exp002_b/000", y, folds, preds["b"])
    (b / "test_pred.csv").write_text("id,pred\n" + "".join(f"{i},\n" for i in range(7)))  # 予測が空欄
    monkeypatch.setattr(T.C, "project_root", lambda: tmp_path)
    result = CliRunner().invoke(T.main, [str(a), str(b), "--name", "v1"])
    assert result.exit_code == 2 and "test_pred.csv の予測が空か、NaN/inf" in result.output
    assert not (tmp_path / "output/experiments/ensemble/v1").exists()


def test_a_member_whose_cv_does_not_reproduce_makes_the_ensemble_incomparable(tmp_path, problem, monkeypatch):
    # 再発防止: 台帳は oof.csv と合わない実行を外すのに、アンサンブルは results.json の comparable をそのまま信じていた
    y, folds, preds = problem
    a = save_run(tmp_path, "exp001_a/000", y, folds, preds["a"])
    b = save_run(tmp_path, "exp002_b/000", y, folds, preds["b"])
    record = A.load_results(b)
    record["cv"]["score"] /= 2
    (b / "results.json").write_text(json.dumps(record))
    c = save_run(tmp_path, "exp003_c/000", y, folds, preds["b"])
    (c / "results.json").write_text("{broken")
    monkeypatch.setattr(T.C, "project_root", lambda: tmp_path)
    result = CliRunner().invoke(T.main, [str(a), str(b), str(c), "--name", "v1"])
    assert result.exit_code == 0, result.output
    record = A.load_results(tmp_path / "output/experiments/ensemble/v1")
    reasons = " / ".join(record["not_comparable_reasons"])
    assert record["comparable"] is False and "exp001_a/000" not in reasons
    assert "exp002_b/000" in reasons and "計算し直した値" in reasons
    assert "exp003_c/000" in reasons and "読めない" in reasons


def test_edited_or_untraceable_submissions_are_not_blended(tmp_path, problem, monkeypatch):
    # 再発防止: 学習のあとで書き換えた submission.csv も平均され、その結果のハッシュが正規の成果物として記録された
    y, folds, preds = problem
    a = save_run(tmp_path, "exp001_a/000", y, folds, preds["a"])
    b = save_run(tmp_path, "exp002_b/000", y, folds, preds["b"])
    write_submission(a, "id,target\n001,0.5\n")
    (b / "submission.csv").write_text("id,target\n001,0.1\n")  # ハッシュの記録が無い
    monkeypatch.setattr(T.C, "project_root", lambda: tmp_path)
    args = [str(a), str(b), "--name", "v1", "--blend-submissions"]
    untraceable = CliRunner().invoke(T.main, args)
    assert untraceable.exit_code == 2 and "exp002_b/000" in untraceable.output and "ハッシュ" in untraceable.output
    write_submission(b, "id,target\n001,0.1\n")
    assert CliRunner().invoke(T.main, args).exit_code == 0
    (b / "submission.csv").write_text("id,target\n001,0.9\n")
    edited = CliRunner().invoke(T.main, args)
    assert edited.exit_code == 2 and "exp002_b/000" in edited.output and "違います" in edited.output
    (b / "results.json").unlink()
    unknown = CliRunner().invoke(T.main, args)
    assert unknown.exit_code == 2 and "results.json" in unknown.output


def test_members_trained_on_later_rows_are_refused_when_the_competition_has_a_time_column(
    tmp_path, problem, monkeypatch
):
    y, folds, preds = problem
    a = save_run(tmp_path, "exp001_a/000", y, folds, preds["a"], train_on="past")
    b = save_run(tmp_path, "exp002_b/000", y, folds, preds["b"], train_on="past")
    rest = save_run(tmp_path, "exp003_r/000", y, folds, preds["b"], train_on="rest")
    monkeypatch.setattr(T.C, "project_root", lambda: tmp_path)
    (tmp_path / "competition").mkdir()
    (tmp_path / "competition" / "competition.toml").write_text('[validation]\ntime_column = "date"\n')
    refused = CliRunner().invoke(T.main, [str(a), str(rest), "--name", "v1"])
    assert refused.exit_code == 2 and "exp003_r/000" in refused.output and "date" in refused.output
    assert not (tmp_path / "output/experiments/ensemble/v1").exists()
    assert CliRunner().invoke(T.main, [str(a), str(b), "--name", "v1"]).exit_code == 0


def test_weights_for_time_ordered_members_never_use_later_folds():
    # 再発防止: 過去だけで学習したメンバーでも、重みは後の fold の正解を見て選んでいた
    folds = np.repeat([-1, 0, 1, 2], 20)
    preds = {"low": np.full((80, 1), 0.1), "high": np.full((80, 1), 0.9)}

    def blended(first_fold_with_label_1):
        y = np.where(folds >= first_fold_with_label_1, 1.0, 0.0)[:, None]
        return T.nested_oof(y, folds, preds, rmse, False, train_on="past")[:, 0]

    now, changed = blended(9), blended(1)  # fold 1 以降の正解だけを 0 から 1 に変える
    assert np.isnan(now[folds == -1]).all()
    np.testing.assert_allclose(now[folds == 0], 0.5)  # 前の fold が無い最初の fold は、等しい重み（先に決めた値）
    np.testing.assert_allclose(now[folds == 1], 0.1)
    np.testing.assert_allclose(changed[(folds == 0) | (folds == 1)], now[(folds == 0) | (folds == 1)])
    assert (changed[folds == 2] > now[folds == 2]).all()  # 前の fold の正解は使う


def ensemble_of(tmp_path, monkeypatch, *members):
    """(名前, 正解, 予測) の実行を作って混ぜ、コマンドの結果と、できた記録（無ければ None）を返す。"""
    monkeypatch.setattr(T.C, "project_root", lambda: tmp_path)
    folds = np.arange(8) % 2
    dirs = [save_run(tmp_path, name, y, folds, pred, target_dtype=target_dtype(y)) for name, y, pred in members]
    done = CliRunner().invoke(T.main, [*map(str, dirs), "--name", "v1"])
    out = tmp_path / "output/experiments/ensemble/v1"
    return done, (A.load_results(out) if done.exit_code == 0 else None), out


@pytest.mark.parametrize(
    ("target", "pred", "rmse_of_each"), [(100000016, 100000020.0, 4.0), (0.1, float(np.float32(0.1)), 0.0)]
)
def test_blending_identical_models_scores_the_same_as_each_of_them(tmp_path, monkeypatch, target, pred, rmse_of_each):
    # 再発防止: CSV から型を推測して読んだ正解（float64）で採点していたので、float32 で学習したメンバーと正解が変わり、
    # 同じ予測を混ぜただけで RMSE が 4 から 0 になった
    y = np.full(8, target, dtype=np.float32)
    done, record, out = ensemble_of(
        tmp_path, monkeypatch, ("exp001_a/000", y, np.full(8, pred)), ("exp002_b/000", y, np.full(8, pred))
    )
    assert done.exit_code == 0, done.output
    assert record["cv"]["score"] == rmse_of_each and record["comparable"] is True
    assert set(record["extra"]["single_scores"].values()) == {rmse_of_each}
    assert record["cv"]["target_dtype"] == "float32" and collect_results.cv_problem(record, out) == ""
    member = A.load_results(tmp_path / "output/experiments/exp001_a/000")
    assert collect_results.series_id(record) == collect_results.series_id(member)


def test_members_scored_against_a_different_target_are_refused(tmp_path, monkeypatch):
    # 再発防止: np.allclose の既定の許容誤差に入るだけの、別の正解で採点した実験を混ぜられた
    y = np.full(8, 100000000.0)
    done, _, out = ensemble_of(tmp_path, monkeypatch, ("exp001_a/000", y, y), ("exp002_b/000", y + 900, y))
    assert done.exit_code == 2 and "exp002_b/000" in done.output and "正解ラベル" in done.output
    assert not out.exists()


@pytest.mark.parametrize("order", [(np.float32, np.float64), (np.float64, np.float32)])
@pytest.mark.parametrize(("target", "pred", "expected"), [(100000016, 100000020.0, 4.0), (0.1, 0.1, 0.0)])
def test_members_that_store_the_same_labels_differently_are_scored_in_float64(
    tmp_path, monkeypatch, order, target, pred, expected
):
    # float32 で学習した NN と float64 で学習した GBDT は、同じ正解なら混ぜられる。丸めていないほうの正解で採点する
    members = [(f"exp00{i}_a/000", np.full(8, target, dtype=kind), np.full(8, pred)) for i, kind in enumerate(order)]
    done, record, out = ensemble_of(tmp_path, monkeypatch, *members)
    assert done.exit_code == 0, done.output
    assert record["cv"]["score"] == expected and record["cv"]["target_dtype"] == "float64"
    assert record["comparable"] is True and collect_results.cv_problem(record, out) == ""


def test_integer_labels_of_different_widths_stay_integers(tmp_path, monkeypatch):
    # クラス番号を添字に使う指標があるので、int32 と int64 が混ざっても float にしない
    y = np.arange(8) % 2
    members = [(f"exp00{i}_a/000", y.astype(kind), y * 0.5) for i, kind in enumerate((np.int32, np.int64))]
    done, record, _ = ensemble_of(tmp_path, monkeypatch, *members)
    assert done.exit_code == 0 and record["cv"]["target_dtype"] == "int64"


def test_digit_only_text_labels_are_refused_too(tmp_path):
    # CSV から読むと数値に見えるが、メンバーは文字列のラベルとして採点している
    runs = [tmp_path / "exp001_a/000", tmp_path / "exp002_b/000"]
    for run in runs:
        A.save_oof(run, np.arange(4), np.array(["01", "1", "01", "1"]), np.full(4, 0.5), [0, 1, 0, 1])
        (run / "results.json").write_text('{"cv": {"target_dtype": "str"}}')
    with pytest.raises(T.EnsembleError, match="数値でない列"):
        T.load_runs(runs)


def test_members_aligned_by_id_keep_their_targets(tmp_path, problem):
    y, folds, preds = problem
    y = y.astype(np.float32)
    order = np.random.default_rng(1).permutation(len(folds))
    a = save_run(tmp_path, "exp001_a/000", y, folds, preds["a"], target_dtype="float32")
    b = save_run(tmp_path, "exp002_b/000", y[order], folds[order], preds["b"][order], ids=order, target_dtype="float32")
    base, aligned = T.load_runs([a, b])
    assert base["target"].dtype == np.float32 and (base["target"].to_numpy() == y[:, 0]).all()
    np.testing.assert_array_equal(aligned["exp002_b/000"], preds["b"])


def test_a_member_whose_training_range_is_unknown_is_refused_in_time_ordered_competitions(
    tmp_path, problem, monkeypatch
):
    y, folds, preds = problem
    a = save_run(tmp_path, "exp001_a/000", y, folds, preds["a"], train_on="past")
    unknown = save_run(tmp_path, "exp002_b/000", y, folds, preds["b"], results=False)
    broken = save_run(tmp_path, "exp003_c/000", y, folds, preds["b"], train_on="past")
    (broken / "results.json").write_text('{"cv": null}')
    monkeypatch.setattr(T.C, "project_root", lambda: tmp_path)
    assert CliRunner().invoke(T.main, [str(a), str(broken), "--name", "v1"]).exit_code == 0  # 比較対象外として残る
    (tmp_path / "competition").mkdir()
    (tmp_path / "competition" / "competition.toml").write_text('[validation]\ntime_column = "date"\n')
    for member in (unknown, broken):
        refused = CliRunner().invoke(T.main, [str(a), str(member), "--name", "v2"])
        assert refused.exit_code == 2 and "date" in refused.output, refused.output


def test_no_damaged_field_of_a_members_results_json_crashes_the_ensemble(
    tmp_path, problem, monkeypatch, damaged_copies
):
    # 再発防止: 正解の型の欄が型の名前でないメンバーで、アンサンブルが TypeError で落ちた。
    # 項目を1つずつ壊し、メンバーを読むところと確かめるところが、決まった形のエラーだけを返すことを確かめる
    y, folds, preds = problem
    a = save_run(tmp_path, "exp001_a/000", y, folds, preds["a"])
    b = save_run(tmp_path, "exp002_b/000", y, folds, preds["b"])
    monkeypatch.setattr(T.C, "project_root", lambda: tmp_path)
    good = json.loads((b / "results.json").read_text())
    crashed = []
    read_by_the_ensemble = (
        "cv",
        "comparable",
        "not_comparable_reasons",
        "oof",
        "folds",
        "target",
        "metric",
        "evaluator",
    )
    for name, value, damaged in damaged_copies(good):
        if not name.startswith(read_by_the_ensemble):
            continue  # 設定や所要時間など、アンサンブルが読まない項目は省く（テストの時間を抑える）
        (b / "results.json").write_text(json.dumps(damaged))
        try:
            _, loaded = T.load_runs([a, b])
            T.member_facts([a, b], list(loaded), digest="digest000000", metric_name="rmse")
        except (T.EnsembleError, A.ArtifactError):
            pass  # main() が終了コード 2 と理由の表示に変える
        except Exception as exc:  # 例外の種類を問わず、落ちたこと自体が不具合
            crashed.append(f"{name} = {value}: {type(exc).__name__}: {exc}")
    assert crashed == []


def test_cli_refuses_a_member_whose_recorded_target_type_is_not_a_type(tmp_path, problem, monkeypatch):
    y, folds, preds = problem
    a = save_run(tmp_path, "exp001_a/000", y, folds, preds["a"])
    b = save_run(tmp_path, "exp002_b/000", y, folds, preds["b"])
    record = json.loads((b / "results.json").read_text())
    record["cv"]["target_dtype"] = "x"
    (b / "results.json").write_text(json.dumps(record))
    monkeypatch.setattr(T.C, "project_root", lambda: tmp_path)
    result = CliRunner().invoke(T.main, [str(a), str(b), "--name", "v1"])
    assert result.exit_code == 2 and "正解の型" in result.output
    assert not (tmp_path / "output/experiments/ensemble/v1").exists()


def test_a_misspelled_setting_stops_the_ensemble_with_its_name(tmp_path, problem, monkeypatch):
    # 再発防止: 設定の綴り間違いで、理由の前にトレースバックが出た
    y, folds, preds = problem
    a = save_run(tmp_path, "exp001_a/000", y, folds, preds["a"])
    b = save_run(tmp_path, "exp002_b/000", y, folds, preds["b"])
    (tmp_path / "competition").mkdir(exist_ok=True)
    (tmp_path / "competition" / "competition.toml").write_text('[validation]\ngroup_col = "g"\n')
    monkeypatch.setattr(T.C, "project_root", lambda: tmp_path)
    result = CliRunner().invoke(T.main, [str(a), str(b), "--name", "v1"])
    assert result.exit_code == 2 and not isinstance(result.exception, T.C.CompetitionError)
    assert "group_col" in result.output and not (tmp_path / "output/experiments/ensemble/v1").exists()
