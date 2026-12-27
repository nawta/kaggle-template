"""Behavior tests for tools/kaggle_kb.py, driven through its CLI entry point.

Design doc: docs/kaggle_kb.md
"""

import copy
import importlib.util
import json
import shutil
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
