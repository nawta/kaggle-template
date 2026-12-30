"""Behavior tests for tools/kb_saturation_plot.py: what it reads from a saved table, and when it writes figures.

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

HEADER = (
    "wave\tcompetitions\tchecked_competitions\tcum_competitions\tinsights\tchecked\tupdate\tnew_rules\tcum_rules\t"
    "rules_per_competition\tcreated_rules\tcreated_per_competition\tunder_earlier_rule\tunder_new_rule\tunplaced\t"
    "share_under_earlier_rule\tstack_tokens\tnew_stack_tokens"
)
TABLE = "\n".join(
    [
        "# commit 0123456789abcdef0123456789abcdef01234567",
        "# code kb_saturation.py aaaaaaaaaaaa kaggle_kb.py bbbbbbbbbbbb",
        HEADER,
        "0\t6\t6\t6\t38\t38\t0\t20\t20\t3.33\t\t\t0\t34\t4\t0.000\t238\t238",
        "1\t16\t16\t22\t118\t118\t0\t31\t51\t1.94\t\t\t61\t54\t3\t0.517\t763\t690",
        "2\t23\t23\t45\t160\t158\t0\t32\t83\t1.39\t\t\t114\t42\t2\t0.722\t942\t705",
        "3\t24\t24\t69\t176\t175\t0\t19\t102\t0.79\t44\t0.64\t140\t31\t4\t0.800\t1061\t761",
        "4\t24\t24\t93\t167\t167\t1\t22\t124\t0.92\t12\t0.50\t133\t29\t5\t0.796\t1048\t682",
        "5\t24\t23\t117\t170\t163\t2\t19\t143\t0.83\t\t\t123\t25\t15\t0.755\t1145\t758",
        "6\t24\t24\t141\t162\t161\t2\t13\t156\t0.54\t27\t0.57\t126\t22\t13\t0.783\t1111\t652",
        "7\t23\t23\t164\t145\t144\t\t\t\t\t\t\t\t\t\t\t900\t400",
        "# wave 5: insights without a supported or partial verdict, not counted: some-competition 7",
        "# power law through the running totals of 7 waves: rules = 7.02 * competitions ** 0.628; if it holds, ...",
        "",
    ]
)


@pytest.fixture
def table(tmp_path):
    path = tmp_path / "series.tsv"
    path.write_text(TABLE, encoding="utf-8")
    return path


def test_the_table_gives_its_commit_its_rows_and_the_fitted_curve(table):
    series = plot.read_series(table)

    assert series.commit == "0123456789abcdef0123456789abcdef01234567"
    assert [row["wave"] for row in series.rows] == [0, 1, 2, 3, 4, 5, 6, 7]
    assert series.rows[3]["rules_per_competition"] == 0.79
    assert series.fit == (7.02, 0.628)


def test_a_wave_that_no_pattern_update_has_read_has_no_rate(table):
    series = plot.read_series(table)

    assert series.rows[7]["rules_per_competition"] is None
    assert series.rows[7]["cum_rules"] is None


def test_a_table_without_the_fit_line_has_no_curve(tmp_path):
    path = tmp_path / "series.tsv"
    path.write_text("\n".join(line for line in TABLE.splitlines() if "power law" not in line), encoding="utf-8")

    assert plot.read_series(path).fit is None


def test_an_update_that_read_several_waves_spans_them(table):
    rates = plot.update_rates(plot.read_series(table).rows)

    assert [(u.first_wave, u.last_wave, u.created_per_competition) for u in rates] == [
        (0, 3, 0.64),
        (4, 4, 0.50),
        (5, 6, 0.57),
    ]


def test_a_file_that_is_not_the_table_is_refused_before_any_file_is_written(tmp_path, capsys):
    other = tmp_path / "other.tsv"
    other.write_text("a\tb\n1\t2\n", encoding="utf-8")
    folder = tmp_path / "figs"

    assert plot.main([str(other), str(folder)]) == 2
    assert "not a table of kb_saturation.py" in capsys.readouterr().err
    assert not folder.exists()


def test_a_missing_table_is_refused_before_any_file_is_written(tmp_path, capsys):
    folder = tmp_path / "figs"

    assert plot.main([str(tmp_path / "missing.tsv"), str(folder)]) == 2
    assert "missing.tsv" in capsys.readouterr().err
    assert not folder.exists()


def test_the_command_needs_a_table_and_a_folder(capsys):
    assert plot.main([]) == 2
    assert "Usage" in capsys.readouterr().err


def test_the_command_writes_both_figures_as_png(table, tmp_path, capsys, monkeypatch):
    pytest.importorskip("matplotlib")
    monkeypatch.setenv("MPLCONFIGDIR", str(tmp_path / "mpl"))
    folder = tmp_path / "figs"

    assert plot.main([str(table), str(folder)]) == 0

    assert "0123456" in capsys.readouterr().out
    for name in ("rules_growth.png", "rules_per_competition.png"):
        assert (folder / name).read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
