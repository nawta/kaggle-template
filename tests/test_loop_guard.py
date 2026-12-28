"""自律ループの上限（tools/loop_guard.py）と、ループ中の送信を断る仕組み（tools/_kaggle.py）のテスト。"""

import os
import subprocess
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace

import pytest
from click.testing import CliRunner

from tools import _kaggle as K
from tools import collect_results, loop_guard, push_kaggle, submit, upload_model
from utils import competition as C
from utils import evaluator as E
from utils.artifacts import start_run

ROOT = Path(__file__).resolve().parent.parent
BUDGET = "[budget]\ngpu_hours = 0\nmax_trials = {trials}\nwall_minutes = {minutes}\n"


@pytest.fixture
def project(tmp_path, monkeypatch):
    """評価器を凍結し、予算（3 試行・60 分）を書いたプロジェクト。"""
    for rel in E.DEFAULT_FILES:
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / rel).write_text(f"# {rel}\n")
    monkeypatch.setattr(C, "project_root", lambda: tmp_path)
    monkeypatch.setattr(E, "project_root", lambda: tmp_path)
    set_budget(tmp_path, BUDGET.format(trials=3, minutes=60))
    E.freeze(tmp_path)
    return tmp_path


@pytest.fixture
def clock(monkeypatch):
    """進められる時計。clock.advance(分) で時間を進める。"""
    state = SimpleNamespace(now=datetime(2027, 1, 10, 9, 0, tzinfo=UTC))
    monkeypatch.setattr(loop_guard, "now", lambda: state.now)
    return SimpleNamespace(advance=lambda minutes: setattr(state, "now", state.now + timedelta(minutes=minutes)))


def set_budget(root, text):
    (root / "competition/experiment.toml").write_text(text, encoding="utf-8")


def loop(command):
    return CliRunner().invoke(loop_guard.cli, [command])


def run_trial(root, name):
    """学習を始めて、結果を書く前に落ちた試行（実際の実行と同じ印を置く）。"""
    start_run(root / "output/experiments" / name, name)


def update_ledger(*args):
    result = CliRunner().invoke(collect_results.main, list(args))
    assert result.exit_code == 0, result.output


# ---- 始める -------------------------------------------------------------------


def test_loop_does_not_start_unless_the_evaluator_is_frozen_and_unchanged(project):
    (project / "competition/metric.py").write_text("# 緩めた指標\n")
    changed = loop("start")
    assert changed.exit_code != 0 and "competition/metric.py" in changed.output
    (project / E.LOCK_FILE).unlink()
    unfrozen = loop("start")
    assert unfrozen.exit_code != 0 and "make freeze" in unfrozen.output
    assert "動いていません" in loop("status").output
    E.freeze(project)
    assert loop("start").exit_code == 0


@pytest.mark.parametrize(
    ("text", "names"),
    [
        (None, "experiment.template.toml"),
        ("question = 'x'\n", "max_trials"),
        ("budget = 3\n", "max_trials"),
        ("[budget\n", "experiment.toml"),
        ("[budget]\nmax_trials = 3\n", "wall_minutes"),
        ("[budget]\nwall_minutes = 60\n", "max_trials"),
        (BUDGET.format(trials=0, minutes=60), "max_trials"),
        (BUDGET.format(trials=-1, minutes=60), "max_trials"),
        (BUDGET.format(trials=2.5, minutes=60), "max_trials"),
        (BUDGET.format(trials="true", minutes=60), "max_trials"),
        (BUDGET.format(trials='"20"', minutes=60), "max_trials"),
        (BUDGET.format(trials=3, minutes=0), "wall_minutes"),
        (BUDGET.format(trials=3, minutes=-5), "wall_minutes"),
        # TOML では inf と nan も数値。どちらも「上限なし」になってしまう
        (BUDGET.format(trials=3, minutes="inf"), "wall_minutes"),
        (BUDGET.format(trials=3, minutes="nan"), "wall_minutes"),
    ],
)
def test_loop_does_not_start_without_a_positive_finite_budget(project, text, names):
    if text is None:
        (project / "competition/experiment.toml").unlink()
    else:
        set_budget(project, text)
    result = loop("start")
    assert result.exit_code == 1 and names in result.output, result.output
    assert "動いていません" in loop("status").output


def test_the_template_budget_is_accepted_as_it_is(project):
    set_budget(project, (ROOT / "competition/experiment.template.toml").read_text(encoding="utf-8"))
    assert loop("start").exit_code == 0
    assert "0/20" in loop("status").output and "0/120 分" in loop("status").output


def test_starting_twice_is_an_error_and_keeps_the_running_loop(project, clock):
    assert loop("start").exit_code == 0
    clock.advance(45)
    again = loop("start")
    assert again.exit_code != 0 and "make loop-stop" in again.output
    assert "45/60 分" in loop("status").output  # 時間が最初から数え直しになっていない


def test_a_state_left_by_a_dead_session_shows_its_age(project, clock):
    loop("start")
    clock.advance(3 * 24 * 60)
    status = loop("status")
    assert status.exit_code == 0 and "2027-01-10 09:00 UTC" in status.output and "4320/60 分" in status.output
    assert loop("start").exit_code != 0
    assert loop("stop").exit_code == 0 and loop("start").exit_code == 0
    assert "0/60 分" in loop("status").output


# ---- 次の試行を始めてよいか ---------------------------------------------------------


def test_check_is_silent_and_passes_when_no_loop_is_active(project):
    result = loop("check")
    assert result.exit_code == 0 and result.output == ""


def test_check_refuses_once_the_trials_are_used_up_and_counts_crashed_ones(project):
    run_trial(project, "exp000_old/001")  # ループの前からある実行は数えない
    assert loop("start").exit_code == 0
    assert loop("check").exit_code == 0

    run_trial(project, "expA01_x/001")  # 落ちた試行。`make results` を流していなくても数える
    assert loop("check").exit_code == 0 and "1/3" in loop("check").output
    update_ledger()  # 台帳に載っても、二重には数えない
    assert "1/3" in loop("check").output
    # 印を置く前に落ちた試行は、台帳に付けた crash の行で数える
    update_ledger("--mark", "expA01_x/002", "--status", "crash", "--note", "import で落ちた")
    assert loop("check").exit_code == 0 and "2/3" in loop("check").output

    run_trial(project, "expA02_y/001")
    hit = loop("check")
    assert hit.exit_code == 1 and "max_trials" in hit.output and "3/3" in hit.output
    assert "wall_minutes" not in hit.output and "評価器" not in hit.output  # どの上限に当たったかが分かる


def test_debug_runs_are_not_trials(project):
    # /kaggle-experiment は、1試行ごとに make debug（1 fold の動作確認）を先に流す。
    # 数えると、20 試行の予算で 10 試行しか回せない
    loop("start")
    run_trial(project, "expA01_x/001_debug")
    run_trial(project, "expA01_x/001_seed=1_debug")
    assert "0/3" in loop("check").output
    run_trial(project, "expA01_x/001_seed=1")
    assert "1/3" in loop("check").output


def test_check_refuses_once_the_time_is_up(project, clock):
    loop("start")
    clock.advance(59)
    assert loop("check").exit_code == 0
    clock.advance(1)
    hit = loop("check")
    assert hit.exit_code == 1 and "wall_minutes" in hit.output and "max_trials" not in hit.output


def test_check_refuses_when_the_evaluator_is_not_the_one_the_loop_started_with(project):
    loop("start")
    (project / "utils/cv.py").write_text("# 緩めた CV\n")
    changed = loop("check")
    assert changed.exit_code == 1 and "評価器" in changed.output and "max_trials" not in changed.output
    # 再凍結すると `make verify` は一致に戻るが、ループを始めたときの評価器ではない
    E.freeze(project, refreeze=True, reason="ループの中で直した")
    assert E.verify(project)["status"] == "frozen"
    assert loop("check").exit_code == 1
    (project / E.LOCK_FILE).unlink()
    assert loop("check").exit_code == 1


def test_editing_the_budget_during_a_loop_does_not_extend_it(project, clock):
    loop("start")
    set_budget(project, BUDGET.format(trials=1000, minutes=100000))
    clock.advance(60)
    for n in range(3):
        run_trial(project, f"expA01_x/{n:03d}")
    hit = loop("check")
    assert hit.exit_code == 1 and "3/3" in hit.output and "60/60 分" in hit.output


# ---- 終える -------------------------------------------------------------------


def test_stop_reports_what_was_used_and_why_it_ended(project, clock):
    loop("start")
    run_trial(project, "expA01_x/001")
    clock.advance(10)
    early = loop("stop")
    assert early.exit_code == 0 and "1/3" in early.output and "10/60 分" in early.output
    assert "上限に達する前" in early.output
    assert loop("check").exit_code == 0 and loop("check").output == ""

    loop("start")  # 次のループは、その時点の台帳から数え直す
    assert "0/3" in loop("status").output
    clock.advance(60)
    late = loop("stop")
    assert late.exit_code == 0 and "wall_minutes" in late.output and "上限に達する前" not in late.output


def test_status_and_stop_are_harmless_when_no_loop_is_active(project):
    for command in ("status", "stop"):
        result = loop(command)
        assert result.exit_code == 0 and "動いていません" in result.output


@pytest.mark.parametrize("text", ["", "{broken", "[]", "{}", '{"started_at": "昨日"}'])
def test_an_unreadable_state_file_counts_as_an_active_loop(project, text):
    # 読めない記録を「ループ外」とみなすと、記録を壊すだけで上限と送信の禁止が外れる
    loop("start")
    (project / K.LOOP_STATE_FILE).write_text(text)
    for command in ("check", "status", "start"):
        result = loop(command)
        assert result.exit_code == 1 and "make loop-stop" in result.output, (command, result.output)
    with pytest.raises(SystemExit):
        K.refuse_execute_in_dry_run(True)
    assert loop("stop").exit_code == 0
    assert loop("start").exit_code == 0


def test_an_interrupted_start_leaves_no_half_written_state(project, monkeypatch):
    def interrupted(*_):
        raise KeyboardInterrupt

    with monkeypatch.context() as patch:
        patch.setattr(loop_guard.os, "replace", interrupted)
        assert loop("start").exit_code != 0
    assert [p.name for p in (project / "output").iterdir()] == []
    assert loop("start").exit_code == 0
    assert [p.name for p in (project / "output").iterdir()] == [Path(K.LOOP_STATE_FILE).name]


# ---- ループ中は送信しない ----------------------------------------------------------


def test_every_sending_tool_refuses_to_send_while_a_loop_is_active(project, monkeypatch):
    calls = []

    def fake(args, timeout=None):
        calls.append(args)
        return SimpleNamespace(returncode=0, stdout="Dataset version is being created.", stderr="")

    monkeypatch.setattr(K, "run_kaggle", fake)
    monkeypatch.setattr(K, "kaggle_username", lambda default=None: "nawta")
    monkeypatch.setattr(submit, "_run_streaming", lambda *a, **k: pytest.fail("提出してはいけない"))
    model = project / "output/experiments/exp001_x/001"
    model.mkdir(parents=True)
    (model / "best_model.pt").write_text("x")
    (model / "submission.csv").write_text("id,target\n1,0\n")
    upload = ["--dir", str(model), "--title", "t"]

    loop("start")
    for tool, args in (
        (submit.main, [str(model / "submission.csv"), "-m", "baseline"]),
        (push_kaggle.cli, ["code"]),
        (push_kaggle.cli, ["kernel"]),
        (upload_model.main, upload),
    ):
        refused = CliRunner().invoke(tool, [*args, "--execute"])
        assert refused.exit_code == 2, (args, refused.output)
        assert "自律ループ" in refused.output and "人が" in refused.output and "make loop-stop" in refused.output
    dry = CliRunner().invoke(upload_model.main, upload)
    assert dry.exit_code == 0 and "dry-run" in dry.output  # 送らない確認は、ループ中でもできる
    assert calls == []

    loop("stop")
    assert CliRunner().invoke(upload_model.main, [*upload, "--execute"]).exit_code == 0 and len(calls) == 1


# ---- make ---------------------------------------------------------------------


@pytest.fixture
def make(tmp_path):
    """Python の代わりに、引数を表示するだけの stub を使って make を実行する。"""

    def run(*args, guard_exit=0):
        stub = tmp_path / "runner.sh"
        stub.write_text(f'#!/bin/sh\necho "ARGS=$*"\ncase "$*" in *tools.loop_guard*) exit {guard_exit};; esac\n')
        return subprocess.run(
            ["make", f"RUNNER=sh {stub}", *args],
            cwd=ROOT,
            capture_output=True,
            text=True,
            env=os.environ | {"RUN_BG_DIR": str(tmp_path / "runs")},
        )

    return run


def test_make_train_starts_no_job_when_the_loop_guard_refuses(make, tmp_path):
    def jobs():
        return sorted(p.name.split("_", 1)[1] for p in (tmp_path / "runs").glob("*.cmd"))

    refused = make("train", "EXP=exp000_sample", guard_exit=1)
    assert refused.returncode != 0 and "-m tools.loop_guard check" in refused.stdout
    assert jobs() == []
    make("train", "EXP=exp000_sample")  # 止められなければ、いつもどおりジョブを始める
    assert jobs() == ["exp000_sample-001.cmd"]


def test_make_has_a_target_for_each_loop_command(make):
    for command in ("start", "status", "stop"):
        done = make(f"loop-{command}")
        assert done.returncode == 0 and f"-m tools.loop_guard {command}" in done.stdout, done.stderr
