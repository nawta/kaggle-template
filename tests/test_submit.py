import json
import shutil
import subprocess
import sys
from datetime import UTC, datetime

import pandas as pd
import pytest
from click.testing import CliRunner

from tools import submit as T
from utils import artifacts as A
from utils import competition as C

NOW = datetime(2027, 1, 10, 12, 0, tzinfo=UTC)


def record_hash(run):
    """いまの submission.csv を「この実行が書いたもの」として results.json に残す（本物の実行と同じ形）。"""
    record = json.loads((run / "results.json").read_text())
    record["submission"] = {"sha256": A.file_sha256(run / "submission.csv")}
    (run / "results.json").write_text(json.dumps(record))


@pytest.fixture
def project(tmp_path):
    """sample_submission と、検査を通る提出ファイル・results.json を持つ仮のプロジェクト。"""
    data = tmp_path / "input" / "demo"
    data.mkdir(parents=True)
    pd.DataFrame({"id": [1, 2, 3], "target": [0.0, 0.0, 0.0]}).to_csv(data / "sample_submission.csv", index=False)
    run = tmp_path / "output" / "experiments" / "exp001_x" / "000"
    run.mkdir(parents=True)
    pd.DataFrame({"id": [1, 2, 3], "target": [0.1, 0.2, 0.3]}).to_csv(run / "submission.csv", index=False)
    results = {
        "exp_name": "exp001_x/000",
        "cv": {"score": 0.4321},
        "comparable": True,
        "evaluator": {"status": "frozen", "generation": 1},
        "git": {"dirty": False},
    }
    (run / "results.json").write_text(json.dumps(results))
    record_hash(run)
    comp = C.load_competition(tmp_path)
    comp["slug"] = "demo"
    comp["submission"]["sample_submission"] = "input/demo/sample_submission.csv"
    comp["submission"]["daily_limit"] = 2
    return tmp_path, run, comp


def check(project, **kwargs):
    root, run, comp = project
    args = {"root": root, "message": "baseline", "ledger_rows": [], "now": NOW, **kwargs}
    return T.preflight(args.pop("file", run / "submission.csv"), comp, **args)


def test_clean_submission_passes_and_reports_experiment_and_cv(project):
    errors, warnings, info = check(project)
    assert errors == [] and warnings == []
    assert (info["exp"], info["run"], info["cv"]) == ("exp001_x", "000", 0.4321)
    assert info["remaining"] == 2 and info["remaining_source"] == "台帳"


def test_format_problems_block_the_submission(project):
    _, run, _ = project
    pd.DataFrame({"id": [1, 2], "target": [0.1, 0.2]}).to_csv(run / "submission.csv", index=False)
    errors, _, _ = check(project)
    assert any("形式" in e and "行数" in e for e in errors)


def test_partial_runs_are_blocked_unless_explicitly_allowed(project):
    _, run, _ = project
    record = json.loads((run / "results.json").read_text()) | {"comparable": False}
    (run / "results.json").write_text(json.dumps(record))
    assert any("全 fold" in e for e in check(project)[0])
    assert check(project, allow_partial=True)[0] == []


def test_daily_limit_is_counted_per_utc_day_and_competition(project):
    rows = [
        {"competition": "demo", "submitted_at": "2027-01-10T01:00:00+00:00"},
        {"competition": "demo", "submitted_at": "2027-01-10T02:00:00+00:00"},
        {"competition": "demo", "submitted_at": "2027-01-09T23:00:00+00:00"},
        {"competition": "other", "submitted_at": "2027-01-10T03:00:00+00:00"},
    ]
    assert T.submissions_today(rows, "demo", NOW) == 2
    errors, _, info = check(project, ledger_rows=rows)
    assert info["used_today"] == 2 and any("提出枠" in e for e in errors)


def test_kaggle_reported_allowance_wins_over_the_ledger(project):
    errors, warnings, info = check(project, remaining=1, use_last_slot=True)
    assert errors == [] and info["remaining_source"] == "kaggle"
    assert any("最後の1回" in e for e in check(project, remaining=1)[0])  # 指定が無ければ止める（ルール 8）
    assert any("最後の1回" in w for w in warnings)
    assert any("提出枠" in e for e in check(project, remaining=0)[0])


def test_missing_pieces_are_errors(project):
    root, run, comp = project
    assert any("提出ファイルがありません" in e for e in check(project, file=run / "nope.csv")[0])
    assert any("メッセージ" in e for e in check(project, message="  ")[0])
    comp["slug"] = ""
    assert any("slug" in e for e in check(project)[0])


def test_sample_must_be_configured_unless_validation_is_skipped(project):
    _, _, comp = project
    comp["submission"]["sample_submission"] = ""
    assert any("sample_submission が未設定" in e for e in check(project)[0])
    errors, warnings, _ = check(project, skip_validation=True)
    assert errors == [] and any("省略" in w for w in warnings)


def test_evaluator_and_git_state_become_warnings(project):
    _, run, _ = project
    record = json.loads((run / "results.json").read_text())
    record |= {"evaluator": {"status": "changed"}, "git": {"dirty": True}}
    (run / "results.json").write_text(json.dumps(record))
    errors, warnings, _ = check(project)
    assert errors == []
    assert any("書き換え" in w for w in warnings) and any("未コミット" in w for w in warnings)


def test_deadline_is_checked(project):
    _, _, comp = project
    comp["schedule"]["final_submission_deadline"] = "2027-01-11"
    assert any("締切まで 1 日" in w for w in check(project)[1])
    comp["schedule"]["final_submission_deadline"] = "2027-01-09"
    assert any("締切を過ぎて" in e for e in check(project)[0])


def test_kernel_submission_skips_local_file_checks(project):
    file = project[0] / "submission.csv"
    errors, _, info = check(project, file=file, kernel="nawta/infer", kernel_version=3, run=project[1])
    assert errors == [] and info["kernel"] == "nawta/infer"
    # どの実行の推論かが分からないと、debug の検査も CV と LB の突き合わせもできない
    assert any("--run" in e for e in check(project, file=file, kernel="nawta/infer", kernel_version=3)[0])
    # kaggle CLI は片方だけだと提出を受け付けない。事前検査の段階で知らせる
    assert any("--kernel と --kernel-version" in e for e in check(project, file=file, kernel="nawta/infer")[0])
    assert any("--kernel と --kernel-version" in e for e in check(project, kernel_version=3)[0])


def test_id_spelling_is_compared_as_text(project):
    # sample の id が "001" で提出が 1 だと、数値として読めば同じに見えるが、Kaggle 側では一致しない
    root, run, _ = project
    (root / "input/demo/sample_submission.csv").write_text("id,target\n001,0.0\n002,0.0\n003,0.0\n")
    (run / "submission.csv").write_text("id,target\n1,0.1\n2,0.2\n3,0.3\n")
    assert any("形式" in e and "id の集合" in e for e in check(project)[0])
    (run / "submission.csv").write_text("id,target\n001,0.1\n002,0.2\n003,0.3\n")
    record_hash(run)
    assert check(project)[0] == []


def test_command_and_message_are_built_as_documented(project):
    assert T.compose_message("lr 下げた", {"exp": "exp001_x", "run": "000", "cv": 0.4321}) == (
        "exp001_x/000 cv=0.4321 | lr 下げた"
    )
    # 小さい値の指標でも桁が潰れない（小数点以下の桁数を固定すると cv=0.00000 になる）
    assert "cv=2.5e-07 |" in T.compose_message("x", {"exp": "e", "run": "0", "cv": 2.5e-7})
    assert T.compose_message("手動", {"exp": "", "run": "", "cv": ""}) == "手動"
    assert T.build_command("demo", "sub.csv", "m") == ["competitions", "submit", "demo", "-f", "sub.csv", "-m", "m"]
    assert T.build_command("demo", "submission.csv", "m", kernel="u/k", kernel_version=3)[-4:] == [
        "-k",
        "u/k",
        "-v",
        "3",
    ]
    assert T.parse_submission_ref("Successfully submitted\nSubmission ref: 12345678\n") == "12345678"
    assert T.parse_submission_ref("no ref here") == ""


def test_limits_json_is_read_in_either_key_style():
    assert T.parse_limits({"numToday": 2, "numAllowedNow": 3}) == 3
    assert T.parse_limits({"num_today": 2, "num_allowed_now": 0}) == 0
    assert T.parse_limits({"unexpected": 1}) is None


def test_ledger_roundtrip(tmp_path):
    path = tmp_path / "docs" / "submissions.csv"
    T.append_ledger(path, {"submitted_at": "2027-01-10T00:00:00+00:00", "competition": "demo", "message": "a,b"})
    T.append_ledger(path, {"submitted_at": "2027-01-10T01:00:00+00:00", "competition": "demo", "ref": "9"})
    rows = T.read_ledger(path)
    assert [r["message"] for r in rows] == ["a,b", ""] and rows[1]["ref"] == "9"
    assert list(rows[0]) == T.LEDGER_COLUMNS
    assert [p.name for p in path.parent.iterdir()] == ["submissions.csv"]  # 書きかけの一時ファイルを残さない


def test_ledger_edited_in_a_spreadsheet_keeps_working(tmp_path):
    # 表計算ソフトで開いて保存すると先頭に BOM が付き、人が列を足すこともある
    path = tmp_path / "submissions.csv"
    header = ",".join([*T.LEDGER_COLUMNS, "memo"])
    values = ",".join(["2027-01-10T00:00:00+00:00", "demo", "exp001_x", "000", *[""] * 9, "最終候補"])
    path.write_bytes(("\ufeff" + header + "\n" + values + "\n").encode("utf-8"))
    rows = T.read_ledger(path)
    assert rows[0]["submitted_at"] == "2027-01-10T00:00:00+00:00" and rows[0]["memo"] == "最終候補"
    assert T.submissions_today(rows, "demo", NOW) == 1  # BOM のせいで今日の提出数が 0 件に見えたりしない
    T.append_ledger(path, {"submitted_at": "2027-01-10T01:00:00+00:00", "competition": "demo"})
    again = T.read_ledger(path)
    assert [r["memo"] for r in again] == ["最終候補", ""] and len(again) == 2


def test_cli_dry_run_sends_nothing_and_writes_no_ledger(project, monkeypatch):
    root, run, comp = project
    monkeypatch.setattr(T.C, "project_root", lambda: root)
    monkeypatch.setattr(T.C, "load_competition", lambda _root=None: comp)
    monkeypatch.setattr(T, "remaining_from_kaggle", lambda slug: None)

    def forbidden(*args, **kwargs):
        raise AssertionError("dry-run で kaggle CLI を呼んではいけない")

    monkeypatch.setattr(T, "_run_streaming", forbidden)
    result = CliRunner().invoke(T.main, [str(run / "submission.csv"), "-m", "baseline"])
    assert result.exit_code == 0, result.output
    assert "dry-run" in result.output and "exp001_x/000 cv=0.4321 | baseline" in result.output
    assert not (root / T.LEDGER_FILE).exists()


def test_cli_execute_records_the_submission(project, monkeypatch):
    root, run, comp = project
    monkeypatch.setattr(T.C, "project_root", lambda: root)
    monkeypatch.setattr(T.C, "load_competition", lambda _root=None: comp)
    monkeypatch.setattr(T, "remaining_from_kaggle", lambda slug: 2)
    calls = []
    monkeypatch.setattr(
        T, "_run_streaming", lambda args, on_line=None: (calls.append(args), (0, "Submission ref: 777\n"))[1]
    )
    result = CliRunner().invoke(T.main, [str(run / "submission.csv"), "-m", "baseline", "--execute"])
    assert result.exit_code == 0, result.output
    assert calls and calls[0][:3] == ["competitions", "submit", "demo"]
    row = T.read_ledger(root / T.LEDGER_FILE)[0]
    assert (row["exp"], row["run"], row["ref"], row["status"]) == ("exp001_x", "000", "777", "pending")


def test_cli_refuses_to_execute_when_preflight_fails(project, monkeypatch):
    root, run, comp = project
    monkeypatch.setattr(T.C, "project_root", lambda: root)
    monkeypatch.setattr(T.C, "load_competition", lambda _root=None: comp)
    monkeypatch.setattr(T, "remaining_from_kaggle", lambda slug: 0)
    monkeypatch.setattr(T, "_run_streaming", lambda args, on_line=None: pytest.fail("提出してはいけない"))
    result = CliRunner().invoke(T.main, [str(run / "submission.csv"), "-m", "baseline", "--execute"])
    assert result.exit_code == 2 and not (root / T.LEDGER_FILE).exists()


def test_failed_upload_is_not_recorded(project, monkeypatch):
    root, run, comp = project
    monkeypatch.setattr(T.C, "project_root", lambda: root)
    monkeypatch.setattr(T.C, "load_competition", lambda _root=None: comp)
    monkeypatch.setattr(T, "remaining_from_kaggle", lambda slug: 2)
    monkeypatch.setattr(T, "_run_streaming", lambda args, on_line=None: (1, "403 Forbidden"))
    result = CliRunner().invoke(T.main, [str(run / "submission.csv"), "-m", "baseline", "--execute"])
    assert result.exit_code == 1 and not (root / T.LEDGER_FILE).exists()


@pytest.fixture
def cli(project, monkeypatch):
    """提出の実行部分だけを差し替えた CLI。返り値は (実行関数, 呼ばれた kaggle の引数の記録)。"""
    root, run, comp = project
    monkeypatch.setattr(T.C, "project_root", lambda: root)
    monkeypatch.setattr(T.C, "load_competition", lambda _root=None: comp)
    monkeypatch.setattr(T, "remaining_from_kaggle", lambda slug: 2)
    calls = []

    def invoke(*extra, code=0, output="Submission ref: 777\n"):
        monkeypatch.setattr(T, "_run_streaming", lambda args, on_line=None: (calls.append(args), (code, output))[1])
        return CliRunner().invoke(T.main, [str(run / "submission.csv"), "-m", "baseline", "--execute", *extra])

    return invoke, calls, root


def test_accepted_submission_is_recorded_even_when_the_cli_exits_non_zero(cli):
    # 提出が受け付けられたあとで CLI が失敗しても、提出枠は消費されている。台帳に残さないと数が合わなくなる
    invoke, _, root = cli
    result = invoke(code=1, output="Submission ref: 888\nSubmission failed scoring\n")
    assert result.exit_code == 0, result.output
    row = T.read_ledger(root / T.LEDGER_FILE)[0]
    assert (row["ref"], row["status"]) == ("888", "pending") and "終了コード 1" in row["note"]
    assert "提出は受け付けられています" in result.output


def test_waiting_is_done_by_this_tool_after_the_ledger_is_written(cli, monkeypatch):
    invoke, calls, root = cli
    seen = {}

    def wait_for_score(slug, ref, *, timeout, interval):
        seen.update(slug=slug, ref=ref, timeout=timeout, interval=interval)
        seen["ledger_rows_when_waiting"] = len(T.read_ledger(root / T.LEDGER_FILE))
        done = {"ref": "777", "status": "complete", "public": 0.512, "private": None, "description": "", "date": ""}
        return done, [done]

    monkeypatch.setattr("tools.check_submission.wait_for_score", wait_for_score)
    result = invoke("--wait", "600", "--interval", "30")
    assert result.exit_code == 0, result.output
    assert "--wait" not in calls[0]  # kaggle CLI の --wait は使わない
    assert seen == {"slug": "demo", "ref": "777", "timeout": 600, "interval": 30, "ledger_rows_when_waiting": 1}
    row = T.read_ledger(root / T.LEDGER_FILE)[0]
    assert (row["status"], row["public_lb"]) == ("complete", "0.512") and "public LB 0.512。" in result.output


@pytest.mark.parametrize(
    ("final", "exit_code", "status"),
    [
        ({"ref": "777", "status": "error", "public": None, "private": None, "description": "", "date": ""}, 3, "error"),
        (None, 124, "pending"),  # 時間切れ。提出そのものは済んでいる
    ],
)
def test_scoring_error_and_timeout_keep_the_ledger_row(cli, monkeypatch, final, exit_code, status):
    invoke, _, root = cli
    monkeypatch.setattr(
        "tools.check_submission.wait_for_score", lambda slug, ref, **kw: (final, [final] if final else [])
    )
    result = invoke("--wait", "0")
    assert result.exit_code == exit_code, result.output
    rows = T.read_ledger(root / T.LEDGER_FILE)
    assert len(rows) == 1 and (rows[0]["ref"], rows[0]["status"]) == ("777", status)


def test_wait_survives_a_failing_status_query(cli, monkeypatch):
    from tools import _kaggle as K

    invoke, _, root = cli

    def unreachable(slug, ref, **kwargs):
        raise K.KaggleCliError("提出一覧を取得できません: timeout")

    monkeypatch.setattr("tools.check_submission.wait_for_score", unreachable)
    result = invoke("--wait", "60")
    assert result.exit_code == 124 and "台帳に記録済み" in result.output
    assert T.read_ledger(root / T.LEDGER_FILE)[0]["ref"] == "777"


# ---- 受け付けられた時点での記録、出力先が閉じた場合、同時書き込み -------------------------------


@pytest.fixture
def real_cli(project, monkeypatch, tmp_path):
    """kaggle CLI の代わりに、渡したシェルスクリプトを本当に起動する CLI。"""
    root, run, comp = project
    monkeypatch.setattr(T.C, "project_root", lambda: root)
    monkeypatch.setattr(T.C, "load_competition", lambda _root=None: comp)
    monkeypatch.setattr(T, "remaining_from_kaggle", lambda slug: 2)
    monkeypatch.setenv("LEDGER", str(root / T.LEDGER_FILE))

    def invoke(script, *extra):
        stub = tmp_path / "kaggle"
        stub.write_text("#!/bin/sh\n" + script)
        stub.chmod(0o755)
        monkeypatch.setattr(T.K, "kaggle_bin", lambda: str(stub))
        return CliRunner().invoke(T.main, [str(run / "submission.csv"), "-m", "baseline", "--execute", *extra])

    return invoke, root


def test_ledger_row_exists_while_the_cli_is_still_running(real_cli):
    # 再発防止: 台帳への記録が CLI の終了後だったので、受け付けられたあとでこのプロセスが止められると
    # （外側の timeout、`| head` で出力先が閉じる、など）、使った提出枠が台帳に残らなかった
    invoke, root = real_cli
    script = (
        "echo 'Successfully submitted to demo'\n"
        "echo 'Submission ref: 777'\n"
        "sleep 0.4\n"
        'grep -q ",777," "$LEDGER" && echo LEDGER_HAD_ROW || echo LEDGER_WAS_EMPTY\n'
    )
    result = invoke(script)
    assert result.exit_code == 0, result.output
    assert "LEDGER_HAD_ROW" in result.output  # CLI がまだ動いている間に、行が書かれている
    rows = T.read_ledger(root / T.LEDGER_FILE)
    assert len(rows) == 1 and (rows[0]["ref"], rows[0]["status"], rows[0]["note"]) == ("777", "pending", "")


def test_non_zero_exit_after_acceptance_updates_the_same_row(real_cli):
    invoke, root = real_cli
    result = invoke("echo 'Submission ref: 888'\necho 'scoring failed' >&2\nexit 1\n")
    assert result.exit_code == 0, result.output
    rows = T.read_ledger(root / T.LEDGER_FILE)
    assert len(rows) == 1 and rows[0]["ref"] == "888" and "終了コード 1" in rows[0]["note"]  # 行は1つのまま


def test_closed_output_does_not_stop_the_recording(real_cli, monkeypatch):
    # `python -m tools.submit … --execute | head -3` のように、出力先が途中で閉じられた場合
    invoke, root = real_cli
    real_echo = T.click.echo
    printed = []

    def closing_echo(message=None, **kwargs):
        if len(printed) >= 9:  # 事前検査の表示のあと、CLI の出力の途中で閉じる
            raise BrokenPipeError(32, "Broken pipe")
        printed.append(message)
        return real_echo(message, **kwargs)

    monkeypatch.setattr(T.click, "echo", closing_echo)
    result = invoke("echo line1\necho line2\necho line3\necho 'Submission ref: 999'\necho after\n")
    assert result.exit_code == 0, (result.output, result.exception)
    assert [row["ref"] for row in T.read_ledger(root / T.LEDGER_FILE)] == ["999"]


def test_undecodable_cli_output_is_tolerated(real_cli):
    invoke, root = real_cli
    result = invoke("printf 'caf\\351 \\377\\n'\necho 'Submission ref: 555'\n")
    assert result.exit_code == 0, (result.output, result.exception)
    assert T.read_ledger(root / T.LEDGER_FILE)[0]["ref"] == "555"


def test_waiting_is_skipped_when_the_submission_cannot_be_identified(cli, monkeypatch):
    # 再発防止: 提出の番号（ref）が取れなかったときに --wait すると、「最新の提出」として
    # ひとつ前の提出のスコアを表示し、台帳にも書いていた
    invoke, _, root = cli
    monkeypatch.setattr(
        "tools.check_submission.wait_for_score", lambda *a, **k: pytest.fail("番号が無いのに採点待ちをしてはいけない")
    )
    result = invoke("--wait", "600", output="Successfully submitted to demo\n")
    assert result.exit_code == 0, result.output
    assert "採点待ちはしません" in result.output and "make lb" in result.output
    rows = T.read_ledger(root / T.LEDGER_FILE)
    assert len(rows) == 1 and (rows[0]["ref"], rows[0]["status"], rows[0]["public_lb"]) == ("", "pending", "")


def test_ledger_write_failure_after_acceptance_is_reported_loudly(cli, monkeypatch):
    invoke, _, root = cli

    def broken(path, row):
        raise OSError(28, "No space left on device")

    monkeypatch.setattr(T, "append_ledger", broken)
    result = invoke()
    assert result.exit_code == 4, result.output
    assert "台帳に記録できませんでした" in result.output and "777" in result.output


def test_concurrent_appends_keep_every_row(tmp_path):
    # 提出と `make lb`、あるいは2つの端末からの提出が重なっても、行が失われない
    import threading

    path = tmp_path / "docs" / "submissions.csv"
    barrier = threading.Barrier(8)

    def worker(index):
        barrier.wait()
        for step in range(10):
            T.append_ledger(path, {"submitted_at": "2027-01-10T00:00:00+00:00", "ref": f"{index}-{step}"})

    threads = [threading.Thread(target=worker, args=(index,)) for index in range(8)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    refs = [row["ref"] for row in T.read_ledger(path)]
    assert len(refs) == 80 and len(set(refs)) == 80
    assert [p.name for p in path.parent.iterdir()] == ["submissions.csv"]  # 一時ファイルもロック用のファイルも残さない


def test_dry_run_only_entry_points_refuse_to_send(project, monkeypatch):
    # 再発防止: `make submit FILE=--execute ARGS=<csv>` のように変数の中身を細工すると、dry-run の
    # ターゲットから提出できた。Makefile の dry-run のターゲットは KAGGLE_DRY_RUN_ONLY=1 を付けて
    # ツールを呼び、ツールの側でも --execute を断る
    root, run, comp = project
    monkeypatch.setattr(T.C, "project_root", lambda: root)
    monkeypatch.setattr(T.C, "load_competition", lambda _root=None: comp)
    monkeypatch.setattr(T, "remaining_from_kaggle", lambda slug: 2)
    monkeypatch.setattr(T, "_run_streaming", lambda *a, **k: pytest.fail("提出してはいけない"))
    monkeypatch.setenv("KAGGLE_DRY_RUN_ONLY", "1")
    result = CliRunner().invoke(T.main, [str(run / "submission.csv"), "-m", "baseline", "--execute"])
    assert result.exit_code == 2 and "dry-run 専用" in result.output
    assert not (root / T.LEDGER_FILE).exists()
    dry = CliRunner().invoke(T.main, [str(run / "submission.csv"), "-m", "baseline"])
    assert dry.exit_code == 0 and "dry-run" in dry.output  # --execute が無ければ、いつもどおり検査だけ行う


# ---- 事前検査の抜け道と、記録の漏れ（ガードレールの点検で見つかったもの） ------------------------------


def edit_results(run, **changes):
    record = json.loads((run / "results.json").read_text()) | changes
    (run / "results.json").write_text(json.dumps(record))


def test_kernel_submission_gets_the_same_run_checks_as_a_file(project):
    # 再発防止: --kernel のときは results.json を読まず、debug の実行でも何も言わずに提出できた
    root, run, _ = project
    kernel = {"file": root / "submission.csv", "kernel": "nawta/infer", "kernel_version": 3}
    errors, _, info = check(project, run=run, **kernel)
    assert errors == [] and (info["exp"], info["run"], info["cv"]) == ("exp001_x", "000", 0.4321)
    edit_results(run, comparable=False, evaluator={"status": "changed"})
    errors, warnings, _ = check(project, run=run, **kernel)
    assert any("全 fold" in e for e in errors) and any("書き換え" in w for w in warnings)
    assert check(project, run=run, allow_partial=True, **kernel)[0] == []
    assert any("results.json がありません" in e for e in check(project, run=root / "nowhere", **kernel)[0])
    assert any("--run" in e for e in check(project, untracked=True, **kernel)[0])  # --untracked では代えられない


def test_kernel_submission_is_recorded_with_its_experiment_and_cv(project, cli):
    # 実験名と CV が台帳に無いと、あとで取得した LB をどの実験とも結び付けられない
    invoke, calls, root = cli
    result = invoke("--kernel", "nawta/infer", "--kernel-version", "3", "--run", str(project[1]))
    assert result.exit_code == 0, result.output
    row = T.read_ledger(root / T.LEDGER_FILE)[0]
    assert (row["exp"], row["run"], row["cv"], row["kernel"]) == ("exp001_x", "000", "0.4321", "nawta/infer/3")
    assert "exp001_x/000 cv=0.4321 | baseline" in calls[0]


def test_file_moved_out_of_its_run_folder_does_not_escape_the_checks(project):
    # 再発防止: debug の実行の submission.csv を別のフォルダへ写すと、警告1つで検査を通っていた
    root, run, _ = project
    moved = root / "output" / "post" / "submission.csv"
    moved.parent.mkdir()
    shutil.copy(run / "submission.csv", moved)
    assert any("--run" in e and "--untracked" in e for e in check(project, file=moved)[0])
    errors, _, info = check(project, file=moved, run=run)
    assert errors == [] and (info["exp"], info["run"], info["cv"]) == ("exp001_x", "000", 0.4321)
    edit_results(run, comparable=False)
    assert any("全 fold" in e for e in check(project, file=moved, run=run)[0])


def test_untracked_does_not_excuse_a_debug_run_and_run_must_match_the_folder(project):
    root, run, _ = project
    other = root / "output" / "experiments" / "exp001_x" / "001"
    shutil.copytree(run, other)
    edit_results(run, comparable=False)
    assert any("全 fold" in e for e in check(project, untracked=True)[0])
    # debug の実行のファイルを、別の実行の名前で提出できない
    assert any("別の実行" in e for e in check(project, run=other)[0])


def test_untracked_submission_leaves_a_note_in_the_ledger(project, cli):
    invoke, _, root = cli
    (project[1] / "results.json").unlink()
    refused = invoke()
    assert refused.exit_code == 2 and not (root / T.LEDGER_FILE).exists()
    result = invoke("--untracked")
    assert result.exit_code == 0, result.output
    row = T.read_ledger(root / T.LEDGER_FILE)[0]
    assert "--untracked" in row["note"] and (row["exp"], row["cv"]) == ("", "")


def test_last_slot_needs_an_explicit_flag_which_is_noted_in_the_ledger(cli, monkeypatch):
    # 再発防止: 「最後の1回は残す」（AGENTS.md のルール 8）が警告だけで、そのまま提出できた
    invoke, calls, root = cli
    ledger = root / T.LEDGER_FILE
    assert invoke("--use-last-slot").exit_code == 0
    assert T.read_ledger(ledger)[0]["note"] == ""  # 枠に余裕があるときの指定は、使ったことにならない
    monkeypatch.setattr(T, "remaining_from_kaggle", lambda slug: 1)
    refused = invoke()
    assert refused.exit_code == 2 and "--use-last-slot" in refused.output and len(calls) == 1
    assert invoke("--use-last-slot").exit_code == 0
    assert "--use-last-slot" in T.read_ledger(ledger)[-1]["note"]
    monkeypatch.setattr(T, "remaining_from_kaggle", lambda slug: 0)
    assert invoke("--use-last-slot").exit_code == 2 and len(calls) == 2


def test_ref_is_recorded_while_a_python_cli_is_still_running(real_cli, monkeypatch):
    # 再発防止: 本物の kaggle CLI は Python 製で、出力先がパイプだと、終わるまで出力をためこむ。
    # 番号の行がすぐに届かないので、受け付けられたあとで止められると台帳から漏れた
    monkeypatch.delenv("PYTHONUNBUFFERED", raising=False)
    invoke, root = real_cli
    code = (
        "import os, time\n"
        "print('Submission ref: 777')\n"
        "ledger, found = os.environ['LEDGER'], False\n"
        "for _ in range(40):\n"
        "    found = os.path.exists(ledger) and ',777,' in open(ledger, encoding='utf-8').read()\n"
        "    if found:\n"
        "        break\n"
        "    time.sleep(0.05)\n"
        "print('LEDGER_HAD_ROW' if found else 'LEDGER_WAS_EMPTY')\n"
    )
    result = invoke(f"exec '{sys.executable}' - <<'EOF'\n{code}EOF\n")
    assert result.exit_code == 0, result.output
    assert "LEDGER_HAD_ROW" in result.output
    assert [row["ref"] for row in T.read_ledger(root / T.LEDGER_FILE)] == ["777"]


def test_unknown_outcome_is_not_reported_as_a_failed_submission(real_cli):
    # 再発防止: 送ったあとで CLI が落ちても「提出に失敗しました」と表示し、再提出を誘っていた
    invoke, root = real_cli
    result = invoke("echo '100% uploaded'\nkill -9 $$\n")
    assert result.exit_code == 1 and not (root / T.LEDGER_FILE).exists()
    assert "分かりません" in result.output and "make lb" in result.output
    assert "提出に失敗しました" not in result.output


@pytest.mark.parametrize("deadline", ["2026/12/20", "Dec 20, 2026", "2027-1-9"])
def test_unreadable_deadline_is_an_error(project, deadline):
    # 再発防止: 書式の違う締切は黙って読み飛ばされ、締切の検査が働かなかった
    project[2]["schedule"]["final_submission_deadline"] = deadline
    assert any(deadline in e and "YYYY-MM-DD" in e for e in check(project)[0])


def test_file_submission_to_a_code_competition_is_an_error(project):
    project[2]["is_code_competition"] = True
    assert any("is_code_competition" in e and "--kernel" in e for e in check(project)[0])
    assert check(project, kernel="nawta/infer", kernel_version=3, run=project[1])[0] == []


def test_submission_backfilled_before_its_ref_is_read_is_not_counted_twice(tmp_path):
    # Kaggle の一覧に出てから CLI が番号を表示するまでの間に `make lb` が走ると、先に行が補われている
    path = tmp_path / "docs" / "submissions.csv"
    stamp = "2027-01-10T01:00:00+00:00"
    T.append_ledger(path, {"submitted_at": stamp, "competition": "demo", "ref": "777", "note": "補完"})
    T.append_ledger(path, {"submitted_at": stamp, "competition": "demo", "ref": "777", "file": "a.csv"})
    rows = T.read_ledger(path)
    assert T.submissions_today(rows, "demo", NOW) == 1 and rows[0]["file"] == "a.csv"
    for _ in range(2):  # 番号の分からない提出どうしは、まとめない
        T.append_ledger(path, {"submitted_at": stamp, "competition": "demo", "ref": ""})
    assert T.submissions_today(T.read_ledger(path), "demo", NOW) == 3


# ---- 提出ファイルと実行の対応（results.json の submission.sha256） ------------------------------------


def make_run(root, name, target, **changes):
    """提出ファイルとその記録がそろった実行を置く。"""
    run = root / "output" / "experiments" / name
    run.mkdir(parents=True)
    pd.DataFrame({"id": [1, 2, 3], "target": target}).to_csv(run / "submission.csv", index=False)
    record = {"exp_name": name, "cv": {"score": 0.9}, "comparable": True, **changes}
    (run / "results.json").write_text(json.dumps(record))
    record_hash(run)
    return run


def test_debug_file_cannot_be_submitted_under_another_run(project):
    # 再発防止: debug の実行の提出ファイルを写し、--run で良い実行を指すと、その CV で検査を通っていた
    root, good, _ = project
    debug = make_run(root, "exp001_x/000_debug", [9.0, 9.0, 9.0], comparable=False)
    moved = root / "output" / "post" / "submission.csv"
    moved.parent.mkdir()
    shutil.copy(debug / "submission.csv", moved)
    errors = check(project, file=moved, run=good)[0]
    assert len(errors) == 1 and "exp001_x/000 " in errors[0] and "違います" in errors[0]
    shutil.copy(good / "submission.csv", moved)  # 同じ内容の写しなら通る
    assert check(project, file=moved, run=good)[0] == []


def test_submission_overwritten_after_training_is_refused(project, cli):
    # 再発防止: 学習のあとで submission.csv を 0 で埋めても、その実行の CV が付いたまま提出できた
    invoke, calls, root = cli
    _, run, _ = project
    pd.DataFrame({"id": [1, 2, 3], "target": [0.0, 0.0, 0.0]}).to_csv(run / "submission.csv", index=False)
    result = invoke()
    assert result.exit_code == 2 and calls == [] and not (root / T.LEDGER_FILE).exists()
    assert "exp001_x/000" in result.output and "違います" in result.output


def test_run_without_a_recorded_hash_is_refused_with_its_own_message(project):
    root, run, _ = project
    for missing in ({}, {"submission": {"sha256": None}}):  # 記録を始める前の実行と、提出ファイルを作らなかった実行
        record = json.loads((run / "results.json").read_text())
        record.pop("submission", None)
        (run / "results.json").write_text(json.dumps(record | missing))
        errors = check(project)[0]
        assert len(errors) == 1 and "exp001_x/000" in errors[0] and "ハッシュ" in errors[0]
    # --kernel の提出には、手元に照合するファイルが無い
    kernel = {"file": root / "submission.csv", "kernel": "nawta/infer", "kernel_version": 3}
    assert check(project, run=run, **kernel)[0] == []


def test_untracked_changed_file_is_not_credited_to_the_run(project, cli):
    # 後処理したファイルなど。提出はできるが、LB をその実行の CV と並べない。元の実行はメモに残る
    invoke, calls, root = cli
    _, run, _ = project
    pd.DataFrame({"id": [1, 2, 3], "target": [0.2, 0.2, 0.2]}).to_csv(run / "submission.csv", index=False)
    result = invoke("--untracked")
    assert result.exit_code == 0, result.output
    row = T.read_ledger(root / T.LEDGER_FILE)[0]
    assert (row["exp"], row["run"], row["cv"], row["message"]) == ("", "", "", "baseline")
    assert "--untracked" in row["note"] and "exp001_x/000" in row["note"]
    edit_results(run, comparable=False)
    assert invoke("--untracked").exit_code == 2 and len(calls) == 1  # debug の実行のものは、これでも出せない


def test_untracked_is_not_noted_when_the_file_is_the_one_the_run_wrote(project):
    errors, warnings, info = check(project, untracked=True)
    assert errors == [] and warnings == [] and info["note"] == "" and info["exp"] == "exp001_x"


# ---- Kaggle に残り提出数を聞けないとき、台帳から数える ----------------------------------------------


@pytest.fixture
def offline(project, monkeypatch):
    """Kaggle に問い合わせられない状態の dry-run。返り値は (実行関数, 台帳のパス)。"""
    root, run, comp = project
    comp["submission"]["daily_limit"] = 5
    monkeypatch.setattr(T.C, "project_root", lambda: root)
    monkeypatch.setattr(T.C, "load_competition", lambda _root=None: comp)
    monkeypatch.setattr(T, "remaining_from_kaggle", lambda slug: None)
    monkeypatch.setattr(T, "_run_streaming", lambda *a, **k: pytest.fail("dry-run で kaggle CLI を呼んではいけない"))
    ledger = root / T.LEDGER_FILE
    ledger.parent.mkdir()
    return (lambda: CliRunner().invoke(T.main, [str(run / "submission.csv"), "-m", "baseline"])), ledger


def ledger_rows(stamp, n=5, competition="demo"):
    return [
        {"submitted_at": stamp, "competition": competition, "ref": str(i), "message": f"提出{i}"}
        for i in range(1, n + 1)
    ]


@pytest.mark.parametrize(
    "stamp",
    [
        "2027/01/10 9:00",  # 表計算ソフトが書き換えた日時
        "2027-01-10 09:00:00",  # 時差が無い。JST で書いた行を UTC と読むと、日付がずれて数え落とす
        "2027-01-10",
        "",
    ],
)
def test_unreadable_ledger_date_is_an_error_not_a_zero(project, stamp):
    # 再発防止: 先頭 10 文字を比べるだけだったので、読めない日時の行は 0 件と数えられた
    rows = [*ledger_rows("2027-01-10T01:00:00+00:00", 1), *ledger_rows(stamp, 1)]
    errors, _, info = check(project, ledger_rows=rows)
    assert len(errors) == 1 and "2 件目" in errors[0] and repr(stamp) in errors[0] and "提出1" in errors[0]
    assert info["remaining"] == "?"
    # Kaggle が残り回数を答えたときは、台帳で数えなくてよい。直すべき行として知らせるだけにする
    errors, warnings, info = check(project, ledger_rows=rows, remaining=2)
    assert errors == [] and info["remaining"] == 2 and any("2 件目" in w for w in warnings)
    # 別のコンペの行は数に関係しない。コンペ名の無い行は、どのコンペのものか分からないので見逃さない
    assert check(project, ledger_rows=ledger_rows(stamp, 1, "other"))[0] == []
    assert any("1 件目" in e for e in check(project, ledger_rows=ledger_rows(stamp, 1, ""))[0])


def test_ledger_dates_are_compared_in_utc_whatever_zone_they_are_written_in(project):
    # 再発防止: JST で書いた行は、日付の文字が UTC の今日と違うので数えられなかった
    assert T.submissions_today(ledger_rows("2027-01-11T03:00:00+09:00"), "demo", NOW) == 5  # UTC では 10 日の 18 時
    assert T.submissions_today(ledger_rows("2027-01-10T08:59:00+09:00"), "demo", NOW) == 0  # UTC では 9 日
    assert T.submissions_today(ledger_rows("2027-01-10T23:59:59Z"), "demo", NOW) == 5
    errors, _, info = check(project, ledger_rows=ledger_rows("2027-01-11T03:00:00+09:00"))
    assert info["used_today"] == 5 and any("提出枠" in e for e in errors)


def test_fallback_count_is_announced_in_the_output(offline, monkeypatch):
    dry_run, ledger = offline
    first = dry_run()  # 最初の提出の前。台帳はまだ無い
    assert first.exit_code == 0, first.output
    assert "問い合わせられませんでした" in first.output and "台帳から数えた" in first.output
    assert "まだありません" in first.output and not ledger.exists()
    T.write_ledger(ledger, ledger_rows(datetime.now(UTC).isoformat(timespec="seconds"), 2))
    second = dry_run()
    assert second.exit_code == 0 and "残り 3（台帳調べ）" in second.output and "まだありません" not in second.output
    monkeypatch.setattr(T, "remaining_from_kaggle", lambda slug: 3)
    assert "問い合わせられませんでした" not in dry_run().output


@pytest.mark.parametrize("damage", ["conflict", "no_header", "semicolons"])
def test_ledger_with_a_broken_header_blocks_the_submission(offline, monkeypatch, damage):
    # 再発防止: 1行目がマージの印だと、全部の行の列がずれて 0 件と数えられた
    dry_run, ledger = offline
    T.write_ledger(ledger, ledger_rows(datetime.now(UTC).isoformat(timespec="seconds")))
    text = ledger.read_text(encoding="utf-8")
    text = {
        "conflict": "<<<<<<< HEAD\n" + text,
        "no_header": text.split("\n", 1)[1],
        "semicolons": text.replace(",", ";"),
    }[damage]
    ledger.write_text(text, encoding="utf-8")
    result = dry_run()
    assert result.exit_code == 2 and "見出し" in result.output and "残り ?" in result.output
    # 読めない台帳に書き足すと、いまある行が消える。Kaggle が残り回数を答えても、記録できないので止める
    monkeypatch.setattr(T, "remaining_from_kaggle", lambda slug: 3)
    assert dry_run().exit_code == 2
    with pytest.raises(T.LedgerError):
        T.append_ledger(ledger, {"submitted_at": "2027-01-10T01:00:00+00:00", "competition": "demo"})
    assert ledger.read_text(encoding="utf-8") == text


def test_conflict_marker_inside_the_ledger_is_named(offline):
    dry_run, ledger = offline
    T.write_ledger(ledger, ledger_rows("2027-01-10T01:00:00+00:00", 2))
    ledger.write_text(ledger.read_text(encoding="utf-8") + "=======\n", encoding="utf-8")
    result = dry_run()
    assert result.exit_code == 2 and "3 件目" in result.output and "=======" in result.output


def test_ledger_that_went_missing_is_an_error(offline):
    # 再発防止: 台帳が消えていると「残り 5」と表示された。Git の履歴に台帳があれば、提出はもうしている
    dry_run, ledger = offline
    root = ledger.parent.parent

    def git(*args):
        identity = ["-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false"]
        subprocess.run(["git", *identity, *args], cwd=root, check=True, capture_output=True)

    git("init", "-q")
    T.write_ledger(ledger, ledger_rows("2027-01-10T01:00:00+00:00", 1))
    git("add", "-f", T.LEDGER_FILE)
    git("commit", "-q", "-m", "ledger")
    git("rm", "-q", T.LEDGER_FILE)
    git("commit", "-q", "-m", "lost")
    ledger.parent.mkdir(exist_ok=True)
    result = dry_run()
    assert result.exit_code == 2 and "履歴" in result.output and "残り ?" in result.output
    restore = result.output.split("git checkout ", 1)[1].split("`", 1)[0]
    git("checkout", *restore.split())  # 表示されたコマンドで戻せる
    assert dry_run().exit_code == 0


def test_missing_ledger_with_an_unreadable_history_is_an_error(offline):
    dry_run, ledger = offline
    (ledger.parent.parent / ".git").mkdir()  # 壊れたリポジトリ。台帳があったかどうかを確かめられない
    result = dry_run()
    assert result.exit_code == 2 and "調べられません" in result.output and "残り ?" in result.output
