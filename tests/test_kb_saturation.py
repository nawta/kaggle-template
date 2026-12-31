"""Behavior tests for tools/kb_saturation.py: what each indicator counts, and when the command refuses to print a table.

Design doc: docs/kaggle_kb_saturation.md
"""

import importlib.util
import itertools
import shutil
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest
from test_kaggle_kb import competition, kaggle_kb, pattern, tabular_competition, write_json

REPO = Path(__file__).resolve().parent.parent
REAL_ROOT = REPO / "survey" / "kaggle_kb"

_spec = importlib.util.spec_from_file_location("kb_saturation", REPO / "tools" / "kb_saturation.py")
kb_saturation = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = kb_saturation
_spec.loader.exec_module(kb_saturation)

Insight, Update, View, Waves = kb_saturation.Insight, kb_saturation.Update, kb_saturation.View, kb_saturation.Waves


def view(waves, insights, patterns, updates=None, stacks=None):
    """A knowledge base as plain data. `insights` maps an id to whether it is checked; the slug is before the slash.

    `updates` lists (waves, created patterns). By default one update without a new pattern covers each wave.
    """
    if updates is None:
        updates = [([number], []) for number in range(len(waves))]
    return View(
        waves=Waves(
            competitions=waves,
            updates=[Update(waves=list(numbers), created_patterns=list(created)) for numbers, created in updates],
            seed_patterns=[],
            pending_patterns=[],
        ),
        insights={key: Insight(slug=key.split("/")[0], checked=checked) for key, checked in insights.items()},
        patterns=patterns,
        stacks=stacks or {},
    )


def three_waves(patterns, extra=None, updates=None):
    insights = {"a/i1": True, "a/i2": True, "b/i1": True, "c/i1": True, **(extra or {})}
    return view([["a"], ["b"], ["c"]], insights, patterns, updates)


def cells_of(rows):
    lines = [line.split("\t") for line in kb_saturation.render(rows).splitlines()]
    return [dict(zip(lines[0], line, strict=True)) for line in lines[1:]]


def second_pass_notes(data):
    return [line for line in kb_saturation.notes(data, kb_saturation.indicators(data)) if line.startswith("# update ")]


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


def test_created_rules_are_the_patterns_of_an_update_that_still_exist():
    rows = kb_saturation.indicators(
        three_waves(
            {"kept": ["a/i1", "c/i1"], "older": ["a/i1", "b/i1"]},
            updates=[([0], []), ([1], ["older"]), ([2], ["kept", "deleted-since"])],
        )
    )
    assert [row.created_rules for row in rows] == [0, 1, 1]
    assert [row.new_rules for row in rows] == [0, 1, 1]


def test_an_update_over_two_waves_reports_its_new_rules_once_for_both():
    rows = kb_saturation.indicators(
        view(
            [["a"], ["b", "c"], ["d"]],
            {"a/i1": True, "b/i1": True, "c/i1": True, "d/i1": True},
            {"one": ["a/i1", "b/i1"], "two": ["c/i1", "d/i1"]},
            updates=[([0, 1], ["one"]), ([2], ["two"])],
        )
    )
    cells = cells_of(rows)
    assert [cell["update"] for cell in cells] == ["0", "0", "1"]
    assert [cell["created_rules"] for cell in cells] == ["", "1", "1"]
    # One new rule for the three competitions of waves 0 and 1 together, not none for wave 0 and one for wave 1.
    assert [cell["created_per_competition"] for cell in cells] == ["", "0.33", "1.00"]


def test_a_second_pass_over_older_insights_reports_its_created_rules_in_a_note_and_in_no_row():
    data = three_waves(
        {"older": ["a/i1", "b/i1"], "late": ["a/i1", "c/i1"], "from-the-second-pass": ["a/i2", "b/i1"]},
        updates=[([0], []), ([1], ["older"]), ([], ["from-the-second-pass", "deleted-since"]), ([2], ["late"])],
    )
    rows = kb_saturation.indicators(data)
    cells = cells_of(rows)
    # No wave's update takes the rule that the second pass created, and the update numbers keep their place in the file.
    assert [cell["created_rules"] for cell in cells] == ["0", "1", "1"]
    assert [cell["update"] for cell in cells] == ["0", "1", "3"]
    # Looking back, that rule still counts in the wave that brought its second competition.
    assert [row.new_rules for row in rows] == [0, 2, 1]
    lines = second_pass_notes(data)
    assert len(lines) == 1 and lines[0].startswith("# update 2: ")
    assert " created 1 rules that still exist (" in lines[0]
    # The wave that was updated after the second pass is named: its update found one rule already written.
    assert lines[0].endswith("earlier waves: 2")
    assert kb_saturation.waves_after_a_second_pass(rows) == [2]
    without = three_waves({"older": ["a/i1", "b/i1"]}, updates=[([0], []), ([1], ["older"]), ([2], [])])
    assert second_pass_notes(without) == []
    assert kb_saturation.waves_after_a_second_pass(kb_saturation.indicators(without)) == []


def test_every_second_pass_gets_its_own_note_also_when_it_created_nothing_that_still_exists():
    data = three_waves(
        {"older": ["a/i1", "b/i1"]},
        updates=[([0], []), ([1], ["older"]), ([], []), ([], ["deleted-since"]), ([2], []), ([], [])],
    )
    lines = second_pass_notes(data)
    assert [line.split(":")[0] for line in lines] == ["# update 2", "# update 3", "# update 5"]
    assert all(" created 0 rules that still exist (" in line for line in lines)
    assert [line.rsplit(": ", 1)[1] for line in lines] == ["2", "2", "none"]
    assert [cell["update"] for cell in cells_of(kb_saturation.indicators(data))] == ["0", "1", "4"]
    # A rule that a second pass created and that was deleted since is named like the deleted rule of any other update.
    gone = "# listed in waves.json and no longer a pattern, so not counted: deleted-since"
    assert gone in kb_saturation.notes(data, kb_saturation.indicators(data))


def test_the_update_column_alone_tells_which_waves_were_updated_after_a_second_pass():
    """The figure has only the table. For every history of up to five updates over three waves, the update column
    gives the waves that the note of the first second pass names."""
    insights = {"a/i1": True, "b/i1": True, "c/i1": True}
    kinds = set()
    for length in range(1, 6):
        for steps in itertools.product((0, 1, 2), repeat=length):  # the waves each update covers; 0 is a second pass
            if steps[0] == 0 or sum(steps) > 3:
                continue  # read_waves refuses a second pass before any wave, and there are three waves
            starts = [sum(steps[:position]) for position in range(length)]
            updates = [(list(range(start, start + taken)), []) for start, taken in zip(starts, steps, strict=True)]
            data = view([["a"], ["b"], ["c"]], insights, {}, updates=updates)
            named = [line.rsplit(": ", 1)[1] for line in second_pass_notes(data)]
            expected = [int(number) for number in named[0].split(", ")] if named and named[0] != "none" else []
            assert kb_saturation.waves_after_a_second_pass(kb_saturation.indicators(data)) == expected, updates
            kinds.add((bool(named), bool(expected)))
    assert kinds == {(False, False), (True, False), (True, True)}


def test_the_note_of_a_second_pass_counts_a_rule_that_no_longer_has_two_checked_competitions():
    data = three_waves(
        {"older": ["a/i1", "b/i1"], "one-checked": ["a/i2", "b/i2"]},
        extra={"b/i2": False},
        updates=[([0], []), ([1], ["older"]), ([2], []), ([], ["one-checked"])],
    )
    # The file is there, so the pass created it. Looking back it is no rule yet: one of its two competitions is unchecked.
    assert " created 1 rules that still exist (" in second_pass_notes(data)[0]
    assert [row.new_rules for row in kb_saturation.indicators(data)] == [0, 1, 0]


def test_an_older_citation_that_a_second_pass_adds_moves_a_rule_to_an_earlier_wave():
    before = three_waves({"late": ["a/i1", "c/i1"]})
    after = three_waves({"late": ["a/i1", "b/i1", "c/i1"]})
    assert [row.new_rules for row in kb_saturation.indicators(before)] == [0, 0, 1]
    assert [row.new_rules for row in kb_saturation.indicators(after)] == [0, 1, 0]


def test_rates_divide_by_the_competitions_that_have_a_checked_insight():
    rows = kb_saturation.indicators(
        view(
            [["a"], ["b", "c", "stopped"], ["d", "e"]],
            {"a/i1": True, "b/i1": True, "c/i1": True, "stopped/i1": False, "d/i1": True, "e/i1": False},
            {"one": ["a/i1", "b/i1"], "two": ["a/i1", "c/i1"], "three": ["a/i1", "d/i1"]},
            updates=[([0, 1], ["one", "two"]), ([2], ["three"])],
        )
    )
    cells = cells_of(rows)
    assert [cell["checked_competitions"] for cell in cells] == ["1", "2", "1"]
    # Wave 1 has three competitions and the check of one was stopped: two new rules for the two that can add one.
    assert [cell["rules_per_competition"] for cell in cells] == ["0.00", "1.00", "1.00"]
    assert [cell["created_per_competition"] for cell in cells] == ["", "0.67", "1.00"]


def test_a_wave_without_any_checked_insight_has_no_rate():
    cells = cells_of(kb_saturation.indicators(view([["a"], ["stopped"]], {"a/i1": True, "stopped/i1": False}, {})))
    assert (cells[1]["checked_competitions"], cells[1]["rules_per_competition"], cells[1]["new_rules"]) == (
        "0",
        "",
        "0",
    )


def test_a_wave_without_an_accepted_pattern_update_gets_no_rule_counts_in_the_table():
    rows = kb_saturation.indicators(
        three_waves({"known-since-wave-1": ["a/i1", "b/i1"]}, updates=[([0], []), ([1], [])])
    )
    cells = cells_of(rows)
    assert [cell["new_rules"] for cell in cells] == ["0", "1", ""]
    assert [cell["rules_per_competition"] for cell in cells] == ["0.00", "1.00", ""]
    assert [cells[2][name] for name in ("update", "created_rules", "under_earlier_rule", "unplaced", "cum_rules")] == [
        ""
    ] * 5
    assert cells[2]["checked"] == "1"
    assert kb_saturation.running_totals(rows) == [(1, 0), (2, 1)]


def test_totals_and_fit_stop_at_the_first_wave_without_an_accepted_update():
    rows = kb_saturation.indicators(
        view(
            [["a"], ["b"], ["c"]],
            {"a/i1": True, "b/i1": True, "c/i1": True},
            {"rule": ["a/i1", "c/i1"]},
            updates=[([0], []), ([2], ["rule"])],
        )
    )
    assert kb_saturation.running_totals(rows) == [(1, 0)]
    assert [cell["cum_rules"] for cell in cells_of(rows)] == ["0", "", ""]


def test_an_accepted_update_that_placed_nothing_still_counts_as_zero():
    cells = cells_of(kb_saturation.indicators(three_waves({"known-since-wave-1": ["a/i1", "b/i1"]})))
    assert (cells[2]["new_rules"], cells[2]["rules_per_competition"], cells[2]["unplaced"]) == ("0", "0.00", "1")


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


def test_notes_name_unchecked_insights_deleted_patterns_and_the_points_of_the_fit():
    data = view(
        [["a"], ["b"], ["c"]],
        {"a/i1": True, "b/i1": True, "b/i2": False, "c/i1": True},
        {"one": ["a/i1", "b/i1"], "two": ["a/i1", "c/i1"]},
        updates=[([0], []), ([1], ["one", "deleted-since"]), ([2], ["two"])],
    )
    lines = kb_saturation.notes(data, kb_saturation.indicators(data))
    assert any("deleted-since" in line and "not counted" in line for line in lines)
    assert any(line.startswith("# wave 1:") and "b 1" in line for line in lines)
    waiting = view([["a"], ["b"]], {"a/i1": True, "b/i1": False}, {}, updates=[([0], [])])
    assert any(line.startswith("# wave 1:") for line in kb_saturation.notes(waiting, kb_saturation.indicators(waiting)))
    # The total after wave 0 is zero rules, so the fit has the two later points.
    assert any("of 2 waves" in line and "after the first 3" in line for line in lines)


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
    waves = Waves(competitions=[["bird-audio-2024"]], updates=[], seed_patterns=[], pending_patterns=[])
    insights = kb_saturation.view_of(kb, waves).insights
    assert [insights[f"bird-audio-2024/i{n}"].checked for n in range(1, 6)] == [True, True, False, False, False]


def git(root, *args):
    settings = ["-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false"]
    subprocess.run(["git", *settings, *args], cwd=root, check=True, capture_output=True)


RULE = pattern()["id"]
SLUGS = ("bird-audio-2024", "credit-tabular-2018")


def waves_file(
    waves=(["bird-audio-2024"], ["credit-tabular-2018"]), updates=(([0], []), ([1], [RULE])), seed=(), pending=()
):
    return {
        "waves": [{"competitions": list(slugs)} for slugs in waves],
        "seed_patterns": list(seed),
        "pending_patterns": list(pending),
        "updates": [
            {"waves": numbers, "created_patterns": created, **({} if numbers else {"second_pass": True})}
            for numbers, created in updates
        ],
    }


def rule(**changes):
    """The rule of the `repo` fixture: one pattern over the first insight of both competitions."""
    data = pattern()
    data["supporting_insights"] = [f"{slug}/i1" for slug in SLUGS]
    data["domains"], data["categories"] = ["audio", "tabular"], ["pseudo_labeling", "feature_engineering"]
    return {**data, **changes}


def verification(slug):
    url = f"https://www.kaggle.com/competitions/{slug}/writeups/first"
    check = {"insight_id": f"{slug}/i1", "verdict": "supported", "url": url, "note": "The write-up states the step."}
    return {"slug": slug, "date": "2026-12-27", "model": "opus", "checks": [check]}


@pytest.fixture
def repo(tmp_path):
    """A committed knowledge base of two waves. A verifier supported the first insight of each competition, and the
    update for the second wave created one rule over those two insights."""
    root = tmp_path / "survey" / "kaggle_kb"
    root.mkdir(parents=True)
    shutil.copy(REAL_ROOT / "taxonomy.json", root / "taxonomy.json")
    for sub in ("competitions", "patterns", "verification", "queue"):
        (root / sub).mkdir()
    for record in (competition(), tabular_competition()):
        write_json(root / "competitions" / f"{record['slug']}.json", record)
        write_json(root / "verification" / f"{record['slug']}.json", verification(record["slug"]))
    sealed = [str(root / "verification" / f"{slug}.json") for slug in SLUGS]
    assert kaggle_kb.main(["--root", str(root), "seal", *sealed]) == 0
    write_json(root / "patterns" / f"{RULE}.json", rule())
    write_json(root / "waves.json", waves_file())
    git(tmp_path, "init", "-q")
    commit(root, "two waves")
    return root


def commit(root, message):
    git(root, "add", "-A", ".")
    git(root, "commit", "-q", "-m", message)


def run(root, capsys):
    capsys.readouterr()
    code = kb_saturation.main(["--root", str(root)])
    captured = capsys.readouterr()
    return code, captured.out, captured.err


def test_command_prints_the_commit_one_row_per_wave_and_the_notes(repo, capsys):
    code, out, _ = run(repo, capsys)
    lines = out.strip().splitlines()
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=repo, capture_output=True, text=True, check=True).stdout
    assert code == 0
    assert lines[0] == f"# commit {head.strip()}"
    assert lines[1].startswith("# code kb_saturation.py ") and " kaggle_kb.py " in lines[1]
    lines = [lines[0], *lines[2:]]
    rows = [dict(zip(lines[1].split("\t"), line.split("\t"), strict=True)) for line in lines[2:4]]
    assert lines[1].split("\t")[:4] == ["wave", "competitions", "checked_competitions", "cum_competitions"]
    assert [(row["insights"], row["checked"]) for row in rows] == [("1", "1"), ("2", "1")]
    assert [row["new_rules"] for row in rows] == ["0", "1"]
    assert [row["created_rules"] for row in rows] == ["0", "1"]
    assert [row["under_new_rule"] for row in rows] == ["1", "1"]
    assert lines[4] == "# 2 waves and 2 competitions in the table above"
    assert any(line.startswith("# wave 1:") and "credit-tabular-2018 1" in line for line in lines[4:])
    assert lines[-1].startswith("# no power law")


def test_command_accepts_a_second_pass_that_offers_no_wave_for_the_first_time(repo, capsys):
    write_json(repo / "waves.json", waves_file(updates=[([0], []), ([1], []), ([], [RULE])]))
    commit(repo, "the rule came from a second pass over the insights of both waves")
    code, out, _ = run(repo, capsys)
    lines = out.strip().splitlines()
    rows = [dict(zip(lines[2].split("\t"), line.split("\t"), strict=True)) for line in lines[3:5]]
    assert code == 0
    assert [row["created_rules"] for row in rows] == ["0", "0"]
    assert [row["new_rules"] for row in rows] == ["0", "1"]
    assert [line for line in lines if line.startswith("# update ")] == [
        "# update 2: a second pass over insights of waves that earlier updates covered created 1 rules that "
        "still exist "
        "(in no created_rules cell above; new_rules counts each one that cites checked insights of two competitions, "
        "in the wave of the second). It can also move an older rule to an earlier wave. "
        "Waves updated after it, whose rule counts do not compare with earlier waves: none"
    ]


def test_command_counts_a_seed_pattern_as_listed_and_names_a_deleted_one(repo, capsys):
    write_json(repo / "waves.json", waves_file(updates=[([0], []), ([1], [])], seed=[RULE, "deleted-seed"]))
    commit(repo, "the rule was written before any update, beside one that was deleted since")
    code, out, _ = run(repo, capsys)
    lines = out.strip().splitlines()
    rows = [dict(zip(lines[2].split("\t"), line.split("\t"), strict=True)) for line in lines[3:5]]
    assert code == 0
    # The seed rule counts like any other rule, in the wave of its second competition, and no update created it.
    assert [row["new_rules"] for row in rows] == ["0", "1"]
    assert [row["cum_rules"] for row in rows] == ["0", "1"]
    assert [row["created_rules"] for row in rows] == ["0", "0"]
    assert "# listed in waves.json and no longer a pattern, so not counted: deleted-seed" in lines


def test_command_refuses_a_folder_that_is_not_a_knowledge_base(tmp_path, capsys):
    code, out, err = run(tmp_path, capsys)
    assert (code, out) == (2, "") and "taxonomy.json" in err


CHANGES = {
    "uncommitted-record": (
        lambda root: write_json(root / "competitions" / "new-2020.json", competition("new-2020")),
        False,
        "not committed: ",
    ),
    "uncommitted-edit": (
        lambda root: write_json(root / "patterns" / f"{RULE}.json", rule(tags=["edited"])),
        False,
        "not committed: ",
    ),
    "uncommitted-waves-file": (
        lambda root: write_json(root / "waves.json", waves_file(updates=[([0], [])])),
        False,
        "not committed: ",
    ),
    "broken-pattern": (lambda root: (root / "patterns" / f"{RULE}.json").write_text("{"), True, f"{RULE}.json: "),
    "record-in-no-wave": (
        lambda root: write_json(root / "waves.json", waves_file(waves=[["bird-audio-2024"]], updates=[([0], [RULE])])),
        True,
        "no wave lists the record credit-tabular-2018",
    ),
    "wave-without-record": (
        lambda root: write_json(
            root / "waves.json", waves_file(waves=[["bird-audio-2024"], ["credit-tabular-2018", "gone-2019"]])
        ),
        True,
        "gone-2019 has no valid record",
    ),
    "competition-listed-twice": (
        lambda root: write_json(root / "waves.json", waves_file(waves=[["bird-audio-2024"], list(SLUGS)])),
        True,
        "competition listed more than once: bird-audio-2024",
    ),
    "pattern-in-no-update": (
        lambda root: write_json(root / "waves.json", waves_file(updates=[([0], []), ([1], [])])),
        True,
        f"lists the pattern {RULE}",
    ),
    "update-waiting-for-acceptance": (
        lambda root: write_json(root / "waves.json", waves_file(updates=[([0], [])], pending=[RULE])),
        True,
        f"pending_patterns holds patterns of an update that is not accepted yet: {RULE}",
    ),
    "pattern-listed-twice": (
        lambda root: write_json(root / "waves.json", waves_file(seed=[RULE])),
        True,
        f"pattern listed more than once: {RULE}",
    ),
    "pattern-listed-in-a-second-pass-and-in-the-update-of-a-wave": (
        lambda root: write_json(root / "waves.json", waves_file(updates=[([0], []), ([1], [RULE]), ([], [RULE])])),
        True,
        f"pattern listed more than once: {RULE}",
    ),
    "wave-in-two-updates": (
        lambda root: write_json(root / "waves.json", waves_file(updates=[([0, 1], []), ([1], [RULE])])),
        True,
        "wave in updates listed more than once: 1",
    ),
    "update-of-an-unknown-wave": (
        lambda root: write_json(root / "waves.json", waves_file(updates=[([0], []), ([2], [RULE])])),
        True,
        "updates[1].waves",
    ),
    "update-without-a-list-of-waves": (
        lambda root: write_json(
            root / "waves.json",
            {**waves_file(), "updates": [{"waves": [0, 1], "created_patterns": []}, {"created_patterns": [RULE]}]},
        ),
        True,
        "updates[1].waves",
    ),
    "update-without-waves-that-is-not-marked-as-a-second-pass": (
        lambda root: write_json(
            root / "waves.json",
            {
                **waves_file(),
                "updates": [{"waves": [0, 1], "created_patterns": []}, {"waves": [], "created_patterns": [RULE]}],
            },
        ),
        True,
        'updates[1]: an update without waves needs "second_pass": true',
    ),
    "second-pass-mark-that-is-not-the-value-true": (
        lambda root: write_json(
            root / "waves.json",
            {
                **waves_file(),
                "updates": [
                    {"waves": [0, 1], "created_patterns": []},
                    {"waves": [], "created_patterns": [RULE], "second_pass": "true"},
                ],
            },
        ),
        True,
        'updates[1]: an update without waves needs "second_pass": true',
    ),
    "second-pass-mark-on-an-update-with-waves": (
        lambda root: write_json(
            root / "waves.json",
            {
                **waves_file(),
                "updates": [
                    {"waves": [0], "created_patterns": []},
                    {"waves": [1], "created_patterns": [RULE], "second_pass": True},
                ],
            },
        ),
        True,
        'updates[1]: "second_pass" is true only for an update without waves',
    ),
    "second-pass-before-any-update-of-a-wave": (
        lambda root: write_json(root / "waves.json", waves_file(updates=[([], [RULE]), ([0, 1], [])])),
        True,
        "updates[0]: a second pass needs an earlier update that covers a wave",
    ),
    "no-waves": (
        lambda root: write_json(root / "waves.json", {"waves": [], "seed_patterns": [], "updates": []}),
        True,
        "not empty",
    ),
    "no-waves-file": (lambda root: git(root, "rm", "-q", "waves.json"), True, "waves.json"),
}


@pytest.mark.parametrize("name", list(CHANGES))
def test_command_prints_no_table_when_the_files_do_not_add_up_to_one_commit(repo, capsys, name):
    change, committed, named = CHANGES[name]
    change(repo)
    if committed:
        commit(repo, name)
    code, out, err = run(repo, capsys)
    assert (code, out) == (1, "")
    assert named in err and "No table" in err


def test_a_knowledge_base_that_git_does_not_track_gets_no_table(repo, capsys):
    top = repo.parent.parent
    (top / ".gitignore").write_text("copy/\n")
    commit(top, "ignore the copy")
    copy = top / "copy"
    shutil.copytree(repo, copy)
    code, out, err = run(copy, capsys)
    assert (code, out) == (1, "") and "not tracked by git" in err


def test_a_tracked_file_that_is_left_out_of_the_working_tree_gets_no_table(repo, capsys):
    """A sparse checkout or a skip-worktree flag: git status reports nothing, and the pattern would count as deleted."""
    git(repo, "update-index", "--skip-worktree", f"patterns/{RULE}.json")
    (repo / "patterns" / f"{RULE}.json").unlink()
    code, out, err = run(repo, capsys)
    assert (code, out) == (1, "") and "in the commit and not on disk" in err


def test_a_file_that_changes_while_it_is_read_gets_no_table(repo, capsys, monkeypatch):
    load = kaggle_kb.load

    def load_then_edit(root, vocab):
        kb = load(root, vocab)
        write_json(root / "patterns" / f"{RULE}.json", rule(tags=["edited while read"]))
        return kb

    monkeypatch.setattr(kb_saturation.kaggle_kb, "load", load_then_edit)
    code, out, err = run(repo, capsys)
    assert (code, out) == (1, "") and "changed while they were read" in err


def test_a_broken_queue_does_not_stop_the_table(repo, capsys):
    (repo / "queue" / "index.jsonl").write_text("{not json\n")
    commit(repo, "a queue file that does not parse")
    code, out, _ = run(repo, capsys)
    assert code == 0 and out.startswith("# commit ")


def test_outside_git_there_is_no_table(repo, capsys):
    shutil.rmtree(repo.parent.parent / ".git")
    code, out, err = run(repo, capsys)
    assert (code, out) == (1, "") and "git could not name the commit" in err


def test_waves_file_of_the_repository_lists_every_committed_record_and_pattern_once():
    tracked = {
        sub: {
            Path(name).stem
            for name in subprocess.run(
                ["git", "ls-files", "--", sub], cwd=REAL_ROOT, capture_output=True, text=True, check=True
            ).stdout.split()
        }
        for sub in ("competitions", "patterns")
    }
    waves, errors = kb_saturation.read_waves(REAL_ROOT)
    patterns = waves.seed_patterns + waves.pending_patterns
    patterns += [name for update in waves.updates for name in update.created_patterns]
    assert errors == []
    assert {slug for slugs in waves.competitions for slug in slugs} == tracked["competitions"]
    assert tracked["patterns"] <= set(patterns)
