#!/usr/bin/env python3
"""PreToolUse フック（Edit / Write / MultiEdit / NotebookEdit）: 書き換えてはいけないファイルを守る。

設計ドキュメント: docs/agentic_kaggle.md（「ガードレール」）
関連: .claude/settings.json（登録）, .claude/hooks/guard_bash.py（Bash 側）,
      utils/evaluator.py（凍結の記録）, tests/test_hooks.py

止めるもの（deny）:
  - input/ 以下            生データは読み取り専用。加工結果は output/ か実験フォルダに書く
  - 凍結中の評価器          指標・CV ループ・fold。スコアを上げるために評価側を変える事故を防ぐ
  - evaluator.lock.json    凍結の記録そのもの。tools/evaluator_lock.py だけが書く
人に確認するもの（ask）:
  - competition/competition.toml   締切・提出回数・ルールなどの不変情報
  - .claude/settings.json, .claude/hooks/   ガードレール自体

標準ライブラリだけで動く。フック自身の不具合で編集が止まらないよう、想定外のエラーでは何もせず通す。
人が評価器を直すときは、環境変数 KAGGLE_ALLOW_EVALUATOR_EDIT=1 を付けて Claude Code を起動する。
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

LOCK_FILE = "competition/evaluator.lock.json"
ALLOW_ENV = "KAGGLE_ALLOW_EVALUATOR_EDIT"


def project_root(payload: dict) -> Path:
    env = os.environ.get("CLAUDE_PROJECT_DIR")
    if env:
        return Path(env).resolve()
    return Path(__file__).resolve().parents[2]


def target_path(payload: dict, root: Path) -> Path | None:
    tool_input = payload.get("tool_input") or {}
    raw = tool_input.get("file_path") or tool_input.get("notebook_path")
    if not raw:
        return None
    path = Path(raw).expanduser()
    if not path.is_absolute():
        path = Path(payload.get("cwd") or root) / path
    return path.resolve()


def frozen_files(root: Path) -> set[str]:
    lock = root / LOCK_FILE
    if not lock.exists():
        return set()
    try:
        return set(json.loads(lock.read_text(encoding="utf-8")).get("files", {}))
    except (OSError, ValueError):
        return set()


def decide(path: Path, root: Path, env: dict | None = None) -> tuple[str, str] | None:
    """(判定, 理由) を返す。判定は "deny" か "ask"。対象外なら None。"""
    env = os.environ if env is None else env
    try:
        rel = path.relative_to(root).as_posix()
    except ValueError:
        return None  # プロジェクトの外は対象外

    if rel == "input" or rel.startswith("input/"):
        return (
            "deny",
            "input/ は生データ置き場で読み取り専用です。加工したデータは output/ か実験フォルダに書いてください。",
        )
    if rel == LOCK_FILE:
        return (
            "deny",
            "評価器の凍結記録は直接編集できません。tools/evaluator_lock.py を使ってください"
            "（make freeze / make refreeze REASON=...）。",
        )
    if rel in frozen_files(root) and env.get(ALLOW_ENV) != "1":
        return (
            "deny",
            f"{rel} は凍結中の評価器です（指標・CV ループ・fold）。スコアを上げる目的で評価側を書き換えないでください。"
            "評価器にバグがあると考える場合は、編集せずに根拠を人に報告し、判断を仰いでください。"
            f"人が直すときは {ALLOW_ENV}=1 を付けて起動し、直したあと make refreeze REASON=... を実行します。",
        )
    if rel == "competition/competition.toml":
        return (
            "ask",
            "コンペの不変情報（締切・提出回数・ルール）を書き換えようとしています。公式ページの記載と合っているか確認してください。",
        )
    if rel == ".claude/settings.json" or rel.startswith(".claude/hooks/"):
        return ("ask", "ガードレール（フックと設定）自体を変更しようとしています。意図した変更か確認してください。")
    return None


def main() -> int:
    try:
        payload = json.load(sys.stdin)
        root = project_root(payload)
        path = target_path(payload, root)
        verdict = decide(path, root) if path is not None else None
    except Exception as exc:  # フックの不具合で編集を止めない
        print(f"protect_paths: 判定できませんでした（{exc}）", file=sys.stderr)
        return 0
    if verdict is None:
        return 0
    decision, reason = verdict
    output = {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": decision,
            "permissionDecisionReason": reason,
        }
    }
    print(json.dumps(output, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
