"""Claude Code のフック（.claude/hooks/）を、実際と同じく「標準入力に JSON」で起動して確かめる。"""

import importlib.util
import json
import os
import subprocess
import sys
from datetime import date
from pathlib import Path

import pytest

from tools import collect_results
from utils import evaluator as E

ROOT = Path(__file__).resolve().parent.parent
HOOKS = ROOT / ".claude" / "hooks"


def run_hook(name: str, payload: dict, project: Path, **env) -> tuple[int, dict | None, str]:
    """(終了コード, 出力 JSON の hookSpecificOutput, 標準出力) を返す。"""
    full_env = {k: v for k, v in os.environ.items() if k != "KAGGLE_ALLOW_EVALUATOR_EDIT"}
    full_env |= {"CLAUDE_PROJECT_DIR": str(project), **env}
    done = subprocess.run(
        [sys.executable, str(HOOKS / name)], input=json.dumps(payload), capture_output=True, text=True, env=full_env
    )
    out = done.stdout.strip()
    parsed = json.loads(out)["hookSpecificOutput"] if out.startswith("{") else None
    return done.returncode, parsed, out


def load(name: str):
    spec = importlib.util.spec_from_file_location(name, HOOKS / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def project(tmp_path):
    for rel in E.DEFAULT_FILES:
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / rel).write_text("# x\n")
    (tmp_path / "input").mkdir()
    (tmp_path / "experiments").mkdir()
    return tmp_path


def edit(path, tool="Edit", cwd=None):
    key = "notebook_path" if tool == "NotebookEdit" else "file_path"
    payload = {"hook_event_name": "PreToolUse", "tool_name": tool, "tool_input": {key: str(path)}}
    return payload | ({"cwd": str(cwd)} if cwd else {})


# ---- protect_paths ------------------------------------------------------------


def test_ordinary_edits_pass_without_output(project):
    for target in (project / "experiments/exp001_x/run.py", project / "README.md", "/tmp/elsewhere.py"):
        assert run_hook("protect_paths.py", edit(target), project) == (0, None, "")


@pytest.mark.parametrize("tool", ["Edit", "Write", "NotebookEdit"])
def test_raw_data_is_read_only(project, tool):
    code, out, _ = run_hook("protect_paths.py", edit(project / "input/demo/train.csv", tool), project)
    assert code == 0 and out["permissionDecision"] == "deny" and "読み取り専用" in out["permissionDecisionReason"]
    assert out["hookEventName"] == "PreToolUse"


def test_relative_and_dotdot_paths_are_resolved_before_checking(project):
    relative = run_hook("protect_paths.py", edit("input/a.csv", cwd=project), project)[1]
    sneaky = run_hook("protect_paths.py", edit(project / "experiments/../input/a.csv"), project)[1]
    assert relative["permissionDecision"] == sneaky["permissionDecision"] == "deny"


def test_evaluator_is_editable_until_frozen_then_denied(project):
    target = project / "competition/metric.py"
    assert run_hook("protect_paths.py", edit(target), project)[1] is None
    E.freeze(project)
    code, out, _ = run_hook("protect_paths.py", edit(target), project)
    assert code == 0 and out["permissionDecision"] == "deny" and "凍結中の評価器" in out["permissionDecisionReason"]
    # 人が直すときの抜け道（明示的な環境変数）
    assert run_hook("protect_paths.py", edit(target), project, KAGGLE_ALLOW_EVALUATOR_EDIT="1")[1] is None
    # 凍結対象でないファイルは変わらず編集できる
    assert run_hook("protect_paths.py", edit(project / "utils/artifacts.py"), project)[1] is None


def test_lock_file_itself_cannot_be_edited_even_with_the_override(project):
    E.freeze(project)
    out = run_hook("protect_paths.py", edit(project / E.LOCK_FILE), project, KAGGLE_ALLOW_EVALUATOR_EDIT="1")[1]
    assert out["permissionDecision"] == "deny" and "evaluator_lock" in out["permissionDecisionReason"]


@pytest.mark.parametrize(
    "rel", ["competition/competition.toml", ".claude/settings.json", ".claude/hooks/guard_bash.py"]
)
def test_facts_and_guardrails_ask_for_confirmation(project, rel):
    out = run_hook("protect_paths.py", edit(project / rel), project)[1]
    assert out["permissionDecision"] == "ask"


def test_broken_input_never_blocks_editing(project):
    done = subprocess.run(
        [sys.executable, str(HOOKS / "protect_paths.py")], input="not json", capture_output=True, text=True
    )
    assert done.returncode == 0 and done.stdout == ""
    assert run_hook("protect_paths.py", {"tool_input": {}}, project) == (0, None, "")
    (project / "competition").mkdir(exist_ok=True)
    (project / E.LOCK_FILE).write_text("{broken")
    assert run_hook("protect_paths.py", edit(project / "competition/metric.py"), project)[1] is None


# ---- guard_bash ---------------------------------------------------------------

ASK = [
    "kaggle competitions submit demo -f submission.csv -m 'x'",
    "uv run kaggle c submit demo -f s.csv -m x",
    "make submit-execute FILE=a.csv MSG=x",
    "make UV= submit-execute FILE=a.csv MSG=x",
    "uv run python -m tools.submit out/submission.csv -m 'v3' --execute",
    "python -m tools.submit out/submission.csv --execute -m v3",
    "kaggle datasets version -p tmp/x -m update -r zip",
    "kaggle datasets create -p tmp/x",
    "kaggle kernels push -p kernel",
    "kaggle models instances create -p model",
    "python -m tools.push_kaggle code --exp exp001_x --execute",
    "python -m tools.upload_model --dir output/experiments/exp001_x --title t --new",
    "make refreeze REASON='指標のバグ修正'",
    "python -m tools.evaluator_lock refreeze --reason x",
    "python -m tools.make_folds --train input/demo/train.csv --id-col id --strategy kfold --force",
    "rm -rf input/demo",
    "mv input/demo/train.csv /tmp/",
    "sed -i 's/a/b/' input/demo/train.csv",
    "python clean.py > input/demo/train_clean.csv",
]
PASS = [
    "python -m tools.submit out/submission.csv -m 'v3'",
    "make submit FILE=a.csv MSG=x",
    "python -m tools.push_kaggle code --exp exp001_x",
    "python -m tools.push_kaggle kernel",
    "python -m tools.upload_model --dir output/experiments/exp001_x --title t --dry-run",
    "kaggle competitions submissions demo",
    "kaggle competitions submission-limits demo --json",
    "kaggle competitions download demo -p input/demo",
    "unzip input/demo.zip -d input/demo",
    "cp input/demo/train.csv /tmp/train.csv",
    "head -3 input/demo/train.csv",
    "python -m tools.evaluator_lock verify",
    "make freeze REASON='CV 設計を確定'",
    "python -m tools.make_folds --train input/demo/train.csv --id-col id --strategy kfold",
    "make train EXP=exp001_x NUM=001",
    "git status && git diff",
    "rm -rf output/experiments/exp001_x/000",
    "python -m pytest tests/test_submit.py",
]


@pytest.mark.parametrize("command", ASK)
def test_irreversible_commands_ask_first(project, command):
    code, out, _ = run_hook("guard_bash.py", {"tool_name": "Bash", "tool_input": {"command": command}}, project)
    assert code == 0 and out is not None, command
    assert out["permissionDecision"] == "ask" and out["permissionDecisionReason"]


@pytest.mark.parametrize("command", PASS)
def test_read_only_and_dry_run_commands_pass(project, command):
    assert run_hook("guard_bash.py", {"tool_name": "Bash", "tool_input": {"command": command}}, project) == (
        0,
        None,
        "",
    )


def test_shell_writes_to_frozen_evaluator_files_ask(project):
    writes = [
        "sed -i 's/RMSE/MAE/' competition/metric.py",
        "cat new.py > utils/cv.py",
        "cp /tmp/metric.py competition/metric.py",
    ]
    for command in writes:  # 凍結前は対象外
        assert run_hook("guard_bash.py", {"tool_input": {"command": command}}, project)[1] is None
    E.freeze(project)
    for command in writes:
        out = run_hook("guard_bash.py", {"tool_input": {"command": command}}, project)[1]
        assert out["permissionDecision"] == "ask" and "凍結中の評価器" in out["permissionDecisionReason"]
    reads = ["cat competition/metric.py", "python -m pytest tests/test_metric.py", "git diff -- utils/cv.py"]
    for command in reads:
        assert run_hook("guard_bash.py", {"tool_input": {"command": command}}, project)[1] is None
    assert run_hook("guard_bash.py", {"tool_input": {"command": f"echo x > {E.LOCK_FILE}"}}, project)[1] is not None


def test_bash_guard_never_fails_on_odd_input(project):
    assert run_hook("guard_bash.py", {"tool_input": {}}, project) == (0, None, "")
    done = subprocess.run([sys.executable, str(HOOKS / "guard_bash.py")], input="", capture_output=True, text=True)
    assert done.returncode == 0 and done.stdout == ""


# ---- format_python ------------------------------------------------------------


def test_python_files_are_formatted_and_imports_sorted(project):
    if not load("format_python").find_ruff(project):
        pytest.skip("ruff が見つかりません")
    target = project / "experiments" / "messy.py"
    target.write_text("import sys\nimport os\nx = {  'a':1 }\nprint(os,sys,x)\n")
    assert run_hook("format_python.py", edit(target), project)[0] == 0
    assert target.read_text() == 'import os\nimport sys\n\nx = {"a": 1}\nprint(os, sys, x)\n'


def test_formatter_skips_non_python_data_dirs_and_missing_files(project):
    module = load("format_python")
    (project / "input" / "a.py").write_text("x=1\n")
    (project / "notes.md").write_text("x=1\n")
    assert not module.should_format(project / "input" / "a.py", project)
    assert not module.should_format(project / "notes.md", project)
    assert not module.should_format(project / "experiments" / "missing.py", project)
    assert not module.should_format(Path("/tmp/outside.py"), project)
    for target in (project / "input" / "a.py", project / "missing.py"):
        assert run_hook("format_python.py", edit(target), project)[0] == 0
    assert (project / "input" / "a.py").read_text() == "x=1\n"


# ---- session_context ----------------------------------------------------------


def results_row(exp, cv, **override):
    row = {col: "" for col in collect_results.COLUMNS}
    row |= {"exp": exp, "run": "001", "cv": cv, "comparable": "yes", "eval_gen": "1"}
    return row | override


def test_session_card_summarises_existing_files(project):
    (project / "competition/metric.py").write_text('METRIC_NAME = "auc"\nGREATER_IS_BETTER = True\n')
    (project / "competition/competition.toml").write_text(
        'slug = "demo"\n[schedule]\nfinal_submission_deadline = "2027-03-01"\n[submission]\ndaily_limit = 3\n'
    )
    collect_results.write_tsv(
        project / "docs/results.tsv",
        [
            results_row("exp001_a", "0.800000"),
            results_row("exp002_b", "0.900000"),
            results_row("exp003_c", "0.990000", comparable="no"),
        ],
    )
    runs = project / "logs" / "runs"
    runs.mkdir(parents=True)
    for name, code in (("20270101-000000_ok", "0"), ("20270101-000001_oom", "137")):
        (runs / f"{name}.cmd").write_text("x\n")
        (runs / f"{name}.exit").write_text(code + "\n")
    (runs / "20270101-000002_dead.cmd").write_text("x\n")
    (runs / "20270101-000002_dead.pid").write_text("999999999\n")
    (runs / "20270101-000003_live.cmd").write_text("x\n")
    (runs / "20270101-000003_live.pid").write_text(f"{os.getpid()}\n")

    text = load("session_context").build(project, today=date(2027, 2, 27))
    assert "コンペ: demo" in text and "締切まで 2 日" in text and "今日の提出 0/3" in text
    assert "指標: auc（大きいほど良い" in text
    assert "評価器: 未凍結" in text
    assert "ベスト CV: 0.900000（exp002_b/001）" in text
    assert "実行中のジョブ: 20270101-000003_live" in text
    assert "20270101-000001_oom (EXIT=137)" in text and "20270101-000002_dead (EXIT なしで終了)" in text
    assert "20270101-000000_ok" not in text
    assert len(text.splitlines()) <= 15


def test_session_card_reports_evaluator_state(project):
    module = load("session_context")
    E.freeze(project)
    assert "評価器: 凍結中（世代 1）" in module.build(project)
    (project / "utils/cv.py").write_text("# changed\n")
    assert "⚠ 凍結後に変更あり" in module.build(project) and "utils/cv.py" in module.build(project)


def test_session_card_best_matches_the_ledger_tool(project):
    rows = [
        results_row("exp001_a", "0.50"),
        results_row("exp002_b", "0.10", status="discard"),
        results_row("exp003_c", "0.20", eval_gen="0"),
        results_row("exp004_d", "0.30"),
    ]
    module = load("session_context")
    for greater in (True, False):
        assert module.best_row(rows, greater) == collect_results.best_row(rows, greater)


def test_session_hook_prints_plain_text_and_survives_an_empty_project(project, tmp_path_factory):
    code, parsed, out = run_hook(
        "session_context.py", {"hook_event_name": "SessionStart", "source": "startup"}, project
    )
    assert code == 0 and parsed is None and out.startswith("[kaggle-template]") and "守ること" in out
    empty = tmp_path_factory.mktemp("empty")
    assert run_hook("session_context.py", {"source": "startup"}, empty) == (0, None, "")


def test_repo_session_card_runs_on_the_real_project():
    code, _, out = run_hook("session_context.py", {"source": "startup"}, ROOT)
    assert code == 0 and "指標:" in out and "評価器:" in out
