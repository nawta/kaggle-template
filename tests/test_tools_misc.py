"""小さめのツール（コンペ設定・fold CLI・凍結 CLI・push・upload・run_bg）のテスト。"""

import enum
import importlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
from dataclasses import asdict, dataclass, field, replace
from datetime import date
from pathlib import Path
from types import SimpleNamespace

import click
import pandas as pd
import pytest
from click.testing import CliRunner

from tools import _kaggle as K
from tools import evaluator_lock, make_folds, push_kaggle, upload_model
from utils import competition as C
from utils import evaluator as E

ROOT = Path(__file__).resolve().parent.parent


# ---- competition.toml ---------------------------------------------------------


def test_repo_competition_toml_has_exactly_the_documented_keys():
    comp = C.load_competition(ROOT)

    def keys(d, prefix=""):
        out = set()
        for k, v in d.items():
            out |= keys(v, f"{prefix}{k}.") if isinstance(v, dict) else {f"{prefix}{k}"}
        return out

    assert keys(comp) == keys(C.DEFAULTS)


def test_missing_file_gives_defaults_and_partial_file_is_merged(tmp_path):
    assert C.load_competition(tmp_path) == C.DEFAULTS
    (tmp_path / "competition").mkdir()
    (tmp_path / "competition/competition.toml").write_text('slug = "demo"\n[submission]\ndaily_limit = 3\n')
    comp = C.load_competition(tmp_path)
    assert comp["slug"] == "demo" and comp["submission"]["daily_limit"] == 3
    assert comp["submission"]["final_selections"] == 2
    assert C.DEFAULTS["slug"] == ""


def write_settings(root, text):
    (root / "competition").mkdir(exist_ok=True)
    (root / C.CONFIG_FILE).write_text(text, encoding="utf-8")


@pytest.mark.parametrize(
    ("text", "unknown", "valid"),
    [
        ('[validation]\ngroup_col = "patient_id"\n', "group_col", "group_column"),
        ("[submission]\ndaily_limt = 1\n", "daily_limt", "daily_limit"),
        ('[schedule]\nfinal_deadline = "2027-03-01"\n', "final_deadline", "final_submission_deadline"),
        ('[validaton]\ngroup_column = "patient_id"\n', "validaton", "validation"),  # 表の名前の綴り違い
        ("is_code_competiton = true\n", "is_code_competiton", "is_code_competition"),
        ('[evaluator]\nfiles = ["a.py"]\n', "evaluator", "validation"),  # 書く場所の間違い（experiment.toml の表）
        ('validation = "group"\n', "validation", "[validation]"),
    ],
)
def test_a_setting_no_tool_reads_is_refused_with_the_valid_names(tmp_path, text, unknown, valid):
    # 再発防止: 綴りを間違えた項目（group_col）は黙って無視され、守らせるつもりの分割が守られなかった
    write_settings(tmp_path, text)
    with pytest.raises(C.CompetitionError) as excinfo:
        C.load_competition(tmp_path)
    message = str(excinfo.value)
    assert C.CONFIG_FILE in message and re.search(rf"(?<!\w){unknown}(?!\w)", message) and valid in message


def test_a_settings_file_that_is_not_toml_is_refused_by_name(tmp_path):
    write_settings(tmp_path, "[validation\n")
    with pytest.raises(C.CompetitionError, match=re.escape(C.CONFIG_FILE)):
        C.load_competition(tmp_path)


def test_days_left_and_sample_path(tmp_path):
    assert C.days_left("2027-03-01", date(2027, 2, 27)) == 2
    assert C.days_left("2027-03-01T23:59:00Z", date(2027, 3, 2)) == -1
    assert C.days_left("", date(2027, 1, 1)) is None and C.days_left("来月", date(2027, 1, 1)) is None
    comp = {"submission": {"sample_submission": "input/demo/sample_submission.csv"}}
    assert C.sample_submission_path(comp, tmp_path) == tmp_path / "input/demo/sample_submission.csv"
    assert C.sample_submission_path({"submission": {"sample_submission": ""}}, tmp_path) is None


# ---- kaggle ヘルパー ------------------------------------------------------------


def test_username_resolution_order(monkeypatch, tmp_path):
    monkeypatch.setenv("KAGGLE_USERNAME", "from-env")
    assert K.kaggle_username() == "from-env"
    monkeypatch.delenv("KAGGLE_USERNAME")
    monkeypatch.setattr(K.Path, "home", lambda: tmp_path)
    assert K.kaggle_username() == K.DEFAULT_KAGGLE_USER
    (tmp_path / ".kaggle").mkdir()
    (tmp_path / ".kaggle/kaggle.json").write_text(json.dumps({"username": "from-file", "key": "x"}))
    assert K.kaggle_username() == "from-file"


def test_pick_reads_both_key_styles_and_skips_empty_values():
    assert K.pick({"publicScore": 0.5}, "public_score") == 0.5
    assert K.pick({"public_score": 0.5}, "publicScore") == 0.5
    assert K.pick({"publicScore": "", "score": 0.4}, "publicScore", "score") == 0.4
    assert K.pick({}, "x", default="d") == "d"
    assert K.to_float("0.25") == 0.25 and K.to_float("") is None and K.to_float(float("nan")) is None


def test_json_object_with_a_nested_array_is_not_mistaken_for_the_array():
    assert K.parse_json_output('{"numAllowedNow": 3, "history": [1, 2]}') == {"numAllowedNow": 3, "history": [1, 2]}
    assert K.parse_json_output('Using competition: demo\n{"numAllowedNow": 3, "history": [1, 2]}') == {
        "numAllowedNow": 3,
        "history": [1, 2],
    }
    assert K.parse_json_output('note [x]\n[{"ref": 1, "tags": {"a": 1}}]') == [{"ref": 1, "tags": {"a": 1}}]


@pytest.mark.parametrize(
    ("returncode", "stdout", "expected"),
    [
        (
            0,
            "Your private Dataset is being created. Please check progress at https://www.kaggle.com/datasets/u/d",
            "ok",
        ),
        (0, "Dataset version is being created. Please check progress at https://www.kaggle.com/u/error-analysis", "ok"),
        (0, "Kernel version 3 successfully pushed.  Please check progress at https://www.kaggle.com/code/u/k", "ok"),
        (1, "", "failed"),
        (0, "Dataset version creation error: See previous output", "failed"),  # CLI は終了コード 0 のまま
        (0, "Kernel push error: see previous output", "failed"),
        (0, "", "unknown"),
        (0, "The following are not valid tags and could not be added to the dataset: ['x']", "unknown"),
        # 再発防止: 指定した Dataset が無効でも CLI は「successfully pushed」と出す。入力の欠けたノートブックを
        # 成功として扱うと、実行して初めて落ちる（提出の時間を失う）
        (
            0,
            "The following are not valid dataset sources and could not be added to the kernel: ['u/demo-code']\n"
            "Kernel version 4 successfully pushed.  Please check progress at https://www.kaggle.com/code/u/k",
            "failed",
        ),
        (
            0,
            "The following are not valid tags and could not be added to the kernel: ['x']\n"
            "Kernel version 4 successfully pushed.  Please check progress at https://www.kaggle.com/code/u/k",
            "ok",  # タグが無効なだけなら、実行には影響しない
        ),
    ],
)
def test_push_outcome_does_not_trust_the_exit_code_alone(returncode, stdout, expected):
    out = SimpleNamespace(returncode=returncode, stdout=stdout, stderr="")
    assert K.push_outcome(out)[0] == expected


# ---- make_folds CLI -----------------------------------------------------------


@pytest.fixture
def fold_project(tmp_path, monkeypatch):
    for rel in E.DEFAULT_FILES:
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / rel).write_text("# x\n")
    pd.DataFrame({"id": range(40), "y": [0, 1] * 20, "g": [i // 4 for i in range(40)]}).to_csv(
        tmp_path / "train.csv", index=False
    )
    monkeypatch.setattr(E, "project_root", lambda: tmp_path)
    return tmp_path


def test_make_folds_cli_writes_table_and_meta(fold_project):
    args = ["--train", str(fold_project / "train.csv"), "--id-col", "id", "--strategy", "stratified_group"]
    result = CliRunner().invoke(make_folds.main, [*args, "--target-col", "y", "--group-col", "g", "--n-splits", "4"])
    assert result.exit_code == 0, result.output
    table = pd.read_csv(fold_project / "output/folds/default.csv")
    assert list(table.columns) == ["id", "fold"] and table["fold"].nunique() == 4
    meta = json.loads((fold_project / "output/folds/default.csv.meta.json").read_text())
    assert meta["strategy"] == "stratified_group" and meta["group_col"] == "g"


def test_make_folds_cli_keeps_ids_as_written(fold_project):
    # 先頭に 0 が付く id を数値として読むと、fold 表の id が "1" になり、実験側の "001" と一致しなくなる
    ids = [f"{i:03d}" for i in range(40)]
    pd.DataFrame({"id": ids, "y": [0, 1] * 20}).to_csv(fold_project / "padded.csv", index=False)
    args = ["--train", str(fold_project / "padded.csv"), "--id-col", "id", "--strategy", "kfold", "--name", "padded"]
    result = CliRunner().invoke(make_folds.main, args)
    assert result.exit_code == 0, result.output
    from utils.folds import load_folds

    assert load_folds(fold_project / "output/folds/padded.csv")["id"].tolist() == ids


def test_make_folds_cli_refuses_to_overwrite_without_force(fold_project):
    args = ["--train", str(fold_project / "train.csv"), "--id-col", "id", "--strategy", "kfold"]
    assert CliRunner().invoke(make_folds.main, args).exit_code == 0
    before = (fold_project / "output/folds/default.csv").read_text()
    again = CliRunner().invoke(make_folds.main, [*args, "--seed", "1"])
    assert again.exit_code == 2 and (fold_project / "output/folds/default.csv").read_text() == before
    E.freeze(fold_project)
    frozen = CliRunner().invoke(make_folds.main, [*args, "--seed", "1"])
    assert frozen.exit_code == 2 and "凍結中" in frozen.output
    forced = CliRunner().invoke(make_folds.main, [*args, "--seed", "1", "--force"])
    assert forced.exit_code == 0 and E.verify(fold_project)["status"] == "changed"
    # 凍結中の表を作り直したことと、再凍結が要ることを知らせる
    assert "警告: 凍結中の fold 表を作り直します" in forced.output and "make refreeze" in forced.output


def test_make_folds_cli_stops_on_a_misspelled_setting(fold_project):
    write_settings(fold_project, '[validation]\ngroup_col = "g"\n')
    args = ["--train", str(fold_project / "train.csv"), "--id-col", "id", "--strategy", "kfold"]
    stopped = CliRunner().invoke(make_folds.main, args)
    assert stopped.exit_code == 2 and "group_col" in stopped.output and "group_column" in stopped.output
    assert not (fold_project / "output/folds").exists()
    write_settings(fold_project, '[validation]\nstrategy = "kfold"\n')
    assert CliRunner().invoke(make_folds.main, args).exit_code == 0


@pytest.mark.parametrize(
    ("facts", "choice", "named"),
    [
        ('strategy = "group"', ["kfold"], ["strategy", "group", "kfold"]),
        ('group_column = "g"', ["kfold"], ["group_column", "--group-col g"]),
        ('group_column = "g"', ["group", "--group-col", "y"], ["group_column", "--group-col g"]),
        ('time_column = "date"', ["kfold"], ["time_column", "date", "save_folds"]),
        ('strategy = "time"\ntime_column = "date"', ["kfold"], ["time_column", "date", "save_folds"]),
    ],
)
def test_make_folds_cli_refuses_a_split_the_competition_forbids(fold_project, facts, choice, named):
    # 再発防止: [validation] に反する分割でも表ができ、凍結したあとの学習で初めて止まった
    write_settings(fold_project, f"[validation]\n{facts}\n")
    args = ["--train", str(fold_project / "train.csv"), "--id-col", "id", "--n-splits", "2"]
    for force in ([], ["--force"]):
        refused = CliRunner().invoke(make_folds.main, [*args, "--strategy", *choice, *force])
        assert refused.exit_code == 2 and isinstance(refused.exception, SystemExit), refused.output
        assert all(text in refused.output for text in named), refused.output
    assert not (fold_project / "output/folds").exists()


def test_make_folds_cli_makes_the_split_the_competition_asks_for(fold_project):
    write_settings(fold_project, '[validation]\nstrategy = "group"\ngroup_column = "g"\n')
    args = ["--train", str(fold_project / "train.csv"), "--id-col", "id", "--strategy", "group", "--group-col", "g"]
    made = CliRunner().invoke(make_folds.main, args)
    assert made.exit_code == 0, made.output


# ---- evaluator_lock CLI -------------------------------------------------------


def test_evaluator_cli_exit_codes(fold_project):
    run = CliRunner().invoke
    assert run(evaluator_lock.cli, ["verify"]).exit_code == 0
    assert run(evaluator_lock.cli, ["verify", "--strict"]).exit_code == E.EXIT_ERROR
    assert run(evaluator_lock.cli, ["freeze", "--reason", "CV 確定"]).exit_code == 0
    assert run(evaluator_lock.cli, ["freeze"]).exit_code == E.EXIT_ERROR
    assert run(evaluator_lock.cli, ["verify", "--strict"]).exit_code == 0
    (fold_project / "competition/metric.py").write_text("# changed\n")
    changed = run(evaluator_lock.cli, ["verify"])
    assert changed.exit_code == E.EXIT_CHANGED and "competition/metric.py" in changed.output
    assert run(evaluator_lock.cli, ["refreeze"]).exit_code != 0  # 理由なしは不可
    assert run(evaluator_lock.cli, ["refreeze", "--reason", "指標のバグ修正"]).exit_code == 0
    status = run(evaluator_lock.cli, ["status"])
    assert "世代 2" in status.output and "指標のバグ修正" in status.output


@pytest.mark.parametrize(
    ("rel", "text"),
    [
        (E.SPEC_FILE, '[evaluator]\nfile = ["a.py"]\n'),
        (E.SPEC_FILE, "[evaluator]\nfiles = 42\n"),
        (E.SPEC_FILE, "[evaluator\n"),
        (E.LOCK_FILE, "{"),
    ],
    ids=["misspelled-key", "wrong-type", "not-toml", "broken-lock"],
)
def test_evaluator_files_that_cannot_be_read_end_the_tools_with_the_reason(
    fold_project, code_project, rel, text, monkeypatch
):
    # 再発防止: [evaluator] の書き間違いが、理由の表示ではなくトレースバックになった
    monkeypatch.setattr(push_kaggle.C, "project_root", lambda: code_project)
    monkeypatch.setattr(K, "kaggle_username", lambda default=None: "nawta")
    monkeypatch.setattr(K, "run_kaggle", lambda *a, **k: pytest.fail("送信してはいけない"))
    assert fold_project == code_project
    (code_project / E.LOCK_FILE).unlink()
    (code_project / rel).write_text(text)
    for tool, args in (
        (evaluator_lock.cli, ["status"]),
        (evaluator_lock.cli, ["freeze"]),
        (evaluator_lock.cli, ["refreeze", "--reason", "x"]),
        (push_kaggle.cli, ["code", "--exp", "exp001_x"]),
        (push_kaggle.cli, ["code", "--exp", "exp001_x", "--execute"]),
    ):
        done = CliRunner().invoke(tool, args)
        assert done.exit_code == 1 and isinstance(done.exception, SystemExit), (args, done.exception)
        assert rel in done.output, (args, done.output)


# ---- push_kaggle --------------------------------------------------------------


def test_code_bundle_ships_every_file_the_evaluator_digest_covers():
    # Kaggle 側で計算する評価器のハッシュがローカルと一致するには、ハッシュの対象がすべて送られている必要がある。
    # 欠けると、Kaggle で学習した run が別の「系列」になり、ローカルの run と比べられなくなる
    shipped = {p.as_posix() for p in push_kaggle.collect_code_files(ROOT, ["exp000_sample"])}
    covered = {rel for rel in E.evaluator_files(ROOT) if (ROOT / rel).is_file()}
    assert covered - shipped == set()


def test_code_bundle_stops_when_the_evaluator_lists_a_file_outside_the_code_set(code_project):
    # [evaluator] files は凍結の対象を足すための一覧で、送ってよいファイルの一覧ではない。
    # 実験記録や検証用のデータを凍結に足しただけで、Kaggle へ送る束に入ってはいけない。
    # 黙って外すと Kaggle 側のハッシュが変わるので、名前を示して止める
    (code_project / "docs").mkdir()
    (code_project / "docs/experiments.md").write_text("private notes\n", encoding="utf-8")
    (code_project / "competition/experiment.toml").write_text(
        '[evaluator]\nfiles = ["docs/experiments.md", "utils/cv.py"]\n', encoding="utf-8"
    )
    with pytest.raises(click.ClickException) as excinfo:
        push_kaggle.collect_code_files(code_project, ["exp001_x"])
    assert "docs/experiments.md" in excinfo.value.message
    assert "utils/cv.py" not in excinfo.value.message


def test_the_places_named_when_the_bundle_stops_are_really_shipped(code_project):
    # 再発防止: 「utils/ か competition/ に置く」と案内していたが、そこから送るのはコードだけで、データのファイルは同じ理由で止まった
    def collect(rel):
        (code_project / rel).parent.mkdir(parents=True, exist_ok=True)
        (code_project / rel).write_text("")
        (code_project / E.SPEC_FILE).write_text(f'[evaluator]\nfiles = ["{rel}"]\n', encoding="utf-8")
        return {p.as_posix() for p in push_kaggle.collect_code_files(code_project, ["exp001_x"])}

    for rel in ("utils/thresholds.json", "competition/thresholds.json", "competition/helpers/extra.toml", "a.py"):
        with pytest.raises(click.ClickException) as excinfo:
            collect(rel)
        message = excinfo.value.message
        assert rel in message
    shipped = [
        ("utils/ と competition/ の .py", ("utils/extra.py", "competition/helpers/extra.py")),
        ("competition/ 直下の .toml", ("competition/extra.toml",)),
        (
            "選んだ実験フォルダの .py・.yaml・.yml・.json・.toml",
            [f"experiments/exp001_x/extra{suffix}" for suffix in (".py", ".yaml", ".yml", ".json", ".toml")],
        ),
    ]
    for place, examples in shipped:
        assert place in message
        for rel in examples:
            assert rel in collect(rel)


def test_code_bundle_accepts_an_evaluator_file_inside_the_chosen_experiment(code_project):
    # 送る実験フォルダの中のファイルを凍結対象に足しても、束には入るので止めない
    (code_project / "competition/experiment.toml").write_text(
        '[evaluator]\nfiles = ["experiments/exp001_x/pipeline.py"]\n', encoding="utf-8"
    )
    files = {p.as_posix() for p in push_kaggle.collect_code_files(code_project, ["exp001_x"])}
    assert "experiments/exp001_x/pipeline.py" in files


def test_code_bundle_stops_when_an_evaluator_file_is_withheld_as_a_secret(code_project):
    # 凍結対象のファイルが、認証情報らしいという理由で束から外れるなら、ハッシュが変わるので止める
    (code_project / "competition/experiment.toml").write_text(
        '[evaluator]\nfiles = ["experiments/exp001_x/settings.py"]\n', encoding="utf-8"
    )
    with pytest.raises(click.ClickException) as excinfo:
        push_kaggle.collect_code_files(code_project, ["exp001_x"])
    assert "experiments/exp001_x/settings.py" in excinfo.value.message


FROZEN_IN_BUNDLE = (
    "utils/cv.py",
    "competition/metric.py",
    "experiments/exp001_x/pipeline.py",
    "output/folds/default.csv",
)


@pytest.fixture
def frozen_code_project(code_project):
    """評価器を凍結した code_project（凍結の記録のファイルは、どれも Kaggle へ送る束に入る）。"""
    for rel in E.DEFAULT_FILES:
        (code_project / rel).parent.mkdir(parents=True, exist_ok=True)
        (code_project / rel).write_text("")
    (code_project / E.SPEC_FILE).write_text('[evaluator]\nfiles = ["experiments/exp001_x/pipeline.py"]\n')
    (code_project / E.LOCK_FILE).unlink()
    assert set(FROZEN_IN_BUNDLE) <= set(E.freeze(code_project)["files"])
    return code_project


def test_code_bundle_carries_everything_the_freeze_recorded(frozen_code_project):
    shipped = {p.as_posix() for p in push_kaggle.collect_code_files(frozen_code_project, ["exp001_x"])}
    assert set(E.read_lock(frozen_code_project)["files"]) <= shipped


@pytest.mark.parametrize("rel", FROZEN_IN_BUNDLE)
def test_nothing_is_pushed_while_a_frozen_file_is_gone(frozen_code_project, monkeypatch, rel):
    # 再発防止: 手元にあるファイルだけを確かめていたので、消えた評価器や、まだ作り直していない fold 表は、欠けたまま
    # 送れた。推論側は fold 表が無いと作り直すので、学習と違う分割になりうる
    (frozen_code_project / rel).unlink()
    monkeypatch.setattr(push_kaggle.C, "project_root", lambda: frozen_code_project)
    monkeypatch.setattr(K, "kaggle_username", lambda default=None: "nawta")
    monkeypatch.setattr(K, "run_kaggle", lambda *a, **k: pytest.fail("送信してはいけない"))
    for extra in ([], ["--execute"]):
        done = CliRunner().invoke(push_kaggle.cli, ["code", "--exp", "exp001_x", *extra])
        assert done.exit_code == 1 and isinstance(done.exception, SystemExit), done.output
        assert rel in done.output and E.LOCK_FILE in done.output
        assert not any(other in done.output for other in FROZEN_IN_BUNDLE if other != rel)


def test_code_bundle_stops_when_a_frozen_file_is_no_longer_listed(frozen_code_project):
    # 凍結のあとで一覧から外したファイル。本体は手元に残っているが、選んだ実験の外にあるので束に入らない
    (frozen_code_project / E.SPEC_FILE).unlink()
    assert push_kaggle.collect_code_files(frozen_code_project, ["exp001_x"])
    with pytest.raises(click.ClickException) as excinfo:
        push_kaggle.collect_code_files(frozen_code_project, ["exp002_y"])
    assert "experiments/exp001_x/pipeline.py" in excinfo.value.message


def test_code_files_cover_shared_code_and_the_chosen_experiment_only():
    files = [p.as_posix() for p in push_kaggle.collect_code_files(ROOT, ["exp000_sample"])]
    assert "utils/cv.py" in files and "competition/metric.py" in files
    assert any(f.startswith("experiments/exp000_sample/") and f.endswith(".py") for f in files)
    assert not any(f.startswith("experiments/expA00_sample/") for f in files)
    assert not any("__pycache__" in f or f.endswith(".md") for f in files)


@pytest.fixture
def code_project(tmp_path):
    """コードの Dataset に入るもの・入らないものを並べた小さなプロジェクト。"""
    files = {
        "utils/cv.py": "",
        "competition/metric.py": "",
        "competition/competition.toml": 'slug = "demo"\n',
        "competition/evaluator.lock.json": "{}",
        "experiments/__init__.py": "",
        "experiments/exp001_x/pipeline.py": "",
        "experiments/exp001_x/tokenizer.py": "",  # 認証情報ではない
        "experiments/exp001_x/token.py": "def count_tokens(text):\n    return len(text.split())\n",
        "experiments/exp001_x/password_policy.py": "MIN_LENGTH = 12\n",
        "experiments/exp001_x/settings.py": 'WANDB_API_KEY = "0123456789abcdef0123456789abcdef01234567"\n',
        "experiments/exp001_x/tokens.json": "{}",
        "experiments/exp001_x/service-account.json": "{}",
        "experiments/exp001_x/gcp_key.json": "{}",
        "experiments/exp001_x/netrc.json": "{}",
        "experiments/exp001_x/notes.json": '{"username": "u", "key": "0123456789abcdef0123456789abcdef"}',
        "experiments/exp001_x/special_tokens_map.json": "{}",
        "experiments/exp001_x/exp/001.yaml": "seed: 1\n",
        "experiments/exp001_x/kaggle.json": '{"username": "u", "key": "k"}',
        "experiments/exp001_x/.env": "WANDB_API_KEY=x\n",
        "experiments/exp001_x/access_token.json": "{}",
        "experiments/exp001_x/wandb/run-1/config.yaml": "",
        "experiments/exp001_x/outputs/2027-01-01/log.yaml": "",
        "experiments/exp001_x/__pycache__/pipeline.cpython-313.pyc": "",
        "experiments/exp002_y/pipeline.py": "",
        "output/folds/default.csv": "id,fold\n1,0\n",
        "output/folds/default.csv.meta.json": "{}",
        "output/experiments/exp001_x/001/oof.csv": "id,fold,target,pred\n",
        "output/experiments/exp001_x/001/results.json": '{"config": {"seed": 1}}',
        "output/experiments/exp001_x/001_seed=2/results.json": '{"config": {"seed": 2}}',
        "output/experiments/exp001_x/001/submission.csv": "id,target\n",
        "output/experiments/exp002_y/000/results.json": '{"config": {}}',
    }
    for rel, text in files.items():
        path = tmp_path / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
    return tmp_path


def test_code_dataset_carries_settings_and_fold_tables_but_no_credentials(code_project):
    files = {p.as_posix() for p in push_kaggle.collect_code_files(code_project, ["exp001_x"])}
    assert files == {
        "utils/cv.py",
        "competition/metric.py",
        "competition/competition.toml",  # 提出形式の設定（推論側の検査が学習時と同じになる）
        "experiments/__init__.py",
        "experiments/exp001_x/pipeline.py",
        "experiments/exp001_x/tokenizer.py",
        # 再発防止: 名前に token や password を含むだけのソースコードまで「認証情報」として落とし、
        # Kaggle 上で import に失敗していた。.py は名前ではなく中身で判断する
        "experiments/exp001_x/token.py",
        "experiments/exp001_x/password_policy.py",
        "experiments/exp001_x/special_tokens_map.json",
        "experiments/exp001_x/exp/001.yaml",
        "output/folds/default.csv",  # 学習と同じ fold 表
        "output/folds/default.csv.meta.json",
        # 学習で実際に使われた設定の記録（推論側はこれを読む）。予測や提出ファイルは送らない
        "output/experiments/exp001_x/001/results.json",
        "output/experiments/exp001_x/001_seed=2/results.json",
    }
    # 拡張子は対象だが名前が認証情報らしいもの。dry-run で「送らない」と表示する
    # （.env は拡張子が対象外なので、候補にも入らない）
    withheld = {p.as_posix(): why for p, why in push_kaggle.withheld_files(code_project, ["exp001_x"])}
    assert set(withheld) == {
        "experiments/exp001_x/kaggle.json",
        "experiments/exp001_x/access_token.json",
        # 再発防止: 複数形や別の呼び名の認証情報が、名前の規則をすり抜けていた
        "experiments/exp001_x/tokens.json",
        "experiments/exp001_x/service-account.json",
        "experiments/exp001_x/gcp_key.json",
        "experiments/exp001_x/netrc.json",
        # 名前は普通でも、中身が鍵に見えるもの
        "experiments/exp001_x/settings.py",
        "experiments/exp001_x/notes.json",
    }
    assert "名前" in withheld["experiments/exp001_x/tokens.json"]
    assert "中身" in withheld["experiments/exp001_x/settings.py"]
    assert "0123456789abcdef" not in "".join(withheld.values())  # 理由の表示に、鍵そのものを出さない


def test_nothing_is_pushed_while_a_setting_is_misspelled(code_project, monkeypatch):
    monkeypatch.setattr(push_kaggle.C, "project_root", lambda: code_project)
    monkeypatch.setattr(K, "kaggle_username", lambda default=None: "nawta")
    monkeypatch.setattr(K, "run_kaggle", lambda *a, **k: pytest.fail("送信してはいけない"))
    (code_project / "kernel").mkdir()
    (code_project / "kernel/inference.py").write_text("print('hi')\n")
    (code_project / "kernel/kernel-metadata.json").write_text(json.dumps(kernel_meta()))
    write_settings(code_project, 'slug = "demo"\n[code_competition]\ninternett = true\n')
    for args in (["code", "--exp", "exp001_x", "--execute"], ["kernel", "--execute"]):
        done = CliRunner().invoke(push_kaggle.cli, args)
        assert done.exit_code == 1 and isinstance(done.exception, SystemExit), (args, done.output)
        assert "internett" in done.output and "output_file" in done.output


@pytest.mark.parametrize("name", ["../secrets", "exp001_x/../..", "/etc", ""])
def test_experiment_names_cannot_point_outside_the_experiments_folder(code_project, name):
    with pytest.raises(Exception, match="フォルダ名"):
        push_kaggle.collect_code_files(code_project, [name])


def kernel_meta(**override):
    meta = {
        "id": "nawta/demo-inference",
        "title": "demo inference",
        "code_file": "inference.py",
        "language": "python",
        "kernel_type": "script",
        "is_private": "true",
        "enable_gpu": "false",
        "enable_internet": "false",
        "dataset_sources": ["nawta/demo-code"],
        "competition_sources": ["demo"],
        "kernel_sources": [],
        "model_sources": [],
    }
    return meta | override


def test_kernel_metadata_validation(tmp_path):
    (tmp_path / "inference.py").write_text("print('hi')\n")
    comp = C.load_competition(tmp_path) | {"slug": "demo", "is_code_competition": True}
    assert push_kaggle.validate_kernel_metadata(kernel_meta(), tmp_path, comp) == ([], [])

    cases = [
        ({"enable_internet": "true"}, "インターネット不可"),
        ({"enable_internet": True}, "インターネット不可"),
        ({"competition_sources": []}, "competition_sources"),
        ({"code_file": "missing.py"}, "code_file"),
        ({"kernel_type": "dashboard"}, "kernel_type"),
        ({"id": "<your-username>/demo"}, "ユーザー名/ノートブック名"),
        ({"dataset_sources": ["<your-username>/demo-code"]}, "雛形"),
        ({"title": ""}, "title"),
    ]
    for override, message in cases:
        errors, _ = push_kaggle.validate_kernel_metadata(kernel_meta(**override), tmp_path, comp)
        assert any(message in e for e in errors), (override, errors)

    _, warnings = push_kaggle.validate_kernel_metadata(kernel_meta(is_private="false"), tmp_path, comp)
    assert any("is_private" in w for w in warnings)


def test_missing_internet_setting_is_treated_as_enabled(tmp_path):
    # kaggle CLI は enable_internet を書かないと true として送る。書き忘れを「無効」と読まない
    (tmp_path / "inference.py").write_text("print('hi')\n")
    meta = kernel_meta()
    del meta["enable_internet"]
    no_internet = C.load_competition(tmp_path) | {"slug": "demo", "is_code_competition": True}
    errors, warnings = push_kaggle.validate_kernel_metadata(meta, tmp_path, no_internet)
    assert any("インターネット不可" in e for e in errors) and any("未指定" in w for w in warnings)
    allowed = no_internet | {"code_competition": {"internet": True}}
    errors, warnings = push_kaggle.validate_kernel_metadata(meta, tmp_path, allowed)
    assert errors == [] and any("未指定" in w for w in warnings)


@pytest.mark.parametrize(
    ("stdout", "exit_code"),
    [
        ("Kernel version 3 successfully pushed.  Please check progress at https://www.kaggle.com/code/u/k", 0),
        ("Kernel push error: see previous output", 1),  # CLI の終了コードは 0
        ("", 3),  # 成功とも失敗とも分からない
    ],
)
def test_kernel_push_reports_failures_the_cli_hides_behind_exit_code_zero(tmp_path, monkeypatch, stdout, exit_code):
    kernel_dir = tmp_path / "kernel"
    kernel_dir.mkdir()
    (kernel_dir / "inference.py").write_text("print('hi')\n")
    (kernel_dir / "kernel-metadata.json").write_text(json.dumps(kernel_meta(competition_sources=[])))
    monkeypatch.setattr(push_kaggle.C, "project_root", lambda: tmp_path)
    calls = []

    def fake(args, timeout=None):
        calls.append(args)
        return SimpleNamespace(returncode=0, stdout=stdout, stderr="")

    monkeypatch.setattr(K, "run_kaggle", fake)
    dry = CliRunner().invoke(push_kaggle.cli, ["kernel"])
    assert dry.exit_code == 0 and calls == [] and "dry-run" in dry.output
    done = CliRunner().invoke(push_kaggle.cli, ["kernel", "--execute"])
    assert done.exit_code == exit_code, done.output
    assert calls == [["kernels", "push", "-p", str(kernel_dir)]]


def test_code_push_stages_files_sends_them_and_cleans_up(code_project, monkeypatch):
    monkeypatch.setattr(push_kaggle.C, "project_root", lambda: code_project)
    monkeypatch.setattr(K, "kaggle_username", lambda default=None: "nawta")
    seen = {}

    def fake(args, timeout=None):
        stage = Path(args[args.index("-p") + 1])
        seen["args"] = args
        seen["files"] = sorted(p.relative_to(stage).as_posix() for p in stage.rglob("*") if p.is_file())
        return SimpleNamespace(returncode=0, stdout="Dataset version creation error: See previous output", stderr="")

    monkeypatch.setattr(K, "run_kaggle", fake)
    done = CliRunner().invoke(push_kaggle.cli, ["code", "--exp", "exp001_x", "--execute"])
    assert done.exit_code == 1 and "エラーを報告" in done.output
    assert seen["args"][:2] == ["datasets", "version"] and "dataset-metadata.json" in seen["files"]
    assert "experiments/exp001_x/kaggle.json" not in seen["files"] and "output/folds/default.csv" in seen["files"]
    assert "experiments/exp001_x/settings.py" not in seen["files"]
    # 送るファイルは毎回べつの一時フォルダに集め、終わったら消す（同時に2つ実行しても混ざらない）
    assert code_project not in Path(seen["args"][seen["args"].index("-p") + 1]).parents
    assert not Path(seen["args"][seen["args"].index("-p") + 1]).exists()
    assert not (code_project / "tmp").exists()
    dry = CliRunner().invoke(push_kaggle.cli, ["code", "--exp", "exp001_x"])
    assert "送らない（認証情報らしい名前）: experiments/exp001_x/kaggle.json" in dry.output
    assert "送らない（中身が認証情報らしい" in dry.output and "experiments/exp001_x/settings.py" in dry.output


def test_dry_run_only_entry_points_refuse_to_upload(code_project, model_dir, tmp_path, monkeypatch):
    # Makefile の dry-run のターゲットは KAGGLE_DRY_RUN_ONLY=1 を付けて呼ぶ。そこから --execute は通さない
    monkeypatch.setattr(push_kaggle.C, "project_root", lambda: code_project)
    monkeypatch.setattr(K, "kaggle_username", lambda default=None: "nawta")
    monkeypatch.setattr(K, "run_kaggle", lambda *a, **k: pytest.fail("送信してはいけない"))
    monkeypatch.setenv("KAGGLE_DRY_RUN_ONLY", "1")
    kernel_dir = tmp_path / "kernel"
    kernel_dir.mkdir()
    (kernel_dir / "inference.py").write_text("print('hi')\n")
    (kernel_dir / "kernel-metadata.json").write_text(json.dumps(kernel_meta()))
    for tool, args in (
        (push_kaggle.cli, ["code", "--exp", "exp001_x", "--execute"]),
        (push_kaggle.cli, ["kernel", "--dir", str(kernel_dir), "--execute"]),
        (upload_model.main, ["--dir", str(model_dir), "--title", "t", "--execute"]),
    ):
        done = CliRunner().invoke(tool, args)
        assert done.exit_code == 2 and "dry-run 専用" in done.output, (args, done.output)
    assert CliRunner().invoke(push_kaggle.cli, ["code", "--exp", "exp001_x"]).exit_code == 0


def test_push_commands_are_dry_run_by_default(monkeypatch):
    monkeypatch.setattr(K, "run_kaggle", lambda *a, **k: pytest.fail("dry-run で送信してはいけない"))
    result = CliRunner().invoke(push_kaggle.cli, ["code", "--exp", "exp000_sample", "--title", "demo-code"])
    assert result.exit_code == 0 and "dry-run" in result.output and "utils/cv.py" in result.output
    assert not (ROOT / "tmp" / "kaggle_code").exists()


# ---- upload_model -------------------------------------------------------------


@pytest.fixture
def model_dir(tmp_path, monkeypatch):
    run = tmp_path / "models" / "exp001_x" / "000"
    run.mkdir(parents=True)
    for name in ("best_model.pt", "config.yaml", "results.json", "oof.csv"):
        (run / name).write_text("x")
    monkeypatch.setattr(K, "kaggle_username", lambda default=None: "nawta")
    # このリポジトリで自律ループが動いている間（送信を断る）も、テストの結果が変わらないようにする
    monkeypatch.setattr(C, "project_root", lambda: tmp_path)
    return tmp_path / "models"


def test_upload_model_sends_nothing_unless_execute_is_given(model_dir, monkeypatch):
    monkeypatch.setattr(K, "run_kaggle", lambda *a, **k: pytest.fail("dry-run で送信してはいけない"))
    for flags in ([], ["--dry-run"]):  # 何も付けないときも dry-run（以前は既定で送っていた）
        result = CliRunner().invoke(upload_model.main, ["--dir", str(model_dir), "--title", "t", *flags])
        assert result.exit_code == 0, result.output
        assert "best_model.pt" in result.output and "config.yaml" in result.output
        assert "oof.csv" not in result.output and "dry-run" in result.output
    empty = CliRunner().invoke(upload_model.main, ["--dir", str(model_dir), "-e", ".onnx"])
    assert empty.exit_code != 0
    both = CliRunner().invoke(upload_model.main, ["--dir", str(model_dir), "--title", "t", "--execute", "--dry-run"])
    assert both.exit_code != 0 and "同時に指定できません" in both.output


@pytest.mark.parametrize(
    ("flags", "stdout", "exit_code", "command"),
    [
        (["--new"], "Your private Dataset is being created. Please check progress at https://x", 0, "create"),
        ([], "Dataset version is being created. Please check progress at https://x", 0, "version"),
        ([], "Dataset version creation error: See previous output", 1, "version"),
        ([], "", 3, "version"),
    ],
)
def test_upload_model_checks_what_the_cli_reported(model_dir, monkeypatch, flags, stdout, exit_code, command):
    seen = {}

    def fake(args, timeout=None):
        stage = Path(args[args.index("-p") + 1])
        seen["args"] = args
        seen["files"] = sorted(p.relative_to(stage).as_posix() for p in stage.rglob("*") if p.is_file())
        seen["meta"] = json.loads((stage / "dataset-metadata.json").read_text())
        return SimpleNamespace(returncode=0, stdout=stdout, stderr="")

    monkeypatch.setattr(K, "run_kaggle", fake)
    result = CliRunner().invoke(upload_model.main, ["--dir", str(model_dir), "--title", "t", "--execute", *flags])
    assert result.exit_code == exit_code, result.output
    assert seen["args"][:2] == ["datasets", command] and "--keep-tabular" in seen["args"]
    assert seen["args"][seen["args"].index("-r") + 1] == "tar"  # フォルダ構造を保つ
    assert seen["files"] == [
        "dataset-metadata.json",
        "exp001_x/000/best_model.pt",
        "exp001_x/000/config.yaml",
        "exp001_x/000/results.json",
    ]
    assert seen["meta"]["id"] == "nawta/t"
    stage = Path(seen["args"][seen["args"].index("-p") + 1])
    assert not stage.exists() and not (model_dir.parent / "tmp" / "upload_model").exists()


# ---- kernel/inference.py ------------------------------------------------------


class Kind(enum.Enum):
    A = 1
    B = 2


@dataclass
class ModelConfig:
    lr: float = 0.1
    depth: int = 3
    name: str = "gbdt"


@dataclass
class NestedConfig:
    """入れ子・辞書・列挙・省略可能な項目を持つ設定（Hydra の構造化設定でよく使う形）。"""

    debug: bool = False
    seed: int = 0
    model: ModelConfig = field(default_factory=ModelConfig)
    weights: dict[str, float] = field(default_factory=lambda: {"a": 1.0, "b": 2.0})
    class_weight: dict[int, float] = field(default_factory=dict)
    folds: list[int] = field(default_factory=lambda: [0, 1, 2])
    rates: list[float] = field(default_factory=list)
    tag: str | None = None
    kind: Kind = Kind.A
    cache: Path = Path("cache")


NESTED = SimpleNamespace(ExpConfig=NestedConfig)


@pytest.fixture
def inference(monkeypatch):
    """kernel/inference.py。main() が足す import パスを、テストのあとに元へ戻す。"""
    monkeypatch.setattr(sys, "path", list(sys.path))
    return importlib.import_module("kernel.inference")


@pytest.fixture
def code_dir(tmp_path):
    """コードの Dataset を展開したのと同じ中身のフォルダ（このリポジトリの output/ には左右されない）。"""
    target = tmp_path / "code"
    for rel in push_kaggle.collect_code_files(ROOT, ["exp000_sample"]):
        if rel.parts[0] == "output":
            continue
        (target / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / rel, target / rel)
    return target


def write_yaml(exp_dir, run, text):
    (exp_dir / "exp").mkdir(parents=True, exist_ok=True)
    (exp_dir / "exp" / f"{run}.yaml").write_text(text)
    return exp_dir


def test_inference_reads_the_yaml_the_way_hydra_does(inference, tmp_path):
    pipeline = importlib.import_module("experiments.exp000_sample.pipeline")
    exp_dir = ROOT / "experiments" / "exp000_sample"
    assert inference.load_run_config(pipeline, exp_dir, "default") == pipeline.ExpConfig()
    assert inference.load_run_config(pipeline, exp_dir, "001") == replace(pipeline.ExpConfig(), seed=634)
    assert inference.load_run_config(pipeline, exp_dir, "000").folds == [0]
    with pytest.raises(SystemExit, match="設定ファイルがありません"):
        inference.load_run_config(pipeline, exp_dir, "999")

    custom = write_yaml(tmp_path / "exp001_x", "002", "defaults:\n  - default@_here_\nseed: 5\nlearning_rte: 0.5\n")
    with pytest.raises(SystemExit, match="learning_rte"):  # 綴りの違う項目を黙って無視しない
        inference.load_run_config(pipeline, custom, "002")


def test_yaml_settings_are_merged_into_nested_defaults_with_hydra_types(inference, tmp_path):
    # 再発防止: 入れ子の設定を丸ごと dict で置き換えていた（書いていない項目の既定値が消える）。
    # また `lr: 1e-3` を PyYAML の既定のまま読むと文字列になり、Hydra（数値として読む）と食い違っていた
    text = """
defaults:
  - default@_here_
  - _self_
seed: "7"
debug: "yes"
model:
  lr: 1e-3
weights:
  b: 3
class_weight: {0: 1.5, 1: 2}
folds: [1]
rates: [1, 2.5e-1]
tag: 2024-01-01
kind: B
cache: /tmp/x
"""
    cfg = inference.load_run_config(NESTED, write_yaml(tmp_path / "exp", "001", text), "001")
    assert cfg == NestedConfig(
        debug=True,
        seed=7,
        model=ModelConfig(lr=0.001, depth=3, name="gbdt"),  # 書いていない depth と name は既定値のまま
        weights={"a": 1.0, "b": 3.0},  # dict は項目ごとに重ねる
        class_weight={0: 1.5, 1: 2.0},
        folds=[1],  # list は丸ごと置き換える
        rates=[1.0, 0.25],
        tag="2024-01-01",  # 日付らしい文字列を日付型に変えない
        kind=Kind.B,
        cache=Path("/tmp/x"),
    )
    assert isinstance(cfg.model.lr, float) and isinstance(cfg.weights["b"], float) and isinstance(cfg.seed, int)
    assert inference.load_run_config(NESTED, write_yaml(tmp_path / "exp", "002", "tag: null\n"), "002").tag is None


@pytest.mark.parametrize(
    ("body", "message"),
    [
        ("defaults:\n  - 001@_here_\nseed: 1\n", "defaults"),  # 別の設定を土台にする書き方は再現できない
        ("defaults:\n  - default@_here_\n  - override /env: gpu\n", "defaults"),
        ("model:\n  lr: fast\n", "model.lr"),
        ("seed: 1.5\n", "seed"),
        ("seed: true\n", "seed"),
        ("seed: null\n", "seed"),
        ("model: 3\n", "model"),
        ("model:\n  lrr: 1\n", "lrr"),
        ("tag: ${oc.env:TAG}\n", "補間"),
        ("seed: ???\n", "seed"),
        ("seed: 1\nseed: 2\n", "seed"),  # 同じ項目を2回書いている
        ("kind: C\n", "kind"),
        ("folds: 3\n", "folds"),
        ("folds: [a]\n", "folds"),
        ("- seed\n", "項目: 値"),
    ],
)
def test_yaml_that_cannot_be_reproduced_exactly_is_refused(inference, tmp_path, body, message):
    # Hydra と同じ結果になると言い切れない書き方は、黙って近い値で進めずに止める
    exp_dir = write_yaml(tmp_path / "exp", "001", body)
    with pytest.raises(SystemExit, match=message):
        inference.load_run_config(NESTED, exp_dir, "001")


def test_recorded_settings_come_back_exactly_as_the_training_run_used_them(inference, tmp_path):
    from utils import artifacts

    original = NestedConfig(
        seed=3,
        model=ModelConfig(lr=1e-3, depth=9, name="x"),
        weights={"b": 0.5},  # 既定値にある "a" を消した設定
        class_weight={0: 1.0, 2: 3.5},
        folds=[2, 0],
        rates=[0.1],
        tag="2024-01-01",
        kind=Kind.B,
        cache=Path("/data/cache"),
    )
    # results.json に書かれるのと同じ変換（utils/artifacts.py）を通す
    recorded = json.loads(json.dumps(artifacts._jsonable(asdict(original))))
    assert recorded["kind"] == "B" and recorded["class_weight"] == {"0": 1.0, "2": 3.5}
    rebuilt = inference.overlay(NestedConfig(), recorded, "config", merge_dicts=False)
    assert rebuilt == original
    assert list(rebuilt.class_weight) == [0, 2]  # JSON で文字列になったキーを、宣言された型に戻す
    assert "a" not in rebuilt.weights  # 記録は丸ごとの値。既定値と混ぜない
    with pytest.raises(SystemExit, match="removed_option"):  # 学習のあとで項目を消したコードとは組み合わせない
        inference.overlay(NestedConfig(), recorded | {"removed_option": 1}, "config", merge_dicts=False)


def record_run(code, exp, run, config, **extra):
    path = code / "output" / "experiments" / exp / run / "results.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"exp_name": f"{exp}/{run}", "config": config, **extra}))
    return path


def test_inference_prefers_the_settings_recorded_by_the_training_run(inference, code_dir, capsys):
    # 再発防止: コマンドラインで上書きして学習した run（001_alpha=0.001 など）を、推論側で再現する手段が無かった
    pipeline = importlib.import_module("experiments.exp000_sample.pipeline")
    trained = replace(pipeline.ExpConfig(), seed=634, alpha=0.001)
    record_run(code_dir, "exp000_sample", "001_alpha=0.001", asdict(trained))
    cfg, source = inference.resolve_config(pipeline, code_dir, "exp000_sample", "001_alpha=0.001")
    assert cfg == trained and "学習の記録" in source and "results.json" in source

    # 記録が無い run は yaml を読み直す。上書き付きの run には yaml が無いので、理由を付けて止める
    cfg, source = inference.resolve_config(pipeline, code_dir, "exp000_sample", "001")
    assert cfg == replace(pipeline.ExpConfig(), seed=634) and "001.yaml" in source and "学習の記録が無い" in source
    with pytest.raises(SystemExit, match="学習の記録"):
        inference.resolve_config(pipeline, code_dir, "exp000_sample", "001_seed=1")

    # yaml を学習のあとで書き換えていたら、記録のほうを使い、食い違いを知らせる
    record_run(code_dir, "exp000_sample", "001", asdict(replace(pipeline.ExpConfig(), seed=1)))
    cfg, source = inference.resolve_config(pipeline, code_dir, "exp000_sample", "001")
    assert cfg.seed == 1 and "001.yaml の内容は、この記録と違います" in source
    # コードに後から足した項目（記録に無い）は既定値になる。そのことも知らせる
    partial = {k: v for k, v in asdict(pipeline.ExpConfig()).items() if k != "alpha"}
    record_run(code_dir, "exp000_sample", "002", partial)
    cfg, source = inference.resolve_config(pipeline, code_dir, "exp000_sample", "002")
    assert cfg == pipeline.ExpConfig() and "記録に無い項目は既定値" in source and "alpha" in source
    # 壊れた記録は、黙って yaml に切り替えずに止める
    record_run(code_dir, "exp000_sample", "001", {}).write_text("{broken")
    with pytest.raises(SystemExit, match="読めません"):
        inference.resolve_config(pipeline, code_dir, "exp000_sample", "001")


def test_inference_reproduces_the_training_submission(inference, code_dir, tmp_path):
    pipeline = importlib.import_module("experiments.exp000_sample.pipeline")
    cfg = replace(pipeline.ExpConfig(), seed=634)  # exp/001.yaml と同じ設定
    pipeline.run(
        cfg, exp_name="exp000_sample/001", output_dir=tmp_path / "train", input_dir=tmp_path, folds_dir=tmp_path / "f"
    )
    out = tmp_path / "kaggle_out"
    inference.main(["--exp", "exp000_sample", "--run", "001", "--code-dir", str(code_dir), "--output-dir", str(out)])
    trained = pd.read_csv(tmp_path / "train" / "submission.csv")
    inferred = pd.read_csv(out / "submission.csv")
    pd.testing.assert_frame_equal(trained, inferred)
    assert (out / "work" / "folds" / "sample.csv").is_file()  # fold 表が同梱されていないので、同じ条件で作った


def test_inference_uses_the_fold_table_and_settings_shipped_with_the_code(inference, code_dir, tmp_path, capsys):
    # 再発防止: 推論側が同梱の fold 表を使うことを確かめるテストが無かった（外しても全テストが通った）
    from utils import folds as F

    pipeline = importlib.import_module("experiments.exp000_sample.pipeline")
    cfg = replace(pipeline.ExpConfig(), seed=634, alpha=0.5)
    train, _, _ = pipeline.load_data(cfg, None)
    # 設定（kfold・seed 42）から作り直した表とは中身が違う fold 表。作成条件の記録は設定と同じ
    table = F.make_folds(train["id"], n_splits=cfg.n_splits, seed=123)
    regenerated = F.make_folds(train["id"], n_splits=cfg.n_splits, seed=cfg.fold_seed)
    assert F.fold_fingerprint(table) != F.fold_fingerprint(regenerated)
    meta = {"strategy": cfg.fold_strategy, "n_splits": cfg.n_splits, "seed": cfg.fold_seed, "stratify_bins": None}
    F.save_folds(table, code_dir / "output" / "folds" / "sample.csv", meta=meta)
    record_run(code_dir, "exp000_sample", "001_alpha=0.5", asdict(cfg))

    out = tmp_path / "kaggle_out"
    inference.main(
        ["--exp", "exp000_sample", "--run", "001_alpha=0.5", "--code-dir", str(code_dir), "--output-dir", str(out)]
    )
    record = json.loads((out / "work" / "results.json").read_text())
    assert record["folds"]["fingerprint"] == F.fold_fingerprint(table)
    assert record["config"]["alpha"] == 0.5 and record["seed"] == 634
    assert not (out / "work" / "folds").exists() and (out / "submission.csv").is_file()
    printed = capsys.readouterr().out
    assert "設定: 学習の記録" in printed and "fold 表: " in printed and "output/folds/sample.csv" in printed


def test_inference_refuses_debug_configs_and_finds_inputs_wherever_kaggle_puts_them(
    inference, code_dir, tmp_path, monkeypatch
):
    pipeline = importlib.import_module("experiments.exp000_sample.pipeline")
    monkeypatch.setattr(inference, "resolve_config", lambda *a: (replace(pipeline.ExpConfig(), debug=True), "テスト"))
    with pytest.raises(SystemExit, match="debug"):
        inference.main(["--exp", "exp000_sample", "--code-dir", str(code_dir), "--output-dir", str(tmp_path / "o")])

    (tmp_path / "input" / "competitions" / "demo").mkdir(parents=True)
    (tmp_path / "input" / "demo-code" / "utils").mkdir(parents=True)
    assert inference.find_input("demo", tmp_path / "input") == tmp_path / "input" / "competitions" / "demo"
    assert inference.find_input("demo-code", tmp_path / "input") == tmp_path / "input" / "demo-code"
    assert inference.find_input("nothing", tmp_path / "input") is None
    assert inference.find_input("demo", tmp_path / "no-such-dir") is None


# ---- run_bg.sh ----------------------------------------------------------------


def run_bg(tmp_path, *args):
    env = os.environ | {"RUN_BG_DIR": str(tmp_path / "runs")}
    return subprocess.run(["bash", str(ROOT / "tools/run_bg.sh"), *args], capture_output=True, text=True, env=env)


def test_run_bg_records_exit_codes_for_success_and_failure(tmp_path):
    assert run_bg(tmp_path, "start", "ok", "--", "bash", "-c", "echo hello; exit 0").returncode == 0
    assert run_bg(tmp_path, "start", "ng", "--", "bash", "-c", "echo boom >&2; exit 3").returncode == 0
    assert run_bg(tmp_path, "wait", "ok", "30").returncode == 0
    failed = run_bg(tmp_path, "wait", "ng", "30")
    assert failed.returncode == 3 and "EXIT=3" in failed.stdout and "boom" in failed.stdout
    status = run_bg(tmp_path, "status").stdout
    assert "done" in status and "failed(3)" in status
    tail = run_bg(tmp_path, "tail", "ok").stdout
    assert "hello" in tail and "EXIT=0" in tail


def test_run_bg_refuses_duplicate_names_and_can_stop_a_job(tmp_path):
    assert run_bg(tmp_path, "start", "long", "--", "sleep", "60").returncode == 0
    assert "running" in run_bg(tmp_path, "status").stdout
    assert run_bg(tmp_path, "start", "long", "--", "sleep", "60").returncode == 2
    assert run_bg(tmp_path, "stop", "long").returncode == 0
    for _ in range(50):
        if "running" not in run_bg(tmp_path, "status").stdout:
            break
        time.sleep(0.1)
    assert "running" not in run_bg(tmp_path, "status").stdout


def test_run_bg_rejects_bad_usage(tmp_path):
    assert run_bg(tmp_path, "start", "bad name", "--", "true").returncode == 2
    assert run_bg(tmp_path, "start", "x").returncode == 2
    assert run_bg(tmp_path, "tail", "nothing").returncode == 2
    assert run_bg(tmp_path).returncode == 2
    assert "ジョブはありません" in run_bg(tmp_path, "status").stdout


def test_run_bg_does_not_confuse_job_names_that_end_the_same_way(tmp_path):
    # baseline を指定したのに exp001_baseline の記録を見る、という取り違えをしない
    assert run_bg(tmp_path, "start", "baseline", "--", "bash", "-c", "echo first; exit 0").returncode == 0
    assert run_bg(tmp_path, "wait", "baseline", "30").returncode == 0
    assert run_bg(tmp_path, "start", "exp001_baseline", "--", "bash", "-c", "echo second; exit 4").returncode == 0
    assert run_bg(tmp_path, "wait", "exp001_baseline", "30").returncode == 4
    plain = run_bg(tmp_path, "wait", "baseline", "30")
    assert plain.returncode == 0 and "first" in plain.stdout and "second" not in plain.stdout
    assert "first" in run_bg(tmp_path, "tail", "baseline").stdout


def test_run_bg_stop_records_the_exit_and_takes_child_processes_with_it(tmp_path):
    marker = f"run-bg-test-{os.getpid()}"
    script = f"sleep 300 & exec -a {marker} sleep 300"
    assert run_bg(tmp_path, "start", "tree", "--", "bash", "-c", script).returncode == 0
    time.sleep(0.5)
    assert run_bg(tmp_path, "stop", "tree").returncode == 0
    for _ in range(50):
        if "failed(143)" in run_bg(tmp_path, "status").stdout:
            break
        time.sleep(0.1)
    assert "failed(143)" in run_bg(tmp_path, "status").stdout  # 止めたことが記録に残る（成功にも died にもならない）
    assert "EXIT=143" in run_bg(tmp_path, "tail", "tree").stdout
    time.sleep(0.3)
    leftover = subprocess.run(["pgrep", "-f", marker], capture_output=True, text=True).stdout.strip()
    assert leftover == "", "stop したあとに子プロセスが残っている"


def test_run_bg_stop_kills_a_job_that_ignores_sigterm_and_records_it(tmp_path):
    # TERM を無視するジョブ（学習の途中で応答しなくなったプロセスなど）は、猶予のあと KILL で止める。
    # 包みのシェルも一緒に止まるので、終了の記録（EXIT=137）は stop が代わりに残す
    marker = f"run-bg-stubborn-{os.getpid()}"
    script = f'trap "" TERM; exec -a {marker} sleep 300'
    assert run_bg(tmp_path, "start", "stubborn", "--", "bash", "-c", script).returncode == 0
    time.sleep(0.5)
    env = os.environ | {"RUN_BG_DIR": str(tmp_path / "runs"), "RUN_BG_STOP_GRACE": "1"}
    started = time.time()
    done = subprocess.run(
        ["bash", str(ROOT / "tools/run_bg.sh"), "stop", "stubborn"], capture_output=True, text=True, env=env
    )
    assert done.returncode == 0 and "KILL" in done.stdout, done.stdout + done.stderr
    assert time.time() - started < 15
    assert "failed(137)" in run_bg(tmp_path, "status").stdout
    assert "EXIT=137" in run_bg(tmp_path, "tail", "stubborn").stdout
    time.sleep(0.3)
    leftover = subprocess.run(["pgrep", "-f", marker], capture_output=True, text=True).stdout.strip()
    assert leftover == "", "stop したあとにプロセスが残っている"


def test_run_bg_does_not_report_an_unrelated_process_as_a_running_job(tmp_path):
    runs = tmp_path / "runs"
    runs.mkdir()
    (runs / "20270101-000000_stale.cmd").write_text("x\n")
    (runs / "20270101-000000_stale.log").write_text("# started\n")
    # 再起動などで、記録に残った PID が別のプロセスに使い回された状態。コマンドラインに run_bg という
    # 文字を含むだけのプロセス（`run_bg.sh wait` や、このテストを -k run_bg で流した pytest）も別物として扱う
    other = subprocess.Popen(["bash", "-c", "sleep 30; true", "run_bg.sh wait x"])
    try:
        (runs / "20270101-000000_stale.pid").write_text(f"{other.pid}\n")
        assert "died" in run_bg(tmp_path, "status").stdout
    finally:
        other.kill()
        other.wait()
    (runs / "20270101-000000_stale.pid").write_text(f"{os.getpid()}\n")
    assert "died" in run_bg(tmp_path, "status").stdout
    assert run_bg(tmp_path, "start", "stale", "--", "true").returncode == 0  # 同名のジョブを始められる


SHELL_SCRIPTS = sorted([*ROOT.glob("tools/*.sh"), *ROOT.glob(".claude/skills/*/scripts/*.sh"), ROOT / "Makefile"])


@pytest.mark.parametrize("script", SHELL_SCRIPTS, ids=lambda p: str(p.relative_to(ROOT)))
def test_shell_scripts_brace_variables_that_touch_japanese_text(script):
    # 再発防止: macOS の bash 3.2 は「$name（」の「（」の1バイト目まで変数名として読み、
    # set -u で「unbound variable」になって落ちる。`${name}（` と書けば区切れる。
    # Makefile のレシピは `$$name` がシェルの `$name` になるので、同じ並びを探す
    text = script.read_text(encoding="utf-8")
    assert re.findall(r"\$[A-Za-z_][A-Za-z0-9_]*[^\x00-\x7F]", text) == []


def test_run_bg_validates_numbers(tmp_path):
    assert run_bg(tmp_path, "start", "n", "--", "true").returncode == 0
    assert run_bg(tmp_path, "wait", "n", "soon").returncode == 2
    assert run_bg(tmp_path, "tail", "n", "many").returncode == 2
