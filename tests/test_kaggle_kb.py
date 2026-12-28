"""Behavior tests for tools/kaggle_kb.py, driven through its CLI entry point.

Design doc: docs/kaggle_kb.md
"""

import copy
import hashlib
import importlib.util
import json
import os
import re
import shlex
import shutil
import signal
import sqlite3
import subprocess
import sys
import time
import tracemalloc
from collections import Counter
from contextlib import closing
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
REAL_ROOT = REPO / "survey" / "kaggle_kb"

_spec = importlib.util.spec_from_file_location("kaggle_kb", REPO / "tools" / "kaggle_kb.py")
kaggle_kb = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = kaggle_kb
_spec.loader.exec_module(kaggle_kb)


def competition(slug="bird-audio-2024"):
    writeup = f"https://www.kaggle.com/competitions/{slug}/writeups/first"
    return {
        "schema_version": 1,
        "slug": slug,
        "title": "Bird Audio 2024",
        "url": f"https://www.kaggle.com/competitions/{slug}",
        "year": 2024,
        "kind": "research",
        "domains": ["audio"],
        "task_types": ["multilabel_classification"],
        "traits": ["train_test_shift", "unlabeled_data_available"],
        "metric": "macro ROC-AUC",
        "n_teams": 974,
        "summary": "Identify bird species in soundscape recordings that differ from the clean training clips.",
        "baseline": "Public notebooks trained an EfficientNet on mel spectrograms of the labeled clips only.",
        "what_separated_top": "Winners adapted to the soundscape domain; the field trained on clean clips only.",
        "sources": [
            {
                "url": f"https://www.kaggle.com/competitions/{slug}/leaderboard",
                "kind": "leaderboard",
                "access": "fetched",
            }
        ],
        "solutions": [
            {
                "id": f"{slug}/r1",
                "rank": 1,
                "team": "Team A",
                "medal": "gold",
                "sources": [{"url": writeup, "kind": "kaggle_writeup", "access": "fetched"}],
                "summary": "EfficientNet ensemble trained on clean clips plus several rounds of soundscape relabels.",
                "key_points": ["Several rounds of relabeling the unlabeled soundscapes"],
                "what_didnt_work": ["Larger backbones"],
                "stack": ["efficientnet", "mel-spectrogram"],
            }
        ],
        "insights": [
            {
                "id": f"{slug}/i1",
                "title": "Pseudo-labeling the unlabeled soundscapes closes the domain gap",
                "category": "pseudo_labeling",
                "gap_type": "novel_idea",
                "winners_did": "Rank 1 trained on pseudo labels generated for the unlabeled soundscapes.",
                "field_did": "Lower-ranked teams trained only on the clean labeled clips.",
                "contrast_basis": "lower_rank_writeup",
                "why_it_mattered": "Test audio comes from soundscapes, so clean-clip training leaves a gap.",
                "impact": "+0.02 private LB",
                "transfer": "Use when unlabeled data from the test domain is available.",
                "ranks": [1],
                "evidence": [{"url": writeup, "note": "Section 'Main steps to success'"}],
                "evidence_level": "primary",
                "confidence": "high",
                "tags": ["noisy student", "domain adaptation"],
            }
        ],
        "survey": {"date": "2026-12-27", "model": "fable", "sources_fetched": 2, "limitations": "none"},
    }


def tabular_competition():
    rec = competition("credit-tabular-2018")
    rec.update(
        title="Credit Tabular 2018",
        year=2018,
        kind="featured",
        domains=["tabular", "finance"],
        task_types=["binary_classification"],
        traits=["anonymized_features"],
        metric="ROC-AUC",
        what_separated_top="Winners built neighbor target-mean features; the field stopped at aggregates.",
    )
    insight = rec["insights"][0]
    insight.update(
        title="Target mean of nearest neighbors as a feature",
        category="feature_engineering",
        gap_type="better_execution",
        winners_did="Rank 1 added the mean target of the 500 nearest neighbors in a small feature space.",
        field_did="Public kernels stopped at groupby aggregates of the raw tables.",
        contrast_basis="public_baseline",
        why_it_mattered="It encodes local default rates that tree splits approximate poorly.",
        transfer="Try when a few strong features define a meaningful neighborhood.",
        tags=["knn", "target encoding"],
    )
    recalled = copy.deepcopy(insight)
    recalled.update(
        id="credit-tabular-2018/i2",
        title="Blend of gradient boosting and neural networks",
        category="ensembling_stacking",
        evidence_level="memory",
        confidence="low",
        tags=["blend"],
    )
    rec["insights"].append(recalled)
    return rec


def write_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2) + "\n")


@pytest.fixture
def root(tmp_path):
    shutil.copy(REAL_ROOT / "taxonomy.json", tmp_path / "taxonomy.json")
    for sub in ("competitions", "patterns", "verification", "queue"):
        (tmp_path / sub).mkdir()
    return tmp_path


@pytest.fixture
def kb(root, capsys):
    """Run the CLI against the temp root. Returns (exit_code, stdout)."""

    def run(*args):
        code = kaggle_kb.main(["--root", str(root), *args])
        return code, capsys.readouterr().out

    return run


@pytest.fixture
def two_competitions(root):
    for rec in (competition(), tabular_competition()):
        write_json(root / "competitions" / f"{rec['slug']}.json", rec)


def test_valid_record_passes_validation(root, kb):
    write_json(root / "competitions" / "bird-audio-2024.json", competition())
    code, out = kb("validate")
    assert code == 0, out


def _set(path_keys, value):
    def edit(rec):
        target = rec
        for key in path_keys[:-1]:
            target = target[key]
        target[path_keys[-1]] = value

    return edit


def _rename_key(rec):
    insight = rec["insights"][0]
    insight["winner_did"] = insight.pop("winners_did")


def _duplicate_insight(rec):
    rec["insights"].append(copy.deepcopy(rec["insights"][0]))


def _add_solution(rec, rank, **source):
    slug = rec["slug"]
    page = {"url": f"https://www.kaggle.com/competitions/{slug}/writeups/rank-{rank}", "kind": "kaggle_writeup"}
    solution = copy.deepcopy(rec["solutions"][0])
    solution.update(id=f"{slug}/r{rank}", rank=rank, team=f"Team {rank}", medal="unknown")
    solution["sources"] = [{**page, "access": "search_summary", **source}]
    rec["solutions"].append(solution)
    rec["survey"]["sources_fetched"] += solution["sources"][0]["access"] == "fetched"
    return solution


def _credit_another_rank(rec):
    _add_solution(rec, 2)
    rec["insights"][0].update(ranks=[2], evidence_level="secondary")


def _cite_another_team(rec):
    page = _add_solution(rec, 2, access="fetched")["sources"][0]["url"]
    rec["insights"][0].update(evidence=[{"url": page}], evidence_level="secondary")


def _only_search_summaries(rec):
    for solution in rec["solutions"]:
        for source in solution["sources"]:
            source["access"] = "search_summary"


@pytest.mark.parametrize(
    "edit, named_in_error",
    [
        (_set(["insights", 0, "category"], "magic"), "insights[0].category"),
        (_rename_key, "winner_did"),
        (_set(["insights", 0, "field_did"], ""), "insights[0].field_did"),
        (_set(["insights", 0, "evidence", 0, "url"], "https://example.com/unlisted"), "insights[0].evidence[0].url"),
        (_only_search_summaries, "insights[0].evidence_level"),
        (_set(["slug"], "another-slug"), "slug"),
        (_duplicate_insight, "bird-audio-2024/i1"),
        (_set(["year"], "2024"), "year"),
        (_set(["solutions", 0, "id"], "other-comp/r1"), "solutions[0].id"),
    ],
)
def test_invalid_record_fails_validation_and_names_the_field(root, kb, edit, named_in_error):
    rec = competition()
    edit(rec)
    write_json(root / "competitions" / "bird-audio-2024.json", rec)
    code, out = kb("validate")
    assert code == 1
    assert named_in_error in out


def test_validate_with_a_path_reports_only_that_file(root, kb, two_competitions):
    broken = competition("broken-comp")
    broken["insights"][0]["category"] = "magic"
    write_json(root / "competitions" / "broken-comp.json", broken)
    good = root / "competitions" / "bird-audio-2024.json"
    assert kb("validate", str(good))[0] == 0
    assert kb("validate", str(root / "competitions" / "broken-comp.json"))[0] == 1
    assert kb("validate")[0] == 1


def test_validate_rejects_a_path_the_knowledge_base_does_not_load(root, kb, two_competitions, tmp_path_factory):
    outside = tmp_path_factory.mktemp("elsewhere") / "bird-audio-2024.json"
    write_json(outside, competition())
    code, out = kb("validate", str(outside))
    assert code == 1
    assert str(outside) in out


def test_a_root_without_taxonomy_is_reported_without_a_traceback(tmp_path, capsys):
    assert kaggle_kb.main(["--root", str(tmp_path), "stats"]) == 2
    assert "taxonomy.json" in capsys.readouterr().err


def test_malformed_json_fails_validation(root, kb):
    (root / "competitions" / "bird-audio-2024.json").write_text('{"slug": ')
    code, out = kb("validate")
    assert code == 1
    assert "bird-audio-2024.json" in out


def test_search_ranks_the_matching_insight_first_across_word_forms(kb, two_competitions):
    code, out = kb("search", "pseudo labels", "--json")
    assert code == 0
    hits = json.loads(out)
    assert hits[0]["id"] == "bird-audio-2024/i1"


def test_search_filters_by_facet(kb, two_competitions):
    def ids(*args):
        return [hit["id"] for hit in json.loads(kb("search", *args, "--json")[1])]

    assert ids("pseudo labels", "--domain", "tabular") == []
    assert ids("--domain", "finance", "--category", "feature_engineering") == ["credit-tabular-2018/i1"]
    assert "credit-tabular-2018/i2" in ids("blend")
    assert ids("blend", "--min-evidence", "primary") == []
    assert ids("--gap", "novel_idea") == ["bird-audio-2024/i1"]
    assert ids("--trait", "anonymized_features", "--year-from", "2019") == []


def test_search_rejects_an_unknown_facet_value(kb, two_competitions):
    with pytest.raises(SystemExit) as excinfo:
        kb("search", "x", "--domain", "tabluar")
    assert excinfo.value.code == 2


@pytest.mark.parametrize(
    "args",
    [
        ("--scope", "solutions", "--verified"),
        ("--scope", "solutions", "--min-evidence", "primary"),
        ("--scope", "solutions", "--category", "pseudo_labeling"),
        ("--scope", "patterns", "--task", "regression"),
        ("--scope", "patterns", "--trait", "small_data"),
        ("--scope", "patterns", "--slug", "bird-audio-2024"),
    ],
)
def test_search_rejects_a_filter_the_scope_cannot_apply(kb, two_competitions, args):
    with pytest.raises(SystemExit) as excinfo:
        kb("search", "x", *args)
    assert excinfo.value.code == 2


def test_search_matches_british_spelling_plurals_and_doubled_consonants(root, kb):
    rec = competition()
    rec["insights"][0]["tags"] = ["cropping strategy"]
    write_json(root / "competitions" / "bird-audio-2024.json", rec)

    def ids(query):
        return [hit["id"] for hit in json.loads(kb("search", query, "--json")[1])]

    assert ids("pseudo labelling") == ["bird-audio-2024/i1"]
    assert ids("crop strategies") == ["bird-audio-2024/i1"]


def test_search_text_output_shows_both_sides_of_the_gap(kb, two_competitions):
    _, out = kb("search", "neighbors target mean")
    assert "credit-tabular-2018/i1" in out
    assert "Rank 1 added the mean target of the 500 nearest neighbors" in out
    assert "Public kernels stopped at groupby aggregates" in out


def test_search_solutions_scope_finds_by_stack(kb, two_competitions):
    hits = json.loads(kb("search", "efficientnet", "--scope", "solutions", "--domain", "audio", "--json")[1])
    assert [hit["id"] for hit in hits] == ["bird-audio-2024/r1"]


def test_verified_filter_keeps_only_insights_a_verifier_supported(root, kb, two_competitions):
    def ids():
        return [hit["id"] for hit in json.loads(kb("search", "--verified", "--json")[1])]

    assert ids() == []
    write_json(
        root / "verification" / "bird-audio-2024.json",
        {
            "slug": "bird-audio-2024",
            "date": "2026-12-27",
            "model": "opus",
            "checks": [
                {
                    "insight_id": "bird-audio-2024/i1",
                    "verdict": "supported",
                    "url": "https://www.kaggle.com/competitions/bird-audio-2024/writeups/first",
                    "note": "The write-up lists pseudo labels as a main step.",
                }
            ],
        },
    )
    assert kb("seal", str(root / "verification" / "bird-audio-2024.json"))[0] == 0
    assert kb("validate")[0] == 0
    assert ids() == ["bird-audio-2024/i1"]


def test_verification_of_an_unknown_insight_fails_validation(root, kb, two_competitions):
    write_json(
        root / "verification" / "bird-audio-2024.json",
        {
            "slug": "bird-audio-2024",
            "date": "2026-12-27",
            "model": "opus",
            "checks": [{"insight_id": "bird-audio-2024/i9", "verdict": "supported", "note": "n/a"}],
        },
    )
    code, out = kb("validate")
    assert code == 1
    assert "bird-audio-2024/i9" in out


def test_similar_ranks_competitions_by_shared_facets(kb, two_competitions):
    _, out = kb(
        "similar", "--domain", "audio", "--task", "multilabel_classification", "--trait", "train_test_shift", "--json"
    )
    ranked = [row["slug"] for row in json.loads(out)]
    assert ranked[0] == "bird-audio-2024"
    _, out = kb("similar", "--domain", "tabular", "--metric", "ROC-AUC", "--json")
    assert [row["slug"] for row in json.loads(out)][0] == "credit-tabular-2018"


def pattern():
    return {
        "id": "adapt-to-test-domain-with-pseudo-labels",
        "title": "Adapt to the test domain with pseudo labels",
        "statement": "When unlabeled test-domain data exists, top teams train on it with pseudo labels.",
        "applies_when": "Train and test come from different recording conditions.",
        "how_to_apply": ["Train a teacher on labeled data", "Label the unlabeled set and retrain"],
        "anti_pattern": "Training only on the labeled source domain and tuning to the public leaderboard.",
        "domains": ["audio"],
        "categories": ["pseudo_labeling"],
        "supporting_insights": ["bird-audio-2024/i1"],
        "evidence": [{"url": "https://example.com/playbook", "note": "Section 2 states the rule."}],
        "tags": ["domain shift"],
    }


def test_patterns_are_searchable_and_report_their_support(root, kb, two_competitions):
    write_json(root / "patterns" / "adapt-to-test-domain-with-pseudo-labels.json", pattern())
    assert kb("validate")[0] == 0
    hits = json.loads(kb("search", "test domain", "--scope", "patterns", "--json")[1])
    assert hits[0]["id"] == "adapt-to-test-domain-with-pseudo-labels"
    assert hits[0]["n_supporting_competitions"] == 1
    assert json.loads(kb("search", "--scope", "patterns", "--domain", "tabular", "--json")[1]) == []


def test_the_text_of_a_pattern_names_each_of_its_categories(root, kb, two_competitions):
    leaky = {**pattern(), "categories": ["postprocessing", "leak_exploitation"]}
    write_json(root / "patterns" / f"{leaky['id']}.json", leaky)
    search = ("search", "test domain", "--scope", "patterns")
    for args in (("show", leaky["id"]), search, (*search, "--brief")):
        code, out = kb(*args)
        assert code == 0
        assert "postprocessing, leak_exploitation" in out.splitlines()[0]


def test_pattern_citing_a_missing_insight_fails_validation(root, kb, two_competitions):
    bad = pattern()
    bad["supporting_insights"] = ["bird-audio-2024/i7"]
    write_json(root / "patterns" / f"{bad['id']}.json", bad)
    code, out = kb("validate")
    assert code == 1
    assert "bird-audio-2024/i7" in out


def test_pattern_without_any_support_fails_validation(root, kb, two_competitions):
    bad = pattern()
    bad.update(supporting_insights=[], evidence=[])
    write_json(root / "patterns" / f"{bad['id']}.json", bad)
    assert kb("validate")[0] == 1


def index_row(number, slug, **over):
    row = {
        "number": number,
        "slug": slug,
        "title": slug,
        "desc": "",
        "year": 2024,
        "kind": "Featured",
        "teams": 1000,
        "metric": "AUC",
        "prize": "$50,000",
        "solution_ranks": ["1", "2", "3", "40"],
        "yml_offset": 0,
    }
    row.update(over)
    return row


def test_queue_lists_unsurveyed_competitions_richest_first(root, kb, two_competitions):
    rows = [
        index_row(1, "bird-audio-2024"),
        index_row(2, "no-writeups", solution_ranks=[]),
        index_row(3, "many-writeups", solution_ranks=["1", "2", "3", "5", "30", "80"], teams=3000),
        index_row(4, "playground-ep", kind="Playground", solution_ranks=["1"], teams=3000),
    ]
    (root / "queue" / "index.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    queued = [row["slug"] for row in json.loads(kb("queue", "--json")[1])]
    assert queued == ["many-writeups", "playground-ep", "no-writeups"]
    assert [row["slug"] for row in json.loads(kb("queue", "--limit", "1", "--json")[1])] == ["many-writeups"]


def test_queue_per_year_caps_each_year_so_a_wave_spans_eras(root, kb):
    rows = [
        index_row(1, "new-rich", year=2025, solution_ranks=["1", "2", "3", "30"]),
        index_row(2, "new-poor", year=2025, solution_ranks=["1"]),
        index_row(3, "old-rich", year=2019, solution_ranks=["1", "2", "3", "30"]),
        index_row(4, "old-poor", year=2019, solution_ranks=["2"]),
    ]
    (root / "queue" / "index.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    queued = [row["slug"] for row in json.loads(kb("queue", "--per-year", "1", "--json")[1])]
    assert queued == ["new-rich", "old-rich"]


def test_queue_leaves_out_blocked_and_excluded_competitions(root, kb):
    rows = [index_row(1, "comp-a"), index_row(2, "comp-b"), index_row(3, "comp-c")]
    (root / "queue" / "index.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    blocked = {"slug": "comp-b", "date": "2026-12-28", "reason": "No write-up could be read."}
    (root / "queue" / "blocked.jsonl").write_text(json.dumps(blocked) + "\n")

    def queued(*args):
        return sorted(row["slug"] for row in json.loads(kb("queue", *args, "--json")[1]))

    assert kb("validate")[0] == 0
    assert queued() == ["comp-a", "comp-c"]
    assert queued("--exclude", "comp-a") == ["comp-c"]
    (root / "queue" / "blocked.jsonl").write_text(json.dumps({"slug": "comp-b"}) + "\n")
    assert kb("validate")[0] == 1


def test_index_file_is_generated_and_checked(root, kb, two_competitions):
    assert kb("index", "--check")[0] == 1
    assert kb("index")[0] == 0
    text = (root / "INDEX.md").read_text()
    assert "bird-audio-2024" in text and "credit-tabular-2018" in text
    assert kb("index", "--check")[0] == 0
    rec = competition()
    rec["title"] = "Bird Audio 2024 renamed"
    write_json(root / "competitions" / "bird-audio-2024.json", rec)
    assert kb("index", "--check")[0] == 1


def test_index_can_list_the_valid_files_it_was_built_from(root, kb, two_competitions):
    broken = competition("broken-comp")
    broken["insights"][0]["category"] = "magic"
    write_json(root / "competitions" / "broken-comp.json", broken)
    write_json(root / "patterns" / "adapt-to-test-domain-with-pseudo-labels.json", pattern())
    code, out = kb("index", "--list-files")
    assert code == 0
    listed = {Path(line).name for line in out.splitlines()}
    assert listed == {
        "INDEX.md",
        "bird-audio-2024.json",
        "credit-tabular-2018.json",
        "adapt-to-test-domain-with-pseudo-labels.json",
    }


def test_show_prints_a_competition_or_one_insight(kb, two_competitions):
    _, out = kb("show", "bird-audio-2024")
    assert "Pseudo-labeling the unlabeled soundscapes closes the domain gap" in out
    assert "Team A" in out
    _, out = kb("show", "credit-tabular-2018/i2")
    assert "Blend of gradient boosting and neural networks" in out
    assert "Target mean of nearest neighbors" not in out
    assert kb("show", "no-such-comp")[0] == 1


def test_stats_counts_records(kb, two_competitions):
    stats = json.loads(kb("stats", "--json")[1])
    assert stats["competitions"] == 2
    assert stats["insights"] == 3
    assert stats["by_domain"]["audio"] == 1
    assert stats["by_evidence_level"] == {"primary": 2, "memory": 1}


def test_search_skips_invalid_records_instead_of_failing(root, kb, two_competitions):
    broken = competition("broken-comp")
    del broken["insights"][0]["field_did"]
    write_json(root / "competitions" / "broken-comp.json", broken)
    code, out = kb("search", "pseudo labels", "--json")
    assert code == 0
    assert [hit["id"] for hit in json.loads(out)] == ["bird-audio-2024/i1"]


def check(verdict="supported", insight_id="bird-audio-2024/i1"):
    return {
        "insight_id": insight_id,
        "verdict": verdict,
        "url": "https://www.kaggle.com/competitions/bird-audio-2024/writeups/first",
        "note": "The page gives +0.02 for the first round.",
    }


@pytest.fixture
def write_checks(root):
    """Write an unsealed verification file, as a verifier does, and return its path."""

    def write(*checks):
        path = root / "verification" / "bird-audio-2024.json"
        write_json(
            path,
            {"slug": "bird-audio-2024", "date": "2026-12-28", "model": "opus", "checks": list(checks or [check()])},
        )
        return path

    return write


def edit_record(root, edit, slug="bird-audio-2024"):
    path = root / "competitions" / f"{slug}.json"
    rec = json.loads(path.read_text())
    edit(rec)
    write_json(path, rec)


def verified_ids(kb):
    return [hit["id"] for hit in json.loads(kb("search", "--verified", "--json")[1])]


@pytest.mark.parametrize(
    "edit",
    [
        _set(["insights", 0, "impact"], "+0.20 private LB"),
        _credit_another_rank,
        _cite_another_team,
        _set(["insights", 0, "winners_did"], "Rank 1 trained on pseudo labels from a much larger teacher ensemble."),
        _set(["insights", 0, "evidence", 0, "note"], "Another section"),
        _set(["solutions", 0, "team"], "Team B"),
    ],
)
def test_editing_an_insight_after_verification_makes_its_verdict_stale(root, kb, two_competitions, write_checks, edit):
    assert kb("seal", str(write_checks()))[0] == 0
    kb("index")
    assert verified_ids(kb) == ["bird-audio-2024/i1"]
    assert "1/1" in (root / "INDEX.md").read_text()

    edit_record(root, edit)

    assert verified_ids(kb) == []
    assert "stale" in kb("show", "bird-audio-2024/i1")[1]
    assert json.loads(kb("stats", "--json")[1])["verification"]["by_verdict"] == {"stale": 1}
    code, out = kb("validate")
    assert code == 0
    assert "stale" in out and "bird-audio-2024/i1" in out
    kb("index")
    assert "0/1 (1 stale)" in (root / "INDEX.md").read_text()


def test_reformatting_a_record_keeps_its_verdict(root, kb, two_competitions, write_checks):
    assert kb("seal", str(write_checks()))[0] == 0
    path = root / "competitions" / "bird-audio-2024.json"
    path.write_text(json.dumps(json.loads(path.read_text()), sort_keys=True))
    assert verified_ids(kb) == ["bird-audio-2024/i1"]


def test_an_unsealed_verification_file_fails_validation_and_names_the_command(kb, two_competitions, write_checks):
    write_checks()
    code, out = kb("validate")
    assert code == 1
    assert "content_hash" in out and "kaggle_kb.py seal" in out
    assert verified_ids(kb) == []


def test_seal_adds_only_the_hash_and_can_be_repeated(kb, two_competitions, write_checks):
    path = write_checks()
    before = json.loads(path.read_text())
    assert kb("seal", str(path))[0] == 0
    sealed = path.read_text()
    after = json.loads(sealed)
    assert after["checks"][0].pop("content_hash")
    assert after == before
    assert kb("seal", str(path))[0] == 0
    assert path.read_text() == sealed


def test_seal_refuses_to_renew_a_stale_verdict(root, kb, two_competitions, write_checks):
    path = write_checks()
    kb("seal", str(path))
    edit_record(root, _set(["insights", 0, "impact"], "+0.20 private LB"))
    sealed = path.read_text()
    code, out = kb("seal", str(path))
    assert code == 1
    assert "bird-audio-2024/i1" in out
    assert path.read_text() == sealed
    assert verified_ids(kb) == []

    assert kb("seal", str(write_checks()))[0] == 0
    assert verified_ids(kb) == ["bird-audio-2024/i1"]


def test_seal_reports_a_file_it_cannot_seal_and_leaves_it_alone(root, kb, two_competitions, write_checks):
    path = write_checks(check(), check(insight_id="bird-audio-2024/i9"))
    unsealed = path.read_text()
    code, out = kb("seal", str(path))
    assert code == 1
    assert "bird-audio-2024/i9" in out
    assert path.read_text() == unsealed

    code, out = kb("seal", str(root / "competitions" / "bird-audio-2024.json"))
    assert code == 1
    assert "bird-audio-2024.json" in out


@pytest.mark.parametrize("verdicts", [("unsupported", "supported"), ("supported", "supported")])
def test_two_checks_of_one_insight_fail_validation(kb, two_competitions, write_checks, verdicts):
    path = write_checks(*(check(verdict) for verdict in verdicts))
    code, out = kb("seal", str(path))
    assert code == 1
    assert "duplicate" in out and "bird-audio-2024/i1" in out
    assert kb("validate")[0] == 1


@pytest.mark.parametrize(
    "args",
    [
        ("search", "疑似ラベル"),
        ("search", ""),
        ("search", "過学習", "--domain", "audio"),
        ("similar", "--metric", "正解率"),
    ],
)
def test_a_query_without_a_searchable_word_is_an_error(root, capsys, two_competitions, args):
    with pytest.raises(SystemExit) as excinfo:
        kaggle_kb.main(["--root", str(root), *args])
    assert excinfo.value.code == 2
    assert "English" in capsys.readouterr().err


def test_a_query_that_mixes_japanese_and_english_searches_the_english_words(kb, two_competitions):
    hits = json.loads(kb("search", "pseudo label で疑似ラベル", "--json")[1])
    assert [hit["id"] for hit in hits] == ["bird-audio-2024/i1"]


def test_primary_needs_a_fetched_source_of_a_team_and_not_only_the_leaderboard(root, kb, two_competitions):
    leaderboard = "https://www.kaggle.com/competitions/bird-audio-2024/leaderboard"
    edit_record(root, _set(["insights", 0, "evidence"], [{"url": leaderboard, "note": "Rank 1 row"}]))
    code, out = kb("validate")
    assert code == 1
    assert "insights[0].evidence_level" in out

    edit_record(root, _set(["insights", 0, "evidence_level"], "secondary"))
    assert kb("validate")[0] == 0


WORD_FAMILIES = [
    ("embeddings", "embedding", "embedded", "embed"),
    ("distill", "distilled", "distilling"),
    ("recordings", "recording", "recorded", "records"),
    ("encodings", "encoding", "encoded", "encode"),
    ("rankings", "ranking", "ranked", "rank"),
    ("labels", "labeling", "labelled", "labelling"),
    ("biases", "biased", "bias"),
    ("losses", "loss"),
    ("strategies", "strategy"),
    ("stratified", "stratify"),
    ("cropping", "cropped", "crop"),
]


@pytest.mark.parametrize("family", WORD_FAMILIES, ids=lambda family: family[0])
def test_search_finds_every_form_of_a_word_from_every_other_form(root, kb, family):
    for written in family:
        rec = competition()
        rec["insights"][0]["tags"] = [written]
        for text_field in ("summary", "baseline", "what_separated_top"):
            rec[text_field] = "Plain filler prose that shares no word with any query in this test."
        rec["insights"][0].update(
            title="Plain filler title", field_did="Plain filler prose here.", why_it_mattered="Plain filler prose here."
        )
        rec["insights"][0]["winners_did"] = "Plain filler prose here."
        write_json(root / "competitions" / "bird-audio-2024.json", rec)
        for asked in family:
            hits = json.loads(kb("search", asked, "--json")[1])
            assert [hit["id"] for hit in hits] == ["bird-audio-2024/i1"], f"{asked!r} did not find {written!r}"


@pytest.mark.parametrize("written, asked", [("timm", "timing"), ("1000", "100"), ("fill", "files"), ("platt", "plate")])
def test_search_keeps_different_words_apart(root, kb, written, asked):
    rec = competition()
    rec["insights"][0]["tags"] = [written]
    write_json(root / "competitions" / "bird-audio-2024.json", rec)
    assert len(json.loads(kb("search", written, "--json")[1])) == 1
    assert json.loads(kb("search", asked, "--json")[1]) == []


def test_min_evidence_does_not_depend_on_the_key_order_of_the_taxonomy(root, kb, two_competitions):
    edit_record(root, _set(["insights", 0, "evidence_level"], "secondary"))

    def ids(level):
        return [hit["id"] for hit in json.loads(kb("search", "--min-evidence", level, "--json")[1])]

    before = {level: ids(level) for level in ("primary", "secondary", "memory")}
    assert [len(before[level]) for level in ("primary", "secondary", "memory")] == [1, 2, 3]
    taxonomy = json.loads((root / "taxonomy.json").read_text())
    (root / "taxonomy.json").write_text(json.dumps(taxonomy, sort_keys=True))
    assert {level: ids(level) for level in before} == before


def test_an_evidence_level_without_a_place_in_the_order_is_reported(root, capsys, two_competitions):
    taxonomy = json.loads((root / "taxonomy.json").read_text())
    taxonomy["evidence_levels"]["interview"] = "Told to the surveyor by the team"
    (root / "taxonomy.json").write_text(json.dumps(taxonomy))
    assert kaggle_kb.main(["--root", str(root), "validate"]) == 2
    assert "evidence_level_order" in capsys.readouterr().err


def test_a_pattern_cannot_cite_an_insight_the_verifier_found_unsupported(root, kb, two_competitions, write_checks):
    write_json(root / "patterns" / f"{pattern()['id']}.json", pattern())
    kb("seal", str(write_checks(check("partial"))))
    assert kb("validate")[0] == 0

    kb("seal", str(write_checks(check("unsupported"))))
    code, out = kb("validate")
    assert code == 1
    assert f"{pattern()['id']}.json" in out and "bird-audio-2024/i1" in out and "unsupported" in out


@pytest.mark.parametrize(
    "edit, named_in_error",
    [
        (_set(["solutions", 0, "rank"], 3), "solutions[0].rank"),
        (_set(["solutions", 0, "rank"], None), "solutions[0].rank"),
        (_set(["insights", 0, "ranks"], [1, 975]), "insights[0].ranks"),
        (_set(["insights", 0, "ranks"], [1, 500]), "insights[0].ranks"),
    ],
)
def test_ranks_that_contradict_the_record_fail_validation(root, kb, two_competitions, edit, named_in_error):
    edit_record(root, edit)
    code, out = kb("validate")
    assert code == 1
    assert named_in_error in out


def test_a_solution_rank_above_the_team_count_fails_validation(root, kb, two_competitions):
    def rank_975(rec):
        rec["solutions"][0].update(id="bird-audio-2024/r975", rank=975)
        rec["insights"][0]["ranks"] = [975]

    edit_record(root, rank_975)
    code, out = kb("validate")
    assert code == 1
    assert "solutions[0].rank" in out
    edit_record(root, _set(["n_teams"], None))
    assert kb("validate")[0] == 0


def test_a_solution_of_unknown_rank_is_valid(root, kb, two_competitions):
    def unknown_rank(rec):
        rec["solutions"][0].update(id="bird-audio-2024/u1", rank=None)
        rec["insights"][0]["ranks"] = []

    edit_record(root, unknown_rank)
    code, out = kb("validate")
    assert code == 0, out


@pytest.mark.parametrize("target", ["bird-audio-2024/i1", "bird-audio-2024"])
def test_show_prints_the_evidence_and_what_the_verifier_checked(root, kb, two_competitions, write_checks, target):
    quote = "Pseudo labels gave us the biggest boost"
    edit_record(root, _set(["insights", 0, "evidence", 0, "quote"], quote))
    kb("seal", str(write_checks()))
    out = kb("show", target)[1]
    insight = out[out.index("bird-audio-2024/i1") :]
    assert "https://www.kaggle.com/competitions/bird-audio-2024/writeups/first" in insight
    assert quote in insight
    assert "Section 'Main steps to success'" in insight
    assert "The page gives +0.02 for the first round." in insight
    assert "supported on winners_did, impact, ranks" in insight


def test_show_names_the_page_the_verifier_used(root, kb, two_competitions, write_checks):
    kb("seal", str(write_checks({**check("partial"), "url": LEADERBOARD})))
    shown = kb("show", "bird-audio-2024/i1")[1]
    assert LEADERBOARD in next(line for line in shown.splitlines() if "The page gives +0.02" in line)


def test_search_states_what_a_verdict_covers(kb, two_competitions, write_checks):
    kb("seal", str(write_checks()))
    assert "supported on winners_did, impact, ranks" in kb("search", "--verified")[1]
    hit = json.loads(kb("search", "--verified", "--json")[1])[0]
    assert hit["verdict"] == "supported"
    assert hit["verification"]["covers"] == ["winners_did", "impact", "ranks"]


def test_search_rejects_a_slug_without_a_valid_record(root, capsys, two_competitions):
    def error_for(slug):
        with pytest.raises(SystemExit) as excinfo:
            kaggle_kb.main(["--root", str(root), "search", "x", "--slug", slug])
        assert excinfo.value.code == 2
        return capsys.readouterr().err

    assert "bird-audio-2042" in error_for("bird-audio-2042")
    other_case = error_for("Bird-Audio-2024")
    assert "does not exist" in other_case and "'bird-audio-2024'" in other_case
    edit_record(root, _set(["year"], "2024"))
    assert "validate" in error_for("bird-audio-2024").splitlines()[-1]


@pytest.mark.parametrize("args", [("search", "x"), ("similar", "--domain", "audio"), ("stats",), ("validate",)])
def test_an_empty_knowledge_base_prints_a_warning(root, capsys, args):
    kaggle_kb.main(["--root", str(root), *args])
    assert "no valid competition record" in capsys.readouterr().err


def test_index_exits_non_zero_when_it_skipped_an_invalid_record(root, kb, two_competitions):
    assert kb("index")[0] == 0
    broken = competition("broken-comp")
    broken["insights"][0]["category"] = "magic"
    write_json(root / "competitions" / "broken-comp.json", broken)
    code, out = kb("index")
    assert code == 1
    assert "broken-comp.json" in out
    assert kb("index", "--check")[0] == 1


def test_queue_names_an_invalid_record_instead_of_offering_its_competition_again(root, capsys, two_competitions):
    rows = [index_row(1, "bird-audio-2024"), index_row(2, "comp-b")]
    (root / "queue" / "index.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    edit_record(root, _set(["year"], "2024"))
    assert kaggle_kb.main(["--root", str(root), "queue", "--json"]) == 0
    captured = capsys.readouterr()
    assert [row["slug"] for row in json.loads(captured.out)] == ["comp-b"]
    assert "bird-audio-2024.json" in captured.err


def run_tool(root, *args, python=(sys.executable,), **env):
    command = [*python, str(REPO / "tools" / "kaggle_kb.py"), "--root", str(root), *args]
    return subprocess.run(command, capture_output=True, text=True, encoding="utf-8", env={**os.environ, **env})


def test_equal_scores_keep_record_order_in_every_process(root):
    rec = competition()
    words = ("alpha", "beta", "gamma", "delta", "kappa", "sigma")
    counts = (6, 5, 3, 5, 4, 4)
    rec["insights"] = []
    for number, ordered in enumerate((counts, counts[::-1]), 1):
        insight = copy.deepcopy(competition()["insights"][0])
        insight.update(
            id=f"bird-audio-2024/i{number}",
            tags=[words[i] for i, count in enumerate(ordered) for _ in range(count)],
        )
        rec["insights"].append(insight)
    write_json(root / "competitions" / "bird-audio-2024.json", rec)
    orders = set()
    for seed in range(12):
        done = run_tool(root, "search", " ".join(words), "--json", PYTHONHASHSEED=str(seed))
        assert done.returncode == 0, done.stderr
        orders.add(tuple(hit["id"] for hit in json.loads(done.stdout)))
    assert orders == {("bird-audio-2024/i1", "bird-audio-2024/i2")}


def test_equal_scores_list_the_newest_competition_first(root, kb):
    for slug, year in (("comp-b", 2020), ("comp-a", 2020), ("comp-c", 2024)):
        rec = competition(slug)
        rec["year"] = year
        write_json(root / "competitions" / f"{slug}.json", rec)
    hits = json.loads(kb("search", "pseudo labels", "--json")[1])
    assert [hit["id"] for hit in hits] == ["comp-c/i1", "comp-a/i1", "comp-b/i1"]


@pytest.mark.parametrize("args", [("validate",), ("index",), ("index", "--check"), ("queue",)])
def test_no_file_is_opened_with_the_locale_encoding(root, two_competitions, write_checks, args):
    (root / "queue" / "index.jsonl").write_text(json.dumps(index_row(1, "comp-a")) + "\n")
    strict = (sys.executable, "-X", "warn_default_encoding", "-W", "error::EncodingWarning")
    sealed = run_tool(root, "seal", str(write_checks()), python=strict)
    assert sealed.returncode == 0, sealed.stderr
    run_tool(root, "index")
    done = run_tool(root, *args, python=strict)
    assert done.returncode == 0, done.stderr


def _python39():
    for name in ("python3.9", "/usr/bin/python3"):
        path = shutil.which(name)
        if path and b"3.9." in subprocess.run([path, "--version"], capture_output=True).stdout:
            return path
    return None


@pytest.mark.skipif(_python39() is None, reason="no Python 3.9 on this machine")
def test_the_tool_runs_on_the_oldest_python_the_readme_names(root, two_competitions, write_checks):
    assert "Python 3.9" in (REAL_ROOT / "README.md").read_text(encoding="utf-8")
    (root / "queue" / "index.jsonl").write_text("")
    old = (_python39(),)
    for args in (
        ("seal", str(write_checks())),
        ("index",),
        ("validate",),
        ("build-db",),
        ("search", "pseudo labels", "--json"),
        ("sql", "select id from heuristics order by id", "--json"),
    ):
        done = run_tool(root, *args, python=old)
        assert done.returncode == 0, done.stderr
        if "--json" in args:
            assert json.loads(done.stdout)[0]["id"] == "bird-audio-2024/i1"
    two_statements = run_tool(root, "sql", "select 1; select 2", python=old)
    assert two_statements.returncode == 2 and "Traceback" not in two_statements.stderr


def test_repo_knowledge_base_is_valid_and_index_is_in_sync(capsys):
    assert kaggle_kb.main(["validate"]) == 0, capsys.readouterr().out
    assert kaggle_kb.main(["index", "--check"]) == 0, capsys.readouterr().out


def test_example_record_in_the_survey_brief_is_valid(root, kb):
    brief = (REAL_ROOT / "SURVEY_BRIEF.md").read_text()
    example = json.loads(brief.split("```json\n")[1].split("\n```")[0])
    write_json(root / "competitions" / f"{example['slug']}.json", example)
    code, out = kb("validate")
    assert code == 0, out


def test_example_pattern_in_the_pattern_brief_is_valid(root, kb):
    brief = (REAL_ROOT / "PATTERN_BRIEF.md").read_text()
    example = json.loads(brief.split("```json\n")[1].split("\n```")[0])
    example["supporting_insights"] = []
    write_json(root / "patterns" / f"{example['id']}.json", example)
    code, out = kb("validate")
    assert code == 0, out


WRITEUP = "https://www.kaggle.com/competitions/bird-audio-2024/writeups/first"
LEADERBOARD = "https://www.kaggle.com/competitions/bird-audio-2024/leaderboard"


def edit_checks(path, **changes):
    """Change every check of a sealed file by hand. A value of None removes the key."""
    verification = json.loads(path.read_text())
    for item in verification["checks"]:
        item.update(changes)
        for key in [key for key, value in changes.items() if value is None]:
            del item[key]
    write_json(path, verification)


@pytest.mark.parametrize("url", [None, "https://example.com/unrelated", LEADERBOARD, f"https://r.jina.ai/{WRITEUP}"])
@pytest.mark.parametrize("verdict", ["supported", "unsupported"])
def test_a_verdict_must_name_a_page_the_insight_cites(root, kb, two_competitions, write_checks, verdict, url):
    path = write_checks(check(verdict))
    assert kb("seal", str(path))[0] == 0
    assert kb("validate")[0] == 0

    edit_checks(path, url=url)
    code, out = kb("validate")
    assert code == 1
    assert "checks[0].url" in out and "bird-audio-2024/i1" in out
    assert verified_ids(kb) == []

    edit_checks(path, content_hash=None)
    code, out = kb("seal", str(path))
    assert code == 1
    assert "checks[0].url" in out
    assert "content_hash" not in path.read_text()


@pytest.mark.parametrize("url, code", [(None, 1), ("https://example.com/unrelated", 1), (LEADERBOARD, 0)])
def test_a_partial_check_of_an_uncited_source_of_the_record_is_a_warning(kb, two_competitions, write_checks, url, code):
    path = write_checks(check("partial"))
    kb("seal", str(path))
    assert "warning" not in kb("validate", str(path))[1]
    edit_checks(path, url=url)
    exit_code, out = kb("validate", str(path))
    assert exit_code == code
    assert "checks[0].url" in out and "bird-audio-2024/i1" in out
    assert ("warning" in out) == (code == 0)


def test_an_unverifiable_check_needs_no_url(kb, two_competitions, write_checks):
    unread = check("unverifiable")
    del unread["url"]
    assert kb("seal", str(write_checks(unread)))[0] == 0
    code, out = kb("validate")
    assert code == 0, out


@pytest.mark.parametrize(
    "url, code",
    [
        ("https://www.kaggle.com/c/bird-audio-2024/discussion/82036", 0),
        ("https://www.kaggle.com/competitions/bird-audio-2024/discussion/82036", 0),
        ("https://www.kaggle.com/c/bird-audio-2024/discussion/8203", 1),
        ("https://www.kaggle.com/c/another-comp/discussion/82036", 1),
    ],
)
def test_a_check_may_name_the_old_thread_address_of_a_cited_writeup(
    root, kb, two_competitions, write_checks, url, code
):
    note = "Fetched through https://www.kaggle.com/c/bird-audio-2024/discussion/82036."
    edit_record(root, _set(["solutions", 0, "sources", 0, "note"], note))
    assert kb("seal", str(write_checks({**check(), "url": url})))[0] == code
    assert verified_ids(kb) == ([] if code else ["bird-audio-2024/i1"])


@pytest.mark.parametrize(
    "noted",
    [
        "https://www.kaggle.com/c/another-comp/discussion/82036",
        "https://www.kaggle.com/c/bird-audio-2024-extra/discussion/82036",
        "https://www.kaggle.com/c/bird-audio-2024/discussion/820361",
        "https://example.com/c/bird-audio-2024/discussion/82036",
        "/discussion/82036",
    ],
)
def test_a_note_about_another_thread_does_not_vouch_for_an_old_address(root, kb, two_competitions, write_checks, noted):
    edit_record(root, _set(["solutions", 0, "sources", 0, "note"], f"See also {noted}."))
    old_address = "https://www.kaggle.com/c/bird-audio-2024/discussion/82036"
    code, out = kb("seal", str(write_checks({**check(), "url": old_address})))
    assert code == 1
    assert "checks[0].url" in out
    assert verified_ids(kb) == []


@pytest.mark.parametrize("kind", ["leaderboard", "index", "competition_page"])
def test_primary_needs_a_page_that_the_team_wrote(root, kb, two_competitions, kind):
    page = {"url": f"{LEADERBOARD}?team=1", "kind": kind, "access": "fetched"}

    def cite_only_that_page(rec):
        rec["solutions"][0]["sources"].append(page)
        rec["survey"]["sources_fetched"] += 1
        rec["insights"][0]["evidence"] = [{"url": page["url"]}]

    edit_record(root, cite_only_that_page)
    code, out = kb("validate")
    assert code == 1
    assert "insights[0].evidence_level" in out

    edit_record(root, lambda rec: rec["insights"][0]["evidence"].append({"url": WRITEUP}))
    code, out = kb("validate")
    assert code == 0, out


@pytest.mark.parametrize(
    "group, item_id, rank",
    [
        ("solutions", "bird-audio-2024/first", 1),
        ("solutions", "bird-audio-2024/u1", 1),
        ("solutions", "bird-audio-2024/r01", 1),
        ("solutions", "bird-audio-2024/first", None),
        ("insights", "bird-audio-2024/foo", None),
        ("insights", "bird-audio-2024/i1b", None),
    ],
)
def test_an_id_in_a_form_the_brief_does_not_name_fails_validation(root, kb, two_competitions, group, item_id, rank):
    def rename(rec):
        rec[group][0]["id"] = item_id
        if group == "solutions":
            rec["solutions"][0]["rank"] = rank
            rec["insights"][0]["ranks"] = [rank] if rank else []

    edit_record(root, rename)
    code, out = kb("validate")
    assert code == 1
    assert f"{group}[0].id" in out and item_id in out


def test_sources_fetched_must_equal_the_number_of_different_fetched_pages(root, kb, two_competitions):
    edit_record(root, _set(["survey", "sources_fetched"], 900))
    code, out = kb("validate")
    assert code == 1
    assert "survey.sources_fetched" in out

    def list_the_writeup_again(rec):
        rec["survey"]["sources_fetched"] = 2
        rec["sources"].append({"url": WRITEUP, "kind": "kaggle_writeup", "access": "fetched"})

    edit_record(root, list_the_writeup_again)
    code, out = kb("validate")
    assert code == 0, out


def test_lower_rank_writeup_without_a_lower_ranked_solution_is_a_warning(root, kb, two_competitions):
    record = str(root / "competitions" / "bird-audio-2024.json")
    code, out = kb("validate", record)
    assert code == 0
    assert "warning" in out and "insights[0].contrast_basis" in out

    edit_record(root, lambda rec: _add_solution(rec, 140))
    code, out = kb("validate", record)
    assert code == 0
    assert "warning" not in out


@pytest.mark.parametrize(
    "ranks, others, warns",
    [
        ([1, 2], [2], True),
        ([1, 2], [2, 140], False),
        ([1], [None], True),
        ([1], [None, 140], False),
        ([1, 2], [2, None], True),
        ([2], [2], True),
    ],
)
def test_the_lower_rank_warning_ignores_the_ranks_of_the_insight_and_unknown_ranks(
    root, kb, two_competitions, ranks, others, warns
):
    def give_ranks(rec):
        for other in others:
            solution = _add_solution(rec, other or 999, access="fetched")
            if other is None:
                solution.update(id="bird-audio-2024/u1", rank=None)
        pages = {solution["rank"]: solution["sources"][0]["url"] for solution in rec["solutions"]}
        rec["insights"][0].update(ranks=ranks, evidence=[{"url": pages[rank]} for rank in ranks])

    edit_record(root, give_ranks)
    code, out = kb("validate", str(root / "competitions" / "bird-audio-2024.json"))
    assert code == 0, out
    assert ("insights[0].contrast_basis" in out) == warns


def test_a_pattern_without_outside_evidence_needs_two_competitions(root, kb, two_competitions):
    rule = pattern()
    rule["evidence"] = []
    path = root / "patterns" / f"{rule['id']}.json"
    rule["supporting_insights"] = ["credit-tabular-2018/i1", "credit-tabular-2018/i2"]
    write_json(path, rule)
    code, out = kb("validate")
    assert code == 1
    assert "supporting_insights" in out and "two" in out

    rule["supporting_insights"] = ["credit-tabular-2018/i1", "bird-audio-2024/i1"]
    write_json(path, rule)
    code, out = kb("validate")
    assert code == 0, out


@pytest.mark.parametrize(
    "name, row",
    [
        ("index.jsonl", index_row(1, "comp-a")),
        ("blocked.jsonl", {"slug": "comp-a", "date": "2026-12-28", "reason": "No write-up could be read."}),
    ],
)
def test_a_slug_listed_twice_in_a_queue_file_fails_validation(root, kb, name, row):
    path = root / "queue" / name
    path.write_text(json.dumps(row) + "\n")
    assert kb("validate")[0] == 0
    path.write_text(json.dumps(row) + "\n" + json.dumps(row) + "\n")
    code, out = kb("validate")
    assert code == 1
    assert name in out and "line 2" in out and "comp-a" in out


def test_the_database_keeps_a_competition_listed_twice_only_once(root, kb):
    rows = [index_row(1, "comp-a"), index_row(2, "comp-a"), index_row(3, "comp-b")]
    (root / "queue" / "index.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    assert values(kb, "select slug from queue order by slug") == [("comp-a",), ("comp-b",)]


def test_a_missing_queue_file_is_reported_and_not_shown_as_an_empty_queue(root, capsys, two_competitions):
    assert kaggle_kb.main(["--root", str(root), "queue", "--json"]) != 0
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "index.jsonl" in captured.err

    assert kaggle_kb.main(["--root", str(root), "validate"]) == 0
    assert "index.jsonl" in capsys.readouterr().out

    (root / "queue" / "index.jsonl").write_text("")
    assert kaggle_kb.main(["--root", str(root), "queue", "--json"]) == 0
    assert json.loads(capsys.readouterr().out) == []


@pytest.mark.parametrize("args", [("stats",), ("stats", "--json")])
def test_stats_says_that_it_counted_no_queue_when_the_file_is_missing(root, capsys, two_competitions, args):
    def run(*args):
        code = kaggle_kb.main(["--root", str(root), *args])
        return code, capsys.readouterr().err

    warning = run("queue")[1]
    assert "index.jsonl" in warning
    assert run(*args) == (0, warning)
    (root / "queue" / "index.jsonl").write_text("")
    assert run(*args) == (0, "")


def _taxonomy_without_categories():
    taxonomy = json.loads((REAL_ROOT / "taxonomy.json").read_text(encoding="utf-8"))
    del taxonomy["categories"]
    return taxonomy


@pytest.mark.parametrize("with_records", [True, False])
@pytest.mark.parametrize("command", ["validate", "stats"])
@pytest.mark.parametrize(
    "content, named",
    [
        ('{"kinds": ', "taxonomy.json"),
        ("{}", "categories"),
        ("[]", "taxonomy.json"),
        (json.dumps(_taxonomy_without_categories()), "categories"),
        (json.dumps({**_taxonomy_without_categories(), "categories": "ensembling"}), "categories"),
        (json.dumps({**_taxonomy_without_categories(), "categories": {"ensembling": ["blend"]}}), "categories"),
    ],
    ids=["not-json", "empty-object", "list", "no-categories", "categories-as-text", "description-as-list"],
)
def test_a_damaged_taxonomy_is_reported_without_a_traceback(
    root, capsys, request, content, named, command, with_records
):
    if with_records:
        request.getfixturevalue("two_competitions")
    (root / "taxonomy.json").write_text(content)
    assert kaggle_kb.main(["--root", str(root), command]) == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "taxonomy.json" in captured.err and named in captured.err


@pytest.mark.parametrize("args", [("search", "--brief"), ("similar", "--domain", "audio", "--domain", "tabular")])
def test_one_line_listings_show_the_category_and_how_far_to_trust_it(kb, two_competitions, write_checks, args):
    kb("seal", str(write_checks()))
    line = {part: next(row for row in kb(*args)[1].splitlines() if part in row) for part in ("24/i1", "18/i1", "18/i2")}
    assert "pseudo_labeling" in line["24/i1"] and "feature_engineering" in line["18/i1"]
    assert "primary" in line["24/i1"] and "supported on winners_did, impact, ranks" in line["24/i1"]
    assert "primary" in line["18/i1"] and "not checked" in line["18/i1"]
    assert "memory" in line["18/i2"] and "not checked" in line["18/i2"]


def test_similar_json_carries_the_evidence_level_and_the_verdict(kb, two_competitions, write_checks):
    kb("seal", str(write_checks()))
    rows = json.loads(kb("similar", "--domain", "audio", "--domain", "tabular", "--json")[1])
    trust = {i["id"]: (i["evidence_level"], i["verdict"], i["covers"]) for row in rows for i in row["insights"]}
    assert trust == {
        "bird-audio-2024/i1": ("primary", "supported", ["winners_did", "impact", "ranks"]),
        "credit-tabular-2018/i1": ("primary", None, None),
        "credit-tabular-2018/i2": ("memory", None, None),
    }


def test_show_prints_any_id_as_json(root, kb, two_competitions, write_checks):
    kb("seal", str(write_checks()))
    write_json(root / "patterns" / f"{pattern()['id']}.json", pattern())

    def shown(target):
        code, out = kb("show", target, "--json")
        assert code == 0
        return json.loads(out)

    assert shown("bird-audio-2024/i1") == json.loads(kb("search", "--slug", "bird-audio-2024", "--json")[1])[0]
    assert shown("bird-audio-2024/r1")["stack"] == ["efficientnet", "mel-spectrogram"]
    assert shown(pattern()["id"])["n_supporting_competitions"] == 1
    record = shown("bird-audio-2024")
    assert record["what_separated_top"] == competition()["what_separated_top"]
    assert [solution["team"] for solution in record["solutions"]] == ["Team A"]
    assert record["insights"][0]["verdict"] == "supported"
    assert kb("show", "no-such-comp", "--json") == (1, "")


def test_index_explains_its_verifier_column_without_assuming_a_number_of_insights(root, kb, two_competitions):
    recalled = {**check(insight_id="credit-tabular-2018/i1"), "url": competition("credit-tabular-2018")["url"]}
    recalled["url"] += "/writeups/first"
    path = root / "verification" / "credit-tabular-2018.json"
    write_json(path, {"slug": "credit-tabular-2018", "date": "2026-12-28", "model": "opus", "checks": [recalled]})
    assert kb("seal", str(path))[0] == 0
    kb("index")
    text = (root / "INDEX.md").read_text()
    assert "| 2 | 1/1 |" in text
    explanation = next(line for line in text.splitlines() if line.startswith("`verifier supported`"))
    assert "winners_did, impact, ranks" in explanation and "`insights`" in explanation
    assert not [word for word in ("one", "two", "three", "four", "1/", "2/", "3/") if word in explanation.split()]


def test_a_source_that_could_not_be_read_does_not_count_as_checked_in_the_index(root, kb, two_competitions):
    # 再発防止: 出典を読めなかった判定（unverifiable）も「出典と照合した件数」の分母に入っていた
    unread = {**check(insight_id="credit-tabular-2018/i1"), "verdict": "unverifiable"}
    path = root / "verification" / "credit-tabular-2018.json"
    write_json(path, {"slug": "credit-tabular-2018", "date": "2026-12-28", "model": "opus", "checks": [unread]})
    assert kb("seal", str(path))[0] == 0
    kb("index")
    row = next(line for line in (root / "INDEX.md").read_text().splitlines() if "credit-tabular-2018" in line)
    assert "| 0/1 |" not in row and "not checked (1 unreadable)" in row


def test_the_readme_tree_names_every_file_and_folder_of_the_knowledge_base():
    tree = (REAL_ROOT / "README.md").read_text(encoding="utf-8").split("```text\n")[1].split("```")[0]

    def visible(folder):
        beside_a_database = (".sqlite-journal", ".sqlite-wal", ".sqlite-shm")
        return [path for path in folder.iterdir() if path.name[0] != "." and not path.name.endswith(beside_a_database)]

    entries = {path.name + ("/" if path.is_dir() else "") for path in visible(REAL_ROOT) if path.name != "queue"}
    entries |= {f"queue/{path.name}" for path in visible(REAL_ROOT / "queue")}
    assert {entry for entry in entries if f" {entry} " not in tree} == set()


# What to read of a heuristic, and the verdicts that leave it a hypothesis.
BEFORE_USE = (
    "`applies_when`",
    "`anti_pattern`",
    "`categories`",
    "`verdict`",
    "`stale`",
    "`unverifiable`",
    "`unsupported`",
)


@pytest.mark.parametrize(
    "path, section, needed",
    [
        (".claude/skills/kaggle-kb/SKILL.md", "## 仮説に変える", ("docs/anti_patterns.md", "棄却", "未承認")),
        (
            ".claude/skills/kaggle-kb/SKILL.md",
            "## 読むときの注意",
            ("`sql`", "`competitions`", "`solutions`", *BEFORE_USE),
        ),
        ("survey/kaggle_kb/README.md", "### 経験則（heuristic）", ("候補", "`leak_exploitation`", "許可", *BEFORE_USE)),
        (".claude/rules/kaggle-kb.md", "`taxonomy.json` に足す", ("保守", "調査")),
        ("survey/kaggle_kb/SURVEY_BRIEF.md", "## Fences", ("`taxonomy.json`", "maintainer")),
        (
            "survey/kaggle_kb/VERIFY_BRIEF.md",
            "6. For every `partial`",
            ("what_separated_top", "baseline", "leaderboard_note", "solutions[]", "survey.sources_fetched", "patterns"),
        ),
        ("AGENTS.md", "### ルールと仕組みの対応", ("tools/kaggle_kb.py", "validate", "index --check")),
        ("docs/kaggle_kb.md", "## 情報源と取得の制約", ("queue/index.jsonl", "作り直せません")),
        ("tools/kaggle_kb.py", "Related:", ("tests/test_kaggle_kb.py", "kaggle-kb/SKILL.md")),
    ],
    ids=["skill", "skill-cautions", "heuristics", "rule", "survey-brief", "verify-brief", "agents", "design", "tool"],
)
def test_a_document_names_what_its_reader_has_to_check(path, section, needed):
    text = (REPO / path).read_text(encoding="utf-8")
    assert section in text
    body = text.split(section, 1)[1].split("\n## ", 1)[0]
    assert [name for name in needed if name not in body] == []


@pytest.mark.parametrize("top_page_access", [None, "search_summary"])
def test_primary_needs_a_fetched_page_of_a_team_in_ranks(root, kb, two_competitions, top_page_access):
    def rest_on_the_rank_140_page(rec):
        contrast = _add_solution(rec, 140, access="fetched")["sources"][0]["url"]
        rec["insights"][0]["evidence"] = [{"url": contrast}]
        if top_page_access:
            rec["insights"][0]["evidence"].append({"url": WRITEUP})
            rec["solutions"][0]["sources"][0]["access"] = top_page_access
            rec["survey"]["sources_fetched"] -= 1

    edit_record(root, rest_on_the_rank_140_page)
    code, out = kb("validate")
    assert code == 1
    assert "insights[0].evidence_level" in out and "ranks" in out

    edit_record(root, _set(["insights", 0, "ranks"], [1, 140]))
    assert kb("validate")[0] == 0
    edit_record(root, _set(["insights", 0, "ranks"], []))
    assert kb("validate")[0] == 0


def _three_insights(rec):
    for number in (2, 3):
        rec["insights"].append({**copy.deepcopy(rec["insights"][0]), "id": f"bird-audio-2024/i{number}"})


@pytest.fixture
def pattern_on_unsupported(root, kb, two_competitions, write_checks):
    """A pattern that cites i1, which the verifier found unsupported. i2 is supported. Returns the verification file."""
    edit_record(root, _three_insights)
    write_json(root / "patterns" / f"{pattern()['id']}.json", pattern())
    path = write_checks(check("unsupported"), check(insight_id="bird-audio-2024/i2"))
    assert kb("seal", str(path))[0] == 0
    return path


def pattern_result(root, kb):
    """What an agent sees that validates only its pattern, and what a search for patterns returns."""
    code, out = kb("validate", str(root / "patterns" / f"{pattern()['id']}.json"))
    return code, out, [hit["id"] for hit in json.loads(kb("search", "--scope", "patterns", "--json")[1])]


def test_editing_an_unsupported_insight_does_not_free_the_pattern_that_cites_it(root, kb, pattern_on_unsupported):
    edit_record(root, lambda rec: rec["insights"][0]["tags"].append("one more tag"))
    assert "stale" in kb("show", "bird-audio-2024/i1")[1]
    code, out, found = pattern_result(root, kb)
    assert (code, found) == (1, [])
    assert "bird-audio-2024/i1" in out and "unsupported" in out

    verification = json.loads(pattern_on_unsupported.read_text())
    verification["checks"][0] = check("partial")
    write_json(pattern_on_unsupported, verification)
    assert kb("seal", str(pattern_on_unsupported))[0] == 0
    code, out, found = pattern_result(root, kb)
    assert (code, found) == (0, [pattern()["id"]]), out


THIRD = "bird-audio-2024/i3"


@pytest.mark.parametrize(
    "broken",
    [check(insight_id=THIRD), {**check(insight_id=THIRD), "verdict": "suported"}, {"insight_id": THIRD}, "i3"],
    ids=["unsealed", "misspelled-verdict", "missing-fields", "not-an-object"],
)
def test_a_broken_check_leaves_the_other_checks_of_its_file_in_force(root, kb, pattern_on_unsupported, broken):
    verification = json.loads(pattern_on_unsupported.read_text())
    verification["checks"].append(broken)
    write_json(pattern_on_unsupported, verification)

    code, out = kb("validate")
    assert code == 1
    assert "checks[2]" in out and "checks[0]" not in out and "checks[1]" not in out
    code, out, found = pattern_result(root, kb)
    assert (code, found) == (1, [])
    assert "bird-audio-2024/i1" in out and "unsupported" in out
    assert verified_ids(kb) == ["bird-audio-2024/i2"]


def _unseal_first(verification):
    del verification["checks"][0]["content_hash"]


def _check_first_twice(verification):
    verification["checks"].append({**verification["checks"][0], "verdict": "supported"})


def _drop_date(verification):
    del verification["date"]


@pytest.mark.parametrize("damage", [_unseal_first, _check_first_twice, _drop_date, None])
def test_a_pattern_waits_while_a_verdict_it_depends_on_cannot_be_read(root, kb, pattern_on_unsupported, damage):
    if damage:
        verification = json.loads(pattern_on_unsupported.read_text())
        damage(verification)
        write_json(pattern_on_unsupported, verification)
    else:
        pattern_on_unsupported.write_text('{"slug": ')
    code, out, found = pattern_result(root, kb)
    assert (code, found) == (1, [])
    assert "bird-audio-2024/i1" in out and "verification" in out
    assert "bird-audio-2024/i1" not in verified_ids(kb)


def test_the_index_uses_no_verdict_of_a_file_it_does_not_list(root, kb, pattern_on_unsupported):
    kb("index")
    assert "| 3 | 1/2 |" in (root / "INDEX.md").read_text()
    verification = json.loads(pattern_on_unsupported.read_text())
    verification["checks"].append(check(insight_id=THIRD))
    write_json(pattern_on_unsupported, verification)
    listed = kb("index", "--list-files")[1]
    assert str(pattern_on_unsupported) not in listed
    assert "| 3 | not checked |" in (root / "INDEX.md").read_text()


def test_a_verdict_is_bound_to_the_teams_in_ranks_and_to_no_other(root, kb, two_competitions, write_checks):
    edit_record(root, lambda rec: _add_solution(rec, 140))
    assert kb("seal", str(write_checks()))[0] == 0

    edit_record(root, _set(["solutions", 1, "team"], "Renamed contrast team"))
    edit_record(root, lambda rec: rec["solutions"].reverse())
    assert verified_ids(kb) == ["bird-audio-2024/i1"]

    def swap_places(rec):
        lower, top = rec["solutions"]
        lower.update(id=top["id"], rank=top["rank"])
        top.update(id="bird-audio-2024/r140", rank=140)
        rec["insights"][0]["evidence_level"] = "primary"
        lower["sources"], top["sources"] = top["sources"], lower["sources"]

    edit_record(root, swap_places)
    assert verified_ids(kb) == []
    assert "stale verdict: bird-audio-2024/i1" in kb("validate")[1]


def first_form_hash(insight):
    """The hash that seal wrote before a verdict was bound to the teams it is about."""
    return hashlib.sha256(json.dumps(insight, sort_keys=True).encode("utf-8")).hexdigest()


def _with_first_form_hashes(root, path, *positions):
    insights = json.loads((root / "competitions" / "bird-audio-2024.json").read_text())["insights"]
    verification = json.loads(path.read_text())
    for position in positions:
        verification["checks"][position]["content_hash"] = first_form_hash(insights[position])
    write_json(path, verification)


@pytest.mark.parametrize("positions", [(0, 1), (1,)], ids=["no-check-migrated", "half-migrated"])
def test_seal_migrates_a_first_form_hash_that_still_matches_its_insight(root, kb, pattern_on_unsupported, positions):
    sealed = json.loads(pattern_on_unsupported.read_text())
    _with_first_form_hashes(root, pattern_on_unsupported, *positions)
    code, out = kb("validate")
    assert code == 1
    assert f"checks[{positions[0]}].content_hash" in out and "seal" in out
    assert verified_ids(kb) == []

    assert kb("seal", str(pattern_on_unsupported))[0] == 0
    assert json.loads(pattern_on_unsupported.read_text()) == sealed
    assert verified_ids(kb) == ["bird-audio-2024/i2"]


def test_seal_does_not_migrate_a_stale_first_form_hash(root, kb, pattern_on_unsupported):
    _with_first_form_hashes(root, pattern_on_unsupported, 0, 1)
    before = pattern_on_unsupported.read_text()
    edit_record(root, _set(["insights", 1, "impact"], "+0.20 private LB"))
    code, out = kb("seal", str(pattern_on_unsupported))
    assert code == 1
    assert "bird-audio-2024/i2" in out and "bird-audio-2024/i1" not in out
    assert pattern_on_unsupported.read_text() == before


@pytest.mark.parametrize("folder", ["competitions", "verification"])
def test_validate_with_a_path_reports_the_stale_verdicts_of_that_competition(
    root, kb, two_competitions, write_checks, folder
):
    kb("seal", str(write_checks()))
    edit_record(root, _set(["insights", 0, "impact"], "+0.20 private LB"))
    code, out = kb("validate", str(root / folder / "bird-audio-2024.json"))
    assert code == 0
    assert "stale verdict: bird-audio-2024/i1" in out
    assert "stale verdict" not in kb("validate", str(root / "competitions" / "credit-tabular-2018.json"))[1]


SUMMARY_FIELDS = ["baseline", "what_separated_top", "leaderboard_note", "solutions"]


def test_the_surveyors_summary_is_marked_as_outside_the_verdicts(root, kb, two_competitions, write_checks):
    kb("seal", str(write_checks()))
    similar = ("similar", "--domain", "audio")
    summary = competition()["what_separated_top"]
    assert "no verdict covers" in next(line for line in kb(*similar)[1].splitlines() if summary in line)
    assert json.loads(kb(*similar, "--json")[1])[0]["outside_verdicts"] == ["what_separated_top"]

    note = next(line for line in kb("show", "bird-audio-2024")[1].splitlines() if "no verdict covers" in line)
    assert [name for name in SUMMARY_FIELDS if name not in note] == []
    assert json.loads(kb("show", "bird-audio-2024", "--json")[1])["outside_verdicts"] == SUMMARY_FIELDS
    assert "no verdict covers" in kb("show", "bird-audio-2024/r1")[1]

    kb("index")
    index = (root / "INDEX.md").read_text()
    note = next(line for line in index.splitlines() if "no verdict covers" in line)
    assert "what separated the top" in note


@pytest.fixture
def full_kb(root, kb, two_competitions, write_checks):
    """Two competitions, a sealed check of one insight, a pattern that rests on both competitions, and a queue."""
    assert kb("seal", str(write_checks()))[0] == 0
    supported = ["bird-audio-2024/i1", "credit-tabular-2018/i1", "credit-tabular-2018/i2"]
    write_json(
        root / "patterns" / f"{pattern()['id']}.json",
        {**pattern(), "categories": ["pseudo_labeling", "ensembling_stacking"], "supporting_insights": supported},
    )
    rows = [
        index_row(1, "bird-audio-2024"),
        index_row(2, "comp-b", solution_ranks=[], metric=None),
        index_row(3, "comp-c", year=2020, solution_ranks=["2"]),
    ]
    (root / "queue" / "index.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))
    blocked = {"slug": "comp-b", "date": "2026-12-28", "reason": "No write-up could be read."}
    (root / "queue" / "blocked.jsonl").write_text(json.dumps(blocked) + "\n")
    assert kb("validate")[0] == 0
    return kb


def select(kb, statement):
    code, out = kb("sql", statement, "--json")
    assert code == 0
    return json.loads(out)


def values(kb, statement):
    return [tuple(row.values()) for row in select(kb, statement)]


def assert_the_database_agrees_with_stats(kb):
    stats = json.loads(kb("stats", "--json")[1])

    def groups(statement):
        return dict(values(kb, statement))

    for name in ("competitions", "solutions", "insights", "patterns"):
        assert values(kb, f"select count(*) from {name}") == [(stats[name],)]
    assert values(kb, "select count(*) from heuristics") == [(stats["patterns"] + stats["insights"],)]
    facet = "select value, count(*) from competition_facets where facet = 'domain' group by value"
    assert groups(facet) == stats["by_domain"]
    assert groups("select category, count(*) from insights group by category") == stats["by_category"]
    verdicts = "select verdict, count(*) from insights where verdict <> 'not checked' group by verdict"
    assert groups(verdicts) == stats["verification"]["by_verdict"]
    assert values(kb, "select count(*), sum(status = 'recorded'), sum(status = 'blocked') from queue") == [
        (stats["queue"]["indexed"], stats["queue"]["surveyed"], stats["queue"]["blocked"])
    ]
    return stats


def test_the_database_counts_what_stats_counts(full_kb):
    stats = assert_the_database_agrees_with_stats(full_kb)
    assert (stats["competitions"], stats["solutions"], stats["insights"], stats["patterns"]) == (2, 2, 3, 1)


def test_stats_counts_a_repeated_domain_once(root, full_kb):
    edit_record(root, _set(["domains"], ["audio", "tabular", "audio"]))
    assert assert_the_database_agrees_with_stats(full_kb)["by_domain"] == {"audio": 1, "tabular": 2, "finance": 1}


def test_stats_does_not_count_a_competition_as_blocked_once_it_has_a_record(root, full_kb):
    assert assert_the_database_agrees_with_stats(full_kb)["queue"] == {"indexed": 3, "surveyed": 1, "blocked": 1}
    write_json(root / "competitions" / "comp-b.json", competition("comp-b"))
    assert assert_the_database_agrees_with_stats(full_kb)["queue"] == {"indexed": 3, "surveyed": 2, "blocked": 0}


def test_the_repo_knowledge_base_answers_statements_and_agrees_with_stats(capsys):
    def run(*args):
        return kaggle_kb.main(list(args)), capsys.readouterr().out

    assert assert_the_database_agrees_with_stats(run)["competitions"] > 0


@pytest.mark.parametrize(
    "statement, expected",
    [
        (
            "select slug, year, kind, n_teams, leaderboard_note, survey_date, survey_model, sources_fetched, limitations "
            "from competitions order by slug",
            [
                ("bird-audio-2024", 2024, "research", 974, None, "2026-12-27", "fable", 2, "none"),
                ("credit-tabular-2018", 2018, "featured", 974, None, "2026-12-27", "fable", 2, "none"),
            ],
        ),
        (
            "select * from competition_facets where slug = 'credit-tabular-2018' order by facet, value",
            [
                ("credit-tabular-2018", "domain", "finance"),
                ("credit-tabular-2018", "domain", "tabular"),
                ("credit-tabular-2018", "task_type", "binary_classification"),
                ("credit-tabular-2018", "trait", "anonymized_features"),
            ],
        ),
        (
            "select id, slug, rank, team, medal, score from solutions order by id",
            [
                ("bird-audio-2024/r1", "bird-audio-2024", 1, "Team A", "gold", None),
                ("credit-tabular-2018/r1", "credit-tabular-2018", 1, "Team A", "gold", None),
            ],
        ),
        (
            "select kind, position, text from solution_points where solution_id = 'bird-audio-2024/r1' "
            "order by kind, position",
            [
                ("key_point", 1, "Several rounds of relabeling the unlabeled soundscapes"),
                ("stack", 1, "efficientnet"),
                ("stack", 2, "mel-spectrogram"),
                ("what_didnt_work", 1, "Larger backbones"),
            ],
        ),
        (
            "select * from sources where owner_id like 'bird-audio-2024%' order by owner_id",
            [
                ("competition", "bird-audio-2024", 1, LEADERBOARD, "leaderboard", "fetched", None),
                ("solution", "bird-audio-2024/r1", 1, WRITEUP, "kaggle_writeup", "fetched", None),
            ],
        ),
        ("select * from insight_ranks where insight_id = 'bird-audio-2024/i1'", [("bird-audio-2024/i1", 1)]),
        (
            "select tag from insight_tags where insight_id = 'bird-audio-2024/i1' order by tag",
            [("domain adaptation",), ("noisy student",)],
        ),
        (
            "select * from insight_evidence where insight_id = 'bird-audio-2024/i1'",
            [("bird-audio-2024/i1", 1, WRITEUP, None, "Section 'Main steps to success'")],
        ),
        ("select id, primary_category from patterns", [(pattern()["id"], "pseudo_labeling")]),
        ("select position, text from pattern_steps order by position", list(enumerate(pattern()["how_to_apply"], 1))),
        (
            "select position, category from pattern_categories order by position",
            [(1, "pseudo_labeling"), (2, "ensembling_stacking")],
        ),
        ("select * from pattern_domains", [(pattern()["id"], "audio")]),
        (
            "select insight_id from pattern_insights order by insight_id",
            [("bird-audio-2024/i1",), ("credit-tabular-2018/i1",), ("credit-tabular-2018/i2",)],
        ),
        (
            "select position, url, note from pattern_evidence",
            [(1, "https://example.com/playbook", "Section 2 states the rule.")],
        ),
        ("select * from pattern_tags", [(pattern()["id"], "domain shift")]),
        (
            "select * from queue order by slug",
            [
                ("bird-audio-2024", "bird-audio-2024", 2024, "Featured", 1000, "AUC", 4, "recorded", None),
                ("comp-b", "comp-b", 2024, "Featured", 1000, None, 0, "blocked", "No write-up could be read."),
                ("comp-c", "comp-c", 2020, "Featured", 1000, "AUC", 1, "queued", None),
            ],
        ),
    ],
)
def test_the_tables_hold_the_fields_of_the_records(full_kb, statement, expected):
    assert values(full_kb, statement) == expected


VERDICT_COLUMNS = ("", "_when_checked", "_note", "_url", "_date", "_model")


@pytest.mark.parametrize(
    "table, key, record, only_here",
    [
        ("competitions", "slug", competition(), {"survey_date", "survey_model", "sources_fetched", "limitations"}),
        ("solutions", "id", competition()["solutions"][0], {"slug", "score"}),
        ("insights", "id", competition()["insights"][0], {"slug"} | {f"verdict{x}" for x in VERDICT_COLUMNS}),
        (
            "patterns",
            "id",
            {**pattern(), "categories": "pseudo_labeling, ensembling_stacking"},
            {"primary_category"},
        ),
    ],
    ids=["competitions", "solutions", "insights", "patterns"],
)
def test_a_column_has_the_name_and_the_value_of_its_field(full_kb, table, key, record, only_here):
    row = select(full_kb, f"select * from {table} order by {key}")[0]
    shared = row.keys() & record.keys()
    assert row.keys() - shared - {"leaderboard_note"} == only_here
    assert {name: row[name] for name in shared} == {name: record[name] for name in shared}


def test_the_schema_says_what_a_verdict_covers_and_what_no_verdict_covers(root, full_kb):
    """Someone who opens the file in another program reads neither the README nor the labels that show prints."""
    assert full_kb("build-db")[0] == 0
    tables = read_file(root / "kaggle_kb.sqlite", "select name, sql from sqlite_master where sql is not null")
    schema = {name: statement for name, statement in tables}

    def comment_on(table, column):
        return re.search(rf"\b{column}(?: TEXT)? /\*(.*?)\*/", schema[table])[1]

    for field in ("winners_did", "impact", "ranks"):
        assert field in comment_on("insights", "verdict")
        assert field in comment_on("heuristics", "verdict")
    for column in SUMMARY_FIELDS[:-1]:
        assert "no verdict covers" in comment_on("competitions", column)
    assert "no verdict covers" in schema["solutions"] and "no verdict covers" in schema["solution_points"]
    assert schema["competitions"].count("no verdict covers") == len(SUMMARY_FIELDS[:-1])


def test_the_taxonomy_table_describes_each_allowed_value(root, full_kb):
    taxonomy = json.loads((root / "taxonomy.json").read_text(encoding="utf-8"))
    rows = values(full_kb, "select vocabulary, key, description from taxonomy")
    assert ("traits", "train_test_shift", taxonomy["traits"]["train_test_shift"]) in rows
    assert len(rows) == sum(len(entry) for entry in taxonomy.values() if isinstance(entry, dict))


def test_the_verdict_of_an_insight_is_the_one_that_show_prints(root, full_kb):
    def verdict(insight_id):
        columns = "verdict, verdict_note, verdict_url, verdict_date, verdict_model"
        (row,) = select(full_kb, f"select {columns} from insights where id = '{insight_id}'")
        shown = json.loads(full_kb("show", insight_id, "--json")[1])
        assert row["verdict"] == (shown["verdict"] or "not checked")
        assert select(full_kb, f"select verdict from heuristics where id = '{insight_id}'") == [
            {"verdict": row["verdict"]}
        ]
        return tuple(row.values())

    note = "The page gives +0.02 for the first round."
    assert verdict("bird-audio-2024/i1") == ("supported", note, WRITEUP, "2026-12-28", "opus")
    assert verdict("credit-tabular-2018/i1") == ("not checked", None, None, None, None)
    edit_record(root, _set(["insights", 0, "impact"], "+0.20 private LB"))
    assert verdict("bird-audio-2024/i1") == ("stale", note, WRITEUP, "2026-12-28", "opus")


def test_an_edit_does_not_hide_the_verdict_that_the_verifier_gave(root, kb, two_competitions, write_checks):
    assert kb("seal", str(write_checks(check(verdict="unsupported"))))[0] == 0
    verdicts = "select id, verdict, verdict_when_checked from insights order by id"
    unchecked = [(f"credit-tabular-2018/i{number}", "not checked", None) for number in (1, 2)]
    assert values(kb, verdicts) == [("bird-audio-2024/i1", "unsupported", "unsupported"), *unchecked]

    edit_record(root, _set(["insights", 0, "impact"], "+0.20 private LB"))
    assert "stale, was unsupported" in kb("show", "bird-audio-2024/i1")[1]
    assert values(kb, verdicts) == [("bird-audio-2024/i1", "stale", "unsupported"), *unchecked]


def test_heuristics_lists_each_pattern_and_each_insight_as_a_rule(full_kb):
    rows = {row["id"]: row for row in select(full_kb, "select * from heuristics")}
    assert sorted(rows) == sorted(
        [pattern()["id"], "bird-audio-2024/i1", "credit-tabular-2018/i1", "credit-tabular-2018/i2"]
    )
    assert rows[pattern()["id"]] == {
        "level": "pattern",
        "id": pattern()["id"],
        "primary_category": "pseudo_labeling",
        "categories": "pseudo_labeling, ensembling_stacking",
        "title": pattern()["title"],
        "rule": pattern()["statement"],
        "applies_when": pattern()["applies_when"],
        "anti_pattern": pattern()["anti_pattern"],
        "field_did": None,
        "contrast_basis": None,
        "impact": None,
        "slug": None,
        "competitions": 2,
        "outside_evidence": 1,
        "evidence_level": None,
        "confidence": None,
        "verdict": "not checked",
    }
    insight = competition()["insights"][0]
    assert rows["bird-audio-2024/i1"] == {
        "level": "insight",
        "id": "bird-audio-2024/i1",
        "primary_category": "pseudo_labeling",
        "categories": "pseudo_labeling",
        "title": insight["title"],
        "rule": insight["transfer"],
        "applies_when": None,
        "anti_pattern": None,
        "field_did": insight["field_did"],
        "contrast_basis": "lower_rank_writeup",
        "impact": "+0.02 private LB",
        "slug": "bird-audio-2024",
        "competitions": 1,
        "outside_evidence": None,
        "evidence_level": "primary",
        "confidence": "high",
        "verdict": "supported",
    }
    assert (
        rows[pattern()["id"]]["competitions"]
        == json.loads(full_kb("show", pattern()["id"], "--json")[1])["n_supporting_competitions"]
    )


def test_one_row_of_a_rule_names_a_leak_wherever_the_record_lists_it(root, full_kb):
    leaky = {**pattern(), "categories": ["postprocessing", "leak_exploitation", "problem_framing", "postprocessing"]}
    write_json(root / "patterns" / f"{leaky['id']}.json", leaky)
    edit_record(root, _set(["insights", 0, "category"], "leak_exploitation"))
    listed = "postprocessing, leak_exploitation, problem_framing"
    columns = "id, primary_category, categories"
    assert values(
        full_kb, f"select {columns} from heuristics where categories like '%leak_exploitation%' order by id"
    ) == [
        (leaky["id"], "postprocessing", listed),
        ("bird-audio-2024/i1", "leak_exploitation", "leak_exploitation"),
    ]
    assert values(full_kb, f"select {columns} from patterns") == [(leaky["id"], "postprocessing", listed)]


def test_a_filter_on_the_verdict_keeps_the_patterns(full_kb):
    kept = "select id from heuristics where verdict <> 'unsupported' and level = 'pattern'"
    assert values(full_kb, kept) == [(pattern()["id"],)]


@pytest.mark.parametrize("column", ["category", "avoid"])
def test_heuristics_has_no_column_that_promises_more_than_it_holds(root, capsys, full_kb, column):
    # category held only the first category of a pattern, and avoid held things that are not always to be avoided.
    assert kaggle_kb.main(["--root", str(root), "sql", f"select {column} from heuristics"]) == 2
    assert f"no such column: {column}" in capsys.readouterr().err


def assert_the_heuristic_views_find_what_search_finds(kb):
    taxonomy = json.loads((REAL_ROOT / "taxonomy.json").read_text(encoding="utf-8"))
    for facet, vocabulary in (("category", "categories"), ("domain", "domains")):
        rows = values(kb, f"select level, {facet}, id from heuristic_{vocabulary}")
        for level in ("pattern", "insight"):
            for value in taxonomy[vocabulary]:
                flags = ("--scope", f"{level}s", f"--{facet}", value, "--limit", "100000", "--json")
                found = sorted(hit["id"] for hit in json.loads(kb("search", *flags)[1]))
                assert sorted(row[2] for row in rows if row[:2] == (level, value)) == found, (level, value)


def test_a_category_or_a_domain_finds_the_same_rules_in_sql_as_in_search(root, full_kb):
    everywhere = {
        **pattern(),
        "id": "trust-local-validation",
        "domains": [],
        "categories": ["validation_strategy", "ensembling_stacking", "ensembling_stacking"],
    }
    write_json(root / "patterns" / "trust-local-validation.json", everywhere)
    edit_record(root, _set(["domains"], ["audio", "tabular", "audio"]))
    assert full_kb("validate")[0] == 0
    assert_the_heuristic_views_find_what_search_finds(full_kb)
    second_category = "select id from heuristic_categories where level = 'pattern' and category = 'ensembling_stacking'"
    assert sorted(values(full_kb, second_category)) == [(pattern()["id"],), ("trust-local-validation",)]
    another_domain = "select id from heuristic_domains where level = 'pattern' and domain = 'graph'"
    assert values(full_kb, another_domain) == [("trust-local-validation",)]


def test_the_repo_rules_are_the_same_in_sql_and_in_search(capsys, monkeypatch):
    loaded = kaggle_kb.load(REAL_ROOT, kaggle_kb.read_taxonomy(REAL_ROOT)[0])
    monkeypatch.setattr(kaggle_kb, "load", lambda root, vocab: loaded)  # the many commands below load it once
    assert_the_heuristic_views_find_what_search_finds(
        lambda *args: (kaggle_kb.main(list(args)), capsys.readouterr().out)
    )


HEURISTICS_WITH_TRAIT = (
    "select h.level, h.id from heuristics h join heuristic_competitions c on c.level = h.level and c.id = h.id "
    "join competition_facets f on f.slug = c.slug where f.facet = 'trait' and f.value = '{}' order by h.level, h.id"
)


def test_a_trait_finds_the_insights_and_the_patterns_of_its_competitions(root, full_kb):
    shifted = [("insight", "bird-audio-2024/i1"), ("pattern", pattern()["id"])]
    assert values(full_kb, HEURISTICS_WITH_TRAIT.format("train_test_shift")) == shifted
    assert values(full_kb, HEURISTICS_WITH_TRAIT.format("small_data")) == []

    edit_record(root, _set(["traits"], ["train_test_shift", "train_test_shift"]))
    assert values(full_kb, HEURISTICS_WITH_TRAIT.format("train_test_shift")) == shifted


def test_sql_leaves_out_an_invalid_record_and_warns(root, capsys, full_kb):
    edit_record(root, _set(["year"], "2024"))
    assert kaggle_kb.main(["--root", str(root), "sql", "select slug from competitions", "--json"]) == 0
    captured = capsys.readouterr()
    assert json.loads(captured.out) == [{"slug": "credit-tabular-2018"}]
    assert "skipped" in captured.err and "validate" in captured.err
    # A survey agent must not be sent to a competition whose record exists. `queue` does not offer it either.
    assert values(full_kb, "select status from queue where slug = 'bird-audio-2024'") == [("recorded",)]


@pytest.mark.parametrize(
    "statement",
    [
        "insert into patterns (id) values ('x')",
        "update insights set impact = 'x'",
        "delete from insights",
        "delete from insights returning id",
        "drop table insights",
        "alter table insights rename to x",
        "create table x (a)",
        "create temp table x (a)",
        "create view x as select 1",
        "attach 'attached.sqlite' as x",
        "vacuum into 'vacuumed.sqlite'",
        "pragma user_version = 9",
        "begin",
        "reindex",
        "selec 1",
        "select absent from insights",
        "select 1; select 2",
        "select 1; drop table insights",
        "select abs(-9223372036854775807 - 1)",
        "",
    ],
)
def test_sql_refuses_everything_but_one_reading_statement(root, capsys, monkeypatch, full_kb, statement):
    monkeypatch.chdir(root)
    before = sorted(root.rglob("*"))
    assert kaggle_kb.main(["--root", str(root), "sql", statement]) == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.startswith("statement: ")
    assert sorted(root.rglob("*")) == before


def test_sql_names_the_problem_that_sqlite_found(root, capsys, full_kb):
    def error(statement):
        kaggle_kb.main(["--root", str(root), "sql", statement])
        return capsys.readouterr().err

    assert "no such column: absent" in error("select absent from insights")
    assert "not authorized" in error("delete from insights")
    assert "sqlite_master" in error("select absent from insights")


def test_sql_prints_a_header_and_one_line_per_row(root, full_kb):
    edit_record(root, _set(["insights", 0, "impact"], "+0.02\tprivate\nLB"))
    statement = "select id, impact as\n'the\nimpact', null as empty from insights where slug = 'bird-audio-2024'"
    code, out = full_kb("sql", statement)
    assert code == 0
    assert out == "id\tthe impact\tempty\nbird-audio-2024/i1\t+0.02 private LB\t\n"
    assert full_kb("sql", "select id from insights where 0") == (0, "id\n")


NUMBERS = "with recursive n(i) as (select 1 union all select i + 1 from n where i < {}) select i from n order by i"


def test_sql_says_how_many_rows_it_cut_and_how_to_see_them(full_kb):
    numbers = NUMBERS
    lines = full_kb("sql", numbers.format(60))[1].splitlines()
    assert lines[:51] == ["i", *map(str, range(1, 51))]
    assert len(lines) == 52
    assert "10 more rows" in lines[-1] and "--limit 60" in lines[-1] and "--json" in lines[-1]

    assert full_kb("sql", numbers.format(60), "--limit", "60")[1].splitlines()[-1] == "60"
    assert full_kb("sql", numbers.format(50))[1].splitlines()[-1] == "50"
    assert "2 more rows" in full_kb("sql", numbers.format(3), "--limit", "1")[1].splitlines()[-1]


def test_sql_json_prints_every_row_unless_the_caller_sets_a_limit(root, capsys, full_kb):
    def run(*args):
        assert kaggle_kb.main(["--root", str(root), "sql", NUMBERS.format(60), "--json", *args]) == 0
        out, err = capsys.readouterr()
        return [row["i"] for row in json.loads(out)], err

    assert run() == (list(range(1, 61)), "")
    for enough in ("60", "10000000000"):
        assert run("--limit", enough) == (list(range(1, 61)), "")
    rows, err = run("--limit", "2")
    assert rows == [1, 2]
    assert len(err.splitlines()) == 1 and "58 more rows" in err and "--limit 60" in err


def test_sql_does_not_hold_the_rows_that_it_does_not_print(full_kb):
    tracemalloc.start()
    try:
        code, out = full_kb("sql", NUMBERS.format(200_000).replace(" order by i", ""), "--limit", "1")
        peak = tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()
    assert code == 0 and "199999 more rows" in out
    assert peak < 200_000 * 20  # a row of one number takes over 80 bytes


@pytest.fixture
def small_sizes(monkeypatch):
    """Charge 7 for a row and 3 for a cell, and return a function that sets the most that a result may hold."""
    monkeypatch.setattr(kaggle_kb, "ROW_SIZE", 7)
    monkeypatch.setattr(kaggle_kb, "CELL_SIZE", 3)
    return lambda most: monkeypatch.setattr(kaggle_kb, "RESULT_SIZE", most)


SIXTY_NUMBERS = 60 * (7 + 3) + 9 + 51 * 2  # the numbers from 1 to 60 have 9 + 51 * 2 digits


@pytest.mark.parametrize("args", [("--limit", "60"), ("--json",), ("--json", "--limit", "10000000000")])
@pytest.mark.parametrize(
    "columns, size, names",
    [
        ("i", SIXTY_NUMBERS, 1),
        ("'' as a", 60 * (7 + 3), 1),
        ("'' as a, '' as b, '' as c, '' as d", 60 * (7 + 4 * 3), 4),
        ("'four' as a", 60 * (7 + 3 + 4), 1),
        ("'' as {}, '' as b".format("a" * 500), 60 * (7 + 2 * 3), 501),
    ],
    ids=["number", "empty", "four-empty", "text", "long-name"],
)
def test_sql_refuses_a_result_that_is_too_large_to_print(
    root, capsys, full_kb, small_sizes, args, columns, size, names
):
    if "--json" in args:
        size += 60 * names  # JSON repeats the column names on every row

    def run(statement, most):
        small_sizes(most)
        code = kaggle_kb.main(["--root", str(root), "sql", statement, *args])
        return code, *capsys.readouterr()

    sixty = NUMBERS.format(60).replace("select i from", f"select {columns} from")
    code, out, err = run(sixty, size)
    assert (code, err) == (0, "")
    assert len(json.loads(out) if "--json" in args else out.splitlines()[1:]) == 60

    # The time limit has its own message, so this one shows that the endless statement stopped at the size.
    for statement in (sixty, ENDLESS.format(columns.replace("i", "n"))):
        code, out, err = run(statement, size - 1)
        assert (code, out) == (2, "")
        assert len(err.splitlines()) == 1 and "too large to print" in err and "one short column" in err
        assert all(way in err for way in ("LIMIT", "fewer columns", "build-db"))


@pytest.mark.parametrize("args", [("--limit", "200000"), ("--json",)])
def test_the_message_about_a_large_result_and_the_readme_give_the_real_bound(root, capsys, full_kb, args):
    assert full_kb("sql", NUMBERS.format(95_000), *args)[0] == 0
    assert kaggle_kb.main(["--root", str(root), "sql", NUMBERS.format(105_000), *args]) == 2
    assert "about 100,000 rows of one short column" in capsys.readouterr().err
    for path in (REAL_ROOT / "README.md", REPO / "docs" / "kaggle_kb.md"):
        (sentence,) = [part for part in path.read_text(encoding="utf-8").split("。") if "短い値1列" in part]
        assert "約 10 万行" in sentence and "MB" not in sentence


@pytest.mark.parametrize("args", [("--limit", "10000000000"), ("--json",)])
def test_sql_refuses_endless_rows_of_null(root, capsys, full_kb, small_sizes, args):
    small_sizes(60 * (7 + 3))
    assert kaggle_kb.main(["--root", str(root), "sql", ENDLESS.format("null as a"), *args]) == 2
    captured = capsys.readouterr()
    assert captured.out == "" and "too large to print" in captured.err


def test_sql_counts_a_value_that_is_longer_than_the_largest_result(full_kb):
    # 再発防止: 値の長さを SQLite の側で制限すると、3.51.0 の printf() はエラーにせず NULL を返し、count が 0 になった
    assert full_kb("sql", "select count(printf('%020000001d', 1)) as n") == (0, "n\n1\n")


@pytest.mark.parametrize("args", [(), ("--json",)])
def test_sql_says_that_sqlite_refused_a_value_that_is_too_long_for_it(root, capsys, full_kb, args):
    # No build of SQLite takes more than 2**31 - 1 bytes. zeroblob() is refused before it takes any memory.
    assert kaggle_kb.main(["--root", str(root), "sql", "select length(zeroblob(3000000000)) as n", *args]) == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert len(captured.err.splitlines()) == 1
    assert "SQLite refused a value or a row" in captured.err and "fewer or shorter columns" in captured.err
    assert "20,000,000" not in captured.err


@pytest.mark.parametrize("args", [(), ("--json",)])
def test_sql_refuses_a_statement_that_utf8_cannot_store(root, capsys, full_kb, args):
    assert kaggle_kb.main(["--root", str(root), "sql", "select '\udcff' as a", *args]) == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert len(captured.err.splitlines()) == 1
    assert captured.err.startswith("statement: ") and "UTF-8" in captured.err


@pytest.mark.parametrize("args", [(), ("--json",)])
def test_sql_does_not_count_the_rows_that_it_does_not_print_as_too_large(root, capsys, full_kb, small_sizes, args):
    small_sizes(2 * (7 + 3 + 1 + ("--json" in args)))  # JSON repeats the column name, which has 1 character
    assert kaggle_kb.main(["--root", str(root), "sql", NUMBERS.format(60), "--limit", "2", *args]) == 0
    captured = capsys.readouterr()
    assert "58 more rows" in captured.out + captured.err


@pytest.mark.parametrize("statement", ["select 1e999 as n", "select 1 as n union all select -1e999"])
def test_sql_json_refuses_a_number_that_json_does_not_have(root, capsys, full_kb, statement):
    assert kaggle_kb.main(["--root", str(root), "sql", statement, "--json"]) == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "infinite" in captured.err and "--json" in captured.err
    assert full_kb("sql", statement)[0] == 0


@pytest.mark.parametrize("args", [("sql", "select 1"), ("sql", "select absent"), ("build-db",)])
def test_a_command_closes_the_database_that_it_opened(root, full_kb, args):
    done = run_tool(root, *args, python=(sys.executable, "-W", "always::ResourceWarning"))
    assert "Traceback" not in done.stderr
    assert "unclosed" not in done.stderr


ENDLESS = "with recursive t(n) as (select 1 union all select n + 1 from t) select {} from t"


@pytest.mark.parametrize(
    "args", [(ENDLESS.format("count(*)"),), (ENDLESS.format("n"),), (ENDLESS.format("n"), "--json")]
)
def test_sql_stops_a_statement_that_has_no_end(root, capsys, monkeypatch, full_kb, args):
    monkeypatch.setattr(kaggle_kb, "STATEMENT_SECONDS", 0.2)
    monkeypatch.setattr(kaggle_kb, "RESULT_SIZE", 10**9)  # a fast machine reaches the real one before the time limit
    started = time.monotonic()
    assert kaggle_kb.main(["--root", str(root), "sql", *args]) == 2
    assert time.monotonic() - started < 10
    captured = capsys.readouterr()
    assert captured.out == ""
    assert len(captured.err.splitlines()) == 1 and "0.2 seconds" in captured.err


@pytest.mark.skipif(os.name != "posix", reason="another program cannot send Ctrl-C to one process on Windows")
def test_ctrl_c_stops_a_statement_that_has_no_end(root, two_competitions):
    command = [sys.executable, str(REPO / "tools" / "kaggle_kb.py"), "--root", str(root), "sql"]
    process = subprocess.Popen(
        [*command, ENDLESS.format("count(*)")],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        # A test run in the background ignores SIGINT, and its children would inherit that.
        preexec_fn=lambda: signal.signal(signal.SIGINT, signal.SIG_DFL),
    )
    with process:
        try:
            assert "index.jsonl is missing" in process.stderr.readline()  # sql prints this before it starts
            time.sleep(1)
            process.send_signal(signal.SIGINT)
            out, err = process.communicate(timeout=10)
        finally:
            process.kill()
    assert (process.returncode, out) == (130, "")
    assert len(err.splitlines()) == 1 and "Ctrl-C" in err


@pytest.mark.parametrize("flags", [(), ("--json",)])
@pytest.mark.parametrize("limit", ["0", "-1", "many", str(sys.maxsize + 1), "9" * 5000])
def test_sql_rejects_a_limit_that_is_not_a_possible_number_of_rows(root, capsys, full_kb, limit, flags):
    with pytest.raises(SystemExit) as excinfo:
        full_kb("sql", "select 1", "--limit", limit, *flags)
    assert excinfo.value.code == 2
    captured = capsys.readouterr()
    assert captured.out == "" and "--limit" in captured.err and str(sys.maxsize) in captured.err


@pytest.mark.parametrize("limit", ["1", str(sys.maxsize)])
def test_sql_accepts_the_smallest_and_the_largest_limit(full_kb, limit):
    assert full_kb("sql", "select 7 as n", "--limit", limit) == (0, "n\n7\n")
    assert json.loads(full_kb("sql", "select 7 as n", "--limit", limit, "--json")[1]) == [{"n": 7}]


def test_sql_json_keeps_null_and_prints_an_empty_list(full_kb):
    assert select(full_kb, "select null as empty, 1 as one, x'00' as bytes") == [
        {"empty": None, "one": 1, "bytes": "b'\\x00'"}
    ]
    assert select(full_kb, "select id from insights where 0") == []


@pytest.mark.parametrize("columns", ["id, id", "id, title as ID"])
def test_sql_json_refuses_two_columns_with_one_name(root, capsys, full_kb, columns):
    assert kaggle_kb.main(["--root", str(root), "sql", f"select {columns} from insights", "--json"]) == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "id" in captured.err and "AS" in captured.err
    assert full_kb("sql", f"select {columns} from insights")[0] == 0


def test_write_ups_counts_the_different_ranks_that_have_one(root, full_kb):
    ranks = {
        "repeated": ["1", "1", "1"],
        "with-words": ["1", "2", "13", "all solutions"],
        "padded": ["1", "01", "10"],
        "other-digits": ["1", "01", "\uff11", "\u0660\u0661"],  # a fullwidth 1, and 01 in Arabic-Indic digits
        "endless": ["9" * 5000, "1"],  # int() refuses a text of more than 4300 digits on Python 3.11 and later
        "unknown": ["?"],
        "none": [],
    }
    rows = [index_row(number, slug, solution_ranks=listed) for number, (slug, listed) in enumerate(ranks.items(), 1)]
    (root / "queue" / "index.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))
    assert full_kb("validate")[0] == 0
    counted = dict(values(full_kb, "select slug, write_ups from queue"))
    assert counted == {
        "repeated": 1,
        "with-words": 3,
        "padded": 2,
        "other-digits": 1,
        "endless": 2,
        "unknown": 0,
        "none": 0,
    }


def test_the_database_queues_the_competitions_that_queue_offers(root, full_kb):
    def queued():
        offered = [row["slug"] for row in json.loads(full_kb("queue", "--json")[1])]
        assert values(full_kb, "select slug from queue where status = 'queued'") == [(slug,) for slug in offered]
        return offered

    assert queued() == ["comp-c"]
    (root / "competitions" / "comp-c.json").write_text("a record that is being written")
    assert queued() == []


def drop_optional_keys(schema, record, vocab):
    """Drop each key, at any depth, that the schema accepts the record without. Returns the names of those keys."""
    dropped = set()

    def visit(part):
        for key in list(part) if isinstance(part, dict) else ():
            value = part.pop(key)
            errors = []
            schema(record, "", vocab, errors)
            if errors:
                part[key] = value
                visit(value)
            else:
                dropped.add(key)
        for item in part if isinstance(part, list) else ():
            visit(item)

    visit(record)
    return dropped


def test_a_record_without_its_optional_keys_does_not_break_the_database(root, full_kb):
    edit_checks(root / "verification" / "bird-audio-2024.json", verdict="unverifiable", url=None)
    vocab = json.loads((root / "taxonomy.json").read_text(encoding="utf-8"))
    dropped = set()
    for folder, schema in (("competitions", kaggle_kb.COMPETITION), ("patterns", kaggle_kb.PATTERN)):
        for path in sorted((root / folder).glob("*.json")):
            record = json.loads(path.read_text())
            dropped |= drop_optional_keys(schema, record, vocab)
            write_json(path, record)
    index = root / "queue" / "index.jsonl"
    rows = [json.loads(line) for line in index.read_text().splitlines()]
    for row in rows:
        dropped |= drop_optional_keys(kaggle_kb.QUEUE_ROW, row, vocab)
    index.write_text("".join(json.dumps(row) + "\n" for row in rows))
    assert {"what_didnt_work", "stack", "note", "metric", "desc", "prize", "yml_offset"} <= dropped
    assert full_kb("validate")[0] == 0

    assert values(full_kb, "select slug, metric from queue order by slug") == [
        ("bird-audio-2024", None),
        ("comp-b", None),
        ("comp-c", None),
    ]
    assert full_kb("build-db")[0] == 0


def read_file(path, statement):
    with closing(sqlite3.connect(path)) as database:
        return database.execute(statement).fetchall()


def test_build_db_writes_the_database_that_sql_queries(root, full_kb):
    code, out = full_kb("build-db")
    assert code == 0
    path = root / "kaggle_kb.sqlite"
    assert out.splitlines() == [
        f"wrote {path.resolve()}: 2 competitions, 2 solutions, 3 insights, 1 patterns, 4 heuristics"
    ]
    names = [name for (name,) in values(full_kb, "select name from sqlite_master where type in ('table', 'view')")]
    assert {"heuristics", "heuristic_competitions", "competitions", "queue"} < set(names)
    for name in names:
        assert Counter(read_file(path, f"select * from {name}")) == Counter(values(full_kb, f"select * from {name}"))


def test_build_db_again_replaces_its_own_file_with_the_current_records(root, full_kb, tmp_path_factory):
    path = tmp_path_factory.mktemp("elsewhere") / "kb.db"
    assert full_kb("build-db", "--out", str(path))[0] == 0
    edit_record(root, _set(["title"], "Bird Audio 2024 renamed"))
    assert full_kb("build-db", "--out", str(path))[0] == 0
    title = "select title from competitions where slug = 'bird-audio-2024'"
    assert read_file(path, title) == [("Bird Audio 2024 renamed",)]
    assert [entry.name for entry in path.parent.iterdir()] == ["kb.db"]


SKIPPED = "select file, problem from skipped_files order by file"
NO_QUEUE = "missing, so there is no survey queue. Restore it from git"


HALF_A_CHARACTER = "half of a character \ud800"  # json.dumps writes it as an escape, so the file itself is valid UTF-8


@pytest.mark.parametrize(
    "file, keys, value, named_in_error",
    [
        ("competitions/bird-audio-2024.json", ["title"], HALF_A_CHARACTER, "title"),
        ("competitions/bird-audio-2024.json", ["url"], "https://example.com/\udfff", "url"),
        ("competitions/bird-audio-2024.json", ["solutions", 0, "stack", 1], HALF_A_CHARACTER, "solutions[0].stack[1]"),
        ("competitions/bird-audio-2024.json", ["insights", 0, "category"], HALF_A_CHARACTER, "insights[0].category"),
        ("competitions/bird-audio-2024.json", ["\ud800"], "no schema has this key", "\\ud800"),
        ("patterns/adapt-to-test-domain-with-pseudo-labels.json", ["statement"], 9 * HALF_A_CHARACTER, "statement"),
        ("verification/bird-audio-2024.json", ["checks", 0, "note"], HALF_A_CHARACTER, "checks[0].note"),
        ("queue/index.jsonl", ["title"], HALF_A_CHARACTER, "line 1.title"),
        ("queue/index.jsonl", ["desc"], HALF_A_CHARACTER, "line 1.desc"),
        ("queue/blocked.jsonl", ["reason"], HALF_A_CHARACTER, "line 1.reason"),
    ],
    ids=lambda value: ascii(value) if isinstance(value, str) and len(value) < 60 else "",
)
def test_a_text_that_utf8_cannot_store_makes_its_file_invalid(root, full_kb, file, keys, value, named_in_error):
    path = root / file
    lines = [path.read_text()] if path.suffix == ".json" else path.read_text().splitlines()
    content = json.loads(lines[0])
    _set(keys, value)(content)
    path.write_text("\n".join([json.dumps(content), *lines[1:]]))

    code, out = full_kb("validate")
    assert code == 1
    assert f"{path}: {named_in_error}: " in out
    assert file in [name for name, _ in values(full_kb, SKIPPED)]
    assert full_kb("build-db")[0] == 1


@pytest.mark.parametrize("edit", [_set(["traits", "small_data"], HALF_A_CHARACTER), _set(["traits", "\ud800"], "x")])
def test_a_taxonomy_that_utf8_cannot_store_is_reported(root, capsys, edit):
    taxonomy = json.loads((root / "taxonomy.json").read_text(encoding="utf-8"))
    edit(taxonomy)
    write_json(root / "taxonomy.json", taxonomy)
    assert kaggle_kb.main(["--root", str(root), "sql", "select 1"]) == 2
    captured = capsys.readouterr()
    assert captured.out == "" and "taxonomy.json: traits: " in captured.err


@pytest.mark.parametrize(
    "name, table", [("index.jsonl", "queue"), ("blocked.jsonl", "queue where blocked_reason > ''")]
)
def test_a_queue_line_that_is_not_utf8_is_an_error_of_its_file(root, full_kb, name, table):
    path = root / "queue" / name
    rows = values(full_kb, f"select count(*) from {table}")
    path.write_bytes(b'{"slug": "caf\xe9"}\n' + path.read_bytes())
    code, out = full_kb("validate")
    assert code == 1
    assert f"{path}: line 1: " in out and "utf-8" in out
    assert [file for file, _ in values(full_kb, SKIPPED)] == [f"queue/{name}"]
    assert values(full_kb, f"select count(*) from {table}") == rows
    assert full_kb("search", "pseudo labels")[0] == 0
    assert full_kb("build-db")[0] == 1


def _in_another_encoding(path):
    path.write_bytes(path.read_text().encode("utf-16"))


def _a_folder_in_its_place(path):
    path.unlink()
    path.mkdir()


@pytest.mark.parametrize("damage", [_in_another_encoding, _a_folder_in_its_place])
def test_a_queue_file_that_cannot_be_read_at_all_is_an_error_of_that_file(root, full_kb, damage):
    path = root / "queue" / "index.jsonl"
    damage(path)
    code, out = full_kb("validate")
    assert code == 1
    assert {line.split(": ")[0] for line in out.splitlines()[:-1]} == {str(path)}
    assert [file for file, _ in values(full_kb, SKIPPED)] == ["queue/index.jsonl"]
    assert full_kb("build-db")[0] == 1


def _a_bad_line_at_its_end(path):
    path.write_bytes(path.read_bytes() + b'{"slug": "caf\xe9"}\n')


def _its_first_line_twice(path):
    path.write_text(path.read_text() + path.read_text().splitlines()[0] + "\n")


@pytest.mark.parametrize("name", ["index.jsonl", "blocked.jsonl"])
@pytest.mark.parametrize(
    "damage", [_in_another_encoding, _a_folder_in_its_place, _a_bad_line_at_its_end, _its_first_line_twice]
)
def test_queue_offers_nothing_while_a_queue_file_has_an_error(root, capsys, full_kb, name, damage):
    # 再発防止: 読めない index.jsonl は空の一覧になり、読めない blocked.jsonl は除外したコンペを候補に戻していた
    assert [row["slug"] for row in json.loads(full_kb("queue", "--json")[1])] == ["comp-c"]
    path = root / "queue" / name
    damage(path)
    ((_, problem),) = values(full_kb, SKIPPED)
    assert kaggle_kb.main(["--root", str(root), "queue", "--json"]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert f"skipped all or part of {path}: {problem}" in captured.err.splitlines()


def test_seal_keeps_a_file_that_it_could_not_write_back(root, full_kb):
    path = root / "verification" / "bird-audio-2024.json"
    verification = json.loads(path.read_text())
    verification["checks"][0]["note"] = HALF_A_CHARACTER
    write_json(path, verification)
    before = path.read_text()
    code, out = full_kb("seal", str(path))
    assert (code, path.read_text()) == (1, before)
    assert "checks[0].note" in out


def test_build_db_keeps_the_valid_records_and_exits_non_zero_when_it_skipped_one(root, full_kb):
    assert values(full_kb, SKIPPED) == []
    edit_record(root, _set(["year"], "2024"))
    code, out = full_kb("build-db")
    assert code == 1
    assert "competitions/bird-audio-2024.json" in out
    path = root / "kaggle_kb.sqlite"
    assert read_file(path, "select slug from competitions") == [("credit-tabular-2018",)]
    # The checks of this competition go with its record.
    assert [file for file, _ in read_file(path, SKIPPED)] == [
        "competitions/bird-audio-2024.json",
        "patterns/adapt-to-test-domain-with-pseudo-labels.json",
        "verification/bird-audio-2024.json",
    ]


def test_skipped_files_names_a_file_whose_valid_part_is_in_the_database(root, capsys, full_kb):
    path = root / "verification" / "bird-audio-2024.json"
    verification = json.loads(path.read_text())
    verification["checks"] += [check(insight_id="bird-audio-2024/i7"), check(insight_id="bird-audio-2024/i8")]
    write_json(path, verification)
    with (root / "queue" / "index.jsonl").open("a") as file:
        file.write("not json\n")
    first_problem = {}
    for line in full_kb("validate")[1].splitlines():
        name, _, problem = line.partition(": ")
        if name.startswith(str(root)):
            first_problem.setdefault(Path(name).relative_to(root).as_posix(), problem)
    assert sorted(first_problem) == ["queue/index.jsonl", "verification/bird-audio-2024.json"]

    assert values(full_kb, SKIPPED) == sorted(first_problem.items())
    assert values(full_kb, "select verdict from insights where id = 'bird-audio-2024/i1'") == [("supported",)]
    assert values(full_kb, "select count(*) from queue") == [(3,)]
    code, out = full_kb("build-db")
    assert code == 1
    for name, problem in first_problem.items():
        assert any("part of" in line and name in line and problem in line for line in out.splitlines())


def test_a_missing_queue_file_is_not_shown_as_an_empty_queue_by_the_database(root, capsys, full_kb):
    index = root / "queue" / "index.jsonl"
    index.unlink()
    capsys.readouterr()

    def run(*args):
        code = kaggle_kb.main(["--root", str(root), *args])
        return code, *capsys.readouterr()

    code, out, err = run("sql", "select count(*) as rows from queue")
    assert (code, out) == (0, "rows\n0\n")
    assert err == run("queue")[2] and "index.jsonl" in err
    assert values(full_kb, SKIPPED) == [("queue/index.jsonl", NO_QUEUE)]

    code, out, _ = run("build-db")
    assert code == 1
    assert any("queue/index.jsonl" in line and NO_QUEUE in line for line in out.splitlines())
    assert read_file(root / "kaggle_kb.sqlite", SKIPPED) == [("queue/index.jsonl", NO_QUEUE)]
    assert read_file(root / "kaggle_kb.sqlite", "select count(*) from competitions") == [(2,)]

    index.write_text("")
    assert run("sql", "select count(*) as rows from queue") == (0, "rows\n0\n", "")
    assert values(full_kb, SKIPPED) == []
    assert run("build-db")[0] == 0


def _add_a_record(root):
    write_json(root / "competitions" / "comp-c.json", competition("comp-c"))


def _remove_a_record(root):
    (root / "competitions" / "bird-audio-2024.json").unlink()


def _remove_the_queue(root):
    (root / "queue" / "index.jsonl").unlink()


def _restore_the_queue(root):
    (root / "queue" / "index.jsonl").write_text(json.dumps(index_row(1, "comp-d")) + "\n")


@pytest.mark.parametrize(
    "before, after",
    [
        (None, _add_a_record),
        (None, _remove_a_record),
        (None, _remove_the_queue),
        (_remove_the_queue, _restore_the_queue),
    ],
    ids=["record-added", "record-removed", "queue-removed", "queue-restored"],
)
@pytest.mark.parametrize(
    "args",
    [
        ("queue", "--json"),
        ("stats", "--json"),
        ("sql", "select slug, status from queue order by slug"),
        ("sql", SKIPPED),
        ("build-db",),
        ("search", "--slug", "comp-c"),
    ],
    ids=["queue", "stats", "sql-queue", "sql-skipped-files", "build-db", "search"],
)
def test_a_command_describes_the_files_as_it_loaded_them(root, capsys, monkeypatch, full_kb, args, before, after):
    """Other agents write records while a command runs. Its answer, its warnings, and its exit code show one state."""
    if before:
        before(root)
    path = root / "kaggle_kb.sqlite"

    def result():
        capsys.readouterr()
        try:
            code = kaggle_kb.main(["--root", str(root), *args])
        except SystemExit as exc:
            code = exc.code
        if not path.exists():
            return code, *capsys.readouterr()
        with closing(sqlite3.connect(path)) as database:
            return code, *capsys.readouterr(), list(database.iterdump())

    expected = result()
    load = kaggle_kb.load

    def load_and_let_another_agent_write(*state):
        kb = load(*state)
        after(root)
        return kb

    monkeypatch.setattr(kaggle_kb, "load", load_and_let_another_agent_write)
    assert result() == expected


def _text_file(path):
    path.write_text("notes that nobody else has")


def _empty_file(path):
    path.touch()


def _database_of_another_program(path):
    with closing(sqlite3.connect(path)) as database:
        database.execute("create table notes (text)")


def _own_database_with_uncommitted_leftovers(path):
    assert kaggle_kb.main(["--root", str(REAL_ROOT), "build-db", "--out", str(path)]) == 0
    path.with_name(f"{path.name}-wal").write_bytes(b"pages that are not in the main file yet")


def _folder(path):
    path.mkdir()


def contents(folder):
    return {path: path.read_bytes() if path.is_file() else None for path in folder.rglob("*")}


@pytest.mark.parametrize(
    "occupy",
    [_text_file, _empty_file, _database_of_another_program, _own_database_with_uncommitted_leftovers, _folder],
)
def test_build_db_does_not_replace_a_file_that_it_does_not_own(root, capsys, tmp_path_factory, full_kb, occupy):
    folder = tmp_path_factory.mktemp("elsewhere")
    path = folder / "target.sqlite"
    occupy(path)
    before = contents(folder)
    capsys.readouterr()
    assert kaggle_kb.main(["--root", str(root), "build-db", "--out", str(path)]) == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "--out" in captured.err and "target.sqlite" in captured.err
    assert contents(folder) == before


def _journal_beside(path):
    path.with_name(f"{path.name}-journal").write_bytes(b"pages of a change that is not finished")


@pytest.mark.parametrize("built_before, occupy", [(False, _text_file), (True, _text_file), (True, _journal_beside)])
def test_build_db_checks_the_target_again_after_it_wrote_the_new_file(
    root, capsys, monkeypatch, tmp_path_factory, full_kb, built_before, occupy
):
    folder = tmp_path_factory.mktemp("elsewhere")
    path = folder / "target.sqlite"
    if built_before:
        assert full_kb("build-db", "--out", str(path))[0] == 0
    connect = sqlite3.connect
    expected = {}

    def connect_while_another_program_works(database, *args, **options):
        """Stand in for a program that writes beside or over the target while build-db writes its temporary file."""
        if database != ":memory:":
            occupy(path)
            expected.update(contents(folder))
        return connect(database, *args, **options)

    monkeypatch.setattr(sqlite3, "connect", connect_while_another_program_works)
    capsys.readouterr()
    assert kaggle_kb.main(["--root", str(root), "build-db", "--out", str(path)]) == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "--out" in captured.err and "target.sqlite" in captured.err
    assert contents(folder) == expected != {}


def test_build_db_does_not_create_a_missing_folder(root, capsys, full_kb):
    path = root / "no-such-folder" / "kb.sqlite"
    assert kaggle_kb.main(["--root", str(root), "build-db", "--out", str(path)]) == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "--out" in captured.err and "no-such-folder" in captured.err
    assert not path.parent.exists()


def test_build_db_writes_through_a_link_and_keeps_the_link(root, full_kb, tmp_path_factory):
    folder = tmp_path_factory.mktemp("elsewhere")
    link, target = folder / "link.sqlite", folder / "target.sqlite"
    link.symlink_to(target)
    assert full_kb("build-db", "--out", str(link))[0] == 0
    assert link.is_symlink()
    assert read_file(target, "select count(*) from competitions") == [(2,)]


def test_a_write_that_fails_leaves_the_old_database_and_no_other_file(capsys, full_kb, tmp_path_factory):
    resource = pytest.importorskip("resource")
    path = tmp_path_factory.mktemp("elsewhere") / "kb.sqlite"
    assert full_kb("build-db", "--out", str(path))[0] == 0
    before = contents(path.parent)
    soft, hard = resource.getrlimit(resource.RLIMIT_FSIZE)
    resource.setrlimit(resource.RLIMIT_FSIZE, (65536, hard))
    try:
        # SQLite leaves its journal behind only when a large database fails, so this builds the repo knowledge base.
        code = kaggle_kb.main(["--root", str(REAL_ROOT), "build-db", "--out", str(path)])
    finally:
        resource.setrlimit(resource.RLIMIT_FSIZE, (soft, hard))
    captured = capsys.readouterr()
    assert code == 2
    assert captured.out == ""
    assert "--out" in captured.err and "kb.sqlite" in captured.err
    assert contents(path.parent) == before


def test_validate_and_index_ignore_a_database_in_the_root(root, full_kb):
    listed = {args: full_kb(*args) for args in (("validate",), ("index",), ("index", "--list-files"))}
    assert full_kb("build-db")[0] == 0
    assert (root / "kaggle_kb.sqlite").is_file()
    assert {args: full_kb(*args) for args in listed} == listed
    assert full_kb("index", "--check")[0] == 0


def test_git_ignores_the_database_and_a_leftover_of_an_interrupted_build():
    names = ("kaggle_kb.sqlite", ".0f3a-kaggle_kb.sqlite")
    paths = [str(REAL_ROOT / f"{name}{ending}") for name in names for ending in ("", "-journal", "-wal", "-shm")]
    done = subprocess.run(["git", "check-ignore", *paths], cwd=REPO, capture_output=True, text=True)
    assert done.stdout.splitlines() == paths, done.stderr


DATABASE_DOCUMENTS = [REAL_ROOT / "README.md", REPO / ".claude" / "skills" / "kaggle-kb" / "SKILL.md"]


# What a reader needs to see in a row before the rule in it becomes a hypothesis.
SIGNS_OF_TRUST = {"categories", "verdict", "evidence_level", "contrast_basis"}


def sql_commands(path):
    """The arguments of each `sql` command that a document prints."""
    return [
        shlex.split(line)[2:]
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.startswith("python3 tools/kaggle_kb.py sql ")
    ]


@pytest.mark.parametrize("path", DATABASE_DOCUMENTS, ids=lambda path: path.name)
def test_every_sql_statement_in_a_document_finds_rows_and_shows_how_far_to_trust_a_rule(path, capsys):
    commands = sql_commands(path)
    of_heuristics = [command for command in commands if " heuristics" in command[1]]
    assert len(of_heuristics) >= 4
    assert any("select * from heuristics where id = " in command[1] for command in of_heuristics)
    for command in commands:
        assert kaggle_kb.main(command) == 0, command
        out = capsys.readouterr().out
        if "--json" in command:
            rows = json.loads(out)
            columns = [name for row in rows[:1] for name in row]
        else:
            header, *rows = out.splitlines()
            columns = header.split("\t")
        assert rows, command
        if command in of_heuristics:
            assert SIGNS_OF_TRUST <= set(columns), command
        if "c.category = " in command[1]:  # field_did is empty for a pattern, so its warning needs its own column
            assert {"anti_pattern", "field_did"} <= set(columns), command


@pytest.mark.parametrize("path", DATABASE_DOCUMENTS, ids=lambda path: path.name)
def test_an_order_in_a_document_puts_no_two_rows_in_the_same_place(path, capsys):
    """Among rows in the same place, a LIMIT would let SQLite choose which ones to print."""
    ordered = [command[1] for command in sql_commands(path) if " order by " in command[1]]
    assert len(ordered) >= 3
    for statement in ordered:
        assert kaggle_kb.main(["sql", statement, "--json"]) == 0
        rows = json.loads(capsys.readouterr().out)
        terms = statement.split(" order by ")[1].split(", ")
        columns = [term.split()[0].split(".")[-1] for term in terms]
        assert Counter(tuple(row[column] for column in columns) for row in rows).most_common(1)[0][1] == 1, statement


def test_the_readme_names_every_table_and_view(full_kb):
    readme = (REAL_ROOT / "README.md").read_text(encoding="utf-8")
    names = [name for (name,) in values(full_kb, "select name from sqlite_master where type in ('table', 'view')")]
    assert len(names) > 0
    assert [name for name in names if f"`{name}`" not in readme] == []
