from datetime import UTC, datetime
from types import SimpleNamespace

import pytest
from click.testing import CliRunner

from tools import _kaggle as K
from tools import check_submission as T
from tools import submit


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("complete", "complete"),
        ("SubmissionStatus.COMPLETE", "complete"),
        ("COMPLETE", "complete"),
        ("SubmissionStatus.PENDING", "pending"),
        ("pending", "pending"),
        ("", "pending"),
        (None, "pending"),
        ("SubmissionStatus.ERROR", "error"),
        ("error", "error"),
    ],
)
def test_status_spellings_are_normalised(raw, expected):
    assert K.normalize_status(raw) == expected


def test_old_and_new_field_names_are_both_read():
    old = {
        "ref": 11,
        "fileName": "sub.csv",
        "date": "2027-01-10 01:02:03",
        "description": "a",
        "status": "complete",
        "publicScore": "0.81",
        "privateScore": "",
    }
    new = {
        "ref": 12,
        "file_name": "sub.csv",
        "date": "2027-01-10T01:02:03Z",
        "description": "b",
        "status": "SubmissionStatus.PENDING",
        "public_score": None,
    }
    a, b = T.normalize_submission(old), T.normalize_submission(new)
    assert (a["ref"], a["status"], a["public"], a["private"]) == ("11", "complete", 0.81, None)
    assert (b["ref"], b["status"], b["public"]) == ("12", "pending", None)


def test_json_is_found_inside_noisy_cli_output():
    assert K.parse_json_output('Using competition: demo\n[{"ref": 1}]\nNext page token: x') == [{"ref": 1}]
    assert K.parse_json_output('{"numAllowedNow": 3}') == {"numAllowedNow": 3}
    with pytest.raises(K.KaggleCliError):
        K.parse_json_output("403 Forbidden")


def test_fetch_parses_cli_output_and_reports_failures(monkeypatch):
    out = SimpleNamespace(
        returncode=0,
        stdout='[{"ref": 5, "status": "complete", "publicScore": 0.5, "description": "m", "date": "2027-01-10"}]',
        stderr="",
    )
    monkeypatch.setattr(K, "run_kaggle", lambda args, timeout=None: out)
    assert T.fetch_submissions("demo")[0]["public"] == 0.5
    monkeypatch.setattr(
        K,
        "run_kaggle",
        lambda args, timeout=None: SimpleNamespace(returncode=0, stdout="No submissions found\n", stderr=""),
    )
    assert T.fetch_submissions("demo") == []
    monkeypatch.setattr(
        K, "run_kaggle", lambda args, timeout=None: SimpleNamespace(returncode=1, stdout="", stderr="401 Unauthorized")
    )
    with pytest.raises(K.KaggleCliError, match="401"):
        T.fetch_submissions("demo")


def sub(ref, description, date, status="complete", public=0.5):
    return {
        "ref": ref,
        "file": "",
        "date": date,
        "description": description,
        "status": status,
        "public": public,
        "private": None,
    }


def test_ledger_rows_are_matched_by_ref_first():
    rows = [
        {
            "competition": "demo",
            "ref": "2",
            "message": "x",
            "submitted_at": "2027-01-10T00:00:00+00:00",
            "status": "pending",
            "public_lb": "",
            "private_lb": "",
        }
    ]
    changed = T.update_ledger_rows(
        rows, [sub("1", "x", "2027-01-10T00:00:01Z", public=0.1), sub("2", "other", "2027-01-09", public=0.9)], "demo"
    )
    assert changed == 1 and rows[0]["public_lb"] == "0.9" and rows[0]["status"] == "complete"


def test_rows_without_ref_fall_back_to_message_and_nearest_time():
    rows = [
        {
            "competition": "demo",
            "ref": "",
            "message": "same",
            "submitted_at": "2027-01-10T10:00:00+00:00",
            "status": "pending",
            "public_lb": "",
            "private_lb": "",
        },
        {
            "competition": "demo",
            "ref": "",
            "message": "same",
            "submitted_at": "2027-01-10T12:00:00+00:00",
            "status": "pending",
            "public_lb": "",
            "private_lb": "",
        },
    ]
    subs = [sub("8", "same", "2027-01-10T12:00:05Z", public=0.8), sub("7", "same", "2027-01-10T10:00:05Z", public=0.7)]
    assert T.update_ledger_rows(rows, subs, "demo") == 2
    assert [r["ref"] for r in rows] == ["7", "8"]
    assert [r["public_lb"] for r in rows] == ["0.7", "0.8"]


def test_other_competitions_and_unmatched_rows_are_left_alone():
    rows = [
        {
            "competition": "other",
            "ref": "1",
            "message": "m",
            "submitted_at": "",
            "status": "pending",
            "public_lb": "",
            "private_lb": "",
        },
        {
            "competition": "demo",
            "ref": "",
            "message": "no match",
            "submitted_at": "",
            "status": "pending",
            "public_lb": "",
            "private_lb": "",
        },
    ]
    assert T.update_ledger_rows(rows, [sub("1", "m", "2027-01-10")], "demo") == 0
    assert rows[0]["status"] == "pending"


def test_second_update_with_the_same_data_changes_nothing():
    rows = [
        {
            "competition": "demo",
            "ref": "1",
            "message": "m",
            "submitted_at": "",
            "status": "pending",
            "public_lb": "",
            "private_lb": "",
        }
    ]
    subs = [sub("1", "m", "2027-01-10", status="pending", public=None)]
    assert T.update_ledger_rows(rows, subs, "demo") == 0
    subs[0].update(status="complete", public=0.25)
    assert T.update_ledger_rows(rows, subs, "demo") == 1
    assert T.update_ledger_rows(rows, subs, "demo") == 0


def test_same_message_on_another_day_is_not_matched():
    # 同じメッセージで別の日に出した提出のスコアを、ref の無い行に書き込まない
    row = {
        "competition": "demo",
        "ref": "",
        "message": "baseline",
        "submitted_at": "2027-01-10T10:00:00+00:00",
        "status": "pending",
        "public_lb": "",
        "private_lb": "",
    }
    far = [sub("5", "baseline", "2027-01-08T10:00:00Z", public=0.99)]
    assert T.update_ledger_rows([row], far, "demo") == 0 and row["public_lb"] == ""
    undated = [sub("6", "baseline", "", public=0.99)]  # 時刻が分からない提出とは対応づけない
    assert T.update_ledger_rows([row], undated, "demo") == 0
    near = [sub("7", "baseline", "2027-01-10 10:20:00", public=0.7)]  # 30 分以内
    assert T.update_ledger_rows([row], near, "demo") == 1 and (row["ref"], row["public_lb"]) == ("7", "0.7")


def test_fetch_asks_for_more_rows_and_falls_back_when_that_is_refused(monkeypatch):
    calls = []

    def fake(args, timeout=None):
        calls.append(args)
        if "--page-size" in args:
            return SimpleNamespace(returncode=2, stdout="", stderr="unrecognized arguments: --page-size")
        return SimpleNamespace(returncode=0, stdout='[{"ref": 5, "status": "complete"}]', stderr="")

    monkeypatch.setattr(K, "run_kaggle", fake)
    assert [s["ref"] for s in T.fetch_submissions("demo")] == ["5"]
    assert "--page-size" in calls[0] and "--page-size" not in calls[1]


def make_clock():
    now = {"t": 0.0}

    def sleep(seconds):
        now["t"] += seconds

    return (lambda: now["t"]), sleep


def test_wait_returns_when_the_named_submission_is_scored(monkeypatch):
    clock, sleep = make_clock()
    answers = [
        [sub("9", "newer", "2027-01-10", status="complete")],  # まだ一覧に出ていない
        [sub("10", "mine", "2027-01-10", status="pending", public=None), sub("9", "newer", "2027-01-10")],
        [sub("10", "mine", "2027-01-10", status="complete", public=0.6)],
    ]
    monkeypatch.setattr(T, "fetch_submissions", lambda slug: answers.pop(0))
    final, listed = T.wait_for_score("demo", "10", timeout=600, interval=30, sleep=sleep, clock=clock)
    assert final["ref"] == "10" and final["public"] == 0.6 and listed[0]["ref"] == "10"
    assert clock() == 60 and answers == []


def test_wait_gives_up_at_the_timeout_and_tolerates_brief_outages(monkeypatch):
    clock, sleep = make_clock()
    monkeypatch.setattr(T, "fetch_submissions", lambda slug: [sub("10", "mine", "", status="pending", public=None)])
    final, listed = T.wait_for_score("demo", "10", timeout=100, interval=30, sleep=sleep, clock=clock)
    assert final is None and listed[0]["status"] == "pending" and clock() >= 100

    clock, sleep = make_clock()
    script = [K.KaggleCliError("一時的な失敗"), K.KaggleCliError("一時的な失敗"), [sub("10", "mine", "", public=0.4)]]

    def flaky(slug):
        item = script.pop(0)
        if isinstance(item, Exception):
            raise item
        return item

    monkeypatch.setattr(T, "fetch_submissions", flaky)
    final, _ = T.wait_for_score("demo", "10", timeout=600, interval=30, sleep=sleep, clock=clock)
    assert final["public"] == 0.4

    def down(slug):
        raise K.KaggleCliError("ずっと失敗")

    monkeypatch.setattr(T, "fetch_submissions", down)
    with pytest.raises(K.KaggleCliError):
        T.wait_for_score("demo", "10", timeout=10_000, interval=30, sleep=sleep, clock=clock)


def test_watch_without_any_submission_returns_at_once(monkeypatch):
    clock, sleep = make_clock()
    monkeypatch.setattr(T, "fetch_submissions", lambda slug: [])
    assert T.wait_for_score("demo", "", timeout=600, sleep=sleep, clock=clock) == (None, [])
    assert clock() == 0


@pytest.fixture
def lb(tmp_path, monkeypatch):
    """`make lb` を、渡した提出一覧で実行する。"""
    monkeypatch.setattr(T.C, "project_root", lambda: tmp_path)

    def invoke(submissions, *extra):
        monkeypatch.setattr(T, "fetch_submissions", lambda slug: submissions)
        result = CliRunner().invoke(T.main, ["demo", *extra])
        assert result.exit_code == 0, (result.output, result.exception)
        return result.output, submit.read_ledger(tmp_path / submit.LEDGER_FILE)

    return invoke


def test_submission_missing_from_the_ledger_is_added_once(lb):
    # 再発防止: 台帳に無い提出は件数を表示するだけで、今日の提出数に数えられないままだった
    cv = 0.123456789012  # 台帳の CV と実験の CV は有効数字 12 桁で比べる。桁が落ちると LB が結び付かない
    message = submit.compose_message("lr | 下げた", {"exp": "expA00_x", "run": "001_seed=1", "cv": cv})
    listed = [
        sub("9", message, "2027-01-10T11:00:00.123Z", public=0.4),
        sub("8", "画面から提出", "2027-01-10 09:00:00", status="pending", public=None),
    ]
    output, rows = lb(listed)
    assert "2 件" in output
    first = next(row for row in rows if row["ref"] == "9")
    assert (first["exp"], first["run"], float(first["cv"])) == ("expA00_x", "001_seed=1", cv)
    assert (first["message"], first["status"], first["public_lb"]) == (message, "complete", "0.4")
    second = next(row for row in rows if row["ref"] == "8")
    assert (second["exp"], second["run"], second["cv"], second["public_lb"]) == ("", "", "", "")
    assert all("補" in row["note"] for row in rows)
    assert submit.submissions_today(rows, "demo", datetime(2027, 1, 10, 12, tzinfo=UTC)) == 2
    assert lb(listed)[1] == rows  # もう一度実行しても増えない


def test_recorded_submissions_are_updated_and_not_added_again(lb, tmp_path):
    # ref の無い行（番号を読めなかった提出）は、先にメッセージと時刻で対応づける。足すのはそのあと
    ledger = tmp_path / submit.LEDGER_FILE
    stamp = "2027-01-10T10:00:00+00:00"
    submit.append_ledger(ledger, {"submitted_at": stamp, "competition": "demo", "message": "m", "ref": ""})
    _, rows = lb([sub("7", "m", "2027-01-10T10:00:05Z", public=0.7)])
    assert [(row["ref"], row["public_lb"], row["note"]) for row in rows] == [("7", "0.7", "")]


def test_submission_without_a_number_is_reported_and_not_added(lb):
    # 番号が無いと、次に実行したときに同じ提出だと分からず、行が増え続ける。足さずに知らせる
    output, rows = lb([sub("", "m", "2027-01-10T11:00:00Z")])
    assert rows == [] and "1 件" in output and "ref" in output


def test_ledger_with_a_broken_header_is_reported_and_not_rewritten(tmp_path, monkeypatch):
    # 再発防止: 1行目がマージの印の台帳に書き戻すと、いまある行の列が捨てられた
    ledger = tmp_path / submit.LEDGER_FILE
    submit.append_ledger(ledger, {"submitted_at": "2027-01-10T10:00:00+00:00", "competition": "demo", "ref": "7"})
    broken = "<<<<<<< HEAD\n" + ledger.read_text(encoding="utf-8")
    ledger.write_text(broken, encoding="utf-8")
    monkeypatch.setattr(T.C, "project_root", lambda: tmp_path)
    monkeypatch.setattr(T, "fetch_submissions", lambda slug: [sub("9", "m", "2027-01-10T11:00:00Z")])
    result = CliRunner().invoke(T.main, ["demo"])
    assert result.exit_code == 1 and "見出し" in result.output and "<<<<<<< HEAD" in result.output
    assert ledger.read_text(encoding="utf-8") == broken


def test_no_update_leaves_the_ledger_alone(lb, tmp_path):
    lb([sub("9", "m", "2027-01-10T11:00:00Z")], "--no-update")
    assert not (tmp_path / submit.LEDGER_FILE).exists()


def test_a_misspelled_setting_stops_the_status_check_with_its_name(tmp_path, monkeypatch):
    # 再発防止: 設定の綴り間違いで、理由の前にトレースバックが出た
    (tmp_path / "competition").mkdir()
    (tmp_path / "competition" / "competition.toml").write_text('slug = "demo"\n[validation]\ngroup_col = "g"\n')
    monkeypatch.setattr(T.C, "project_root", lambda: tmp_path)
    monkeypatch.setattr(T, "fetch_submissions", lambda slug: pytest.fail("Kaggle に問い合わせてはいけない"))
    result = CliRunner().invoke(T.main, [])
    assert result.exit_code == 2 and not isinstance(result.exception, T.C.CompetitionError)
    assert "group_col" in result.output
