"""自律ループ（/kaggle-autoloop）の上限を、文章ではなくコードで守る CLI。

設計ドキュメント: docs/agentic_kaggle.md（「ガードレール」）
関連: .claude/skills/kaggle-autoloop/SKILL.md（手順）, competition/experiment.template.toml（[budget] の雛形）,
      utils/evaluator.py（凍結の検査）, tools/collect_results.py（台帳）, tools/_kaggle.py（ループ中の送信を断る）,
      Makefile（make train が check を先に呼ぶ）, tests/test_loop_guard.py

使い方（リポジトリのルートで）:
  python -m tools.loop_guard start    # 評価器の凍結と予算を確かめて、ループを始める（make loop-start）
  python -m tools.loop_guard check    # 次の試行を始めてよいか（make train が最初に呼ぶ）
  python -m tools.loop_guard status   # 使った試行数と時間（make loop-status）
  python -m tools.loop_guard stop     # ループを終える。送信がまたできるようになるので、人が実行する（make loop-stop）

- 上限は competition/experiment.toml の [budget] max_trials と wall_minutes。始めたときの値を記録に写すので、
  途中で書き換えても延びない。
- 試行数は、始めたあとに台帳（docs/results.tsv）へ増えた行の数。`make results` をまだ流していない実行も、
  出力フォルダにある記録から数える（落ちた実行も入る）。make debug の動作確認は数えない。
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
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path

import click

from tools import _kaggle as K
from tools.collect_results import RESULTS_TSV, read_tsv
from utils import competition as C
from utils import evaluator as E
from utils.artifacts import RESULTS_FILE, STATUS_FILE

NOT_ACTIVE = "自律ループは動いていません"


@dataclass(frozen=True)
class Loop:
    """ループを始めたときの状態と上限。"""

    started_at: str
    max_trials: int
    wall_minutes: float
    rows_at_start: int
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


def load(path: Path) -> Loop | None:
    """記録を読む。ループの外なら None。読めない記録は「ループの外」とみなさず、エラーにする。"""
    if not path.exists():
        return None
    try:
        loop = Loop(**json.loads(path.read_text(encoding="utf-8")))
        datetime.fromisoformat(loop.started_at)
    except (OSError, ValueError, TypeError) as exc:
        raise click.ClickException(
            f"自律ループの記録 {K.LOOP_STATE_FILE} を読めないので、ループ中として扱います（{exc}）。"
            "人が make loop-stop で終えてください"
        ) from exc
    return loop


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
    problems = []
    if type(trials) is not int or trials <= 0:
        problems.append(f"max_trials（試行数）は 1 以上の整数にしてください（いまの値: {trials}）")
    if type(minutes) not in (int, float) or not 0 < minutes < math.inf:
        problems.append(f"wall_minutes（分）は 0 より大きい数にしてください（いまの値: {minutes}）")
    if problems:
        raise click.ClickException(f"{E.SPEC_FILE} の [budget] に上限がありません。" + "。".join(problems))
    return trials, minutes


def count_rows(root: Path) -> int:
    """`make results` を流したときに台帳に載る実行の数（make debug の動作確認を除く）。"""
    rows = {(row["exp"], row["run"]) for row in read_tsv(root / RESULTS_TSV)}
    for run_dir in (root / "output" / "experiments").glob("*/*"):
        if (run_dir / RESULTS_FILE).exists() or (run_dir / STATUS_FILE).exists():
            rows.add((run_dir.parent.name, run_dir.name))
    return sum(not run.endswith("_debug") for _, run in rows)


def frozen_evaluator(root: Path) -> str | None:
    """評価器が凍結されていて一致しているとき、どの凍結かを表す文字列。それ以外は None。"""
    if E.verify(root)["status"] != "frozen":
        return None
    lock = E.read_lock(root)
    return f"世代 {lock['generation']}（{lock['frozen_at']}）"


def measure(root: Path, loop: Loop) -> tuple[str, list[str]]:
    """使った量の1行と、当たっている上限の一覧を返す。"""
    started = datetime.fromisoformat(loop.started_at)
    trials = count_rows(root) - loop.rows_at_start
    minutes = (now() - started).total_seconds() / 60
    usage = (
        f"試行 {trials}/{loop.max_trials}、経過 {math.floor(minutes)}/{loop.wall_minutes:g} 分"
        f"（{started:%Y-%m-%d %H:%M} UTC に開始）"
    )
    hits = []
    if trials >= loop.max_trials:
        hits.append("試行数の上限（max_trials）に達した")
    if minutes >= loop.wall_minutes:
        hits.append("時間の上限（wall_minutes）に達した")
    if frozen_evaluator(root) != loop.evaluator:
        hits.append("評価器が、ループを始めたときの凍結と一致しない（make verify で確かめ、直さずに人へ報告する）")
    return usage, hits


@click.group()
def cli() -> None:
    """自律ループの上限（試行数・時間・評価器の凍結）を守る。"""


@cli.command()
def start() -> None:
    """評価器の凍結と予算を確かめて、ループを始める。"""
    root, path = C.project_root(), state_path()
    if active := load(path):
        raise click.ClickException(
            f"自律ループが既に動いています: {measure(root, active)[0]}。"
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
    started_at = now().isoformat(timespec="seconds")
    save(path, Loop(started_at, max_trials, wall_minutes, count_rows(root), evaluator))
    click.echo(f"自律ループを始めました: 上限は {max_trials} 試行・{wall_minutes:g} 分、評価器は{evaluator}")
    click.echo("上限に達すると make train が止まります。終えるまで、提出とアップロードはできません")


@cli.command()
def check() -> None:
    """次の試行を始めてよいか確かめる。ループの外では何もしない。"""
    loop = load(state_path())
    if loop is None:
        return
    usage, hits = measure(C.project_root(), loop)
    if hits:
        raise click.ClickException(
            f"自律ループの条件に当たったので、次の試行を始めません: {'、'.join(hits)}。{usage}。"
            "上限を緩めずに、ここまでの結果を人に報告してください（終えるのは人: make loop-stop）"
        )
    click.echo(f"自律ループ: {usage}")


@cli.command()
def status() -> None:
    """使った試行数と時間を表示する。"""
    loop = load(state_path())
    if loop is None:
        click.echo(NOT_ACTIVE)
        return
    usage, hits = measure(C.project_root(), loop)
    click.echo(f"自律ループ: {usage}")
    click.echo(f"止まる理由: {'、'.join(hits)}" if hits else "上限の範囲内（次の試行を始められる）")


@cli.command()
def stop() -> None:
    """ループを終えて、使った量と終わった理由を表示する。"""
    path = state_path()
    try:
        loop = load(path)
    except click.ClickException:
        path.unlink()
        click.echo("自律ループを終えました（記録が壊れていたので、使った量は分かりません）")
        return
    if loop is None:
        click.echo(NOT_ACTIVE)
        return
    usage, hits = measure(C.project_root(), loop)
    path.unlink()
    click.echo(f"自律ループを終えました: {usage}")
    click.echo(f"終わった理由: {'、'.join(hits) or '上限に達する前に終えた'}")


if __name__ == "__main__":
    cli()
