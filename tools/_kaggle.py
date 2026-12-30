"""kaggle CLI を呼ぶための共通部品。

設計ドキュメント: docs/agentic_kaggle.md（「提出の手順」）
関連: tools/submit.py, tools/check_submission.py, tools/push_kaggle.py, tools/upload_model.py,
      tools/loop_guard.py（自律ループの記録）, tests/test_tools_misc.py, tests/test_check_submission.py,
      tests/test_loop_guard.py

Python API のオブジェクトは版によって属性名が変わる（publicScore → public_score など）ので、
ここでは CLI を subprocess で呼び、JSON/CSV 出力を「どちらの書き方でも読める」ようにしている。
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

from utils import competition as C

# 個人テンプレートなので自分のユーザー名を既定にしている。
# 環境変数 KAGGLE_USERNAME か ~/.kaggle/kaggle.json があればそちらを優先する。
DEFAULT_KAGGLE_USER = "naotonishida"


# Makefile の dry-run のターゲット（make submit など）が、ツールを呼ぶときに付ける環境変数
DRY_RUN_ENV = "KAGGLE_DRY_RUN_ONLY"
# 自律ループの記録（tools/loop_guard.py が書く）。このファイルがある間はループ中
LOOP_STATE_FILE = "output/autoloop.json"


class KaggleCliError(RuntimeError):
    pass


def refuse_execute_in_dry_run(execute: bool) -> None:
    """送ってはいけない場面で --execute が付いていたら、何も送らずに終了コード 2 で終わる。

    - dry-run 専用の入口から来たとき。`make submit FILE=--execute ARGS=…` のように変数の中身で --execute を
      紛れ込ませても、ツールの側で止められるようにするため（Makefile の検査とフックに加えた、もう1段の守り）。
    - 自律ループの間。送るかどうかは、ループを終えた人が決める。記録の中身は見ず、ファイルがあれば断る。
    """
    if not execute:
        return
    if os.environ.get(DRY_RUN_ENV, "").strip().lower() not in ("", "0", "false"):
        sys.stderr.write(
            f"エラー: この入口は dry-run 専用です（{DRY_RUN_ENV} が設定されています）。--execute は受け付けません。\n"
            "実行するときは、人が内容を確認したうえで `make <ターゲット>-execute` を使ってください\n"
        )
        raise SystemExit(2)
    if (C.project_root() / LOOP_STATE_FILE).exists():
        sys.stderr.write(
            f"エラー: 自律ループの間は送信できません（{LOOP_STATE_FILE} があります）。--execute は受け付けません。\n"
            "送るときは、人が結果を確認し、`make loop-stop` でループを終えてから実行してください\n"
        )
        raise SystemExit(2)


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
    """CLI の標準出力から JSON 部分を取り出す（前後に案内文が混ざっていても読む）。

    案内文の中の `[x]` のような括弧や、オブジェクトの内側の配列だけを拾わないよう、
    「[ か { から始まって JSON として読める部分」のうち最も長いものを返す。
    """
    text = text.strip()
    try:
        return json.loads(text)  # 案内文が無いときはこれで済む
    except ValueError:
        pass
    decoder = json.JSONDecoder()
    best: tuple[int, object] | None = None
    i = 0
    while i < len(text):
        if text[i] in "[{":
            try:
                value, stop = decoder.raw_decode(text, i)
            except ValueError:
                i += 1
                continue
            if best is None or stop - i > best[0]:
                best = (stop - i, value)
            i = stop
        else:
            i += 1
    if best is None:
        raise KaggleCliError(f"kaggle CLI の出力を JSON として読めません: {text[:200]!r}")
    return best[1]


def push_outcome(out: subprocess.CompletedProcess) -> tuple[str, str]:
    """`datasets create` / `datasets version` / `kernels push` の結果を判定する。

    戻り値は (状態, 説明)。状態は ok / failed / unknown。
    kaggle CLI は、失敗しても終了コード 0 のまま「… error: see previous output」とだけ
    出力することがある（2.2.6 の datasets version と kernels push）。終了コードだけでは成功と
    判断せず、成功の文言を確認できなければ unknown として呼び出し側に知らせる。
    kernels push は、指定した Dataset などが無効でも「successfully pushed」と出す
    （無効な入力は警告の行に出るだけ）。その場合も failed として扱う。
    """
    text = f"{out.stdout or ''}\n{out.stderr or ''}".strip()
    if out.returncode != 0:
        return "failed", f"kaggle CLI が終了コード {out.returncode} で終わりました"
    if re.search(r"(creation|push) error", text, re.IGNORECASE):
        return "failed", "kaggle CLI がエラーを報告しました（終了コードは 0）"
    invalid = re.search(r"not valid (dataset|competition|kernel|model) sources[^\n]*", text, re.IGNORECASE)
    if invalid:
        # push 自体は行われるが、指定した入力が外されている。このまま実行すると入力が見つからずに落ちる
        return "failed", (
            "ノートブックは push されましたが、無効な入力があると報告されました"
            f"（{invalid.group(0).strip()}）。kernel-metadata.json の sources を直して push し直してください"
        )
    if re.search(r"is being created|successfully", text, re.IGNORECASE):
        return "ok", ""
    return "unknown", "成功を示す出力を確認できませんでした。Kaggle の画面で反映されたか確かめてください"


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
