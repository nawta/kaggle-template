"""小さめのツール（コンペ設定・fold CLI・凍結 CLI・push・upload・run_bg）のテスト。"""

import importlib
import json
import os
import subprocess
import time
from dataclasses import replace
from datetime import date
from pathlib import Path
from types import SimpleNamespace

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


def test_json_object_with_a_nested_array_is_not_mistaken_for_the_array():
    assert K.parse_json_output('{"numAllowedNow": 3, "history": [1, 2]}') == {"numAllowedNow": 3, "history": [1, 2]}
    assert K.parse_json_output('Using competition: demo\n{"numAllowedNow": 3, "history": [1, 2]}') == {
        "numAllowedNow": 3,
        "history": [1, 2],
    }
    assert K.parse_json_output('note [x]\n[{"ref": 1, "tags": {"a": 1}}]') == [{"ref": 1, "tags": {"a": 1}}]


@pytest.mark.parametrize(
    ("returncode", "stdout", "expected"),
    [
        (
            0,
            "Your private Dataset is being created. Please check progress at https://www.kaggle.com/datasets/u/d",
            "ok",
        ),
        (0, "Dataset version is being created. Please check progress at https://www.kaggle.com/u/error-analysis", "ok"),
        (0, "Kernel version 3 successfully pushed.  Please check progress at https://www.kaggle.com/code/u/k", "ok"),
        (1, "", "failed"),
        (0, "Dataset version creation error: See previous output", "failed"),  # CLI は終了コード 0 のまま
        (0, "Kernel push error: see previous output", "failed"),
        (0, "", "unknown"),
        (0, "The following are not valid tags and could not be added to the dataset: ['x']", "unknown"),
    ],
)
def test_push_outcome_does_not_trust_the_exit_code_alone(returncode, stdout, expected):
    out = SimpleNamespace(returncode=returncode, stdout=stdout, stderr="")
    assert K.push_outcome(out)[0] == expected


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


def test_make_folds_cli_keeps_ids_as_written(fold_project):
    # 先頭に 0 が付く id を数値として読むと、fold 表の id が "1" になり、実験側の "001" と一致しなくなる
    ids = [f"{i:03d}" for i in range(40)]
    pd.DataFrame({"id": ids, "y": [0, 1] * 20}).to_csv(fold_project / "padded.csv", index=False)
    args = ["--train", str(fold_project / "padded.csv"), "--id-col", "id", "--strategy", "kfold", "--name", "padded"]
    result = CliRunner().invoke(make_folds.main, args)
    assert result.exit_code == 0, result.output
    from utils.folds import load_folds

    assert load_folds(fold_project / "output/folds/padded.csv")["id"].tolist() == ids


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


@pytest.fixture
def code_project(tmp_path):
    """コードの Dataset に入るもの・入らないものを並べた小さなプロジェクト。"""
    files = {
        "utils/cv.py": "",
        "competition/metric.py": "",
        "competition/competition.toml": 'slug = "demo"\n',
        "competition/evaluator.lock.json": "{}",
        "experiments/__init__.py": "",
        "experiments/exp001_x/pipeline.py": "",
        "experiments/exp001_x/tokenizer.py": "",  # 認証情報ではない
        "experiments/exp001_x/exp/001.yaml": "seed: 1\n",
        "experiments/exp001_x/kaggle.json": '{"username": "u", "key": "k"}',
        "experiments/exp001_x/.env": "WANDB_API_KEY=x\n",
        "experiments/exp001_x/access_token.json": "{}",
        "experiments/exp001_x/wandb/run-1/config.yaml": "",
        "experiments/exp001_x/outputs/2027-01-01/log.yaml": "",
        "experiments/exp001_x/__pycache__/pipeline.cpython-313.pyc": "",
        "experiments/exp002_y/pipeline.py": "",
        "output/folds/default.csv": "id,fold\n1,0\n",
        "output/folds/default.csv.meta.json": "{}",
        "output/experiments/exp001_x/001/oof.csv": "id,fold,target,pred\n",
    }
    for rel, text in files.items():
        path = tmp_path / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
    return tmp_path


def test_code_dataset_carries_settings_and_fold_tables_but_no_credentials(code_project):
    files = {p.as_posix() for p in push_kaggle.collect_code_files(code_project, ["exp001_x"])}
    assert files == {
        "utils/cv.py",
        "competition/metric.py",
        "competition/competition.toml",  # 提出形式の設定（推論側の検査が学習時と同じになる）
        "experiments/__init__.py",
        "experiments/exp001_x/pipeline.py",
        "experiments/exp001_x/tokenizer.py",
        "experiments/exp001_x/exp/001.yaml",
        "output/folds/default.csv",  # 学習と同じ fold 表
        "output/folds/default.csv.meta.json",
    }
    # 拡張子は対象だが名前が認証情報らしいもの。dry-run で「送らない」と表示する
    # （.env は拡張子が対象外なので、候補にも入らない）
    withheld = {p.as_posix() for p in push_kaggle.withheld_files(code_project, ["exp001_x"])}
    assert withheld == {"experiments/exp001_x/kaggle.json", "experiments/exp001_x/access_token.json"}


@pytest.mark.parametrize("name", ["../secrets", "exp001_x/../..", "/etc", ""])
def test_experiment_names_cannot_point_outside_the_experiments_folder(code_project, name):
    with pytest.raises(Exception, match="フォルダ名"):
        push_kaggle.collect_code_files(code_project, [name])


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


def test_missing_internet_setting_is_treated_as_enabled(tmp_path):
    # kaggle CLI は enable_internet を書かないと true として送る。書き忘れを「無効」と読まない
    (tmp_path / "inference.py").write_text("print('hi')\n")
    meta = kernel_meta()
    del meta["enable_internet"]
    no_internet = C.load_competition(tmp_path) | {"slug": "demo", "is_code_competition": True}
    errors, warnings = push_kaggle.validate_kernel_metadata(meta, tmp_path, no_internet)
    assert any("インターネット不可" in e for e in errors) and any("未指定" in w for w in warnings)
    allowed = no_internet | {"code_competition": {"internet": True}}
    errors, warnings = push_kaggle.validate_kernel_metadata(meta, tmp_path, allowed)
    assert errors == [] and any("未指定" in w for w in warnings)


@pytest.mark.parametrize(
    ("stdout", "exit_code"),
    [
        ("Kernel version 3 successfully pushed.  Please check progress at https://www.kaggle.com/code/u/k", 0),
        ("Kernel push error: see previous output", 1),  # CLI の終了コードは 0
        ("", 3),  # 成功とも失敗とも分からない
    ],
)
def test_kernel_push_reports_failures_the_cli_hides_behind_exit_code_zero(tmp_path, monkeypatch, stdout, exit_code):
    kernel_dir = tmp_path / "kernel"
    kernel_dir.mkdir()
    (kernel_dir / "inference.py").write_text("print('hi')\n")
    (kernel_dir / "kernel-metadata.json").write_text(json.dumps(kernel_meta(competition_sources=[])))
    monkeypatch.setattr(push_kaggle.C, "project_root", lambda: tmp_path)
    calls = []

    def fake(args, timeout=None):
        calls.append(args)
        return SimpleNamespace(returncode=0, stdout=stdout, stderr="")

    monkeypatch.setattr(K, "run_kaggle", fake)
    dry = CliRunner().invoke(push_kaggle.cli, ["kernel"])
    assert dry.exit_code == 0 and calls == [] and "dry-run" in dry.output
    done = CliRunner().invoke(push_kaggle.cli, ["kernel", "--execute"])
    assert done.exit_code == exit_code, done.output
    assert calls == [["kernels", "push", "-p", str(kernel_dir)]]


def test_code_push_stages_files_sends_them_and_cleans_up(code_project, monkeypatch):
    monkeypatch.setattr(push_kaggle.C, "project_root", lambda: code_project)
    monkeypatch.setattr(K, "kaggle_username", lambda default=None: "nawta")
    seen = {}

    def fake(args, timeout=None):
        stage = Path(args[args.index("-p") + 1])
        seen["args"] = args
        seen["files"] = sorted(p.relative_to(stage).as_posix() for p in stage.rglob("*") if p.is_file())
        return SimpleNamespace(returncode=0, stdout="Dataset version creation error: See previous output", stderr="")

    monkeypatch.setattr(K, "run_kaggle", fake)
    done = CliRunner().invoke(push_kaggle.cli, ["code", "--exp", "exp001_x", "--execute"])
    assert done.exit_code == 1 and "エラーを報告" in done.output
    assert seen["args"][:2] == ["datasets", "version"] and "dataset-metadata.json" in seen["files"]
    assert "experiments/exp001_x/kaggle.json" not in seen["files"] and "output/folds/default.csv" in seen["files"]
    assert not (code_project / "tmp" / "kaggle_code").exists()
    dry = CliRunner().invoke(push_kaggle.cli, ["code", "--exp", "exp001_x"])
    assert "送らない（認証情報らしい名前）: experiments/exp001_x/kaggle.json" in dry.output


def test_push_commands_are_dry_run_by_default(monkeypatch):
    monkeypatch.setattr(K, "run_kaggle", lambda *a, **k: pytest.fail("dry-run で送信してはいけない"))
    result = CliRunner().invoke(push_kaggle.cli, ["code", "--exp", "exp000_sample", "--title", "demo-code"])
    assert result.exit_code == 0 and "dry-run" in result.output and "utils/cv.py" in result.output
    assert not (ROOT / "tmp" / "kaggle_code").exists()


# ---- upload_model -------------------------------------------------------------


@pytest.fixture
def model_dir(tmp_path, monkeypatch):
    run = tmp_path / "models" / "exp001_x" / "000"
    run.mkdir(parents=True)
    for name in ("best_model.pt", "config.yaml", "results.json", "oof.csv"):
        (run / name).write_text("x")
    monkeypatch.setattr(upload_model.C, "project_root", lambda: tmp_path)
    monkeypatch.setattr(K, "kaggle_username", lambda default=None: "nawta")
    return tmp_path / "models"


def test_upload_model_sends_nothing_unless_execute_is_given(model_dir, monkeypatch):
    monkeypatch.setattr(K, "run_kaggle", lambda *a, **k: pytest.fail("dry-run で送信してはいけない"))
    for flags in ([], ["--dry-run"]):  # 何も付けないときも dry-run（以前は既定で送っていた）
        result = CliRunner().invoke(upload_model.main, ["--dir", str(model_dir), "--title", "t", *flags])
        assert result.exit_code == 0, result.output
        assert "best_model.pt" in result.output and "config.yaml" in result.output
        assert "oof.csv" not in result.output and "dry-run" in result.output
    empty = CliRunner().invoke(upload_model.main, ["--dir", str(model_dir), "-e", ".onnx"])
    assert empty.exit_code != 0
    both = CliRunner().invoke(upload_model.main, ["--dir", str(model_dir), "--title", "t", "--execute", "--dry-run"])
    assert both.exit_code != 0 and "同時に指定できません" in both.output


@pytest.mark.parametrize(
    ("flags", "stdout", "exit_code", "command"),
    [
        (["--new"], "Your private Dataset is being created. Please check progress at https://x", 0, "create"),
        ([], "Dataset version is being created. Please check progress at https://x", 0, "version"),
        ([], "Dataset version creation error: See previous output", 1, "version"),
        ([], "", 3, "version"),
    ],
)
def test_upload_model_checks_what_the_cli_reported(model_dir, monkeypatch, flags, stdout, exit_code, command):
    seen = {}

    def fake(args, timeout=None):
        stage = Path(args[args.index("-p") + 1])
        seen["args"] = args
        seen["files"] = sorted(p.relative_to(stage).as_posix() for p in stage.rglob("*") if p.is_file())
        seen["meta"] = json.loads((stage / "dataset-metadata.json").read_text())
        return SimpleNamespace(returncode=0, stdout=stdout, stderr="")

    monkeypatch.setattr(K, "run_kaggle", fake)
    result = CliRunner().invoke(upload_model.main, ["--dir", str(model_dir), "--title", "t", "--execute", *flags])
    assert result.exit_code == exit_code, result.output
    assert seen["args"][:2] == ["datasets", command] and "--keep-tabular" in seen["args"]
    assert seen["args"][seen["args"].index("-r") + 1] == "tar"  # フォルダ構造を保つ
    assert seen["files"] == [
        "dataset-metadata.json",
        "exp001_x/000/best_model.pt",
        "exp001_x/000/config.yaml",
        "exp001_x/000/results.json",
    ]
    assert seen["meta"]["id"] == "nawta/t"
    assert not (model_dir.parent / "tmp" / "upload_model").exists()


# ---- kernel/inference.py ------------------------------------------------------


def test_inference_uses_the_same_config_as_training(tmp_path):
    inference = importlib.import_module("kernel.inference")
    pipeline = importlib.import_module("experiments.exp000_sample.pipeline")
    exp_dir = ROOT / "experiments" / "exp000_sample"
    assert inference.load_run_config(pipeline, exp_dir, "default") == pipeline.ExpConfig()
    assert inference.load_run_config(pipeline, exp_dir, "001") == replace(pipeline.ExpConfig(), seed=634)
    assert inference.load_run_config(pipeline, exp_dir, "000").folds == [0]
    with pytest.raises(SystemExit, match="設定ファイルがありません"):
        inference.load_run_config(pipeline, exp_dir, "999")

    custom = tmp_path / "exp001_x"
    (custom / "exp").mkdir(parents=True)
    (custom / "exp" / "002.yaml").write_text("defaults:\n  - default@_here_\nseed: 5\nlearning_rte: 0.5\n")
    with pytest.raises(SystemExit, match="learning_rte"):  # 綴りの違う項目を黙って無視しない
        inference.load_run_config(pipeline, custom, "002")


def test_inference_reproduces_the_training_submission(tmp_path):
    inference = importlib.import_module("kernel.inference")
    pipeline = importlib.import_module("experiments.exp000_sample.pipeline")
    cfg = replace(pipeline.ExpConfig(), seed=634)  # exp/001.yaml と同じ設定
    pipeline.run(
        cfg, exp_name="exp000_sample/001", output_dir=tmp_path / "train", input_dir=tmp_path, folds_dir=tmp_path / "f"
    )
    out = tmp_path / "kaggle_out"
    inference.main(["--exp", "exp000_sample", "--run", "001", "--code-dir", str(ROOT), "--output-dir", str(out)])
    trained = pd.read_csv(tmp_path / "train" / "submission.csv")
    inferred = pd.read_csv(out / "submission.csv")
    pd.testing.assert_frame_equal(trained, inferred)


def test_inference_refuses_debug_configs_and_finds_inputs_wherever_kaggle_puts_them(tmp_path, monkeypatch):
    inference = importlib.import_module("kernel.inference")
    pipeline = importlib.import_module("experiments.exp000_sample.pipeline")
    monkeypatch.setattr(inference, "load_run_config", lambda *a: replace(pipeline.ExpConfig(), debug=True))
    with pytest.raises(SystemExit, match="debug"):
        inference.main(["--exp", "exp000_sample", "--code-dir", str(ROOT), "--output-dir", str(tmp_path / "o")])

    (tmp_path / "input" / "competitions" / "demo").mkdir(parents=True)
    (tmp_path / "input" / "demo-code" / "utils").mkdir(parents=True)
    assert inference.find_input("demo", tmp_path / "input") == tmp_path / "input" / "competitions" / "demo"
    assert inference.find_input("demo-code", tmp_path / "input") == tmp_path / "input" / "demo-code"
    assert inference.find_input("nothing", tmp_path / "input") is None
    assert inference.find_input("demo", tmp_path / "no-such-dir") is None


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


def test_run_bg_does_not_confuse_job_names_that_end_the_same_way(tmp_path):
    # baseline を指定したのに exp001_baseline の記録を見る、という取り違えをしない
    assert run_bg(tmp_path, "start", "baseline", "--", "bash", "-c", "echo first; exit 0").returncode == 0
    assert run_bg(tmp_path, "wait", "baseline", "30").returncode == 0
    assert run_bg(tmp_path, "start", "exp001_baseline", "--", "bash", "-c", "echo second; exit 4").returncode == 0
    assert run_bg(tmp_path, "wait", "exp001_baseline", "30").returncode == 4
    plain = run_bg(tmp_path, "wait", "baseline", "30")
    assert plain.returncode == 0 and "first" in plain.stdout and "second" not in plain.stdout
    assert "first" in run_bg(tmp_path, "tail", "baseline").stdout


def test_run_bg_stop_records_the_exit_and_takes_child_processes_with_it(tmp_path):
    marker = f"run-bg-test-{os.getpid()}"
    script = f"sleep 300 & exec -a {marker} sleep 300"
    assert run_bg(tmp_path, "start", "tree", "--", "bash", "-c", script).returncode == 0
    time.sleep(0.5)
    assert run_bg(tmp_path, "stop", "tree").returncode == 0
    for _ in range(50):
        if "failed(143)" in run_bg(tmp_path, "status").stdout:
            break
        time.sleep(0.1)
    assert "failed(143)" in run_bg(tmp_path, "status").stdout  # 止めたことが記録に残る（成功にも died にもならない）
    assert "EXIT=143" in run_bg(tmp_path, "tail", "tree").stdout
    time.sleep(0.3)
    leftover = subprocess.run(["pgrep", "-f", marker], capture_output=True, text=True).stdout.strip()
    assert leftover == "", "stop したあとに子プロセスが残っている"


def test_run_bg_does_not_report_an_unrelated_process_as_a_running_job(tmp_path):
    runs = tmp_path / "runs"
    runs.mkdir()
    (runs / "20270101-000000_stale.cmd").write_text("x\n")
    (runs / "20270101-000000_stale.log").write_text("# started\n")
    # 再起動などで、記録に残った PID が別のプロセス（ここではテスト自身）に使い回された状態
    (runs / "20270101-000000_stale.pid").write_text(f"{os.getpid()}\n")
    assert "died" in run_bg(tmp_path, "status").stdout
    assert run_bg(tmp_path, "start", "stale", "--", "true").returncode == 0  # 同名のジョブを始められる


def test_run_bg_validates_numbers(tmp_path):
    assert run_bg(tmp_path, "start", "n", "--", "true").returncode == 0
    assert run_bg(tmp_path, "wait", "n", "soon").returncode == 2
    assert run_bg(tmp_path, "tail", "n", "many").returncode == 2
