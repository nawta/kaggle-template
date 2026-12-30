"""Behavior tests for tools/kb_saturation.py: what each indicator counts, and when the command refuses to print a table.

Design doc: docs/kaggle_kb_saturation.md
"""

import importlib.util
import json
import shutil
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest
from test_kaggle_kb import competition, pattern, tabular_competition, write_json

REPO = Path(__file__).resolve().parent.parent
REAL_ROOT = REPO / "survey" / "kaggle_kb"

_spec = importlib.util.spec_from_file_location("kb_saturation", REPO / "tools" / "kb_saturation.py")
kb_saturation = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = kb_saturation
_spec.loader.exec_module(kb_saturation)

Insight, View, Wave = kb_saturation.Insight, kb_saturation.View, kb_saturation.Wave


def wave(*slugs, updated=True, created=()):
    return Wave(competitions=list(slugs), patterns_updated=updated, created_patterns=list(created))


def view(waves, insights, patterns, stacks=None):
    """A knowledge base as plain data. `insights` maps an id to whether it is checked; the slug is before the slash."""
    return View(
        waves=waves,
        insights={key: Insight(slug=key.split("/")[0], checked=checked) for key, checked in insights.items()},
        patterns=patterns,
        stacks=stacks or {},
    )


def three_waves(patterns, extra=None, last=None):
    insights = {"a/i1": True, "a/i2": True, "b/i1": True, "c/i1": True, **(extra or {})}
    return view([wave("a"), wave("b"), last or wave("c")], insights, patterns)


def test_a_rule_counts_in_the_wave_that_brings_its_second_competition():
    rows = kb_saturation.indicators(
        three_waves(
            {
                "spans-first-and-last": ["a/i1", "c/i1"],
                "twice-in-one-competition-then-a-second": ["a/i1", "a/i2", "b/i1"],
                "one-competition-only": ["c/i1"],
            }
        )
    )
    assert [row.new_rules for row in rows] == [0, 1, 1]
    assert [row.competitions for row in rows] == [1, 1, 1]


def test_only_checked_citations_count_towards_the_two_competitions_of_a_rule():
    rows = kb_saturation.indicators(
        three_waves({"second-citation-is-unchecked": ["a/i1", "b/i2"]}, extra={"b/i2": False})
    )
    assert [row.new_rules for row in rows] == [0, 0, 0]


def test_checked_insights_split_by_whether_their_rule_was_known_before_the_wave():
    rows = kb_saturation.indicators(
        three_waves(
            {
                "known-since-wave-1": ["a/i1", "b/i1", "c/i1"],
                "new-in-wave-2": ["a/i2", "c/i2"],
                "one-competition-only": ["c/i4"],
            },
            extra={"c/i2": True, "c/i3": True, "c/i4": True, "c/i5": False},
        )
    )
    last = rows[2]
    assert (last.insights, last.checked) == (5, 4)
    assert (last.under_earlier_rule, last.under_new_rule, last.unplaced) == (1, 1, 2)
    assert last.under_earlier_rule + last.under_new_rule + last.unplaced == last.checked


def test_an_insight_under_an_earlier_and_a_new_rule_counts_under_the_earlier_one():
    rows = kb_saturation.indicators(three_waves({"earlier": ["a/i1", "b/i1", "c/i1"], "new": ["a/i2", "c/i1"]}))
    assert (rows[2].under_earlier_rule, rows[2].under_new_rule) == (1, 0)


def test_a_citation_of_an_unknown_insight_is_ignored():
    rows = kb_saturation.indicators(three_waves({"cites-a-record-that-is-not-loaded": ["a/i1", "zzz/i1", "b/i1"]}))
    assert [row.new_rules for row in rows] == [0, 1, 0]


def test_created_rules_are_the_patterns_of_the_update_that_still_exist():
    rows = kb_saturation.indicators(
        three_waves(
            {"kept": ["a/i1", "c/i1"], "older": ["a/i1", "b/i1"]},
            last=wave("c", created=["kept", "deleted-since"]),
        )
    )
    assert [row.created_rules for row in rows] == [0, 0, 1]
    assert [row.new_rules for row in rows] == [0, 1, 1]


def cells_of(rows):
    lines = [line.split("\t") for line in kb_saturation.render(rows).splitlines()]
    return [dict(zip(lines[0], line, strict=True)) for line in lines[1:]]


def test_a_wave_without_an_accepted_pattern_update_gets_no_rule_counts_in_the_table():
    rows = kb_saturation.indicators(
        three_waves({"known-since-wave-1": ["a/i1", "b/i1"], "draft": ["a/i2", "c/i1"]}, last=wave("c", updated=False))
    )
    cells = cells_of(rows)
    assert [cell["new_rules"] for cell in cells] == ["0", "1", ""]
    assert [cell["rules_per_competition"] for cell in cells] == ["0.00", "1.00", ""]
    assert [cells[2][name] for name in ("created_rules", "under_earlier_rule", "unplaced", "cum_rules")] == [""] * 4
    assert cells[2]["checked"] == "1"
    assert kb_saturation.running_totals(rows) == [(1, 0), (2, 1)]


def test_the_fit_stops_at_the_first_wave_without_an_accepted_update():
    waves = [wave("a"), wave("b", updated=False), wave("c")]
    rows = kb_saturation.indicators(view(waves, {"a/i1": True, "b/i1": True, "c/i1": True}, {"rule": ["a/i1", "c/i1"]}))
    assert kb_saturation.running_totals(rows) == [(1, 0)]


def test_an_accepted_update_that_placed_nothing_still_counts_as_zero():
    cells = cells_of(kb_saturation.indicators(three_waves({"known-since-wave-1": ["a/i1", "b/i1"]})))
    assert (cells[2]["new_rules"], cells[2]["rules_per_competition"], cells[2]["unplaced"]) == ("0", "0.00", "1")


def test_new_stack_tokens_are_the_ones_no_earlier_wave_used():
    rows = kb_saturation.indicators(
        view(
            [wave("a"), wave("b", "c")],
            {},
            {},
            stacks={"a": {"lightgbm", "xgboost"}, "b": {"lightgbm", "deberta"}, "c": {"deberta", "tta"}},
        )
    )
    assert [(row.stack_tokens, row.new_stack_tokens) for row in rows] == [(2, 2), (3, 2)]


def test_power_law_fit_recovers_the_exponent_and_forecasts_the_next_batch():
    points = [(n, 3 * n**0.5) for n in (16, 64, 144, 256)]
    scale, exponent = kb_saturation.fit_power_law(points)
    assert (scale, exponent) == pytest.approx((3.0, 0.5))
    assert kb_saturation.forecast(points, more=144) == pytest.approx(3 * 400**0.5 - 3 * 256**0.5)


def test_power_law_fit_needs_two_distinct_points():
    with pytest.raises(ValueError, match="two"):
        kb_saturation.fit_power_law([(10, 5.0)])


def test_an_insight_counts_as_checked_only_with_a_supported_or_partial_verdict():
    record = competition()
    record["insights"] = [dict(record["insights"][0], id=f"bird-audio-2024/i{n}") for n in range(1, 6)]
    verdicts = {
        "bird-audio-2024/i1": "supported",
        "bird-audio-2024/i2": "partial",
        "bird-audio-2024/i3": "stale",
        "bird-audio-2024/i4": "unverifiable",
    }
    kb = SimpleNamespace(competitions={"bird-audio-2024": record}, patterns={}, verdict=verdicts.get)
    insights = kb_saturation.view_of(kb, [wave("bird-audio-2024")]).insights
    assert [insights[f"bird-audio-2024/i{n}"].checked for n in range(1, 6)] == [True, True, False, False, False]


def git(root, *args):
    settings = ["-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false"]
    subprocess.run(["git", *settings, *args], cwd=root, check=True, capture_output=True)


def write_waves(root, *waves):
    write_json(root / "waves.json", {"waves": list(waves)})


def entry(*slugs, updated=True, created=()):
    return {"competitions": list(slugs), "patterns_updated": updated, "created_patterns": list(created)}


@pytest.fixture
def repo(tmp_path):
    """A committed knowledge base of two waves. The second wave's update created one rule over both competitions."""
    root = tmp_path / "survey" / "kaggle_kb"
    root.mkdir(parents=True)
    shutil.copy(REAL_ROOT / "taxonomy.json", root / "taxonomy.json")
    for sub in ("competitions", "patterns", "verification", "queue"):
        (root / sub).mkdir()
    first, second = competition(), tabular_competition()
    rule = pattern()
    rule["supporting_insights"] = ["bird-audio-2024/i1", "credit-tabular-2018/i1"]
    rule["domains"], rule["categories"] = ["audio", "tabular"], ["pseudo_labeling", "feature_engineering"]
    for record in (first, second):
        write_json(root / "competitions" / f"{record['slug']}.json", record)
    write_json(root / "patterns" / f"{rule['id']}.json", rule)
    write_waves(root, entry(first["slug"]), entry(second["slug"], created=[rule["id"]]))
    git(tmp_path, "init", "-q")
    git(tmp_path, "add", "-A", ".")
    git(tmp_path, "commit", "-q", "-m", "two waves")
    return root


def edited_rule():
    """The committed rule of the `repo` fixture with one more tag: a valid file that differs from the commit."""
    rule = pattern()
    rule["supporting_insights"] = ["bird-audio-2024/i1", "credit-tabular-2018/i1"]
    rule["domains"], rule["categories"] = ["audio", "tabular"], ["pseudo_labeling", "feature_engineering"]
    rule["tags"] = [*rule["tags"], "edited"]
    return rule


def run(root, capsys):
    code = kb_saturation.main(["--root", str(root)])
    captured = capsys.readouterr()
    return code, captured.out, captured.err


def test_command_prints_one_row_per_wave(repo, capsys):
    code, out, _ = run(repo, capsys)
    lines = out.strip().splitlines()
    rows = [dict(zip(lines[0].split("\t"), line.split("\t"), strict=True)) for line in lines[1:3]]
    assert code == 0
    assert lines[0].split("\t")[:4] == ["wave", "competitions", "cum_competitions", "insights"]
    assert [row["competitions"] for row in rows] == ["1", "1"]
    assert [row["created_rules"] for row in rows] == ["0", "1"]
    # No verifier has read these insights, so the rule has no checked competition behind it yet.
    assert [(row["checked"], row["new_rules"]) for row in rows] == [("0", "0"), ("0", "0")]


def test_command_refuses_a_folder_that_is_not_a_knowledge_base(tmp_path, capsys):
    code, out, err = run(tmp_path, capsys)
    assert (code, out) == (2, "") and "taxonomy.json" in err


@pytest.mark.parametrize(
    ("change", "named"),
    [
        (lambda root: write_json(root / "competitions" / "new-2020.json", competition("new-2020")), "new-2020"),
        (
            lambda root: (root / "patterns" / "adapt-to-test-domain-with-pseudo-labels.json").write_text("{"),
            "patterns/",
        ),
        (lambda root: write_json(root / "patterns" / f"{pattern()['id']}.json", edited_rule()), "not committed"),
        (lambda root: write_waves(root, entry("bird-audio-2024")), "credit-tabular-2018"),
        (lambda root: write_waves(root, entry("bird-audio-2024", "credit-tabular-2018", "gone-2019")), "gone-2019"),
        (
            lambda root: write_waves(root, entry("bird-audio-2024"), entry("bird-audio-2024", "credit-tabular-2018")),
            "once",
        ),
        (
            lambda root: write_waves(root, {"competitions": ["bird-audio-2024", "credit-tabular-2018"]}),
            "patterns_updated",
        ),
        (lambda root: (root / "waves.json").unlink(), "waves.json"),
    ],
    ids=[
        "uncommitted-record",
        "broken-pattern",
        "uncommitted-edit",
        "record-in-no-wave",
        "wave-without-record",
        "listed-twice",
        "no-flag",
        "no-file",
    ],
)
def test_command_prints_no_table_when_it_would_not_describe_the_commit(repo, capsys, change, named):
    change(repo)
    code, out, err = run(repo, capsys)
    assert (code, out) == (1, "")
    assert named in err and "No table" in err


def test_a_committed_edit_of_the_waves_file_is_measured(repo, capsys):
    write_waves(repo, entry("bird-audio-2024"), entry("credit-tabular-2018", updated=False))
    git(repo, "commit", "-q", "-am", "the second update is not accepted yet")
    code, out, _ = run(repo, capsys)
    cells = out.strip().splitlines()[2].split("\t")
    assert code == 0 and cells[5] == "" and cells[8] == ""


def test_outside_git_the_table_is_printed_with_a_note(repo, capsys):
    shutil.rmtree(repo.parent.parent / ".git")
    code, out, err = run(repo, capsys)
    assert code == 0 and out.startswith("wave\t") and "not checked" in err


def test_waves_file_of_the_repository_lists_every_record_once():
    waves, errors = kb_saturation.read_waves(REAL_ROOT)
    listed = [slug for item in waves for slug in item.competitions]
    assert errors == []
    assert len(listed) == len(set(listed))
    assert json.loads((REAL_ROOT / "waves.json").read_text(encoding="utf-8"))["waves"][0]["patterns_updated"] is True
