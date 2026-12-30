"""Behavior tests for tools/kb_saturation_plot.py: what it reads from a saved table, what it refuses, what it draws.

Design doc: docs/kaggle_kb_saturation.md
"""

import importlib.util
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
SAVED_TABLE = REPO / "docs" / "kaggle_kb_saturation" / "series_156bb61.tsv"

_spec = importlib.util.spec_from_file_location("kb_saturation_plot", REPO / "tools" / "kb_saturation_plot.py")
plot = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = plot
_spec.loader.exec_module(plot)

COMMIT = "0123456789abcdef0123456789abcdef01234567"
FIT_NOTE = "# power law through the running totals of 5 waves: rules = 7.02 * competitions ** 0.628; if it holds, ..."


def line(wave, competitions, update=None, new_rules=None, created=None, update_competitions=None, total=True):
    """One table line as kb_saturation.py prints it. Without `update` the wave waits for a pattern update."""
    cells = dict.fromkeys(plot.COLUMNS, "0")
    cells.update(
        wave=wave, competitions=competitions, checked_competitions=competitions, cum_competitions=24 * (wave + 1)
    )
    for name in (
        "update",
        "new_rules",
        "cum_rules",
        "rules_per_competition",
        "created_rules",
        "created_per_competition",
    ):
        cells[name] = ""
    if update is not None:
        cells.update(update=update, new_rules=new_rules, rules_per_competition=f"{new_rules / competitions:.2f}")
        cells["cum_rules"] = 10 * (wave + 1) if total else ""
    if created is not None:
        cells.update(created_rules=created, created_per_competition=f"{created / update_competitions:.2f}")
    return "\t".join(str(cells[name]) for name in plot.COLUMNS)


def table_text(lines, commit=f"# commit {COMMIT}", fit=FIT_NOTE, header=None):
    head = "\t".join(plot.COLUMNS) if header is None else header
    return "\n".join([commit, "# code kb_saturation.py aaaaaaaaaaaa kaggle_kb.py bbbbbbbbbbbb", head, *lines, fit, ""])


FIVE_WAVES = [
    line(0, 24, update=0, new_rules=40),
    line(1, 24, update=0, new_rules=30),
    line(2, 24, update=0, new_rules=20),
    line(3, 24, update=0, new_rules=18, created=48, update_competitions=96),
    line(4, 24, update=1, new_rules=8, created=6, update_competitions=24),
]


def write(tmp_path, text):
    path = tmp_path / "series.tsv"
    path.write_text(text, encoding="utf-8")
    return path


def series_of(tmp_path, lines, **parts):
    return plot.read_series(write(tmp_path, table_text(lines, **parts)))


def test_the_saved_table_of_the_record_gives_its_commit_its_waves_and_the_fitted_curve():
    series = plot.read_series(SAVED_TABLE)

    assert series.commit.startswith("156bb61")
    assert [wave.wave for wave in series.waves] == list(range(12))
    assert series.fit == (7.02, 0.628)
    assert plot.wave_rate(series.waves[11]) == 4 / 16
    assert [(update.waves, update.rate) for update in plot.update_rates(series.waves)] == [
        ((0, 1, 2, 3), 44 / 69),
        ((4,), 12 / 24),
        ((5, 6), 27 / 47),
        ((7, 8), 31 / 48),
        ((9,), 25 / 24),
        ((10,), 15 / 23),
        ((11,), 5 / 16),
    ]


def test_a_rate_is_the_count_over_the_competitions_and_not_the_rounded_column(tmp_path):
    series = series_of(tmp_path, FIVE_WAVES)

    assert series.waves[4].printed_rate == 0.33
    assert plot.wave_rate(series.waves[4]) == 8 / 24 <= plot.STOP_LINE


def test_a_wave_that_no_pattern_update_has_read_has_no_rate_and_is_named(tmp_path):
    series = series_of(tmp_path, [*FIVE_WAVES, line(5, 23)])

    assert plot.wave_rate(series.waves[5]) is None
    assert [wave for piece in plot.rate_plan(series).wave_runs for wave, _ in piece] == [3, 4]
    assert "no accepted pattern update has read wave 5 yet" in plot.rate_plan(series).subtitles[0]
    assert "no accepted pattern update has read wave 5 yet" in plot.growth_plan(series).subtitle
    assert plot.growth_plan(series).points == [(24, 10), (48, 20), (72, 30), (96, 40), (120, 50)]


def test_the_line_of_the_waves_breaks_at_a_wave_without_an_update(tmp_path):
    lines = [
        *FIVE_WAVES,
        line(5, 24),
        line(6, 24, update=2, new_rules=6, created=5, update_competitions=24, total=False),
    ]

    plan = plot.rate_plan(series_of(tmp_path, lines))

    assert [[wave for wave, _ in piece] for piece in plan.wave_runs] == [[3, 4], [6]]


def test_an_update_is_drawn_only_over_the_waves_it_read(tmp_path):
    lines = [
        *FIVE_WAVES[:3],
        line(3, 24, update=0, new_rules=18),
        line(4, 24),
        line(5, 24, update=0, new_rules=8, created=60, update_competitions=120, total=False),
    ]

    plan = plot.rate_plan(series_of(tmp_path, lines))

    assert plan.update_runs == [([3], 0.5), ([5], 0.5)]
    assert plan.update_marks == [(5, 0.5, "waves 0 to 5")]


def test_an_update_that_starts_before_the_first_drawn_wave_says_which_waves_it_read(tmp_path):
    plan = plot.rate_plan(series_of(tmp_path, FIVE_WAVES))

    assert plan.update_marks == [(3, 48 / 96, "waves 0 to 3"), (4, 6 / 24, "")]
    assert plan.subtitles[0] == "waves 0 to 2 are not drawn (1.67, 1.25, 0.83)"
    assert COMMIT[:7] in plan.subtitles[1]


def test_the_stop_line_stays_inside_the_figure_when_every_rate_is_below_it(tmp_path):
    lines = [
        *FIVE_WAVES[:3],
        line(3, 24, update=0, new_rules=4, created=12, update_competitions=96),
        line(4, 24, update=1, new_rules=4, created=4, update_competitions=24),
    ]

    assert plot.rate_plan(series_of(tmp_path, lines)).top > plot.STOP_LINE


def test_a_table_without_a_fit_says_so_and_has_no_curve(tmp_path):
    series = series_of(tmp_path, FIVE_WAVES, fit="# no power law: fewer than two updated waves have a rule")

    assert series.fit is None


BROKEN = {
    "no commit line": (table_text(FIVE_WAVES, commit="# made by hand"), "no '# commit"),
    "a short commit id": (table_text(FIVE_WAVES, commit="# commit 0123abc"), "no '# commit"),
    "another header": (table_text(FIVE_WAVES, header="a\tb"), "the header line differs"),
    "a renamed column": (
        table_text(FIVE_WAVES, header="\t".join(plot.COLUMNS).replace("update", "pass")),
        "the header line differs",
    ),
    "a line cut short": (table_text([*FIVE_WAVES[:4], FIVE_WAVES[4].rsplit("\t", 3)[0]]), "has 15 cells, not 18"),
    "a line with one cell too many": (table_text([*FIVE_WAVES[:4], FIVE_WAVES[4] + "\t1"]), "has 19 cells, not 18"),
    "a rate that is not a number": (
        table_text([*FIVE_WAVES[:4], FIVE_WAVES[4].replace("0.33", "NaN")]),
        "is not a finite number",
    ),
    "a count that is text": (
        table_text([*FIVE_WAVES[:4], FIVE_WAVES[4].replace("\t8\t", "\teight\t")]),
        "is not a number",
    ),
    "a rate that the counts do not give": (
        table_text([*FIVE_WAVES[:4], FIVE_WAVES[4].replace("0.33", "0.13")]),
        "its counts give",
    ),
    "a missing rate": (table_text([*FIVE_WAVES[:4], FIVE_WAVES[4].replace("0.33", "")]), "its counts give"),
    "a created rate that the counts do not give": (
        table_text([*FIVE_WAVES[:4], FIVE_WAVES[4].replace("0.25", "0.75")]),
        "the created rules per competition print",
    ),
    "a missing wave": (table_text([*FIVE_WAVES[:2], *FIVE_WAVES[3:]]), "is not wave 2"),
    "no line about the fit": (table_text(FIVE_WAVES, fit=""), "may be cut short"),
    "no wave late enough to draw": (table_text(FIVE_WAVES[:3]), "nothing to draw"),
    "no wave with an update": (table_text([line(wave, 24) for wave in range(5)]), "nothing to draw"),
    "not a table at all": ("a\tb\n1\t2\n", "no '# commit"),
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


def test_a_failure_while_drawing_leaves_the_figures_of_an_earlier_run_as_they_were(tmp_path, monkeypatch):
    folder = tmp_path / "figs"
    folder.mkdir()
    for name in plot.FIGURES:
        (folder / name).write_bytes(b"earlier")

    def fails(*_):
        raise RuntimeError("the second figure cannot be drawn")

    monkeypatch.setattr(plot, "render", fails)
    with pytest.raises(RuntimeError):
        plot.main([str(write(tmp_path, table_text(FIVE_WAVES))), str(folder)])

    assert sorted(path.name for path in folder.iterdir()) == sorted(plot.FIGURES)
    assert all((folder / name).read_bytes() == b"earlier" for name in plot.FIGURES)


def test_the_command_writes_both_figures_as_png(tmp_path, capsys, monkeypatch):
    pytest.importorskip("matplotlib")
    monkeypatch.setenv("MPLCONFIGDIR", str(tmp_path / "mpl"))
    folder = tmp_path / "figs"

    assert plot.main([str(SAVED_TABLE), str(folder)]) == 0

    assert "156bb61" in capsys.readouterr().out
    assert sorted(path.name for path in folder.iterdir()) == sorted(plot.FIGURES)
    for name in plot.FIGURES:
        assert (folder / name).read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
