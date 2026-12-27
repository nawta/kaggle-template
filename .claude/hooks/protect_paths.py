#!/usr/bin/env python3
"""PreToolUse フック（Edit / Write / MultiEdit / NotebookEdit）: 書き換えてはいけないファイルを守る。

設計ドキュメント: docs/agentic_kaggle.md（「ガードレール」）
関連: .claude/settings.json（登録）, .claude/hooks/guard_bash.py（Bash 側）,
      utils/evaluator.py（凍結の記録）, tests/test_hooks.py

止めるもの（deny）:
  - input/ 以下            生データは読み取り専用。加工結果は output/ か実験フォルダに書く
  - 凍結中の評価器          指標・CV ループ・fold・結果の記録。スコアを上げるために評価側を変える事故を防ぐ
  - evaluator.lock.json    凍結の記録そのもの。tools/evaluator_lock.py だけが書く
人に確認するもの（ask）:
  - competition/competition.toml   締切・提出回数・ルールなどの不変情報
  - .claude/settings.json, .claude/settings.local.json, .claude/hooks/   ガードレールと許可の設定

同じ場所を別の書き方で指しても止める: `input/` がデータ用ディスクへのシンボリックリンクの場合、
リンク先の実体を直接指した場合、大文字小文字を区別しないファイルシステムで `Input/` と書いた場合。

標準ライブラリだけで動く（古い Python 3 でも動く書き方にしてある）。フック自身の不具合で編集が
止まらないよう、想定外のエラーでは何もせず通す。
人が評価器を直すときは、環境変数 KAGGLE_ALLOW_EVALUATOR_EDIT=1 を付けて Claude Code を起動する。
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

LOCK_FILE = "competition/evaluator.lock.json"
ALLOW_ENV = "KAGGLE_ALLOW_EVALUATOR_EDIT"
ASK_FILES = ("competition/competition.toml", ".claude/settings.json", ".claude/settings.local.json")

MSG_INPUT = "input/ は生データ置き場で読み取り専用です。加工したデータは output/ か実験フォルダに書いてください。"
MSG_LOCK = (
    "評価器の凍結記録は直接編集できません。tools/evaluator_lock.py を使ってください"
    "（make freeze / make refreeze REASON=...）。"
)
MSG_COMPETITION = "コンペの不変情報（締切・提出回数・ルール）を書き換えようとしています。公式ページの記載と合っているか確認してください。"
MSG_GUARDRAIL = "ガードレール（フックと許可の設定）自体を変更しようとしています。意図した変更か確認してください。"


def project_root(payload: dict) -> Path:
    env = os.environ.get("CLAUDE_PROJECT_DIR")
    if env:
        return Path(os.path.abspath(env))
    return Path(__file__).resolve().parents[2]


def target_path(payload: dict, root: Path):
    """編集対象の絶対パス。`..` は畳むが、シンボリックリンクは解決しない（判定側で両方を見る）。"""
    tool_input = payload.get("tool_input") or {}
    raw = tool_input.get("file_path") or tool_input.get("notebook_path")
    if not raw:
        return None
    base = payload.get("cwd") or str(root)
    return Path(os.path.normpath(os.path.join(str(base), os.path.expanduser(str(raw)))))


def frozen_files(root: Path) -> set:
    lock = root / LOCK_FILE
    if not lock.exists():
        return set()
    try:
        return set(json.loads(lock.read_text(encoding="utf-8")).get("files", {}))
    except (OSError, ValueError):
        return set()


def _same(a: Path, b: Path) -> bool:
    """同じ場所か（シンボリックリンク越しや、大文字小文字を区別しない環境も含めて）。"""
    try:
        return a.exists() and b.exists() and os.path.samefile(str(a), str(b))
    except OSError:
        return False


def _resolved(path: Path) -> Path:
    try:
        return path.resolve()
    except (OSError, RuntimeError):
        return path


def is_same_file(path: Path, target: Path) -> bool:
    """path が target と同じファイルを指すか。まだ無いファイルは、親フォルダが同じで名前が一致すれば同じとみなす。"""
    if path == target or _resolved(path) == _resolved(target) or _same(path, target):
        return True
    return path.name == target.name and _same(path.parent, target.parent)


def is_inside(path: Path, directory: Path) -> bool:
    """path が directory そのものか、その中にあるか。"""
    real_dir = _resolved(directory)
    for candidate in (path, _resolved(path)):
        for ancestor in (candidate, *candidate.parents):
            if ancestor in (directory, real_dir) or _same(ancestor, directory):
                return True
    return False


def decide(path: Path, root: Path, env=None):
    """(判定, 理由) を返す。判定は "deny" か "ask"。対象外なら None。"""
    env = os.environ if env is None else env
    path = Path(os.path.normpath(str(path)))
    root = Path(os.path.normpath(str(root)))

    if is_inside(path, root / "input"):
        return ("deny", MSG_INPUT)
    if is_same_file(path, root / LOCK_FILE):
        return ("deny", MSG_LOCK)
    if env.get(ALLOW_ENV) != "1":
        for rel in sorted(frozen_files(root)):
            if is_same_file(path, root / rel):
                return (
                    "deny",
                    f"{rel} は凍結中の評価器です（指標・CV ループ・fold・結果の記録）。"
                    "スコアを上げる目的で評価側を書き換えないでください。"
                    "評価器にバグがあると考える場合は、編集せずに根拠を人に報告し、判断を仰いでください。"
                    f"人が直すときは {ALLOW_ENV}=1 を付けて起動し、直したあと make refreeze REASON=... を実行します。",
                )
    if is_same_file(path, root / ASK_FILES[0]):
        return ("ask", MSG_COMPETITION)
    if any(is_same_file(path, root / rel) for rel in ASK_FILES[1:]) or is_inside(path, root / ".claude" / "hooks"):
        return ("ask", MSG_GUARDRAIL)
    return None


def main() -> int:
    try:
        payload = json.load(sys.stdin)
        root = project_root(payload)
        path = target_path(payload, root)
        verdict = decide(path, root) if path is not None else None
    except Exception as exc:  # フックの不具合で編集を止めない
        sys.stderr.write(f"protect_paths: could not decide ({type(exc).__name__})\n")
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
    # ロケールが C でも落ちないよう、日本語は \uXXXX の形で出す（JSON として読めば元に戻る）
    print(json.dumps(output, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
