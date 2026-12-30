"""Behavior tests for tools/kb_saturation.py: what each indicator counts, and the table the command prints.

Design doc: docs/kaggle_kb_saturation.md
"""

import importlib.util
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
from test_kaggle_kb import competition, pattern, tabular_competition, write_json

REPO = Path(__file__).resolve().parent.parent
REAL_ROOT = REPO / "survey" / "kaggle_kb"

_spec = importlib.util.spec_from_file_location("kb_saturation", REPO / "tools" / "kb_saturation.py")
kb_saturation = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = kb_saturation
_spec.loader.exec_module(kb_saturation)

Insight, View = kb_saturation.Insight, kb_saturation.View


def view(waves, insights, patterns, stacks=None):
    """A knowledge base as plain data. `insights` maps an id to (checked, text); the slug is the part before the slash."""
    return View(
        waves=waves,
        insights={
            key: Insight(slug=key.split("/")[0], checked=checked, text=text)
            for key, (checked, text) in insights.items()
        },
        patterns=patterns,
        stacks=stacks or {},
    )


def three_waves(patterns, extra=None):
    insights = {"a/i1": (True, "alpha"), "a/i2": (True, "beta"), "b/i1": (True, "gamma"), "c/i1": (True, "delta")}
    insights.update(extra or {})
    return view([["a"], ["b"], ["c"]], insights, patterns)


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


def test_checked_insights_split_by_whether_their_rule_was_known_before_the_wave():
    rows = kb_saturation.indicators(
        three_waves(
            {
                "known-since-wave-1": ["a/i1", "b/i1", "c/i1"],
                "new-in-wave-2": ["a/i2", "c/i2"],
                "both": ["a/i1", "b/i1", "c/i3"],
            },
            extra={
                "c/i2": (True, "epsilon"),
                "c/i3": (True, "zeta"),
                "c/i4": (True, "eta"),
                "c/i5": (False, "theta"),
            },
        )
    )
    last = rows[2]
    assert (last.insights, last.checked) == (5, 4)
    assert (last.under_earlier_rule, last.under_new_rule, last.unplaced) == (2, 1, 1)


def test_an_insight_under_an_earlier_and_a_new_rule_counts_under_the_earlier_one():
    rows = kb_saturation.indicators(three_waves({"earlier": ["a/i1", "b/i1", "c/i1"], "new": ["a/i2", "c/i1"]}))
    assert (rows[2].under_earlier_rule, rows[2].under_new_rule) == (1, 0)


def test_a_citation_of_an_unknown_insight_is_ignored():
    rows = kb_saturation.indicators(three_waves({"cites-a-record-that-is-not-loaded": ["a/i1", "zzz/i1", "b/i1"]}))
    assert [row.new_rules for row in rows] == [0, 1, 0]


def test_similarity_to_the_nearest_insight_of_an_earlier_wave():
    same, other = "pseudo label the unlabeled test images", "blend gradient boosting with neural networks"
    rows = kb_saturation.indicators(
        view(
            [["a"], ["b"], ["c"]],
            {
                "a/i1": (True, same),
                "b/i1": (True, other),
                "c/i1": (True, same),
                "c/i2": (True, "calibrate thresholds per class"),
            },
            {},
        )
    )
    assert rows[0].nearest_similarity is None  # no earlier wave to compare with
    assert rows[1].nearest_similarity == pytest.approx(0.0)
    assert rows[2].nearest_similarity == pytest.approx(0.5)  # median of 1.0 (the repeated idea) and 0.0


def test_a_wave_that_no_pattern_has_seen_yet_gets_no_rule_count_in_the_table():
    rows = kb_saturation.indicators(three_waves({"known-since-wave-1": ["a/i1", "b/i1"]}))
    lines = [line.split("\t") for line in kb_saturation.render(rows).splitlines()]
    cells = [dict(zip(lines[0], line, strict=True)) for line in lines[1:]]
    assert kb_saturation.placed_waves(rows) == 2
    assert [cell["new_rules"] for cell in cells] == ["0", "1", ""]
    assert [cell["rules_per_competition"] for cell in cells] == ["0.00", "1.00", ""]
    assert cells[2]["unplaced"] == "1" and cells[2]["share_under_earlier_rule"] == ""


def test_new_stack_tokens_are_the_ones_no_earlier_wave_used():
    rows = kb_saturation.indicators(
        view(
            [["a"], ["b", "c"]],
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


def git(root, *args):
    subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *args], cwd=root, check=True, capture_output=True
    )


@pytest.fixture
def repo(tmp_path):
    root = tmp_path / "survey" / "kaggle_kb"
    root.mkdir(parents=True)
    shutil.copy(REAL_ROOT / "taxonomy.json", root / "taxonomy.json")
    for sub in ("competitions", "patterns", "verification", "queue"):
        (root / sub).mkdir()
    git(tmp_path, "init", "-q")
    return root


def commit(root, message):
    git(root, "add", "-A", ".")
    git(root, "commit", "-q", "-m", message)


def test_waves_follow_the_commits_that_added_the_records(repo):
    first, second = competition(), tabular_competition()
    write_json(repo / "competitions" / f"{first['slug']}.json", first)
    commit(repo, "first wave")
    write_json(repo / "competitions" / f"{second['slug']}.json", second)
    commit(repo, "second wave")
    first["summary"] += " Edited later."
    write_json(repo / "competitions" / f"{first['slug']}.json", first)
    commit(repo, "a later edit is not a new wave")
    write_json(repo / "competitions" / "not-committed-2020.json", competition("not-committed-2020"))

    waves, uncommitted = kb_saturation.waves_from_git(repo)

    assert waves == [["bird-audio-2024"], ["credit-tabular-2018"]]
    assert uncommitted == ["not-committed-2020"]


def test_command_prints_one_row_per_wave_with_the_rule_that_the_second_wave_completed(repo, capsys):
    first, second = competition(), tabular_competition()
    write_json(repo / "competitions" / f"{first['slug']}.json", first)
    commit(repo, "first wave")
    write_json(repo / "competitions" / f"{second['slug']}.json", second)
    rule = pattern()
    rule["supporting_insights"] = ["bird-audio-2024/i1", "credit-tabular-2018/i1"]
    rule["domains"], rule["categories"] = ["audio", "tabular"], ["pseudo_labeling", "feature_engineering"]
    write_json(repo / "patterns" / f"{rule['id']}.json", rule)
    commit(repo, "second wave and a pattern")

    assert kb_saturation.main(["--root", str(repo)]) == 0

    lines = capsys.readouterr().out.strip().splitlines()
    header, rows = (
        lines[0].split("\t"),
        [dict(zip(lines[0].split("\t"), line.split("\t"), strict=True)) for line in lines[1:3]],
    )
    assert header[:4] == ["wave", "competitions", "cum_competitions", "insights"]
    assert [row["competitions"] for row in rows] == ["1", "1"]
    assert [row["new_rules"] for row in rows] == ["0", "1"]
    assert rows[1]["cum_rules"] == "1" and rows[1]["rules_per_competition"] == "1.00"
    assert rows[1]["checked"] == "0"  # no verifier has read these insights


def test_command_refuses_a_folder_that_is_not_a_knowledge_base(tmp_path, capsys):
    assert kb_saturation.main(["--root", str(tmp_path)]) == 2
    assert "taxonomy.json" in capsys.readouterr().err


def test_command_says_when_records_are_not_committed(repo, capsys):
    write_json(repo / "competitions" / "bird-audio-2024.json", competition())
    commit(repo, "first wave")
    write_json(repo / "competitions" / "not-committed-2020.json", competition("not-committed-2020"))

    assert kb_saturation.main(["--root", str(repo)]) == 0

    captured = capsys.readouterr()
    assert "not-committed-2020" in captured.err and "left out" in captured.err
    assert len(captured.out.strip().splitlines()) >= 2
