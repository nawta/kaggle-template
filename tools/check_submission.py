"""提出の採点状況を確認し、提出台帳（docs/submissions.csv）にスコアを書き戻す。

設計ドキュメント: docs/agentic_kaggle.md（「提出の手順」）
関連: tools/submit.py（台帳に pending で記録する）, tools/collect_results.py（CV と LB を並べる）,
      tests/test_check_submission.py

使い方（リポジトリのルートで）:
  python -m tools.check_submission                 # 最新の提出を表示し、台帳を更新
  python -m tools.check_submission --watch         # 採点が終わるまで待つ
  python -m tools.check_submission titanic         # コンペを指定

Kaggle にあって台帳に無い提出（画面から出したもの、記録の前にツールが止められたもの）は、行を足す。

以前の版は Python API のオブジェクト属性（publicScore など）を直接読んでいたが、
SDK の更新で属性名と状態の型が変わったため、CLI の JSON 出力を読む形に書き直した。
"""

from __future__ import annotations

import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

import click

from tools import _kaggle as K
from tools.submit import LEDGER_COLUMNS, LEDGER_FILE, ledger_lock, parse_message, read_ledger, write_ledger
from utils import competition as C

PAGE_SIZE = 100  # 既定の 20 件だと、少し前の提出が台帳と突き合わせられない
MATCH_WINDOW_SEC = 1800  # ref が無い行をメッセージで対応づけるときに許す時刻のずれ
MAX_WAIT_SEC = 12 * 60 * 60  # 採点待ちの上限（ノートブックの最長実行時間）
MAX_FETCH_FAILURES = 5  # 採点待ちの間に許す、連続した問い合わせ失敗の回数
BACKFILL_NOTE = "Kaggle の提出一覧から補った行"


def normalize_submission(record: dict) -> dict:
    """CLI/API の1件分を、表記の揺れを吸収した dict にする。"""
    return {
        "ref": str(K.pick(record, "ref", "id", default="")),
        "file": str(K.pick(record, "fileName", "file_name", default="")),
        "date": str(K.pick(record, "date", "submittedAt", "submitted_at", default="")),
        "description": str(K.pick(record, "description", "message", default="")),
        "status": K.normalize_status(K.pick(record, "status", default="")),
        "public": K.to_float(K.pick(record, "publicScore", "public_score")),
        "private": K.to_float(K.pick(record, "privateScore", "private_score")),
    }


def fetch_submissions(slug: str) -> list[dict]:
    """提出一覧を新しい順に取得する。"""
    base = ["competitions", "submissions", slug, "--format", "json"]
    out = K.run_kaggle([*base, "--page-size", str(PAGE_SIZE)], timeout=120)
    if out.returncode != 0:
        # --page-size が使えない版や、件数の上限に掛かったときは既定の件数で取り直す
        out = K.run_kaggle(base, timeout=120)
    if out.returncode != 0:
        raise K.KaggleCliError(f"提出一覧を取得できません: {out.stderr.strip() or out.stdout.strip()}")
    if "No submissions found" in out.stdout:
        return []
    payload = K.parse_json_output(out.stdout)
    if isinstance(payload, dict):
        payload = payload.get("submissions", [])
    return [normalize_submission(item) for item in payload if isinstance(item, dict)]


def _parse_time(text: str) -> datetime | None:
    try:
        stamp = datetime.fromisoformat(str(text).replace("Z", "+00:00").replace(" ", "T"))
    except ValueError:
        return None
    return stamp if stamp.tzinfo else stamp.replace(tzinfo=UTC)


def _score_columns(sub: dict) -> dict:
    return {
        "ref": sub["ref"],
        "status": sub["status"],
        "public_lb": "" if sub["public"] is None else repr(sub["public"]),
        "private_lb": "" if sub["private"] is None else repr(sub["private"]),
    }


def update_ledger_rows(rows: list[dict], submissions: list[dict], competition: str) -> int:
    """台帳の行に状態とスコアを書き戻す。更新した行数を返す。

    ref が一致する提出を優先する。ref が空の行は「メッセージが同じで、提出時刻の差が
    MATCH_WINDOW_SEC 以内」の提出のうち最も近いものに対応づける（同じメッセージで別の日に
    出した提出のスコアを、取り違えて書き込まないため）。
    """
    by_ref = {s["ref"]: s for s in submissions if s["ref"]}
    claimed = {r["ref"] for r in rows if r.get("ref")}
    updated = 0
    for row in rows:
        if row.get("competition") != competition:
            continue
        match = by_ref.get(row.get("ref", ""))
        if match is None and not row.get("ref"):
            row_time = _parse_time(row.get("submitted_at", ""))
            near: list[tuple[float, dict]] = []
            for sub in submissions:
                when = _parse_time(sub["date"])
                if row_time is None or when is None or sub["ref"] in claimed:
                    continue
                gap = abs((when - row_time).total_seconds())
                if sub["description"] == row.get("message") and gap <= MATCH_WINDOW_SEC:
                    near.append((gap, sub))
            if near:
                match = min(near, key=lambda item: item[0])[1]
                claimed.add(match["ref"])
        if match is None:
            continue
        new = _score_columns(match)
        if any(str(row.get(key, "")) != value for key, value in new.items()):
            row.update(new)
            updated += 1
    return updated


def backfill_ledger_rows(rows: list[dict], submissions: list[dict], competition: str) -> int:
    """Kaggle にあって台帳に無い提出を、台帳の行として足す。足した行数を返す。

    画面から出した提出や、記録の前にツールが止められた提出も、使った提出枠として数えるため。
    ref の無い行を既存の提出に対応づけたあと（update_ledger_rows のあと）に呼ぶ。
    """
    known = {r["ref"] for r in rows}
    missing = [s for s in reversed(submissions) if s["ref"] and s["ref"] not in known]  # 古い順に足す
    for sub in missing:
        when = _parse_time(sub["date"])
        rows.append(
            dict.fromkeys(LEDGER_COLUMNS, "")
            | parse_message(sub["description"])
            | _score_columns(sub)
            | {
                "submitted_at": when.astimezone(UTC).isoformat(timespec="seconds") if when else sub["date"],
                "competition": competition,
                "file": sub["file"],
                "message": sub["description"],
                "note": BACKFILL_NOTE,
            }
        )
    return len(missing)


def find_submission(submissions: list[dict], ref: str) -> dict | None:
    """ref の提出を返す。ref が空なら最新の提出。"""
    if not ref:
        return submissions[0] if submissions else None
    return next((s for s in submissions if s["ref"] == str(ref)), None)


def wait_for_score(
    slug: str,
    ref: str,
    *,
    timeout: float,
    interval: float = 60,
    sleep=time.sleep,
    clock=time.monotonic,
) -> tuple[dict | None, list[dict]]:
    """提出（ref が空なら最新の提出）の採点が終わるまで待つ。

    戻り値は (採点が終わった提出、時間切れなら None, 最後に取得した提出一覧)。
    待っている間の一時的な問い合わせ失敗は MAX_FETCH_FAILURES 回まで続けて許す。
    """
    started = clock()
    failures = 0
    submissions: list[dict] = []
    while True:
        try:
            submissions = fetch_submissions(slug)
            failures = 0
        except (K.KaggleCliError, subprocess.SubprocessError, OSError):
            failures += 1
            if failures >= MAX_FETCH_FAILURES:
                raise
        current = find_submission(submissions, ref)
        if current is not None and current["status"] != "pending":
            return current, submissions
        if not ref and not submissions and failures == 0:
            return None, submissions  # 提出が1件も無い。待っても変わらない
        waited = clock() - started
        if waited >= timeout:
            return None, submissions
        click.echo(f"採点中… {int(waited / 60)} 分経過")
        sleep(min(max(interval, 5), max(timeout - waited, 1)))


def _show(submissions: list[dict], limit: int) -> None:
    for sub in submissions[:limit]:
        score = "-" if sub["public"] is None else f"{sub['public']:.6g}"
        click.echo(f"{sub['date'][:19]:19}  {sub['status']:8}  LB {score:>9}  {sub['description'][:70]}")


@click.command()
@click.argument("competition", required=False)
@click.option("--watch", is_flag=True, help="最新の提出の採点が終わるまで待つ")
@click.option("--interval", "-i", default=60, show_default=True, help="--watch の確認間隔（秒）")
@click.option("--limit", default=5, show_default=True, help="表示する件数")
@click.option("--no-update", is_flag=True, help="台帳を更新しない")
def main(competition: str | None, watch: bool, interval: int, limit: int, no_update: bool) -> None:
    root: Path = C.project_root()
    try:
        slug = competition or C.load_competition(root).get("slug") or ""
    except C.CompetitionError as exc:
        click.echo(f"エラー: {exc}", err=True)
        sys.exit(2)
    if not slug:
        click.echo("エラー: コンペの slug を引数か competition/competition.toml で指定してください", err=True)
        sys.exit(2)

    try:
        if watch:
            _, submissions = wait_for_score(slug, "", timeout=MAX_WAIT_SEC, interval=interval)
        else:
            submissions = fetch_submissions(slug)
    except (K.KaggleCliError, subprocess.SubprocessError, OSError) as exc:
        click.echo(f"エラー: {exc}", err=True)
        sys.exit(1)
    if not submissions:
        click.echo("提出がまだありません")
        return

    _show(submissions, limit)
    if no_update:
        return
    ledger = root / LEDGER_FILE
    with ledger_lock(ledger):  # 提出（tools.submit）と同時に走っても、互いの変更を消さない
        rows = read_ledger(ledger)
        changed = update_ledger_rows(rows, submissions, slug)
        added = backfill_ledger_rows(rows, submissions, slug)
        if changed or added:
            write_ledger(ledger, rows)
    if changed:
        click.echo(f"台帳を {changed} 行更新しました。`make results` で docs/experiments.md に反映できます")
    if added:
        click.echo(
            f"注意: 台帳に無い提出が {added} 件あったので、行を足しました（tools/submit.py で記録されなかったもの）"
        )
    unnumbered = sum(1 for s in submissions if not s["ref"])
    if unnumbered:
        click.echo(f"注意: 番号（ref）を読めない提出が {unnumbered} 件あり、台帳に足していません")


if __name__ == "__main__":
    main()
