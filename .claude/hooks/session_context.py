#!/usr/bin/env python3
"""SessionStart フック: セッションの最初に「いまの状態」を短く知らせる。

設計ドキュメント: docs/agentic_kaggle.md（「ガードレール」）
関連: .claude/settings.json（登録）, tools/collect_results.py（docs/results.tsv を作る）,
      tools/run_bg.sh（ジョブの記録）, utils/evaluator.py（凍結の記録）, tests/test_hooks.py

標準出力に書いた内容が Claude のコンテキストに入る。起動・再開・圧縮のたびに呼ばれるので、
短く・速く・標準ライブラリだけで動くようにしてある（集計はせず、既にあるファイルを読むだけ）。
失敗しても何も出さずに終わる。
"""

from __future__ import annotations

import csv
import hashlib
import json
import math
import os
import re
import sys
from datetime import date, datetime, timezone
from pathlib import Path

LOCK_FILE = "competition/evaluator.lock.json"
GENERATED_PREFIX = "output/"  # utils/evaluator.py と同じ。Git 管理外の生成物（fold 表）
STAMP_LEN = len("20270101-000000_")  # tools/run_bg.sh がジョブ名の前に付ける時刻


def project_root() -> Path:
    env = os.environ.get("CLAUDE_PROJECT_DIR")
    return Path(env).resolve() if env else Path(__file__).resolve().parents[2]


def metric_info(root: Path) -> tuple[str, bool | None]:
    """competition/metric.py を import せずに、指標名と向きだけ読む。"""
    path = root / "competition" / "metric.py"
    if not path.exists():
        return "", None
    text = path.read_text(encoding="utf-8")
    name = re.search(r'^METRIC_NAME\s*=\s*["\'](.+?)["\']', text, re.M)
    greater = re.search(r"^GREATER_IS_BETTER\s*=\s*(True|False)", text, re.M)
    return (name.group(1) if name else ""), (greater.group(1) == "True" if greater else None)


def competition_info(root: Path) -> dict:
    path = root / "competition" / "competition.toml"
    try:
        import tomllib  # Python 3.11 以降

        return tomllib.loads(path.read_text(encoding="utf-8"))
    except Exception:  # 古い Python やファイル無しでは空として扱う
        return {}


def evaluator_state(root: Path) -> str:
    """utils/evaluator.py の verify と同じ判定を、import せずに行う。"""
    lock_path = root / LOCK_FILE
    if not lock_path.exists():
        return "未凍結（CV 設計が固まったら make freeze）"
    try:
        lock = json.loads(lock_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return "凍結記録を読めません"
    changed, missing = [], []
    for rel, expected in lock.get("files", {}).items():
        path = root / rel
        if not path.is_file():
            (missing if rel.startswith(GENERATED_PREFIX) else changed).append(rel)
        elif hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            changed.append(rel)
    generation = lock.get("generation", 1)
    if changed:
        return f"⚠ 凍結後に変更あり（世代 {generation}）: {', '.join(changed)} — CV を比較する前に人に報告すること"
    if missing:
        return f"凍結中（世代 {generation}。fold 表 {len(missing)} 個は未生成で、最初の実行で作り直される）"
    return f"凍結中（世代 {generation}）"


def read_results(root: Path) -> list[dict]:
    path = root / "docs" / "results.tsv"
    if not path.exists():
        return []
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle, delimiter="\t"))


def _number(value) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def comparable_rows(rows: list[dict]) -> list[dict]:
    """tools/collect_results.py の comparable_rows と同じ規則。"""
    return [
        r
        for r in rows
        if r.get("comparable") == "yes"
        and _number(r.get("cv")) is not None
        and r.get("status") not in ("crash", "discard")
        and r.get("eval_state") != "changed"
    ]


def best_row(rows: list[dict], greater_is_better: bool) -> dict | None:
    """tools/collect_results.py の best_row と同じ規則（いまの系列の中でのベスト）。"""
    pool = comparable_rows(rows)
    if not pool:
        return None
    newest = max(pool, key=lambda r: (r.get("created") or "", r.get("exp") or "", r.get("run") or ""))
    current = newest.get("series") or ""
    pool = [r for r in pool if (r.get("series") or "") == current]
    pick = max if greater_is_better else min
    return pick(pool, key=lambda r: float(r["cv"]))


def series_count(rows: list[dict]) -> int:
    return len({r.get("series") or "" for r in comparable_rows(rows)})


def _alive(pid: int) -> bool:
    """tools/run_bg.sh が始めたジョブのプロセスが生きているか（ゾンビと PID の使い回しは除く）。"""
    try:
        os.kill(pid, 0)
    except PermissionError:
        return False  # 他人のプロセス = PID が使い回されている
    except OSError:
        return False
    proc = Path(f"/proc/{pid}")
    try:
        if proc.is_dir():  # Linux だけ。無い環境（macOS）では kill の結果をそのまま使う
            state = (proc / "stat").read_text().rsplit(")", 1)[-1].split()[0]
            if state == "Z":
                return False
            if b"run_bg" not in (proc / "cmdline").read_bytes():
                return False
    except (OSError, IndexError):
        pass
    return True


def jobs(root: Path) -> tuple[list[str], list[str]]:
    """(実行中, 失敗または途中で死んだ) ジョブ名。tools/run_bg.sh の記録を読む。

    同じ名前で流し直したジョブは、いちばん新しい1件だけを見る（直して成功した失敗は出さない）。
    """
    running, failed = [], []
    run_dir = root / "logs" / "runs"
    if not run_dir.is_dir():
        return running, failed
    latest: dict[str, Path] = {}
    for cmd in sorted(run_dir.glob("*.cmd"))[-200:]:
        base = cmd.with_suffix("")
        latest[base.name[STAMP_LEN:] or base.name] = base  # ファイル名は時刻順なので、後のものが新しい
    for base in sorted(latest.values()):
        name = base.name
        exit_file, pid_file = Path(f"{base}.exit"), Path(f"{base}.pid")
        if exit_file.exists():
            code = exit_file.read_text().strip()
            if code != "0":
                failed.append(f"{name} (EXIT={code})")
            continue
        alive = False
        if pid_file.exists():
            try:
                alive = _alive(int(pid_file.read_text().strip()))
            except (OSError, ValueError):
                alive = False
        (running if alive else failed).append(name if alive else f"{name} (EXIT なしで終了)")
    return running, failed[-5:]


def submissions_today(root: Path, slug: str) -> int:
    path = root / "docs" / "submissions.csv"
    if not path.exists() or not slug:
        return 0
    today = datetime.now(timezone.utc).date().isoformat()
    with path.open(newline="", encoding="utf-8") as handle:
        return sum(
            1
            for row in csv.DictReader(handle)
            if row.get("competition") == slug and (row.get("submitted_at") or "")[:10] == today
        )


def build(root: Path, today: date | None = None) -> str:
    comp = competition_info(root)
    slug = comp.get("slug") or ""
    name, greater = metric_info(root)
    lines = ["[kaggle-template] いまの状態（SessionStart フックが既存ファイルから作成）"]

    head = f"- コンペ: {slug or '未設定（/kaggle-kickoff で competition/competition.toml を埋める）'}"
    # TOML に引用符なしで日付を書くと date/datetime 型で届くので、文字列にしてから先頭10文字を使う
    deadline = str((comp.get("schedule") or {}).get("final_submission_deadline") or "")
    if deadline:
        try:
            left = (date.fromisoformat(deadline[:10]) - (today or datetime.now(timezone.utc).date())).days
            head += f" / 最終提出の締切まで {left} 日" if left >= 0 else f" / 最終提出の締切を {-left} 日過ぎています"
        except ValueError:
            pass
    if slug:
        limit = (comp.get("submission") or {}).get("daily_limit", 5)
        head += f" / 今日の提出 {submissions_today(root, slug)}/{limit}（台帳）"
    lines.append(head)

    if name:
        direction = {True: "大きいほど良い", False: "小さいほど良い", None: "向き不明"}[greater]
        lines.append(f"- 指標: {name}（{direction}。実装は competition/metric.py だけ）")
    lines.append(f"- 評価器: {evaluator_state(root)}")

    rows = read_results(root)
    if rows and greater is not None:
        best = best_row(rows, greater)
        if best:
            lines.append(
                f"- ベスト CV: {best['cv']}（{best['exp']}/{best['run']}） / 台帳 {len(rows)} 件: docs/results.tsv"
            )
        count = series_count(rows)
        if count > 1:
            lines.append(
                f"- ⚠ 台帳に系列が {count} 個ある（指標・評価器・fold 表・正解・学習範囲のどれかが違う）。"
                "ベストはいちばん新しい系列のもの。系列をまたいで CV を比べない"
            )
    running, failed = jobs(root)
    if running:
        lines.append(f"- 実行中のジョブ: {', '.join(running)}（tools/run_bg.sh status）")
    if failed:
        lines.append(f"- 失敗したジョブ: {', '.join(failed)} — 成功として扱わず、ログを確認すること")

    lines += [
        "守ること:",
        "- 評価器（指標・CV ループ・fold・結果の記録。make verify の対象）はスコア改善のために書き換えない",
        "- 提出とアップロードは dry-run まで。実行（--execute）は人が内容を確認してから",
        "- 長い学習は make train で流し、EXIT=0 を確認するまで成功と報告しない",
        "- 実験が終わったら make results。捨てた実験・落ちた実験も台帳に残す",
    ]
    return "\n".join(lines)


def main() -> int:
    try:
        root = project_root()
        if (root / "competition").is_dir():
            # ロケールが C でも日本語を出せるよう、UTF-8 のバイト列で書く
            sys.stdout.buffer.write((build(root) + "\n").encode("utf-8"))
            sys.stdout.buffer.flush()
    except Exception:  # セッション開始を止めない
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
