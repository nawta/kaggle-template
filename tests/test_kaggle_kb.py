"""Behavior tests for tools/kaggle_kb.py, driven through its CLI entry point.

Design doc: docs/kaggle_kb.md
"""

import copy
import importlib.util
import json
import os
import shutil
import subprocess
import sys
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
        "evidence": [],
        "tags": ["domain shift"],
    }


def test_patterns_are_searchable_and_report_their_support(root, kb, two_competitions):
    write_json(root / "patterns" / "adapt-to-test-domain-with-pseudo-labels.json", pattern())
    assert kb("validate")[0] == 0
    hits = json.loads(kb("search", "test domain", "--scope", "patterns", "--json")[1])
    assert hits[0]["id"] == "adapt-to-test-domain-with-pseudo-labels"
    assert hits[0]["n_supporting_competitions"] == 1
    assert json.loads(kb("search", "--scope", "patterns", "--domain", "tabular", "--json")[1]) == []


def test_pattern_citing_a_missing_insight_fails_validation(root, kb, two_competitions):
    bad = pattern()
    bad["supporting_insights"] = ["bird-audio-2024/i7"]
    write_json(root / "patterns" / f"{bad['id']}.json", bad)
    code, out = kb("validate")
    assert code == 1
    assert "bird-audio-2024/i7" in out


def test_pattern_without_any_support_fails_validation(root, kb, two_competitions):
    bad = pattern()
    bad["supporting_insights"] = []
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
        _set(["insights", 0, "ranks"], [2]),
        _set(["insights", 0, "winners_did"], "Rank 1 trained on pseudo labels from a much larger teacher ensemble."),
        _set(["insights", 0, "evidence", 0, "note"], "Another section"),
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

    edit_record(root, rank_975)
    code, out = kb("validate")
    assert code == 1
    assert "solutions[0].rank" in out
    edit_record(root, _set(["n_teams"], None))
    assert kb("validate")[0] == 0


def test_a_solution_of_unknown_rank_is_valid(root, kb, two_competitions):
    edit_record(root, lambda rec: rec["solutions"][0].update(id="bird-audio-2024/u1", rank=None))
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
            tags=[word for word, count in zip(words, ordered, strict=True) for _ in range(count)],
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
    old = (_python39(),)
    for args in (("seal", str(write_checks())), ("index",), ("validate",), ("search", "pseudo labels", "--json")):
        done = run_tool(root, *args, python=old)
        assert done.returncode == 0, done.stderr
    assert json.loads(done.stdout)[0]["id"] == "bird-audio-2024/i1"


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
