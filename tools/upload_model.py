"""学習済みモデルを Kaggle Dataset としてアップロードする。

設計ドキュメント: docs/agentic_kaggle.md（「コードコンペの経路」）
関連: tools/push_kaggle.py（コードとノートブックの送信）, tools/_kaggle.py（ユーザー名の解決）

使い方（リポジトリのルートで）:
  python -m tools.upload_model --dir output/experiments/exp001_x --title exp001-x-model --dry-run
  python -m tools.upload_model --dir output/experiments/exp001_x --title exp001-x-model --new
  python -m tools.upload_model --dir output/experiments/exp001_x --title exp001-x-model      # 2回目以降

`--extensions` に一致するファイルだけを、フォルダ構造を保ったまま送る。
"""

from __future__ import annotations

import json
import shutil
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import click

from tools._kaggle import kaggle_username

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
@click.option("--dry-run", is_flag=True, help="送るファイルを表示するだけ")
def main(
    title: str,
    source_dir: Path,
    extensions: tuple[str, ...],
    user_name: str | None,
    new: bool,
    notes: str | None,
    dry_run: bool,
) -> None:
    """extensions に一致するファイルを dir 以下から集め、Kaggle Dataset にアップロードする。"""
    user_name = user_name or kaggle_username()
    if not source_dir.is_dir():
        raise click.ClickException(f"フォルダがありません: {source_dir}")

    planned = copy_files_with_exts(source_dir, source_dir, list(extensions), dry_run=True)
    if not planned:
        raise click.ClickException(f"{source_dir} に {list(extensions)} に一致するファイルがありません")
    total = sum((source_dir / p).stat().st_size for p in planned)
    click.echo(f"Dataset: {user_name}/{title}（{'新規' if new else '新しいバージョン'}）")
    click.echo(f"{len(planned)} ファイル / {total / 1e6:.1f} MB")
    for path in planned[:30]:
        click.echo(f"  {path}")
    if len(planned) > 30:
        click.echo(f"  … ほか {len(planned) - 30} ファイル")
    if dry_run:
        click.echo("dry-run: 何も送っていません")
        return

    from kaggle.api.kaggle_api_extended import KaggleApi

    tmp_dir = Path("./tmp/upload_model")
    if tmp_dir.exists():
        shutil.rmtree(tmp_dir)
    tmp_dir.mkdir(parents=True)
    try:
        copy_files_with_exts(source_dir, tmp_dir, list(extensions))
        dataset_metadata: dict[str, Any] = {
            "id": f"{user_name}/{title}",
            "licenses": [{"name": "CC0-1.0"}],
            "title": title,
        }
        (tmp_dir / "dataset-metadata.json").write_text(json.dumps(dataset_metadata, indent=4), encoding="utf-8")

        api = KaggleApi()
        api.authenticate()
        if new:
            api.dataset_create_new(folder=str(tmp_dir), dir_mode="tar", convert_to_csv=False, public=False)
        else:
            api.dataset_create_version(
                folder=str(tmp_dir),
                version_notes=notes or datetime.now(UTC).strftime("update %Y-%m-%d %H:%M UTC"),
                dir_mode="tar",
                convert_to_csv=False,
            )
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


if __name__ == "__main__":
    main()
