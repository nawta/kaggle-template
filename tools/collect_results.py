"""実験台帳（docs/results.tsv）を results.json から作り直し、docs/experiments.md の表を更新する。

設計ドキュメント: docs/agentic_kaggle.md（「実験台帳」）
関連: utils/artifacts.py（results.json を書く）, tools/submit.py（提出台帳）,
      .claude/hooks/session_context.py（ベスト CV の表示に使う）, tests/test_collect_results.py

使い方（リポジトリのルートで）:
  python -m tools.collect_results                       # 集計して表を更新
  python -m tools.collect_results --mark exp003_x/001 --status discard --note "CV 悪化"
  python -m tools.collect_results --mark exp004_y/000 --status crash --note "OOM"

台帳の考え方（karpathy/autoresearch の results.tsv と同じ）:
  - 成功した実験だけでなく、捨てた実験（discard）と落ちた実験（crash）も1行残す
  - 自動で埋まる列（CV など）と、人が書く列（status / note / 手入力の LB）を分ける。
    再集計しても人が書いた列は消えない
  - debug 実行や一部 fold だけの実行は「比較不可」としてベストの対象から外す
"""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import click

from tools.submit import LEDGER_FILE, read_ledger
from utils import competition as C

RESULTS_TSV = "docs/results.tsv"
EXPERIMENTS_MD = "docs/experiments.md"
BEGIN, END = "<!-- results:begin -->", "<!-- results:end -->"
STATUSES = ("keep", "discard", "crash", "")

COLUMNS = [
    "exp",
    "run",
    "date",
    "metric",
    "cv",
    "fold_std",
    "folds",
    "comparable",
    "lb_public",
    "gap",
    "seed",
    "eval_gen",
    "eval_state",
    "commit",
    "dirty",
    "status",
    "note",
]
MANUAL_COLUMNS = ("status", "note")  # 人が書く列。再集計で上書きしない


def read_tsv(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with path.open(newline="", encoding="utf-8") as handle:
        return [{col: row.get(col, "") or "" for col in COLUMNS} for row in csv.DictReader(handle, delimiter="\t")]


def write_tsv(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=COLUMNS, delimiter="\t", lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({col: str(row.get(col, "")).replace("\t", " ").replace("\n", " ") for col in COLUMNS})


def _fmt(value, digits: int = 6) -> str:
    try:
        return f"{float(value):.{digits}f}"
    except (TypeError, ValueError):
        return ""


def row_from_results(record: dict) -> dict:
    """results.json 1件から、自動で埋まる列を作る。"""
    exp, _, run = str(record.get("exp_name", "")).partition("/")
    cv = record.get("cv", {})
    git = record.get("git", {}) or {}
    evaluator = record.get("evaluator", {}) or {}
    return {
        "exp": exp,
        "run": run,
        "date": str(record.get("created_at", ""))[:10],
        "metric": record.get("metric", {}).get("name", ""),
        "cv": _fmt(cv.get("score")),
        "fold_std": _fmt(cv.get("fold_std")),
        "folds": f"{len(cv.get('used_folds', []))}/{len(cv.get('all_folds', []))}",
        "comparable": "yes" if record.get("comparable", False) else "no",
        "seed": "" if record.get("seed") is None else str(record.get("seed")),
        "eval_gen": str(evaluator.get("generation", "")),
        "eval_state": str(evaluator.get("status", "")),
        "commit": str(git.get("commit") or "")[:7],
        "dirty": "*" if git.get("dirty") else "",
    }


def scan_results(exp_root: Path) -> list[dict]:
    rows = []
    for path in sorted(exp_root.glob("*/*/results.json")):
        try:
            record = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            click.echo(f"警告: {path} を読めません（{exc}）", err=True)
            continue
        row = row_from_results(record)
        if row["exp"] and row["run"]:
            rows.append(row)
    return rows


def latest_lb(ledger_rows: list[dict]) -> dict[tuple[str, str], str]:
    """提出台帳から、実験ごとの最新の public LB を取り出す。"""
    scores: dict[tuple[str, str], str] = {}
    for row in sorted(ledger_rows, key=lambda r: r.get("submitted_at", "")):
        if row.get("exp") and row.get("public_lb"):
            scores[(row["exp"], row["run"])] = row["public_lb"]
    return scores


def merge(existing: list[dict], scanned: list[dict], lb: dict[tuple[str, str], str]) -> list[dict]:
    """既存の台帳に、スキャン結果と LB を重ねる。人が書いた列と、消えた実験の行は残す。"""
    table = {(r["exp"], r["run"]): dict(r) for r in existing}
    for row in scanned:
        key = (row["exp"], row["run"])
        old = table.get(key, {})
        merged = {col: "" for col in COLUMNS}
        merged.update({col: old.get(col, "") for col in (*MANUAL_COLUMNS, "lb_public")})
        merged.update(row)
        table[key] = merged
    for key, row in table.items():
        if key in lb:
            row["lb_public"] = _fmt(lb[key])
        row["gap"] = _fmt(float(row["lb_public"]) - float(row["cv"])) if row.get("lb_public") and row.get("cv") else ""
    return sorted(table.values(), key=lambda r: (r["exp"], r["run"]))


def comparable_rows(rows: list[dict]) -> list[dict]:
    """ベストの比較対象になる行（全 fold・非 debug・crash/discard でない・CV がある）。"""
    return [r for r in rows if r["comparable"] == "yes" and r["cv"] and r["status"] not in ("crash", "discard")]


def best_row(rows: list[dict], greater_is_better: bool) -> dict | None:
    """評価器の最新世代の中でのベスト。世代が違う CV は比較しない。"""
    pool = comparable_rows(rows)
    if not pool:
        return None
    latest = max((int(r["eval_gen"]) for r in pool if r["eval_gen"].isdigit()), default=None)
    if latest is not None:
        pool = [r for r in pool if r["eval_gen"] == str(latest)]
    pick = max if greater_is_better else min
    return pick(pool, key=lambda r: float(r["cv"]))


def render_markdown(rows: list[dict], greater_is_better: bool) -> str:
    best = best_row(rows, greater_is_better)
    direction = "大きいほど良い" if greater_is_better else "小さいほど良い"
    lines = [BEGIN, "", f"`make results` で自動生成（手で編集しない）。指標は{direction}。", ""]
    if best:
        lines += [
            f"**ベスト CV: {best['cv']}**（{best['exp']}/{best['run']}、評価器 世代 {best['eval_gen'] or '-'}）",
            "",
        ]
    lines += [
        "| 実験 | run | 日付 | CV | fold std | LB | Gap | folds | seed | commit | 評価器 | 状態 | メモ |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]

    def order(row: dict):
        ranked = row["comparable"] == "yes" and row["cv"] and row["status"] != "crash"
        value = float(row["cv"]) if row["cv"] else 0.0
        return (0 if ranked else 1, -value if greater_is_better else value, row["exp"], row["run"])

    for row in sorted(rows, key=order):
        cv = row["cv"] or "-"
        if best and (row["exp"], row["run"]) == (best["exp"], best["run"]):
            cv = f"**{cv}**"
        if row["comparable"] != "yes" and row["cv"]:
            cv += "（比較不可）"
        evaluator = f"g{row['eval_gen']}" if row["eval_gen"] not in ("", "0") else "未凍結"
        if row["eval_state"] == "changed":
            evaluator += " ⚠変更あり"
        note = row["note"].replace("|", "/")
        lines.append(
            f"| {row['exp']} | {row['run']} | {row['date']} | {cv} | {row['fold_std'] or '-'} | "
            f"{row['lb_public'] or '-'} | {row['gap'] or '-'} | {row['folds']} | {row['seed'] or '-'} | "
            f"{row['commit'] or '-'}{row['dirty']} | {evaluator} | {row['status'] or '-'} | {note} |"
        )
    lines += ["", END]
    return "\n".join(lines)


def update_markdown(path: Path, block: str) -> None:
    text = path.read_text(encoding="utf-8") if path.exists() else "# 実験記録\n"
    if BEGIN in text and END in text:
        head, rest = text.split(BEGIN, 1)
        tail = rest.split(END, 1)[1]
        text = head + block + tail
    else:
        text = text.rstrip("\n") + "\n\n## 実験台帳（自動生成）\n\n" + block + "\n"
    path.write_text(text, encoding="utf-8")


def _direction() -> bool:
    from competition import metric

    return bool(metric.GREATER_IS_BETTER)


@click.command()
@click.option("--mark", default=None, metavar="EXP/RUN", help="状態やメモを付ける実験")
@click.option("--status", type=click.Choice([s for s in STATUSES if s]), default=None)
@click.option("--note", default=None)
@click.option("--lb", default=None, type=float, help="--mark した実験の public LB を手入力する")
def main(mark: str | None, status: str | None, note: str | None, lb: float | None) -> None:
    root = C.project_root()
    tsv = root / RESULTS_TSV
    rows = merge(
        read_tsv(tsv), scan_results(root / "output" / "experiments"), latest_lb(read_ledger(root / LEDGER_FILE))
    )

    if mark:
        exp, _, run = mark.partition("/")
        if not exp or not run:
            click.echo("エラー: --mark は EXP/RUN の形で指定してください（例: exp003_x/001）", err=True)
            sys.exit(2)
        target = next((r for r in rows if (r["exp"], r["run"]) == (exp, run)), None)
        if target is None:
            if status != "crash":
                click.echo(
                    f"エラー: {mark} の results.json がありません（落ちた実験を残すなら --status crash）", err=True
                )
                sys.exit(2)
            target = {col: "" for col in COLUMNS} | {"exp": exp, "run": run, "comparable": "no"}
            rows.append(target)
        if status is not None:
            target["status"] = status
        if note is not None:
            target["note"] = note
        if lb is not None:
            target["lb_public"] = _fmt(lb)
            target["gap"] = _fmt(lb - float(target["cv"])) if target["cv"] else ""
        rows.sort(key=lambda r: (r["exp"], r["run"]))

    write_tsv(tsv, rows)
    greater = _direction()
    update_markdown(root / EXPERIMENTS_MD, render_markdown(rows, greater))
    best = best_row(rows, greater)
    click.echo(f"{len(rows)} 件を {RESULTS_TSV} に書き出し、{EXPERIMENTS_MD} の表を更新しました")
    if best:
        click.echo(f"ベスト CV: {best['cv']}（{best['exp']}/{best['run']}）")


if __name__ == "__main__":
    main()
