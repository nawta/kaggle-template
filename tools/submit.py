"""提出の事前検査と実行。既定は dry-run（何も送らない）。

設計ドキュメント: docs/agentic_kaggle.md（「提出の手順」）
関連: utils/submission.py（形式検査）, utils/competition.py（コンペ情報）,
      tools/check_submission.py（スコアの取得と台帳の更新）, tests/test_submit.py

使い方（リポジトリのルートで）:
  # 1. 事前検査だけ（既定）。形式・残り提出枠・CV の出どころを確認する
  python -m tools.submit output/experiments/exp001_x/000/submission.csv -m "baseline"
  # 2. 人間が内容を確認してから、実際に提出する
  python -m tools.submit output/experiments/exp001_x/000/submission.csv -m "baseline" --execute
  # コードコンペ（ノートブックの出力を提出）
  python -m tools.submit submission.csv -m "v3" --kernel nawta/my-inference --kernel-version 3 --execute

提出枠は1日数回しかなく、取り消せない。エージェントは dry-run までを行い、
`--execute` は人間の承認を得てから実行する（Claude Code では .claude/hooks/guard_bash.py が
`--execute` 付きの実行の前に確認を挟む）。

提出が受け付けられたら（kaggle CLI が `Submission ref:` を出したら）、その時点で台帳に記録する。
採点待ち（--wait）は kaggle CLI に任せず、台帳に記録したあとでこのツールが状態を問い合わせる
（CLI の --wait は採点エラーや時間切れで非ゼロ終了するので、提出済みなのに記録が残らない事故になる）。

記録は、その行を読んだ瞬間に行う（CLI の終了を待たない）。受け付けられたあとでこのプロセスが
止められても（外側の timeout、出力先のパイプが閉じる、など）、使った提出枠が台帳から漏れないようにするため。

終了コード: 0 正常 / 1 提出に失敗 / 2 事前検査で不合格 / 3 提出済みだが採点がエラー /
            4 提出済みだが台帳に記録できなかった / 124 採点待ちが時間切れ
"""

from __future__ import annotations

import contextlib
import csv
import os
import re
import subprocess
import sys
import tempfile
from datetime import UTC, datetime
from pathlib import Path

import click

from tools import _kaggle as K
from utils import competition as C
from utils import submission as S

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


# ---- 提出台帳 -----------------------------------------------------------------


def read_ledger(path: Path) -> list[dict]:
    """提出台帳を読む。表計算ソフトが付けた BOM は外し、人が足した列はそのまま保つ。"""
    if not path.exists():
        return []
    rows = []
    with path.open(newline="", encoding="utf-8-sig") as handle:
        for raw in csv.DictReader(handle):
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


def append_ledger(path: Path, row: dict) -> None:
    with ledger_lock(path):
        write_ledger(path, [*read_ledger(path), row])


def annotate_ledger(path: Path, ref: str, note: str) -> None:
    """ref の提出の行にメモを足す（行が無ければ何もしない）。"""
    with ledger_lock(path):
        rows = read_ledger(path)
        for row in reversed(rows):
            if ref and row["ref"] == ref:
                row["note"] = "; ".join(text for text in (row["note"], note) if text)
                write_ledger(path, rows)
                return


def submissions_today(rows: list[dict], competition: str, now: datetime | None = None) -> int:
    """台帳から数えた今日（UTC）の提出数。Kaggle の提出枠は UTC 0時にリセットされる。"""
    today = (now or datetime.now(UTC)).astimezone(UTC).date().isoformat()
    return sum(1 for r in rows if r["competition"] == competition and r["submitted_at"][:10] == today)


# ---- 事前検査 -----------------------------------------------------------------


def find_results(file: Path) -> dict | None:
    """提出ファイルと同じフォルダの results.json を読む（無ければ None）。"""
    from utils.artifacts import RESULTS_FILE, load_results

    path = file.parent / RESULTS_FILE
    return load_results(path) if path.exists() else None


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
    allow_partial: bool = False,
    skip_validation: bool = False,
    remaining: int | None = None,
    ledger_rows: list[dict] | None = None,
    now: datetime | None = None,
) -> tuple[list[str], list[str], dict]:
    """提出前の検査。(エラー, 警告, 情報) を返す。エラーが1つでもあれば提出しない。"""
    errors: list[str] = []
    warnings: list[str] = []
    info: dict = {"exp": "", "run": "", "cv": ""}
    slug = comp.get("slug") or ""
    sub_cfg = comp.get("submission", {})

    if not slug:
        errors.append("コンペの slug が未設定です（competition/competition.toml か --competition）")
    if not message.strip():
        errors.append("提出メッセージ（-m）は必須です。何を変えた提出かを書いてください")
    if bool(kernel) != (kernel_version is not None):
        errors.append("コードコンペの提出には --kernel と --kernel-version の両方が必要です")

    results = None
    if kernel:
        info["kernel"] = kernel
    else:
        if not file.exists():
            errors.append(f"提出ファイルがありません: {file}")
        else:
            results = find_results(file)
            sample = sample or C.sample_submission_path(comp, root)
            if skip_validation:
                warnings.append("形式検査を省略しました（--skip-validation）")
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

    if results is None and not kernel:
        warnings.append("同じフォルダに results.json がありません。この提出の CV を追跡できません")
    if results is not None:
        exp_name = str(results.get("exp_name", ""))
        info["exp"], _, info["run"] = exp_name.partition("/")
        info["cv"] = results.get("cv", {}).get("score", "")
        if not results.get("comparable", True) and not allow_partial:
            errors.append(
                "この実行は debug または一部の fold だけの結果です。全 fold で回し直してから提出してください"
                "（意図的なら --allow-partial）"
            )
        state = results.get("evaluator", {}).get("status")
        if state == "changed":
            warnings.append("学習時点で評価器が凍結後に書き換えられていました。CV の値は他の実験と比較できません")
        elif state == "unfrozen":
            warnings.append("評価器が未凍結のまま学習した結果です（make freeze を検討）")
        if results.get("git", {}).get("dirty"):
            warnings.append("未コミットの変更がある状態で学習した結果です。再現できるようコミットを検討してください")

    rows = ledger_rows if ledger_rows is not None else read_ledger(root / LEDGER_FILE)
    used = submissions_today(rows, slug, now)
    limit = int(sub_cfg.get("daily_limit", 5) or 0)
    info["used_today"] = used
    info["daily_limit"] = limit
    info["remaining"] = remaining if remaining is not None else max(limit - used, 0)
    info["remaining_source"] = "kaggle" if remaining is not None else "台帳"
    if info["remaining"] <= 0:
        errors.append(f"今日の提出枠が残っていません（{info['remaining_source']}調べ。上限 {limit} 回/日）")
    elif info["remaining"] == 1:
        warnings.append("今日の提出枠はこれが最後の1回です")

    left = C.days_left(comp.get("schedule", {}).get("final_submission_deadline", ""), now.date() if now else None)
    if left is not None:
        info["days_left"] = left
        if left < 0:
            errors.append("最終提出の締切を過ぎています")
        elif left <= 2:
            warnings.append(
                f"締切まで {left} 日です。最終提出に選ぶ {sub_cfg.get('final_selections', 2)} 本を確認してください"
            )
    return errors, warnings, info


# ---- 実行 ---------------------------------------------------------------------


def compose_message(message: str, info: dict) -> str:
    """Kaggle の提出一覧から実験を逆引きできるよう、実験名と CV を先頭に付ける。"""
    head = []
    if info.get("exp"):
        head.append(f"{info['exp']}/{info['run']}")
    if info.get("cv") not in ("", None):
        head.append(f"cv={float(info['cv']):.6g}")
    return f"{' '.join(head)} | {message}" if head else message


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


def _run_streaming(args: list[str], on_line=None) -> tuple[int, str]:
    """kaggle CLI を実行し、出力を1行ずつ表示しながら集める。(終了コード, 出力全体) を返す。

    on_line は、1行読むたびに（表示より先に）呼ばれる。提出が受け付けられた行を読んだ時点で、
    CLI の終了を待たずに台帳へ記録するために使う。表示に失敗しても、読み取りは最後まで続ける。
    """
    lines: list[str] = []
    with subprocess.Popen(
        [K.kaggle_bin(), *args],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",  # 読めないバイトが混ざっていても、提出の記録を止めない
    ) as proc:
        assert proc.stdout is not None
        for line in proc.stdout:
            lines.append(line)
            if on_line is not None:
                on_line(line)
            say(line.rstrip("\n"))
    return proc.returncode, "".join(lines)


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
@click.option("--allow-partial", is_flag=True, help="debug / 一部 fold の結果でも提出する")
@click.option("--skip-validation", is_flag=True, help="sample_submission との形式検査を省く")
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
    allow_partial: bool,
    skip_validation: bool,
    execute: bool,
) -> None:
    K.refuse_execute_in_dry_run(execute)
    root = C.project_root()
    comp = C.load_competition(root)
    if competition:
        comp["slug"] = competition
    slug = comp.get("slug") or ""
    remaining = remaining_from_kaggle(slug) if slug else None

    errors, warnings, info = preflight(
        file,
        comp,
        root=root,
        message=message,
        sample=sample,
        kernel=kernel,
        kernel_version=kernel_version,
        allow_partial=allow_partial,
        skip_validation=skip_validation,
        remaining=remaining,
    )
    full_message = compose_message(message, info)
    command = build_command(slug, file, full_message, kernel=kernel, kernel_version=kernel_version)

    click.echo(f"コンペ      : {slug or '(未設定)'}")
    click.echo(f"ファイル    : {file}")
    click.echo(f"実験 / CV   : {info['exp'] or '-'}/{info['run'] or '-'} / {info['cv'] if info['cv'] != '' else '-'}")
    click.echo(
        f"提出枠      : 残り {info['remaining']}（{info['remaining_source']}調べ） / "
        f"今日の台帳 {info['used_today']} 件 / 上限 {info['daily_limit']}"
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

    click.echo("コマンド    : kaggle " + " ".join(repr(a) if " " in a else a for a in command))
    if not execute:
        click.echo("dry-run: 何も送っていません。内容を人間が確認してから --execute を付けて実行してください")
        return

    ledger = root / LEDGER_FILE
    recorded: dict = {}  # 台帳に書けたら {"ref": 番号}、書けなかったら {"error": 例外}

    def record(ref: str) -> None:
        row = {
            "submitted_at": datetime.now(UTC).isoformat(timespec="seconds"),
            "competition": slug,
            "exp": info["exp"],
            "run": info["run"],
            "file": str(file),
            "message": full_message,
            "cv": info["cv"],
            "status": "pending",
            "ref": ref,
            "kernel": f"{kernel}/{kernel_version}" if kernel and kernel_version is not None else (kernel or ""),
            "note": "",
        }
        try:
            append_ledger(ledger, row)
            recorded["ref"] = ref
        except OSError as exc:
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
    if code != 0 and not ref:
        say(
            f"提出に失敗しました（終了コード {code}）。台帳には記録していません。"
            f"受け付けられたか分からないときは `kaggle competitions submissions {slug}` で確認してください",
            err=True,
        )
        sys.exit(1)
    if not recorded:
        record(ref)  # 番号の行を読めなかった場合（CLI の表示が変わったなど）も、提出済みとして残す
    if "error" in recorded:
        say(
            f"提出は受け付けられましたが、台帳に記録できませんでした（{recorded['error']}）。"
            f"{LEDGER_FILE} に ref {ref or '(不明)'} の行を手で足してください（今日の提出枠の数が合わなくなります）",
            err=True,
        )
        sys.exit(4)
    say(f"台帳に記録しました: {LEDGER_FILE}")
    if code != 0:
        with contextlib.suppress(OSError):
            annotate_ledger(ledger, ref, f"kaggle CLI の終了コード {code}")
        say(f"警告: kaggle CLI は終了コード {code} を返しましたが、提出は受け付けられています（ref {ref}）", err=True)
    if wait is None:
        say("スコアの取得: python -m tools.check_submission （台帳と docs/experiments.md を更新）")
        return
    if not ref:
        say(
            "提出の番号（ref）を取得できなかったので、採点待ちはしません"
            "（番号が無いと、ひとつ前の提出のスコアを取り違えるため）。`make lb` で確認してください",
            err=True,
        )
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
