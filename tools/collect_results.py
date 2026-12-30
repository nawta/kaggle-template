"""実験台帳（docs/results.tsv）を results.json から作り直し、docs/experiments.md の表を更新する。

設計ドキュメント: docs/agentic_kaggle.md（「実験台帳」）
関連: utils/artifacts.py（results.json と oof.csv を書く）, competition/metric.py（CV の計算し直し）, tools/submit.py（提出台帳）,
      .claude/hooks/session_context.py（ベスト CV の表示に使う）, tests/test_collect_results.py

使い方（リポジトリのルートで）:
  python -m tools.collect_results                       # 集計して表を更新
  python -m tools.collect_results --mark exp003_x/001 --status discard --note "CV 悪化"
  python -m tools.collect_results --mark exp004_y/000 --status crash --note "OOM"

台帳の考え方（karpathy/autoresearch の results.tsv と同じ）:
  - 成功した実験だけでなく、捨てた実験（discard）と落ちた実験（crash）も1行残す
  - 自動で埋まる列（CV など）と、人が書く列（status / note / 手入力の LB）を分ける。
    再集計しても人が書いた列は消えない。ただし status は付けたときの CV に対する判定なので、
    学習し直して CV が変わったら外す（note は残す）
  - debug 実行や一部 fold だけの実行は「比較不可」としてベストの対象から外す
  - results.json の CV は信用せず、oof.csv から計算し直して一致したものだけを比較対象にする
    （自作の CV ループ、fold 平均、同じ名前の別の指標の値が、同じ系列に並ばないようにするため）
  - 検証の切り方の条件（competition/competition.toml の [validation]）を書いたら、その条件を確かめて学習した
    実行だけを比較対象にする（条件を書く前の、グループや時刻を無視した分割の CV が残らないようにするため）
  - 指標・評価器のコード・fold 表・正解・学習範囲のどれかが違う実験は「系列」が別になる。
    ベストは系列の中でだけ選び、系列をまたいで CV を比べない
  - 実験と run の名前は、results.json の中身ではなく出力フォルダの名前から取る
    （フォルダを改名して残した古い結果が、新しい結果の行を上書きしないようにするため）
  - 「実行中」の印（run_status.json）だけがある実行は、実行中か途中で落ちたもの。
    以前の CV を残さず、比較対象から外す
"""

from __future__ import annotations

import csv
import hashlib
import json
import math
import sys
from pathlib import Path

import click
import numpy as np
import pandas as pd

from tools.submit import LEDGER_FILE, read_ledger
from utils import competition as C
from utils import evaluator
from utils.artifacts import (
    OOF_FILE,
    RESULTS_FILE,
    STATUS_FILE,
    load_oof,
    load_results,
    oof_targets,
    pred_columns,
    record_state_reasons,
    target_fingerprint,
)
from utils.folds import FOLD_COL, TRAIN_ONLY, fold_fingerprint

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
    # 系列の内訳（どれが違って系列が分かれたのかを追うための列）
    "eval_digest",
    "fold_fp",
    "target_fp",
    "train_on",
    "not_comparable_reasons",
    "status_cv",  # status を付けたときの CV。学習し直して CV が変わったら、判定を引き継がない
]
MANUAL_COLUMNS = ("status", "note")  # 人が書く列。再集計で上書きしない
SERIES_PARTS = ("metric", "eval_digest", "fold_fp", "target_fp", "train_on")
UNFINISHED = "unfinished"  # eval_state に入れる印: 実行中か、途中で落ちた実行


def read_tsv(path: Path) -> list[dict]:
    """台帳を読む。以前の列構成（date 列、series 列なし）のファイルも読めるようにしてある。"""
    if not path.exists():
        return []
    rows = []
    with path.open(newline="", encoding="utf-8-sig") as handle:
        for raw in csv.DictReader(handle, delimiter="\t"):
            row = {col: raw.get(col, "") or "" for col in COLUMNS}
            row["created"] = row["created"] or raw.get("date", "") or ""
            if not row["series"] and row["cv"]:
                # 系列の列が無かったころの行。評価器の世代ごとに別の系列として扱う
                row["series"] = f"old-g{row['eval_gen'] or '0'}"
            rows.append(row)
    return rows


def write_tsv(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=COLUMNS, delimiter="\t", lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({col: str(row.get(col, "")).replace("\t", " ").replace("\n", " ") for col in COLUMNS})


def _fmt(value) -> str:
    """台帳に書く数値。有効数字 12 桁（小数点以下の桁数を固定すると、1e-7 のような小さい指標が 0 に潰れる）。"""
    try:
        number = float(value)
    except (TypeError, ValueError):
        return ""
    return "nan" if number != number else f"{number:.12g}"


def show(value) -> str:
    """表に出す数値（有効数字 6 桁）。数値でなければ "-"。"""
    number = _number(value)
    return "-" if number is None else f"{number:.6g}"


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


def row_from_results(record: dict, exp: str | None = None, run: str | None = None) -> dict:
    """results.json 1件から、自動で埋まる列を作る。exp と run は出力フォルダの名前を渡す。"""
    name_exp, _, name_run = str(record.get("exp_name", "")).partition("/")
    cv = record.get("cv", {})
    git = record.get("git", {}) or {}
    evaluator = record.get("evaluator", {}) or {}
    rows = f"{cv['n_scored']}/{cv['n_rows']}" if "n_scored" in cv and "n_rows" in cv else ""
    cells = {
        "exp": exp or name_exp,
        "run": run or name_run,
        "created": str(record.get("created_at", "")),
        "metric": record.get("metric", {}).get("name", ""),
        "cv": _fmt(cv.get("score")),
        "fold_std": _fmt(cv.get("fold_std")),
        "folds": f"{len(cv.get('used_folds', []))}/{len(cv.get('all_folds', []))}",
        "rows": rows,
        "comparable": "yes" if record.get("comparable", False) else "no",
        "not_comparable_reasons": "、".join(record.get("not_comparable_reasons") or []),
        "series": series_id(record),
        "seed": "" if record.get("seed") is None else str(record.get("seed")),
        "eval_gen": str(evaluator.get("generation", "")),
        "eval_state": str(evaluator.get("status", "")),
        "commit": str(git.get("commit") or "")[:7],
        "dirty": "*" if git.get("dirty") else "",
        "eval_digest": str(evaluator.get("digest", "")),
        "fold_fp": str((record.get("folds") or {}).get("fingerprint") or ""),
        "target_fp": str((record.get("target") or {}).get("fingerprint") or ""),
        "train_on": str(cv.get("train_on", "rest")),
    }
    # 台帳のセルはすべて文字列にする。記録の中の値が文字列でなくても（壊れた記録の指標名など）、表を描くところで落とさない
    return {column: str(value) for column, value in cells.items()}


def unfinished_row(exp: str, run: str, status: dict) -> dict:
    """「実行中」の印だけがある実行の行。CV は空で、比較対象にならない。"""
    return {
        "exp": exp,
        "run": run,
        "created": str(status.get("started_at", "")),
        "comparable": "no",
        "eval_state": UNFINISHED,
    }


def _oof_mismatch(record: dict, oof: pd.DataFrame, y: np.ndarray) -> str:
    """oof.csv が、記録された実行の全行をそのまま持っていなければ、違う点を返す（同じなら空文字）。

    残っている行だけで採点し直すと、難しい行を消した OOF や、別の分割の OOF でも、記録された CV と一致しうる。
    """
    cv, n_table = record["cv"], record["folds"]["n_table"]
    ids, fold = oof[oof.columns[0]], oof[FOLD_COL]
    used, every = set(cv["used_folds"]), set(cv["all_folds"])
    whole_table = n_table in (None, cv["n_rows"])
    if ids.duplicated().any():
        return "oof.csv の id が重複している"
    if len(oof) != cv["n_rows"]:
        return f"oof.csv の行数（{len(oof)}）が記録（{cv['n_rows']}）と違う"
    if set(fold) - {TRAIN_ONLY} != every:
        return f"oof.csv の fold の番号（{sorted(set(fold) - {TRAIN_ONLY})}）が記録（{sorted(every)}）と違う"
    if (n_scored := int(fold.isin(used).sum())) != cv["n_scored"]:
        return f"oof.csv の採点した行数（{n_scored}）が記録（{cv['n_scored']}）と違う"
    # 行を絞った実行では、記録にあるのは fold 表全体の fingerprint なので、oof.csv からは確かめられない
    if whole_table and fold_fingerprint(oof[[ids.name, FOLD_COL]]) != record["folds"]["fingerprint"]:
        return "oof.csv の id か fold の割り当てが、記録された fold 表（fingerprint）と違う"
    if target_fingerprint(ids, y) != record["target"]["fingerprint"]:
        return "oof.csv の正解が、記録された正解（fingerprint）と違う"
    return ""


def _score_mismatch(cv: dict, score: float, by_fold: dict[str, float]) -> str:
    """記録された CV・fold ごとのスコア・その平均と標準偏差が、oof.csv から計算し直した値と違えば、違う点を返す（同じなら空文字）。

    平均と標準偏差は、確かめ終わった記録のスコアから計算する。計算し直したスコアを使うと、環境による末尾の桁の違いが、
    fold の差に比べて大きく出ることがある。
    """

    def compare(name: str, recorded, actual: float) -> str:
        value = _number(recorded)
        if value is not None and math.isclose(actual, value, rel_tol=1e-9, abs_tol=1e-12):
            return ""
        return (
            f"記録された {name} {_fmt(recorded) or repr(recorded)} が、oof.csv から計算し直した値 {_fmt(actual)} と違う"
        )

    if problem := compare("CV", cv.get("score"), score):
        return problem
    recorded = cv.get("fold_scores")
    if not isinstance(recorded, dict) or set(recorded) != set(by_fold):
        return f"記録された fold ごとのスコア（fold_scores）が、oof.csv の採点した fold（{', '.join(by_fold)}）とそろっていない"
    problems = [compare(f"fold {fold} のスコア", recorded[fold], actual) for fold, actual in by_fold.items()]
    if not any(problems):
        scores = list(recorded.values())
        problems = [
            compare("fold_mean", cv.get("fold_mean"), float(np.mean(scores))),
            compare("fold_std", cv.get("fold_std"), float(np.std(scores))),
        ]
    return next(filter(None, problems), "")


def _split_problem(record: dict) -> str:
    """いまの [validation] の条件で検証の切り方を確かめた実行だと言えなければ、その理由を返す（言えれば空文字）。

    条件は、学習の前に utils/runner.py が確かめて folds.validation に残す。条件を書く前や変える前に学習した実行と、
    自作のループの実行は、その条件に合っているかが分からない。
    """
    facts = C.load_competition().get("validation", {})
    train_on = (record.get("cv") or {}).get("train_on")
    if (time_column := facts.get("time_column")) and train_on != "past":
        return (
            f"時刻の列 {time_column} で検証を切るコンペなのに、未来の行でも学習している"
            f"（train_on={train_on!r}。train_on='past' で学習し直すと比べられる）"
        )
    checked = (record.get("folds") or {}).get("validation") or {}
    for key, value in facts.items():
        if value and checked.get(key) != value:
            return (
                f"検証の切り方の条件 {key} = {value!r}（competition/competition.toml の [validation]）を確かめずに学習している"
                f"（学習したときの {key}: {checked.get(key) or '条件なし'}。いまの条件で学習し直すと比べられる）"
            )
    return ""


def cv_problem(record: dict, run_dir: Path, oof_csv: bytes | None = None) -> str:
    """results.json の CV を oof.csv から確かめ、信用できない理由を返す（確かめられれば空文字）。

    oof.csv が記録された実行の全行を持っていることを確かめてから、utils/cv.py の run_cv と同じように、
    回した fold の全行をまとめて competition/metric.py で採点し直す。fold ごとのスコアも同じように確かめる。
    正解は学習したときの型に戻す。
    予測が id と入れ替わっていても CV は同じになりうるので、最後に、学習のあとで書き換えられていないかも確かめる。
    いまの [validation] の条件を確かめずに学習した実行（条件を書く前の実行など）も信用しない（_split_problem）。
    debug や一部の fold だけの実行も、記録どおりなら空文字を返す（比べてよいかは comparable が別に持つ）。
    比較可能と記録されているのに、debug などの比べられない理由がある記録は、つじつまが合わないので信用しない。
    oof_csv には、読み込み済みの oof.csv の中身を渡せる（呼び出し側が使う中身と、ここで確かめる中身を同じにするため）。
    """
    from competition import metric

    cv = record.get("cv") or {}
    if _number(cv.get("score")) is None:
        return f"{RESULTS_FILE} に有限の CV が無い"
    against = dict.fromkeys([*(record.get("not_comparable_reasons") or []), *record_state_reasons(record)])
    if record.get("comparable") and against:
        return f"比較可能（comparable: true）と記録されているのに、比べられない理由がある（{'、'.join(against)}）"
    if problem := _split_problem(record):
        return problem
    oof_hash = (record.get("oof") or {}).get("sha256")
    if not (cv.get("target_dtype") and oof_hash):
        return (
            "正解の型（cv.target_dtype）か oof.csv のハッシュ（oof.sha256）の記録が無く、CV を確かめられない"
            "（この記録を始める前の版で学習した実行。学習し直すと比べられる）"
        )
    try:
        # 1回だけ読み、採点もハッシュの照合も同じ中身で行う（途中で学習し直されても、別の実行の値が混ざらない）
        content = (Path(run_dir) / OOF_FILE).read_bytes() if oof_csv is None else oof_csv
        oof = load_oof(content)
        y = oof_targets(content, cv["target_dtype"])
        if mismatch := _oof_mismatch(record, oof, y):
            return mismatch
        fold = oof[FOLD_COL].to_numpy()
        scored = np.isin(fold, cv["used_folds"])
        pred = oof[pred_columns(oof)].to_numpy(dtype=float)
        if not np.isfinite(pred[scored]).all():
            return "oof.csv に未予測の行がある"
        pred = pred[:, 0] if pred.shape[1] == 1 else pred
        by_fold = {str(k): float(metric.score(y[fold == k], pred[fold == k])) for k in sorted(cv["used_folds"])}
        problem = _score_mismatch(cv, float(metric.score(y[scored], pred[scored])), by_fold)
        rewritten = hashlib.sha256(content).hexdigest() != oof_hash
    except Exception as exc:
        # 指標はコンペごとの実装なので、送出される例外の種類は決まっていない。1件の失敗で集計を止めず、理由を残す
        return f"oof.csv から CV を計算し直せない（{type(exc).__name__}: {exc}）"
    if not problem:
        return "oof.csv が学習のあとで書き換えられている（記録されたハッシュと違う）" if rewritten else ""
    if (record.get("evaluator") or {}).get("digest") != evaluator.code_digest():
        problem += "（評価器のコードが今と違う状態で学習されている。指標を直したあとなら、学習し直すと比べられる）"
    return problem


def scan_results(exp_root: Path) -> list[dict]:
    """output/experiments/<exp>/<run>/ を見て、実行ごとの行を作る。

    CV を oof.csv から再現できない実行と、記録を読めない実行は、理由を付けて比較対象外にする
    （読み飛ばすと、台帳に残っている以前の行が「比較可能」のままになる）。
    """
    rows = []
    for run_dir in sorted(p for p in exp_root.glob("*/*") if p.is_dir()):
        exp, run = run_dir.parent.name, run_dir.name
        results, status = run_dir / RESULTS_FILE, run_dir / STATUS_FILE
        try:
            if results.exists():
                record = load_results(results)
                recorded = str(record.get("exp_name", ""))
                if recorded and recorded != f"{exp}/{run}":
                    click.echo(
                        f"注意: {results} の exp_name は {recorded} ですが、フォルダの名前（{exp}/{run}）で台帳に載せます",
                        err=True,
                    )
                row = row_from_results(record, exp, run)
                if row["comparable"] == "yes" and (problem := cv_problem(record, run_dir)):
                    row |= {"comparable": "no", "not_comparable_reasons": problem}
                    click.echo(f"注意: {exp}/{run} は比較対象外です: {problem}", err=True)
                rows.append(row)
            elif status.exists():
                marker = json.loads(status.read_text(encoding="utf-8"))
                if not isinstance(marker, dict):
                    raise ValueError("中身が印の形をしていない")
                rows.append(unfinished_row(exp, run, marker))
        except (OSError, ValueError) as exc:
            problem = f"{RESULTS_FILE if results.exists() else STATUS_FILE} を読めない（{exc}）"
            rows.append({"exp": exp, "run": run, "comparable": "no", "not_comparable_reasons": problem})
            click.echo(f"警告: {exp}/{run} の {problem}", err=True)
    return rows


def latest_lb(ledger_rows: list[dict], slug: str = "") -> dict[tuple[str, str], tuple[str, str]]:
    """提出台帳から、実験ごとの最新の (public LB, 提出時の CV) を取り出す。

    slug を渡すと、そのコンペへの提出だけを見る（同じ実験名の、別のコンペの LB を載せないため）。
    """
    scores: dict[tuple[str, str], tuple[str, str]] = {}
    mine = [r for r in ledger_rows if not slug or r.get("competition") == slug]
    for row in sorted(mine, key=lambda r: r.get("submitted_at", "")):
        if row.get("exp") and row.get("public_lb"):
            scores[(row["exp"], row["run"])] = (row["public_lb"], row.get("cv", ""))
    return scores


def foreign_lb(ledger_rows: list[dict], slug: str) -> set[tuple[str, str, str]]:
    """別のコンペへの提出の (exp, run, public LB)。以前の集計が結果の台帳に書いた LB の出どころを確かめるのに使う。"""
    others = [r for r in ledger_rows if slug and r.get("competition") not in ("", None, slug) and r.get("public_lb")]
    return {(r.get("exp", ""), r.get("run", ""), _fmt(r["public_lb"])) for r in others}


def _same_cv(a, b) -> bool:
    """同じ CV か。台帳に書く精度（有効数字 12 桁）に揃えてから比べる。"""
    return _number(a) is not None and _number(b) is not None and _fmt(a) == _fmt(b)


def merge(
    existing: list[dict],
    scanned: list[dict],
    lb: dict[tuple[str, str], tuple[str, str]],
    notes: list[str] | None = None,
    *,
    foreign: set[tuple[str, str, str]] | None = None,
) -> list[dict]:
    """既存の台帳に、スキャン結果と LB を重ねる。人が書いた列と、消えた実験の行は残す。

    LB は「その CV のモデル」を提出したときの値だけを載せる。提出後に同じ run を学習し直して
    CV が変わった場合、古いモデルの LB と新しい CV から Gap を計算しない。
    status（keep など）も、付けたときの CV に対する判定なので、CV が変わったら外す。メモは人の文章なので残す。
    foreign（foreign_lb の値）を渡すと、既存の台帳にある LB のうち、別のコンペの提出のものを外す。
    LB や status を外したときは、その旨を notes に足す（呼び出し側が表示する）。
    """
    notes = notes if notes is not None else []
    table = {(r["exp"], r["run"]): dict(r) for r in existing}
    for key, row in table.items():
        value = _fmt(row.get("lb_public"))
        own = _fmt(lb[key][0]) if key in lb else ""
        if (*key, value) in (foreign or set()) and value != own:
            notes.append(f"{key[0]}/{key[1]}: 台帳の LB（{value}）は別のコンペへの提出のスコアなので、表から外しました")
            row["lb_public"] = ""
    for row in scanned:
        key = (row["exp"], row["run"])
        old = table.get(key, {})
        merged = {col: "" for col in COLUMNS}
        merged.update({col: old.get(col, "") for col in MANUAL_COLUMNS})
        new_cv = row.get("cv", "")
        if old.get("lb_public") and _same_cv(old.get("cv"), new_cv):
            merged["lb_public"] = old["lb_public"]  # 手入力した LB は、CV が同じ間だけ引き継ぐ
        elif old.get("lb_public"):
            change = f"CV が {old.get('cv') or '-'} から {new_cv} に変わった" if new_cv else "結果が無くなった"
            notes.append(
                f"{row['exp']}/{row['run']}: {change}ので、"
                f"以前の LB（{old['lb_public']}）を表から外しました（別のモデルのスコアです）"
            )
        if merged["status"]:
            # 途中で落ちた再実行をはさんでも引き継ぐ。結果が無い run に付けた印（crash など）は空のまま
            judged_cv = _fmt(old.get("status_cv") or old.get("cv"))
            merged["status_cv"] = judged_cv
            if new_cv and new_cv != judged_cv:
                notes.append(
                    f"{row['exp']}/{row['run']}: CV が {judged_cv or '-'} から {new_cv} に変わったので、"
                    f"以前の判定（{merged['status']}）を外しました。"
                    f"メモ「{merged['note']}」は、変わる前の CV について書かれたものです"
                )
                merged |= {"status": "", "status_cv": ""}
        merged.update(row)
        table[key] = merged
    for key, row in table.items():
        if key in lb:
            public, cv_at_submit = lb[key]
            if not cv_at_submit or _same_cv(cv_at_submit, row.get("cv")):
                row["lb_public"] = _fmt(public)
        if not row.get("cv"):
            row["lb_public"] = ""  # 結果が無い（実行中か途中で落ちた）行に、以前のモデルの LB を残さない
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


def series_breakdown(rows: list[dict]) -> list[str]:
    """系列ごとの内訳（指標・評価器・fold 表・正解・学習範囲）の表。どれが違って分かれたかを追うためのもの。"""
    seen: dict[str, dict] = {}
    for row in comparable_rows(rows):
        entry = seen.setdefault(row.get("series", ""), {"n": 0, **{part: row.get(part, "") for part in SERIES_PARTS}})
        entry["n"] += 1
    current = current_series(rows)
    lines = ["| 系列 | 実験数 | 指標 | 評価器のコード | fold 表 | 正解 | 学習範囲 |", "|---|---|---|---|---|---|---|"]
    for series, entry in sorted(seen.items(), key=lambda item: (item[0] != current, item[0])):
        mark = "（いまの系列）" if series == current else ""
        cells = [entry[part] or "-" for part in SERIES_PARTS]
        lines.append(f"| {series or '-'}{mark} | {entry['n']} | " + " | ".join(cells) + " |")
    return lines


def render_markdown(rows: list[dict], greater_is_better: bool) -> str:
    best = best_row(rows, greater_is_better)
    bests = best_by_series(rows, greater_is_better)
    direction = "大きいほど良い" if greater_is_better else "小さいほど良い"
    lines = [BEGIN, "", f"`make results` で自動生成（手で編集しない）。指標は{direction}。Gap は LB − CV。", ""]
    if best:
        lines += [f"**ベスト CV: {show(best['cv'])}**（{best['exp']}/{best['run']}、系列 {best['series'] or '-'}）", ""]
    if len(bests) > 1:
        lines += [
            f"系列が {len(bests)} 個あります。指標・評価器のコード・fold 表・正解・学習範囲のどれかが違う実験どうしは、"
            "CV を比べられません。ベストは系列ごとに選んでいます（太字）。下の表で、どの項目が違うかを確かめられます。",
            "",
            *series_breakdown(rows),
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
        cv = show(row["cv"]) if row["cv"] else "-"
        if any((row["exp"], row["run"]) == (b["exp"], b["run"]) for b in bests.values()):
            cv = f"**{cv}**"
        if row["eval_state"] == UNFINISHED:
            cv = "（実行中か中断）"
        elif (row["exp"], row["run"]) not in ranked and row["cv"]:
            cv += "（比較不可）"
        evaluator = f"g{row['eval_gen']}" if row["eval_gen"] not in ("", "0") else "未凍結"
        if row["eval_state"] == "changed":
            evaluator += " ⚠変更あり"
        if row["eval_state"] == UNFINISHED:
            evaluator = "-"
        note = row["note"].replace("|", "/")
        lines.append(
            f"| {row['exp']} | {row['run']} | {row['created'][:10]} | {cv} | {show(row['fold_std'])} | "
            f"{show(row['lb_public'])} | {show(row['gap'])} | {row['folds'] or '-'} | {row['rows'] or '-'} | "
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
    try:
        slug = C.load_competition(root)["slug"]
        scanned = scan_results(root / "output" / "experiments")
    except (C.CompetitionError, evaluator.EvaluatorError) as exc:
        # 検証の切り方や評価器の対象を読み違えたまま「比較可能」と書かない
        raise click.ClickException(str(exc)) from exc
    submissions = read_ledger(root / LEDGER_FILE)
    rows = merge(
        read_tsv(tsv),
        scanned,
        latest_lb(submissions, slug),
        notes,
        foreign=foreign_lb(submissions, slug),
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
            target |= {"status": status, "status_cv": target["cv"]}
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
        click.echo(f"ベスト CV: {show(best['cv'])}（{best['exp']}/{best['run']}、系列 {best['series'] or '-'}）")
    for row in rows:
        if row["eval_state"] == UNFINISHED:
            click.echo(f"注意: {row['exp']}/{row['run']} は結果がありません（実行中か、途中で落ちています）", err=True)
    series_count = len(best_by_series(rows, greater))
    if series_count > 1:
        click.echo(
            f"注意: 系列が {series_count} 個あります。系列が違う実験の CV は比べられません（{EXPERIMENTS_MD} を参照）"
        )


if __name__ == "__main__":
    main()
