"""competition/competition.toml（コンペの不変情報）の読込。

設計ドキュメント: docs/agentic_kaggle.md（「不変情報と方針を分ける」）
関連: tools/submit.py, tools/check_submission.py, utils/runner.py（[validation] との照合）, .claude/hooks/session_context.py,
      tests/test_tools_misc.py

標準ライブラリだけで動く（セッション開始フックから毎回呼ぶため）。
"""

from __future__ import annotations

import copy
import tomllib
from datetime import UTC, date, datetime
from pathlib import Path

CONFIG_FILE = "competition/competition.toml"

DEFAULTS: dict = {
    "slug": "",
    "title": "",
    "is_code_competition": False,
    "schedule": {"entry_deadline": "", "team_merger_deadline": "", "final_submission_deadline": ""},
    "submission": {
        "daily_limit": 5,
        "final_selections": 2,
        "sample_submission": "",
        "id_column": "",
        "check_row_order": True,
    },
    "validation": {"strategy": "", "group_column": "", "time_column": ""},
    "code_competition": {
        "internet": False,
        "cpu_runtime_hours": 9.0,
        "gpu_runtime_hours": 9.0,
        "kernel_slug": "",
        "output_file": "submission.csv",
    },
    "rules": {"external_data": "", "pretrained_models": "", "max_team_size": 0, "notes": ""},
}


class CompetitionError(ValueError):
    """competition.toml を読めないか、どのツールも読まない項目がある。"""


def project_root() -> Path:
    return Path(__file__).resolve().parent.parent


def _merge(base: dict, override: dict) -> dict:
    out = copy.deepcopy(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(out.get(key), dict):
            out[key] = _merge(out[key], value)
        else:
            out[key] = value
    return out


def unknown_settings(written: dict) -> str:
    """competition.toml の中身のうち、DEFAULTS に無い項目の説明（無ければ空文字）。書ける項目の名前も並べる。"""
    problems = []

    def compare(given: dict, known: dict, place: str) -> None:
        if unknown := [key for key in given if key not in known]:
            problems.append(f"{place} {', '.join(unknown)}（書けるのは {', '.join(known)}）")

    compare(written, DEFAULTS, "表の外の")
    for name, known in DEFAULTS.items():
        if isinstance(known, dict):
            table = written.get(name, {})
            if isinstance(table, dict):
                compare(table, known, f"[{name}] の")
            else:
                problems.append(f"{name}（[{name}] の表として書く）")
    return "、".join(problems)


def load_competition(root: Path | None = None) -> dict:
    """設定を既定値に重ねて返す。ファイルが無ければ既定値だけを返す。

    綴りを間違えた項目（[validation] の group_column のつもりの group_col など）を無視すると、書いた人が
    守られていると思っている検査が働かないので、DEFAULTS に無い項目があれば CompetitionError にする。
    """
    path = (root or project_root()) / CONFIG_FILE
    if not path.exists():
        return copy.deepcopy(DEFAULTS)
    try:
        written = tomllib.loads(path.read_text(encoding="utf-8"))
    except ValueError as exc:
        raise CompetitionError(f"{CONFIG_FILE} を TOML として読めません: {exc}") from exc
    if unknown := unknown_settings(written):
        raise CompetitionError(
            f"{CONFIG_FILE} に、どのツールも読まない項目があります: {unknown}。"
            "書いたつもりの設定が効かないので、名前を直すか消してください"
        )
    return _merge(DEFAULTS, written)


def days_left(deadline: str, today: date | None = None) -> int | None:
    """締切までの日数。未設定や書式違いなら None。"""
    if not deadline:
        return None
    try:
        target = date.fromisoformat(str(deadline)[:10])
    except ValueError:
        return None
    return (target - (today or datetime.now(UTC).date())).days


def sample_submission_path(comp: dict, root: Path | None = None) -> Path | None:
    rel = comp.get("submission", {}).get("sample_submission") or ""
    if not rel:
        return None
    path = Path(rel)
    return path if path.is_absolute() else (root or project_root()) / path
