"""コードコンペ用: ソースコードを Dataset として送り、推論ノートブックを push する。既定は dry-run。

設計ドキュメント: docs/agentic_kaggle.md（「コードコンペの経路」）
関連: kernel/README.md（推論側の作り）, tools/upload_model.py（モデルの重み）,
      tools/submit.py（ノートブックの出力を提出）, tests/test_push_kaggle.py

使い方（リポジトリのルートで）:
  python -m tools.push_kaggle code --exp exp003_x            # 送るファイルを表示（dry-run）
  python -m tools.push_kaggle code --exp exp003_x --new --execute
  python -m tools.push_kaggle kernel                          # kernel/kernel-metadata.json を検査（dry-run）
  python -m tools.push_kaggle kernel --execute

流れ: 学習（ローカル）→ 重みを upload_model → コードを push_kaggle code →
      推論ノートブックを push_kaggle kernel → 出力を tools.submit --kernel で提出
"""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

import click

from tools import _kaggle as K
from utils import competition as C

CODE_GLOBS = ("utils/**/*.py", "competition/**/*.py", "experiments/__init__.py")
EXP_SUFFIXES = (".py", ".yaml", ".yml", ".json", ".toml")
REQUIRED_KERNEL_KEYS = ("id", "title", "code_file", "language", "kernel_type")


def collect_code_files(root: Path, exps: list[str]) -> list[Path]:
    """Dataset に入れるソースファイル（ルートからの相対パス）を集める。"""
    files: set[Path] = set()
    for pattern in CODE_GLOBS:
        files.update(p.relative_to(root) for p in root.glob(pattern) if p.is_file())
    for exp in exps:
        exp_dir = root / "experiments" / exp
        if not exp_dir.is_dir():
            raise click.ClickException(f"実験フォルダがありません: experiments/{exp}")
        files.update(p.relative_to(root) for p in exp_dir.rglob("*") if p.is_file() and p.suffix in EXP_SUFFIXES)
    return sorted(p for p in files if "__pycache__" not in p.parts)


def _truthy(value) -> bool:
    return str(value).strip().lower() == "true"


def validate_kernel_metadata(meta: dict, kernel_dir: Path, comp: dict) -> tuple[list[str], list[str]]:
    """kernel-metadata.json の検査。(エラー, 警告) を返す。"""
    errors: list[str] = []
    warnings: list[str] = []
    for key in REQUIRED_KERNEL_KEYS:
        if not meta.get(key):
            errors.append(f"{key} が空です")
    if "/" not in str(meta.get("id", "")) or "<" in str(meta.get("id", "")):
        errors.append('id は "ユーザー名/ノートブック名" の形にしてください')
    code_file = meta.get("code_file")
    if code_file and not (kernel_dir / code_file).is_file():
        errors.append(f"code_file が見つかりません: {kernel_dir / code_file}")
    if meta.get("kernel_type") not in ("script", "notebook"):
        errors.append("kernel_type は script か notebook です")
    if any("<" in str(src) for key in ("dataset_sources", "model_sources") for src in meta.get(key, [])):
        errors.append("dataset_sources / model_sources に雛形のままの値（<...>）が残っています")

    slug = comp.get("slug") or ""
    if slug and slug not in meta.get("competition_sources", []):
        errors.append(f"competition_sources に {slug} がありません")
    code = comp.get("code_competition", {})
    if comp.get("is_code_competition") and not code.get("internet", False) and _truthy(meta.get("enable_internet")):
        errors.append("このコンペはインターネット不可です。enable_internet を false にしてください")
    if not _truthy(meta.get("is_private", "true")):
        warnings.append("is_private が false です。コンペ期間中のコード公開はルール違反になることがあります")
    return errors, warnings


@click.group()
def cli() -> None:
    """コードコンペ用の送信コマンド。--execute を付けない限り何も送らない。"""


@cli.command()
@click.option("--exp", "exps", multiple=True, help="一緒に送る実験フォルダ名（複数指定可）")
@click.option("--title", default=None, help="Dataset 名（省略時は <slug>-code）")
@click.option("--user", default=None, help="Kaggle のユーザー名")
@click.option("--new", is_flag=True, help="新しい Dataset として作る（初回だけ）")
@click.option("-m", "--message", default="update code", show_default=True)
@click.option("--execute", is_flag=True, help="実際に送る")
def code(exps: tuple[str, ...], title: str | None, user: str | None, new: bool, message: str, execute: bool) -> None:
    """utils / competition / 指定した実験のソースを Dataset として送る。"""
    root = C.project_root()
    comp = C.load_competition(root)
    title = title or (f"{comp['slug']}-code" if comp.get("slug") else None)
    if not title:
        raise click.ClickException("--title を指定するか、competition/competition.toml に slug を設定してください")
    user = user or K.kaggle_username()
    files = collect_code_files(root, list(exps))

    click.echo(f"Dataset: {user}/{title}（{'新規' if new else '新しいバージョン'}） {len(files)} ファイル")
    for path in files:
        click.echo(f"  {path}")
    stage = root / "tmp" / "kaggle_code"
    args = ["datasets", "create", "-p", str(stage), "-r", "zip"]
    if not new:
        args = ["datasets", "version", "-p", str(stage), "-m", message, "-r", "zip"]
    click.echo("コマンド: kaggle " + " ".join(args))
    if not execute:
        click.echo("dry-run: 何も送っていません（--execute で送信）")
        return

    if stage.exists():
        shutil.rmtree(stage)
    try:
        for rel in files:
            dest = stage / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(root / rel, dest)
        meta = {"id": f"{user}/{title}", "title": title, "licenses": [{"name": "CC0-1.0"}]}
        (stage / "dataset-metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
        out = K.run_kaggle(args)
        click.echo(out.stdout.strip())
        if out.returncode != 0:
            click.echo(out.stderr.strip(), err=True)
            sys.exit(1)
    finally:
        shutil.rmtree(stage, ignore_errors=True)


@cli.command()
@click.option("--dir", "kernel_dir", default="kernel", show_default=True, type=click.Path(path_type=Path))
@click.option("--execute", is_flag=True, help="実際に push する")
def kernel(kernel_dir: Path, execute: bool) -> None:
    """kernel/ の推論ノートブックを検査して push する。"""
    root = C.project_root()
    kernel_dir = kernel_dir if kernel_dir.is_absolute() else root / kernel_dir
    meta_path = kernel_dir / "kernel-metadata.json"
    if not meta_path.exists():
        raise click.ClickException(
            f"{meta_path} がありません。kernel/kernel-metadata.template.json をコピーして埋めてください"
        )
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    errors, warnings = validate_kernel_metadata(meta, kernel_dir, C.load_competition(root))
    click.echo(f"ノートブック: {meta.get('id')}（{meta.get('kernel_type')} / {meta.get('code_file')}）")
    click.echo(
        f"インターネット: {meta.get('enable_internet', 'false')} / GPU: {meta.get('enable_gpu', 'false')} "
        f"/ 非公開: {meta.get('is_private', 'true')}"
    )
    for key in ("competition_sources", "dataset_sources", "model_sources", "kernel_sources"):
        click.echo(f"{key}: {meta.get(key, [])}")
    for text in warnings:
        click.echo(f"警告: {text}")
    for text in errors:
        click.echo(f"エラー: {text}", err=True)
    if errors:
        sys.exit(2)

    args = ["kernels", "push", "-p", str(kernel_dir)]
    click.echo("コマンド: kaggle " + " ".join(args))
    if not execute:
        click.echo("dry-run: 何も送っていません（--execute で push）")
        return
    out = K.run_kaggle(args)
    click.echo(out.stdout.strip())
    if out.returncode != 0:
        click.echo(out.stderr.strip(), err=True)
        sys.exit(1)
    click.echo(
        f"実行状況: kaggle kernels status {meta.get('id')} / ログ: kaggle kernels logs {meta.get('id')} --follow"
    )


if __name__ == "__main__":
    cli()
