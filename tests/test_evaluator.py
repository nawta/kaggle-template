import json
from pathlib import Path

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
    assert E.verify(project) == {"status": "unfrozen", "generation": 0, "changed": [], "missing": []}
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
    assert E.verify(project) == {"status": "frozen", "generation": 2, "changed": [], "missing": []}


def test_fold_tables_are_frozen_too_when_they_exist(project):
    fold = project / "output/folds/default.csv"
    fold.parent.mkdir(parents=True)
    fold.write_text("id,fold\n1,0\n")
    assert "output/folds/default.csv" in E.freeze(project)["files"]
    fold.write_text("id,fold\n1,1\n")
    assert E.verify(project)["changed"] == ["output/folds/default.csv"]


def test_experiment_toml_adds_files_but_cannot_remove_the_defaults(project):
    # 雛形をコピーしただけ、一覧を書き換えただけで、結果を記録する側が凍結から外れないこと
    (project / "competition/postprocess.py").write_text("# しきい値の決め方\n")
    (project / "competition/experiment.toml").write_text(
        '[evaluator]\nfiles = ["competition/metric.py", "competition/postprocess.py"]\n'
    )
    assert E.evaluator_files(project) == [*E.DEFAULT_FILES, "competition/postprocess.py"]
    assert set(E.freeze(project)["files"]) == {*E.DEFAULT_FILES, "competition/postprocess.py"}
    (project / "utils/runner.py").write_text("# 比較可能の判定を緩めた\n")
    assert E.verify(project)["changed"] == ["utils/runner.py"]


def test_copying_the_template_does_not_change_the_evaluator_digest(project):
    # 評価器のハッシュが変わると台帳の系列が分かれ、ベースラインと以後の実験を比べられなくなる
    before = E.code_digest(project)
    template = Path(__file__).resolve().parent.parent / "competition" / "experiment.template.toml"
    (project / "competition/experiment.toml").write_text(template.read_text(encoding="utf-8"), encoding="utf-8")
    assert E.code_digest(project) == before
    assert E.evaluator_files(project) == list(E.DEFAULT_FILES)


def test_fold_tables_stay_frozen_even_when_the_file_list_omits_them(project):
    (project / "competition/experiment.toml").write_text('[evaluator]\nfiles = ["competition/metric.py"]\n')
    fold = project / "output/folds/default.csv"
    fold.parent.mkdir(parents=True)
    fold.write_text("id,fold\n1,0\n")
    assert E.evaluator_files(project) == [*E.DEFAULT_FILES, "output/folds/default.csv"]
    E.freeze(project)
    fold.write_text("id,fold\n1,1\n")
    assert E.verify(project)["changed"] == ["output/folds/default.csv"]


def test_fold_tables_on_a_linked_output_folder_can_be_listed(project, tmp_path_factory):
    # output/ を容量のあるディスクへのリンクにしている環境
    disk = tmp_path_factory.mktemp("disk")
    (disk / "folds").mkdir()
    (disk / "folds" / "default.csv").write_text("id,fold\n1,0\n")
    (project / "output").symlink_to(disk, target_is_directory=True)
    (project / "competition/experiment.toml").write_text('[evaluator]\nfiles = ["output/folds/default.csv"]\n')
    assert E.evaluator_files(project) == [*E.DEFAULT_FILES, "output/folds/default.csv"]
    assert len(E.code_digest(project)) == 12
    assert "output/folds/default.csv" in E.freeze(project)["files"]


def test_files_outside_the_project_cannot_be_listed(project):
    (project / "competition/experiment.toml").write_text('[evaluator]\nfiles = ["../elsewhere/metric.py"]\n')
    with pytest.raises(E.EvaluatorError, match="プロジェクトの中"):
        E.evaluator_files(project)


def test_fold_table_missing_on_a_fresh_clone_is_not_reported_as_tampering(project):
    # fold 表は Git 管理外。別の環境に clone した直後は無いのが普通で、最初の実行で作り直される
    fold = project / "output/folds/default.csv"
    fold.parent.mkdir(parents=True)
    fold.write_text("id,fold\n1,0\n")
    E.freeze(project)
    fold.unlink()
    state = E.verify(project)
    assert (state["status"], state["changed"], state["missing"]) == ("frozen", [], ["output/folds/default.csv"])
    fold.write_text("id,fold\n1,1\n")  # 作り直した内容が凍結時と違えば、変更として検出する
    assert E.verify(project)["changed"] == ["output/folds/default.csv"]


def test_code_digest_follows_evaluator_code_but_not_fold_tables(project):
    before = E.code_digest(project)
    assert before == E.code_digest(project)
    fold = project / "output/folds/default.csv"
    fold.parent.mkdir(parents=True)
    fold.write_text("id,fold\n1,0\n")
    assert E.code_digest(project) == before  # fold 表の違いは fold の fingerprint で別に見る
    (project / "utils/cv.py").write_text("# 採点の仕方を変えた\n")
    assert E.code_digest(project) != before


def test_the_recording_code_is_part_of_the_evaluator():
    # 「比較してよい実験か」を決める側（results.json を書くコード）も凍結の対象にしている
    assert {"utils/artifacts.py", "utils/runner.py"} <= set(E.DEFAULT_FILES)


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
