import json

from tools import collect_results as T


def result(exp_name, score, *, comparable=True, gen=1, state="frozen", std=0.01):
    return {
        "exp_name": exp_name,
        "created_at": "2027-01-10T00:00:00+00:00",
        "metric": {"name": "rmse", "greater_is_better": False},
        "cv": {"score": score, "fold_std": std, "used_folds": [0, 1] if comparable else [0], "all_folds": [0, 1]},
        "comparable": comparable,
        "seed": 0,
        "git": {"commit": "abcdef1234", "dirty": True},
        "evaluator": {"status": state, "generation": gen},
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
    rows = T.merge(existing, [T.row_from_results(result("exp001_a/000", 0.45))], {})
    a = next(r for r in rows if r["exp"] == "exp001_a")
    assert (a["cv"], a["status"], a["note"], a["lb_public"]) == ("0.450000", "discard", "CV 悪化", "0.600000")
    assert a["gap"] == "0.150000"
    assert any(r["exp"] == "exp009_z" and r["status"] == "crash" for r in rows)


def test_lb_from_the_submission_ledger_fills_lb_and_gap():
    ledger = [
        {"exp": "exp001_a", "run": "000", "public_lb": "0.7", "submitted_at": "2027-01-10T00:00:00"},
        {"exp": "exp001_a", "run": "000", "public_lb": "0.65", "submitted_at": "2027-01-11T00:00:00"},
        {"exp": "exp002_b", "run": "000", "public_lb": "", "submitted_at": "2027-01-11T00:00:00"},
    ]
    lb = T.latest_lb(ledger)
    assert lb == {("exp001_a", "000"): "0.65"}
    row = T.merge([], [T.row_from_results(result("exp001_a/000", 0.5))], lb)[0]
    assert (row["lb_public"], row["gap"]) == ("0.650000", "0.150000")


def test_best_ignores_partial_discarded_crashed_and_old_generation_runs():
    rows = T.merge(
        [],
        [
            T.row_from_results(result("exp001_a/000", 0.50)),
            T.row_from_results(result("exp002_b/000", 0.10, comparable=False)),  # 一部 fold
            T.row_from_results(result("exp003_c/000", 0.20, gen=0, state="unfrozen")),  # 古い世代
            T.row_from_results(result("exp004_d/000", 0.30)),
            T.row_from_results(result("exp005_e/000", 0.05)),
        ],
        {},
    )
    next(r for r in rows if r["exp"] == "exp005_e")["status"] = "discard"
    assert T.best_row(rows, greater_is_better=False)["exp"] == "exp004_d"
    assert T.best_row(rows, greater_is_better=True)["exp"] == "exp001_a"
    assert T.best_row([], greater_is_better=False) is None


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
    assert [line.split("|")[1].strip() for line in lines] == ["exp003_c", "exp001_a", "exp002_b"]
    assert "**0.400000**" in lines[0] and "⚠変更あり" in lines[0]
    assert "（比較不可）" in lines[2]
    assert "a/b" in lines[1]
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
