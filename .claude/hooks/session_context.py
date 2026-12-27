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
import os
import re
import sys
from datetime import date, datetime, timezone
from pathlib import Path

LOCK_FILE = "competition/evaluator.lock.json"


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
    lock_path = root / LOCK_FILE
    if not lock_path.exists():
        return "未凍結（CV 設計が固まったら make freeze）"
    try:
        lock = json.loads(lock_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return "凍結記録を読めません"
    changed = []
    for rel, expected in lock.get("files", {}).items():
        path = root / rel
        if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            changed.append(rel)
    generation = lock.get("generation", 1)
    if changed:
        return f"⚠ 凍結後に変更あり（世代 {generation}）: {', '.join(changed)} — CV を比較する前に人に報告すること"
    return f"凍結中（世代 {generation}）"


def read_results(root: Path) -> list[dict]:
    path = root / "docs" / "results.tsv"
    if not path.exists():
        return []
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle, delimiter="\t"))


def best_row(rows: list[dict], greater_is_better: bool) -> dict | None:
    """tools/collect_results.py の best_row と同じ規則（最新世代・比較可能・crash/discard 以外）。"""
    pool = [
        r for r in rows if r.get("comparable") == "yes" and r.get("cv") and r.get("status") not in ("crash", "discard")
    ]
    if not pool:
        return None
    gens = [int(r["eval_gen"]) for r in pool if (r.get("eval_gen") or "").isdigit()]
    if gens:
        pool = [r for r in pool if r.get("eval_gen") == str(max(gens))]
    pick = max if greater_is_better else min
    return pick(pool, key=lambda r: float(r["cv"]))


def jobs(root: Path) -> tuple[list[str], list[str]]:
    """(実行中, 失敗または途中で死んだ) ジョブ名。tools/run_bg.sh の記録を読む。"""
    running, failed = [], []
    run_dir = root / "logs" / "runs"
    if not run_dir.is_dir():
        return running, failed
    for cmd in sorted(run_dir.glob("*.cmd"))[-30:]:
        base = cmd.with_suffix("")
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
                os.kill(int(pid_file.read_text().strip()), 0)
                alive = True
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
    deadline = (comp.get("schedule") or {}).get("final_submission_deadline") or ""
    if deadline:
        try:
            left = (date.fromisoformat(deadline[:10]) - (today or datetime.now(timezone.utc).date())).days
            head += f" / 最終提出の締切まで {left} 日"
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
    running, failed = jobs(root)
    if running:
        lines.append(f"- 実行中のジョブ: {', '.join(running)}（tools/run_bg.sh status）")
    if failed:
        lines.append(f"- 失敗したジョブ: {', '.join(failed)} — 成功として扱わず、ログを確認すること")

    lines += [
        "守ること:",
        "- 評価器（competition/metric.py・utils/cv.py・utils/folds.py・fold 表）はスコア改善のために書き換えない",
        "- 提出とアップロードは dry-run まで。実行（--execute）は人が内容を確認してから",
        "- 長い学習は make train で流し、EXIT=0 を確認するまで成功と報告しない",
        "- 実験が終わったら make results。捨てた実験・落ちた実験も台帳に残す",
    ]
    return "\n".join(lines)


def main() -> int:
    try:
        root = project_root()
        if (root / "competition").is_dir():
            print(build(root))
    except Exception:  # セッション開始を止めない
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
