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
  - 指標・評価器のコード・fold 表・正解・学習範囲のどれかが違う実験は「系列」が別になる。
    ベストは系列の中でだけ選び、系列をまたいで CV を比べない
"""

from __future__ import annotations

import csv
import hashlib
import json
import math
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
    "created",
    "metric",
    "cv",
    "fold_std",
    "folds",
    "rows",
    "comparable",
    "series",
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


def _number(value) -> float | None:
    """有限の数値なら float、それ以外（空・nan・inf・文字列）は None。"""
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def series_id(record: dict) -> str:
    """比べてよい実験のまとまり（系列）を表す短い ID。

    指標の名前、評価器のコードの内容、fold 表、正解ラベル、学習範囲（train_on）が
    すべて同じ実験どうしが同じ系列になる。
    """
    cv = record.get("cv", {}) or {}
    key = "|".join(
        [
            str((record.get("metric") or {}).get("name", "")),
            str((record.get("evaluator") or {}).get("digest", "")),
            str((record.get("folds") or {}).get("fingerprint") or ""),
            str((record.get("target") or {}).get("fingerprint") or ""),
            str(cv.get("train_on", "rest")),
        ]
    )
    return hashlib.sha256(key.encode()).hexdigest()[:6]


def row_from_results(record: dict) -> dict:
    """results.json 1件から、自動で埋まる列を作る。"""
    exp, _, run = str(record.get("exp_name", "")).partition("/")
    cv = record.get("cv", {})
    git = record.get("git", {}) or {}
    evaluator = record.get("evaluator", {}) or {}
    rows = f"{cv['n_scored']}/{cv['n_rows']}" if "n_scored" in cv and "n_rows" in cv else ""
    return {
        "exp": exp,
        "run": run,
        "created": str(record.get("created_at", "")),
        "metric": record.get("metric", {}).get("name", ""),
        "cv": _fmt(cv.get("score")),
        "fold_std": _fmt(cv.get("fold_std")),
        "folds": f"{len(cv.get('used_folds', []))}/{len(cv.get('all_folds', []))}",
        "rows": rows,
        "comparable": "yes" if record.get("comparable", False) else "no",
        "series": series_id(record),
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


def latest_lb(ledger_rows: list[dict]) -> dict[tuple[str, str], tuple[str, str]]:
    """提出台帳から、実験ごとの最新の (public LB, 提出時の CV) を取り出す。"""
    scores: dict[tuple[str, str], tuple[str, str]] = {}
    for row in sorted(ledger_rows, key=lambda r: r.get("submitted_at", "")):
        if row.get("exp") and row.get("public_lb"):
            scores[(row["exp"], row["run"])] = (row["public_lb"], row.get("cv", ""))
    return scores


def _same_cv(a, b) -> bool:
    x, y = _number(a), _number(b)
    return x is not None and y is not None and math.isclose(x, y, rel_tol=1e-9, abs_tol=1e-9)


def merge(
    existing: list[dict],
    scanned: list[dict],
    lb: dict[tuple[str, str], tuple[str, str]],
    notes: list[str] | None = None,
) -> list[dict]:
    """既存の台帳に、スキャン結果と LB を重ねる。人が書いた列と、消えた実験の行は残す。

    LB は「その CV のモデル」を提出したときの値だけを載せる。提出後に同じ run を学習し直して
    CV が変わった場合、古いモデルの LB と新しい CV から Gap を計算しない。
    LB を外したときは、その旨を notes に足す（呼び出し側が表示する）。
    """
    notes = notes if notes is not None else []
    table = {(r["exp"], r["run"]): dict(r) for r in existing}
    for row in scanned:
        key = (row["exp"], row["run"])
        old = table.get(key, {})
        merged = {col: "" for col in COLUMNS}
        merged.update({col: old.get(col, "") for col in MANUAL_COLUMNS})
        if old.get("lb_public") and _same_cv(old.get("cv"), row["cv"]):
            merged["lb_public"] = old["lb_public"]  # 手入力した LB は、CV が同じ間だけ引き継ぐ
        elif old.get("lb_public"):
            notes.append(
                f"{row['exp']}/{row['run']}: CV が {old.get('cv') or '-'} から {row['cv']} に変わったので、"
                f"以前の LB（{old['lb_public']}）を表から外しました（別のモデルのスコアです）"
            )
        if merged["status"] == "crash" and not old.get("cv"):
            merged["status"] = ""  # 結果が無かった（落ちた）実験が完走したら、crash の印は外す
        merged.update(row)
        table[key] = merged
    for key, row in table.items():
        if key in lb:
            public, cv_at_submit = lb[key]
            if not cv_at_submit or _same_cv(cv_at_submit, row.get("cv")):
                row["lb_public"] = _fmt(public)
        has_both = _number(row.get("lb_public")) is not None and _number(row.get("cv")) is not None
        row["gap"] = _fmt(float(row["lb_public"]) - float(row["cv"])) if has_both else ""
    return sorted(table.values(), key=lambda r: (r["exp"], r["run"]))


def comparable_rows(rows: list[dict]) -> list[dict]:
    """ベストの比較対象になる行。

    全 fold・非 debug（comparable）、CV が有限の数値、crash/discard でない、
    評価器が凍結後に変更されていない、のすべてを満たすもの。
    """
    return [
        r
        for r in rows
        if r.get("comparable") == "yes"
        and _number(r.get("cv")) is not None
        and r.get("status") not in ("crash", "discard")
        and r.get("eval_state") != "changed"
    ]


def best_by_series(rows: list[dict], greater_is_better: bool) -> dict[str, dict]:
    """系列ごとのベスト。系列が違う実験の CV は比べない。"""
    pick = max if greater_is_better else min
    groups: dict[str, list[dict]] = {}
    for row in comparable_rows(rows):
        groups.setdefault(row.get("series", ""), []).append(row)
    return {series: pick(group, key=lambda r: float(r["cv"])) for series, group in groups.items()}


def current_series(rows: list[dict]) -> str | None:
    """いま進めている系列（比較可能な実験のうち、最も新しいものが属する系列）。"""
    pool = comparable_rows(rows)
    if not pool:
        return None
    return max(pool, key=lambda r: (r.get("created", ""), r["exp"], r["run"])).get("series", "")


def best_row(rows: list[dict], greater_is_better: bool) -> dict | None:
    """いまの系列の中でのベスト。"""
    series = current_series(rows)
    return None if series is None else best_by_series(rows, greater_is_better)[series]


def render_markdown(rows: list[dict], greater_is_better: bool) -> str:
    best = best_row(rows, greater_is_better)
    bests = best_by_series(rows, greater_is_better)
    direction = "大きいほど良い" if greater_is_better else "小さいほど良い"
    lines = [BEGIN, "", f"`make results` で自動生成（手で編集しない）。指標は{direction}。Gap は LB − CV。", ""]
    if best:
        lines += [f"**ベスト CV: {best['cv']}**（{best['exp']}/{best['run']}、系列 {best['series'] or '-'}）", ""]
    if len(bests) > 1:
        others = "、".join(
            f"{series or '-'}: {row['cv']}（{row['exp']}/{row['run']}）" for series, row in sorted(bests.items())
        )
        lines += [
            f"系列が {len(bests)} 個あります。指標・評価器のコード・fold 表・正解・学習範囲のどれかが違う実験どうしは、"
            f"CV を比べられません。系列ごとのベスト: {others}",
            "",
        ]
    lines += [
        "| 実験 | run | 日付 | CV | fold std | LB | Gap | folds | 行 | 系列 | seed | commit | 評価器 | 状態 | メモ |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    ranked = {(r["exp"], r["run"]) for r in comparable_rows(rows)}
    current = current_series(rows)

    def order(row: dict):
        key = (row["exp"], row["run"])
        value = _number(row["cv"]) or 0.0
        group = 2 if key not in ranked else (0 if row.get("series") == current else 1)
        return (group, row.get("series", ""), -value if greater_is_better else value, row["exp"], row["run"])

    for row in sorted(rows, key=order):
        cv = row["cv"] or "-"
        if any((row["exp"], row["run"]) == (b["exp"], b["run"]) for b in bests.values()):
            cv = f"**{cv}**"
        if (row["exp"], row["run"]) not in ranked and row["cv"]:
            cv += "（比較不可）"
        evaluator = f"g{row['eval_gen']}" if row["eval_gen"] not in ("", "0") else "未凍結"
        if row["eval_state"] == "changed":
            evaluator += " ⚠変更あり"
        note = row["note"].replace("|", "/")
        lines.append(
            f"| {row['exp']} | {row['run']} | {row['created'][:10]} | {cv} | {row['fold_std'] or '-'} | "
            f"{row['lb_public'] or '-'} | {row['gap'] or '-'} | {row['folds']} | {row['rows'] or '-'} | "
            f"{row['series'] or '-'} | {row['seed'] or '-'} | {row['commit'] or '-'}{row['dirty']} | {evaluator} | "
            f"{row['status'] or '-'} | {note} |"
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
    notes: list[str] = []
    rows = merge(
        read_tsv(tsv),
        scan_results(root / "output" / "experiments"),
        latest_lb(read_ledger(root / LEDGER_FILE)),
        notes,
    )
    for text in notes:
        click.echo(f"注意: {text}", err=True)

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
            target["gap"] = _fmt(lb - float(target["cv"])) if _number(target["cv"]) is not None else ""
        rows.sort(key=lambda r: (r["exp"], r["run"]))

    write_tsv(tsv, rows)
    greater = _direction()
    update_markdown(root / EXPERIMENTS_MD, render_markdown(rows, greater))
    best = best_row(rows, greater)
    click.echo(f"{len(rows)} 件を {RESULTS_TSV} に書き出し、{EXPERIMENTS_MD} の表を更新しました")
    if best:
        click.echo(f"ベスト CV: {best['cv']}（{best['exp']}/{best['run']}、系列 {best['series'] or '-'}）")
    series_count = len(best_by_series(rows, greater))
    if series_count > 1:
        click.echo(
            f"注意: 系列が {series_count} 個あります。系列が違う実験の CV は比べられません（{EXPERIMENTS_MD} を参照）"
        )


if __name__ == "__main__":
    main()
