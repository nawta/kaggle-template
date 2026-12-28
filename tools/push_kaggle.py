"""コードコンペ用: ソースコードを Dataset として送り、推論ノートブックを push する。既定は dry-run。

設計ドキュメント: docs/agentic_kaggle.md（「コードコンペの経路」）
関連: kernel/README.md（推論側の作り）, tools/upload_model.py（モデルの重み）,
      tools/submit.py（ノートブックの出力を提出）, tests/test_tools_misc.py

使い方（リポジトリのルートで）:
  python -m tools.push_kaggle code --exp exp003_x            # 送るファイルを表示（dry-run）
  python -m tools.push_kaggle code --exp exp003_x --new --execute
  python -m tools.push_kaggle kernel                          # kernel/kernel-metadata.json を検査（dry-run）
  python -m tools.push_kaggle kernel --execute

流れ: 学習（ローカル）→ 重みを upload_model → コードを push_kaggle code →
      推論ノートブックを push_kaggle kernel → 出力を tools.submit --kernel で提出

終了コード: 0 正常 / 1 送信に失敗 / 2 検査で不合格 / 3 成功を確認できない
"""

from __future__ import annotations

import json
import re
import shutil
import sys
import tempfile
from pathlib import Path

import click

from tools import _kaggle as K
from utils import competition as C
from utils import evaluator as E

# 推論側が学習と同じ設定・同じ fold で動くよう、コンペの設定と共有 fold 表も一緒に送る。
# 指定した実験の学習の記録（results.json。学習で実際に使われた設定が入っている）も送る
RECORD_GLOB = "output/experiments/{exp}/*/results.json"
CODE_GLOBS = (
    "utils/**/*.py",
    "competition/**/*.py",
    "competition/*.toml",
    "experiments/__init__.py",
    "output/folds/*.csv",
    "output/folds/*.csv.meta.json",
)
EXP_SUFFIXES = (".py", ".yaml", ".yml", ".json", ".toml")
# 実験フォルダの中にあっても送らないもの（認証情報と、実行時にできる記録）
SKIP_DIRS = ("__pycache__", "wandb", "outputs", "multirun")
SKIP_NAMES = ("kaggle.json", "netrc", "id_rsa", "id_ed25519")
# 名前（拡張子を除く）の最後の単語がこれに当たるファイルは、認証情報とみなして送らない
# （access_token.json、tokens.json、service-account.json、gcp_key.json、secrets.yaml など）。
# 単語は . _ - で区切る。special_tokens_map.json や tokenizer.json は「最後の単語」ではないので当たらない。
# ソースコード（.py）は名前では判断しない（token.py や password_policy.py は普通のコードでありうる）
SECRET_STEM = re.compile(
    r"(^|[._-])(secrets?|tokens?|credentials?|passwords?|passwd|netrc|service[_-]?accounts?"
    r"|(api[_-]?|private[_-]?)?keys?)$",
    re.IGNORECASE,
)
# 中身が認証情報に見える形（名前に関係なく、小さいテキストファイルの中身を調べる）
SECRET_CONTENT = (
    ("Kaggle の API トークン", re.compile(r"KGAT_[A-Za-z0-9]{16,}")),
    ("秘密鍵", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("kaggle.json の形", re.compile(r'"username"\s*:\s*"[^"]+"\s*,\s*"key"\s*:\s*"[0-9a-fA-F]{20,}"')),
    (
        "サービスのトークン",
        re.compile(
            r"\b(hf_[A-Za-z0-9]{30,}|sk-[A-Za-z0-9_-]{20,}|ghp_[A-Za-z0-9]{36}|AKIA[0-9A-Z]{16}|wandb_v1_\w{20,})"
        ),
    ),
    (
        "API キーやパスワードの代入",
        re.compile(
            r"""(?i)(api[_-]?key|secret|passw(or)?d|token)["']?\s*[:=]\s*["'][A-Za-z0-9_+=.-]{20,}["']""",
        ),
    ),
)
MAX_SCAN_BYTES = 200_000  # これより大きいファイルは中身を調べない（学習済みの重みなどは対象の拡張子に入らない）
REQUIRED_KERNEL_KEYS = ("id", "title", "code_file", "language", "kernel_type")
EXP_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")


def _in_skipped_dir(rel: Path) -> bool:
    """実行時にできる記録（wandb など）と隠しフォルダの中身は送らない。"""
    return any(part in SKIP_DIRS or part.startswith(".") for part in rel.parts[:-1])


def secret_reason(root: Path, rel: Path) -> str | None:
    """認証情報らしいファイルなら、送らない理由を返す（鍵そのものは理由に含めない）。"""
    name = rel.name
    if name.startswith(".") or name in SKIP_NAMES:
        return "認証情報らしい名前"
    if rel.suffix != ".py" and SECRET_STEM.search(name[: -len(rel.suffix)] if rel.suffix else name):
        return "認証情報らしい名前"
    path = root / rel
    try:
        if path.stat().st_size > MAX_SCAN_BYTES:
            return None
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    for label, pattern in SECRET_CONTENT:
        if pattern.search(text):
            return f"中身が認証情報らしい: {label}"
    return None


def _candidates(root: Path, exps: list[str]) -> list[Path]:
    files: set[Path] = set()
    for pattern in CODE_GLOBS:
        files.update(p.relative_to(root) for p in root.glob(pattern) if p.is_file())
    # 評価器の既定の対象（コードと fold 表）は必ず候補に入れる。欠けると Kaggle 側のハッシュがローカルと変わる
    always = {*E.DEFAULT_FILES, *(p.relative_to(root).as_posix() for p in root.glob(E.CODE_GLOB))}
    files.update(Path(rel) for rel in always if (root / rel).is_file())
    for exp in exps:
        if not EXP_NAME.match(exp) or ".." in exp:
            raise click.ClickException(f"--exp は experiments/ 直下のフォルダ名にしてください: {exp!r}")
        exp_dir = root / "experiments" / exp
        if not exp_dir.is_dir():
            raise click.ClickException(f"実験フォルダがありません: experiments/{exp}")
        files.update(p.relative_to(root) for p in exp_dir.rglob("*") if p.is_file() and p.suffix in EXP_SUFFIXES)
        files.update(p.relative_to(root) for p in root.glob(RECORD_GLOB.format(exp=exp)) if p.is_file())
    return sorted(p for p in files if not _in_skipped_dir(p))


def collect_code_files(root: Path, exps: list[str]) -> list[Path]:
    """Dataset に入れるファイル（ルートからの相対パス）を集める。

    評価器の凍結対象が、最終的に送る一覧から欠けるときは止める。[evaluator] files で足されたものは
    「凍結の対象」であって「送ってよいもの」とは限らないので、黙って足しも外しもしない。凍結していれば、
    凍結の記録にあるファイルが手元から消えていても（まだ作り直していない fold 表も）止める。
    """
    files = [p for p in _candidates(root, exps) if secret_reason(root, p) is None]
    shipped = {p.as_posix() for p in files}
    try:
        frozen = (E.read_lock(root) or {}).get("files", {})
        covered = dict.fromkeys([*E.evaluator_files(root), *frozen])
    except E.EvaluatorError as exc:
        raise click.ClickException(str(exc)) from exc
    if gone := [rel for rel in frozen if not (root / rel).is_file()]:
        raise click.ClickException(
            f"凍結の記録（{E.LOCK_FILE}）にあるファイルが手元にありません: {', '.join(gone)}。"
            "このまま送ると、Kaggle 側の評価器のハッシュか fold 表が、凍結したものと変わります。"
            "コードは Git から戻し、fold 表は凍結した環境の output/folds/ からコピーしてください"
            "（要らなくなったファイルなら、人が確かめてから再凍結して記録から外す）"
        )
    missing = [rel for rel in covered if (root / rel).is_file() and rel not in shipped]
    if missing:
        raise click.ClickException(
            f"評価器の凍結対象のうち、Kaggle へ送る束に入らないファイルがあります: {', '.join(missing)}。"
            f"送るのは、utils/ と competition/ の .py、competition/ 直下の .toml、選んだ実験フォルダの {'・'.join(EXP_SUFFIXES)} です"
            "（認証情報らしいものは除く）。"
            "このまま送ると Kaggle 側の評価器のハッシュがローカルと変わり、run が別の系列になります。"
            "送ってよいファイルなら、そこへ移して [evaluator] files のパスも直し、送れないものなら competition/experiment.toml の [evaluator] files から外してください。"
        )
    return files


def withheld_files(root: Path, exps: list[str]) -> list[tuple[Path, str]]:
    """拡張子は対象だが、認証情報らしいので送らないファイルと、その理由。dry-run で見せる。"""
    out = []
    for path in _candidates(root, exps):
        reason = secret_reason(root, path)
        if reason:
            out.append((path, reason))
    return out


def _competition(root: Path) -> dict:
    try:
        return C.load_competition(root)
    except C.CompetitionError as exc:
        raise click.ClickException(str(exc)) from exc


def _truthy(value) -> bool:
    return str(value).strip().lower() == "true"


def _finish(out) -> None:
    """kaggle CLI の結果を表示し、成功を確認できなければ非ゼロで終了する。"""
    click.echo(out.stdout.strip())
    state, reason = K.push_outcome(out)
    if state != "ok":
        if out.stderr.strip():
            click.echo(out.stderr.strip(), err=True)
        click.echo(f"エラー: {reason}", err=True)
        sys.exit(1 if state == "failed" else 3)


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
    # kaggle CLI は enable_internet が無いと true として送る（ドキュメントの記載は false）。
    # 書き忘れでインターネット有効のノートブックにならないよう、未指定は true と同じに扱う
    internet = _truthy(meta.get("enable_internet", "true"))
    if "enable_internet" not in meta:
        warnings.append("enable_internet が未指定です。kaggle CLI は未指定を true として扱うので、明示してください")
    if comp.get("is_code_competition") and not code.get("internet", False) and internet:
        errors.append('このコンペはインターネット不可です。enable_internet を "false" と明示してください')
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
    K.refuse_execute_in_dry_run(execute)
    root = C.project_root()
    comp = _competition(root)
    title = title or (f"{comp['slug']}-code" if comp.get("slug") else None)
    if not title:
        raise click.ClickException("--title を指定するか、competition/competition.toml に slug を設定してください")
    user = user or K.kaggle_username()
    files = collect_code_files(root, list(exps))

    click.echo(f"Dataset: {user}/{title}（{'新規' if new else '新しいバージョン'}・非公開） {len(files)} ファイル")
    for path in files:
        click.echo(f"  {path}")
    for path, reason in withheld_files(root, list(exps)):
        click.echo(f"  送らない（{reason}）: {path}")

    def command(stage: str) -> list[str]:
        if new:
            return ["datasets", "create", "-p", stage, "-r", "zip"]
        return ["datasets", "version", "-p", stage, "-m", message, "-r", "zip"]

    click.echo("コマンド: kaggle " + " ".join(command("<一時フォルダ>")))
    if not execute:
        click.echo("dry-run: 何も送っていません（--execute で送信）")
        return

    # 送るファイルは、毎回べつの一時フォルダに集める（同時に実行しても混ざらず、プロジェクトの中に残らない）
    stage = Path(tempfile.mkdtemp(prefix="kaggle_code_"))
    args = command(str(stage))
    try:
        for rel in files:
            dest = stage / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(root / rel, dest)
        meta = {"id": f"{user}/{title}", "title": title, "licenses": [{"name": "CC0-1.0"}]}
        (stage / "dataset-metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
        try:
            out = K.run_kaggle(args)
        except K.KaggleCliError as exc:
            raise click.ClickException(str(exc)) from exc
    finally:
        shutil.rmtree(stage, ignore_errors=True)
    _finish(out)


@cli.command()
@click.option("--dir", "kernel_dir", default="kernel", show_default=True, type=click.Path(path_type=Path))
@click.option("--execute", is_flag=True, help="実際に push する")
def kernel(kernel_dir: Path, execute: bool) -> None:
    """kernel/ の推論ノートブックを検査して push する。"""
    K.refuse_execute_in_dry_run(execute)
    root = C.project_root()
    kernel_dir = kernel_dir if kernel_dir.is_absolute() else root / kernel_dir
    meta_path = kernel_dir / "kernel-metadata.json"
    if not meta_path.exists():
        raise click.ClickException(
            f"{meta_path} がありません。kernel/kernel-metadata.template.json をコピーして埋めてください"
        )
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    errors, warnings = validate_kernel_metadata(meta, kernel_dir, _competition(root))
    click.echo(f"ノートブック: {meta.get('id')}（{meta.get('kernel_type')} / {meta.get('code_file')}）")
    click.echo(
        f"インターネット: {meta.get('enable_internet', 'true（未指定）')} / GPU: {meta.get('enable_gpu', 'false')} "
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
    try:
        out = K.run_kaggle(args)
    except K.KaggleCliError as exc:
        raise click.ClickException(str(exc)) from exc
    _finish(out)
    click.echo(
        f"実行状況: kaggle kernels status {meta.get('id')} / ログ: kaggle kernels logs {meta.get('id')} --follow"
    )


if __name__ == "__main__":
    cli()
