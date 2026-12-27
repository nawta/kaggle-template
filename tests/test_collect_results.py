import json

from tools import collect_results as T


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


def test_row_is_built_from_results_json():
    row = T.row_from_results(result("exp001_a/000", 0.5))
    assert (row["exp"], row["run"], row["cv"], row["folds"], row["comparable"]) == (
        "exp001_a",
        "000",
        "0.500000",
        "2/2",
        "yes",
    )
    assert (row["commit"], row["dirty"], row["eval_gen"], row["eval_state"]) == ("abcdef1", "*", "1", "frozen")
    assert (row["rows"], row["created"][:10]) == ("100/100", "2027-01-10")
    assert len(row["series"]) == 6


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
        | {"status": "discard", "note": "CV 悪化", "lb_public": "0.600000", "gap": ""},
        {col: "" for col in T.COLUMNS}
        | {"exp": "exp009_z", "run": "000", "status": "crash", "note": "OOM", "comparable": "no"},
    ]
    rows = T.merge(existing, [T.row_from_results(result("exp001_a/000", 0.5))], {})
    a = next(r for r in rows if r["exp"] == "exp001_a")
    assert (a["cv"], a["status"], a["note"], a["lb_public"]) == ("0.500000", "discard", "CV 悪化", "0.600000")
    assert a["gap"] == "0.100000"  # Gap は LB − CV
    assert any(r["exp"] == "exp009_z" and r["status"] == "crash" for r in rows)


def test_leaderboard_score_of_an_older_model_is_dropped_when_the_cv_changes():
    # 同じ run を学習し直して CV が変わったら、以前のモデルの LB と新しい CV を並べない
    existing = [T.row_from_results(result("exp001_a/000", 0.5)) | {"lb_public": "0.600000", "note": "手入力"}]
    notes: list[str] = []
    row = T.merge(existing, [T.row_from_results(result("exp001_a/000", 0.45))], {}, notes)[0]
    assert (row["cv"], row["lb_public"], row["gap"], row["note"]) == ("0.450000", "", "", "手入力")
    assert len(notes) == 1 and "exp001_a/000" in notes[0] and "0.600000" in notes[0]


def test_lb_from_the_submission_ledger_fills_lb_and_gap():
    ledger = [
        {"exp": "exp001_a", "run": "000", "public_lb": "0.7", "cv": "0.5", "submitted_at": "2027-01-10T00:00:00"},
        {"exp": "exp001_a", "run": "000", "public_lb": "0.65", "cv": "0.5", "submitted_at": "2027-01-11T00:00:00"},
        {"exp": "exp002_b", "run": "000", "public_lb": "", "cv": "0.4", "submitted_at": "2027-01-11T00:00:00"},
    ]
    lb = T.latest_lb(ledger)
    assert lb == {("exp001_a", "000"): ("0.65", "0.5")}
    row = T.merge([], [T.row_from_results(result("exp001_a/000", 0.5))], lb)[0]
    assert (row["lb_public"], row["gap"]) == ("0.650000", "0.150000")


def test_ledger_score_is_only_used_for_the_model_that_was_submitted():
    scanned = [T.row_from_results(result("exp001_a/000", 0.45))]  # 提出後に学習し直して CV が変わった
    stale = {("exp001_a", "000"): ("0.65", "0.5")}
    assert T.merge([], scanned, stale)[0]["lb_public"] == ""
    unknown_cv = {("exp001_a", "000"): ("0.65", "")}  # CV を記録していない提出（手で作ったファイルなど）は載せる
    assert T.merge([], scanned, unknown_cv)[0]["lb_public"] == "0.650000"


def test_crash_mark_is_cleared_only_when_a_run_that_had_no_result_now_has_one():
    placeholder = {col: "" for col in T.COLUMNS} | {"exp": "exp001_a", "run": "000", "status": "crash", "note": "OOM"}
    fixed = T.merge([placeholder], [T.row_from_results(result("exp001_a/000", 0.5))], {})[0]
    assert (fixed["status"], fixed["note"], fixed["cv"]) == ("", "OOM", "0.500000")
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
    assert "系列が 2 個あります" in text and "**ベスト CV: 0.800000**" in text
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
    assert "**0.500000**" in lines[0] and "a/b" in lines[0]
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
    assert (row["status"], row["note"], row["lb_public"], row["gap"]) == ("keep", "基準", "0.620000", "0.120000")

    again = runner.invoke(T.main, [])  # 再集計しても、人が書いた列と手入力の LB は残る
    assert again.exit_code == 0
    row = T.read_tsv(tmp_path / T.RESULTS_TSV)[0]
    assert (row["status"], row["lb_public"], row["gap"]) == ("keep", "0.620000", "0.120000")

    crashed = runner.invoke(T.main, ["--mark", "exp002_b/000", "--status", "crash", "--note", "OOM"])
    assert crashed.exit_code == 0
    assert [(r["exp"], r["status"]) for r in T.read_tsv(tmp_path / T.RESULTS_TSV)] == [
        ("exp001_a", "keep"),
        ("exp002_b", "crash"),
    ]
    missing = runner.invoke(T.main, ["--mark", "exp003_c/000", "--status", "keep"])
    assert missing.exit_code == 2 and "results.json がありません" in missing.output
    assert "ベスト CV: 0.500000" in (tmp_path / T.EXPERIMENTS_MD).read_text()
