"""自律ループの上限（tools/loop_guard.py）と、ループ中の送信を断る仕組み（tools/_kaggle.py）のテスト。"""

import errno
import fcntl
import json
import os
import shutil
import subprocess
import sys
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


def test_each_passed_check_uses_one_trial_even_before_the_job_leaves_a_record(project):
    # 再発防止: 台帳の行を数えるだけで枠を取らなかったので、最初のジョブが「実行中」の印を書く前に
    # もう一度 make train を流すと、max_trials=1 でも両方が「0/1」で通った
    set_budget(project, BUDGET.format(trials=1, minutes=60))
    loop("start")
    first, second = loop("check"), loop("check")
    assert first.exit_code == 0 and "1/1" in first.output
    assert second.exit_code == 1 and "max_trials" in second.output and "1/1" in second.output
    assert "wall_minutes" not in second.output and "評価器" not in second.output  # どの上限に当たったかが分かる
    assert loop("check").exit_code == 1 and "1/1" in loop("status").output  # 断った分は数えない


def test_looking_at_the_status_does_not_use_a_trial(project):
    loop("start")
    loop("check")
    assert "1/3" in loop("status").output and "1/3" in loop("status").output


CHECK_REPEATEDLY = """
import sys, time
from pathlib import Path
from click.testing import CliRunner
from tools import loop_guard
from utils import competition as C
root, times = Path(sys.argv[1]), int(sys.argv[2])
C.project_root = lambda: root
print("ready", flush=True)
sys.stdin.readline()  # 全員の準備ができてから、同時に始める
print(sum(CliRunner().invoke(loop_guard.cli, ["check"]).exit_code == 0 for _ in range(times)))
"""


def test_concurrent_starts_never_get_more_trials_than_the_limit(project):
    set_budget(project, BUDGET.format(trials=30, minutes=60))
    loop("start")
    workers = [
        subprocess.Popen(
            [sys.executable, "-c", CHECK_REPEATEDLY, str(project), "20"],
            cwd=ROOT,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            text=True,
        )
        for _ in range(4)
    ]
    for worker in workers:
        assert worker.stdout.readline() == "ready\n"
    for worker in workers:
        worker.stdin.write("go\n")
        worker.stdin.flush()
    passed = [int(worker.communicate(timeout=120)[0]) for worker in workers]
    assert sum(passed) == 30, passed  # 80 回試して、通るのは上限の 30 回だけ
    assert "30/30" in loop("status").output


def test_removing_old_runs_or_ledger_rows_does_not_give_trials_back(project):
    # 再発防止: 「いまの行の数 − 始めたときの行の数」で数えていたので、古い実行を消すと使った数が減った
    for name in ("exp000_old/001", "exp000_old/002"):
        run_trial(project, name)
    update_ledger()
    loop("start")
    for name in ("expA01_x/001", "expA01_x/002"):
        assert loop("check").exit_code == 0
        run_trial(project, name)
    update_ledger()
    shutil.rmtree(project / "output/experiments")
    (project / collect_results.RESULTS_TSV).unlink()
    assert "2/3" in loop("status").output
    assert loop("check").exit_code == 0 and loop("check").exit_code == 1


def test_whatever_happens_to_a_started_run_it_counts_once(project):
    loop("start")
    loop("check")  # 印を置く前（import など）に落ちた試行。台帳にも出力フォルダにも何も残らない
    assert "1/3" in loop("status").output
    update_ledger("--mark", "expA01_x/001", "--status", "crash", "--note", "import で落ちた")
    assert "1/3" in loop("status").output  # 台帳に crash を付けても、二重には数えない
    for _ in range(2):  # 同じ番号の流し直しも、学習を始めた回数だけ数える
        loop("check")
        run_trial(project, "expA01_x/001")
    assert "3/3" in loop("status").output and loop("check").exit_code == 1


def test_a_run_is_not_taken_for_a_debug_run_because_of_its_name(project):
    # 再発防止: 名前が _debug で終わる実行を除いて数えていたので、上書きした値が名前の末尾に付く
    # 本番の実行（exp.comment=no_debug → 001_comment=no_debug）も試行に入らなかった
    loop("start")
    loop("check")
    run_trial(project, "expA01_x/001_comment=no_debug")
    assert "1/3" in loop("status").output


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
    assert [loop("check").exit_code for _ in range(4)] == [0, 0, 0, 1]
    clock.advance(60)
    hit = loop("check")
    assert hit.exit_code == 1 and "3/3" in hit.output and "60/60 分" in hit.output


# ---- 終える -------------------------------------------------------------------


def test_stop_reports_what_was_used_and_why_it_ended(project, clock):
    loop("start")
    loop("check")
    clock.advance(10)
    early = loop("stop")
    assert early.exit_code == 0 and "1/3" in early.output and "10/60 分" in early.output
    assert "上限に達する前" in early.output
    assert loop("check").exit_code == 0 and loop("check").output == ""

    loop("start")  # 次のループは 0 から数える
    assert "0/3" in loop("status").output
    clock.advance(60)
    late = loop("stop")
    assert late.exit_code == 0 and "wall_minutes" in late.output and "上限に達する前" not in late.output


def test_status_and_stop_are_harmless_when_no_loop_is_active(project):
    for command in ("status", "stop"):
        result = loop(command)
        assert result.exit_code == 0 and "動いていません" in result.output


def assert_only_stop_clears(project, *names):
    """使えない記録: ループ中として扱い、何が悪いかを示し、stop だけがそれを消せる。"""
    before = (project / K.LOOP_STATE_FILE).read_bytes()
    for command in ("check", "status", "start"):
        result = loop(command)
        assert result.exit_code == 1 and isinstance(result.exception, SystemExit), (command, result.exception)
        for name in ("make loop-stop", *names):
            assert name in result.output, (command, result.output)
    assert (project / K.LOOP_STATE_FILE).read_bytes() == before
    with pytest.raises(SystemExit):
        K.refuse_execute_in_dry_run(True)
    stopped = loop("stop")
    assert stopped.exit_code == 0 and "終えました" in stopped.output, stopped.output
    assert loop("start").exit_code == 0


@pytest.mark.parametrize(
    "text", ["", "{broken", "[]", "3", "[" * 100_000], ids=["empty", "broken", "list", "3", "deep"]
)
def test_an_unreadable_state_file_counts_as_an_active_loop(project, text):
    # 読めない記録を「ループ外」とみなすと、記録を壊すだけで上限と送信の禁止が外れる
    loop("start")
    (project / K.LOOP_STATE_FILE).write_text(text)
    assert_only_stop_clears(project)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        # 再発防止: タイムゾーンの無い時刻で check も stop も TypeError になり、ループを終えられなかった
        ("started_at", "2027-01-10T09:00:00"),
        ("started_at", "昨日"),
        ("started_at", 1799571600),
        ("started_at", None),
        ("max_trials", "3"),
        ("max_trials", 0),
        ("max_trials", 2.5),
        ("max_trials", True),
        ("wall_minutes", "60"),
        ("wall_minutes", -1),
        ("wall_minutes", float("inf")),
        ("wall_minutes", float("nan")),
        ("wall_minutes", 10**400),  # float に直せない整数
        ("trials_used", -1),  # 負の数にすると、上限より多く試せる
        ("trials_used", 0.5),
        ("trials_used", "0"),
        ("evaluator", None),
        ("evaluator", ["世代 1"]),
    ],
)
def test_a_state_file_with_an_unusable_value_says_which_one_and_can_be_stopped(project, field, value):
    loop("start")
    path = project / K.LOOP_STATE_FILE
    path.write_text(json.dumps(json.loads(path.read_text()) | {field: value}))
    assert_only_stop_clears(project, field)


def test_a_state_file_with_missing_or_unknown_fields_says_which(project):
    loop("start")
    path = project / K.LOOP_STATE_FILE
    state = json.loads(path.read_text())
    used = state.pop("trials_used")
    path.write_text(json.dumps(state | {"rows_at_start": used}))  # 前の版が書いた記録
    assert_only_stop_clears(project, "trials_used", "rows_at_start")


def test_stop_works_even_when_the_usage_cannot_be_measured(project):
    loop("start")
    (project / E.LOCK_FILE).write_text("{broken")  # 評価器の状態を確かめられない
    assert loop("check").exit_code != 0
    stopped = loop("stop")
    assert stopped.exit_code == 0 and "終えました" in stopped.output
    assert "動いていません" in loop("status").output


def test_a_start_time_in_the_future_is_refused_beyond_a_small_clock_error(project, clock):
    # 再発防止: 開始時刻が3時間先の記録では経過が -180 分になり、時間の上限がそのぶん延びた
    loop("start")
    path = project / K.LOOP_STATE_FILE
    saved = path.read_text()
    clock.advance(-0.5)  # 始めた直後に時計が少し戻っただけなら、そのまま続けられる
    assert loop("check").exit_code == 0 and "0/60 分" in loop("status").output
    path.write_text(saved)
    clock.advance(-180)
    assert_only_stop_clears(project, "started_at", "未来")


def test_the_lock_works_where_exclusive_locks_need_a_writable_file(project, monkeypatch):
    # NFS の排他ロックは、書き込みで開いたファイルにしか掛からない（man 2 flock）。フォルダはそう開けないので、
    # フォルダをロックする方式では make loop-start が失敗する
    flock = fcntl.flock
    locked = []

    def nfs_flock(file, operation):
        if fcntl.fcntl(file, fcntl.F_GETFL) & os.O_ACCMODE == os.O_RDONLY:
            raise OSError(errno.EBADF, "Bad file descriptor")
        locked.append(operation)
        return flock(file, operation)

    monkeypatch.setattr(fcntl, "flock", nfs_flock)
    for command in ("start", "check", "stop"):
        result = loop(command)
        assert result.exit_code == 0, (command, result.output)
    assert locked == [fcntl.LOCK_EX] * 3


@pytest.mark.parametrize("broken", ["flock", "open"])
def test_without_a_working_lock_nothing_starts_but_stop_still_works(project, monkeypatch, broken):
    def no_locks(*_):
        raise OSError("ロックできないファイルシステム")

    loop("start")
    if broken == "flock":
        monkeypatch.setattr(fcntl, "flock", no_locks)
    else:  # ロック用のファイルを書き込みで開けない
        (project / "output/.autoloop.lock").unlink()
        (project / "output/.autoloop.lock").mkdir()
    refused = loop("check")
    assert refused.exit_code == 1 and "ロック" in refused.output  # 枠を取れたことにして進まない
    assert "0/3" in loop("status").output
    assert loop("stop").exit_code == 0
    assert loop("start").exit_code == 1
    assert "動いていません" in loop("status").output


def test_a_check_that_was_waiting_does_not_bring_back_a_stopped_loop(project, monkeypatch):
    # check が「読んで、数えて、書く」間に stop が割り込むと、消した記録を check が書き戻してしまう
    loop("start")
    verify = E.verify
    during = []

    def stop_in_between(*args):  # 評価器を確かめている間（読んだあと、書く前）に、人が stop を実行した
        if not during:
            code = "from pathlib import Path; from utils import competition as C; from tools import loop_guard; "
            code += f"C.project_root = lambda: Path({str(project)!r}); loop_guard.cli(['stop'])"
            during.append(subprocess.Popen([sys.executable, "-c", code], cwd=ROOT, stdout=subprocess.PIPE, text=True))
            with pytest.raises(subprocess.TimeoutExpired):
                during[0].wait(timeout=3)  # check が終わるまで、stop は待っている
        return verify(*args)

    with monkeypatch.context() as patch:
        patch.setattr(E, "verify", stop_in_between)
        assert loop("check").exit_code == 0
    assert "1/3" in during[0].communicate(timeout=60)[0] and during[0].returncode == 0
    assert "動いていません" in loop("status").output


def test_an_interrupted_start_leaves_no_half_written_state(project, monkeypatch):
    def interrupted(*_):
        raise KeyboardInterrupt

    with monkeypatch.context() as patch:
        patch.setattr(loop_guard.os, "replace", interrupted)
        assert loop("start").exit_code != 0
    # ロック用の空のファイルだけは残る（消すと、待っているプロセスと別のファイルをロックすることになる）
    assert sorted(p.name for p in (project / "output").iterdir()) == [".autoloop.lock"]
    assert loop("start").exit_code == 0
    assert sorted(p.name for p in (project / "output").iterdir()) == [".autoloop.lock", "autoloop.json"]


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


def test_only_make_train_uses_a_trial_and_make_debug_does_not(make):
    # /kaggle-experiment は、1試行ごとに make debug（1 fold の動作確認）を先に流す。
    # 数えると、20 試行の予算で 10 試行しか回せない。試行かどうかは、名前ではなく始め方で決まる
    assert "tools.loop_guard" not in make("debug", "EXP=exp000_sample").stdout
    train = make("train", "EXP=exp000_sample", "ARGS=exp.comment=no_debug").stdout
    assert train.count("-m tools.loop_guard check") == 1


def test_make_has_a_target_for_each_loop_command(make):
    for command in ("start", "status", "stop"):
        done = make(f"loop-{command}")
        assert done.returncode == 0 and f"-m tools.loop_guard {command}" in done.stdout, done.stderr
