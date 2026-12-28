import json

import numpy as np
import pytest
from click.testing import CliRunner

from tools import collect_results as T
from utils import artifacts as A
from utils.cv import run_cv


def result(
    exp_name,
    score,
    *,
    comparable=True,
    gen=1,
    state="frozen",
    std=0.01,
    created="2027-01-10T00:00:00+00:00",
    metric="rmse",
    digest="d1",
    fold_fp="f1",
    target_fp="t1",
    train_on="rest",
):
    return {
        "exp_name": exp_name,
        "created_at": created,
        "metric": {"name": metric, "greater_is_better": False},
        "cv": {
            "score": score,
            "fold_std": std,
            "used_folds": [0, 1] if comparable else [0],
            "all_folds": [0, 1],
            "n_rows": 100,
            "n_scored": 100 if comparable else 50,
            "train_on": train_on,
        },
        "comparable": comparable,
        "seed": 0,
        "folds": {"fingerprint": fold_fp, "n_table": 100},
        "target": {"fingerprint": target_fp},
        "git": {"commit": "abcdef1234", "dirty": True},
        "evaluator": {"status": state, "generation": gen, "digest": digest},
    }


def write(root, exp_name, record):
    path = root / exp_name / "results.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(record))
    write_oof(path.parent, record["cv"]["score"])


def write_oof(run_dir, score):
    """計算し直した RMSE が score になる oof.csv（本物の実行は results.json と一緒に必ず書く）。"""
    lines = ["id,fold,target,pred", *(f"{i},{i % 2},0.0,{score!r}" for i in range(4))]
    (run_dir / "oof.csv").write_text("\n".join(lines) + "\n")


def test_row_is_built_from_results_json():
    row = T.row_from_results(result("exp001_a/000", 0.5))
    assert (row["exp"], row["run"], row["cv"], row["folds"], row["comparable"]) == (
        "exp001_a",
        "000",
        "0.5",
        "2/2",
        "yes",
    )
    assert (row["commit"], row["dirty"], row["eval_gen"], row["eval_state"]) == ("abcdef1", "*", "1", "frozen")
    assert (row["rows"], row["created"][:10]) == ("100/100", "2027-01-10")
    assert len(row["series"]) == 6
    assert [row[part] for part in T.SERIES_PARTS] == ["rmse", "d1", "f1", "t1", "rest"]  # 系列の内訳も残す


def test_series_changes_with_anything_that_makes_scores_incomparable():
    base = T.series_id(result("a/000", 0.5))
    assert T.series_id(result("b/001", 0.1, std=0.5, created="2027-02-01T00:00:00+00:00")) == base
    different = [
        result("a/000", 0.5, metric="mae"),  # 指標が違う
        result("a/000", 0.5, digest="d2"),  # 評価器のコードが違う
        result("a/000", 0.5, fold_fp="f2"),  # fold 表が違う
        result("a/000", 0.5, target_fp="t2"),  # 正解が違う（変換した目的変数など）
        result("a/000", 0.5, train_on="past"),  # 学習に使う行の範囲が違う
    ]
    ids = [T.series_id(r) for r in different]
    assert base not in ids and len(set(ids)) == len(ids)


def test_scan_reads_every_run_and_skips_broken_files(tmp_path):
    write(tmp_path, "exp001_a/000", result("exp001_a/000", 0.5))
    write(tmp_path, "exp002_b/000", result("exp002_b/000", 0.4))
    (tmp_path / "exp003_c" / "000").mkdir(parents=True)
    (tmp_path / "exp003_c" / "000" / "results.json").write_text("{broken")
    assert [(r["exp"], r["run"]) for r in T.scan_results(tmp_path)] == [("exp001_a", "000"), ("exp002_b", "000")]


def test_manual_columns_and_vanished_runs_survive_a_rescan():
    existing = [
        T.row_from_results(result("exp001_a/000", 0.5))
        | {"status": "discard", "note": "CV 悪化", "lb_public": "0.6", "gap": ""},
        {col: "" for col in T.COLUMNS}
        | {"exp": "exp009_z", "run": "000", "status": "crash", "note": "OOM", "comparable": "no"},
    ]
    rows = T.merge(existing, [T.row_from_results(result("exp001_a/000", 0.5))], {})
    a = next(r for r in rows if r["exp"] == "exp001_a")
    assert (a["cv"], a["status"], a["note"], a["lb_public"]) == ("0.5", "discard", "CV 悪化", "0.6")
    assert a["gap"] == "0.1"  # Gap は LB − CV
    assert any(r["exp"] == "exp009_z" and r["status"] == "crash" for r in rows)


def test_leaderboard_score_of_an_older_model_is_dropped_when_the_cv_changes():
    # 同じ run を学習し直して CV が変わったら、以前のモデルの LB と新しい CV を並べない
    existing = [T.row_from_results(result("exp001_a/000", 0.5)) | {"lb_public": "0.6", "note": "手入力"}]
    notes: list[str] = []
    row = T.merge(existing, [T.row_from_results(result("exp001_a/000", 0.45))], {}, notes)[0]
    assert (row["cv"], row["lb_public"], row["gap"], row["note"]) == ("0.45", "", "", "手入力")
    assert len(notes) == 1 and "exp001_a/000" in notes[0] and "（0.6）" in notes[0]


def test_lb_from_the_submission_ledger_fills_lb_and_gap():
    ledger = [
        {"exp": "exp001_a", "run": "000", "public_lb": "0.7", "cv": "0.5", "submitted_at": "2027-01-10T00:00:00"},
        {"exp": "exp001_a", "run": "000", "public_lb": "0.65", "cv": "0.5", "submitted_at": "2027-01-11T00:00:00"},
        {"exp": "exp002_b", "run": "000", "public_lb": "", "cv": "0.4", "submitted_at": "2027-01-11T00:00:00"},
    ]
    lb = T.latest_lb(ledger)
    assert lb == {("exp001_a", "000"): ("0.65", "0.5")}
    row = T.merge([], [T.row_from_results(result("exp001_a/000", 0.5))], lb)[0]
    assert (row["lb_public"], row["gap"]) == ("0.65", "0.15")


def test_ledger_score_is_only_used_for_the_model_that_was_submitted():
    scanned = [T.row_from_results(result("exp001_a/000", 0.45))]  # 提出後に学習し直して CV が変わった
    stale = {("exp001_a", "000"): ("0.65", "0.5")}
    assert T.merge([], scanned, stale)[0]["lb_public"] == ""
    unknown_cv = {("exp001_a", "000"): ("0.65", "")}  # CV を記録していない提出（手で作ったファイルなど）は載せる
    assert T.merge([], scanned, unknown_cv)[0]["lb_public"] == "0.65"


def test_crash_mark_is_cleared_only_when_a_run_that_had_no_result_now_has_one():
    placeholder = {col: "" for col in T.COLUMNS} | {"exp": "exp001_a", "run": "000", "status": "crash", "note": "OOM"}
    fixed = T.merge([placeholder], [T.row_from_results(result("exp001_a/000", 0.5))], {})[0]
    assert (fixed["status"], fixed["note"], fixed["cv"]) == ("", "OOM", "0.5")
    # 結果がある run に人が付けた crash（結果が壊れていると判断した）は、再集計で消さない
    judged = T.row_from_results(result("exp002_b/000", 0.4)) | {"status": "crash", "note": "学習が途中で発散"}
    kept = T.merge([judged], [T.row_from_results(result("exp002_b/000", 0.4))], {})[0]
    assert kept["status"] == "crash"


def test_best_ignores_runs_that_must_not_be_compared():
    rows = T.merge(
        [],
        [
            T.row_from_results(result("exp001_a/000", 0.50)),
            T.row_from_results(result("exp002_b/000", 0.10, comparable=False)),  # 一部 fold
            T.row_from_results(result("exp003_c/000", 0.20, state="changed")),  # 評価器が書き換えられた状態で学習
            T.row_from_results(result("exp004_d/000", 0.30)),
            T.row_from_results(result("exp005_e/000", 0.05)),  # あとで discard にする
            T.row_from_results(result("exp006_f/000", float("nan"))),  # 指標が計算できなかった
            T.row_from_results(result("exp007_g/000", 0.01)),  # あとで crash にする
        ],
        {},
    )
    next(r for r in rows if r["exp"] == "exp005_e")["status"] = "discard"
    next(r for r in rows if r["exp"] == "exp007_g")["status"] = "crash"
    assert {r["exp"] for r in T.comparable_rows(rows)} == {"exp001_a", "exp004_d"}
    assert T.best_row(rows, greater_is_better=False)["exp"] == "exp004_d"
    assert T.best_row(rows, greater_is_better=True)["exp"] == "exp001_a"
    assert T.best_row([], greater_is_better=False) is None


def test_best_is_chosen_inside_the_newest_series_only():
    old_metric = [
        T.row_from_results(result("exp001_a/000", 0.10, digest="old", created="2027-01-01T00:00:00+00:00")),
        T.row_from_results(result("exp002_b/000", 0.20, digest="old", created="2027-01-02T00:00:00+00:00")),
    ]
    new_metric = [  # 評価器を直したあとの実験。値は大きいが、古い系列の 0.10 とは比べられない
        T.row_from_results(result("exp003_c/000", 0.90, digest="new", created="2027-01-05T00:00:00+00:00")),
        T.row_from_results(result("exp004_d/000", 0.80, digest="new", created="2027-01-06T00:00:00+00:00")),
    ]
    rows = T.merge([], old_metric + new_metric, {})
    assert T.current_series(rows) == new_metric[0]["series"]
    assert T.best_row(rows, greater_is_better=False)["exp"] == "exp004_d"
    by_series = T.best_by_series(rows, greater_is_better=False)
    assert {series: row["exp"] for series, row in by_series.items()} == {
        old_metric[0]["series"]: "exp001_a",
        new_metric[0]["series"]: "exp004_d",
    }
    text = T.render_markdown(rows, greater_is_better=False)
    assert "系列が 2 個あります" in text and "**ベスト CV: 0.8**" in text
    order = [line.split("|")[1].strip() for line in text.splitlines() if line.startswith("| exp")]
    assert order == ["exp004_d", "exp003_c", "exp001_a", "exp002_b"]  # いまの系列が先


def test_markdown_table_marks_best_and_non_comparable_runs():
    rows = T.merge(
        [],
        [
            T.row_from_results(result("exp001_a/000", 0.5)),
            T.row_from_results(result("exp002_b/000", 0.1, comparable=False)),
            T.row_from_results(result("exp003_c/000", 0.4, state="changed")),
        ],
        {},
    )
    rows[0]["note"] = "a|b"
    text = T.render_markdown(rows, greater_is_better=False)
    lines = [line for line in text.splitlines() if line.startswith("| exp")]
    assert [line.split("|")[1].strip() for line in lines] == ["exp001_a", "exp002_b", "exp003_c"]
    assert "**0.5**" in lines[0] and "a/b" in lines[0]
    assert "（比較不可）" in lines[1]
    assert "（比較不可）" in lines[2] and "⚠変更あり" in lines[2] and "**" not in lines[2]
    assert "Gap は LB − CV" in text and "系列が" not in text
    assert text.startswith(T.BEGIN) and text.endswith(T.END)


def test_markdown_block_is_replaced_in_place_and_other_text_is_kept(tmp_path):
    path = tmp_path / "experiments.md"
    path.write_text(f"# 実験記録\n\n手書きの前文\n\n{T.BEGIN}\n古い表\n{T.END}\n\n## 重要な知見\n\n- 手書きのメモ\n")
    T.update_markdown(path, f"{T.BEGIN}\n新しい表\n{T.END}")
    text = path.read_text()
    assert "新しい表" in text and "古い表" not in text
    assert "手書きの前文" in text and "手書きのメモ" in text


def test_markdown_block_is_appended_when_markers_are_missing(tmp_path):
    path = tmp_path / "experiments.md"
    path.write_text("# 実験記録\n\n手書き\n")
    T.update_markdown(path, f"{T.BEGIN}\n表\n{T.END}")
    text = path.read_text()
    assert text.index("手書き") < text.index(T.BEGIN) and text.count(T.BEGIN) == 1


def test_tsv_roundtrip_strips_tabs_and_newlines(tmp_path):
    rows = [{col: "" for col in T.COLUMNS} | {"exp": "exp001_a", "run": "000", "note": "a\tb\nc"}]
    T.write_tsv(tmp_path / "results.tsv", rows)
    back = T.read_tsv(tmp_path / "results.tsv")
    assert back[0]["note"] == "a b c" and list(back[0]) == T.COLUMNS


def test_cli_marks_runs_and_records_a_manual_leaderboard_score(tmp_path, monkeypatch):
    from click.testing import CliRunner

    monkeypatch.setattr(T.C, "project_root", lambda: tmp_path)
    write(tmp_path / "output" / "experiments", "exp001_a/000", result("exp001_a/000", 0.5))
    (tmp_path / "docs").mkdir()
    runner = CliRunner()

    done = runner.invoke(T.main, ["--mark", "exp001_a/000", "--status", "keep", "--note", "基準", "--lb", "0.62"])
    assert done.exit_code == 0, done.output
    row = T.read_tsv(tmp_path / T.RESULTS_TSV)[0]
    assert (row["status"], row["note"], row["lb_public"], row["gap"]) == ("keep", "基準", "0.62", "0.12")

    again = runner.invoke(T.main, [])  # 再集計しても、人が書いた列と手入力の LB は残る
    assert again.exit_code == 0
    row = T.read_tsv(tmp_path / T.RESULTS_TSV)[0]
    assert (row["status"], row["lb_public"], row["gap"]) == ("keep", "0.62", "0.12")

    crashed = runner.invoke(T.main, ["--mark", "exp002_b/000", "--status", "crash", "--note", "OOM"])
    assert crashed.exit_code == 0
    assert [(r["exp"], r["status"]) for r in T.read_tsv(tmp_path / T.RESULTS_TSV)] == [
        ("exp001_a", "keep"),
        ("exp002_b", "crash"),
    ]
    missing = runner.invoke(T.main, ["--mark", "exp003_c/000", "--status", "keep"])
    assert missing.exit_code == 2 and "results.json がありません" in missing.output
    assert "ベスト CV: 0.5**" in (tmp_path / T.EXPERIMENTS_MD).read_text()


def test_exp_and_run_come_from_the_folder_name_not_from_the_file(tmp_path, capsys):
    # 再発防止: 古い結果のフォルダを改名して残すと（000 → 000_old）、中の exp_name は改名前のままなので、
    # 新しい結果の行を古い結果が上書きしていた
    write(tmp_path, "exp001_a/000", result("exp001_a/000", 0.40))
    write(tmp_path, "exp001_a/000_old", result("exp001_a/000", 0.90))
    rows = T.scan_results(tmp_path)
    assert [(r["exp"], r["run"], r["cv"]) for r in rows] == [
        ("exp001_a", "000", "0.4"),
        ("exp001_a", "000_old", "0.9"),
    ]
    assert "000_old" in capsys.readouterr().err  # 名前が食い違っていることは知らせる
    merged = T.merge([], rows, {})
    assert {(r["run"], r["cv"]) for r in merged} == {("000", "0.4"), ("000_old", "0.9")}


def test_run_that_only_has_a_running_marker_keeps_no_score(tmp_path):
    # 再発防止: 学習し直して途中で落ちた run に、前回の CV と LB が残り続けていた
    run_dir = tmp_path / "exp001_a" / "000"
    run_dir.mkdir(parents=True)
    marker = {"status": "running", "exp_name": "exp001_a/000", "started_at": "2027-01-12T00:00:00+00:00"}
    (run_dir / T.STATUS_FILE).write_text(json.dumps(marker))
    scanned = T.scan_results(tmp_path)
    assert [(r["exp"], r["run"], r["eval_state"], r["comparable"]) for r in scanned] == [
        ("exp001_a", "000", T.UNFINISHED, "no")
    ]
    existing = [
        T.row_from_results(result("exp001_a/000", 0.5)) | {"lb_public": "0.6", "status": "keep", "note": "基準"}
    ]
    notes: list[str] = []
    row = T.merge(existing, scanned, {("exp001_a", "000"): ("0.6", "0.5")}, notes)[0]
    assert (row["cv"], row["lb_public"], row["gap"], row["series"]) == ("", "", "", "")
    assert (row["status"], row["note"], row["created"][:10]) == ("keep", "基準", "2027-01-12")  # 人が書いた列は残る
    assert len(notes) == 1 and "結果が無くなった" in notes[0]
    assert T.comparable_rows([row]) == [] and T.best_row([row], greater_is_better=False) is None
    text = T.render_markdown([row], greater_is_better=False)
    assert "（実行中か中断）" in text and "ベスト CV" not in text and "比較不可" not in text


def test_finished_run_wins_over_a_leftover_marker(tmp_path):
    write(tmp_path, "exp001_a/000", result("exp001_a/000", 0.5))
    (tmp_path / "exp001_a" / "000" / T.STATUS_FILE).write_text("{}")
    assert [(r["cv"], r["eval_state"]) for r in T.scan_results(tmp_path)] == [("0.5", "frozen")]


def test_run_folder_without_any_record_is_not_listed(tmp_path):
    (tmp_path / "exp001_a" / "000").mkdir(parents=True)  # 手で作った空のフォルダ
    (tmp_path / "exp001_a" / "notes.txt").write_text("x")
    assert T.scan_results(tmp_path) == []


def test_leaderboard_score_is_joined_for_a_cv_with_many_digits():
    # 再発防止: 提出台帳の CV（丸めていない値）と実験台帳の CV（桁を揃えた文字列）を別々の精度で比べていて、
    # 実際の CV（0.123456789012345 のような値）では LB が一度も載らなかった
    score = 0.123456789012345
    scanned = [T.row_from_results(result("exp001_a/000", score))]
    lb = T.latest_lb(
        [{"exp": "exp001_a", "run": "000", "public_lb": "0.2", "cv": repr(score), "submitted_at": "2027-01-10"}]
    )
    row = T.merge([], scanned, lb)[0]
    assert (row["cv"], row["lb_public"]) == ("0.123456789012", "0.2")
    assert abs(float(row["gap"]) - (0.2 - score)) < 1e-9
    # 手入力した LB も、同じ CV で集計し直すあいだは残る
    manual = [dict(scanned[0], lb_public="0.21")]
    assert T.merge(manual, scanned, {})[0]["lb_public"] == "0.21"
    # 13 桁目より先だけが違う値は「同じ CV」。12 桁目までに違いがあれば別のモデル
    assert T.merge(manual, [T.row_from_results(result("exp001_a/000", score + 1e-15))], {})[0]["lb_public"] == "0.21"
    assert T.merge(manual, [T.row_from_results(result("exp001_a/000", score + 1e-9))], {})[0]["lb_public"] == ""


def test_tiny_and_huge_metric_values_keep_their_digits():
    # 再発防止: 小数点以下 6 桁に固定していたので、1e-7 台の指標がすべて 0.000000 になり、順位が付かなかった
    rows = T.merge(
        [],
        [
            T.row_from_results(result("exp001_a/000", 2.5e-7, std=1e-9)),
            T.row_from_results(result("exp002_b/000", 1.5e-7, std=2e-9)),
            T.row_from_results(result("exp003_c/000", 123456789.5)),
        ],
        {},
    )
    assert [r["cv"] for r in rows] == ["2.5e-07", "1.5e-07", "123456789.5"]
    assert rows[0]["fold_std"] == "1e-09"
    assert T.best_row(rows, greater_is_better=False)["exp"] == "exp002_b"
    text = T.render_markdown(rows, greater_is_better=False)
    assert "**ベスト CV: 1.5e-07**" in text and "| 2.5e-07 |" in text and "1.23457e+08" in text
    assert T._fmt(float("nan")) == "nan" and T._fmt(None) == "" and T._fmt("x") == ""
    assert T.show("") == "-" and T.show("nan") == "-" and T.show("0.5") == "0.5"


def test_ledger_written_by_an_older_version_is_still_readable(tmp_path):
    # 以前の列構成（date 列、系列の列なし、小数点以下 6 桁）と、Excel が付ける BOM
    path = tmp_path / "results.tsv"
    old_columns = ["exp", "run", "date", "metric", "cv", "comparable", "eval_gen", "eval_state", "status", "note"]
    lines = [
        "\t".join(old_columns),
        "\t".join(
            ["exp001_a", "000", "2026-11-01T00:00:00+00:00", "rmse", "0.500000", "yes", "1", "frozen", "", "基準"]
        ),
        "\t".join(["exp002_b", "000", "2026-11-02T00:00:00+00:00", "rmse", "0.400000", "yes", "2", "frozen", "", ""]),
        "\t".join(["exp003_c", "000", "", "", "", "no", "", "", "crash", "OOM"]),
    ]
    path.write_text("\ufeff" + "\n".join(lines) + "\n", encoding="utf-8")
    rows = T.read_tsv(path)
    assert [(r["exp"], r["created"][:10], r["series"]) for r in rows] == [
        ("exp001_a", "2026-11-01", "old-g1"),
        ("exp002_b", "2026-11-02", "old-g2"),  # 評価器の世代が違えば別の系列
        ("exp003_c", "", ""),
    ]
    assert all(list(r) == T.COLUMNS for r in rows) and rows[0]["note"] == "基準"
    # 結果のフォルダがもう無い古い行は、新しい実験と同じ系列には入らない
    merged = T.merge(rows, [T.row_from_results(result("exp004_d/000", 0.9))], {})
    assert T.best_row(merged, greater_is_better=False)["exp"] == "exp004_d"
    assert len(T.best_by_series(merged, greater_is_better=False)) == 3


def test_series_breakdown_shows_which_part_differs():
    rows = T.merge(
        [],
        [
            T.row_from_results(result("exp001_a/000", 0.5, fold_fp="f1", created="2027-01-01T00:00:00+00:00")),
            T.row_from_results(result("exp002_b/000", 0.4, fold_fp="f2", created="2027-01-05T00:00:00+00:00")),
            T.row_from_results(result("exp003_c/000", 0.3, fold_fp="f2", created="2027-01-06T00:00:00+00:00")),
            T.row_from_results(
                result("exp004_d/000", 0.1, fold_fp="f3", comparable=False)
            ),  # 比較対象でない行は数えない
        ],
        {},
    )
    lines = T.series_breakdown(rows)
    assert lines[0].startswith("| 系列 | 実験数 | 指標 | 評価器のコード | fold 表 | 正解 | 学習範囲 |")
    body = [[cell.strip() for cell in line.strip("|").split("|")] for line in lines[2:]]
    assert [(cells[1], cells[2], cells[3], cells[4], cells[5], cells[6]) for cells in body] == [
        ("2", "rmse", "d1", "f2", "t1", "rest"),  # いまの系列が先
        ("1", "rmse", "d1", "f1", "t1", "rest"),
    ]
    assert "（いまの系列）" in body[0][0] and "（いまの系列）" not in body[1][0]
    text = T.render_markdown(rows, greater_is_better=False)
    assert "系列が 2 個あります" in text and all(line in text for line in lines)


def test_cli_warns_about_unfinished_runs_and_keeps_them_out_of_the_best(tmp_path, monkeypatch):
    from click.testing import CliRunner

    monkeypatch.setattr(T.C, "project_root", lambda: tmp_path)
    exp_root = tmp_path / "output" / "experiments"
    write(exp_root, "exp001_a/000", result("exp001_a/000", 0.5))
    (exp_root / "exp002_b" / "000").mkdir(parents=True)
    (exp_root / "exp002_b" / "000" / T.STATUS_FILE).write_text(json.dumps({"status": "running"}))
    (tmp_path / "docs").mkdir()
    done = CliRunner().invoke(T.main, [])
    assert done.exit_code == 0, done.output
    assert "exp002_b/000 は結果がありません" in done.output and "ベスト CV: 0.5（exp001_a/000" in done.output
    rows = {r["exp"]: r for r in T.read_tsv(tmp_path / T.RESULTS_TSV)}
    assert (rows["exp002_b"]["cv"], rows["exp002_b"]["eval_state"]) == ("", T.UNFINISHED)
    # 落ちた実験として残す印は、結果が無い行にも付けられる
    marked = CliRunner().invoke(T.main, ["--mark", "exp002_b/000", "--status", "crash", "--note", "OOM"])
    assert marked.exit_code == 0, marked.output
    row = next(r for r in T.read_tsv(tmp_path / T.RESULTS_TSV) if r["exp"] == "exp002_b")
    assert (row["status"], row["note"]) == ("crash", "OOM")


# ---- 記録された CV と oof.csv の突き合わせ ----


def scan_one(tmp_path):
    (row,) = T.scan_results(tmp_path)
    return row


def test_recorded_cv_that_oof_does_not_reproduce_is_not_comparable(tmp_path, capsys):
    # 再発防止: 自作のループや別の指標の CV も、同じ名前なら「比較可能」としてベストになった
    write(tmp_path, "exp001_a/000", result("exp001_a/000", 0.5))
    write(tmp_path, "exp002_b/000", result("exp002_b/000", 0.25))
    write_oof(tmp_path / "exp002_b" / "000", 0.5)  # 記録は 0.25 だが、OOF の RMSE は 0.5
    rows = T.merge([], T.scan_results(tmp_path), {})
    assert [(r["exp"], r["cv"], r["comparable"]) for r in rows] == [
        ("exp001_a", "0.5", "yes"),
        ("exp002_b", "0.25", "no"),
    ]
    reason = rows[1]["not_comparable_reasons"]
    assert "0.25" in reason and "0.5" in reason and "oof.csv" in reason and rows[0]["not_comparable_reasons"] == ""
    assert T.best_row(rows, greater_is_better=False)["exp"] == "exp001_a"
    assert f"exp002_b/000 は比較対象外です: {reason}" in capsys.readouterr().err


def test_mean_of_fold_scores_is_not_accepted_as_the_cv(tmp_path):
    write(tmp_path, "exp001_a/000", result("exp001_a/000", 2.0))  # fold ごとの RMSE（1 と 3）の平均
    oof = tmp_path / "exp001_a" / "000" / "oof.csv"
    oof.write_text("id,fold,target,pred\na,0,0,1\nb,1,0,3\n")
    assert scan_one(tmp_path)["comparable"] == "no"
    write(tmp_path, "exp001_a/000", result("exp001_a/000", 5**0.5))  # 全行をまとめた RMSE
    oof.write_text("id,fold,target,pred\na,0,0,1\nb,1,0,3\nc,-1,0,\n")  # 検証に使わない行（-1）は採点に入らない
    assert scan_one(tmp_path)["comparable"] == "yes"


@pytest.mark.parametrize(
    "content",
    [
        None,  # oof.csv が無い
        "",
        "id,value\n1,2\n",
        "id,fold,target,pred\na,0,0,0.5\nb,1,0,\n",  # 未予測の行がある
        "id,fold,target,pred\na,0,0,x\nb,1,0,y\n",
    ],
)
def test_a_run_without_a_readable_oof_is_not_comparable(tmp_path, content):
    write(tmp_path, "exp001_a/000", result("exp001_a/000", 0.5))
    oof = tmp_path / "exp001_a" / "000" / "oof.csv"
    oof.unlink() if content is None else oof.write_text(content)
    row = scan_one(tmp_path)
    assert row["comparable"] == "no" and "oof.csv" in row["not_comparable_reasons"]
    assert T.best_row([row], greater_is_better=False) is None


@pytest.mark.parametrize("dtype", [np.float64, np.float32, np.int64])
@pytest.mark.parametrize("columns", [None, 1, 3])
def test_real_runs_reproduce_their_cv_from_oof(tmp_path, dtype, columns):
    # 正解が float32 で、値に比べて誤差が小さいときも、CSV を経た丸めで「不一致」にしない
    rng = np.random.default_rng(0)
    y = (rng.normal(1000.0, 3.0, size=(200, columns or 1))).astype(dtype)
    y = y[:, 0] if columns is None else y
    pred_y = y[:, 0] if columns == 1 else y
    pred = pred_y.astype(float) + rng.normal(scale=1e-3, size=pred_y.shape)
    folds = np.arange(200) % 4
    cv = run_cv(y, folds, lambda tr, va, k: pred[va])
    run_dir = tmp_path / "exp001_a" / "000"
    A.save_oof(run_dir, [f"{i:03d}" for i in range(200)], y, cv.oof, folds)
    A.save_results(run_dir, exp_name="exp001_a/000", cv=cv, git={}, fold_fingerprint="f", target_fp="t")
    row = scan_one(tmp_path)
    assert (row["comparable"], row["not_comparable_reasons"]) == ("yes", "")


def test_mismatch_after_the_evaluator_changed_says_so(tmp_path, monkeypatch):
    # 指標を直して再凍結したあとの古い結果は、いまの指標では確かめられない。改ざんのように見せない
    write(tmp_path, "exp001_a/000", result("exp001_a/000", 0.25, digest="old"))
    write_oof(tmp_path / "exp001_a" / "000", 0.5)
    monkeypatch.setattr(T.evaluator, "code_digest", lambda root=None: "new")
    assert "評価器のコードが今と違う" in scan_one(tmp_path)["not_comparable_reasons"]
    monkeypatch.setattr(T.evaluator, "code_digest", lambda root=None: "old")
    assert "評価器のコードが今と違う" not in scan_one(tmp_path)["not_comparable_reasons"]


def test_reasons_recorded_by_the_run_reach_the_ledger(tmp_path):
    record = result("exp001_a/000", 0.5, comparable=False) | {
        "not_comparable_reasons": ["debug 実行", "一部の fold だけ"]
    }
    write(tmp_path, "exp001_a/000", record)
    assert scan_one(tmp_path)["not_comparable_reasons"] == "debug 実行、一部の fold だけ"


# ---- 学習し直した run の判定 ----


def scanned(cv):
    return [T.row_from_results(result("exp001_a/000", cv))]


def test_verdict_is_cleared_when_the_cv_it_was_given_for_changes():
    # 再発防止: keep を付けた run を悪い設定で学習し直しても、新しい CV に keep が付いたままだった
    judged = [scanned(0.5)[0] | {"status": "keep", "note": "score-check passed"}]
    same = T.merge(judged, scanned(0.5), {})
    assert (same[0]["status"], same[0]["note"]) == ("keep", "score-check passed")
    notes: list[str] = []
    row = T.merge(same, scanned(0.9), {}, notes)[0]
    assert (row["cv"], row["status"], row["note"]) == ("0.9", "", "score-check passed")  # メモは人の文章なので残す
    assert len(notes) == 1 and all(text in notes[0] for text in ("exp001_a/000", "keep", "score-check passed", "0.5"))


@pytest.mark.parametrize(("new_cv", "status"), [(0.9, ""), (0.5, "keep")])
def test_verdict_does_not_pass_through_a_crashed_rerun(new_cv, status):
    judged = [scanned(0.5)[0] | {"status": "keep", "note": "基準"}]
    crashed = T.merge(judged, [T.unfinished_row("exp001_a", "000", {})], {})
    assert (crashed[0]["cv"], crashed[0]["status"]) == ("", "keep")
    notes: list[str] = []
    row = T.merge(crashed, scanned(new_cv), {}, notes)[0]
    assert (row["status"], row["note"], len(notes)) == (status, "基準", 0 if status else 1)


def test_verdict_on_a_run_without_a_number_survives_rescans():
    judged = [scanned(float("nan"))[0] | {"status": "discard", "note": "発散"}]
    assert T.merge(judged, scanned(float("nan")), {})[0]["status"] == "discard"


def test_marking_a_rerun_again_binds_the_verdict_to_the_new_cv(tmp_path, monkeypatch):
    monkeypatch.setattr(T.C, "project_root", lambda: tmp_path)
    (tmp_path / "docs").mkdir()
    exp_root = tmp_path / "output" / "experiments"
    call = CliRunner().invoke

    def status():
        return T.read_tsv(tmp_path / T.RESULTS_TSV)[0]["status"]

    write(exp_root, "exp001_a/000", result("exp001_a/000", 0.5))
    call(T.main, ["--mark", "exp001_a/000", "--status", "keep", "--note", "基準"])
    write(exp_root, "exp001_a/000", result("exp001_a/000", 0.9))
    done = call(T.main, [])
    assert status() == "" and "判定" in done.output and "基準" in done.output
    call(T.main, ["--mark", "exp001_a/000", "--status", "discard"])
    call(T.main, [])
    assert status() == "discard"
