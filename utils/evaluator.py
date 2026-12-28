"""評価コードの凍結（freeze）と検証（verify）。

設計ドキュメント: docs/agentic_kaggle.md（「評価コードの凍結」）
関連: tools/evaluator_lock.py（CLI）, .claude/hooks/protect_paths.py（編集のブロック）,
      utils/artifacts.py（results.json に凍結状態を記録）, tests/test_evaluator.py

考え方（karpathy/autoresearch の「エージェントは評価器を触れない」と、
nstack の `research freeze` / `verify-frozen` と同じ）:
  指標・CV ループ・fold を「評価器」としてハッシュで固定し、スコアを上げる目的で
  書き換えられないようにする。直す必要が出たら理由を付けて再凍結し、世代番号を上げる。
  世代が違う結果同士は比較しない。
"""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import tomllib
from datetime import UTC, datetime
from pathlib import Path

LOCK_FILE = "competition/evaluator.lock.json"
SPEC_FILE = "competition/experiment.toml"
# 指標・CV ループ・fold の作り方に加えて、「比較してよい実験か」を決める記録側のコード、
# アンサンブルの採点、台帳の系列とベストの選び方、凍結の検査そのものも対象にする
DEFAULT_FILES = (
    "competition/metric.py",
    "utils/cv.py",
    "utils/folds.py",
    "utils/artifacts.py",
    "utils/runner.py",
    "utils/evaluator.py",
    "tools/hill_climb.py",
    "tools/collect_results.py",
)
CODE_GLOB = "competition/**/*.py"  # metric.py が import する補助ファイル
FOLD_GLOB = "output/folds/*.csv"
GENERATED_PREFIX = "output/"  # Git 管理外の生成物。別の環境では、最初の実行で作り直される

# CLI の終了コード（nstack と揃える）
EXIT_OK = 0
EXIT_ERROR = 1
EXIT_CHANGED = 5


class EvaluatorError(RuntimeError):
    pass


def project_root() -> Path:
    return Path(__file__).resolve().parent.parent


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _git_commit(root: Path) -> str | None:
    try:
        out = subprocess.run(["git", "rev-parse", "HEAD"], cwd=root, capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.SubprocessError):
        return None
    return out.stdout.strip() if out.returncode == 0 else None


def _checked_relative(rel: str, root: Path) -> str:
    """凍結対象のパスを、ルートからの相対パス（/ 区切り）に揃える。ルートの外は受け付けない。

    `..` を畳むだけで、シンボリックリンクは解決しない（`output/` をデータ用ディスクへのリンクに
    している環境で、fold 表が「プロジェクトの外」と判定されないようにするため）。
    """
    base = os.path.normpath(str(root))
    full = os.path.normpath(os.path.join(base, rel))
    if full != base and not full.startswith(base + os.sep):
        raise EvaluatorError(f"凍結対象はプロジェクトの中のファイルにしてください: {rel}")
    return Path(os.path.relpath(full, base)).as_posix()


def evaluator_files(root: Path | None = None) -> list[str]:
    """凍結対象のファイル（プロジェクトルートからの相対パス）を返す。

    DEFAULT_FILES、competition/ の下の .py、作成済みの fold 表は、必ず対象になる。competition/experiment.toml の
    `[evaluator] files`（nstack と共用）は、対象を「足す」ための一覧で、減らすことはできない。
    一覧に書き忘れただけで凍結から外れたり、一覧の有無で評価器のハッシュ（系列）が
    変わったりしないようにするため。
    """
    root = root or project_root()
    files = list(DEFAULT_FILES)
    code = (p.relative_to(root) for p in root.glob(CODE_GLOB))
    # 隠しフォルダ（Jupyter が控えを作る .ipynb_checkpoints など）の中身は import されないので除く
    code = sorted(p.as_posix() for p in code if not any(part.startswith(".") for part in p.parts))
    files += [f for f in code if f not in files]
    spec = root / SPEC_FILE
    if spec.exists():
        section = tomllib.loads(spec.read_text(encoding="utf-8")).get("evaluator", {})
        listed = section.get("files", []) if isinstance(section, dict) else None
        if not isinstance(listed, list):
            raise EvaluatorError(f'{SPEC_FILE} の [evaluator] files は ["a.py", "b.py"] のような一覧にしてください')
        files += [f for f in (_checked_relative(str(item), root) for item in listed) if f not in files]
    tables = sorted(p.relative_to(root).as_posix() for p in root.glob(FOLD_GLOB))
    return files + [t for t in tables if t not in files]


def _digest(hashes: dict[str, str]) -> str:
    """ファイルごとのハッシュ（fold 表を除く）を1つにまとめた短いハッシュ。"""
    digest = hashlib.sha256()
    for rel in sorted(f for f in hashes if not f.startswith(GENERATED_PREFIX)):
        digest.update(rel.encode())
        digest.update(hashes[rel].encode())
    return digest.hexdigest()[:12]


def code_digest(root: Path | None = None) -> str:
    """評価器のコード（fold 表を除く）の内容を表す短いハッシュ。

    凍結しているかどうかに関係なく、評価器の中身が同じ実験どうしだけを比べるために
    results.json に記録する（fold 表の違いは fold の fingerprint で別に見る）。
    """
    root = root or project_root()
    code = [f for f in evaluator_files(root) if not f.startswith(GENERATED_PREFIX)]
    return _digest({f: _sha256(root / f) if (root / f).is_file() else "missing" for f in code})


def read_lock(root: Path | None = None) -> dict | None:
    path = (root or project_root()) / LOCK_FILE
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def freeze(root: Path | None = None, *, reason: str | None = None, refreeze: bool = False) -> dict:
    """評価器のハッシュを記録する。既に凍結済みなら refreeze=True と理由が要る。

    履歴には、人が「何を直した再凍結か」を後から確かめられるよう、前の世代から変わったファイル
    （増えたもの・対象から外れたものを含む）、前の世代の digest（台帳の eval_digest と同じ値）、
    そのときの git のコミットを残す。
    """
    root = root or project_root()
    previous = read_lock(root)
    if previous and not refreeze:
        raise EvaluatorError("既に凍結されています。直す必要があるなら理由を付けて再凍結してください（make refreeze）")
    if previous and not (reason or "").strip():
        raise EvaluatorError("再凍結には理由が必要です（REASON=...）")
    hashes = {}
    for rel in evaluator_files(root):
        path = root / rel
        if not path.is_file():
            raise EvaluatorError(f"凍結対象のファイルがありません: {rel}")
        hashes[rel] = _sha256(path)
    now = datetime.now(UTC).isoformat(timespec="seconds")
    generation = (previous or {}).get("generation", 0) + 1
    history = list((previous or {}).get("history", []))
    before = (previous or {}).get("files", {})
    commit = _git_commit(root)
    history.append(
        {
            "generation": generation,
            "at": now,
            "reason": (reason or "初回の凍結").strip(),
            "git_commit": commit,
            "previous_digest": _digest(before) if previous else None,
            "changed": sorted(f for f in {*before, *hashes} if before.get(f) != hashes.get(f)) if previous else [],
        }
    )
    lock = {
        "generation": generation,
        "frozen_at": now,
        "git_commit": commit,
        "files": hashes,
        "history": history,
    }
    path = root / LOCK_FILE
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(lock, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return lock


def verify(root: Path | None = None) -> dict:
    """凍結状態を返す。

    status:
      unfrozen  まだ凍結していない
      frozen    凍結済みで、記録したハッシュと一致している
      changed   凍結後に書き換えられたか、対象のファイルが増えた・減った（changed に該当ファイル）
    missing には、凍結時にはあったが今は無い生成物（Git 管理外の fold 表）が入る。
    別の環境に clone した直後はこの状態で、最初の実行で同じ内容が作り直される
    （作り直した内容が違えば changed になる）。
    """
    root = root or project_root()
    lock = read_lock(root)
    if lock is None:
        return {"status": "unfrozen", "generation": 0, "changed": [], "missing": []}
    changed, missing = [], []
    for rel, expected in lock.get("files", {}).items():
        path = root / rel
        if not path.is_file():
            (missing if rel.startswith(GENERATED_PREFIX) else changed).append(rel)
        elif _sha256(path) != expected:
            changed.append(rel)
    # 凍結のあとで対象に増えたファイルと、対象から外れたファイル（一覧から消すと、本体が残っていても digest は変わる）。
    # 増えた fold 表は、使おうとした実験の側で止める（utils/runner.py）
    try:
        differs = set(evaluator_files(root)) ^ set(lock.get("files", {}))
        changed += sorted(f for f in differs - set(changed) if not f.startswith(GENERATED_PREFIX))
    except (EvaluatorError, ValueError):  # 対象の一覧（SPEC_FILE）を読めないので、増えていないとは言えない
        changed.append(SPEC_FILE)
    return {
        "status": "changed" if changed else "frozen",
        "generation": lock.get("generation", 1),
        "changed": changed,
        "missing": missing,
    }


def frozen_paths(root: Path | None = None) -> set[Path]:
    """凍結中のファイルの絶対パス。フック（編集ブロック）から使う。"""
    root = root or project_root()
    lock = read_lock(root)
    if lock is None:
        return set()
    return {(root / rel).resolve() for rel in lock.get("files", {})}
