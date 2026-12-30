"""自律ループ（/kaggle-autoloop）の上限を、文章ではなくコードで守る CLI。

設計ドキュメント: docs/agentic_kaggle.md（「ガードレール」）
関連: .claude/skills/kaggle-autoloop/SKILL.md（手順）, competition/experiment.template.toml（[budget] の雛形）,
      utils/evaluator.py（凍結の検査）, tools/_kaggle.py（ループ中の送信を断る）,
      Makefile（make train が check を先に呼ぶ）, tests/test_loop_guard.py

使い方（リポジトリのルートで）:
  python -m tools.loop_guard start    # 評価器の凍結と予算を確かめて、ループを始める（make loop-start）
  python -m tools.loop_guard check    # 次の試行の枠を1つ取る。取れなければ失敗する（make train が最初に呼ぶ）
  python -m tools.loop_guard status   # 使った試行数と時間（make loop-status）
  python -m tools.loop_guard stop     # ループを終える。送信がまたできるようになるので、人が実行する（make loop-stop）

- 上限は competition/experiment.toml の [budget] max_trials と wall_minutes。始めたときの値を記録に写すので、
  途中で書き換えても延びない。
- 試行数は、check が通した回数。ジョブを始める前に記録へ足すので、続けて（同時に）始めても上限を超えない。
  始まってすぐ落ちた実行も、同じ番号の流し直しも1回に数え、出力フォルダや台帳の行を消しても減らない。
  make debug は check を呼ばないので数えない（試行かどうかは、実行の名前ではなく始め方で決まる）。
- 記録に使えない値があるときはループ中として扱い、stop だけがそれを消せる。stop はどんな記録でも終えられる。
- 止めるのは「次の試行を始めること」だけ。走っている学習は止めない。

終了コード: 0 正常（ループの外を含む） / 1 始められない・上限に達した・記録を読めない
"""

from __future__ import annotations

import contextlib
import json
import math
import os
import tempfile
import tomllib
from dataclasses import asdict, dataclass, fields, replace
from datetime import UTC, datetime, timedelta
from pathlib import Path

import click

from tools import _kaggle as K
from utils import competition as C
from utils import evaluator as E

NOT_ACTIVE = "自律ループは動いていません"
LOCK_NAME = ".autoloop.lock"  # 記録と同じフォルダに置く。空のままで、消さない
CLOCK_ERROR = timedelta(minutes=1)  # 開始時刻がこれより先なら、使えない記録とみなす


@dataclass(frozen=True)
class Loop:
    """ループを始めたときの状態と上限、そのあと使った試行数。"""

    started_at: str  # タイムゾーンの付いた時刻（parse_start で読む）
    max_trials: int
    wall_minutes: float
    trials_used: int
    evaluator: str  # どの凍結か（frozen_evaluator の値）


def now() -> datetime:
    return datetime.now(UTC)


def state_path() -> Path:
    return C.project_root() / K.LOOP_STATE_FILE


def save(path: Path, loop: Loop) -> None:
    """記録を書く。途中で落ちても書きかけが残らないよう、別名で書いてから置き換える。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=path.name + ".", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(asdict(loop), handle, ensure_ascii=False, indent=2)
        os.replace(tmp, path)
    except BaseException:
        with contextlib.suppress(OSError):
            os.unlink(tmp)
        raise


@contextlib.contextmanager
def locked(path: Path, *, required: bool = True):
    """記録の「読んで、確かめて、書く」を、ほかのプロセスと重ならないようにする。

    ロックするのは専用のファイル。記録そのものは書くたびに別のファイルに置き換わるので使えず、フォルダは、
    NFS の排他ロックに要る「書き込みで開く」ことができない。
    ロックできない環境では上限を守れないので、始めることも試行の枠を取ることもエラーにする。
    required=False（終えるとき）は、ロックできなくても進む。
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    lock = path.with_name(LOCK_NAME)
    with contextlib.ExitStack() as stack:
        try:
            import fcntl

            handle = stack.enter_context(lock.open("a"))  # 閉じるとロックも外れる
            fcntl.flock(handle, fcntl.LOCK_EX)
        except (ImportError, OSError) as exc:
            if required:
                raise click.ClickException(f"{lock} をロックできないので、試行数の上限を守れません（{exc}）") from exc
        yield


def parse_start(text: str) -> datetime:
    started = datetime.fromisoformat(text)
    if started.tzinfo is None:
        raise ValueError("タイムゾーンがありません")
    return started.astimezone(UTC)


def budget_problems(max_trials, wall_minutes) -> list[str]:
    """上限として使えない値の説明。experiment.toml を読むときと、記録を読み直すときの両方で使う。"""
    problems = []
    if type(max_trials) is not int or max_trials <= 0:
        problems.append(f"max_trials（試行数）は 1 以上の整数にしてください（いまの値: {max_trials!r:.40}）")
    try:
        usable = type(wall_minutes) in (int, float) and 0 < float(wall_minutes) < math.inf
    except OverflowError:
        usable = False
    if not usable:
        problems.append(f"wall_minutes（分）は 0 より大きい数にしてください（いまの値: {wall_minutes!r:.40}）")
    return problems


def state_problems(saved) -> list[str]:
    """記録の中の、使えない項目の説明。"""
    if not isinstance(saved, dict):
        return ["項目と値の組になっていません"]
    names = {field.name for field in fields(Loop)}
    problems = [f"{name} がありません" for name in sorted(names - saved.keys())]
    problems += [f"{name} という項目はありません" for name in sorted(saved.keys() - names)]
    if problems:
        return problems
    problems = budget_problems(saved["max_trials"], saved["wall_minutes"])
    used, evaluator, started_at = saved["trials_used"], saved["evaluator"], saved["started_at"]
    if type(used) is not int or used < 0:
        problems.append(f"trials_used（使った試行数）が 0 以上の整数ではありません（いまの値: {used!r:.40}）")
    if not isinstance(evaluator, str):
        problems.append(f"evaluator（どの凍結か）が文字列ではありません（いまの値: {evaluator!r:.40}）")
    try:
        if parse_start(started_at) > now() + CLOCK_ERROR:
            problems.append(f"started_at（開始時刻）が未来です（いまの値: {started_at!r:.40}）")
    except (TypeError, ValueError, OverflowError):
        problems.append(
            f"started_at（開始時刻）がタイムゾーンの付いた時刻ではありません（いまの値: {started_at!r:.40}）"
        )
    return problems


def load(path: Path) -> Loop | None:
    """記録を読む。ループの外なら None。使えない記録は「ループの外」とみなさず、エラーにする。"""
    if not path.exists():
        return None
    try:
        saved = json.loads(path.read_text(encoding="utf-8"))
        problems = state_problems(saved)
    except (OSError, ValueError, RecursionError) as exc:
        problems = [f"読めません（{exc}）"]
    if problems:
        raise click.ClickException(
            f"自律ループの記録 {K.LOOP_STATE_FILE} が使えないので、ループ中として扱います: {'。'.join(problems)}。"
            "人が make loop-stop で終えてください"
        )
    return Loop(**saved)


def read_budget(root: Path) -> tuple[int, float]:
    """competition/experiment.toml から（試行数, 分）の上限を読む。無い・正の有限の数でないときはエラーにする。"""
    path = root / E.SPEC_FILE
    if not path.is_file():
        raise click.ClickException(
            f"{E.SPEC_FILE} がありません。competition/experiment.template.toml をコピーして、[budget] に上限を書いてください"
        )
    try:
        budget = tomllib.loads(path.read_text(encoding="utf-8")).get("budget")
    except ValueError as exc:
        raise click.ClickException(f"{E.SPEC_FILE} を読めません: {exc}") from exc
    budget = budget if isinstance(budget, dict) else {}
    trials, minutes = budget.get("max_trials"), budget.get("wall_minutes")
    if problems := budget_problems(trials, minutes):
        raise click.ClickException(f"{E.SPEC_FILE} の [budget] に上限がありません。" + "。".join(problems))
    return trials, minutes


def frozen_evaluator(root: Path) -> str | None:
    """評価器が凍結されていて一致しているとき、どの凍結かを表す文字列。それ以外は None。"""
    if E.verify(root)["status"] != "frozen":
        return None
    lock = E.read_lock(root)
    return f"世代 {lock['generation']}（{lock['frozen_at']}）"


def minutes_since_start(loop: Loop) -> float:
    return max(0.0, (now() - parse_start(loop.started_at)).total_seconds() / 60)


def describe(loop: Loop) -> str:
    """使った試行数と時間の1行。"""
    return (
        f"試行 {loop.trials_used}/{loop.max_trials}、経過 {math.floor(minutes_since_start(loop))}/{loop.wall_minutes:g} 分"
        f"（{parse_start(loop.started_at):%Y-%m-%d %H:%M} UTC に開始）"
    )


def limits_hit(root: Path, loop: Loop) -> list[str]:
    """当たっている上限の一覧。空なら、次の試行を始めてよい。"""
    hits = []
    if loop.trials_used >= loop.max_trials:
        hits.append("試行数の上限（max_trials）に達した")
    if minutes_since_start(loop) >= loop.wall_minutes:
        hits.append("時間の上限（wall_minutes）に達した")
    if frozen_evaluator(root) != loop.evaluator:
        hits.append("評価器が、ループを始めたときの凍結と一致しない（make verify で確かめ、直さずに人へ報告する）")
    return hits


@click.group()
def cli() -> None:
    """自律ループの上限（試行数・時間・評価器の凍結）を守る。"""


@cli.command()
def start() -> None:
    """評価器の凍結と予算を確かめて、ループを始める。"""
    root, path = C.project_root(), state_path()
    with locked(path):
        if active := load(path):
            raise click.ClickException(
                f"自律ループが既に動いています: {describe(active)}。"
                "前のセッションが落ちて残ったものなら、人が make loop-stop で終えてから始めてください"
            )
        evaluator = frozen_evaluator(root)
        if evaluator is None:
            changed = E.verify(root)["changed"]
            raise click.ClickException(
                f"評価器が凍結後に変わっています: {', '.join(changed)}。人が確かめてから始めてください"
                if changed
                else '評価器が凍結されていません。make freeze REASON="..." で凍結してから始めてください'
            )
        max_trials, wall_minutes = read_budget(root)
        save(path, Loop(now().isoformat(timespec="seconds"), max_trials, wall_minutes, 0, evaluator))
    click.echo(f"自律ループを始めました: 上限は {max_trials} 試行・{wall_minutes:g} 分、評価器は{evaluator}")
    click.echo("上限に達すると make train が止まります。終えるまで、提出とアップロードはできません")


@cli.command()
def check() -> None:
    """次の試行の枠を1つ取る。上限に当たっていれば失敗する。ループの外では何もしない。"""
    path = state_path()
    if load(path) is None:
        return
    with locked(path):
        loop = load(path)  # ロックを待つ間に、ほかの起動が枠を取ったか、人がループを終えたかもしれない
        if loop is None:
            return
        if hits := limits_hit(C.project_root(), loop):
            raise click.ClickException(
                f"自律ループの条件に当たったので、次の試行を始めません: {'、'.join(hits)}。{describe(loop)}。"
                "上限を緩めずに、ここまでの結果を人に報告してください（終えるのは人: make loop-stop）"
            )
        loop = replace(loop, trials_used=loop.trials_used + 1)
        save(path, loop)
    click.echo(f"自律ループ: {describe(loop)}")


@cli.command()
def status() -> None:
    """使った試行数と時間を表示する（枠は取らない）。"""
    loop = load(state_path())
    if loop is None:
        click.echo(NOT_ACTIVE)
        return
    hits = limits_hit(C.project_root(), loop)
    click.echo(f"自律ループ: {describe(loop)}")
    click.echo(f"止まる理由: {'、'.join(hits)}" if hits else "上限の範囲内（次の試行を始められる）")


@cli.command()
def stop() -> None:
    """ループを終えて、使った量と終わった理由を表示する。"""
    path = state_path()
    with locked(path, required=False):
        if not path.exists():
            click.echo(NOT_ACTIVE)
            return
        try:
            loop = load(path)
            reason = "、".join(limits_hit(C.project_root(), loop)) or "上限に達する前に終えた"
            summary = f"自律ループを終えました: {describe(loop)}\n終わった理由: {reason}"
        except Exception:  # 記録や評価器の状態がどう壊れていても、終えることはできるようにする
            summary = "自律ループを終えました（記録か評価器の状態を読めないので、使った量は分かりません）"
        path.unlink()
    click.echo(summary)


if __name__ == "__main__":
    cli()
