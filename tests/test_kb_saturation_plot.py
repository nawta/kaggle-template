"""Behavior tests for tools/kb_saturation_plot.py: what it reads from a saved table, what it refuses, what it draws.

Design doc: docs/kaggle_kb_saturation.md
"""

import importlib.util
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent

_spec = importlib.util.spec_from_file_location("kb_saturation_plot", REPO / "tools" / "kb_saturation_plot.py")
plot = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = plot
_spec.loader.exec_module(plot)
kb_saturation = plot.kb_saturation

COMMIT = "0123456789abcdef0123456789abcdef01234567"
HEAD = [f"# commit {COMMIT}", "# code kb_saturation.py aaaaaaaaaaaa kaggle_kb.py bbbbbbbbbbbb"]
SIZE_WORDS = "competitions in the table above"
SAVED_TABLES = sorted(
    path
    for path in (REPO / "docs" / "kaggle_kb_saturation").glob("series_*.tsv")
    if SIZE_WORDS in path.read_text(encoding="utf-8")
)
OLDER_TABLES = sorted(set((REPO / "docs" / "kaggle_kb_saturation").glob("series_*.tsv")) - set(SAVED_TABLES))


def wave(number, competitions, update=None, new_rules=0, created=None, checked=None):
    """The counts of one wave. Without `update` the wave waits for a pattern update."""
    return kb_saturation.Row(
        wave=number,
        competitions=competitions,
        checked_competitions=competitions if checked is None else checked,
        insights=100,
        checked=90,
        update=update,
        new_rules=new_rules,
        created_rules=created,
        update_competitions=0,
        under_earlier_rule=60,
        under_new_rule=20,
        unplaced=10,
        stack_tokens=500,
        new_stack_tokens=200,
    )


def printed(waves):
    """The lines that kb_saturation.py prints for these counts: the table, its size and the line about the power law."""
    rows = [
        kb_saturation.Row(
            **{
                **row.__dict__,
                "update_competitions": sum(
                    other.checked_competitions
                    for other in waves
                    if row.update is not None and other.update == row.update
                ),
            }
        )
        for row in waves
    ]
    return [*kb_saturation.render(rows).split("\n"), kb_saturation.size_note(rows), kb_saturation.fit_note(rows)]


def text_of(lines, head=HEAD):
    return "\n".join([*head, *lines, ""])


FIVE_WAVES = [
    wave(0, 24, update=0, new_rules=40),
    wave(1, 24, update=0, new_rules=30),
    wave(2, 24, update=0, new_rules=20),
    wave(3, 24, update=0, new_rules=18, created=48),
    wave(4, 24, update=1, new_rules=8, created=6),
]
FIVE = printed(FIVE_WAVES)
TABLE, SIZE, FIT = FIVE[:6], FIVE[6], FIVE[7]
WITH_A_WAITING_WAVE = printed([*FIVE_WAVES, wave(5, 24)])


def write(tmp_path, text):
    path = tmp_path / "series.tsv"
    path.write_text(text, encoding="utf-8")
    return path


def series_of(tmp_path, waves):
    return plot.read_series(write(tmp_path, text_of(printed(waves))))


def changed(lines, number, column, value):
    """The lines with one cell of one wave replaced."""
    cells = lines[number + 1].split("\t")
    cells[plot.COLUMNS.index(column)] = value
    return [*lines[: number + 1], "\t".join(cells), *lines[number + 2 :]]


def test_the_lines_under_test_are_a_table_its_size_and_the_line_about_the_fit():
    assert TABLE[0] == "\t".join(plot.COLUMNS) and len(TABLE) == 6
    assert SIZE == "# 5 waves and 120 competitions in the table above"
    assert FIT.startswith("# power law through the running totals of 5 waves")


@pytest.mark.parametrize("path", SAVED_TABLES, ids=lambda path: path.name)
def test_every_saved_table_in_the_present_format_is_read(path):
    series = plot.read_series(path)

    assert path.name == f"series_{series.commit[:7]}.tsv"
    assert plot.growth_plan(series).points and plot.rate_plan(series).wave_runs


def second_pass_note(waves_after):
    """The note that kb_saturation.py prints for a second pass between the update of waves 0 to 3 and the later ones."""
    later = [kb_saturation.Update(waves=[number], created_patterns=[]) for number in waves_after]
    updates = [
        kb_saturation.Update(waves=[0, 1, 2, 3], created_patterns=[]),
        kb_saturation.Update(waves=[], created_patterns=["a-rule", "another-rule"]),
        *later,
    ]
    view = kb_saturation.View(
        waves=kb_saturation.Waves(
            competitions=[[f"c{number}"] for number in range(5)], updates=updates, seed_patterns=[], pending_patterns=[]
        ),
        insights={},
        patterns={"a-rule": [], "another-rule": []},
        stacks={},
    )
    (note,) = kb_saturation.second_pass_notes(view)
    return note


def test_a_wave_that_was_updated_after_a_second_pass_is_named_above_the_rates(tmp_path):
    waves = [*FIVE_WAVES[:4], wave(4, 24, update=2, new_rules=8, created=6)]
    lines = printed(waves)
    series = plot.read_series(write(tmp_path, text_of([*lines[:-1], second_pass_note([4]), lines[-1]])))
    plan = plot.rate_plan(series)

    assert [row.update for row in series.rows] == [0, 0, 0, 0, 2]
    assert series.after_second_pass == (4,)
    assert "wave 4 updated after a second pass: not comparable with earlier waves" in plan.subtitles[0]
    assert "can change an earlier wave" in plan.subtitles[1]
    # The two rules of the second pass are in no update's rate.
    assert [(update.waves, update.rate) for update in plot.update_rates(series.rows)] == [
        ((0, 1, 2, 3), 48 / 96),
        ((4,), 6 / 24),
    ]


def test_a_second_pass_that_no_wave_followed_names_no_wave_above_the_rates(tmp_path):
    lines = printed(FIVE_WAVES)
    series = plot.read_series(write(tmp_path, text_of([*lines[:-1], second_pass_note([]), lines[-1]])))

    assert series.after_second_pass == ()
    assert "second pass" not in plot.rate_plan(series).subtitles[0]
    assert "second pass" not in plot.rate_plan(series_of(tmp_path, FIVE_WAVES)).subtitles[0]


@pytest.mark.parametrize("path", OLDER_TABLES, ids=lambda path: path.name)
def test_a_saved_table_from_before_the_size_line_is_refused_with_that_reason(path):
    with pytest.raises(ValueError, match="the second line|the size of the table"):
        plot.read_series(path)


def test_a_rate_is_the_count_over_the_competitions_and_not_the_rounded_column(tmp_path):
    series = series_of(tmp_path, FIVE_WAVES)

    assert TABLE[5].split("\t")[plot.COLUMNS.index("rules_per_competition")] == "0.33"
    assert plot.wave_rate(series.rows[4]) == 8 / 24 <= plot.STOP_LINE


def test_a_rate_divides_by_the_competitions_that_have_a_checked_insight(tmp_path):
    waves = [
        *FIVE_WAVES[:3],
        wave(3, 24, update=0, new_rules=18, created=47, checked=23),
        wave(4, 24, update=1, new_rules=8, created=6, checked=16),
    ]

    series = series_of(tmp_path, waves)

    assert plot.wave_rate(series.rows[4]) == 8 / 16
    assert [(update.waves, update.rate) for update in plot.update_rates(series.rows)] == [
        ((0, 1, 2, 3), 47 / 95),
        ((4,), 6 / 16),
    ]


def test_a_wave_that_no_pattern_update_has_read_has_no_rate_and_is_named(tmp_path):
    series = series_of(tmp_path, [*FIVE_WAVES, wave(5, 23)])

    assert plot.wave_rate(series.rows[5]) is None
    assert [number for piece in plot.rate_plan(series).wave_runs for number, _ in piece] == [3, 4]
    assert "no accepted pattern update has read wave 5 yet" in plot.rate_plan(series).subtitles[0]


def test_the_line_of_the_waves_breaks_at_a_wave_without_an_update(tmp_path):
    waves = [*FIVE_WAVES, wave(5, 24), wave(6, 24, update=2, new_rules=6, created=5)]

    plan = plot.rate_plan(series_of(tmp_path, waves))

    assert [[number for number, _ in piece] for piece in plan.wave_runs] == [[3, 4], [6]]


def test_the_running_total_stops_before_the_first_wave_without_an_update_and_says_so(tmp_path):
    waves = [*FIVE_WAVES, wave(5, 24), wave(6, 24, update=2, new_rules=6, created=5)]

    plan = plot.growth_plan(series_of(tmp_path, waves))

    assert plan.points == [(24, 40), (48, 70), (72, 90), (96, 108), (120, 116)]
    assert plan.subtitle.startswith(
        "one dot per survey wave up to wave 4; the running total stops there because "
        "no accepted pattern update has read wave 5 yet"
    )


def test_the_fitted_curve_stays_inside_the_figure_when_the_last_totals_fall_below_it(tmp_path):
    waves = [
        wave(0, 24, update=0, new_rules=40),
        wave(1, 24, update=0, new_rules=60),
        wave(2, 24, update=0, new_rules=80),
        wave(3, 24, update=0, new_rules=2),
        wave(4, 24, update=0, new_rules=2, created=9),
    ]

    plan = plot.growth_plan(series_of(tmp_path, waves))

    scale, exponent = plan.fit
    end_of_the_curve = scale * 120**exponent
    assert end_of_the_curve > 1.12 * plan.points[-1][1]
    assert plan.top > end_of_the_curve


def test_an_update_is_drawn_only_over_the_waves_it_read_and_names_them(tmp_path):
    waves = [
        *FIVE_WAVES[:3],
        wave(3, 24, update=0, new_rules=18),
        wave(4, 24),
        wave(5, 24, update=0, new_rules=8, created=60),
    ]

    plan = plot.rate_plan(series_of(tmp_path, waves))

    assert plan.update_runs == [([3], 0.5), ([5], 0.5)]
    assert plan.update_labels == [(5, 0.5, "0.50, waves 0 to 3 and 5")]


def test_an_update_that_skipped_a_wave_names_its_waves_even_when_all_of_them_are_drawn(tmp_path):
    waves = [
        *FIVE_WAVES[:4],
        wave(4, 24, update=1, new_rules=8),
        wave(5, 24, update=2, new_rules=3, created=2),
        wave(6, 24, update=1, new_rules=4, created=12),
    ]

    plan = plot.rate_plan(series_of(tmp_path, waves))

    assert ([4], 0.25) in plan.update_runs and ([6], 0.25) in plan.update_runs
    assert (6, 0.25, "0.25, waves 4 and 6") in plan.update_labels


def test_an_update_that_starts_before_the_first_drawn_wave_says_which_waves_it_read(tmp_path):
    plan = plot.rate_plan(series_of(tmp_path, FIVE_WAVES))

    assert plan.update_labels == [(3, 48 / 96, "0.50, waves 0 to 3"), (4, 6 / 24, "0.25")]
    assert plan.wave_labels == [(3, 18 / 24), (4, 8 / 24)]
    assert plan.subtitles[0] == "not drawn: wave 0 1.67, wave 1 1.25, wave 2 0.83"
    assert COMMIT[:7] in plan.subtitles[1]


def test_an_early_wave_without_a_checked_competition_is_named_as_a_wave_without_a_rate(tmp_path):
    waves = [wave(0, 24, update=0, new_rules=40), wave(1, 24, update=0, checked=0), *FIVE_WAVES[2:]]
    lines = printed(waves)
    for column, value in (("checked", "0"), ("under_earlier_rule", "0"), ("under_new_rule", "0"), ("unplaced", "0")):
        lines = changed(lines, 1, column, value)
    lines = changed(lines, 1, "share_under_earlier_rule", "")

    plan = plot.rate_plan(plot.read_series(write(tmp_path, text_of(lines))))

    assert plan.subtitles[0] == "not drawn: wave 0 1.67, wave 1 no rate, wave 2 0.83"


def test_only_the_last_two_updates_carry_their_value(tmp_path):
    waves = [*FIVE_WAVES, wave(5, 24, update=2, new_rules=6, created=5), wave(6, 24, update=3, new_rules=4, created=3)]

    plan = plot.rate_plan(series_of(tmp_path, waves))

    assert plan.update_labels == [(3, 0.5, "waves 0 to 3"), (5, 5 / 24, "0.21"), (6, 3 / 24, "0.12")]


def test_the_stop_line_stays_inside_the_figure_when_every_rate_is_below_it(tmp_path):
    waves = [
        *FIVE_WAVES[:3],
        wave(3, 24, update=0, new_rules=4, created=12),
        wave(4, 24, update=1, new_rules=4, created=4),
    ]

    assert plot.rate_plan(series_of(tmp_path, waves)).top > plot.STOP_LINE


def test_a_table_too_short_for_a_fit_is_read_and_has_no_curve(tmp_path):
    waves = [wave(number, 24) for number in range(3)] + [wave(3, 24, update=0, new_rules=5, created=5)]
    waves[0] = wave(0, 24, update=1, new_rules=3, created=2)

    series = series_of(tmp_path, waves)

    assert kb_saturation.fit_note(series.rows).startswith("# no power law")
    assert plot.growth_plan(series).fit is None


NOT_WHAT_THE_COUNTS_GIVE = "is not what kb_saturation.py prints"
BROKEN = {
    "no commit line": (text_of(FIVE, head=["# made by hand", HEAD[1]]), "is not the only '# commit"),
    "a short commit id": (text_of(FIVE, head=["# commit 0123abc", HEAD[1]]), "is not the only '# commit"),
    "a second commit line": (text_of([*FIVE, "# commit " + "f" * 40]), "is not the only '# commit"),
    "no line about the code": (text_of(FIVE, head=[HEAD[0]]), "does not name the code"),
    "a line about the code without its ids": (
        text_of(FIVE, head=[HEAD[0], "# code arbitrary"]),
        "does not name the code",
    ),
    "another header": (text_of(["a\tb", *FIVE[1:]]), "the header line differs"),
    "a renamed column": (text_of([TABLE[0].replace("update", "pass"), *FIVE[1:]]), "the header line differs"),
    "a line cut short": (text_of([*TABLE[:5], TABLE[5].rsplit("\t", 3)[0], SIZE, FIT]), "has 15 cells, not 18"),
    "a line with one cell too many": (text_of([*TABLE[:5], TABLE[5] + "\t1", SIZE, FIT]), "has 19 cells, not 18"),
    "a rate that is not a number": (
        text_of(changed(FIVE, 4, "rules_per_competition", "NaN")),
        NOT_WHAT_THE_COUNTS_GIVE,
    ),
    "a count that is text": (text_of(changed(FIVE, 4, "new_rules", "eight")), "is not a count"),
    "a negative count": (text_of(changed(FIVE, 4, "new_rules", "-8")), "is not a count"),
    "a rate that the counts do not give": (
        text_of(changed(FIVE, 4, "rules_per_competition", "0.13")),
        "rules_per_competition is '0.13', the counts give '0.33'",
    ),
    "a rate one step off the rounded value": (
        text_of(changed(FIVE, 4, "rules_per_competition", "0.34")),
        "rules_per_competition is '0.34', the counts give '0.33'",
    ),
    "a missing rate": (text_of(changed(FIVE, 4, "rules_per_competition", "")), "the counts give '0.33'"),
    "a created rate that the counts do not give": (
        text_of(changed(FIVE, 4, "created_per_competition", "0.75")),
        "created_per_competition is '0.75', the counts give '0.25'",
    ),
    "a running total of rules that the counts do not give": (
        text_of(changed(FIVE, 4, "cum_rules", "999")),
        "cum_rules is '999', the counts give '116'",
    ),
    "a missing running total of rules": (text_of(changed(FIVE, 2, "cum_rules", "")), "the counts give '90'"),
    "a running total of competitions that the counts do not give": (
        text_of(changed(FIVE, 4, "cum_competitions", "500")),
        "cum_competitions is '500', the counts give '120'",
    ),
    "more competitions with a check than competitions": (
        text_of(changed(FIVE, 4, "checked_competitions", "48")),
        "more competitions with a checked insight than competitions",
    ),
    "fewer checked insights than competitions that have one": (
        text_of(changed(FIVE, 4, "checked", "20")),
        "the checked insights are fewer than the competitions that have one",
    ),
    "more checked insights than insights": (
        text_of(changed(FIVE, 4, "checked", "101")),
        "or more than the insights",
    ),
    "more competitions without a check than insights without one": (
        text_of(changed(FIVE, 4, "checked_competitions", "11")),
        "more competitions without a checked insight than insights without a check",
    ),
    "insights under the rules that do not add up": (
        text_of(changed(FIVE, 4, "unplaced", "11")),
        "do not add up to the checked insights",
    ),
    "more new stack tokens than stack tokens": (
        text_of(changed(FIVE, 4, "new_stack_tokens", "501")),
        "more new stack tokens than stack tokens",
    ),
    "an update without the rules it created": (
        text_of(changed(changed(FIVE, 4, "created_rules", ""), 4, "created_per_competition", "")),
        "on the last wave of the update",
    ),
    "created rules on a wave that is not the last of its update": (
        text_of(changed(FIVE, 2, "created_rules", "7")),
        "on the last wave of the update",
    ),
    "created rules on a wave without an update": (
        text_of(changed(WITH_A_WAITING_WAVE, 5, "created_rules", "3")),
        "on the last wave of the update",
    ),
    "an update number without its counts": (text_of(changed(FIVE, 4, "new_rules", "")), "new_rules blank"),
    "a missing wave in the middle": (text_of([*TABLE[:3], *TABLE[4:], SIZE, FIT]), "is not wave 2"),
    "the last wave removed": (text_of([*TABLE[:5], SIZE, FIT]), "the size of the table is missing or differs"),
    "the last wave removed, one that waits for an update": (
        text_of([*WITH_A_WAITING_WAVE[:6], *WITH_A_WAITING_WAVE[7:]]),
        "the size of the table is missing or differs",
    ),
    "no line about the size": (text_of([*TABLE, FIT]), "the size of the table is missing or differs"),
    "another exponent in the line about the fit": (
        text_of([*TABLE, SIZE, FIT.replace("** 0.", "** 1.")]),
        "the line about the power law is missing or differs",
    ),
    "a second line about the fit": (
        text_of([*FIVE, "# no power law: fewer than two updated waves have a rule"]),
        "the line about the power law is missing or differs",
    ),
    "no line about the fit": (text_of([*TABLE, SIZE]), "the line about the power law is missing or differs"),
    "no wave late enough to draw": (
        text_of(printed([*FIVE_WAVES[:2], wave(2, 24, update=0, new_rules=20, created=9)])),
        "nothing to draw",
    ),
    "no wave with an update": (text_of(printed([wave(number, 24) for number in range(5)])), "nothing to draw"),
    "not a table at all": ("a\tb\n1\t2\n", "is not the only '# commit"),
    "an empty file": ("", "is not the only '# commit"),
}


@pytest.mark.parametrize("case", BROKEN)
def test_a_table_that_cannot_be_trusted_is_refused_before_any_file_is_written(case, tmp_path, capsys):
    text, message = BROKEN[case]
    folder = tmp_path / "figs"

    assert plot.main([str(write(tmp_path, text)), str(folder)]) == 2
    assert message in capsys.readouterr().err
    assert not folder.exists()


def test_a_missing_table_is_refused_before_any_file_is_written(tmp_path, capsys):
    folder = tmp_path / "figs"

    assert plot.main([str(tmp_path / "missing.tsv"), str(folder)]) == 2
    assert "missing.tsv" in capsys.readouterr().err
    assert not folder.exists()


def test_the_command_needs_a_table_and_a_folder(capsys):
    assert plot.main([]) == 2
    assert "Usage" in capsys.readouterr().err


def earlier_figure(tmp_path):
    folder = tmp_path / "figs"
    folder.mkdir()
    (folder / plot.FIGURE).write_bytes(b"earlier")
    return folder


def test_when_the_second_panel_cannot_be_drawn_the_figure_of_an_earlier_run_stays(tmp_path, monkeypatch):
    pytest.importorskip("matplotlib")
    monkeypatch.setenv("MPLCONFIGDIR", str(tmp_path / "mpl"))
    folder = earlier_figure(tmp_path)

    def fails(*_):
        raise RuntimeError("the second panel cannot be drawn")

    monkeypatch.setattr(plot, "draw_rates", fails)
    with pytest.raises(RuntimeError):
        plot.main([str(write(tmp_path, text_of(FIVE))), str(folder)])

    assert [path.name for path in folder.iterdir()] == [plot.FIGURE]
    assert (folder / plot.FIGURE).read_bytes() == b"earlier"


def test_when_the_file_cannot_be_put_in_place_the_command_fails_and_leaves_the_earlier_figure(
    tmp_path, capsys, monkeypatch
):
    folder = earlier_figure(tmp_path)
    monkeypatch.setattr(plot, "render", lambda *_: b"new")

    def fails(source, target):
        raise OSError("no space left")

    monkeypatch.setattr(plot.os, "replace", fails)

    assert plot.main([str(write(tmp_path, text_of(FIVE))), str(folder)]) == 1

    error = capsys.readouterr().err
    assert "no space left" in error and "is unchanged" in error
    assert [path.name for path in folder.iterdir()] == [plot.FIGURE]
    assert (folder / plot.FIGURE).read_bytes() == b"earlier"


def test_the_command_writes_one_png_with_both_panels(tmp_path, capsys, monkeypatch):
    pytest.importorskip("matplotlib")
    monkeypatch.setenv("MPLCONFIGDIR", str(tmp_path / "mpl"))
    folder = tmp_path / "figs"

    assert plot.main([str(write(tmp_path, text_of(WITH_A_WAITING_WAVE))), str(folder)]) == 0

    assert COMMIT[:7] in capsys.readouterr().out
    assert [path.name for path in folder.iterdir()] == [plot.FIGURE]
    assert (folder / plot.FIGURE).read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
    assert (folder / plot.FIGURE).stat().st_mode & 0o777 == 0o644
