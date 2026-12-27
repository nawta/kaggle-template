import json

import pytest

from utils import evaluator as E


@pytest.fixture
def project(tmp_path):
    for rel in E.DEFAULT_FILES:
        path = tmp_path / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"# {rel}\n")
    return tmp_path


def test_unfrozen_project_reports_unfrozen(project):
    assert E.verify(project) == {"status": "unfrozen", "generation": 0, "changed": []}
    assert E.frozen_paths(project) == set()


def test_freeze_then_verify_then_detect_change(project):
    lock = E.freeze(project)
    assert lock["generation"] == 1 and set(lock["files"]) == set(E.DEFAULT_FILES)
    assert E.verify(project)["status"] == "frozen"

    (project / "competition/metric.py").write_text("# 指標をこっそり緩めた\n")
    state = E.verify(project)
    assert state["status"] == "changed" and state["changed"] == ["competition/metric.py"]


def test_deleting_a_frozen_file_counts_as_changed(project):
    E.freeze(project)
    (project / "utils/cv.py").unlink()
    assert E.verify(project)["changed"] == ["utils/cv.py"]


def test_refreeze_needs_a_reason_and_bumps_the_generation(project):
    E.freeze(project)
    with pytest.raises(E.EvaluatorError, match="既に凍結"):
        E.freeze(project)
    with pytest.raises(E.EvaluatorError, match="理由"):
        E.freeze(project, refreeze=True, reason="  ")

    (project / "competition/metric.py").write_text("# 公式の定義に合わせてバグを修正\n")
    lock = E.freeze(project, refreeze=True, reason="指標のバグ修正")
    assert lock["generation"] == 2
    assert [h["reason"] for h in lock["history"]] == ["初回の凍結", "指標のバグ修正"]
    assert E.verify(project) == {"status": "frozen", "generation": 2, "changed": []}


def test_fold_tables_are_frozen_too_when_they_exist(project):
    fold = project / "output/folds/default.csv"
    fold.parent.mkdir(parents=True)
    fold.write_text("id,fold\n1,0\n")
    assert "output/folds/default.csv" in E.freeze(project)["files"]
    fold.write_text("id,fold\n1,1\n")
    assert E.verify(project)["changed"] == ["output/folds/default.csv"]


def test_experiment_toml_overrides_the_default_file_list(project):
    (project / "competition/experiment.toml").write_text('[evaluator]\nfiles = ["competition/metric.py"]\n')
    assert E.evaluator_files(project) == ["competition/metric.py"]
    assert set(E.freeze(project)["files"]) == {"competition/metric.py"}


def test_empty_experiment_toml_list_falls_back_to_defaults(project):
    (project / "competition/experiment.toml").write_text("[evaluator]\nfiles = []\n")
    assert E.evaluator_files(project) == list(E.DEFAULT_FILES)


def test_missing_file_cannot_be_frozen(project):
    (project / "utils/folds.py").unlink()
    with pytest.raises(E.EvaluatorError, match="ありません"):
        E.freeze(project)


def test_frozen_paths_are_absolute(project):
    E.freeze(project)
    assert E.frozen_paths(project) == {(project / rel).resolve() for rel in E.DEFAULT_FILES}
    assert json.loads((project / E.LOCK_FILE).read_text())["generation"] == 1
