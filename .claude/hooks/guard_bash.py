#!/usr/bin/env python3
"""PreToolUse フック（Bash）: 取り消せない操作の前に、人の確認を挟む。

設計ドキュメント: docs/agentic_kaggle.md（「ガードレール」）
関連: .claude/settings.json（登録）, .claude/hooks/protect_paths.py（ファイル編集側）,
      tools/submit.py, tools/push_kaggle.py, tools/upload_model.py, tests/test_hooks.py

確認を求めるもの（ask）:
  - Kaggle への提出            1日の提出枠を使い、取り消せない
  - Kaggle へのアップロード     Dataset / ノートブック / モデルの作成と更新
  - 評価器の再凍結、fold の作り直し   過去の CV と比較できなくなる
  - input/ の生データを消す・書き換えるコマンド
  - 凍結中の評価器ファイルをシェルから書き換えそうなコマンド

dry-run（tools.submit を --execute なしで実行、--dry-run 付きの upload など）は確認なしで通す。
コマンド文字列の照合なので完全ではない。すり抜けた変更は `make verify`（ハッシュの照合）で検出する。
標準ライブラリだけで動く。想定外のエラーでは何もせず通す。
"""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

LOCK_FILE = "competition/evaluator.lock.json"

# (正規表現, 確認時に表示する理由)
RULES: list[tuple[re.Pattern, str]] = [
    (
        re.compile(r"\bkaggle\s+(competitions|c)\s+submit\b"),
        "Kaggle への提出です。1日の提出枠を1つ使い、取り消せません。事前検査（make submit）の結果を確認しましたか。",
    ),
    (
        re.compile(r"\bmake\s+(\S+\s+)*submit-execute\b|tools\.submit\b.*\s--execute\b"),
        "Kaggle への提出です。1日の提出枠を1つ使い、取り消せません。事前検査（make submit）の結果を確認しましたか。",
    ),
    (
        re.compile(r"\bkaggle\s+(datasets|d)\s+(create|version)\b|\bkaggle\s+(kernels|k)\s+push\b"),
        "Kaggle へのアップロードです（Dataset / ノートブック）。送る内容と公開範囲を確認してください。",
    ),
    (
        re.compile(r"\bkaggle\s+(models|m)\b.*\b(create|update|delete)\b"),
        "Kaggle のモデルを作成・更新・削除するコマンドです。内容を確認してください。",
    ),
    (
        re.compile(r"tools\.push_kaggle\b.*\s--execute\b"),
        "Kaggle へのアップロードです（コードまたは推論ノートブック）。dry-run の表示内容を確認しましたか。",
    ),
    (
        re.compile(r"tools\.upload_model\b(?!.*--dry-run)"),
        "学習済みモデルを Kaggle Dataset としてアップロードします。--dry-run で送るファイルを確認しましたか。",
    ),
    (
        re.compile(r"\bmake\s+(\S+\s+)*refreeze\b|tools\.evaluator_lock\s+refreeze\b"),
        "評価器の再凍結です。世代が上がり、これまでの CV とは比較できなくなります。評価器を直した理由は妥当ですか。",
    ),
    (
        re.compile(r"tools\.make_folds\b.*\s--force\b"),
        "共有 fold を作り直します。過去の実験の OOF と比較・アンサンブルできなくなります。",
    ),
    (
        re.compile(
            r"(>>?\s*[\"']?\S*\binput/"  # input/ へのリダイレクト
            r"|\b(rm|truncate|shred)\b[^|;&]*\binput/"
            r"|\bmv\b[^|;&]*\binput/"
            r"|\b(sed|perl)\s+(-\S*i\S*|--in-place)\b[^|;&]*\binput/)"
        ),
        "input/ の生データを変更・削除する可能性があるコマンドです。生データは読み取り専用として扱います。",
    ),
]

WRITE_HINT = re.compile(r">>?|\b(sed|perl)\s+(-\S*i\S*|--in-place)\b|\btee\b|\bmv\b|\bcp\b|\brm\b|\btruncate\b")


def project_root() -> Path:
    env = os.environ.get("CLAUDE_PROJECT_DIR")
    return Path(env).resolve() if env else Path(__file__).resolve().parents[2]


def frozen_files(root: Path) -> list[str]:
    lock = root / LOCK_FILE
    if not lock.exists():
        return []
    try:
        return list(json.loads(lock.read_text(encoding="utf-8")).get("files", {}))
    except (OSError, ValueError):
        return []


def decide(command: str, frozen: list[str] | None = None) -> str | None:
    """確認が必要なら理由を返す。不要なら None。"""
    for pattern, reason in RULES:
        if pattern.search(command):
            return reason
    if WRITE_HINT.search(command):
        for rel in [LOCK_FILE, *(frozen or [])]:
            if rel in command:
                return (
                    f"凍結中の評価器（{rel}）をシェルから書き換える可能性があるコマンドです。"
                    "評価器は書き換えず、直す必要があるなら人に相談してください。"
                )
    return None


def main() -> int:
    try:
        payload = json.load(sys.stdin)
        command = str((payload.get("tool_input") or {}).get("command") or "")
        reason = decide(command, frozen_files(project_root())) if command else None
    except Exception as exc:  # フックの不具合でコマンドを止めない
        print(f"guard_bash: 判定できませんでした（{exc}）", file=sys.stderr)
        return 0
    if reason is None:
        return 0
    output = {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "ask",
            "permissionDecisionReason": reason,
        }
    }
    print(json.dumps(output, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
