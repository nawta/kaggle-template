import errno
import fcntl
import json
import shutil
import subprocess
import sys
import threading
from datetime import UTC, datetime

import numpy as np
import pandas as pd
import pytest
from click.testing import CliRunner

from tools import _kaggle as K
from tools import check_submission
from tools import submit as T
from utils import artifacts as A
from utils import competition as C
from utils.cv import CVResult
from utils.folds import fold_fingerprint

NOW = datetime(2027, 1, 10, 12, 0, tzinfo=UTC)


def record_hash(run):
    """いまの submission.csv を「この実行が書いたもの」として results.json に残す（本物の実行と同じ形）。"""
    record = json.loads((run / "results.json").read_text())
    record["submission"] = {"sha256": A.file_sha256(run / "submission.csv")}
    (run / "results.json").write_text(json.dumps(record))


def save_run(run, score, used=(0, 1)):
    """oof.csv と results.json を、本物の実行と同じ関数で書く。誤差がどの行も score なので、RMSE も score になる。"""
    ids, folds, y = np.arange(4), np.array([0, 1, 0, 1]), np.zeros(4)
    cv = CVResult(
        oof=np.where(np.isin(folds, used), y + score, np.nan),
        test_pred=None,
        fold_scores=dict.fromkeys(used, score),
        cv_score=score,
        used_folds=list(used),
        all_folds=[0, 1],
        n_rows=4,
        n_scored=2 * len(used),
        metric_name="rmse",
        greater_is_better=False,
        elapsed_sec=0.0,
    )
    A.save_oof(run, ids, y, cv.oof, folds)
    A.save_results(
        run,
        exp_name=f"{run.parent.name}/{run.name}",
        cv=cv,
        fold_fingerprint=fold_fingerprint(pd.DataFrame({"id": ids, "fold": folds})),
        target_fp=A.target_fingerprint(ids, y),
        n_fold_table=4,
        git={"dirty": False},
        evaluator_state={"status": "frozen", "generation": 1},
    )


@pytest.fixture
def project(tmp_path):
    """sample_submission と、検査を通る提出ファイル・results.json を持つ仮のプロジェクト。"""
    data = tmp_path / "input" / "demo"
    data.mkdir(parents=True)
    pd.DataFrame({"id": [1, 2, 3], "target": [0.0, 0.0, 0.0]}).to_csv(data / "sample_submission.csv", index=False)
    run = tmp_path / "output" / "experiments" / "exp001_x" / "000"
    run.mkdir(parents=True)
    pd.DataFrame({"id": [1, 2, 3], "target": [0.1, 0.2, 0.3]}).to_csv(run / "submission.csv", index=False)
    save_run(run, 0.4321)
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
    partial = {"comparable": False, "not_comparable_reasons": ["一部の fold だけ"]}
    record = json.loads((run / "results.json").read_text()) | partial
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
    record |= {"evaluator": {"status": "unfrozen"}, "git": {"dirty": True}}
    (run / "results.json").write_text(json.dumps(record))
    errors, warnings, _ = check(project)
    assert errors == [] and any("未凍結" in w for w in warnings)
    record["evaluator"]["status"] = (
        "changed"  # 本物の実行なら comparable は false。true のままの記録は、つじつまが合わない
    )
    (run / "results.json").write_text(json.dumps(record))
    errors, warnings, _ = check(project)
    assert len(errors) == 1 and "評価器が凍結後に変更されている" in errors[0]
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


@pytest.mark.parametrize("output", ["Submission ref: 777\n", "Successfully submitted to demo\n"])
def test_the_way_back_named_after_a_ledger_failure_really_restores_the_row(cli, monkeypatch, output):
    # 再発防止: 終了コード 4 の案内は「行を手で足す」、提出のスキルは `make lb` と、別々の手順を教えていた
    invoke, _, root = cli
    ledger = root / T.LEDGER_FILE
    with monkeypatch.context() as broken:
        broken.setattr(T, "write_ledger", lambda path, rows: (_ for _ in ()).throw(OSError(28, "No space left")))
        result = invoke("--skip-validation", output=output)
    assert result.exit_code == 4 and not ledger.exists()
    assert "make lb" in result.output and "python -m tools.check_submission demo" in result.output
    # Kaggle の提出一覧には出ている。案内どおりに実行すると、台帳に戻る
    listed = [{"ref": 777, "fileName": "submission.csv", "status": "pending", "date": datetime.now(UTC).isoformat()}]
    listed[0]["description"] = "exp001_x/000 cv=0.4321 | baseline"
    done = subprocess.CompletedProcess([], 0, stdout=json.dumps(listed), stderr="")
    monkeypatch.setattr(K, "run_kaggle", lambda args, timeout=None: done)
    assert CliRunner().invoke(check_submission.main, ["demo"]).exit_code == 0
    (row,) = T.read_ledger(ledger)
    assert (row["ref"], row["exp"], row["run"], row["cv"]) == ("777", "exp001_x", "000", "0.4321")
    assert T.submissions_today([row], "demo") == 1
    # 一覧から戻らない項目は、書き足す内容まで案内する
    assert "--skip-validation" not in row["note"] and "note: --skip-validation" in result.output


def test_a_row_that_make_lb_restores_in_full_asks_for_nothing_by_hand(cli, monkeypatch):
    invoke, _, _ = cli
    monkeypatch.setattr(T, "append_ledger", lambda path, row: (_ for _ in ()).throw(OSError(28, "No space left")))
    result = invoke()
    assert result.exit_code == 4 and "make lb" in result.output and "書き足して" not in result.output


@pytest.mark.parametrize("broken", ["no-flock", "no-lock-file"])
def test_a_lock_that_cannot_be_taken_means_not_sent(cli, monkeypatch, broken):
    # 再発防止: ロックの使えないファイルシステムではトレースバックと終了コード 1（受け付けられたか不明）で終わった
    invoke, calls, root = cli

    def flock(handle, flags):
        raise OSError(errno.ENOTSUP, "Operation not supported")

    if broken == "no-flock":
        monkeypatch.setattr(fcntl, "flock", flock)
        cause = "Operation not supported"
    else:
        (root / "output" / ".submit-demo.lock").mkdir()
        cause = "Is a directory"
    result = invoke()
    assert result.exit_code == 2 and isinstance(result.exception, SystemExit), result.output
    assert "提出していません" in result.output and "ロック" in result.output and cause in result.output
    assert calls == [] and not (root / T.LEDGER_FILE).exists()


def test_a_failure_while_sending_is_not_mistaken_for_a_lock_failure(cli, monkeypatch):
    # 送り始めたあとの OSError を「提出していません」と伝えると、二重に提出してしまう
    invoke, _, _ = cli
    monkeypatch.setattr(T, "send_and_record", lambda *args: (_ for _ in ()).throw(OSError(5, "Input/output error")))
    result = invoke()
    assert isinstance(result.exception, OSError) and "提出していません" not in result.output


def test_a_misspelled_setting_stops_the_submission_before_anything_is_sent(project, monkeypatch):
    root, run, _ = project
    monkeypatch.setattr(T.C, "project_root", lambda: root)
    monkeypatch.setattr(T, "remaining_from_kaggle", lambda slug: 2)
    monkeypatch.setattr(T, "_run_streaming", lambda *a, **k: pytest.fail("提出してはいけない"))
    settings = root / C.CONFIG_FILE
    settings.parent.mkdir()
    settings.write_text('slug = "demo"\n[submission]\ndaily_limt = 1\n')
    for extra in ([], ["--execute"]):
        result = CliRunner().invoke(T.main, [str(run / "submission.csv"), "-m", "baseline", *extra])
        assert result.exit_code == 2 and isinstance(result.exception, SystemExit), result.output
        assert "daily_limt" in result.output and "daily_limit" in result.output and "提出していません" in result.output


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
    edit_results(run, comparable=False, not_comparable_reasons=["debug 実行"], debug=True)
    assert any("全 fold" in e for e in check(project, run=run, **kernel)[0])
    assert check(project, run=run, allow_partial=True, **kernel)[0] == []
    # 評価器が変更されていた実行は、理由の欄に debug だけが書かれていても --allow-partial では外せない
    edit_results(run, evaluator={"status": "changed"})
    errors, warnings, _ = check(project, run=run, allow_partial=True, **kernel)
    assert any("外せません" in e for e in errors) and any("書き換え" in w for w in warnings)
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


def test_use_of_skip_validation_is_noted_in_the_ledger(cli):
    invoke, _, root = cli
    assert invoke("--skip-validation").exit_code == 0
    assert "--skip-validation" in T.read_ledger(root / T.LEDGER_FILE)[0]["note"]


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


# ---- 台帳で比較対象外になる実行（tools/collect_results.py の cv_problem）と、記録された理由 -------------------


def test_run_whose_cv_cannot_be_recomputed_is_refused(project):
    # 再発防止: 集計では「oof.csv と合わない」と比較対象外になる CV が、提出の台帳にはそのまま載った
    root, run, _ = project
    record = json.loads((run / "results.json").read_text())
    edit_results(run, cv=record["cv"] | {"score": 0.25})
    kernel = {"file": root / "submission.csv", "kernel": "nawta/infer", "kernel_version": 3}
    for args in (
        {},
        {"run": run, **kernel},
        {"allow_partial": True},
    ):  # --allow-partial は、合わない CV の言い訳にならない
        errors = check(project, **args)[0]
        assert len(errors) == 1 and "0.25" in errors[0] and "0.4321" in errors[0], (args, errors)
    edit_results(run, cv=record["cv"])
    (run / "oof.csv").unlink()
    assert any("oof.csv" in e for e in check(project)[0])


def test_allow_partial_excuses_a_partial_run_but_not_a_cv_that_does_not_match(project):
    _, run, _ = project
    save_run(run, 0.4321, used=(0,))
    assert any("一部の fold だけ" in e for e in check(project)[0])
    assert check(project, allow_partial=True)[0] == []
    record = json.loads((run / "results.json").read_text())
    edit_results(run, cv=record["cv"] | {"score": 0.25})
    errors = check(project, allow_partial=True)[0]
    assert len(errors) == 1 and "0.25" in errors[0] and "0.4321" in errors[0]


def test_recorded_reasons_are_shown_for_a_run_that_is_not_comparable(project):
    _, run, _ = project
    reasons = ["評価器が凍結後に変更されている", "学習データの一部の行だけ"]
    edit_results(run, comparable=False, not_comparable_reasons=reasons)
    errors = check(project)[0]
    assert len(errors) == 1 and all(reason in errors[0] for reason in reasons) and "debug" not in errors[0]
    assert check(project, allow_partial=True)[0] == errors


def test_run_that_does_not_say_whether_it_is_comparable_is_refused(project):
    _, run, _ = project
    record = json.loads((run / "results.json").read_text())
    del record["comparable"]
    (run / "results.json").write_text(json.dumps(record))
    assert any("比較対象外" in e for e in check(project)[0])


# ---- 同時に実行した提出 -----------------------------------------------------------------------------


def execute(run, *extra):
    """T.main を直接呼ぶ（CliRunner は出力先を差し替えるので、スレッドから同時に使えない）。終了コードを返す。"""
    try:
        T.main.main(
            [str(run / "submission.csv"), "-m", "baseline", "--execute", *extra],
            prog_name="submit",
            standalone_mode=False,
        )
    except SystemExit as exc:
        return exc.code
    return 0


def test_two_submissions_at_once_cannot_both_take_the_last_spare_slot(cli, project, monkeypatch, capsys):
    # 再発防止: 残り 2 枠のとき、同時に始めた2つがどちらも「残り 2」を見て送り、最後の1枠まで使った
    _, _, root = cli
    asked, sent, both_asked = [], [], threading.Event()

    def remaining(slug):
        asked.append(slug)
        if len(asked) == 2:
            both_asked.set()
        return 2 - len(sent)

    def send(args, on_line=None):
        both_asked.wait(0.5)  # もう1つが残り枠を聞くまで待つ（順番に進むなら、聞かれずに時間切れになる）
        sent.append(args)
        on_line(f"Submission ref: {len(sent)}\n")
        return 0, f"Submission ref: {len(sent)}\n"

    monkeypatch.setattr(T, "remaining_from_kaggle", remaining)
    monkeypatch.setattr(T, "_run_streaming", send)
    codes = []
    threads = [threading.Thread(target=lambda: codes.append(execute(project[1]))) for _ in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert len(sent) == 1 and sorted(codes) == [0, 2] and len(asked) == 2
    assert "最後の1回" in capsys.readouterr().err
    assert [row["ref"] for row in T.read_ledger(root / T.LEDGER_FILE)] == ["1"]


def test_another_submission_can_run_while_one_waits_for_its_score(cli, project, monkeypatch):
    # 採点待ちは数時間かかることがある。その間、次の提出を止めない
    _, _, root = cli
    refs = iter(["1", "2"])
    monkeypatch.setattr(T, "_run_streaming", lambda args, on_line=None: (0, f"Submission ref: {next(refs)}\n"))

    def wait_for_score(slug, ref, **kwargs):
        second = threading.Thread(target=execute, args=(project[1],), daemon=True)
        second.start()
        second.join(5)
        assert not second.is_alive(), "採点待ちの間、次の提出が止まっている"
        done = {"ref": ref, "status": "complete", "public": 0.5, "private": None, "description": "", "date": ""}
        return done, [done]

    monkeypatch.setattr("tools.check_submission.wait_for_score", wait_for_score)
    assert execute(project[1], "--wait", "60") == 0
    assert [row["ref"] for row in T.read_ledger(root / T.LEDGER_FILE)] == ["1", "2"]


# ---- 台帳に先に補われていた提出、番号を読めなかった提出 -----------------------------------------------------


def test_scored_row_added_by_make_lb_keeps_its_score_when_the_submit_records_it(cli):
    # 再発防止: `make lb` が先に補った採点済みの行を、pending の行で丸ごと置き換え、LB と人が足した列が消えた
    invoke, _, root = cli
    ledger = root / T.LEDGER_FILE
    known = {
        "submitted_at": "2027-01-10T00:00:05+00:00",
        "competition": "demo",
        "file": "submission.csv",
        "public_lb": "0.44",
        "private_lb": "0.45",
        "status": "complete",
        "ref": "777",
        "note": "人のメモ",
        "memo": "最終候補",
    }
    T.write_ledger(ledger, [known, {"competition": "demo", "submitted_at": "2027-01-10T00:01:00+00:00", "ref": "778"}])
    result = invoke("--use-last-slot")
    assert result.exit_code == 0, result.output
    rows = T.read_ledger(ledger)
    assert [row["ref"] for row in rows] == ["777", "778"]
    kept = ("submitted_at", "public_lb", "private_lb", "status", "memo")
    assert {key: rows[0][key] for key in kept} == {key: known[key] for key in kept}
    assert (rows[0]["exp"], rows[0]["run"], rows[0]["cv"]) == ("exp001_x", "000", "0.4321")
    assert rows[0]["message"] == "exp001_x/000 cv=0.4321 | baseline" and "人のメモ" in rows[0]["note"]


def test_notes_from_both_sides_are_kept_when_rows_are_merged(tmp_path):
    ledger = tmp_path / "submissions.csv"
    row = {"submitted_at": "2027-01-10T00:00:00+00:00", "competition": "demo", "ref": "7", "status": "pending"}
    T.append_ledger(ledger, row | {"note": "補った行"})
    for _ in range(2):  # 同じ記録をもう一度書いても、増えない
        T.append_ledger(ledger, row | {"note": "--use-last-slot"})
    assert [r["note"] for r in T.read_ledger(ledger)] == ["補った行; --use-last-slot"]


def test_exit_code_zero_without_any_sign_of_acceptance_is_unknown(cli):
    # 再発防止: 終了コード 0 なら、失敗の文言しか出ていなくても pending の行を書き、成功として終わった
    invoke, _, root = cli
    result = invoke(output="Could not submit to competition\n")
    assert result.exit_code == 1 and not (root / T.LEDGER_FILE).exists()
    assert "分かりません" in result.output and "make lb" in result.output and "台帳に記録しました" not in result.output


def test_accepted_submission_without_a_number_says_so_without_wait(cli):
    invoke, _, root = cli
    result = invoke(output="Successfully submitted to demo\n")
    assert result.exit_code == 0 and len(T.read_ledger(root / T.LEDGER_FILE)) == 1
    assert "番号（ref）" in result.output and "make lb" in result.output


# ---- ノートブックの版と実行の対応 -----------------------------------------------------------------------


def test_kernel_version_and_run_that_were_paired_differently_before_are_warned(project):
    # 版がどの重みを使ったかは照合できない。前の提出と組み合わせが違うことだけ知らせる
    root, run, _ = project

    def warnings(*rows):
        stamp = {"competition": "demo", "submitted_at": "2027-01-01T00:00:00+00:00"}
        args = {"file": root / "submission.csv", "kernel": "nawta/infer", "kernel_version": 3, "run": run}
        errors, found, _ = check(project, ledger_rows=[stamp | row for row in rows], **args)
        assert errors == []
        return found

    same_run = {"exp": "exp001_x", "run": "000"}
    assert warnings() == [] and warnings(same_run | {"kernel": "nawta/infer/3"}) == []  # 同じ組み合わせの出し直し
    other_version = warnings(same_run | {"kernel": "nawta/infer/2"})
    assert len(other_version) == 1 and "exp001_x/000" in other_version[0] and "nawta/infer/2" in other_version[0]
    other_run = warnings({"exp": "exp002_y", "run": "001", "kernel": "nawta/infer/3"})
    assert len(other_run) == 1 and "nawta/infer/3" in other_run[0] and "exp002_y/001" in other_run[0]
    unrelated = {"exp": "exp002_y", "run": "001", "kernel": "nawta/infer/2"}
    assert warnings(unrelated, same_run, same_run | {"kernel": "nawta/infer/2", "competition": "other"}) == []


# ---- 送信の直前の確認、受け付けの文言、番号の無い提出の対応づけ ---------------------------------------------


def test_loop_that_starts_after_the_first_check_stops_the_submission(cli, project, monkeypatch):
    # 再発防止: ループ中かどうかはロックを待つ前に1回見るだけで、待っている間にループが始まっても送った
    invoke, calls, root = cli

    def loop_starts_meanwhile(slug):  # ロックを取ったあと、送るまでの間に呼ばれる
        (root / T.K.LOOP_STATE_FILE).write_text("{}")
        return 2

    monkeypatch.setattr(T, "remaining_from_kaggle", loop_starts_meanwhile)
    result = invoke()
    assert result.exit_code == 2 and calls == [] and not (root / T.LEDGER_FILE).exists()


@pytest.mark.parametrize(
    "output",
    [
        "Not successfully submitted\n",
        "Unsuccessfully submitted\n",
        "The file was not successfully submitted to demo\n",
        "Error: Successfully submitted to demo expected\n",
    ],
)
def test_failure_text_that_contains_the_success_words_is_not_an_acceptance(cli, output):
    # 再発防止: 文言が含まれているかだけを見ていたので、失敗の文でも受け付けられたことになった
    invoke, _, root = cli
    result = invoke(output=output)
    assert result.exit_code == 1 and "分かりません" in result.output and not (root / T.LEDGER_FILE).exists()


def test_acceptance_line_is_found_after_the_upload_progress(cli):
    invoke, _, root = cli
    result = invoke(output="100%|####| 1.2k/1.2k [00:01<00:00]\nSuccessfully submitted to demo\n")
    assert result.exit_code == 0 and len(T.read_ledger(root / T.LEDGER_FILE)) == 1


@pytest.fixture
def unnumbered(project, monkeypatch):
    """番号を表示しない CLI で提出する。送っている間に台帳へ足す行と、送っている間にすること（meanwhile）を渡せる。"""
    root, run, comp = project
    monkeypatch.setattr(T.C, "project_root", lambda: root)
    monkeypatch.setattr(T.C, "load_competition", lambda _root=None: comp)
    monkeypatch.setattr(T, "remaining_from_kaggle", lambda slug: 2)
    ledger = root / T.LEDGER_FILE
    message = "exp001_x/000 cv=0.4321 | baseline"

    def row(ref, seconds_ago=0, **changes):
        stamp = datetime.fromtimestamp(datetime.now(UTC).timestamp() - seconds_ago, UTC).isoformat(timespec="seconds")
        return {
            "submitted_at": stamp,
            "competition": "demo",
            "message": message,
            "ref": ref,
            "status": "pending",
        } | changes

    def submit(*added_meanwhile, meanwhile=lambda: None):
        def send(args, on_line=None):
            for other in added_meanwhile:
                T.append_ledger(ledger, other)
            meanwhile()
            return 0, "Successfully submitted to demo\n"

        monkeypatch.setattr(T, "_run_streaming", send)
        result = CliRunner().invoke(T.main, [str(run / "submission.csv"), "-m", "baseline", "--execute"])
        assert result.exit_code == 0, (result.output, result.exception)
        return T.read_ledger(ledger)

    return submit, row, ledger


def test_unnumbered_submission_joins_the_row_make_lb_added_meanwhile(unnumbered):
    # 再発防止: 送っている間に `make lb` が番号付きの行を足すと、番号の無い行がもう1つでき、枠を2回分数えた
    submit, row, _ = unnumbered
    accepted = {"seconds_ago": -5}  # 送り始めたあとに受け付けられた
    rows = submit(row("777", **accepted, status="complete", public_lb="0.44", note="補った行"))
    assert [(r["ref"], r["status"], r["public_lb"], r["exp"], r["cv"]) for r in rows] == [
        ("777", "complete", "0.44", "exp001_x", "0.4321")
    ]


def test_unnumbered_submission_does_not_join_a_row_that_may_be_another_submission(unnumbered):
    # 取り違えて1行にまとめると、使った枠を少なく数える。はっきりしないときは、別の行として残す
    submit, row, ledger = unnumbered
    T.append_ledger(ledger, row("1"))  # 送る前からある。同じメッセージで、すぐ前に出した別の提出
    assert [r["ref"] for r in submit()] == ["1", ""]
    others = [row("2", seconds_ago=600), row("3", message="other"), row("4", competition="other")]
    assert [r["ref"] for r in submit(*others)] == ["1", "", "2", "3", "4", ""]
    both = [row(ref, seconds_ago=-5) for ref in ("5", "6")]
    assert [r["ref"] for r in submit(*both)][-3:] == ["5", "6", ""]  # 候補が2つあれば決められない


@pytest.fixture
def make_lb(monkeypatch):
    """`make lb` を、渡した提出（台帳の行の形）が Kaggle の提出一覧に出ているものとして実行する。"""

    def run(*listed):
        entries = [
            {
                "ref": sub["ref"],
                "status": sub["status"],
                "publicScore": sub.get("public_lb", ""),
                "date": sub["submitted_at"],
                "description": sub["message"],
            }
            for sub in listed
        ]
        done = subprocess.CompletedProcess([], 0, stdout=json.dumps(entries), stderr="")
        monkeypatch.setattr(K, "run_kaggle", lambda args, timeout=None: done)
        assert CliRunner().invoke(check_submission.main, ["demo"]).exit_code == 0

    return run


def test_a_row_that_was_there_before_sending_is_not_joined_when_it_gets_its_number_meanwhile(unnumbered, make_lb):
    # 再発防止: 送る前からある番号の無い行に、送っている間に `make lb` が番号を付けると、今回の提出がその行に
    # まとめられた。2回の提出が1行になって枠を少なく数え、前の提出の LB が今回の提出のものになった
    submit, row, ledger = unnumbered
    T.append_ledger(ledger, row("", seconds_ago=20))
    earlier = row("100", seconds_ago=20, status="complete", public_lb="0.44")
    rows = submit(meanwhile=lambda: make_lb(earlier))
    assert [(r["ref"], r["status"], r["public_lb"]) for r in rows] == [("100", "complete", "0.44"), ("", "pending", "")]


def test_the_new_row_is_joined_even_if_an_earlier_row_gets_its_number_at_the_same_time(unnumbered, make_lb):
    submit, row, ledger = unnumbered
    T.append_ledger(ledger, row("", seconds_ago=20))
    earlier = row("100", seconds_ago=20, status="complete", public_lb="0.44")
    rows = submit(meanwhile=lambda: make_lb(row("101", seconds_ago=-5), earlier))
    assert [(r["ref"], r["public_lb"], r["file"] != "") for r in rows] == [("100", "0.44", False), ("101", "", True)]


def test_a_submission_accepted_before_this_one_was_sent_is_not_joined(unnumbered, make_lb):
    # 前の提出が「受け付けられたか不明」で台帳に無く、送っている間に `make lb` が初めて補った場合
    submit, row, _ = unnumbered
    rows = submit(meanwhile=lambda: make_lb(row("100", seconds_ago=20, status="complete", public_lb="0.44")))
    assert [(r["ref"], r["public_lb"]) for r in rows] == [("100", "0.44"), ("", "")]


def test_nothing_is_joined_when_an_earlier_row_can_no_longer_be_told_apart(unnumbered):
    # 送っている間に、前の行の日時が書き換わった。残った行が前の提出のものか今回のものかを決められない
    submit, row, ledger = unnumbered
    T.append_ledger(ledger, row("", seconds_ago=20))
    rows = submit(meanwhile=lambda: T.write_ledger(ledger, [row("100", seconds_ago=-5)]))
    assert [r["ref"] for r in rows] == ["100", ""]


# ---- --untracked と --allow-partial が外せる検査の範囲 -------------------------------------------------


def test_untracked_changed_file_is_not_blocked_by_the_cv_of_a_run_it_is_not_credited_to(project):
    # 再発防止: CV を結び付けない提出なのに、CV を確かめられない以前の実行のフォルダからは出せなかった
    _, run, _ = project
    record = json.loads((run / "results.json").read_text())
    edit_results(run, cv=record["cv"] | {"score": 0.25})
    assert any("0.25" in e for e in check(project, untracked=True)[0])  # 実行が書いたままのファイルは、CV が結び付く
    (run / "submission.csv").write_text("id,target\n1,0.2\n2,0.2\n3,0.2\n")
    errors, _, info = check(project, untracked=True)
    assert errors == [] and (info["exp"], info["cv"]) == ("", "")
    edit_results(run, comparable=False, not_comparable_reasons=["debug 実行", "一部の fold だけ"])
    assert any("debug 実行" in e for e in check(project, untracked=True)[0])


@pytest.mark.parametrize(
    "reasons",
    [
        ["メンバー exp001_a/000 の CV を信用できない（oof.csv の id が重複している）"],
        ["メンバー exp001_a/000 が比較対象外（一部の fold だけ）"],
        ["一部の fold だけ", "評価器が凍結後に変更されている"],
        [],
    ],
)
def test_allow_partial_excuses_only_a_run_on_part_of_the_folds(project, reasons):
    # 再発防止: 理由を問わず外れたので、確かめられないメンバーを混ぜたアンサンブルも提出できた
    _, run, _ = project
    edit_results(run, comparable=False, not_comparable_reasons=reasons)
    errors = check(project, allow_partial=True)[0]
    assert len(errors) == 1 and all(reason in errors[0] for reason in reasons)


def test_use_of_allow_partial_is_noted_in_the_ledger(project, cli):
    invoke, _, root = cli
    ledger = root / T.LEDGER_FILE
    assert invoke("--allow-partial").exit_code == 0
    assert T.read_ledger(ledger)[0]["note"] == ""  # 全 fold の実行では、使ったことにならない
    ledger.unlink()
    save_run(project[1], 0.4321, used=(0,))
    assert invoke("--allow-partial").exit_code == 0
    note = T.read_ledger(ledger)[0]["note"]
    assert "--allow-partial" in note and "一部の fold だけ" in note


@pytest.mark.parametrize("content", ["{broken", "[]", '{"cv": []}', '{"comparable": "yes"}'])
@pytest.mark.parametrize("with_run", [False, True])
def test_damaged_results_json_is_reported_as_an_error(project, content, with_run):
    # 再発防止: 壊れた記録を読むと例外で落ち、提出しない理由が表示されなかった
    _, run, _ = project
    (run / "results.json").write_text(content)
    errors = check(project, **({"run": run} if with_run else {}))[0]
    assert len(errors) == 1 and "results.json を読めません" in errors[0] and str(run) in errors[0]


def test_untracked_does_not_excuse_a_damaged_results_json(project, cli):
    invoke, calls, root = cli
    (project[1] / "results.json").write_text("{broken")
    errors, warnings, _ = check(project, untracked=True)
    assert len(errors) == 1 and "results.json を読めません" in errors[0]
    assert not any("results.json の無いファイル" in w for w in warnings)
    result = invoke("--untracked")
    assert result.exit_code == 2 and "results.json を読めません" in result.output
    assert not calls and not (root / T.LEDGER_FILE).exists()


# 事前検査が頼っている項目。壊れていたら、提出を通してはいけない
CHECKED_FIELDS = (
    "comparable",
    "cv",
    "cv.score",
    "cv.fold_scores",
    "cv.fold_mean",
    "cv.fold_std",
    "cv.used_folds",
    "cv.all_folds",
    "cv.n_rows",
    "cv.n_scored",
    "cv.target_dtype",
    "folds",
    "folds.fingerprint",
    "target",
    "target.fingerprint",
    "oof",
    "oof.sha256",
    "submission",
    "submission.sha256",
)


def test_no_damaged_field_of_results_json_crashes_or_slips_through_the_preflight(project, cli, damaged_copies):
    # 再発防止: ハッシュの欄が文字列でない記録で、事前検査が TypeError で落ちた（項目を1つずつ壊して確かめる）。
    # cv.score が数値でない記録では、事前検査がエラーを返したのに、CLI が理由を表示する前に例外で落ちて、
    # 終了コードが「受け付けられたか不明」の 1 になった
    invoke, sent, _ = cli
    _, run, _ = project
    good = json.loads((run / "results.json").read_text())
    assert check(project)[0] == [] and set(CHECKED_FIELDS) <= {name for name, _, _ in damaged_copies(good)}
    crashed, slipped, wrong = [], [], []
    for name, value, damaged in damaged_copies(good):
        (run / "results.json").write_text(json.dumps(damaged))
        try:
            errors = check(project)[0]
        except Exception as exc:  # 例外の種類を問わず、落ちたこと自体が不具合
            crashed.append(f"{name} = {value}: {type(exc).__name__}: {exc}")
            continue
        if name in CHECKED_FIELDS and not errors:
            slipped.append(f"{name} = {value}")
        dry_run = CliRunner().invoke(T.main, [str(run / "submission.csv"), "-m", "baseline"])
        assert sent == [], (name, value)
        for mode, done in (("dry-run", dry_run), ("--execute", invoke())):
            if not isinstance(done.exception, SystemExit | None):
                crashed.append(f"{mode}: {name} = {value}: {done.exception!r}")
            elif done.exit_code != (2 if errors else 0) or not all(error in done.output for error in errors):
                wrong.append(f"{mode}: {name} = {value}: 終了コード {done.exit_code}、エラー {errors}")
        if bool(sent) == bool(errors):
            wrong.append(f"{name} = {value}: 送った回数 {len(sent)}、エラー {errors}")
        sent.clear()
    assert crashed == []
    assert slipped == []
    assert wrong == []


def test_ledger_names_come_from_the_run_folder_like_the_results_table(project, monkeypatch):
    # 再発防止: 改名して残した古い実行（中の exp_name は改名前のまま）の LB が、同じ名前の新しい実行に付いた
    root, old, comp = project
    kept = old.with_name("000_before_fix")
    old.rename(kept)
    warnings = check(project, file=kept / "submission.csv")[1]
    assert any("exp001_x/000 " in w and "exp001_x/000_before_fix" in w for w in warnings)
    monkeypatch.setattr(T.C, "project_root", lambda: root)
    monkeypatch.setattr(T.C, "load_competition", lambda _root=None: comp)
    monkeypatch.setattr(T, "remaining_from_kaggle", lambda slug: 2)
    monkeypatch.setattr(T, "_run_streaming", lambda args, on_line=None: (0, "Submission ref: 777\n"))
    result = CliRunner().invoke(T.main, [str(kept / "submission.csv"), "-m", "baseline", "--execute"])
    assert result.exit_code == 0, result.output
    row = T.read_ledger(root / T.LEDGER_FILE)[0]
    assert (row["exp"], row["run"]) == ("exp001_x", "000_before_fix")


@pytest.mark.parametrize("state", [None, "x", ""])
def test_a_run_with_no_recorded_evaluator_state_gets_a_warning(project, state):
    _, run, _ = project
    edit_results(run, evaluator={} if state is None else {"status": state})
    errors, warnings, _ = check(project)
    assert errors == [] and any("評価器の状態" in w and "記録" in w for w in warnings)


def test_a_debug_run_relabelled_as_comparable_is_refused(project):
    # 再発防止: debug の実行の comparable だけを true に変えた記録が、事前検査を通った
    _, run, _ = project
    edit_results(run, debug=True)
    for args in ({}, {"allow_partial": True}):
        errors = check(project, **args)[0]
        assert len(errors) == 1 and "debug 実行" in errors[0], (args, errors)


def test_a_run_trained_before_a_validation_condition_was_written_is_refused(project, monkeypatch):
    # 再発防止: group の列を書く前に、group を無視して学習した実行を提出できた
    root, _, _ = project
    monkeypatch.setattr(C, "project_root", lambda: root)
    (root / "competition").mkdir()
    (root / "competition" / "competition.toml").write_text('[validation]\ngroup_column = "patient"\n')
    errors = check(project)[0]
    assert len(errors) == 1 and "group_column" in errors[0]


@pytest.mark.parametrize(
    "state",
    [
        {"evaluator": {"status": "changed", "generation": 1}},
        {"folds": {"fingerprint": "x", "n_table": 9}},
    ],
)
def test_allow_partial_does_not_excuse_what_the_record_itself_shows(project, state):
    # 再発防止: 理由の欄に debug だけを書いた記録は、評価器が変更されていても --allow-partial で通った。
    # 外せるかどうかは、書かれた理由だけでなく、記録の状態から分かる理由でも決める
    _, run, _ = project
    edit_results(run, comparable=False, not_comparable_reasons=["debug 実行"], debug=True, **state)
    errors = check(project, allow_partial=True)[0]
    assert errors and "--allow-partial では外せません" in errors[0]
