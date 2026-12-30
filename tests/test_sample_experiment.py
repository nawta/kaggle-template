"""サンプル実験が「データ読込 → 共有 fold → CV → 成果物 → アンサンブル」まで通ることを確かめる。"""

import importlib
import subprocess
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from competition import metric
from tools import collect_results, hill_climb
from utils import artifacts as A
from utils import evaluator
from utils.folds import FoldError, load_folds_meta
from utils.sample_data import make_sample_data
from utils.submission import validate_submission

ROOT = Path(__file__).resolve().parent.parent
SAMPLES = ["exp000_sample", "expA00_sample"]


def load(exp):
    return importlib.import_module(f"experiments.{exp}.pipeline")


def run(exp, tmp_path, run_name="001", **override):
    module = load(exp)
    cfg = replace(module.ExpConfig(n_train=300, n_test=80), **override)
    out = tmp_path / "experiments" / exp / run_name
    cv = module.run(cfg, exp_name=f"{exp}/{run_name}", output_dir=out, input_dir=tmp_path, folds_dir=tmp_path / "folds")
    return cv, out


def test_sample_data_is_deterministic_and_consistent():
    a = make_sample_data(50, 20, 4, seed=1)
    b = make_sample_data(50, 20, 4, seed=1)
    for left, right in zip(a, b, strict=True):
        pd.testing.assert_frame_equal(left, right)
    train, test, sample = a
    assert len(train) == 50 and len(test) == 20 and "target" not in test.columns
    assert set(train["id"]).isdisjoint(test["id"]) and sample["id"].tolist() == test["id"].tolist()


@pytest.mark.parametrize("exp", SAMPLES)
def test_pipeline_writes_all_artifacts_and_learns_something(exp, tmp_path):
    cv, out = run(exp, tmp_path)
    train, test, sample = make_sample_data(300, 80, 10, seed=0)

    oof = A.load_oof(out)
    assert oof["id"].tolist() == [str(i) for i in train["id"]] and oof["pred"].notna().all()
    assert metric.score(oof["target"], oof["pred"]) == pytest.approx(cv.cv_score)
    baseline = metric.score(train["target"], np.full(len(train), train["target"].mean()))
    assert metric.is_improvement(cv.cv_score, baseline), "平均を返すだけの予測に負けている"

    submission = pd.read_csv(out / "submission.csv")
    assert validate_submission(submission, sample) == []
    assert pd.read_csv(out / "test_pred.csv")["pred"].tolist() == pytest.approx(submission["target"].tolist())

    record = A.load_results(out)
    assert record["exp_name"] == f"{exp}/001" and record["comparable"] is True
    assert record["cv"]["used_folds"] == [0, 1, 2, 3, 4] and record["seed"] == 7
    assert record["config"]["fold_name"] == "sample"
    assert set(record["artifacts"]) == {"oof.csv", "test_pred.csv", "submission.csv"}
    assert load_folds_meta(tmp_path / "folds" / "sample.csv")["fingerprint"] == record["folds"]["fingerprint"]


@pytest.mark.parametrize("exp", SAMPLES)
def test_same_seed_reproduces_the_same_score(exp, tmp_path):
    first, _ = run(exp, tmp_path, "a")
    second, _ = run(exp, tmp_path, "b")
    assert first.cv_score == pytest.approx(second.cv_score, rel=1e-12)


def test_model_seed_does_not_change_the_split(tmp_path):
    _, a = run("expA00_sample", tmp_path, "a", seed=1)
    _, b = run("expA00_sample", tmp_path, "b", seed=2)
    assert A.load_oof(a)["fold"].tolist() == A.load_oof(b)["fold"].tolist()
    assert A.load_results(a)["folds"] == A.load_results(b)["folds"]


def test_changing_fold_settings_under_the_same_name_is_refused(tmp_path):
    run("exp000_sample", tmp_path)
    with pytest.raises(FoldError, match="作成条件"):
        run("exp000_sample", tmp_path, "x", n_splits=3)
    run("exp000_sample", tmp_path, "y", n_splits=3, fold_name="sample3", folds=[0, 1, 2])


@pytest.mark.parametrize("override", [{"folds": [0]}, {"debug": True}])
def test_partial_and_debug_runs_are_not_comparable(tmp_path, override):
    cv, out = run("exp000_sample", tmp_path, "000", **override)
    assert cv.is_partial and cv.used_folds == [0]
    assert A.load_results(out)["comparable"] is False
    assert A.load_oof(out)["pred"].isna().sum() == 240  # fold 0 以外の 4/5 は未予測のまま


def test_two_samples_share_folds_and_can_be_ensembled_and_collected(tmp_path, monkeypatch):
    _, linear = run("exp000_sample", tmp_path)
    _, boosted = run("expA00_sample", tmp_path)
    base, preds, _ = hill_climb.load_runs([linear, boosted])
    y = base[["target"]].to_numpy()
    weights, blended, _ = hill_climb.hill_climb(y, preds, metric.score, metric.GREATER_IS_BETTER)
    singles = [metric.score(y[:, 0], p[:, 0]) for p in preds.values()]
    assert metric.is_improvement(blended, metric.best(singles)), "誤差の出方が違う2モデルなのにブレンドで改善しない"
    assert all(w > 0 for w in weights.values())

    rows = collect_results.merge([], collect_results.scan_results(tmp_path / "experiments"), {})
    assert [(r["exp"], r["run"], r["comparable"]) for r in rows] == [
        ("exp000_sample", "001", "yes"),
        ("expA00_sample", "001", "yes"),
    ]
    best = collect_results.best_row(rows, metric.GREATER_IS_BETTER)
    assert float(best["cv"]) == pytest.approx(metric.best(singles), abs=1e-6)


@pytest.mark.parametrize("exp", SAMPLES)
def test_hydra_entry_point_runs_end_to_end(exp, tmp_path, unmodified_template):
    """Hydra と wandb が入っている環境でだけ動く結合テスト（入口の run.py まで通す）。"""
    pytest.importorskip("hydra")
    pytest.importorskip("wandb")
    if (ROOT / evaluator.LOCK_FILE).exists():
        pytest.skip("このリポジトリは凍結中（別プロセスでは差し替えられず、tmp の fold 表で実験を回せない）")
    cmd = [
        sys.executable,
        "-m",
        f"experiments.{exp}.run",
        "exp=000",
        "exp.debug=true",
        "exp.n_train=120",
        "exp.n_test=30",
        f"env.exp_output_dir={tmp_path / 'experiments'}",
        f"env.folds_dir={tmp_path / 'folds'}",
    ]
    done = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=600)
    assert done.returncode == 0, done.stderr[-2000:]
    # 上書きした項目と debug は出力先の名前に入る（同じ番号の本番の結果を上書きしないため）
    name = "000_n_test=30_n_train=120_debug"
    out = tmp_path / "experiments" / exp / name
    assert (out / "config.yaml").exists() and (out / "submission.csv").exists()
    assert not (tmp_path / "experiments" / exp / "000").exists()
    record = A.load_results(out)
    assert record["exp_name"] == f"{exp}/{name}" and record["debug"] is True and record["comparable"] is False
