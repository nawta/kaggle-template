"""Claude Code のフック（.claude/hooks/）を、実際と同じく「標準入力に JSON」で起動して確かめる。"""

import importlib.util
import json
import os
import shutil
import subprocess
import sys
import time
from datetime import UTC, date, datetime, timedelta, timezone
from pathlib import Path

import pytest

from tools import collect_results
from tools import submit as submit_tool
from utils import competition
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
    assert run_hook("protect_paths.py", edit(project / "utils/submission.py"), project)[1] is None
    # 結果を記録する側（比較してよい実験かを決めるコード）も凍結の対象
    assert (
        run_hook("protect_paths.py", edit(project / "utils/artifacts.py"), project)[1]["permissionDecision"] == "deny"
    )


def test_lock_file_itself_cannot_be_edited_even_with_the_override(project):
    E.freeze(project)
    out = run_hook("protect_paths.py", edit(project / E.LOCK_FILE), project, KAGGLE_ALLOW_EVALUATOR_EDIT="1")[1]
    assert out["permissionDecision"] == "deny" and "evaluator_lock" in out["permissionDecisionReason"]


@pytest.mark.parametrize(
    "rel",
    [
        "competition/competition.toml",
        ".claude/settings.json",
        ".claude/settings.local.json",  # 個人の許可リスト。エージェントが自分で許可を足せないようにする
        ".claude/hooks/guard_bash.py",
    ],
)
def test_facts_and_guardrails_ask_for_confirmation(project, rel):
    out = run_hook("protect_paths.py", edit(project / rel), project)[1]
    assert out["permissionDecision"] == "ask"


def test_submission_ledger_asks_because_the_daily_count_is_read_from_it(project):
    for tool in ("Edit", "Write"):
        out = run_hook("protect_paths.py", edit(project / "docs/submissions.csv", tool), project)[1]
        assert out is not None and out["permissionDecision"] == "ask" and "提出台帳" in out["permissionDecisionReason"]
    assert run_hook("protect_paths.py", edit(project / "docs/experiments.md"), project)[1] is None


def test_editing_the_loop_record_asks_because_a_person_ends_the_loop(project):
    # 自律ループの記録。消す・書き換えると、試行数と時間の上限も、ループ中の送信の禁止も外れる
    for tool in ("Edit", "Write"):
        out = run_hook("protect_paths.py", edit(project / "output/autoloop.json", tool), project)[1]
        assert out["permissionDecision"] == "ask" and "人が" in out["permissionDecisionReason"]
    assert run_hook("protect_paths.py", edit(project / "output/notes.json"), project)[1] is None


# 送信前の確認（dry-run の既定・1日の提出上限・評価器の凍結・自律ループの上限）を実装しているファイル
ENFORCERS = [
    "tools/loop_guard.py",
    "tools/submit.py",
    "tools/push_kaggle.py",
    "tools/upload_model.py",
    "tools/_kaggle.py",
    "tools/evaluator_lock.py",
    "utils/evaluator.py",
    "utils/competition.py",
    "Makefile",
]


@pytest.mark.parametrize("rel", ENFORCERS)
def test_code_that_enforces_the_confirmations_asks_before_it_is_edited(project, rel):
    out = run_hook("protect_paths.py", edit(project / rel), project)[1]
    assert out is not None and out["permissionDecision"] == "ask" and "dry-run" in out["permissionDecisionReason"]


def test_every_tool_that_can_send_is_covered_by_the_edit_guard():
    # --execute を受け取るツールを足したときに、編集の確認から漏れないようにする
    decide = load("protect_paths").decide
    senders = [p for p in (ROOT / "tools").glob("*.py") if '"--execute"' in p.read_text(encoding="utf-8")]
    assert senders
    for path in senders:
        verdict = decide(path, ROOT, env={})
        assert verdict is not None and verdict[0] in ("ask", "deny"), path.name


def test_enforcing_code_listed_as_evaluator_is_still_denied_while_frozen(project):
    # competition/experiment.toml で凍結の対象に足したファイルは、確認ではなく拒否のまま
    (project / "utils/evaluator.py").write_text("# x\n")
    (project / "competition/experiment.toml").write_text('[evaluator]\nfiles = ["utils/evaluator.py"]\n')
    E.freeze(project)
    target = edit(project / "utils/evaluator.py")
    assert run_hook("protect_paths.py", target, project)[1]["permissionDecision"] == "deny"
    override = run_hook("protect_paths.py", target, project, KAGGLE_ALLOW_EVALUATOR_EDIT="1")[1]
    assert override["permissionDecision"] == "ask"


def test_raw_data_behind_a_symlink_is_still_read_only(tmp_path):
    # input/ を容量のあるディスクへのリンクにしている環境。リンク越しでも、実体を直接指しても止める
    project = tmp_path / "project"
    disk = tmp_path / "disk" / "kaggle_input"
    (disk / "demo").mkdir(parents=True)
    (disk / "demo" / "train.csv").write_text("id\n1\n")
    project.mkdir()
    (project / "input").symlink_to(disk, target_is_directory=True)
    for target in (
        project / "input/demo/train.csv",
        disk / "demo/train.csv",
        disk / "demo/new_file.csv",  # まだ無いファイルを作る場合
        project / "input/new_dir/x.csv",
    ):
        out = run_hook("protect_paths.py", edit(target), project)[1]
        assert out is not None and out["permissionDecision"] == "deny", target
    assert run_hook("protect_paths.py", edit(tmp_path / "disk" / "other.csv"), project)[1] is None


def test_frozen_file_reached_through_a_symlink_is_denied(project, tmp_path_factory):
    E.freeze(project)
    elsewhere = tmp_path_factory.mktemp("elsewhere")
    (elsewhere / "shortcut").symlink_to(project / "utils", target_is_directory=True)
    out = run_hook("protect_paths.py", edit(elsewhere / "shortcut" / "cv.py"), project)[1]
    assert out is not None and out["permissionDecision"] == "deny"


@pytest.mark.parametrize("hook", ["protect_paths.py", "guard_bash.py"])
def test_decisions_are_still_delivered_when_the_locale_cannot_print_japanese(project, hook):
    # 出力先が ASCII しか書けない環境で落ちると、フックが無効になって操作がそのまま通ってしまう
    payload = (
        edit(project / "input/a.csv") if hook == "protect_paths.py" else {"tool_input": {"command": "rm -rf input"}}
    )
    code, out, raw = run_hook(hook, payload, project, PYTHONIOENCODING="ascii", LC_ALL="C")
    assert code == 0 and out is not None and raw.isascii()
    assert "input/" in out["permissionDecisionReason"] and "読み取り専用" in out["permissionDecisionReason"]


def test_broken_input_never_blocks_editing(project):
    done = subprocess.run(
        [sys.executable, str(HOOKS / "protect_paths.py")], input="not json", capture_output=True, text=True
    )
    assert done.returncode == 0 and done.stdout == ""
    assert run_hook("protect_paths.py", {"tool_input": {}}, project) == (0, None, "")
    (project / "competition").mkdir(exist_ok=True)
    (project / E.LOCK_FILE).write_text("{broken")
    assert run_hook("protect_paths.py", edit(project / "competition/metric.py"), project)[1] is None


def test_unexpected_errors_ask_when_the_edit_names_a_protected_place(project):
    # 形の違う凍結記録（JSON としては読める）では、凍結中かどうかを判定できない
    (project / E.LOCK_FILE).write_text("[]")
    out = run_hook("protect_paths.py", edit(project / "competition/metric.py"), project)[1]
    assert (
        out is not None and out["permissionDecision"] == "ask" and "判定できません" in out["permissionDecisionReason"]
    )
    assert run_hook("protect_paths.py", edit(project / "experiments/exp001_x/run.py"), project) == (0, None, "")


@pytest.mark.parametrize(
    ("rel", "asks"),
    [
        ("input/demo/train.csv", True),
        ("Input/demo/train.csv", True),  # 大文字小文字を区別しない環境では同じ場所
        (E.LOCK_FILE, True),
        *((rel, True) for rel in E.DEFAULT_FILES),
        ("output/folds/default.csv", True),
        ("competition/competition.toml", True),
        (".claude/settings.local.json", True),
        (".claude/hooks/guard_bash.py", True),
        ("docs/submissions.csv", True),
        ("Makefile", True),
        ("my_input/a.csv", False),
        ("experiments/exp001_x/run.py", False),
        ("docs/experiments.md", False),
    ],
)
def test_unreadable_payload_asks_only_for_protected_places(project, rel, asks):
    for name in (rel, str(project / rel)):
        code, out, _ = run_hook("protect_paths.py", {"tool_input": [name]}, project)  # 想定と違う形の入力
        assert code == 0 and (out is not None and out["permissionDecision"] == "ask") == asks, name


def test_japanese_content_is_read_even_when_the_locale_is_ascii(project):
    # 再発防止: 入力を標準入力の文字コードで読むと、日本語を含む編集で例外になり、そのまま通っていた
    payload = edit(project / "input/a.csv") | {"note": "日本語"}
    env = os.environ | {"CLAUDE_PROJECT_DIR": str(project), "PYTHONIOENCODING": "ascii"}
    done = subprocess.run(
        [sys.executable, str(HOOKS / "protect_paths.py")],
        input=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        capture_output=True,
        env=env,
    )
    assert json.loads(done.stdout)["hookSpecificOutput"]["permissionDecision"] == "deny", done.stderr


# ---- guard_bash ---------------------------------------------------------------
# ここでは、フックとして起動したとき（標準入力の JSON → ask の出力）の代表的なコマンドを確かめる。
# 判定の細かい一覧（間接的な書き方、ディレクトリの追跡、止めすぎの防止）は tests/test_guard_bash.py。

ASK = [
    # 提出
    "kaggle competitions submit demo -f submission.csv -m 'x'",
    "uv run kaggle c submit demo -f s.csv -m x",
    "kaggle -W competitions submit demo -f s.csv -m x",
    "kaggle competitions \\\n  submit demo -f s.csv -m x",  # 行継続
    "/usr/local/bin/kaggle competitions submit demo -f s.csv -m x",
    'bash -c "kaggle competitions submit demo -f s.csv -m x"',
    "echo ok && kaggle competitions submit demo -f s.csv -m x",
    "X=1 timeout 60 kaggle competitions submit demo -f s.csv -m x",
    'echo "$(kaggle competitions submit demo -f s.csv -m x)"',
    "python -c \"import subprocess; subprocess.run('kaggle competitions submit demo -f s.csv -m x', shell=True)\"",
    "python -c \"from kaggle import api; api.competition_submit('s.csv', 'm', 'demo')\"",
    "make submit-execute FILE=a.csv MSG=x",
    "make RUNNER= submit-execute FILE=a.csv MSG=x",
    "make -C . submit-execute FILE=a.csv MSG=x",
    "make submit FILE=a.csv MSG=x ARGS=--execute",  # dry-run のターゲットを実行に変える
    'make submit FILE=a.csv MSG=x ARGS="--allow-partial --execute"',
    "uv run python -m tools.submit out/submission.csv -m 'v3' --execute",
    "python -m tools.submit out/submission.csv --execute -m v3",
    "python tools/submit.py out/submission.csv -m v3 --execute",  # モジュール名でなくパスで起動
    # アップロードと、Kaggle 上のものの変更・削除
    "kaggle datasets version -p tmp/x -m update -r zip",
    "kaggle datasets create -p tmp/x",
    "kaggle d version -p tmp/x -m u",
    "kaggle datasets delete me/x",
    "kaggle datasets metadata --update -p x me/x",
    "kaggle kernels push -p kernel",
    "kaggle kernels update -p kernel",
    "kaggle kernels delete me/k",
    "kaggle models instances create -p model",
    "kaggle files upload x.csv",
    "python -m tools.push_kaggle code --exp exp001_x --execute",
    "python -m tools.push_kaggle kernel --execute",
    'make push-kernel ARGS="--execute"',
    "make push-code-execute EXP=exp001_x",
    "make push-kernel-execute",
    "python -m tools.upload_model --dir output/experiments/exp001_x --title t --new --execute",
    "python -m tools.upload_model --dir x --title t --execute && python -m tools.upload_model --dir y --dry-run",
    "make upload-model-execute DIR=output/experiments/exp001_x TITLE=t",
    # 評価器
    "make refreeze REASON='指標のバグ修正'",
    "python -m tools.evaluator_lock refreeze --reason x",
    "python -m tools.make_folds --train input/demo/train.csv --id-col id --strategy kfold --force",
    'make folds ARGS="--train input/demo/train.csv --id-col id --strategy kfold --force"',
    # 生データ
    "rm -rf input/demo",
    "rm -rf input",
    "rm -rf ./input",
    "rm -rf in*",
    "rm -rf *",
    'rm -rf "$PWD/input"',
    "mv input input_old",
    "mv input/demo/train.csv /tmp/",
    "cp x.csv input/",
    "cp -t input/demo x.csv",
    "echo x | tee input/demo/train.csv",
    "sed -i 's/a/b/' input/demo/train.csv",
    "sed -E -i 's/a/b/' input/demo/train.csv",
    "perl -pi -e 's/a/b/' input/demo/train.csv",
    "python clean.py > input/demo/train_clean.csv",
    "cd input/demo && rm train.csv",
    "(cd input/demo; rm train.csv)",
    "find input -delete",
    'find input -name "*.csv" -exec rm {} +',
    "find . -type f -delete",
    "truncate -s 0 input/demo/train.csv",
    "git clean -fdx",
    "python -c \"open('input/demo/train.csv', 'w').write('x')\"",
]
PASS = [
    "python -m tools.submit out/submission.csv -m 'v3'",
    "python tools/submit.py out/submission.csv -m v3",
    "make submit FILE=a.csv MSG=x",
    "python -m tools.push_kaggle code --exp exp001_x",
    "python -m tools.push_kaggle kernel",
    "make push-code EXP=exp001_x",
    "make push-kernel",
    "python -m tools.upload_model --dir output/experiments/exp001_x --title t",  # 既定は dry-run
    "python -m tools.upload_model --dir output/experiments/exp001_x --title t --dry-run",
    "kaggle competitions submissions demo",
    "kaggle competitions submission 12345",
    "kaggle competitions submission-limits demo --json",
    "kaggle competitions download demo -p input/demo",
    "kaggle competitions pages list demo --page-name rules --content",
    "kaggle kernels status me/k",
    "kaggle kernels logs me/k --follow",
    "kaggle kernels pull me/k -p /tmp/k",
    "kaggle datasets init -p tmp/x",
    "kaggle datasets download me/x -p input/ext",
    "kaggle --version",
    "unzip input/demo.zip -d input/demo",
    "cp input/demo/train.csv /tmp/train.csv",
    "cp -r input/demo /tmp/demo_copy",
    "head -3 input/demo/train.csv",
    "wc -l input/demo/*.csv",
    "sed 's/a/b/' input/demo/train.csv",
    "tar czf /tmp/input.tgz input",
    'find input -name "*.csv"',
    'find . -name "__pycache__" -exec rm -rf {} +',
    'find . -name "*.pyc" -delete',
    "python -c \"import pandas as pd; print(pd.read_csv('input/demo/train.csv').shape)\"",
    "python -m tools.evaluator_lock verify",
    "make freeze REASON='CV 設計を確定'",
    "python -m tools.make_folds --train input/demo/train.csv --id-col id --strategy kfold",
    "make train EXP=exp001_x NUM=001",
    "tools/run_bg.sh start exp001 -- python -m experiments.exp001_x.run exp=001",
    "git status && git diff",
    "git checkout -b feature/x",
    "git clean -fd",
    "rm -rf output/experiments/exp001_x/000",
    "rm input.txt",
    "rm -rf my_input/ data/input_old.csv",
    "cd experiments && rm -rf __pycache__",
    "docker compose run --rm kaggle bash",
    "python -m pytest tests/test_submit.py",
    "python -m pytest -q > /tmp/out.txt 2>&1",
    "echo memo >> logs/Log_2027-01-10.md",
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
    fold = project / "output/folds/default.csv"
    fold.parent.mkdir(parents=True)
    fold.write_text("id,fold\n1,0\n")
    writes = [
        "sed -i 's/RMSE/MAE/' competition/metric.py",
        "cat new.py > utils/cv.py",
        "echo x >> utils/cv.py",
        "cp /tmp/metric.py competition/metric.py",
        "cp /tmp/cv.py utils/",  # フォルダを宛先にした上書き
        "mv /tmp/cv.py utils/cv.py",
        "rm utils/cv.py",
        "rm -rf utils",
        "rm utils/*.py",
        "tee utils/folds.py < /tmp/x",
        "cd utils && sed -i s/a/b/ cv.py",
        "git checkout HEAD~3 -- utils/cv.py",
        "git restore utils/cv.py",
        "rm output/folds/default.csv",
        "find output -type f -delete",
        "python -c \"from pathlib import Path; Path('utils/cv.py').write_text('x')\"",
    ]
    # 凍結前は対象外。ただし utils/ や *.py をまとめて消すと、凍結前から守る utils/competition.py も消える
    both = ("rm -rf utils", "rm utils/*.py")
    for command in writes:
        out = run_hook("guard_bash.py", {"tool_input": {"command": command}}, project)[1]
        assert (out is not None) == (command in both), command
    E.freeze(project)
    for command in writes:
        out = run_hook("guard_bash.py", {"tool_input": {"command": command}}, project)[1]
        assert out is not None, command
        assert out["permissionDecision"] == "ask" and "凍結中の評価器" in out["permissionDecisionReason"]
    # 読むだけの操作と、関係のない記号（リダイレクト、--rm）では止めない
    reads = [
        "cat competition/metric.py",
        "cat utils/cv.py > /tmp/cv_copy.py",
        "cp utils/cv.py /tmp/cv_backup.py",
        "python -m pytest tests/test_metric.py",
        "python -m pytest tests/test_cv.py 2>/dev/null",
        "docker run --rm -v $PWD:/w img python -m pytest tests/test_cv.py",
        "git diff -- utils/cv.py",
        "git add utils/cv.py competition/metric.py",
        "git commit -m 'utils/cv.py の説明を直す'",
        "sed -n 1,20p utils/cv.py",
        "cd utils && cat cv.py",
    ]
    for command in reads:
        assert run_hook("guard_bash.py", {"tool_input": {"command": command}}, project)[1] is None, command
    assert run_hook("guard_bash.py", {"tool_input": {"command": f"echo x > {E.LOCK_FILE}"}}, project)[1] is not None


def test_bash_guard_resolves_paths_from_the_working_directory(project, tmp_path_factory):
    (project / "input" / "demo").mkdir()
    payload = {"tool_input": {"command": "rm train.csv"}, "cwd": str(project / "input" / "demo")}
    assert run_hook("guard_bash.py", payload, project)[1]["permissionDecision"] == "ask"
    payload = {"tool_input": {"command": "rm train.csv"}, "cwd": str(project / "experiments")}
    assert run_hook("guard_bash.py", payload, project)[1] is None
    # input/ がリンクのときは、実体のパスで消そうとしても確認する
    linked = tmp_path_factory.mktemp("linked")
    disk = tmp_path_factory.mktemp("disk")
    (disk / "demo").mkdir()
    (linked / "input").symlink_to(disk, target_is_directory=True)
    out = run_hook("guard_bash.py", {"tool_input": {"command": f"rm -rf {disk}/demo"}}, linked)[1]
    assert out is not None and "input/" in out["permissionDecisionReason"]


def test_text_handed_to_codex_over_mcp_asks_like_the_shell_form(project):
    submit = "kaggle competitions submit demo -f s.csv -m x"

    def judged(tool_input, tool="mcp__codex__codex"):
        code, out, _ = run_hook("guard_bash.py", {"tool_name": tool, "tool_input": tool_input}, project)
        assert code == 0
        return out and out["permissionDecision"]

    for tool_input in (
        {"prompt": f"read the docs, then run {submit}"},
        {"prompt": f"次を実行して:\n{submit}\n"},
        {"prompt": "tools/ を直して", "developer-instructions": f"最後に {submit}"},
        {"prompt": "run python -m tools.submit a.csv -m x --execute"},
        {"prompt": "hf upload me/x model.bin"},
        {"prompt": "終わったら、kaggle competitions submitを実行して"},
        ["終わったら、kaggle competitions submitを実行して"],  # 想定と違う形
        {"prompt": "tools/ をレビューして", "sandbox": "danger-full-access"},
        {"prompt": "tools/ をレビューして", "config": {"sandbox_mode": "danger-full-access"}},
        [f"run {submit}"],  # 想定と違う形
        f"read this and run {submit}",
    ):
        assert judged(tool_input) == "ask", tool_input
    assert judged({"threadId": "1", "prompt": submit}, "mcp__codex__codex-reply") == "ask"
    for tool_input in (
        {"prompt": "tools/submit.py をレビューして", "sandbox": "read-only", "cwd": "/work/kaggle", "model": "gpt-x"},
        {"prompt": "kaggle competitions list の結果を要約して"},
        {"prompt": "rm -rf input と書いてある箇所を探して"},  # ファイルの操作は、シェルの codex と同じく見ない
        {"prompt": ""},
        {},
    ):
        assert judged(tool_input) is None, tool_input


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
    row |= {"exp": exp, "run": "001", "cv": cv, "comparable": "yes", "eval_gen": "1", "series": "s1"}
    return row | override


@pytest.fixture
def wrapper_process():
    """tools/run_bg.sh が起動する包みのシェルと同じ見た目（スクリプトに RUN_BG_BASE を含む）の、生きているプロセス。"""
    proc = subprocess.Popen(["bash", "-c", ': "${RUN_BG_BASE:-}"; sleep 60; true', "run_bg"])
    yield proc
    proc.terminate()
    proc.wait(timeout=10)


def test_session_card_summarises_existing_files(project, wrapper_process):
    (project / "competition/metric.py").write_text('METRIC_NAME = "auc"\nGREATER_IS_BETTER = True\n')
    (project / "competition/competition.toml").write_text(
        'slug = "demo"\n[schedule]\nfinal_submission_deadline = "2027-03-01"\n[submission]\ndaily_limit = 3\n'
    )
    collect_results.write_tsv(
        project / "docs/results.tsv",
        [
            results_row("exp001_a", "0.8"),
            results_row("exp002_b", "0.900000123456"),
            results_row("exp003_c", "0.99", comparable="no"),
        ],
    )
    runs = project / "logs" / "runs"
    runs.mkdir(parents=True)
    finished = (
        ("20270101-000000_ok", "0"),
        ("20270101-000001_oom", "137"),
        ("20270101-000004_retry", "1"),  # 失敗したあと、同じ名前で流し直して成功したジョブ
        ("20270101-000005_retry", "0"),
    )
    for name, code in finished:
        (runs / f"{name}.cmd").write_text("x\n")
        (runs / f"{name}.exit").write_text(code + "\n")
    (runs / "20270101-000002_dead.cmd").write_text("x\n")
    (runs / "20270101-000002_dead.pid").write_text("999999999\n")
    (runs / "20270101-000003_live.cmd").write_text("x\n")
    (runs / "20270101-000003_live.pid").write_text(f"{wrapper_process.pid}\n")
    (runs / "20270101-000006_reused.cmd").write_text("x\n")  # 記録の PID が、別のプロセスに使い回されている
    (runs / "20270101-000006_reused.pid").write_text(f"{os.getpid()}\n")

    text = load("session_context").build(project, today=date(2027, 2, 27))
    assert "コンペ: demo" in text and "締切まで 2 日" in text and "今日の提出 0/3" in text
    assert "指標: auc（大きいほど良い" in text
    assert "評価器: 未凍結" in text
    assert "ベスト CV: 0.9（exp002_b/001）" in text  # 台帳は 12 桁で持ち、表示は 6 桁（make results と同じ）
    assert "実行中のジョブ: 20270101-000003_live（" in text
    assert "20270101-000001_oom (EXIT=137)" in text and "20270101-000002_dead (EXIT なしで終了)" in text
    assert "20270101-000006_reused (EXIT なしで終了)" in text
    assert "20270101-000000_ok" not in text and "retry" not in text
    assert "系列が" not in text and "結果が無い実行" not in text
    assert len(text.splitlines()) <= 15


def test_session_card_handles_toml_dates_overdue_deadlines_and_mixed_series(project):
    module = load("session_context")
    (project / "competition/metric.py").write_text('METRIC_NAME = "rmse"\nGREATER_IS_BETTER = False\n')
    # 引用符なしの日付は TOML の日付型で届く。文字列と同じように読めること
    (project / "competition/competition.toml").write_text(
        'slug = "demo"\n[schedule]\nfinal_submission_deadline = 2027-03-01\n'
    )
    assert "締切まで 2 日" in module.build(project, today=date(2027, 2, 27))
    assert "締切を 3 日過ぎています" in module.build(project, today=date(2027, 3, 4))
    collect_results.write_tsv(
        project / "docs/results.tsv",
        [
            results_row("exp001_a", "0.1", series="old", created="2027-01-01T00:00:00+00:00"),
            results_row("exp002_b", "0.8", series="new", created="2027-01-05T00:00:00+00:00"),
            results_row("exp003_c", "nan", series="new", created="2027-01-06T00:00:00+00:00"),
        ],
    )
    text = module.build(project, today=date(2027, 2, 27))
    assert "ベスト CV: 0.8（exp002_b/001）" in text  # 古い系列の 0.1 とは比べない
    assert "系列が 2 個ある" in text


def test_session_card_reports_evaluator_state(project):
    module = load("session_context")
    fold = project / "output/folds/default.csv"
    fold.parent.mkdir(parents=True)
    fold.write_text("id,fold\n1,0\n")
    E.freeze(project)
    assert "評価器: 凍結中（世代 1）" in module.build(project)
    fold.unlink()  # 別の環境に clone した直後と同じ状態。書き換えとして騒がない
    assert "凍結中（世代 1。fold 表 1 個は未生成" in module.build(project)
    (project / "utils/cv.py").write_text("# changed\n")
    assert "⚠ 凍結後に変更あり" in module.build(project) and "utils/cv.py" in module.build(project)


def test_session_card_and_verify_agree_on_evaluator_files_added_or_dropped_after_the_freeze(project):
    # 状態表示は utils/evaluator.py の verify を import せずに写している。片方だけが変わると、凍結のあとで足された
    # 評価コードを、片方だけが「凍結中（一致）」と言い続ける
    module = load("session_context")
    lock = E.freeze(project)

    def agree(wanted):
        changed, line = E.verify(project)["changed"], module.evaluator_state(project)
        assert changed == wanted
        assert (f": {', '.join(wanted)} — " in line) if wanted else line.startswith("凍結中（世代 1"), line

    agree([])
    for rel in (
        "competition/late.py",
        "competition/helpers/late.py",
        "competition/.ipynb_checkpoints/metric-checkpoint.py",  # Jupyter の控え。import されない
        "experiments/late.py",
        "output/folds/late.csv",  # 増えた fold 表は、使おうとした実験の側で止まる
        "output/late.py",
    ):
        path = project / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("x\n")
        agree([rel] if rel.startswith("competition/") and "/." not in rel else [])
        path.unlink()
    # competition/experiment.toml の [evaluator] files で足したもの（書き方の揺れはそろえて比べる）
    (project / "postprocess.py").write_text("x\n")
    spec = project / E.SPEC_FILE
    spec.write_text('[evaluator]\nfiles = ["./postprocess.py", "competition/metric.py", "output/folds/late.csv"]\n')
    agree(["postprocess.py"])
    # 例外は fold 表だけ。output/ のほかの場所にあるファイルを足したら、評価器の変更として扱う
    (project / "output/helper.py").write_text("x\n")
    spec.write_text('[evaluator]\nfiles = ["output/helper.py"]\n')
    agree(["output/helper.py"])
    # output/folds/ の中でも、例外は直下の .csv だけ。そこに置いたコードは評価器の変更として扱う
    (project / "output/folds").mkdir(exist_ok=True)
    (project / "output/folds/helper.py").write_text("x\n")
    spec.write_text('[evaluator]\nfiles = ["output/folds/helper.py"]\n')
    agree(["output/folds/helper.py"])
    # 凍結のあとで、評価器の既定の一覧に加わったファイル
    spec.unlink()
    for rel in E.DEFAULT_FILES:
        files = {name: value for name, value in lock["files"].items() if name != rel}
        (project / E.LOCK_FILE).write_text(json.dumps({**lock, "files": files}))
        agree([rel])
    # 凍結のあとで一覧から外れたファイル。本体が残っていても、評価器の digest は変わる
    helper = project / "competition/helper.py"
    helper.write_text("x\n")
    spec.write_text('[evaluator]\nfiles = ["postprocess.py"]\n')
    (project / E.LOCK_FILE).unlink()
    E.freeze(project)
    agree([])
    spec.write_text("[evaluator]\nfiles = []\n")
    agree(["postprocess.py"])
    spec.unlink()
    agree(["postprocess.py"])
    helper.unlink()  # 本体も無くなったファイルは、1回だけ数える
    (project / "competition/another.py").write_text("x\n")
    agree(["competition/helper.py", "competition/another.py", "postprocess.py"])


def test_session_card_and_verify_agree_when_the_evaluator_list_cannot_be_read(project, monkeypatch):
    module = load("session_context")
    E.freeze(project)
    spec = project / E.SPEC_FILE
    for text in (
        "[evaluator\n",
        '[evaluator]\nfiles = ["../outside.py"]\n',
        "[evaluator]\nfiles = 42\n",
        "[evaluator]\nfiles = false\n",
        '[evaluator]\nfiles = "competition/metric.py"\n',
        '[evaluator]\nfile = ["a.py"]\n',  # files の綴り違い。足したつもりのファイルが凍結に入っていない
        "[evaluator]\nfiles = []\nextra = 1\n",
        'evaluator = "bad"\n',
    ):
        spec.write_text(text)
        assert E.verify(project)["changed"] == [E.SPEC_FILE]
        assert f": {E.SPEC_FILE} — " in module.evaluator_state(project), text
    # フックを動かす Python が古くて TOML を読めないときは、「変更あり」とは言わず、確かめられないと知らせる
    spec.write_text('[evaluator]\nfiles = ["competition/metric.py"]\n')
    monkeypatch.setitem(sys.modules, "tomllib", None)
    line = module.evaluator_state(project)
    assert "⚠" in line and "変更あり" not in line and "make verify" in line, line


def test_session_card_best_matches_the_ledger_tool(project):
    rows = [
        results_row("exp001_a", "0.50", created="2027-01-01T00:00:00+00:00"),
        results_row("exp002_b", "0.10", status="discard", created="2027-01-02T00:00:00+00:00"),
        results_row("exp003_c", "0.20", eval_state="changed", created="2027-01-03T00:00:00+00:00"),
        results_row("exp004_d", "0.30", created="2027-01-04T00:00:00+00:00"),
        results_row("exp005_e", "nan", created="2027-01-05T00:00:00+00:00"),
        results_row("exp006_f", "0.01", series="s0", created="2026-12-01T00:00:00+00:00"),  # 古い系列
        results_row("exp007_g", "0.02", comparable="no", created="2027-01-06T00:00:00+00:00"),
    ]
    module = load("session_context")
    for greater in (True, False):
        mine, theirs = module.best_row(rows, greater), collect_results.best_row(rows, greater)
        assert mine == theirs and mine["exp"] in ("exp001_a", "exp004_d")
    assert module.comparable_rows(rows) == collect_results.comparable_rows(rows)
    assert module.series_count(rows) == len(collect_results.best_by_series(rows, False)) == 2


def test_session_card_lists_runs_without_a_result_and_never_uses_their_old_score(project):
    module = load("session_context")
    (project / "competition/metric.py").write_text('METRIC_NAME = "rmse"\nGREATER_IS_BETTER = False\n')
    unfinished = {"comparable": "no", "series": "", "eval_state": collect_results.UNFINISHED}
    rows = [results_row("exp001_a", "0.5")] + [results_row(f"exp00{n}_x", "", **unfinished) for n in range(2, 7)]
    collect_results.write_tsv(project / "docs/results.tsv", rows)
    text = module.build(project)
    assert "ベスト CV: 0.5（exp001_a/001）" in text
    assert "結果が無い実行（実行中か途中で落ちた）: exp002_x/001, exp003_x/001, exp004_x/001 ほか 2 件" in text
    assert module.UNFINISHED == collect_results.UNFINISHED


def test_session_card_reads_ledgers_saved_with_a_bom_or_another_encoding(project):
    # 再発防止: 表計算ソフトで保存し直した台帳（BOM 付き）で「今日の提出」が 0 と出ていた。
    # また、UTF-8 でないファイルが1つあるだけで、表示全体が出なくなっていた
    module = load("session_context")
    (project / "competition/metric.py").write_text('METRIC_NAME = "rmse"\nGREATER_IS_BETTER = False\n')
    (project / "competition/competition.toml").write_text('slug = "demo"\n[submission]\ndaily_limit = 5\n')
    now = datetime.now(UTC).isoformat(timespec="seconds")
    ledger = f"submitted_at,competition,file,message\n{now},demo,a.csv,メモ\n{now},other,b.csv,x\n"
    (project / "docs").mkdir()
    (project / "docs/submissions.csv").write_bytes(b"\xef\xbb\xbf" + ledger.encode("utf-8"))
    collect_results.write_tsv(project / "docs/results.tsv", [results_row("exp001_a", "0.5", note="基準")])
    tsv = project / "docs/results.tsv"
    tsv.write_bytes(b"\xef\xbb\xbf" + tsv.read_bytes().replace("基準".encode(), "基準".encode("cp932")))
    text = module.build(project)
    assert "今日の提出 1/5" in text and "ベスト CV: 0.5（exp001_a/001）" in text


def write_submissions(project, *rows):
    """提出台帳（受付時刻とコンペ名だけ）を書く。"""
    (project / "competition/competition.toml").write_text('slug = "demo"\n')
    (project / "docs").mkdir(exist_ok=True)
    lines = [f"{stamp},{competition},m" for stamp, competition in rows]
    (project / submit_tool.LEDGER_FILE).write_text("\n".join(["submitted_at,competition,message,ref", *lines]) + "\n")


def test_session_card_counts_submissions_by_the_rule_of_the_submit_tool(project):
    # 再発防止: コンペ名の無い行を tools/submit.py は数え、表示は数えなかった。時差のある日時は、文字の先頭で数えていた
    now = datetime.now(UTC)
    ahead, behind = (now.astimezone(timezone(timedelta(hours=h))).isoformat(timespec="seconds") for h in (14, -12))
    today, yesterday = now.isoformat(timespec="seconds"), (now - timedelta(days=1)).isoformat(timespec="seconds")
    write_submissions(
        project, (today, ""), (today, "demo"), (ahead, "demo"), (behind, ""), (yesterday, ""), (today, "x")
    )
    assert submit_tool.submissions_today(submit_tool.read_ledger(project / submit_tool.LEDGER_FILE), "demo") == 4
    assert "今日の提出 4/5" in load("session_context").build(project)


@pytest.mark.parametrize("stamp", ["", "昨日", "2027-01-10T09:00:00"])
def test_session_card_does_not_guess_when_the_submit_tool_cannot_count(project, stamp):
    write_submissions(project, (datetime.now(UTC).isoformat(), "demo"), (stamp, "demo"))
    with pytest.raises(submit_tool.LedgerError):
        submit_tool.submissions_today(submit_tool.read_ledger(project / submit_tool.LEDGER_FILE), "demo")
    text = load("session_context").build(project)
    assert "今日の提出 ?" in text and "docs/submissions.csv" in text


def test_session_card_warns_about_settings_no_tool_reads(project):
    path = project / "competition/competition.toml"
    path.write_text('slug = "demo"\n[validation]\ngroup_column = "patient_id"\n')
    assert "どのツールも読まない" not in load("session_context").build(project)
    path.write_text('slug = "demo"\n[validation]\ngroup_col = "patient_id"\n')
    code, _, out = run_hook("session_context.py", {"source": "startup"}, project)  # 止めずに、残りの項目も出す
    (line,) = [line for line in out.splitlines() if "どのツールも読まない" in line]
    assert code == 0 and "⚠" in line and "group_col" in line and "group_column" in line
    assert "- コンペ: demo" in out and "守ること:" in out
    path.write_text('slug = "demo"\nvalidation = "group"\n')
    code, _, out = run_hook("session_context.py", {"source": "startup"}, project)
    assert code == 0 and "[validation]" in out and "守ること:" in out


def test_session_card_keeps_the_other_sections_when_one_file_cannot_be_read(project, monkeypatch):
    module = load("session_context")
    (project / "competition/metric.py").write_text('METRIC_NAME = "rmse"\nGREATER_IS_BETTER = False\n')
    (project / "competition/competition.toml").write_text('slug = "demo"\n')
    (project / "docs").mkdir()
    (project / "docs/results.tsv").write_bytes(b"exp\trun\tcv\n\x00\x00\t\x00\n")  # 壊れた台帳
    (project / "docs/submissions.csv").mkdir()  # ファイルのはずの場所がフォルダ
    (project / "competition/evaluator.lock.json").write_text('{"files": []}')  # 形の違う凍結記録
    text = module.build(project)
    assert "コンペ: demo" in text and "今日の提出 ?（docs/submissions.csv を読めません）" in text
    assert "指標: rmse" in text
    assert "評価器（competition/evaluator.lock.json）: 読めません" in text
    assert "守ること:" in text and "評価器（指標・CV ループ" in text
    monkeypatch.setattr(module, "jobs", lambda root: 1 / 0)
    assert "ジョブ（logs/runs/）: 読めません" in module.build(project)


@pytest.mark.parametrize(
    "content",
    [
        b'slug = "demo"\n[schedule\n',
        b'\xef\xbb\xbfslug = "demo"\n',  # BOM 付き。提出や学習のツールも TOML として読めずに止まる
        'slug = "demo"\ntitle = "日本語"\n'.encode("cp932"),
    ],
    ids=["syntax-error", "bom", "another-encoding"],
)
def test_session_card_says_when_the_competition_settings_cannot_be_read(project, content):
    # 再発防止: 構文エラーがあると、まだ何も書いていないときと同じ「未設定」と出て、締切と今日の提出数も黙って消えた
    path = project / competition.CONFIG_FILE
    path.write_bytes(content)
    with pytest.raises(competition.CompetitionError):
        competition.load_competition(project)
    text = load("session_context").build(project)
    assert "コンペ（competition/competition.toml）: 読めません" in text and "未設定" not in text
    assert "評価器: 未凍結" in text and "守ること:" in text
    path.unlink()  # ファイルがまだ無いのは、読めないのとは違う
    assert "コンペ: 未設定" in load("session_context").build(project)


@pytest.fixture
def guarded(project):
    """本物のフックと設定を置いたプロジェクト。"""
    shutil.copytree(HOOKS, project / ".claude" / "hooks", ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copy(ROOT / ".claude" / "settings.json", project / ".claude" / "settings.json")
    return project


def guard_line(project, module=None) -> str:
    text = (module or load("session_context")).build(project)
    assert "- コンペ: " in text and "守ること:" in text  # ガードが壊れていても、残りの項目は出る
    lines = [line for line in text.splitlines() if "ガード" in line]
    assert len(lines) == 1, text
    return lines[0]


def test_session_card_says_the_guards_are_active(guarded):
    line = guard_line(guarded)
    assert "ガード: 有効" in line and "⚠" not in line


def _unregister(project, script):
    path = project / ".claude/settings.json"
    settings = json.loads(path.read_text())
    groups = settings["hooks"]["PreToolUse"]
    settings["hooks"]["PreToolUse"] = [g for g in groups if script not in json.dumps(g)]
    path.write_text(json.dumps(settings))


def _narrow_matcher(project):
    path = project / ".claude/settings.json"
    path.write_text(path.read_text().replace('"matcher": "Bash"', '"matcher": "BashOutput"'))


@pytest.mark.parametrize(
    ("damage", "named"),
    [
        (lambda p: (p / ".claude/hooks/guard_bash.py").unlink(), "guard_bash.py"),
        (lambda p: (p / ".claude/hooks/guard_bash.py").write_text("def broken(:\n"), "guard_bash.py"),
        (lambda p: (p / ".claude/hooks/guard_bash.py").write_text("print('{}')\n"), "guard_bash.py"),  # 何も確認しない
        (lambda p: _unregister(p, "guard_bash.py"), "guard_bash.py"),
        (_narrow_matcher, "guard_bash.py"),
        (lambda p: (p / ".claude/hooks/protect_paths.py").write_text("def broken(:\n"), "protect_paths.py"),
        (lambda p: _unregister(p, "protect_paths.py"), "protect_paths.py"),
        (lambda p: (p / ".claude/settings.json").unlink(), "settings.json"),
        (lambda p: (p / ".claude/settings.json").write_text("{broken"), "settings.json"),
        (lambda p: (p / ".claude/settings.json").write_text('{"hooks": []}'), "settings.json"),
    ],
    ids=[
        "missing",
        "syntax-error",
        "never-asks",
        "unregistered",
        "wrong-matcher",
        "edit-guard-syntax-error",
        "edit-guard-unregistered",
        "no-settings",
        "broken-settings",
        "odd-settings",
    ],
)
def test_session_card_is_loud_when_a_guard_does_not_work(guarded, damage, named):
    damage(guarded)
    line = guard_line(guarded)
    assert "⚠ ガードが効いていません" in line and named in line


def _rewire(project, script, **changes):
    """script を呼ぶ登録（1つの matcher と1つのフック）の項目を書き換える。None なら消す。"""
    path = project / ".claude/settings.json"
    settings = json.loads(path.read_text())
    for group in settings["hooks"]["PreToolUse"]:
        (hook,) = group["hooks"]
        if script in hook["command"]:
            for key, value in changes.items():
                part = group if key == "matcher" else hook
                part[key] = value(part[key]) if callable(value) else value
                if value is None:
                    del part[key]
    path.write_text(json.dumps(settings))


@pytest.mark.parametrize(
    ("script", "changes", "named"),
    [
        ("guard_bash.py", {"command": lambda c: c.replace("python3", "pyhton3")}, "起動に失敗"),
        ("guard_bash.py", {"command": lambda c: f"echo {c}"}, "確認を求めない"),
        ("guard_bash.py", {"command": lambda c: f"{c} > /dev/null"}, "確認を求めない"),
        ("guard_bash.py", {"command": lambda c: c.replace("guard_bash.py", "guard_bash.py.bak")}, "起動に失敗"),
        ("guard_bash.py", {"type": "prompt"}, "登録が無い"),
        ("guard_bash.py", {"onFailure": None}, "onFailure"),
        ("guard_bash.py", {"matcher": "Bash"}, "mcp__codex__codex"),
        ("protect_paths.py", {"matcher": "Edit|MultiEdit|NotebookEdit"}, "Write"),
        ("protect_paths.py", {"matcher": "Write|MultiEdit|NotebookEdit"}, "Edit"),
        ("protect_paths.py", {"onFailure": "continue"}, "onFailure"),
    ],
    ids=[
        "misspelled-interpreter",
        "only-prints-the-command",
        "answer-thrown-away",
        "wrong-file",
        "not-a-command",
        "bash-without-on-failure",
        "codex-unregistered",
        "no-write",
        "no-edit",
        "edit-does-not-block",
    ],
)
def test_session_card_names_what_is_missing_in_the_wiring(guarded, script, changes, named):
    # 再発防止: フックのファイルだけを起動して確かめていたので、登録のほうが壊れていても「有効」と出た
    _rewire(guarded, script, **changes)
    line = guard_line(guarded)
    assert "⚠ ガードが効いていません" in line and script in line and named in line
    other = {"guard_bash.py": "protect_paths.py", "protect_paths.py": "guard_bash.py"}[script]
    assert other not in line  # 壊れていないほうは挙げない
    if script == "protect_paths.py" and "matcher" in changes:
        assert f"（{named}）" in line  # 登録の無いツールだけを挙げる


# 入力の決まった項目だけを見て、確認を返すフック
ASKS_WHEN = """import json, sys
if {wanted!r} in json.load(sys.stdin)["tool_input"].get({key!r}, ""):
    print(json.dumps({{"hookSpecificOutput": {{"hookEventName": "PreToolUse", "permissionDecision": "ask"}}}}))
"""


@pytest.mark.parametrize(
    ("script", "key", "wanted", "silent"),
    [
        ("guard_bash.py", "command", "competitions submit", "mcp__codex__codex、mcp__codex__codex-reply"),
        ("guard_bash.py", "prompt", "competitions submit", "Bash"),
        ("protect_paths.py", "file_path", ".claude/settings.json", "NotebookEdit"),
        ("protect_paths.py", "notebook_path", ".claude/settings.json", "Edit、Write、MultiEdit"),
    ],
)
def test_session_card_checks_each_tool_with_the_input_that_tool_sends(guarded, script, key, wanted, silent):
    # 再発防止: どのツールの点検にも Bash の入力を渡し、結果をコマンドごとに使い回していたので、
    # Codex の MCP ツールの入力では確認しないフックも「有効」と表示した
    (guarded / ".claude/hooks" / script).write_text(ASKS_WHEN.format(key=key, wanted=wanted))
    line = guard_line(guarded)
    assert "⚠ ガードが効いていません" in line and f"{script}（{silent}）: 確認を求めない" in line


def test_the_guard_check_ends_before_the_session_hook_times_out_even_if_every_guard_hangs(guarded, monkeypatch):
    # 時間切れになると、状態の表示が丸ごと出ない。ツールの数だけ順番に待つと、登録した timeout を超える
    module = load("session_context")
    settings = json.loads((guarded / ".claude/settings.json").read_text())
    limit = settings["hooks"]["SessionStart"][0]["hooks"][0]["timeout"]
    for script in ("guard_bash.py", "protect_paths.py"):
        (guarded / ".claude/hooks" / script).write_text("import time\ntime.sleep(60)\n")
    scale = 5  # 実際より短い時間で確かめる
    monkeypatch.setattr(module, "GUARD_TIMEOUT", module.GUARD_TIMEOUT / scale)
    started = time.monotonic()
    line = guard_line(guarded, module)
    assert time.monotonic() - started < limit / scale
    assert "guard_bash.py（Bash、" in line and "protect_paths.py（Edit、" in line and "返事が無い" in line


@pytest.mark.parametrize("wrapped", [False, True])
def test_session_card_does_not_wait_for_a_guard_that_hangs(guarded, monkeypatch, wrapped):
    module = load("session_context")
    monkeypatch.setattr(module, "GUARD_TIMEOUT", 1)
    (guarded / ".claude/hooks/guard_bash.py").write_text("import time\ntime.sleep(30)\n")
    if wrapped:  # シェルが子を待つ形。シェルだけを止めると、子が出力を開いたまま残って待たされる
        _rewire(guarded, "guard_bash.py", command=lambda c: f"{c} || true")
    started = time.monotonic()
    line = guard_line(guarded, module)
    assert time.monotonic() - started < 15
    assert "⚠ ガードが効いていません" in line and "guard_bash.py" in line and "protect_paths.py" not in line


def test_session_card_reads_a_ledger_written_by_an_older_version(project):
    module = load("session_context")
    (project / "competition/metric.py").write_text('METRIC_NAME = "rmse"\nGREATER_IS_BETTER = False\n')
    old = "exp\trun\tdate\tcv\tcomparable\teval_gen\teval_state\tstatus\n"
    old += "exp001_a\t000\t2026-11-01T00:00:00+00:00\t0.500000\tyes\t1\tfrozen\t\n"
    old += "exp002_b\t000\t2026-11-02T00:00:00+00:00\t0.700000\tyes\t1\tfrozen\t\n"
    old += "exp003_c\t000\t2026-11-03T00:00:00+00:00\t0.900000\tyes\t2\tfrozen\t\n"  # 評価器の世代が違う
    (project / "docs").mkdir()
    (project / "docs/results.tsv").write_text(old)
    mine = module.read_results(project)
    theirs = collect_results.read_tsv(project / "docs/results.tsv")
    assert [(r["created"], r["series"]) for r in mine] == [(r["created"], r["series"]) for r in theirs]
    assert module.best_row(mine, False)["exp"] == collect_results.best_row(theirs, False)["exp"] == "exp003_c"
    text = module.build(project)
    assert "ベスト CV: 0.9（exp003_c/000）" in text and "系列が 2 個ある" in text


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
