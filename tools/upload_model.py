"""学習済みモデルを Kaggle Dataset としてアップロードする。

設計ドキュメント: docs/agentic_kaggle.md（「コードコンペの経路」）
関連: tools/push_kaggle.py（コードとノートブックの送信）, tools/_kaggle.py（CLI の呼び出しと結果の判定）,
      tests/test_tools_misc.py

使い方（リポジトリのルートで）:
  python -m tools.upload_model --dir output/experiments/exp001_x --title exp001-x-model               # 送る内容を表示（dry-run）
  python -m tools.upload_model --dir output/experiments/exp001_x --title exp001-x-model --new --execute
  python -m tools.upload_model --dir output/experiments/exp001_x --title exp001-x-model --execute     # 2回目以降

`--extensions` に一致するファイルだけを、フォルダ構造を保ったまま送る。
既定は dry-run で、`--execute` を付けたときだけ送る（他のツールと同じ。以前の版は既定で送っていた）。
送信は kaggle CLI で行い、成功の文言を確認できなければ失敗として終了する。

終了コード: 0 正常 / 1 送信に失敗 / 3 成功を確認できない
"""

from __future__ import annotations

import json
import shutil
import sys
import tempfile
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import click

from tools import _kaggle as K

DEFAULT_PATTERNS = ("best_model.pt", "config.yaml", "results.json", ".hydra/*.yaml")


def copy_files_with_exts(source_dir: Path, dest_dir: Path, exts: list[str], *, dry_run: bool = False) -> list[Path]:
    """source_dir 以下で `*<ext>` に一致するファイルを、相対パスを保って dest_dir にコピーする。

    戻り値はコピーした（dry_run のときはコピー予定の）相対パスの一覧。
    """
    copied: list[Path] = []
    for ext in exts:
        for source_path in sorted(source_dir.rglob(f"*{ext}")):
            if not source_path.is_file():
                continue
            relative_path = source_path.relative_to(source_dir)
            if relative_path in copied:
                continue
            copied.append(relative_path)
            if dry_run:
                continue
            dest_path = dest_dir / relative_path
            dest_path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source_path, dest_path)
    return copied


@click.command()
@click.option("--title", "-t", default="kami-model", show_default=True)
@click.option("--dir", "-d", "source_dir", type=click.Path(path_type=Path), default="./output/experiments")
@click.option(
    "--extensions",
    "-e",
    multiple=True,
    default=DEFAULT_PATTERNS,
    show_default=True,
    help="送るファイルの末尾パターン（複数指定可）",
)
@click.option("--user_name", "-u", default=None, help="Kaggle のユーザー名（省略時は環境変数や kaggle.json から）")
@click.option("--new", "-n", is_flag=True, help="新しい Dataset として作る（初回だけ）")
@click.option("--notes", default=None, help="バージョンのメモ（省略時は日時）")
@click.option("--execute", is_flag=True, help="実際に送る（付けなければ dry-run）")
@click.option("--dry-run", is_flag=True, help="送るファイルを表示するだけ（既定の動作。互換のために残している）")
def main(
    title: str,
    source_dir: Path,
    extensions: tuple[str, ...],
    user_name: str | None,
    new: bool,
    notes: str | None,
    execute: bool,
    dry_run: bool,
) -> None:
    """extensions に一致するファイルを dir 以下から集め、Kaggle Dataset にアップロードする。"""
    if execute and dry_run:
        raise click.ClickException("--execute と --dry-run は同時に指定できません")
    K.refuse_execute_in_dry_run(execute)
    user_name = user_name or K.kaggle_username()
    if not source_dir.is_dir():
        raise click.ClickException(f"フォルダがありません: {source_dir}")

    planned = copy_files_with_exts(source_dir, source_dir, list(extensions), dry_run=True)
    if not planned:
        raise click.ClickException(f"{source_dir} に {list(extensions)} に一致するファイルがありません")
    total = sum((source_dir / p).stat().st_size for p in planned)
    click.echo(f"Dataset: {user_name}/{title}（{'新規' if new else '新しいバージョン'}・非公開）")
    click.echo(f"{len(planned)} ファイル / {total / 1e6:.1f} MB")
    for path in planned[:30]:
        click.echo(f"  {path}")
    if len(planned) > 30:
        click.echo(f"  … ほか {len(planned) - 30} ファイル")

    message = notes or datetime.now(UTC).strftime("update %Y-%m-%d %H:%M UTC")

    def command(stage: str) -> list[str]:
        # フォルダ構造を保つために tar でまとめ、表形式のファイルを CSV に変換させない
        if new:
            return ["datasets", "create", "-p", stage, "-r", "tar", "--keep-tabular"]
        return ["datasets", "version", "-p", stage, "-m", message, "-r", "tar", "--keep-tabular"]

    click.echo("コマンド: kaggle " + " ".join(repr(a) if " " in a else a for a in command("<一時フォルダ>")))
    if not execute:
        click.echo("dry-run: 何も送っていません（--execute で送信）")
        return

    # 送るファイルは、毎回べつの一時フォルダに集める（同時に実行しても混ざらず、プロジェクトの中に残らない）
    tmp_dir = Path(tempfile.mkdtemp(prefix="kaggle_model_"))
    args = command(str(tmp_dir))
    try:
        copy_files_with_exts(source_dir, tmp_dir, list(extensions))
        dataset_metadata: dict[str, Any] = {
            "id": f"{user_name}/{title}",
            "licenses": [{"name": "CC0-1.0"}],
            "title": title,
        }
        (tmp_dir / "dataset-metadata.json").write_text(json.dumps(dataset_metadata, indent=4), encoding="utf-8")
        try:
            out = K.run_kaggle(args)
        except K.KaggleCliError as exc:
            raise click.ClickException(str(exc)) from exc
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)
    click.echo(out.stdout.strip())
    state, reason = K.push_outcome(out)
    if state != "ok":
        if out.stderr.strip():
            click.echo(out.stderr.strip(), err=True)
        click.echo(f"エラー: {reason}", err=True)
        sys.exit(1 if state == "failed" else 3)


if __name__ == "__main__":
    main()
