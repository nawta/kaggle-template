"""kaggle CLI を呼ぶための共通部品。

設計ドキュメント: docs/agentic_kaggle.md（「提出の手順」）
関連: tools/submit.py, tools/check_submission.py, tools/push_kaggle.py, tools/upload_model.py

Python API のオブジェクトは版によって属性名が変わる（publicScore → public_score など）ので、
ここでは CLI を subprocess で呼び、JSON/CSV 出力を「どちらの書き方でも読める」ようにしている。
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from pathlib import Path

# 個人テンプレートなので自分のユーザー名を既定にしている。
# 環境変数 KAGGLE_USERNAME か ~/.kaggle/kaggle.json があればそちらを優先する。
DEFAULT_KAGGLE_USER = "naotonishida"


class KaggleCliError(RuntimeError):
    pass


def kaggle_username(default: str = DEFAULT_KAGGLE_USER) -> str:
    env = os.environ.get("KAGGLE_USERNAME")
    if env:
        return env
    legacy = Path.home() / ".kaggle" / "kaggle.json"
    if legacy.exists():
        try:
            name = json.loads(legacy.read_text(encoding="utf-8")).get("username")
        except (OSError, ValueError):
            name = None
        if name:
            return name
    return default


def kaggle_bin() -> str:
    path = shutil.which("kaggle")
    if not path:
        raise KaggleCliError("kaggle CLI が見つかりません。`uv sync` のあと `uv run` 経由で実行してください")
    return path


def run_kaggle(args: list[str], *, timeout: float | None = None) -> subprocess.CompletedProcess:
    """kaggle CLI を実行して結果を返す（終了コードの判定は呼び出し側で行う）。"""
    return subprocess.run([kaggle_bin(), *args], capture_output=True, text=True, timeout=timeout)


def _snake(name: str) -> str:
    return re.sub(r"(?<!^)(?=[A-Z])", "_", name).lower()


def pick(record: dict, *names: str, default=None):
    """camelCase / snake_case のどちらで書かれていても値を取り出す。"""
    lowered = {_snake(str(k)): v for k, v in record.items()}
    for name in names:
        key = _snake(name)
        if key in lowered and lowered[key] not in (None, ""):
            return lowered[key]
    return default


def parse_json_output(text: str):
    """CLI の標準出力から JSON 部分を取り出す（前後に案内文が混ざっていても読む）。"""
    text = text.strip()
    for opener, closer in (("[", "]"), ("{", "}")):
        start, end = text.find(opener), text.rfind(closer)
        if start != -1 and end > start:
            try:
                return json.loads(text[start : end + 1])
            except ValueError:
                continue
    raise KaggleCliError(f"kaggle CLI の出力を JSON として読めません: {text[:200]!r}")


def normalize_status(value) -> str:
    """提出状態を complete / pending / error のいずれかに揃える。

    CLI や API は "complete", "SubmissionStatus.COMPLETE", "PENDING" など表記が揺れる。
    """
    text = str(value or "").rsplit(".", 1)[-1].strip().lower()
    if text in ("complete", "completed", "finished", "success"):
        return "complete"
    if text in ("error", "failed", "failure"):
        return "error"
    if text in ("pending", "running", "queued", "processing", ""):
        return "pending"
    return text


def to_float(value) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if number == number else None  # NaN は None にする
