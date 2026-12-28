"""評価コードの凍結 CLI。

設計ドキュメント: docs/agentic_kaggle.md（「評価コードの凍結」）
関連: utils/evaluator.py（本体）, .claude/hooks/protect_paths.py（凍結中の編集をブロック）,
      .github/workflows/ci.yml（verify --base を呼ぶ）, tests/test_tools_misc.py, tests/test_evaluator.py

使い方（リポジトリのルートで）:
  python -m tools.evaluator_lock status
  python -m tools.evaluator_lock freeze --reason "CV 設計を確定"
  python -m tools.evaluator_lock refreeze --reason "指標のバグ修正"
  python -m tools.evaluator_lock verify [--strict] [--base <コミット>]

終了コード: 0 正常 / 1 エラー（--strict で未凍結、--base のコミットを読めない場合を含む） /
            5 凍結後に書き換えあり（--base のコミットにあった記録の削除と、再凍結を通さない書き換えを含む）
"""

from __future__ import annotations

import re
import sys

import click

from utils import evaluator as E

# GitHub は、新しいブランチの最初のプッシュで、前のコミットとして 0 だけの SHA を渡す
NO_BASE = re.compile(r"(0{40}|0{64})?")


@click.group()
def cli() -> None:
    """指標・CV ループ・fold・結果の記録を「評価器」として固定する。"""


def _print_state(state: dict) -> None:
    label = {"unfrozen": "未凍結", "frozen": "凍結中（一致）", "changed": "凍結後に変更あり"}[state["status"]]
    click.echo(f"評価器: {label} / 世代 {state['generation']}")
    for rel in state["changed"]:
        click.echo(f"  変更: {rel}")
    for rel in state.get("missing", []):
        click.echo(f"  未生成: {rel}（Git 管理外の生成物。次の実行で作り直され、内容が違えば「変更あり」になる）")


@cli.command()
def status() -> None:
    """凍結状態と対象ファイルを表示する。"""
    _print_state(E.verify())
    lock = E.read_lock()
    files = list(lock["files"]) if lock else E.evaluator_files()
    click.echo("対象ファイル:" if lock else "凍結するとこのファイルが対象になります:")
    for rel in files:
        click.echo(f"  {rel}")
    for item in (lock or {}).get("history", []):
        click.echo(f"  世代 {item['generation']}: {item['at']} {item['reason']}")
        if item.get("changed"):  # 以前の版で作った履歴には無い
            click.echo(
                f"    変更: {', '.join(item['changed'])}"
                f"（前の digest {item['previous_digest']}、commit {(item['git_commit'] or '不明')[:7]}）"
            )


@cli.command()
@click.option("--reason", default=None, help="凍結の理由（履歴に残る）")
def freeze(reason: str | None) -> None:
    """初回の凍結。"""
    try:
        lock = E.freeze(reason=reason)
    except E.EvaluatorError as exc:
        click.echo(f"エラー: {exc}", err=True)
        sys.exit(E.EXIT_ERROR)
    click.echo(f"凍結しました（世代 {lock['generation']}、{len(lock['files'])} ファイル）")


@cli.command()
@click.option("--reason", required=True, help="再凍結の理由（必須。履歴に残る）")
def refreeze(reason: str) -> None:
    """評価器を直したあとの再凍結。世代が上がり、以前の結果とは比較できなくなる。"""
    try:
        lock = E.freeze(reason=reason, refreeze=True)
    except E.EvaluatorError as exc:
        click.echo(f"エラー: {exc}", err=True)
        sys.exit(E.EXIT_ERROR)
    click.echo(f"再凍結しました（世代 {lock['generation']}）。これより前の世代の CV とは比較しないでください")


@cli.command()
@click.option("--strict", is_flag=True, help="未凍結もエラーにする")
@click.option("--base", default=None, help="変更前のコミット。凍結の記録の削除と、手での書き換えも調べる")
def verify(strict: bool, base: str | None) -> None:
    """凍結後に書き換えられていないか確かめる。"""
    if base is not None and NO_BASE.fullmatch(base):
        click.echo("比べるコミットがないので、凍結の記録の削除と書き換えは調べません")
    elif base is not None:
        try:
            tampering = E.lock_tampering(base)
        except E.EvaluatorError as exc:
            click.echo(f"エラー: {exc}", err=True)
            sys.exit(E.EXIT_ERROR)
        if tampering:
            click.echo(f"エラー: {tampering}", err=True)
            sys.exit(E.EXIT_CHANGED)
    state = E.verify()
    _print_state(state)
    if state["status"] == "changed":
        sys.exit(E.EXIT_CHANGED)
    if state["status"] == "unfrozen" and strict:
        sys.exit(E.EXIT_ERROR)


if __name__ == "__main__":
    cli()
