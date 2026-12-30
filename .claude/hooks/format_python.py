#!/usr/bin/env python3
"""PostToolUse フック（Edit / Write / MultiEdit）: 編集した Python ファイルを ruff で整形する。

設計ドキュメント: docs/agentic_kaggle.md（「ガードレール」）
関連: .claude/settings.json（登録）, pyproject.toml（ruff の設定）, tests/test_hooks.py

整形と import の並べ替えだけを行い、それ以外の lint 指摘は自動修正しない（挙動が変わりうるため）。
ruff が見つからなければ何もしない。失敗しても編集は止めない（常に終了コード 0）。
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

SKIP_DIRS = ("input", "output", ".venv", "wandb", "tmp")


def project_root() -> Path:
    env = os.environ.get("CLAUDE_PROJECT_DIR")
    return Path(env).resolve() if env else Path(__file__).resolve().parents[2]


def find_ruff(root: Path) -> str | None:
    local = root / ".venv" / "bin" / "ruff"
    if local.exists():
        return str(local)
    return shutil.which("ruff")


def should_format(path: Path, root: Path) -> bool:
    if path.suffix != ".py" or not path.is_file():
        return False
    try:
        rel = path.relative_to(root)
    except ValueError:
        return False
    return rel.parts[0] not in SKIP_DIRS


def main() -> int:
    try:
        payload = json.load(sys.stdin)
        root = project_root()
        raw = (payload.get("tool_input") or {}).get("file_path")
        if not raw:
            return 0
        path = Path(raw).expanduser()
        if not path.is_absolute():
            path = Path(payload.get("cwd") or root) / path
        path = path.resolve()
        ruff = find_ruff(root)
        if ruff is None or not should_format(path, root):
            return 0
        for args in (["check", "--select", "I", "--fix", "--quiet"], ["format", "--quiet"]):
            subprocess.run([ruff, *args, str(path)], cwd=root, capture_output=True, timeout=30)
    except Exception as exc:  # 整形の失敗で編集を止めない
        # ロケールが C でも落ちないよう、メッセージは ASCII にしてある
        sys.stderr.write(f"format_python: skipped ({type(exc).__name__})\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
