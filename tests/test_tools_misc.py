"""小さめのツール（コンペ設定・fold CLI・凍結 CLI・push・upload・run_bg）のテスト。"""

import json
import os
import subprocess
import time
from datetime import date
from pathlib import Path

import pandas as pd
import pytest
from click.testing import CliRunner

from tools import _kaggle as K
from tools import evaluator_lock, make_folds, push_kaggle, upload_model
from utils import competition as C
from utils import evaluator as E

ROOT = Path(__file__).resolve().parent.parent


# ---- competition.toml ---------------------------------------------------------


def test_repo_competition_toml_has_exactly_the_documented_keys():
    comp = C.load_competition(ROOT)

    def keys(d, prefix=""):
        out = set()
        for k, v in d.items():
            out |= keys(v, f"{prefix}{k}.") if isinstance(v, dict) else {f"{prefix}{k}"}
        return out

    assert keys(comp) == keys(C.DEFAULTS)


def test_missing_file_gives_defaults_and_partial_file_is_merged(tmp_path):
    assert C.load_competition(tmp_path) == C.DEFAULTS
    (tmp_path / "competition").mkdir()
    (tmp_path / "competition/competition.toml").write_text('slug = "demo"\n[submission]\ndaily_limit = 3\n')
    comp = C.load_competition(tmp_path)
    assert comp["slug"] == "demo" and comp["submission"]["daily_limit"] == 3
    assert comp["submission"]["final_selections"] == 2
    assert C.DEFAULTS["slug"] == ""


def test_days_left_and_sample_path(tmp_path):
    assert C.days_left("2027-03-01", date(2027, 2, 27)) == 2
    assert C.days_left("2027-03-01T23:59:00Z", date(2027, 3, 2)) == -1
    assert C.days_left("", date(2027, 1, 1)) is None and C.days_left("来月", date(2027, 1, 1)) is None
    comp = {"submission": {"sample_submission": "input/demo/sample_submission.csv"}}
    assert C.sample_submission_path(comp, tmp_path) == tmp_path / "input/demo/sample_submission.csv"
    assert C.sample_submission_path({"submission": {"sample_submission": ""}}, tmp_path) is None


# ---- kaggle ヘルパー ------------------------------------------------------------


def test_username_resolution_order(monkeypatch, tmp_path):
    monkeypatch.setenv("KAGGLE_USERNAME", "from-env")
    assert K.kaggle_username() == "from-env"
    monkeypatch.delenv("KAGGLE_USERNAME")
    monkeypatch.setattr(K.Path, "home", lambda: tmp_path)
    assert K.kaggle_username() == K.DEFAULT_KAGGLE_USER
    (tmp_path / ".kaggle").mkdir()
    (tmp_path / ".kaggle/kaggle.json").write_text(json.dumps({"username": "from-file", "key": "x"}))
    assert K.kaggle_username() == "from-file"


def test_pick_reads_both_key_styles_and_skips_empty_values():
    assert K.pick({"publicScore": 0.5}, "public_score") == 0.5
    assert K.pick({"public_score": 0.5}, "publicScore") == 0.5
    assert K.pick({"publicScore": "", "score": 0.4}, "publicScore", "score") == 0.4
    assert K.pick({}, "x", default="d") == "d"
    assert K.to_float("0.25") == 0.25 and K.to_float("") is None and K.to_float(float("nan")) is None


# ---- make_folds CLI -----------------------------------------------------------


@pytest.fixture
def fold_project(tmp_path, monkeypatch):
    for rel in E.DEFAULT_FILES:
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / rel).write_text("# x\n")
    pd.DataFrame({"id": range(40), "y": [0, 1] * 20, "g": [i // 4 for i in range(40)]}).to_csv(
        tmp_path / "train.csv", index=False
    )
    monkeypatch.setattr(E, "project_root", lambda: tmp_path)
    return tmp_path


def test_make_folds_cli_writes_table_and_meta(fold_project):
    args = ["--train", str(fold_project / "train.csv"), "--id-col", "id", "--strategy", "stratified_group"]
    result = CliRunner().invoke(make_folds.main, [*args, "--target-col", "y", "--group-col", "g", "--n-splits", "4"])
    assert result.exit_code == 0, result.output
    table = pd.read_csv(fold_project / "output/folds/default.csv")
    assert list(table.columns) == ["id", "fold"] and table["fold"].nunique() == 4
    meta = json.loads((fold_project / "output/folds/default.csv.meta.json").read_text())
    assert meta["strategy"] == "stratified_group" and meta["group_col"] == "g"


def test_make_folds_cli_refuses_to_overwrite_without_force(fold_project):
    args = ["--train", str(fold_project / "train.csv"), "--id-col", "id", "--strategy", "kfold"]
    assert CliRunner().invoke(make_folds.main, args).exit_code == 0
    before = (fold_project / "output/folds/default.csv").read_text()
    again = CliRunner().invoke(make_folds.main, [*args, "--seed", "1"])
    assert again.exit_code == 2 and (fold_project / "output/folds/default.csv").read_text() == before
    E.freeze(fold_project)
    frozen = CliRunner().invoke(make_folds.main, [*args, "--seed", "1"])
    assert frozen.exit_code == 2 and "凍結中" in frozen.output
    forced = CliRunner().invoke(make_folds.main, [*args, "--seed", "1", "--force"])
    assert forced.exit_code == 0 and E.verify(fold_project)["status"] == "changed"


# ---- evaluator_lock CLI -------------------------------------------------------


def test_evaluator_cli_exit_codes(fold_project):
    run = CliRunner().invoke
    assert run(evaluator_lock.cli, ["verify"]).exit_code == 0
    assert run(evaluator_lock.cli, ["verify", "--strict"]).exit_code == E.EXIT_ERROR
    assert run(evaluator_lock.cli, ["freeze", "--reason", "CV 確定"]).exit_code == 0
    assert run(evaluator_lock.cli, ["freeze"]).exit_code == E.EXIT_ERROR
    assert run(evaluator_lock.cli, ["verify", "--strict"]).exit_code == 0
    (fold_project / "competition/metric.py").write_text("# changed\n")
    changed = run(evaluator_lock.cli, ["verify"])
    assert changed.exit_code == E.EXIT_CHANGED and "competition/metric.py" in changed.output
    assert run(evaluator_lock.cli, ["refreeze"]).exit_code != 0  # 理由なしは不可
    assert run(evaluator_lock.cli, ["refreeze", "--reason", "指標のバグ修正"]).exit_code == 0
    status = run(evaluator_lock.cli, ["status"])
    assert "世代 2" in status.output and "指標のバグ修正" in status.output


# ---- push_kaggle --------------------------------------------------------------


def test_code_files_cover_shared_code_and_the_chosen_experiment_only():
    files = [p.as_posix() for p in push_kaggle.collect_code_files(ROOT, ["exp000_sample"])]
    assert "utils/cv.py" in files and "competition/metric.py" in files
    assert any(f.startswith("experiments/exp000_sample/") and f.endswith(".py") for f in files)
    assert not any(f.startswith("experiments/expA00_sample/") for f in files)
    assert not any("__pycache__" in f or f.endswith(".md") for f in files)


def kernel_meta(**override):
    meta = {
        "id": "nawta/demo-inference",
        "title": "demo inference",
        "code_file": "inference.py",
        "language": "python",
        "kernel_type": "script",
        "is_private": "true",
        "enable_gpu": "false",
        "enable_internet": "false",
        "dataset_sources": ["nawta/demo-code"],
        "competition_sources": ["demo"],
        "kernel_sources": [],
        "model_sources": [],
    }
    return meta | override


def test_kernel_metadata_validation(tmp_path):
    (tmp_path / "inference.py").write_text("print('hi')\n")
    comp = C.load_competition(tmp_path) | {"slug": "demo", "is_code_competition": True}
    assert push_kaggle.validate_kernel_metadata(kernel_meta(), tmp_path, comp) == ([], [])

    cases = [
        ({"enable_internet": "true"}, "インターネット不可"),
        ({"enable_internet": True}, "インターネット不可"),
        ({"competition_sources": []}, "competition_sources"),
        ({"code_file": "missing.py"}, "code_file"),
        ({"kernel_type": "dashboard"}, "kernel_type"),
        ({"id": "<your-username>/demo"}, "ユーザー名/ノートブック名"),
        ({"dataset_sources": ["<your-username>/demo-code"]}, "雛形"),
        ({"title": ""}, "title"),
    ]
    for override, message in cases:
        errors, _ = push_kaggle.validate_kernel_metadata(kernel_meta(**override), tmp_path, comp)
        assert any(message in e for e in errors), (override, errors)

    _, warnings = push_kaggle.validate_kernel_metadata(kernel_meta(is_private="false"), tmp_path, comp)
    assert any("is_private" in w for w in warnings)


def test_push_commands_are_dry_run_by_default(monkeypatch):
    monkeypatch.setattr(K, "run_kaggle", lambda *a, **k: pytest.fail("dry-run で送信してはいけない"))
    result = CliRunner().invoke(push_kaggle.cli, ["code", "--exp", "exp000_sample", "--title", "demo-code"])
    assert result.exit_code == 0 and "dry-run" in result.output and "utils/cv.py" in result.output
    assert not (ROOT / "tmp" / "kaggle_code").exists()


# ---- upload_model -------------------------------------------------------------


def test_upload_model_dry_run_lists_matching_files_only(tmp_path):
    run = tmp_path / "exp001_x" / "000"
    run.mkdir(parents=True)
    for name in ("best_model.pt", "config.yaml", "results.json", "oof.csv"):
        (run / name).write_text("x")
    result = CliRunner().invoke(upload_model.main, ["--dir", str(tmp_path), "--title", "t", "--dry-run"])
    assert result.exit_code == 0, result.output
    assert "best_model.pt" in result.output and "config.yaml" in result.output
    assert "oof.csv" not in result.output and "dry-run" in result.output
    empty = CliRunner().invoke(upload_model.main, ["--dir", str(tmp_path), "-e", ".onnx", "--dry-run"])
    assert empty.exit_code != 0


# ---- run_bg.sh ----------------------------------------------------------------


def run_bg(tmp_path, *args):
    env = os.environ | {"RUN_BG_DIR": str(tmp_path / "runs")}
    return subprocess.run(["bash", str(ROOT / "tools/run_bg.sh"), *args], capture_output=True, text=True, env=env)


def test_run_bg_records_exit_codes_for_success_and_failure(tmp_path):
    assert run_bg(tmp_path, "start", "ok", "--", "bash", "-c", "echo hello; exit 0").returncode == 0
    assert run_bg(tmp_path, "start", "ng", "--", "bash", "-c", "echo boom >&2; exit 3").returncode == 0
    assert run_bg(tmp_path, "wait", "ok", "30").returncode == 0
    failed = run_bg(tmp_path, "wait", "ng", "30")
    assert failed.returncode == 3 and "EXIT=3" in failed.stdout and "boom" in failed.stdout
    status = run_bg(tmp_path, "status").stdout
    assert "done" in status and "failed(3)" in status
    tail = run_bg(tmp_path, "tail", "ok").stdout
    assert "hello" in tail and "EXIT=0" in tail


def test_run_bg_refuses_duplicate_names_and_can_stop_a_job(tmp_path):
    assert run_bg(tmp_path, "start", "long", "--", "sleep", "60").returncode == 0
    assert "running" in run_bg(tmp_path, "status").stdout
    assert run_bg(tmp_path, "start", "long", "--", "sleep", "60").returncode == 2
    assert run_bg(tmp_path, "stop", "long").returncode == 0
    for _ in range(50):
        if "running" not in run_bg(tmp_path, "status").stdout:
            break
        time.sleep(0.1)
    assert "running" not in run_bg(tmp_path, "status").stdout


def test_run_bg_rejects_bad_usage(tmp_path):
    assert run_bg(tmp_path, "start", "bad name", "--", "true").returncode == 2
    assert run_bg(tmp_path, "start", "x").returncode == 2
    assert run_bg(tmp_path, "tail", "nothing").returncode == 2
    assert run_bg(tmp_path).returncode == 2
    assert "ジョブはありません" in run_bg(tmp_path, "status").stdout
