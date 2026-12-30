import hashlib
import json
import subprocess
from pathlib import Path

import pytest
from click.testing import CliRunner

from tools import evaluator_lock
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


def test_the_code_that_reads_the_validation_settings_is_frozen_too():
    # [validation] の読み込みと綴りの検査。学習前の検査も台帳の「比較してよいか」も、この結果で決まる
    assert "utils/competition.py" in E.DEFAULT_FILES


def test_only_fold_tables_are_exempt_from_the_freeze_under_output(project):
    # 再発防止: fold 表のための例外が output/ 全体に効き、[evaluator] files に書いた output/ のコードを
    # 足しても、書き換えても、消しても「凍結中」のままで、digest も変わらなかった
    helper = project / "output/helper.py"
    helper.parent.mkdir()
    helper.write_text("CLIP = 0.0\n")
    E.freeze(project)
    before = E.code_digest(project)
    (project / E.SPEC_FILE).write_text('[evaluator]\nfiles = ["output/helper.py"]\n')
    assert E.verify(project)["changed"] == ["output/helper.py"]
    listed = E.code_digest(project)
    E.freeze(project, refreeze=True, reason="補助コードを評価器に加える")
    helper.write_text("CLIP = 0.5\n")
    assert E.verify(project)["changed"] == ["output/helper.py"]
    assert len({before, listed, E.code_digest(project)}) == 3
    helper.unlink()
    state = E.verify(project)
    assert (state["changed"], state["missing"]) == (["output/helper.py"], [])


@pytest.mark.parametrize("helper", ["output/folds/helper.py", "output/folds/sub/table.csv"])
def test_only_csv_tables_directly_under_output_folds_are_exempt(project, helper):
    # 再発防止: 例外を output/folds/ の下すべてに効かせていたので、そこに置いた .py や、さらに下のフォルダの
    # ファイルを [evaluator] files に書くと、足しても書き換えても「凍結中」のままだった
    path = project / helper
    path.parent.mkdir(parents=True)
    path.write_text("CLIP = 0.0\n")
    E.freeze(project)
    before = E.code_digest(project)
    (project / E.SPEC_FILE).write_text(f'[evaluator]\nfiles = ["{helper}"]\n')
    assert E.verify(project)["changed"] == [helper]
    assert E.code_digest(project) != before


def test_empty_experiment_toml_list_falls_back_to_defaults(project):
    (project / "competition/experiment.toml").write_text("[evaluator]\nfiles = []\n")
    assert E.evaluator_files(project) == list(E.DEFAULT_FILES)


@pytest.mark.parametrize(
    "text", ['[evaluator]\nfile = ["competition/post.py"]\n', "[evaluator]\nfiles = []\nextra = 1\n"]
)
def test_a_misspelled_key_in_the_evaluator_table_is_refused(project, text):
    # 再発防止: files の綴りを間違えると、足したつもりのファイルが黙って凍結から外れた
    (project / "competition/experiment.toml").write_text(text)
    with pytest.raises(E.EvaluatorError, match="files"):
        E.evaluator_files(project)


def test_missing_file_cannot_be_frozen(project):
    (project / "utils/folds.py").unlink()
    with pytest.raises(E.EvaluatorError, match="ありません"):
        E.freeze(project)


def test_frozen_paths_are_absolute(project):
    E.freeze(project)
    assert E.frozen_paths(project) == {(project / rel).resolve() for rel in E.DEFAULT_FILES}
    assert json.loads((project / E.LOCK_FILE).read_text())["generation"] == 1


def test_code_that_ranks_runs_and_verifies_the_freeze_is_frozen_too():
    # アンサンブルの採点と比較可否（hill_climb）、系列とベストの選び方（collect_results）、凍結の検査そのもの
    assert {"tools/hill_climb.py", "tools/collect_results.py", "utils/evaluator.py"} <= set(E.DEFAULT_FILES)


@pytest.mark.parametrize("helper", ["competition/metric_utils.py", "competition/parts/clip.py"])
def test_helpers_imported_by_the_metric_are_frozen_without_listing_them(project, helper):
    # 再発防止: metric.py が import する補助ファイルを書き換えても「凍結中（一致）」のままで、digest も同じだった
    path = project / helper
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("CLIP = 0.0\n")
    assert helper in E.freeze(project)["files"]
    before = E.code_digest(project)
    path.write_text("CLIP = 0.5\n")
    state = E.verify(project)
    assert (state["status"], state["changed"]) == ("changed", [helper])
    assert E.code_digest(project) != before


def test_refreeze_history_says_what_changed_and_from_which_code(project, monkeypatch):
    commits = iter(["c1", "c2"])
    monkeypatch.setattr(E, "_git_commit", lambda root: next(commits))
    fold = project / "output/folds/default.csv"
    fold.parent.mkdir(parents=True)
    fold.write_text("id,fold\n1,0\n")
    E.freeze(project)
    first_digest = E.code_digest(project)

    (project / "competition/metric.py").write_text("# 公式の定義に合わせてバグを修正\n")
    fold.unlink()
    (project / "output/folds/v2.csv").write_text("id,fold\n1,1\n")
    first, second = E.freeze(project, refreeze=True, reason="指標のバグ修正")["history"]
    assert (first["git_commit"], first["previous_digest"], first["changed"]) == ("c1", None, [])
    # 直したファイルだけでなく、対象から外れた表（default）と増えた表（v2）も残る
    assert second["changed"] == ["competition/metric.py", "output/folds/default.csv", "output/folds/v2.csv"]
    # 前の世代の digest は、その世代で学習した実験の台帳の eval_digest と同じ値
    assert (second["git_commit"], second["previous_digest"]) == ("c2", first_digest)


def test_history_written_by_an_older_version_can_still_be_refrozen_and_shown(project, monkeypatch):
    monkeypatch.setattr(E, "project_root", lambda: project)
    lock = E.freeze(project)
    lock["history"] = [{"generation": 1, "at": "2026-12-01T00:00:00+00:00", "reason": "初回の凍結"}]
    (project / E.LOCK_FILE).write_text(json.dumps(lock))
    (project / "utils/cv.py").write_text("# 直した\n")
    E.freeze(project, refreeze=True, reason="CV ループのバグ修正")
    shown = CliRunner().invoke(evaluator_lock.cli, ["status"])
    assert shown.exit_code == 0, shown.output
    assert "世代 1: 2026-12-01T00:00:00+00:00 初回の凍結" in shown.output
    assert "CV ループのバグ修正" in shown.output and "変更: utils/cv.py" in shown.output


def test_strict_verify_passes_only_when_frozen_and_unchanged(project, monkeypatch):
    monkeypatch.setattr(E, "project_root", lambda: project)

    def strict():
        return CliRunner().invoke(evaluator_lock.cli, ["verify", "--strict"]).exit_code

    assert strict() == E.EXIT_ERROR
    E.freeze(project)
    assert strict() == E.EXIT_OK
    (project / "utils/cv.py").write_text("# 変えた\n")
    assert strict() == E.EXIT_CHANGED


def test_evaluator_files_added_after_the_freeze_count_as_changed(project):
    # 再発防止: 凍結の記録にあるパスだけを照合していたので、あとから足した評価コードは「凍結中（一致）」のままだった
    E.freeze(project)
    late = project / "competition/late.py"
    late.write_text("CLIP = 0.5\n")
    assert (E.verify(project)["status"], E.verify(project)["changed"]) == ("changed", ["competition/late.py"])
    late.unlink()
    assert E.verify(project)["status"] == "frozen"

    (project / "postprocess.py").write_text("# しきい値の決め方\n")
    (project / "competition/experiment.toml").write_text('[evaluator]\nfiles = ["postprocess.py"]\n')
    assert E.verify(project)["changed"] == ["postprocess.py"]
    E.freeze(project, refreeze=True, reason="後処理を評価器に加える")
    assert E.verify(project)["status"] == "frozen"


def test_a_lock_written_before_a_file_joined_the_evaluator_needs_a_refreeze(project):
    lock = E.freeze(project)
    del lock["files"]["tools/hill_climb.py"]
    (project / E.LOCK_FILE).write_text(json.dumps(lock))
    assert E.verify(project)["changed"] == ["tools/hill_climb.py"]


def test_new_fold_tables_and_editor_backups_do_not_break_the_freeze(project):
    E.freeze(project)
    table = project / "output/folds/v2.csv"  # 凍結に入っていない表は、使おうとした実験の側で止まる（utils/runner.py）
    table.parent.mkdir(parents=True)
    table.write_text("id,fold\n1,0\n")
    digest = E.code_digest(project)
    backup = project / "competition/.ipynb_checkpoints/metric-checkpoint.py"
    backup.parent.mkdir()
    backup.write_text("# Jupyter が作る控え\n")
    assert E.verify(project) == {"status": "frozen", "generation": 1, "changed": [], "missing": []}
    assert E.code_digest(project) == digest


@pytest.mark.parametrize("spec", ["[evaluator\n", '[evaluator]\nfiles = ["../outside.py"]\n'])
def test_an_unreadable_file_list_is_not_reported_as_frozen(project, spec):
    # 一覧を読めなければ「評価器は増えていない」と言えない。例外で落とさず、直すファイルを示す
    E.freeze(project)
    (project / E.SPEC_FILE).write_text(spec)
    assert (E.verify(project)["status"], E.verify(project)["changed"]) == ("changed", [E.SPEC_FILE])


def test_dropping_a_file_from_the_list_after_the_freeze_counts_as_changed(project):
    # 再発防止: 一覧から外してもファイルが残っていれば「凍結中」のままなのに、digest だけが変わって系列が分かれた
    (project / "postprocess.py").write_text("# しきい値の決め方\n")
    (project / E.SPEC_FILE).write_text('[evaluator]\nfiles = ["postprocess.py"]\n')
    E.freeze(project)
    assert E.verify(project)["status"] == "frozen"
    (project / E.SPEC_FILE).write_text("[evaluator]\nfiles = []\n")
    assert (E.verify(project)["status"], E.verify(project)["changed"]) == ("changed", ["postprocess.py"])
    E.freeze(project, refreeze=True, reason="後処理を評価器から外す")
    assert E.verify(project)["status"] == "frozen"


@pytest.mark.parametrize("spec", ["[evaluator]\nfiles = 42\n", '[evaluator]\nfiles = "a.py"\n', 'evaluator = "bad"\n'])
def test_a_file_list_of_the_wrong_type_is_an_error_that_names_the_file(project, spec):
    E.freeze(project)
    (project / E.SPEC_FILE).write_text(spec)
    assert E.verify(project)["changed"] == [E.SPEC_FILE]
    with pytest.raises(E.EvaluatorError, match="experiment.toml"):
        E.evaluator_files(project)


# ---- 前のコミットの凍結の記録との照合（verify --base。CI が PR とプッシュで使う） ----------------------------


@pytest.fixture
def repo(project, monkeypatch):
    """Git で管理しているプロジェクト。(今の内容をコミットして SHA を返す関数, verify を呼ぶ関数) を返す。"""
    monkeypatch.setattr(E, "project_root", lambda: project)

    def git(*args):
        identity = ["-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false"]
        command = ["git", *identity, *args]
        return subprocess.run(command, cwd=project, check=True, capture_output=True, text=True).stdout.strip()

    def commit():
        git("add", "-A", "-f")
        git("commit", "-q", "--allow-empty", "-m", "x")
        return git("rev-parse", "HEAD")

    git("init", "-q")
    return commit, lambda *args: CliRunner().invoke(evaluator_lock.cli, ["verify", *args])


def edit_metric(project, text="# 指標をこっそり緩めた\n"):
    (project / "competition/metric.py").write_text(text)


def edit_lock(project, change):
    """凍結の記録を、手で書き換える（change は読み込んだ記録を直接変える）。"""
    path = project / E.LOCK_FILE
    lock = json.loads(path.read_text(encoding="utf-8"))
    change(lock)
    path.write_text(json.dumps(lock), encoding="utf-8")


def rehash_metric(project):
    """記録のハッシュだけを今の metric.py に合わせる（verify だけなら「凍結中（一致）」になる）。"""
    digest = hashlib.sha256((project / "competition/metric.py").read_bytes()).hexdigest()
    edit_lock(project, lambda lock: lock["files"].update({"competition/metric.py": digest}))


def test_deleting_the_lock_is_caught_against_the_base(project, repo):
    # 再発防止: 評価器を書き換えて凍結の記録を消した PR が、「未凍結」として CI を通った
    commit, verify = repo
    E.freeze(project)
    base = commit()
    edit_metric(project)
    (project / E.LOCK_FILE).unlink()
    assert verify().exit_code == E.EXIT_OK  # 記録が無いだけなら、まだ凍結していないプロジェクトと区別できない
    result = verify("--base", base)
    assert result.exit_code == E.EXIT_CHANGED and "削除" in result.output


@pytest.mark.parametrize(
    "content",
    [
        "",
        "{",
        "null",
        "[]",
        "{}",
        '{"generation": 2, "files": [], "history": []}',
        '{"generation": "2", "files": {}, "history": []}',
    ],
)
def test_a_lock_that_no_longer_reads_as_a_lock_counts_as_deleted(project, repo, content):
    commit, verify = repo
    E.freeze(project)
    base = commit()
    (project / E.LOCK_FILE).write_text(content)
    result = verify("--base", base)
    assert result.exit_code == E.EXIT_CHANGED and "削除" in result.output


def test_rewriting_the_hash_by_hand_is_caught_against_the_base(project, repo):
    # 再発防止: 評価器を書き換え、記録のハッシュを手で合わせた PR が、「凍結中（一致）」として CI を通った
    commit, verify = repo
    E.freeze(project)
    base = commit()
    edit_metric(project)
    rehash_metric(project)
    assert verify().exit_code == E.EXIT_OK
    result = verify("--base", base)
    assert result.exit_code == E.EXIT_CHANGED
    assert "手で書き換え" in result.output and "make refreeze REASON=" in result.output


@pytest.mark.parametrize("before", ["nothing", "refreeze"])
def test_rewriting_a_fold_table_hash_by_hand_is_caught(project, repo, before):
    # fold 表は Git 管理外なので、CI には記録のハッシュしか無い。台帳の eval_digest にも fold 表は入らない
    commit, verify = repo
    fold = project / "output/folds/default.csv"
    fold.parent.mkdir(parents=True)
    fold.write_text("id,fold\n1,0\n")
    E.freeze(project)
    base = commit()
    if before == "refreeze":
        fold.write_text("id,fold\n1,1\n")
        E.freeze(project, refreeze=True, reason="fold の作り方を直した")
        assert verify("--base", base).exit_code == E.EXIT_OK
    fold.unlink()
    edit_lock(project, lambda lock: lock["files"].update({"output/folds/default.csv": "0" * 64}))
    assert verify().exit_code == E.EXIT_OK
    assert verify("--base", base).exit_code == E.EXIT_CHANGED


def test_raising_only_the_generation_by_hand_is_caught(project, repo):
    commit, verify = repo
    E.freeze(project)
    base = commit()
    edit_lock(project, lambda lock: lock.update(generation=2))
    assert verify("--base", base).exit_code == E.EXIT_CHANGED


@pytest.mark.parametrize(
    "tamper",
    [
        lambda lock: lock.update(generation=1),
        lambda lock: lock["history"].pop(),
        lambda lock: lock["history"][-1].update(reason="  "),
        lambda lock: lock["history"][-1].pop("reason"),
        lambda lock: lock["history"].pop(0),
        lambda lock: lock["history"][0].update(reason="別の理由"),
    ],
    ids=["same-generation", "no-new-entry", "blank-reason", "no-reason", "old-entry-dropped", "old-entry-edited"],
)
def test_a_refreeze_record_damaged_by_hand_is_caught(project, repo, tamper):
    commit, verify = repo
    E.freeze(project)
    base = commit()
    edit_metric(project, "# 公式の定義に合わせてバグを修正\n")
    E.freeze(project, refreeze=True, reason="指標のバグ修正")
    edit_lock(project, tamper)
    assert verify().exit_code == E.EXIT_OK
    result = verify("--base", base)
    assert result.exit_code == E.EXIT_CHANGED and "手で書き換え" in result.output


@pytest.mark.parametrize(
    "tamper",
    [
        lambda lock: lock["history"].pop(1),
        lambda lock: lock["history"][1].update(reason=" "),
        lambda lock: lock["history"][1].pop("reason"),
        lambda lock: lock["history"].insert(1, dict(lock["history"][1])),
        lambda lock: lock.update(generation=10**12),
        lambda lock: lock["history"][1].update(generation=3),
    ],
    ids=["entry-dropped", "blank-reason", "no-reason", "entry-doubled", "generation-skipped", "entry-renumbered"],
)
def test_every_generation_since_the_base_needs_its_own_reason(project, repo, tamper):
    # 再発防止: 最後の履歴だけを見ていたので、世代 1 から 3 へ履歴1件で上げた記録や、途中の理由を消した記録が通った
    commit, verify = repo
    E.freeze(project)
    base = commit()
    for text in ("# 修正 2\n", "# 修正 3\n"):
        edit_metric(project, text)
        E.freeze(project, refreeze=True, reason="指標のバグ修正")
    assert verify("--base", base).exit_code == E.EXIT_OK
    edit_lock(project, tamper)
    assert verify().exit_code == E.EXIT_OK
    result = verify("--base", base)
    assert result.exit_code == E.EXIT_CHANGED and "手で書き換え" in result.output


def test_changing_the_evaluator_again_after_a_refreeze_needs_another_refreeze(project, repo):
    # 理由を書いて再凍結したあとで、別の変更をハッシュの書き換えで紛れ込ませる
    commit, verify = repo
    E.freeze(project)
    base = commit()
    edit_metric(project, "# 公式の定義に合わせてバグを修正\n")
    E.freeze(project, refreeze=True, reason="指標のバグ修正")
    edit_metric(project)
    rehash_metric(project)
    assert verify().exit_code == E.EXIT_OK
    assert verify("--base", base).exit_code == E.EXIT_CHANGED


def test_refreezing_passes_against_the_base(project, repo):
    commit, verify = repo
    E.freeze(project)
    base = commit()
    for generation in (2, 3):  # 1つの PR の中で2回再凍結してもよい
        edit_metric(project, f"# 修正 {generation}\n")
        assert verify("--base", base).exit_code == E.EXIT_CHANGED  # 再凍結するまでは通らない
        E.freeze(project, refreeze=True, reason="指標のバグ修正")
        result = verify("--base", base)
        assert result.exit_code == E.EXIT_OK and f"世代 {generation}" in result.output
    assert verify("--base", commit()).exit_code == E.EXIT_OK  # 記録が前のコミットと同じ


def test_refreezing_a_lock_written_by_an_older_version_passes(project, repo):
    commit, verify = repo
    E.freeze(project)
    first = {"generation": 1, "at": "2026-12-01T00:00:00+00:00", "reason": "初回の凍結"}
    edit_lock(project, lambda lock: lock.update(history=[first]))
    base = commit()
    edit_metric(project, "# 公式の定義に合わせてバグを修正\n")
    E.freeze(project, refreeze=True, reason="指標のバグ修正")
    assert verify("--base", base).exit_code == E.EXIT_OK


def test_a_base_without_a_lock_behaves_like_plain_verify(project, repo):
    commit, verify = repo
    base = commit()
    assert verify("--base", base).exit_code == E.EXIT_OK
    assert verify("--base", base, "--strict").exit_code == E.EXIT_ERROR
    E.freeze(project)  # 初回の凍結
    assert verify("--base", base, "--strict").exit_code == E.EXIT_OK
    edit_metric(project)
    assert verify("--base", base).exit_code == E.EXIT_CHANGED


@pytest.mark.parametrize("ref", ["no-such-ref", "f" * 40, "HEAD^{tree}", "--name-only", " "])
def test_a_base_that_cannot_be_read_is_an_error(project, repo, ref):
    commit, verify = repo
    E.freeze(project)
    commit()
    result = verify(f"--base={ref}")
    assert result.exit_code == E.EXIT_ERROR and "読めません" in result.output


def test_a_base_outside_a_git_repository_is_an_error(project, monkeypatch):
    monkeypatch.setattr(E, "project_root", lambda: project)
    E.freeze(project)
    result = CliRunner().invoke(evaluator_lock.cli, ["verify", "--base", "HEAD"])
    assert result.exit_code == E.EXIT_ERROR and "読めません" in result.output


def test_a_base_whose_lock_is_broken_is_an_error(project, repo):
    # 比べる元が壊れていると、記録が正しく更新されたかを確かめられない
    commit, verify = repo
    E.freeze(project)
    good = (project / E.LOCK_FILE).read_text(encoding="utf-8")
    (project / E.LOCK_FILE).write_text("{")
    base = commit()
    (project / E.LOCK_FILE).write_text(good, encoding="utf-8")
    result = verify("--base", base)
    assert result.exit_code == E.EXIT_ERROR and "読めません" in result.output


@pytest.mark.parametrize("ref", ["", "0" * 40, "0" * 64])
def test_no_base_is_announced_and_behaves_like_plain_verify(project, repo, ref):
    # GitHub は、新しいブランチの最初のプッシュで、前のコミットとして 0 だけの SHA を渡す
    _, verify = repo
    E.freeze(project)
    result = verify("--base", ref)
    assert result.exit_code == E.EXIT_OK and "比べるコミットがない" in result.output
    edit_metric(project)
    assert verify("--base", ref).exit_code == E.EXIT_CHANGED
