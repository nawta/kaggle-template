"""提出の事前検査と実行。既定は dry-run（何も送らない）。

設計ドキュメント: docs/agentic_kaggle.md（「提出の手順」）
関連: utils/submission.py（形式検査）, utils/competition.py（コンペ情報）, utils/artifacts.py（実行の記録）,
      tools/collect_results.py（CV の計算し直し）,
      tools/check_submission.py（スコアの取得と台帳の更新）, tests/test_submit.py

使い方（リポジトリのルートで）:
  # 1. 事前検査だけ（既定）。形式・残り提出枠・CV の出どころを確認する
  python -m tools.submit output/experiments/exp001_x/000/submission.csv -m "baseline"
  # 2. 人間が内容を確認してから、実際に提出する
  python -m tools.submit output/experiments/exp001_x/000/submission.csv -m "baseline" --execute
  # コードコンペ（ノートブックの出力を提出）。--run は、推論に使った学習の実行
  python -m tools.submit submission.csv -m "v3" --kernel nawta/my-inference --kernel-version 3 --run output/experiments/exp001_x/001 --execute
  # 実行のフォルダの外に写したファイルは、元の実行を --run で指す
  python -m tools.submit output/post/submission.csv -m "baseline" --run output/experiments/exp001_x/001

提出ファイルは、元の実行が書いた submission.csv と同じ内容でなければならない（results.json に残した
ハッシュと照合する）。別のモデルの LB が、その実行の CV と並ぶのを防ぐため。後処理したファイルなど、
内容の違うものを出すときは --untracked を付ける（LB はどの実行にも結び付かない）。

提出枠は1日数回しかなく、取り消せない。エージェントは dry-run までを行い、
`--execute` は人間の承認を得てから実行する（Claude Code では .claude/hooks/guard_bash.py が
`--execute` 付きの実行の前に確認を挟む）。

提出が受け付けられたら（kaggle CLI が `Submission ref:` を出したら）、その時点で台帳に記録する。
採点待ち（--wait）は kaggle CLI に任せず、台帳に記録したあとでこのツールが状態を問い合わせる
（CLI の --wait は採点エラーや時間切れで非ゼロ終了するので、提出済みなのに記録が残らない事故になる）。

記録は、その行を読んだ瞬間に行う（CLI の終了を待たない）。受け付けられたあとでこのプロセスが
止められても（外側の timeout、出力先のパイプが閉じる、など）、使った提出枠が台帳から漏れないようにするため。

`--execute` は、残り枠の確認から記録までをコンペごとのロックの中で行う（submit_lock）。同時に始めた2つの提出が、
同じ残り枠を見て両方とも送るのを防ぐため。採点待ちはロックの外で行う。

終了コード: 0 正常 / 1 提出を確認できない（受け付けられたかは不明） / 2 提出していない（事前検査で不合格、設定を読めない、
            ロックを取れない） / 3 提出済みだが採点がエラー / 4 提出済みだが台帳に記録できなかった（make lb で補う） /
            124 採点待ちが時間切れ
"""

from __future__ import annotations

import contextlib
import csv
import os
import re
import subprocess
import sys
import tempfile
from collections import Counter
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import NoReturn

import click

from tools import _kaggle as K
from utils import competition as C
from utils import submission as S
from utils.artifacts import RESULTS_FILE, file_sha256, load_results, record_state_reasons

LEDGER_FILE = "docs/submissions.csv"
LEDGER_COLUMNS = [
    "submitted_at",
    "competition",
    "exp",
    "run",
    "file",
    "message",
    "cv",
    "public_lb",
    "private_lb",
    "status",
    "ref",
    "kernel",
    "note",
]
KEPT_COLUMNS = ("submitted_at", "status", "public_lb", "private_lb")  # 先に補われた行にあれば、上書きしない
IDENTITY = ("submitted_at", "competition", "message")
CLOCK_SKEW = timedelta(minutes=1)  # 手元より Kaggle の時計が進んでいるときに許す幅
PARTIAL_REASONS = {"debug 実行", "一部の fold だけ"}  # --allow-partial で外せる理由（utils/artifacts.py が書く文言）
REQUIRED_COLUMNS = ("submitted_at", "competition", "ref")  # 無いと、今日の提出数も同じ提出かどうかも分からない


class LedgerError(click.ClickException):
    """提出台帳を読めない。0 件として続けると、使った提出枠を見落とす。"""


# ---- 提出台帳 -----------------------------------------------------------------


def read_ledger(path: Path) -> list[dict]:
    """提出台帳を読む。表計算ソフトが付けた BOM は外し、人が足した列はそのまま保つ。

    1行目が見出しでなければ LedgerError（全部の行の列がずれて、書き戻すと中身が消える）。
    """
    if not path.exists():
        return []
    rows = []
    with path.open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        header = reader.fieldnames or []
        missing = [col for col in REQUIRED_COLUMNS if col not in header]
        if missing:
            raise LedgerError(
                f"台帳 {path} の1行目が見出しではありません（足りない列 {missing}。いまの1行目 {','.join(header)[:80]!r}）。"
                "マージの印や区切り文字の変化がないかを確かめて、見出しの行を直してください"
            )
        for raw in reader:
            row = {col: "" for col in LEDGER_COLUMNS}
            row.update({key: value or "" for key, value in raw.items() if isinstance(key, str)})
            rows.append(row)
    return rows


def write_ledger(path: Path, rows: list[dict]) -> None:
    """提出台帳を書く。途中で落ちても台帳が壊れないよう、別名で書いてから置き換える。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    extras: list[str] = []
    for row in rows:
        extras += [col for col in row if col not in LEDGER_COLUMNS and col not in extras]
    columns = [*LEDGER_COLUMNS, *extras]
    # 一時ファイルの名前は毎回変える（同時に書く2つのプロセスが、同じ一時ファイルを取り合わないように）
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=path.name + ".", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=columns, lineterminator="\n")
            writer.writeheader()
            for row in rows:
                writer.writerow({col: row.get(col, "") for col in columns})
        os.replace(tmp, path)
    except BaseException:
        with contextlib.suppress(OSError):
            os.unlink(tmp)
        raise


@contextlib.contextmanager
def ledger_lock(path: Path):
    """台帳の「読んで、直して、書く」を、他のプロセスと重ならないようにする。

    提出（tools.submit）と採点の確認（tools.check_submission）が同時に走ると、片方の変更が
    もう片方の書き込みで消えるため。台帳のあるフォルダをロックする（ロック用のファイルは作らない）。
    ロックの無い環境（Windows など）では、そのまま進む。
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    fd = None
    try:
        import fcntl

        fd = os.open(path.parent, os.O_RDONLY)
        fcntl.flock(fd, fcntl.LOCK_EX)
    except (ImportError, OSError):
        pass
    try:
        yield
    finally:
        if fd is not None:
            os.close(fd)  # 閉じるとロックも外れる


def _locked(path: Path):
    """path をロックして、開いたファイルを返す（閉じるとロックも外れる）。先に取った提出があれば、終わるのを待つ。"""
    import fcntl

    path.parent.mkdir(parents=True, exist_ok=True)
    handle = path.open("a")
    try:
        fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        say("別の提出が進行中です。終わるのを待ってから、残り枠を確かめ直します")
        fcntl.flock(handle, fcntl.LOCK_EX)
    return handle


@contextlib.contextmanager
def submit_lock(root: Path, slug: str):
    """同じコンペへの提出を、1つずつ進める。先に始めた提出があれば、終わるのを待つ。

    台帳のロック（ledger_lock）は1回の読み書きだけを守る。こちらは、残り枠の確認・送信・記録をまとめて守る。
    ロックは OS がプロセスの終了時に外すので、残ったファイルは消さなくてよい。
    ロックを取れなければ、送らずに終わる（重なった提出を防げないため）。
    """
    path = root / "output" / f".submit-{re.sub(r'[^A-Za-z0-9-]', '_', slug)}.lock"
    try:
        handle = _locked(path)
    except ImportError:
        say("警告: この環境ではロックを使えません。同時に別の提出を実行しないでください", err=True)
        yield
        return
    except OSError as exc:
        refuse(
            f"提出が重ならないようにするロックを取れません（{exc}）。output/ に書き込めて、"
            f"ロックを使えるファイルシステム（手元のディスクなど）にあるかを確かめてください: {path}"
        )
    with handle:
        yield


def append_ledger(path: Path, row: dict) -> None:
    """行を足す。同じ ref の行があれば、その行に書き足す。

    提出の途中で tools.check_submission が走ると、同じ提出の行が先に補われていることがあるため。
    先にある行の受付時刻・状態・スコア・人が足した列は、Kaggle と人が書いたものなので残す。
    """
    ref = row.get("ref")
    with ledger_lock(path):
        rows = read_ledger(path)
        _put(rows, next((r for r in rows if ref and r["ref"] == ref), None), row)
        write_ledger(path, rows)


def identity(row: dict) -> tuple[str, ...]:
    """台帳の行を見分ける値。番号・状態・スコアは、あとから tools.check_submission が書き込むので使わない。"""
    return tuple(row[key] for key in IDENTITY)


def _put(rows: list[dict], known: dict | None, row: dict) -> None:
    """row を台帳の行に足す。同じ提出の行（known）があれば、その行に書き足す。"""
    if known is None:
        rows.append(row)
        return
    notes = [known["note"]] if row.get("note", "") in known["note"] else [known["note"], row["note"]]
    known |= {k: v for k, v in row.items() if v not in ("", None) and not (k in KEPT_COLUMNS and known[k])}
    known["note"] = "; ".join(text for text in notes if text)


def append_unnumbered(path: Path, row: dict, *, started: datetime, before: list[dict]) -> str:
    """番号（ref）を読めなかった提出の行を足し、番号が分かればそれを返す（分からなければ空文字）。

    送っている間に tools.check_submission が同じ提出を補っていれば、その行に書き足す。同じ提出とみなすのは、
    送り始める前の台帳（before）に無く、コンペとメッセージが同じで、受付時刻が送り始めてから今までの行が、
    1つだけのとき。決められなければ別の行にする（まとめ間違えると、使った提出枠を少なく数えるため）。
    前からある行は、番号が後から付いても見分けられるよう、ツールが書き換えない列（IDENTITY）で比べる。
    """
    since, until = started.replace(microsecond=0), datetime.now(UTC) + CLOCK_SKEW  # 補った行の時刻は秒まで
    earlier = Counter(identity(r) for r in before)

    def is_same(other: dict) -> bool:
        stamp = ledger_time(other["submitted_at"])
        return (
            other["ref"] != ""
            and identity(other) not in earlier
            and all(other[key] == row[key] for key in ("competition", "message"))
            and stamp is not None
            and since <= stamp <= until
        )

    with ledger_lock(path):
        rows = read_ledger(path)
        # 前からあった行が見当たらなければ（人が日時を直した、など）、残りのどれが新しい行かを決められない
        lost = earlier - Counter(identity(r) for r in rows)
        same = [] if lost else [r for r in rows if is_same(r)]
        known = same[0] if len(same) == 1 else None
        _put(rows, known, row)
        write_ledger(path, rows)
    return known["ref"] if known else ""


def annotate_ledger(path: Path, ref: str, note: str) -> None:
    """ref の提出の行にメモを足す（行が無ければ何もしない）。"""
    with ledger_lock(path):
        rows = read_ledger(path)
        for row in reversed(rows):
            if ref and row["ref"] == ref:
                row["note"] = "; ".join(text for text in (row["note"], note) if text)
                write_ledger(path, rows)
                return


def ledger_time(text: str) -> datetime | None:
    """台帳の日時を読む。読めないときと、時差が無い（どの日の提出か決まらない）ときは None。"""
    try:
        stamp = datetime.fromisoformat(text)
    except ValueError:
        return None
    return stamp if stamp.tzinfo else None


def submissions_today(rows: list[dict], competition: str, now: datetime | None = None) -> int:
    """台帳から数えた今日（UTC）の提出数。Kaggle の提出枠は UTC 0時にリセットされる。

    日時を読めない行と、時差の無い行（どの日の提出か決まらない）があれば LedgerError。
    コンペ名の無い行も、このコンペの提出かもしれないので数える。
    """
    today = (now or datetime.now(UTC)).astimezone(UTC).date()
    used, unreadable = 0, []
    for number, row in enumerate(rows, start=1):
        if row["competition"] not in ("", competition):
            continue
        stamp = ledger_time(row["submitted_at"])
        if stamp is None:
            unreadable.append(f"{number} 件目 {row['submitted_at']!r}（{row.get('message') or 'メッセージなし'}）")
        elif stamp.astimezone(UTC).date() == today:
            used += 1
    if unreadable:
        more = f" ほか {len(unreadable) - 3} 件" if len(unreadable) > 3 else ""
        raise LedgerError(
            f"台帳 {LEDGER_FILE} の submitted_at を読めない行があり、今日の提出数を数えられません: "
            f"{'、'.join(unreadable[:3])}{more}。2027-01-10T09:00:00+09:00 のように、時差まで書いてください"
        )
    return used


def lost_ledger_commit(root: Path) -> str:
    """台帳が最後にあったコミット（Git の履歴に台帳が無ければ空文字）。履歴を調べられなければ LedgerError。"""
    if not (root / ".git").exists():
        return ""
    command = ["git", "log", "--all", "-1", "--diff-filter=AM", "--format=%h", "--", LEDGER_FILE]
    try:
        out = subprocess.run(command, cwd=root, capture_output=True, text=True, timeout=30, check=True)
    except (OSError, subprocess.SubprocessError) as exc:
        raise LedgerError(
            f"台帳 {LEDGER_FILE} が無く、Git の履歴にあったかも調べられません（{exc}）。今日の提出数を数えられません"
        ) from exc
    return out.stdout.strip()


# ---- 事前検査 -----------------------------------------------------------------


def find_results(run: Path) -> dict | None:
    """実行のフォルダの results.json を読む（無ければ None）。"""
    path = run / RESULTS_FILE
    return load_results(path) if path.exists() else None


def file_mismatch(file: Path, results: dict) -> str:
    """file が、その実行の書いた提出ファイルだと言えない理由（同じ内容なら空文字）。"""
    name = results.get("exp_name") or "(名前なし)"
    recorded = (results.get("submission") or {}).get("sha256")
    if not recorded:
        return (
            f"実行 {name} の results.json に提出ファイルのハッシュ（submission.sha256）がなく、"
            "この実行が書いたファイルかを確かめられません（記録を始める前の実行か、提出ファイルを作らなかった実行）"
        )
    actual = file_sha256(file)
    if actual != recorded:
        return (
            f"提出ファイルの内容が、実行 {name} が書いた submission.csv と違います"
            f"（SHA-256: 記録 {recorded[:12]}… / このファイル {actual[:12]}…）"
        )
    return ""


def kernel_conflicts(rows: list[dict], competition: str, kernel_id: str, exp: str, run: str) -> list[str]:
    """ノートブックの版と実行の組み合わせが、台帳にある以前の提出と違うところ。"""
    before = [r for r in rows if r["competition"] == competition and r.get("exp") and r.get("kernel")]
    versions = sorted({r["kernel"] for r in before if (r["exp"], r["run"]) == (exp, run)} - {kernel_id})
    runs = sorted({f"{r['exp']}/{r['run']}" for r in before if r["kernel"] == kernel_id} - {f"{exp}/{run}"})
    found = []
    if versions:
        found.append(
            f"実行 {exp}/{run} は、別の版（{'、'.join(versions)}）でも提出しています。"
            f"{kernel_id} がこの実行の重みで推論しているかを確かめてください"
        )
    if runs:
        found.append(
            f"{kernel_id} は、別の実行（{'、'.join(runs)}）の推論としても提出しています。"
            "どちらかの --run が違うと、LB が別のモデルの CV と並びます"
        )
    return found


def parse_limits(payload: dict) -> int | None:
    """`kaggle competitions submission-limits --json` の出力から残り提出数を取り出す。"""
    value = K.pick(payload, "numAllowedNow", "num_allowed_now", "remaining")
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def remaining_from_kaggle(slug: str) -> int | None:
    """Kaggle に問い合わせた残り提出数。問い合わせできなければ None（台帳の数で代用する）。"""
    try:
        out = K.run_kaggle(["competitions", "submission-limits", slug, "--json"], timeout=60)
    except (K.KaggleCliError, subprocess.SubprocessError, OSError):
        return None
    if out.returncode != 0:
        return None
    try:
        return parse_limits(K.parse_json_output(out.stdout))
    except K.KaggleCliError:
        return None


def preflight(
    file: Path,
    comp: dict,
    *,
    root: Path,
    message: str,
    sample: Path | None = None,
    kernel: str | None = None,
    kernel_version: int | None = None,
    run: Path | None = None,
    allow_partial: bool = False,
    skip_validation: bool = False,
    untracked: bool = False,
    use_last_slot: bool = False,
    remaining: int | None = None,
    ledger_rows: list[dict] | None = None,
    now: datetime | None = None,
) -> tuple[list[str], list[str], dict]:
    """提出前の検査。(エラー, 警告, 情報) を返す。エラーが1つでもあれば提出しない。"""
    from tools.collect_results import cv_problem  # 循環 import を避けるため、使うときに読む

    errors: list[str] = []
    warnings: list[str] = []
    info: dict = {"exp": "", "run": "", "cv": ""}
    notes: list[str] = []  # 検査を通すために使った指定。台帳に残す
    credited = True  # この提出の LB を、results の実行のものとして台帳に残してよいか
    slug = comp.get("slug") or ""
    sub_cfg = comp.get("submission", {})

    if not slug:
        errors.append("コンペの slug が未設定です（competition/competition.toml か --competition）")
    if not message.strip():
        errors.append("提出メッセージ（-m）は必須です。何を変えた提出かを書いてください")
    if bool(kernel) != (kernel_version is not None):
        errors.append("コードコンペの提出には --kernel と --kernel-version の両方が必要です")
    if comp.get("is_code_competition") and not kernel:
        errors.append(
            "コード提出型のコンペです（competition.toml の is_code_competition = true）。ファイルは直接提出できません。"
            "--kernel と --kernel-version でノートブックの出力を提出してください"
        )

    damaged: set[Path] = set()  # results.json が壊れていたフォルダ。「無い」とは別の理由として1回だけ伝える

    def read_results(folder: Path) -> dict | None:
        try:
            return find_results(folder)
        except (ValueError, OSError) as exc:  # JSON でない、項目の型が違う、開けない
            if folder.resolve() not in damaged:
                damaged.add(folder.resolve())
                errors.append(
                    f"results.json を読めません: {folder}（{exc}）。"
                    "debug の結果でないかを確かめられないので提出しません。学習し直してください"
                )
            return None

    results = read_results(run) if run else None
    if run and results is None and run.resolve() not in damaged:
        errors.append(f"--run のフォルダに results.json がありません: {run}")
    if kernel:
        info["kernel"] = kernel
        if not run:
            errors.append(
                "--kernel には、推論に使った学習の実行を --run output/experiments/<exp>/<run> で指定してください"
                "（debug の結果でないかの検査と、CV と LB の突き合わせに使います）"
            )
    else:
        if not file.exists():
            errors.append(f"提出ファイルがありません: {file}")
        else:
            beside = read_results(file.parent)
            absent = beside is None and file.parent.resolve() not in damaged
            if not run:
                results = beside
                if absent and untracked:
                    warnings.append("results.json の無いファイルです（--untracked）。この提出の CV を追跡できません")
                    notes.append("--untracked: 元の実行が不明")
                elif absent:
                    errors.append(
                        "同じフォルダに results.json がありません。debug の結果でないかを確かめられず、CV も追跡できません。"
                        "元の実行を --run output/experiments/<exp>/<run> で指定してください"
                        "（元の実行が無いファイルなら --untracked）"
                    )
            elif beside is not None and file.parent.resolve() != run.resolve():
                errors.append(f"提出ファイルは --run とは別の実行のフォルダにあります: {file.parent}")
            mismatch = file_mismatch(file, results) if results is not None else ""
            if mismatch and untracked:
                credited = False
                warnings.append(f"{mismatch}。CV と LB は、この実行に結び付けません（--untracked）")
                notes.append(f"--untracked: {results.get('exp_name')} が書いた提出ファイルとは確かめられない")
            elif mismatch:
                errors.append(
                    f"{mismatch}。LB が別のモデルの CV と並ぶので提出しません。学習し直して、できた submission.csv を"
                    "そのまま出してください（後処理は make_submission に入れる。実行に結び付けずに出すなら --untracked）"
                )
            sample = sample or C.sample_submission_path(comp, root)
            if skip_validation:
                warnings.append("形式検査を省略しました（--skip-validation）")
                notes.append("--skip-validation: 形式検査を省略")
            elif sample is None:
                errors.append(
                    "sample_submission が未設定です。competition/competition.toml の [submission] sample_submission を"
                    "設定するか --sample で指定してください（どうしても省くなら --skip-validation）"
                )
            else:
                problems = S.check_submission_file(
                    file,
                    sample,
                    id_col=sub_cfg.get("id_column") or None,
                    check_order=bool(sub_cfg.get("check_row_order", True)),
                )
                errors.extend(f"形式: {p}" for p in problems)

    if results is not None:
        if credited:
            # 実験と run の名前は、集計（tools/collect_results.py）と同じく、出力フォルダの名前から取る。
            # 改名して残した古い実行は、中の exp_name が改名前のままなので、同じ名前の新しい実行に LB が付いてしまう
            folder = (run or file.parent).resolve()
            info["exp"], info["run"] = folder.parent.name, folder.name
            recorded = str(results.get("exp_name") or "")
            if recorded and recorded != f"{info['exp']}/{info['run']}":
                warnings.append(
                    f"results.json の exp_name は {recorded} ですが、台帳にはフォルダの名前"
                    f"（{info['exp']}/{info['run']}）で記録します"
                )
            info["cv"] = results.get("cv", {}).get("score", "")
        if not results.get("comparable", False):
            # 書かれた理由だけでなく、記録の状態（debug・回した fold・評価器・行数）から分かる理由も数える。
            # 理由の欄に「debug 実行」だけを書いた記録が、評価器の変更まで --allow-partial で外せないようにする
            recorded = list(
                dict.fromkeys([*(results.get("not_comparable_reasons") or []), *record_state_reasons(results)])
            )
            reasons = "、".join(recorded) or "記録なし"
            partial = bool(recorded) and PARTIAL_REASONS.issuperset(recorded)
            if partial and allow_partial:
                warnings.append(
                    f"比較対象外の実行です（理由: {reasons}）。CV を他の実験と比べないでください（--allow-partial）"
                )
                notes.append(f"--allow-partial: {reasons}")
            else:
                errors.append(
                    f"この実行は比較対象外です（理由: {reasons}）。理由を直し、全 fold で回し直してから提出してください"
                    + ("（意図的なら --allow-partial）" if partial else "（--allow-partial では外せません）")
                )
        # 台帳の集計と同じ判定。results.json の CV は信用せず、oof.csv から計算し直して確かめる。
        # CV を結び付けない提出（--untracked）では、確かめる CV が無い
        if credited and (problem := cv_problem(results, run or file.parent)):
            errors.append(f"この実行の CV を信用できないので提出しません: {problem}")
        state = results.get("evaluator", {}).get("status")
        if state == "changed":
            warnings.append("学習時点で評価器が凍結後に書き換えられていました。CV の値は他の実験と比較できません")
        elif state == "unfrozen":
            warnings.append("評価器が未凍結のまま学習した結果です（make freeze を検討）")
        elif state != "frozen":
            warnings.append("評価器の状態が記録されていません。凍結した評価器で学習した結果かどうかを確かめられません")
        if results.get("git", {}).get("dirty"):
            warnings.append("未コミットの変更がある状態で学習した結果です。再現できるようコミットを検討してください")

    limit = int(sub_cfg.get("daily_limit", 5) or 0)
    source = "kaggle" if remaining is not None else "台帳"
    rows, used, ledger = ledger_rows, None, root / LEDGER_FILE
    try:
        if rows is None:
            with ledger_lock(ledger):
                if remaining is None and not ledger.exists() and (commit := lost_ledger_commit(root)):
                    raise LedgerError(
                        f"台帳 {LEDGER_FILE} がありませんが、Git の履歴にはあります。今日の提出数を数えられません。"
                        f"`git checkout {commit} -- {LEDGER_FILE}` で戻してください"
                    )
                rows = read_ledger(ledger)
        used = submissions_today(rows, slug, now)
    except LedgerError as exc:
        # Kaggle が残り回数を答えていれば、日時を読めない行があっても枠は分かる。
        # 1行目の壊れた台帳は、提出を記録できないので、どちらの場合も止める
        (errors if remaining is None or rows is None else warnings).append(exc.message)
    if remaining is None and used is not None:
        remaining = max(limit - used, 0)
    if rows and info.get("kernel") and info["exp"] and kernel_version is not None:
        warnings.extend(kernel_conflicts(rows, slug, f"{kernel}/{kernel_version}", info["exp"], info["run"]))
    info["used_today"] = "?" if used is None else used
    info["daily_limit"] = limit
    info["remaining"] = "?" if remaining is None else remaining  # "?" のときは、理由をエラーに入れてある
    info["remaining_source"] = source
    if remaining is not None and remaining <= 0:
        errors.append(f"今日の提出枠が残っていません（{source}調べ。上限 {limit} 回/日）")
    elif remaining == 1 and use_last_slot:
        warnings.append("今日の提出枠はこれが最後の1回です（--use-last-slot）")
        notes.append("--use-last-slot: 今日の最後の提出枠")
    elif remaining == 1:
        errors.append(
            "今日の提出枠はこれが最後の1回です。やり直し用に残してください（人が使うと決めた場合だけ --use-last-slot）"
        )

    deadline = comp.get("schedule", {}).get("final_submission_deadline", "")
    left = C.days_left(deadline, now.date() if now else None)
    if deadline and left is None:
        errors.append(
            f"最終提出の締切を読めません: {deadline}。competition/competition.toml の final_submission_deadline は "
            "YYYY-MM-DD の形で書いてください"
        )
    if left is not None:
        info["days_left"] = left
        if left < 0:
            errors.append("最終提出の締切を過ぎています")
        elif left <= 2:
            warnings.append(
                f"締切まで {left} 日です。最終提出に選ぶ {sub_cfg.get('final_selections', 2)} 本を確認してください"
            )
    info["note"] = "; ".join(notes)
    return errors, warnings, info


# ---- 実行 ---------------------------------------------------------------------


def compose_message(message: str, info: dict) -> str:
    """Kaggle の提出一覧から実験を逆引きできるよう、実験名と CV を先頭に付ける。

    CV は台帳どうしを比べるときの精度（有効数字 12 桁）で書く。台帳に無い提出を一覧から補うとき
    （tools.check_submission）、桁が落ちていると実験の CV と一致せず、LB が結び付かないため。
    """
    head = []
    if info.get("exp"):
        head.append(f"{info['exp']}/{info['run']}")
    if info.get("cv") not in ("", None):
        head.append(f"cv={float(info['cv']):.12g}")
    return f"{' '.join(head)} | {message}" if head else message


def parse_message(text: str) -> dict:
    """compose_message が付けた「exp/run cv=値 | 」を読み取る。付いていなければ空のまま返す。"""
    match = re.match(r"([^\s/|]+)/([^\s|]+) cv=([-+.\w]+) \| ", text)
    exp, run, cv = match.groups() if match else ("", "", "")
    return {"exp": exp, "run": run, "cv": cv}


def build_command(
    slug: str,
    file: Path | str,
    message: str,
    *,
    kernel: str | None = None,
    kernel_version: int | None = None,
) -> list[str]:
    """kaggle CLI に渡す引数。採点待ち（--wait）は渡さない（このファイルの冒頭を参照）。"""
    cmd = ["competitions", "submit", slug, "-f", str(file), "-m", message]
    if kernel:
        cmd += ["-k", kernel]
        if kernel_version is not None:
            cmd += ["-v", str(kernel_version)]
    return cmd


# 受け付けられたときに CLI が出す行。文の途中の一致（Not successfully submitted など）は数えない
ACCEPTED = re.compile(r"^\s*successfully submitted to\b", re.IGNORECASE | re.MULTILINE)


def parse_submission_ref(output: str) -> str:
    match = re.search(r"Submission ref:\s*(\d+)", output)
    return match.group(1) if match else ""


def say(text: str, *, err: bool = False) -> None:
    """表示する。出力先が閉じられていても（`| head` で打ち切られた場合など）、処理は続ける。"""
    try:
        click.echo(text, err=err)
    except OSError:
        # 閉じられた出力先を捨て先に付け替える（終了時の書き出しでエラーを出さないため）
        with contextlib.suppress(OSError, ValueError, AttributeError):
            os.dup2(os.open(os.devnull, os.O_WRONLY), (sys.stderr if err else sys.stdout).fileno())


def refuse(reason: str) -> NoReturn:
    """まだ何も送っていない段階で、理由を表示して終わる。終了コード 1 は「受け付けられたか不明」なので使わない。"""
    say(f"エラー: {reason}", err=True)
    say("提出していません（何も送っていません）", err=True)
    sys.exit(2)


def _run_streaming(args: list[str], on_line=None) -> tuple[int, str]:
    """kaggle CLI を実行し、出力を1行ずつ表示しながら集める。(終了コード, 出力全体) を返す。

    on_line は、1行読むたびに（表示より先に）呼ばれる。提出が受け付けられた行を読んだ時点で、
    CLI の終了を待たずに台帳へ記録するために使う。表示に失敗しても、読み取りは最後まで続ける。
    kaggle CLI は Python 製で、出力先がパイプだと終わるまで出力をためこむ。行がすぐ届くよう
    PYTHONUNBUFFERED を渡す。
    """
    lines: list[str] = []
    with subprocess.Popen(
        [K.kaggle_bin(), *args],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",  # 読めないバイトが混ざっていても、提出の記録を止めない
        env={**os.environ, "PYTHONUNBUFFERED": "1"},
    ) as proc:
        assert proc.stdout is not None
        for line in proc.stdout:
            lines.append(line)
            if on_line is not None:
                on_line(line)
            say(line.rstrip("\n"))
    return proc.returncode, "".join(lines)


def send_and_record(command: list[str], row: dict, ledger: Path) -> str:
    """提出を送り、受け付けられた時点で row を台帳に残す。提出の番号（読めなければ空文字）を返す。

    受け付けを確認できないとき（1）と、受け付けられたのに台帳へ書けないとき（4）は、その終了コードで終わる。
    """
    recorded: dict = {}  # 台帳に書けたら {"ref": 番号}、書けなかったら {"error": 例外}
    started = datetime.now(UTC)
    with ledger_lock(ledger):
        before = read_ledger(ledger)

    def record(ref: str) -> None:
        entry = row | {"submitted_at": datetime.now(UTC).isoformat(timespec="seconds"), "ref": ref}
        try:
            if ref:
                append_ledger(ledger, entry)
            else:
                ref = append_unnumbered(ledger, entry, started=started, before=before)
            recorded["ref"] = ref
        except (OSError, LedgerError) as exc:
            recorded["error"] = exc

    def on_line(line: str) -> None:
        # 受け付けられた時点で「提出枠を1つ使った」状態になる。CLI の終了を待たずに、すぐ台帳へ残す
        if not recorded:
            ref = parse_submission_ref(line)
            if ref:
                record(ref)

    try:
        code, output = _run_streaming(command, on_line)
    except K.KaggleCliError as exc:
        click.echo(f"エラー: {exc}", err=True)
        sys.exit(1)
    ref = recorded.get("ref") or parse_submission_ref(output)
    # 終了コード 0 だけでは受け付けられたと言えない（kaggle CLI は、失敗しても 0 で終わることがある）
    if not ref and (code != 0 or not ACCEPTED.search(output)):
        say(
            f"提出が受け付けられたか分かりません（終了コード {code}。提出の番号を読めませんでした）。"
            "台帳には記録していません。もう一度提出する前に、`make lb`"
            f"（python -m tools.check_submission {row['competition']}）で提出一覧に出ていないかを確かめてください",
            err=True,
        )
        sys.exit(1)
    if not recorded:
        record(ref)  # 番号の行だけを読めなかった場合（CLI の表示が変わったなど）も、提出済みとして残す
        ref = recorded.get("ref", ref)
    if "error" in recorded:
        lost = "、".join(f"{key}: {row[key]}" for key in ("kernel", "note") if row[key])
        say(
            f"提出は受け付けられましたが、台帳に記録できませんでした（{recorded['error']}）。原因を直してから、`make lb`"
            f"（python -m tools.check_submission {row['competition']}）を実行してください。Kaggle の提出一覧から、"
            f"ref {ref or '(不明)'} の行が {LEDGER_FILE} に戻ります。戻すまでは、今日の提出枠の数が合いません"
            + (f"。提出一覧に無い項目は戻らないので、その行に書き足してください（{lost}）" if lost else ""),
            err=True,
        )
        sys.exit(4)
    say(f"台帳に記録しました: {LEDGER_FILE}")
    if code != 0:
        with contextlib.suppress(OSError):
            annotate_ledger(ledger, ref, f"kaggle CLI の終了コード {code}")
        say(f"警告: kaggle CLI は終了コード {code} を返しましたが、提出は受け付けられています（ref {ref}）", err=True)
    return ref


@click.command()
@click.argument("file", type=click.Path(path_type=Path))
@click.option("-m", "--message", required=True, help="何を変えた提出か")
@click.option("--competition", default=None, help="コンペの slug（省略時は competition.toml）")
@click.option("--sample", type=click.Path(path_type=Path), default=None, help="sample_submission のパス")
@click.option("--kernel", default=None, help="コードコンペ: 提出するノートブック（user/slug）")
@click.option("--kernel-version", type=int, default=None, help="コードコンペ: ノートブックの版")
@click.option(
    "--wait", type=click.IntRange(min=0), default=None, help="提出後、採点完了まで待つ秒数（0 は 12 時間まで）"
)
@click.option("--interval", default=60, show_default=True, help="--wait の確認間隔（秒）")
@click.option(
    "--run",
    type=click.Path(path_type=Path),
    default=None,
    help="元になった学習の実行（output/experiments/<exp>/<run>）。--kernel のときと、ファイルが実行のフォルダの外にあるときは必須",
)
@click.option(
    "--allow-partial",
    is_flag=True,
    help="debug / 一部 fold の結果でも提出する（ほかの理由は外せない。台帳のメモに残る）",
)
@click.option("--skip-validation", is_flag=True, help="sample_submission との形式検査を省く")
@click.option(
    "--untracked",
    is_flag=True,
    help="元の実行が無い、または元の実行が書いたものと内容の違うファイルを提出する（台帳のメモに残る）",
)
@click.option("--use-last-slot", is_flag=True, help="今日の最後の提出枠を使う（台帳のメモに残る）")
@click.option("--execute", is_flag=True, help="実際に提出する（付けなければ dry-run）")
def main(
    file: Path,
    message: str,
    competition: str | None,
    sample: Path | None,
    kernel: str | None,
    kernel_version: int | None,
    wait: int | None,
    interval: int,
    run: Path | None,
    allow_partial: bool,
    skip_validation: bool,
    untracked: bool,
    use_last_slot: bool,
    execute: bool,
) -> None:
    K.refuse_execute_in_dry_run(execute)
    root = C.project_root()
    try:
        comp = C.load_competition(root)
    except C.CompetitionError as exc:
        refuse(str(exc))
    if competition:
        comp["slug"] = competition
    slug = comp.get("slug") or ""
    ledger = root / LEDGER_FILE
    with submit_lock(root, slug) if execute else contextlib.nullcontext():
        remaining = remaining_from_kaggle(slug) if slug else None

        errors, warnings, info = preflight(
            file,
            comp,
            root=root,
            message=message,
            sample=sample,
            kernel=kernel,
            kernel_version=kernel_version,
            run=run,
            allow_partial=allow_partial,
            skip_validation=skip_validation,
            untracked=untracked,
            use_last_slot=use_last_slot,
            remaining=remaining,
        )
        click.echo(f"コンペ      : {slug or '(未設定)'}")
        click.echo(f"ファイル    : {file}")
        click.echo(
            f"実験 / CV   : {info['exp'] or '-'}/{info['run'] or '-'} / {info['cv'] if info['cv'] != '' else '-'}"
        )
        click.echo(
            f"提出枠      : 残り {info['remaining']}（{info['remaining_source']}調べ） / "
            f"今日の台帳 {info['used_today']} 件 / 上限 {info['daily_limit']}"
        )
        if info["remaining_source"] == "台帳":
            click.echo(
                "警告: Kaggle に残り提出数を問い合わせられませんでした。提出枠は台帳から数えた値で、"
                "画面から出したものなど、台帳に無い提出は入っていません"
                + ("" if ledger.exists() else f"（台帳 {LEDGER_FILE} はまだありません）")
            )
        if "days_left" in info:
            click.echo(f"締切まで    : {info['days_left']} 日")
        for text in warnings:
            click.echo(f"警告: {text}")
        for text in errors:
            click.echo(f"エラー: {text}", err=True)
        if errors:
            click.echo("事前検査で不合格のため提出しません", err=True)
            sys.exit(2)

        full_message = compose_message(message, info)  # 不合格の記録では、CV が数値とは限らない
        command = build_command(slug, file, full_message, kernel=kernel, kernel_version=kernel_version)
        click.echo("コマンド    : kaggle " + " ".join(repr(a) if " " in a else a for a in command))
        if not execute:
            click.echo("dry-run: 何も送っていません。内容を人間が確認してから --execute を付けて実行してください")
            return

        row = {
            "competition": slug,
            "exp": info["exp"],
            "run": info["run"],
            "file": str(file),
            "message": full_message,
            "cv": info["cv"],
            "status": "pending",
            "kernel": f"{kernel}/{kernel_version}" if kernel else "",
            "note": info["note"],
        }
        K.refuse_execute_in_dry_run(execute)  # ロックを待つ間に自律ループが始まっていたら、送らない
        ref = send_and_record(command, row, ledger)

    if not ref:
        say(
            "警告: 提出の番号（ref）を読めませんでした。`make lb` で、提出一覧に出ているかを確かめてください"
            + ("" if wait is None else "。採点待ちはしません（番号が無いと、ひとつ前の提出のスコアを取り違えるため）"),
            err=True,
        )
        return
    if wait is None:
        say("スコアの取得: python -m tools.check_submission （台帳と docs/experiments.md を更新）")
        return

    from tools import check_submission as check  # 循環 import を避けるため、使うときに読む

    try:
        final, submissions = check.wait_for_score(slug, ref, timeout=wait or check.MAX_WAIT_SEC, interval=interval)
    except (K.KaggleCliError, subprocess.SubprocessError, OSError) as exc:
        say(f"採点状況を取得できません: {exc}（提出は台帳に記録済み。あとで tools.check_submission を実行）", err=True)
        sys.exit(124)
    with ledger_lock(ledger):
        rows = read_ledger(ledger)
        if check.update_ledger_rows(rows, submissions, slug):
            write_ledger(ledger, rows)
    if final is None:
        say("採点がまだ終わっていません（提出は台帳に記録済み。あとで tools.check_submission を実行）", err=True)
        sys.exit(124)
    if final["status"] == "error":
        say(
            "採点がエラーで終わりました（提出枠は消費されています）。Kaggle の提出一覧で理由を確認してください",
            err=True,
        )
        sys.exit(3)
    score = "-" if final["public"] is None else f"{final['public']:.6g}"
    say(f"採点完了: public LB {score}。`make results` で docs/experiments.md に反映できます")


if __name__ == "__main__":
    main()
