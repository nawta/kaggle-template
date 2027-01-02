"""設定ファイル・スキル・ドキュメントの整合性テスト。

「文書に書いてあるファイルやコマンドが実在する」「スキルの定義が Claude Code の形式に合っている」
といった、放っておくと静かに腐る部分を機械で確かめる。
"""

import fnmatch
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

from tools import push_kaggle
from utils import competition as C

yaml = pytest.importorskip("yaml")

ROOT = Path(__file__).resolve().parent.parent
SKILLS = sorted(p.parent for p in (ROOT / ".claude/skills").glob("*/SKILL.md"))
AGENTS = sorted((ROOT / ".claude/agents").glob("*.md"))
RULES = sorted((ROOT / ".claude/rules").glob("*.md"))
# 人や機械が読む文書。ここに書かれたパス・コマンド・スキル名が実在するかを確かめる
DOCS = (
    [
        ROOT / name
        for name in (
            "AGENTS.md",
            "CLAUDE.md",
            "README.md",
            "KAGGLE_DIRECTION.md",
            "docs/agentic_kaggle.md",
            "docs/review4.md",
            "docs/anti_patterns.md",
            "docs/hypotheses.md",
            "docs/experiments.md",
            "kernel/README.md",
            "survey/discussion/README.md",
            "survey/writeups/README.md",
            "survey/models/README.md",
            "survey/leak_scan/README.md",
        )
    ]
    + [d / "SKILL.md" for d in SKILLS]
    + AGENTS
    + RULES
)

SKILL_KEYS = {
    "name",
    "description",
    "when_to_use",
    "argument-hint",
    "arguments",
    "disable-model-invocation",
    "user-invocable",
    "allowed-tools",
    "disallowed-tools",
    "model",
    "effort",
    "context",
    "agent",
    "background",
    "hooks",
    "paths",
    "shell",
}
# 実行時に作られる、または利用者が作るファイル（文書には出てくるが、リポジトリには無くてよい）
GENERATED = {
    "competition/experiment.toml",
    "competition/evaluator.lock.json",
    "kernel/kernel-metadata.json",
    "docs/submissions.csv",
    "docs/solution.md",
    "survey/notebooks.md",
    "survey/discussion/discussion_insights.md",
    "logs/Log_2026-04-18.md",
}
# clone 元を上書きする環境変数: (スキル名, 既定の clone 元)
EXTERNAL_SKILL_REPOS = {
    "KAGGLE_DISCUSSION_SKILL_REPO": ("kaggle-discussion-sync", "git@github.com:nawta/Kaggle_Discussion_MCP.git"),
    "KAGGLE_WRITEUP_SKILL_REPO": ("kaggle-writeup-fetch", "git@github.com:nawta/Kaggle_WriteUp_SKILL.git"),
    "KAGGLE_MODEL_SKILL_REPO": ("kaggle-model-sync", "git@github.com:nawta/Kaggle_Models_SKILL.git"),
    "KAGGLE_LEAKSCAN_SKILL_REPO": ("kaggle-model-leak-scan", "git@github.com:nawta/Kaggle_LeakScan_SKILL.git"),
}
EXTERNAL_SKILLS = {name for name, _ in EXTERNAL_SKILL_REPOS.values()}


def frontmatter(path: Path) -> tuple[dict, str]:
    text = path.read_text(encoding="utf-8")
    assert text.startswith("---\n"), f"{path} に frontmatter がありません"
    head, _, body = text[4:].partition("\n---\n")
    return yaml.safe_load(head), body


# ---- Claude Code の設定 --------------------------------------------------------


def test_settings_json_registers_existing_hooks_only():
    settings = json.loads((ROOT / ".claude/settings.json").read_text())
    assert set(settings["hooks"]) == {"SessionStart", "PreToolUse", "PostToolUse"}
    commands = [h["command"] for groups in settings["hooks"].values() for g in groups for h in g["hooks"]]
    assert len(commands) == 5
    for command in commands:
        match = re.search(r"\$CLAUDE_PROJECT_DIR/(\.claude/hooks/\w+\.py)", command)
        assert match and (ROOT / match.group(1)).is_file(), command
    matchers = {g.get("matcher") for g in settings["hooks"]["PreToolUse"]}
    assert matchers == {"Edit|Write|MultiEdit|NotebookEdit", "Bash", "mcp__codex__.*"}
    assert all(rule.startswith("Bash(") for rule in settings["permissions"]["ask"])


def test_text_handed_to_codex_over_mcp_goes_through_the_bash_guard():
    # KAGGLE_DIRECTION.md は mcp__codex__codex の利用を勧めている。Codex にはフックが効かないので、渡す前に見る
    groups = json.loads((ROOT / ".claude/settings.json").read_text())["hooks"]["PreToolUse"]
    bash = next(g for g in groups if g["matcher"] == "Bash")
    codex = next(g for g in groups if re.fullmatch(g["matcher"], "mcp__codex__codex"))
    assert codex["hooks"] == bash["hooks"]  # 同じフック、同じ時間切れ、同じ onFailure
    assert re.fullmatch(codex["matcher"], "mcp__codex__codex-reply")
    assert not re.fullmatch(codex["matcher"], "mcp__deepwiki__ask_question")


def test_guard_hooks_fail_closed_and_every_hook_has_a_timeout():
    # Claude Code は、フックが落ちたり時間切れになったりすると操作をそのまま通す。
    # onFailure: block が付いたフックだけは止まる（2.1.295 以降。古い版はこの項目を無視する）
    hooks = json.loads((ROOT / ".claude/settings.json").read_text())["hooks"]
    for event, groups in hooks.items():
        for hook in (h for g in groups for h in g["hooks"]):
            assert 0 < hook["timeout"] <= 120, hook["command"]  # 既定は 600 秒
            if event == "PreToolUse":
                assert hook["onFailure"] == "block" and hook["timeout"] <= 30, hook["command"]
            else:  # 状態の表示と整形は、失敗しても作業を止めない
                assert "onFailure" not in hook, hook["command"]


def load_guard():
    spec = importlib.util.spec_from_file_location("guard_bash", ROOT / ".claude/hooks/guard_bash.py")
    guard = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(guard)
    return guard


def ask_rules() -> list[str]:
    return json.loads((ROOT / ".claude/settings.json").read_text())["permissions"]["ask"]


def asks_by_rule(command: str) -> bool:
    return any(fnmatch.fnmatchcase(command, rule.removeprefix("Bash(").removesuffix(")")) for rule in ask_rules())


@pytest.mark.parametrize(
    "command",
    [
        "kaggle competitions submit demo -f s.csv -m x",
        "kaggle c submit demo -f s.csv -m x",
        "kaggle kernels push",  # 引数なしでも、いまのフォルダを送る
        "kaggle kernels push -p kernel",
        "kaggle k push",
        "kaggle k push -p kernel",
        "kaggle datasets create",
        "kaggle datasets create -p tmp/x",
        "kaggle d create",
        "kaggle d create -p tmp/x",
        "kaggle datasets version -p tmp/x -m u",
        "kaggle d version -p tmp/x -m u",
        "huggingface-cli upload me/x model.bin",
        "hf upload me/x model.bin",
        "make submit-execute",
        "make push-code-execute",
        "make push-kernel-execute",
        "make upload-model-execute",  # DIR と TITLE は環境変数でも渡せる
        "make upload-model-execute DIR=x TITLE=t",
        "make loop-stop",  # 自律ループを終えるのは人。終えると、送信の拒否と上限の検査が外れる
        "python -m tools.loop_guard stop",
        "python3 -m tools.loop_guard stop",
        "uv run python -m tools.loop_guard stop",
        "python tools/loop_guard.py stop",
    ],
)
def test_plain_upload_commands_ask_by_the_settings_alone(command):
    """フックが動かなくても、素直な書き方の送信コマンドは設定の ask だけで確認が入る。"""
    assert asks_by_rule(command)


@pytest.mark.parametrize(
    "command",
    [
        "kaggle kernels status me/k",
        "kaggle kernels pull me/k -p x",
        "kaggle datasets download me/x -p input/ext",
        "kaggle datasets init -p tmp/x",
        "kaggle competitions submissions demo",
        "huggingface-cli whoami",
        "hf download me/x",
        "make push-kernel",
        "make upload-model DIR=x TITLE=t",
        "make loop-status",
        "make loop-start",
        "python -m tools.loop_guard check",
        "python -m tools.loop_guard status",
    ],
)
def test_settings_do_not_ask_for_reads_and_dry_runs(command):
    assert not asks_by_rule(command)


def test_sending_tools_called_directly_ask_by_the_settings_alone():
    """フックが「送るツール」とみなすものと、設定の ask が、互いに抜けなく対応している。"""
    guard = load_guard()
    stems = [p.stem for p in (ROOT / "tools").glob("*.py")]
    senders = {s for s in stems if guard.decide(f"python -m tools.{s} x --execute", root=ROOT) is not None}
    assert senders >= {"submit", "push_kaggle", "upload_model"}
    for name in sorted(senders):
        for python in ("python", "python3", "uv run python"):
            for call in (f"{python} -m tools.{name}", f"{python} tools/{name}.py"):
                for args in ("--execute", "--execute a.csv -m v3", "a.csv -m v3 --execute", "a.csv --execute -m v3"):
                    assert asks_by_rule(f"{call} {args}"), f"{call} {args}"
                assert not asks_by_rule(f"{call} a.csv -m v3"), call  # dry-run は止めない
    in_rules = {m.group(1) for m in map(re.compile(r"tools[./](\w+).*--execute").search, ask_rules()) if m}
    assert in_rules == senders


def test_every_way_of_sending_something_out_asks_first():
    """外へ送る make ターゲット（名前の末尾が -execute）は、設定の ask とフックの両方で確認が入る。"""
    makefile = (ROOT / "Makefile").read_text()
    senders = set(re.findall(r"^([a-z][\w-]*-execute):", makefile, re.M))
    assert senders == {"submit-execute", "push-code-execute", "push-kernel-execute", "upload-model-execute"}
    ask = ask_rules()
    guard = load_guard()
    for target in senders:
        assert any(rule.startswith(f"Bash(make {target}") for rule in ask), target
        assert guard.decide(f"make {target} FILE=a MSG=b", root=ROOT) is not None, target
        dry = target.removesuffix("-execute")
        # 対になる dry-run のターゲットがあり、ARGS で実行に変えられない
        body = makefile.split(f"\n{dry}:", 1)[1].split("\n\n", 1)[0]
        assert f"$(call no_execute,{dry})" in body, dry
    # --execute を受け取るツールは、フックが名前を知っている
    for tool in (ROOT / "tools").glob("*.py"):
        if '"--execute"' in tool.read_text(encoding="utf-8"):
            assert guard.decide(f"python -m tools.{tool.stem} x --execute", root=ROOT) is not None, tool.name


def test_dry_run_make_targets_refuse_the_execute_flag(tmp_path):
    env = os.environ | {"RUNNER": ""}
    for target, extra in (
        ("submit", ["FILE=x.csv", "MSG=m"]),
        ("push-code", []),
        ("push-kernel", []),
        ("upload-model", ["DIR=x", "TITLE=t"]),
    ):
        for args in ("--execute", '--exe""cute', "--new --execute"):
            done = subprocess.run(
                ["make", "RUNNER=false", target, *extra, f"ARGS={args}"],
                cwd=ROOT,
                capture_output=True,
                text=True,
                env=env,
            )
            # RUNNER=false なので、検査をすり抜けてツールの行まで進むと終了コードは 1 になる
            assert done.returncode == 2 and "--execute は渡せません" in done.stderr, (target, args, done.stderr)
    missing = subprocess.run(["make", "RUNNER=false", "submit"], cwd=ROOT, capture_output=True, text=True, env=env)
    assert missing.returncode == 2 and "FILE=... を指定してください" in missing.stderr


def test_dry_run_make_targets_cannot_be_turned_into_sends_through_variables(tmp_path):
    # 再発防止: `make submit FILE=--execute ARGS=<csv>` や `EXP="x --execute" make push-code` のように、
    # ARGS 以外の変数に --execute を入れると、dry-run のターゲットから送信できた
    stub = tmp_path / "runner.sh"
    stub.write_text('#!/bin/sh\necho "DRY=${KAGGLE_DRY_RUN_ONLY:-}"\nfor a in "$@"; do echo "ARG=$a"; done\n')

    def run(target, *assignments, env=None):
        done = subprocess.run(
            ["make", f"RUNNER=sh {stub}", target, *assignments],
            cwd=ROOT,
            capture_output=True,
            text=True,
            env=os.environ | (env or {}),
        )
        assert done.returncode == 0, done.stderr
        lines = done.stdout.splitlines()
        return [line[4:] for line in lines if line.startswith("ARG=")], [
            line for line in lines if line.startswith("DRY=")
        ]

    # FILE は `--` の後ろに置かれ、オプションとしては読まれない
    args, dry = run("submit", "FILE=--execute", "ARGS=a.csv", "MSG=m")
    assert dry == ["DRY=1"] and args[-2:] == ["--", "--execute"] and "--execute" not in args[:-2]
    # EXP は1つの引数として渡る（空白で分かれて別のオプションにならない）
    args, dry = run("push-code", env={"EXP": "x --execute"})
    assert dry == ["DRY=1"] and "x --execute" in args and "--execute" not in args
    args, dry = run("push-code", "EXP=x --execute")
    assert dry == ["DRY=1"] and "x --execute" in args and "--execute" not in args
    for target, extra in (("push-kernel", []), ("upload-model", ["DIR=x", "TITLE=t --execute"])):
        args, dry = run(target, *extra)
        assert dry == ["DRY=1"] and "--execute" not in args, target
    # 送るターゲットは、dry-run 専用の印を付けずに --execute を渡す
    for target, extra in (
        ("submit-execute", ["FILE=a.csv", "MSG=m"]),
        ("push-code-execute", ["EXP=exp001_x"]),
        ("push-kernel-execute", []),
        ("upload-model-execute", ["DIR=x", "TITLE=t"]),
    ):
        args, dry = run(target, *extra)
        assert dry == ["DRY="] and "--execute" in args, target


def test_personal_settings_are_left_in_place():
    local = json.loads((ROOT / ".claude/settings.local.json").read_text())
    assert "permissions" in local  # 個人設定は残す方針（消したり書き換えたりしない）


def test_mcp_json_has_only_servers_that_need_no_secret():
    servers = json.loads((ROOT / ".mcp.json").read_text())["mcpServers"]
    assert set(servers) == {"codex", "deepwiki"}
    assert servers["deepwiki"] == {"type": "http", "url": "https://mcp.deepwiki.com/mcp"}
    assert "headers" not in json.dumps(servers)


def test_env_example_contains_no_values_for_secrets():
    for line in (ROOT / ".env.example").read_text().splitlines():
        if re.match(r"^[A-Z_]*(TOKEN|KEY)=", line):
            assert line.endswith("="), line


def test_gitignore_tracks_the_lock_and_ignores_generated_files():
    def ignored(path: str) -> bool:
        # --no-index: 追跡済みかどうかに関係なく、.gitignore の規則だけで判定する
        return subprocess.run(["git", "check-ignore", "-q", "--no-index", path], cwd=ROOT).returncode == 0

    if subprocess.run(["git", "rev-parse", "--git-dir"], cwd=ROOT, capture_output=True).returncode != 0:
        pytest.skip("git リポジトリではありません")
    assert not ignored("uv.lock") and not ignored(".nstack/config.toml") and not ignored("docs/results.tsv")
    assert not ignored("docs/submissions.csv") and not ignored("competition/evaluator.lock.json")
    for path in ("logs/runs/x.pid", ".nstack/install-manifest.json", ".agents/skills/nstack/SKILL.md", ".env"):
        assert ignored(path), path
    for path in (  # 認証情報と、実験フォルダの中にできる実行時の記録
        "kaggle.json",
        "experiments/exp001_x/kaggle.json",
        "access_token",
        "experiments/exp001_x/wandb/run-1/config.yaml",
        "experiments/exp001_x/outputs/2027-01-01/x.log",
        "docs/submissions.csv.a1b2c3.tmp",
        "input/demo/train.csv",
        "output/folds/default.csv",
        "survey/models/x/models_api.json",
        "survey/leak_scan/x/hf_state.json",
    ):
        assert ignored(path), path
    for path in ("survey/models/x/models_api.md", "survey/leak_scan/x/hf_report.md"):  # 人が読む結果は残す
        assert not ignored(path), path
    for path in (".claude/skills/nstack/SKILL.md", ".claude/skills/rstack-research-hillclimb/SKILL.md"):
        assert ignored(path), path
    assert not ignored(".claude/skills/kaggle-experiment/SKILL.md")


# ---- スキル・エージェント・ルール ---------------------------------------------------


def test_expected_skills_exist():
    names = {d.name for d in SKILLS}
    assert names == {
        "review4",
        "kaggle-kickoff",
        "kaggle-research",
        "kaggle-experiment",
        "kaggle-long-job",
        "kaggle-score-check",
        "kaggle-leak-audit",
        "kaggle-error-analysis",
        "kaggle-ensemble",
        "kaggle-submit",
        "kaggle-code-competition",
        "kaggle-autoloop",
        "kaggle-retro",
        "kaggle-kb",
    }


@pytest.mark.parametrize("skill", SKILLS, ids=lambda d: d.name)
def test_skill_definition_follows_the_claude_code_format(skill):
    meta, body = frontmatter(skill / "SKILL.md")
    assert meta["name"] == skill.name
    assert set(meta) <= SKILL_KEYS, set(meta) - SKILL_KEYS
    listing = (meta.get("description") or "") + (meta.get("when_to_use") or "")
    assert 40 <= len(listing) <= 1536, "説明は一覧表示で 1,536 文字までしか読まれない"
    assert len((skill / "SKILL.md").read_text().splitlines()) <= 500
    assert "!`" not in body, "意図しないシェル実行（動的コンテキスト注入）になる書き方が混ざっています"
    if meta.get("context") == "fork":
        assert (ROOT / ".claude/agents" / f"{meta['agent']}.md").is_file()
    if "$ARGUMENTS" in body:
        assert "argument-hint" in meta


def test_irreversible_skills_run_only_when_a_person_calls_them():
    for name in ("kaggle-submit", "kaggle-autoloop"):
        meta, _ = frontmatter(ROOT / ".claude/skills" / name / "SKILL.md")
        assert meta.get("disable-model-invocation") is True, name


def test_review_skill_runs_its_own_bundled_script():
    meta, body = frontmatter(ROOT / ".claude/skills/review4/SKILL.md")
    assert 'bash "${CLAUDE_SKILL_DIR}/scripts/review4.sh"' in body
    assert 'Bash(bash "${CLAUDE_SKILL_DIR}/scripts/review4.sh" *)' in meta["allowed-tools"]
    assert "~/.claude/skills" not in (ROOT / ".claude/skills/review4/SKILL.md").read_text()
    env = (ROOT / ".claude/skills/review4/reviewers.env").read_text()
    keys = set(re.findall(r"^([A-Z0-9_]+)=", env, re.M))
    assert keys == {
        "CLAUDE_MODEL_1",
        "CLAUDE_MODEL_2",
        "CLAUDE_EFFORT",
        "CODEX_MODEL_1",
        "CODEX_MODEL_2",
        "CODEX_REASONING",
        "CODEX_PROFILE",
    }


def test_model_names_live_only_in_reviewers_env():
    """モデル名を文書に散らさない（入れ替えのたびに複数ファイルを直すことになるため）。"""
    pattern = re.compile(r"gpt-\d|claude-(opus|sonnet|haiku)-\d|Opus ?\d|Codex ?\d\.\d")
    for path in (
        ROOT / "AGENTS.md",
        ROOT / "CLAUDE.md",
        ROOT / "KAGGLE_DIRECTION.md",
        ROOT / ".claude/skills/review4/SKILL.md",
    ):
        assert not pattern.search(path.read_text()), path


@pytest.mark.parametrize("agent", AGENTS, ids=lambda p: p.stem)
def test_auditor_agents_are_read_only(agent):
    meta, body = frontmatter(agent)
    assert meta["name"] == agent.stem and len(meta["description"]) > 40
    assert {"Write", "Edit"} <= {t.strip() for t in meta["disallowedTools"].split(",")}
    assert "Write" not in meta["tools"] and "Edit" not in meta["tools"]
    assert "書き換えません" in body


@pytest.mark.parametrize("rule", RULES, ids=lambda p: p.stem)
def test_path_scoped_rules_point_at_real_files(rule):
    meta, body = frontmatter(rule)
    assert isinstance(meta["paths"], list) and meta["paths"] and body.strip()
    for pattern in meta["paths"]:
        assert any(ROOT.glob(pattern)), f"{rule.name}: {pattern} に一致するファイルがありません"


# ---- 外部ツールとの取り決め -------------------------------------------------------

# nstack の config/default.toml（2026-12 時点）のキーと型。知らないキーは nstack がエラーにする
NSTACK_SCHEMA = {
    "profile": str,
    "providers": {
        "gstack": {"enabled": bool},
        "pstack": {"enabled": bool},
        "gbrain": {"enabled": bool},
        "rstack": {"enabled": bool},
    },
    "execution": {
        "mode": str,
        "max_parallel_agents": int,
        "auto_commit": bool,
        "auto_push": bool,
        "auto_merge": bool,
        "auto_deploy": bool,
        "stale_task_hours": int,
    },
    "verification": {"require_tests": bool, "independent_review": str, "require_reproducibility": bool},
    "memory": {"enabled": bool, "write_policy": str, "project_isolation": bool, "project": str},
    "budget": {
        "max_runtime_minutes": int,
        "max_experiments": int,
        "max_gpu_hours": int,
        "max_api_usd": int,
        "max_tokens": int,
    },
}


def check_schema(value: dict, schema: dict, prefix: str = "") -> None:
    for key, item in value.items():
        path = f"{prefix}{key}"
        assert key in schema, f"nstack が知らないキー: {path}"
        if isinstance(schema[key], dict):
            assert isinstance(item, dict), path
            check_schema(item, schema[key], path + ".")
        else:
            assert type(item) is schema[key], f"型が違います: {path}"


def test_nstack_config_uses_only_known_keys_and_never_auto_ships():
    config = tomllib.loads((ROOT / ".nstack/config.toml").read_text())
    check_schema(config, NSTACK_SCHEMA)
    assert config["profile"] == "research"
    for key in ("auto_commit", "auto_push", "auto_merge", "auto_deploy"):
        assert config["execution"][key] is False
    assert config["verification"]["require_reproducibility"] is True


def test_experiment_template_has_every_field_nstack_validates():
    spec = tomllib.loads((ROOT / "competition/experiment.template.toml").read_text())
    for key in ("question", "hypotheses", "baselines", "controls", "ablations", "seeds", "stop_rule"):
        assert key in spec
    assert set(spec["metric"]) == {"name", "direction", "definition"}
    assert set(spec["splits"]) == {"train", "dev", "test", "test_locked"} and spec["splits"]["test_locked"] is True
    assert set(spec["statistics"]) == {"test", "alpha", "correction", "min_effect", "power_note"}
    assert set(spec["budget"]) == {"gpu_hours", "max_trials", "wall_minutes"}
    assert len(set(spec["seeds"])) >= 2
    for rel in spec["evaluator"]["files"]:
        assert (ROOT / rel).is_file(), rel


def test_kernel_template_is_valid_json_but_cannot_be_pushed_as_is(tmp_path):
    meta = json.loads((ROOT / "kernel/kernel-metadata.template.json").read_text())
    assert meta["enable_internet"] == "false" and meta["is_private"] == "true"
    comp = C.load_competition(tmp_path) | {"slug": "demo"}
    errors, _ = push_kaggle.validate_kernel_metadata(meta, ROOT / "kernel", comp)
    assert any("ユーザー名/ノートブック名" in e for e in errors) and any("雛形" in e for e in errors)


def test_inference_script_runs_from_another_folder_like_on_kaggle(tmp_path, unmodified_template):
    # Kaggle 上と同じ配置: コードは Dataset の展開先にあり、スクリプトは別の作業フォルダから実行される。
    # このリポジトリの output/（学習結果や fold 表）には左右されないよう、送るファイルだけを写して使う
    code = tmp_path / "input" / "demo-code"
    for rel in push_kaggle.collect_code_files(ROOT, ["exp000_sample"]):
        if rel.parts[0] == "output":
            continue
        (code / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / rel, code / rel)
    before = sorted(p.relative_to(code).as_posix() for p in code.rglob("*") if "__pycache__" not in p.parts)
    work = tmp_path / "working"
    work.mkdir()
    done = subprocess.run(
        [
            sys.executable,
            str(ROOT / "kernel/inference.py"),
            "--exp",
            "exp000_sample",
            "--run",
            "001",
            "--code-dir",
            str(code),
            "--output-dir",
            str(work / "out"),
        ],
        cwd=work,
        capture_output=True,
        text=True,
        timeout=300,
        env={**os.environ, "PYTHONPATH": "", "PYTHONDONTWRITEBYTECODE": "1"},
    )
    assert done.returncode == 0, done.stderr[-2000:]
    assert (work / "out" / "submission.csv").read_text().startswith("id,target\n")
    assert "設定: " in done.stdout and "001.yaml" in done.stdout and "fold 表: " in done.stdout
    # コードの Dataset は読み取り専用。そこには何も書かない
    after = sorted(p.relative_to(code).as_posix() for p in code.rglob("*") if "__pycache__" not in p.parts)
    assert after == before


def test_template_tests_do_not_depend_on_this_repository_competition_settings(tmp_path, monkeypatch):
    # 再発防止: competition.toml に本番の id 列（PassengerId など）を書くと、id 列が "id" のサンプル実験を
    # 使うテスト（共通の流れ・推論スクリプト）が、提出形式の検査で落ちていた
    import conftest

    assert C.load_competition() == C.DEFAULTS
    repo = tmp_path / "repo"
    (repo / "competition").mkdir(parents=True)
    (repo / "competition" / "competition.toml").write_text('slug = "real"\n[submission]\nid_column = "PassengerId"\n')
    load = conftest.settings_loader(lambda root=None: {"slug": "real-file"}, repo)
    monkeypatch.setattr(C, "project_root", lambda: repo)
    assert load() == C.DEFAULTS  # 本番の値が書かれたリポジトリでも、暗黙の読み込みは既定値
    assert load(repo) == {"slug": "real-file"}  # ルートを明示した呼び出しは実物を読む
    other = tmp_path / "other"
    monkeypatch.setattr(C, "project_root", lambda: other)
    assert load() == {"slug": "real-file"}  # ルートを差し替えたテスト（tmp のプロジェクト）も実物を読む


def test_shell_scripts_parse_and_are_executable():
    scripts = [*ROOT.glob("tools/*.sh"), *ROOT.glob(".claude/skills/*/scripts/*.sh")]
    assert len(scripts) == 3
    for script in scripts:
        assert subprocess.run(["bash", "-n", str(script)], capture_output=True).returncode == 0, script
        assert os.access(script, os.X_OK), f"{script} に実行権限がありません"
    for hook in ROOT.glob(".claude/hooks/*.py"):
        assert os.access(hook, os.X_OK), hook


# ---- 文書どうしの整合 ------------------------------------------------------------


def test_claude_md_imports_agents_md_and_both_stay_short():
    claude = (ROOT / "CLAUDE.md").read_text().splitlines()
    agents = (ROOT / "AGENTS.md").read_text().splitlines()
    assert "@AGENTS.md" in claude
    assert len(claude) <= 200 and len(agents) <= 220
    assert 'Git設定: user.name="nawta"' in "\n".join(agents)  # 個人のコミット名義は残す
    assert "condig" not in "\n".join(claude + agents)


def test_review_rules_section_exists_and_is_what_the_review_script_extracts():
    text = (ROOT / "AGENTS.md").read_text()
    section = text.split("\n## Code Review Rules\n", 1)[1].split("\n## ", 1)[0]
    for keyword in ("リーク", "分割", "指標", "OOF", "学習と推論の一致", "テストデータ", "提出"):
        assert keyword in section
    awk = subprocess.run(
        ["awk", "/^## Code Review Rules/{flag=1; next} /^## /{flag=0} flag", "AGENTS.md"],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    assert awk.stdout.strip() == section.strip()


def test_design_doc_sections_referenced_from_code_exist():
    headings = set(re.findall(r"^## (.+)$", (ROOT / "docs/agentic_kaggle.md").read_text(), re.M))
    sources = [
        *ROOT.glob("utils/*.py"),
        *ROOT.glob("tools/*"),
        *ROOT.glob("competition/*.py"),
        *ROOT.glob("kernel/*.py"),
    ]
    sources += [*ROOT.glob("experiments/*/*.py"), *ROOT.glob(".claude/hooks/*.py")]
    found = 0
    for path in sources:
        if not path.is_file():
            continue
        for line in path.read_text(encoding="utf-8").splitlines():
            if "docs/agentic_kaggle.md（" not in line:
                continue
            for section in re.findall(r"「(.+?)」", line.split("docs/agentic_kaggle.md（", 1)[1]):
                found += 1
                assert section in headings, f"{path.name}: 「{section}」という節が設計ドキュメントにありません"
    assert found >= 25


PATH_TOKEN = re.compile(r"`([\w.][\w./-]*\.(?:py|sh|md|toml|json|yaml|yml|tsv|csv|env))`")


@pytest.mark.parametrize("doc", DOCS, ids=lambda p: str(p.relative_to(ROOT)))
def test_files_mentioned_in_docs_exist(doc):
    text = doc.read_text(encoding="utf-8")
    for token in PATH_TOKEN.findall(text):
        if "/" not in token or token in GENERATED or token.startswith(("output/", "input/", "writeups/", "~")):
            continue
        candidates = [ROOT / token, doc.parent / token]
        assert any(p.exists() for p in candidates), f"{doc.relative_to(ROOT)}: `{token}` が見つかりません"


def test_make_targets_mentioned_in_docs_exist():
    makefile = (ROOT / "Makefile").read_text()
    targets = set(re.findall(r"^([a-zA-Z][\w-]*):", makefile, re.M))
    for doc in DOCS:
        text = doc.read_text(encoding="utf-8")
        for target in re.findall(r"\bmake (?:RUNNER= )?([a-z][\w-]*)", text):
            assert target in targets, f"{doc.relative_to(ROOT)}: make {target} は Makefile にありません"
        # 以前の変数名。uv が環境変数 UV を設定するので RUNNER に変えた
        assert "make UV=" not in text, f"{doc.relative_to(ROOT)}: make UV= は make RUNNER= に変わりました"
    documented = set(re.findall(r"^([a-zA-Z][\w-]*):.*## ", makefile, re.M))
    assert targets - documented == {"default"}, "説明（##）のないターゲットがあります"
    phony = set(re.search(r"^\.PHONY:((?:.*\\\n)*.*)$", makefile, re.M).group(1).replace("\\", " ").split())
    assert targets <= phony, f".PHONY に無いターゲット: {sorted(targets - phony)}"
    assert "$(UV)" not in makefile and "RUNNER ?= uv run" in makefile


def test_test_files_named_in_code_and_docs_exist():
    """モジュールの冒頭に書いた「関連: tests/test_xxx.py」が、実在するテストを指している。"""
    sources = [
        p
        for pattern in ("utils/*.py", "tools/*", "competition/*.py", "kernel/*", "experiments/*/*.py")
        for p in ROOT.glob(pattern)
    ]
    sources += [*ROOT.glob(".claude/hooks/*.py"), *ROOT.glob(".claude/skills/*/scripts/*.sh"), *DOCS]
    seen = set()
    for path in sources:
        if not path.is_file():
            continue
        for name in re.findall(r"tests/(test_\w+\.py)", path.read_text(encoding="utf-8")):
            seen.add(name)
            assert (ROOT / "tests" / name).is_file(), f"{path.relative_to(ROOT)}: tests/{name} がありません"
    assert len(seen) >= 12


def test_skills_mentioned_in_docs_exist():
    known = {d.name for d in SKILLS} | EXTERNAL_SKILLS
    for doc in DOCS:
        for name in re.findall(r"(?<![\w.])/(kaggle-[a-z-]+)", doc.read_text(encoding="utf-8")):
            assert name.rstrip("-") in known, f"{doc.relative_to(ROOT)}: /{name} というスキルはありません"
    table = (ROOT / "AGENTS.md").read_text().split("## 作業の手順（スキル）", 1)[1].split("\n## ", 1)[0]
    assert set(re.findall(r"\| `([\w-]+)` \|", table)) == {d.name for d in SKILLS}


# 本物の git の代わり。clone した版は、clone 元の末尾（https://example.com/me/<版>）で表す。
# FAKE_GIT_FAIL を含む引数で呼ばれると、渡された引数を画面に出して失敗する。
# FAKE_GIT_HALF を含む clone は、途中までのファイルを残して失敗する（FAKE_GIT_KILL があれば、導入スクリプトごと止められる）
FAKE_GIT = r"""#!/bin/bash
{ printf '%s\037' "$@"; echo; } >> "$FAKE_GIT_LOG"
case "$*" in
  *rev-parse*) ;;
  *"${FAKE_GIT_FAIL:-no-failure}"*) echo "fatal: unable to access '$*'" >&2; exit 128 ;;
esac
if [ "$1" = clone ]; then
  echo "Cloning from $2" >&2
  mkdir -p "$3/.git" && touch "$3/SKILL.md" && echo "$2" > "$3/.git/origin"
  basename "$2" | sed 's/[?#].*//' > "$3/.git/version"
  case "$2" in
    *"${FAKE_GIT_HALF:-no-failure}"*)
      if [ -n "${FAKE_GIT_KILL:-}" ]; then kill -TERM 0; fi
      echo "fatal: unable to checkout working tree" >&2; exit 128 ;;
  esac
  exit 0
fi
# ここからは git -C <フォルダ> <コマンド>。.git は、本物の置き場所を書いたファイルのこともある
cd "$2" || exit 128
store=.git
if [ -f .git ]; then store="$(sed 's/^gitdir: //' .git)"; fi
case "$3 $4" in
  "rev-parse --show-toplevel") if [ -f "$store/version" ]; then pwd -P; else dirname "$(pwd -P)"; fi ;;
  rev-parse*) cat "$store/version" 2>/dev/null || echo version-of-parent-repository ;;
  config*) cat "$store/origin" ;;
  status*) cat "$store/dirty" 2>/dev/null ;;
  pull*) echo "Already up to date." ;;
esac
"""
FAKE_VERSIONS = {
    "kaggle-discussion-sync": "aaa1111",
    "kaggle-writeup-fetch": "bbb2222",
    "kaggle-model-sync": "ccc3333",
    "kaggle-model-leak-scan": "ddd4444",
}


@pytest.fixture
def setup_skills(tmp_path):
    """導入スクリプトを、偽の git と tmp_path の中のスキル置き場で実際に動かす。"""
    fake = tmp_path / "bin" / "git"
    fake.parent.mkdir()
    fake.write_text(FAKE_GIT)
    fake.chmod(0o755)
    log = tmp_path / "git.log"
    inherited = {k: v for k, v in os.environ.items() if k not in EXTERNAL_SKILL_REPOS}

    def run(*args, **env):
        log.write_text("")
        done = subprocess.run(
            ["bash", str(ROOT / "tools/setup_agent_skills.sh"), *args],
            capture_output=True,
            text=True,
            start_new_session=True,  # FAKE_GIT_KILL のシグナルを pytest に届かせない
            env=inherited
            | {
                "PATH": f"{fake.parent}{os.pathsep}{os.environ['PATH']}",
                "HOME": str(tmp_path / "home"),
                "CLAUDE_SKILLS_DIR": str(tmp_path / "skills"),
                "NSTACK_DIR": str(tmp_path / "nstack"),
                "FAKE_GIT_LOG": str(log),
            }
            | env,
        )
        calls = [line.split("\x1f")[:-1] for line in log.read_text().split("\n")[:-1]]
        clones = [call[1:] for call in calls if call[0] == "clone"]
        skills = env.get("CLAUDE_SKILLS_DIR", tmp_path / "skills")
        return done, {repo: Path(dest).relative_to(skills).as_posix() for repo, dest in clones}

    return run


def fake_repos(prefix: str = "https://example.com/me/", suffix: str = "") -> dict[str, str]:
    return {var: prefix + FAKE_VERSIONS[name] + suffix for var, (name, _) in EXTERNAL_SKILL_REPOS.items()}


def reported(stdout: str) -> dict[str, str]:
    """「あり / なし」の行を {スキル名: 行} で返す。"""
    return {m[2]: m[1] for m in re.finditer(r"^  ((?:あり|なし)  (kaggle-[\w-]+).*)$", stdout, re.M)}


def offered(stdout: str) -> set[str]:
    """再起動すると使える、と案内されたスキル。"""
    lines = [line for line in stdout.splitlines() if "再起動" in line]
    return {name for line in lines for name in re.findall(r"/(kaggle-[\w-]+)", line)}


def test_setup_script_installs_and_reports_every_external_skill(setup_skills):
    """文書に出てくる外部スキルは、導入スクリプトが既定の clone 元から入れ、status が有無を表示する。"""
    done, clones = setup_skills("kaggle-skills")
    assert done.returncode == 0, done.stderr
    assert clones == {repo: name for name, repo in EXTERNAL_SKILL_REPOS.values()}
    status, _ = setup_skills("status")
    assert set(reported(status.stdout)) == EXTERNAL_SKILLS
    doc = (ROOT / "docs/agentic_kaggle.md").read_text(encoding="utf-8")
    table = doc.split("## 外部スキルとの関係", 1)[1].split("\n## ", 1)[0]
    assert EXTERNAL_SKILLS <= set(re.findall(r"\| `([\w-]+)` \|", table))


def test_setup_script_clones_each_overridden_address_to_its_own_folder(setup_skills):
    done, clones = setup_skills("kaggle-skills", **fake_repos())
    assert done.returncode == 0, done.stderr
    assert clones == {repo: EXTERNAL_SKILL_REPOS[var][0] for var, repo in fake_repos().items()}
    assert reported(done.stdout) == {name: f"あり  {name} ({version})" for name, version in FAKE_VERSIONS.items()}
    assert offered(done.stdout) == EXTERNAL_SKILLS
    again, clones = setup_skills("kaggle-skills", **fake_repos())  # 2回目は更新だけ
    assert again.returncode == 0 and clones == {} and offered(again.stdout) == EXTERNAL_SKILLS
    assert "origin" not in again.stdout  # clone 元は指定どおり


def test_setup_script_works_when_the_skills_folder_has_a_space_in_its_name(setup_skills, tmp_path):
    skills = tmp_path / "my skills"
    env = fake_repos() | {"CLAUDE_SKILLS_DIR": str(skills)}
    done, clones = setup_skills("kaggle-skills", **env)
    assert done.returncode == 0 and set(clones.values()) == EXTERNAL_SKILLS
    assert {p.name for p in skills.iterdir()} == EXTERNAL_SKILLS
    again, clones = setup_skills("kaggle-skills", **env)
    assert again.returncode == 0 and clones == {} and again.stdout.count("Already up to date.") == 4


def test_setup_script_warns_when_an_installed_skill_came_from_another_address(setup_skills):
    setup_skills("kaggle-skills", **fake_repos("https://user:dummy@example.com/old/"))
    done, clones = setup_skills("kaggle-skills", **fake_repos("https://user:dummy@example.com/new/"))
    assert done.returncode == 0 and clones == {} and done.stdout.count("Already up to date.") == 4
    for version in FAKE_VERSIONS.values():
        pair = (f"https://example.com/old/{version}", f"https://example.com/new/{version}")
        assert any(all(address in line for address in pair) for line in done.stdout.splitlines()), version
    assert "dummy" not in done.stdout + done.stderr


@pytest.mark.parametrize("failing", sorted(EXTERNAL_SKILLS))
def test_setup_script_installs_the_others_when_one_clone_fails(setup_skills, tmp_path, failing):
    done, _ = setup_skills("kaggle-skills", **fake_repos(), FAKE_GIT_FAIL=FAKE_VERSIONS[failing])
    assert done.returncode != 0
    installed = {p.parent.name for p in (tmp_path / "skills").glob("*/SKILL.md")}
    assert installed == EXTERNAL_SKILLS - {failing} == offered(done.stdout)
    lines = reported(done.stdout)
    assert lines[failing].startswith("なし") and "git clone" in lines[failing]
    assert all(lines[name].startswith("あり") for name in installed)


@pytest.mark.parametrize("killed", ["", "1"])
def test_setup_script_leaves_nothing_of_a_clone_that_stopped_half_way(setup_skills, tmp_path, killed):
    # git clone は、取得できてもファイルの展開で失敗すると、.git と一部のファイルを残す
    half = tmp_path / "skills" / "kaggle-model-sync"
    done, _ = setup_skills("kaggle-skills", **fake_repos(), FAKE_GIT_HALF="ccc3333", FAKE_GIT_KILL=killed)
    assert done.returncode != 0 and not half.exists()
    if not killed:
        line = reported(done.stdout)["kaggle-model-sync"]
        assert line.startswith("なし") and "git clone" in line
        assert offered(done.stdout) == EXTERNAL_SKILLS - {"kaggle-model-sync"}
    again, clones = setup_skills("kaggle-skills", **fake_repos())
    assert again.returncode == 0 and "kaggle-model-sync" in clones.values()
    assert offered(again.stdout) == EXTERNAL_SKILLS


def test_setup_script_offers_nothing_when_every_clone_fails(setup_skills):
    done, _ = setup_skills("kaggle-skills", **fake_repos(), FAKE_GIT_FAIL="example.com")
    assert done.returncode != 0 and offered(done.stdout) == set()
    assert {line[:2] for line in reported(done.stdout).values()} == {"なし"}
    assert set(reported(done.stdout)) == EXTERNAL_SKILLS


def test_setup_script_says_when_an_installed_skill_could_not_be_updated(setup_skills):
    setup_skills("kaggle-skills", **fake_repos())
    done, _ = setup_skills("kaggle-skills", FAKE_GIT_FAIL="skills/kaggle-discussion-sync pull")
    assert done.returncode != 0  # 更新できていないのに成功と言わない
    line = reported(done.stdout)["kaggle-discussion-sync"]
    assert line.startswith("あり  kaggle-discussion-sync (aaa1111)") and "git pull" in line
    assert offered(done.stdout) == EXTERNAL_SKILLS  # 前の版は使える


def test_setup_script_reports_a_plain_folder_without_a_skill_as_not_installed(setup_skills, tmp_path):
    plain = tmp_path / "skills" / "kaggle-model-sync"
    plain.mkdir(parents=True)
    (plain / "memo.txt").write_text("mine")
    done, clones = setup_skills("kaggle-skills", **fake_repos())
    assert done.returncode != 0 and "kaggle-model-sync" not in clones.values()
    assert reported(done.stdout)["kaggle-model-sync"].startswith("なし")
    assert offered(done.stdout) == EXTERNAL_SKILLS - {"kaggle-model-sync"}
    assert [p.name for p in plain.iterdir()] == ["memo.txt"]  # 利用者のフォルダには触らない


def test_setup_script_reports_a_broken_link_and_leaves_it(setup_skills, tmp_path):
    link = tmp_path / "skills" / "kaggle-model-sync"
    link.parent.mkdir()
    link.symlink_to(tmp_path / "gone")
    done, clones = setup_skills("kaggle-skills", **fake_repos())
    assert done.returncode != 0 and "kaggle-model-sync" not in clones.values()
    line = reported(done.stdout)["kaggle-model-sync"]
    assert line.startswith("なし") and "リンク" in line
    assert link.is_symlink() and not (tmp_path / "gone").exists()


def test_setup_script_updates_a_skill_whose_git_folder_is_elsewhere(setup_skills, tmp_path):
    # git worktree や submodule では、.git はフォルダではなくファイル
    setup_skills("kaggle-skills", **fake_repos())
    skill = tmp_path / "skills" / "kaggle-model-sync"
    (skill / ".git").rename(tmp_path / "store")
    (skill / ".git").write_text(f"gitdir: {tmp_path / 'store'}\n")
    done, clones = setup_skills("kaggle-skills", **fake_repos())
    assert done.returncode == 0 and clones == {} and done.stdout.count("Already up to date.") == 4
    assert reported(done.stdout)["kaggle-model-sync"] == "あり  kaggle-model-sync (ccc3333)"


def test_setup_script_does_not_update_a_skill_whose_git_folder_is_broken(setup_skills, tmp_path):
    # 壊れた .git のあるフォルダで pull すると、親フォルダのリポジトリを更新してしまう
    broken = tmp_path / "skills" / "kaggle-model-sync"
    (broken / ".git").mkdir(parents=True)
    (broken / "SKILL.md").touch()
    done, clones = setup_skills("kaggle-skills", **fake_repos())
    assert done.returncode != 0 and "kaggle-model-sync" not in clones.values()
    assert "Already up to date." not in done.stdout
    line = reported(done.stdout)["kaggle-model-sync"]
    assert line.startswith("あり") and ".git" in line and "version-of-parent-repository" not in line


def test_setup_script_does_not_name_a_version_for_a_skill_copied_by_hand(setup_skills, tmp_path):
    # git リポジトリでないフォルダで rev-parse すると、親フォルダのリポジトリの版が返る
    copied = tmp_path / "skills" / "kaggle-model-sync"
    copied.mkdir(parents=True)
    (copied / "SKILL.md").touch()
    done, _ = setup_skills("kaggle-skills", **fake_repos())
    assert done.returncode == 0 and "version-of-parent-repository" not in done.stdout
    assert reported(done.stdout)["kaggle-model-sync"].startswith("あり") and offered(done.stdout) == EXTERNAL_SKILLS


@pytest.mark.parametrize(
    ("userinfo", "query"),
    [
        ("user:dummy@", ""),
        ("dummy@", ""),
        ("user:to@dummy@", ""),
        ("user:pa/dummy@", ""),
        ("user:pa?dummy@", ""),
        ("", "?token=dummy"),
        ("", "#dummy"),
        ("user:pa/dummy@", "?token=dummy#dummy"),
        ("", "?token=a@dummy"),
        ("", "#a@dummy"),
        ("user:dummy@", "?next=a@dummy"),
    ],
)
def test_setup_script_never_prints_the_credentials_of_an_address(setup_skills, userinfo, query):
    repos = fake_repos(f"https://{userinfo}example.com/me/", query)
    done, clones = setup_skills("kaggle-skills", **repos, FAKE_GIT_FAIL="ccc3333")
    output = done.stdout + done.stderr
    assert "dummy" not in output and "user:" not in output
    # @ と、? か # の両方があるアドレスは、どこまでが認証情報かを決められないので、丸ごと伏せる
    whole = "@" in userinfo + query and any(mark in userinfo + query for mark in "?#")
    assert ("https://example.com/me/aaa1111" in output) is not whole  # 伏せないときは、どこから取ったかが分かる
    assert "https://***" in output or not whole
    assert "unable to access" in output  # git の失敗の理由は消さない
    assert set(clones) == set(repos.values())  # git には認証つきのまま渡す
    assert "credential helper" in done.stdout  # clone の設定に残ることを知らせる
    nstack, _ = setup_skills("nstack", "--dry-run", NSTACK_REPO=repos["KAGGLE_MODEL_SKILL_REPO"])
    assert ("https://example.com/me/ccc3333" in nstack.stdout) is not whole and "credential helper" in nstack.stdout
    assert "dummy" not in nstack.stdout + nstack.stderr and "user:" not in nstack.stdout


FAKE_MKDIR = r"""#!/bin/bash
# 本物の mkdir。ただし MKDIR_RACE のフォルダは、作る直前に、利用者のファイルつきで先に現れる
last="${!#}"
if [ "$last" = "${MKDIR_RACE:-}" ] && [ "$1" != "-p" ]; then /bin/mkdir -p "$last" && echo mine > "$last/notes.txt"; fi
exec /bin/mkdir "$@"
"""


def test_setup_script_deletes_no_folder_that_appeared_while_it_ran(setup_skills, tmp_path):
    """確かめたあと、作る前に現れたフォルダは、この実行が作ったものではないので、消さない。"""
    setup_skills("status")  # 偽の git と同じ場所に、偽の mkdir を置く
    fake = tmp_path / "bin" / "mkdir"
    fake.write_text(FAKE_MKDIR)
    fake.chmod(0o755)
    theirs = tmp_path / "skills" / "kaggle-model-sync"
    done, clones = setup_skills("kaggle-skills", **fake_repos(), MKDIR_RACE=str(theirs))
    assert (theirs / "notes.txt").read_text() == "mine\n"
    assert sorted(path.name for path in theirs.iterdir()) == ["notes.txt"]  # clone もしていない
    assert "kaggle-model-sync" not in clones.values()
    assert done.returncode != 0 and reported(done.stdout)["kaggle-model-sync"].startswith("なし")
    assert offered(done.stdout) == EXTERNAL_SKILLS - {"kaggle-model-sync"}


def test_setup_script_updates_without_merging_and_keeps_the_token_to_itself(setup_skills, tmp_path):
    setup_skills("kaggle-skills", **fake_repos())
    setup_skills("kaggle-skills", **fake_repos())
    calls = [line.split("\x1f")[:-1] for line in (tmp_path / "git.log").read_text().split("\n")[:-1]]
    pulls = [call for call in calls if "pull" in call]
    assert len(pulls) == len(EXTERNAL_SKILLS) and all(call[-2:] == ["pull", "--ff-only"] for call in pulls)
    status, _ = setup_skills("status", KAGGLE_API_TOKEN="KGAT_dummyvalue")
    assert "KAGGLE_API_TOKEN" in status.stdout  # あることは伝える
    assert "dummyvalue" not in status.stdout + status.stderr  # 値は出さない


def test_setup_script_prints_an_ssh_address_as_it_is(setup_skills):
    done, _ = setup_skills("kaggle-skills")
    for _, repo in EXTERNAL_SKILL_REPOS.values():
        assert repo in done.stdout
    assert "credential helper" not in done.stdout
    ssh, _ = setup_skills("nstack", "--dry-run", NSTACK_REPO="ssh://git@example.com/me/nstack.git")
    assert "credential helper" not in ssh.stdout  # SSH の git@ は秘密ではない


@pytest.mark.parametrize(
    ("stubs", "missing"),
    [
        ({}, []),
        ({"requests.py": "raise ImportError"}, ["requests"]),
        ({"yaml.py": "raise ImportError"}, ["yaml"]),
        ({"sitecustomize.py": "import sys; sys.version_info = (3, 10, 9, 'final', 0)"}, ["3.11", "3.10"]),
        (None, ["python3"]),
    ],
    ids=["ready", "no-requests", "no-yaml", "old-python", "python-does-not-start"],
)
def test_setup_script_warns_when_python3_cannot_run_the_skills(setup_skills, tmp_path, stubs, missing):
    """起動部の無い版だけが入っているとき。python3 に足りないものを、1 行の注意で言う。"""
    if stubs is None:
        fake_python3(tmp_path, "exit 127")
    else:
        python3_with(tmp_path, **{name.removesuffix(".py"): body for name, body in stubs.items()})
    done, _ = setup_skills("kaggle-skills", **fake_repos())
    assert done.returncode == 0  # スキル自体は入っている
    warnings = notices(done.stdout.split("== 結果", 1)[1])
    assert len(warnings) == bool(missing)
    assert all("python3" in line and all(word in line for word in missing) for line in warnings)


# スキルの起動部（scripts/skill_env.py）の代わり。動き始めたことを画面に出し、呼ばれた引数を 1 行の JSON で記録して、
# 同じフォルダの exit_<コマンド> に書かれた終了コードで終わる。標準入力を読み切るので、導入スクリプトが
# 「次に実行するスキルの一覧」を標準入力として渡してしまうと、後ろのスキルが実行されなくなる
FAKE_LAUNCHER = """import json, pathlib, sys
sys.stdin.read()
here = pathlib.Path(__file__).parent
print("launcher of", here.parent.name, "runs", flush=True)
with open(here.parent.parent / "env.log", "a") as log:
    log.write(json.dumps([here.parent.name, *sys.argv[1:]]) + "\\n")
code = here / ("exit_" + sys.argv[1])
sys.exit(int(code.read_text()) if code.exists() else 0)
"""


def give_launchers(skills: Path, names, minimum: int | None = None, **exit_codes: int) -> None:
    """導入済みのスキルに偽の起動部を置く。exit_codes は {"status": 3} のように、コマンドごとの終了コード。

    minimum は、そのスキルが要る Python 3 の minor（起動部の設定 skill_env.json に書く）。
    """
    for name in names:
        scripts = skills / name / "scripts"
        scripts.mkdir(exist_ok=True)
        (scripts / "skill_env.py").write_text(FAKE_LAUNCHER)
        if minimum is not None:
            (scripts / "skill_env.json").write_text(json.dumps({"python": [3, minimum]}))
        for command, code in exit_codes.items():
            (scripts / f"exit_{command}").write_text(str(code))


def launcher_calls(skills: Path) -> list[list[str]]:
    """起動部が呼ばれた順の [スキル名, 引数...]。引数の区切りを保つ。"""
    log = skills / "env.log"
    return [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []


def notices(stdout: str) -> list[str]:
    return [line for line in stdout.splitlines() if line.startswith("注意: ")]


def env_results(stdout: str) -> dict[str, str]:
    """kaggle-env の「== 結果」の {スキル名: 先頭の語}。"""
    return {m[2]: m[1] for m in re.finditer(r"^  (\S+)\s+(kaggle-[\w-]+)", stdout.split("== 結果", 1)[1], re.M)}


def fake_python3(tmp_path: Path, script: str) -> Path:
    """PATH の先頭の python3 を、この内容のシェルスクリプトにする。"""
    python = tmp_path / "bin" / "python3"
    python.write_text(f"#!/bin/sh\n{script}\n")
    python.chmod(0o755)
    return python


def python3_with(tmp_path: Path, **stubs: str) -> Path:
    """本物の Python に、足りないモジュールや古い版のふりをさせて、PATH の先頭の python3 にする。

    requests、yaml、dotenv は有るものとして置く。stubs で、同じ名前のファイルの中身を差し替える
    （"raise ImportError" なら無いふり、sitecustomize なら版のふり）。
    """
    lib = tmp_path / "lib"
    lib.mkdir(exist_ok=True)
    for name, body in ({"requests": "", "yaml": "", "dotenv": ""} | stubs).items():
        (lib / f"{name}.py").write_text(body)
    return fake_python3(tmp_path, f"PYTHONPATH='{lib}' exec '{sys.executable}' \"$@\"")


def pretend_version(*version: int) -> str:
    return f"import sys; sys.version_info = {(*version, 'final', 0)!r}"


def test_setup_script_makes_the_python_environment_of_each_skill_that_has_a_launcher(setup_skills, tmp_path):
    skills = tmp_path / "skills"
    setup_skills("kaggle-skills", **fake_repos())
    with_launcher = ["kaggle-discussion-sync", "kaggle-model-sync", "kaggle-model-leak-scan"]
    give_launchers(skills, with_launcher)
    done, clones = setup_skills("kaggle-env")
    assert done.returncode == 0, done.stdout + done.stderr
    assert launcher_calls(skills) == [[name, "setup"] for name in with_launcher]
    assert clones == {}  # 環境を作るだけで、スキルは clone も更新もしない
    skipped = [line for line in done.stdout.splitlines() if "kaggle-writeup-fetch" in line]
    assert skipped and all("skill_env.py" in line for line in skipped)  # 起動部の無い版は、対象外だと分かる
    assert env_results(done.stdout) == dict.fromkeys(with_launcher, "できた") | {"kaggle-writeup-fetch": "対象外"}
    # どのコードを実行するのかを、そのスキルの起動部が動く前に見せる
    for name in with_launcher:
        source = f"clone 元: https://example.com/me/{FAKE_VERSIONS[name]}、版: {FAKE_VERSIONS[name]}"
        assert 0 <= done.stdout.find(source) < done.stdout.index(f"launcher of {name} runs")


def test_setup_script_says_when_the_files_it_runs_differ_from_the_commit_it_names(setup_skills, tmp_path):
    skills = tmp_path / "skills"
    setup_skills("kaggle-skills", **fake_repos())
    give_launchers(skills, ["kaggle-model-sync", "kaggle-model-leak-scan"])
    (skills / "kaggle-model-sync" / ".git" / "dirty").write_text(" M scripts/skill_env.py\n")
    done, _ = setup_skills("kaggle-env", "--check")
    [changed] = [line for line in done.stdout.splitlines() if "未コミット" in line]
    assert changed.startswith("== kaggle-model-sync") and "ccc3333" in changed


def test_setup_script_hides_the_credentials_of_an_origin_when_it_runs_a_launcher(setup_skills, tmp_path):
    setup_skills("kaggle-skills", **fake_repos("https://user:dummy@example.com/me/"))
    give_launchers(tmp_path / "skills", list(FAKE_VERSIONS))
    for args in (["kaggle-env"], ["kaggle-env", "--check"]):
        done, _ = setup_skills(*args)
        output = done.stdout + done.stderr
        assert done.returncode == 0, output
        assert "dummy" not in output and "user:" not in output
        assert "clone 元: https://example.com/me/ccc3333" in output


def test_setup_script_passes_the_base_python_to_every_environment_setup(setup_skills, tmp_path):
    skills = tmp_path / "skills"
    setup_skills("kaggle-skills", **fake_repos())
    give_launchers(skills, ["kaggle-model-sync", "kaggle-model-leak-scan"])
    base = tmp_path / "some where" / "python3.12"  # 空白のあるパスも、1 つの引数のまま渡す
    base.parent.mkdir()
    base.write_text(f"#!/bin/sh\nexec '{sys.executable}' \"$@\"\n")
    base.chmod(0o755)
    done, _ = setup_skills("kaggle-env", "--python", str(base))
    assert done.returncode == 0, done.stdout + done.stderr
    assert launcher_calls(skills) == [
        ["kaggle-model-sync", "setup", "--python", str(base)],
        ["kaggle-model-leak-scan", "setup", "--python", str(base)],
    ]


@pytest.mark.parametrize(
    ("args", "named"),
    [
        (["--upgrade"], "--upgrade"),
        (["--python"], "--python"),
        (["--python", ""], "--python"),
        (["--python", "--upgrade"], "--upgrade"),
        (["--python", "/no/such/python3"], "/no/such/python3"),
        (["--python", "sh"], "sh"),  # 実行できるが、Python ではない
        (["--python", "true"], "true"),  # 何も実行せずに、終了コード 0 で終わる
        (["--python", "cd"], "cd"),  # シェルの組み込み
        (["--python", "if"], "if"),  # シェルの予約語
        (["--python", "mark"], "mark"),  # 導入スクリプトの中の関数
        (["--python", sys.executable, "extra"], "extra"),
        (["--python", sys.executable, "--check"], "--check"),
        (["--check", "--python"], "--check"),
    ],
)
def test_setup_script_rejects_a_bad_environment_option_before_it_runs_anything(setup_skills, tmp_path, args, named):
    skills = tmp_path / "skills"
    setup_skills("kaggle-skills", **fake_repos())
    give_launchers(skills, ["kaggle-model-sync"])
    done, _ = setup_skills("kaggle-env", *args)
    assert done.returncode == 2
    assert f": {named}" in done.stderr or named == "--python"  # どの引数が悪いかを、文の終わりで言う
    assert launcher_calls(skills) == []


def test_setup_script_runs_the_other_environment_setups_when_one_fails(setup_skills, tmp_path):
    skills = tmp_path / "skills"
    setup_skills("kaggle-skills", **fake_repos())
    give_launchers(skills, ["kaggle-discussion-sync", "kaggle-model-leak-scan"])
    give_launchers(skills, ["kaggle-model-sync"], setup=3)
    done, _ = setup_skills("kaggle-env")
    assert done.returncode == 1
    assert len(launcher_calls(skills)) == 3  # 失敗したスキルの後ろも実行する
    failed = [line for line in done.stdout.split("== 結果", 1)[1].splitlines() if "失敗" in line]
    assert len(failed) == 1 and "kaggle-model-sync" in failed[0] and "3" in failed[0]


MINIMUMS = {
    "kaggle-discussion-sync": 10,
    "kaggle-writeup-fetch": 9,
    "kaggle-model-sync": 11,
    "kaggle-model-leak-scan": 11,
}


def give_real_minimums(skills: Path, **exit_codes_by_skill: int) -> None:
    """4 つのスキルに、本物と同じ「必要な Python の版」を持つ偽の起動部を置く。値は、その setup の終了コード。"""
    for name, minimum in MINIMUMS.items():
        give_launchers(skills, [name], minimum=minimum, setup=exit_codes_by_skill.get(name.replace("-", "_"), 0))


def test_setup_script_starts_the_shared_environment_with_the_skill_that_needs_the_newest_python(setup_skills, tmp_path):
    """環境は 4 つで共用する。古い Python で足りるスキルから作ると、新しい Python が要るスキルが使えない環境になる。"""
    skills = tmp_path / "skills"
    setup_skills("kaggle-skills", **fake_repos())
    give_real_minimums(skills)
    done, _ = setup_skills("kaggle-env")
    assert done.returncode == 0, done.stdout + done.stderr
    assert [call[0] for call in launcher_calls(skills)] == [
        "kaggle-model-sync",
        "kaggle-model-leak-scan",
        "kaggle-discussion-sync",
        "kaggle-writeup-fetch",
    ]
    check, _ = setup_skills("kaggle-env", "--check")  # 確かめるだけのときは、一覧の順のまま
    assert [call[0] for call in launcher_calls(skills)[4:]] == list(FAKE_VERSIONS)


@pytest.mark.parametrize(
    ("failing", "ran", "skipped"),
    [
        # 3.11 が要るスキルが失敗したら、3.10 や 3.9 で足りるスキルには環境を作らせない。同じ 3.11 のスキルは試す
        (
            "kaggle_model_sync",
            ["kaggle-model-sync", "kaggle-model-leak-scan"],
            ["kaggle-discussion-sync", "kaggle-writeup-fetch"],
        ),
        (
            "kaggle_discussion_sync",
            ["kaggle-model-sync", "kaggle-model-leak-scan", "kaggle-discussion-sync"],
            ["kaggle-writeup-fetch"],
        ),
        ("kaggle_writeup_fetch", list(MINIMUMS), []),
    ],
    ids=["needs-3.11", "needs-3.10", "needs-3.9"],
)
def test_setup_script_lets_no_skill_with_a_lower_minimum_make_the_environment_after_a_failure(
    setup_skills, tmp_path, failing, ran, skipped
):
    skills = tmp_path / "skills"
    setup_skills("kaggle-skills", **fake_repos())
    give_real_minimums(skills, **{failing: 3})
    done, _ = setup_skills("kaggle-env")
    assert done.returncode == 1
    assert sorted(call[0] for call in launcher_calls(skills)) == sorted(ran)
    results = env_results(done.stdout)
    assert [name for name, word in results.items() if word == "飛ばした"] == skipped
    assert results[failing.replace("_", "-")] == "失敗"
    for line in done.stdout.split("== 結果", 1)[1].splitlines():
        if "飛ばした" in line:
            assert failing.replace("_", "-") in line  # どのスキルを直せばよいかを言う


def test_setup_script_runs_a_skill_last_whose_needs_it_cannot_read(setup_skills, tmp_path):
    skills = tmp_path / "skills"
    setup_skills("kaggle-skills", **fake_repos())
    give_real_minimums(skills)
    (skills / "kaggle-model-sync" / "scripts" / "skill_env.json").write_text("{")
    done, _ = setup_skills("kaggle-env")
    assert done.returncode == 0, done.stdout + done.stderr
    assert [call[0] for call in launcher_calls(skills)][-1] == "kaggle-model-sync"


def test_setup_script_makes_no_environment_when_no_installed_skill_has_a_launcher(setup_skills, tmp_path):
    none, _ = setup_skills("kaggle-env")  # スキルが 1 つも入っていない
    assert none.returncode == 1 and "kaggle-skills" in none.stderr
    assert not (tmp_path / "skills").exists()  # 何も作らない
    setup_skills("kaggle-skills", **fake_repos())
    old, _ = setup_skills("kaggle-env")  # 入っているが、どれも起動部の無い版
    assert old.returncode == 1 and "skill_env.py" in old.stderr


def test_setup_script_runs_no_code_of_a_skill_when_it_only_installs(setup_skills, tmp_path):
    """clone と更新は、取得したコードを動かさない。Python の確認は、頼まれたとき（kaggle-env --check）だけ行う。"""
    skills = tmp_path / "skills"
    setup_skills("kaggle-skills", **fake_repos())
    give_launchers(skills, list(FAKE_VERSIONS), status=3)
    done, _ = setup_skills("kaggle-skills", **fake_repos())
    assert done.returncode == 0, done.stderr
    assert launcher_calls(skills) == []
    assert "kaggle-env --check" in done.stdout.split("== 結果", 1)[1]
    assert notices(done.stdout) == []
    status, _ = setup_skills("status")
    assert status.returncode == 0, status.stderr
    assert launcher_calls(skills) == []


def test_setup_script_checks_whether_each_skill_finds_a_python_and_installs_nothing(setup_skills, tmp_path):
    skills = tmp_path / "skills"
    setup_skills("kaggle-skills", **fake_repos())
    give_launchers(skills, ["kaggle-discussion-sync"])
    give_launchers(skills, ["kaggle-model-sync"], status=3)
    give_launchers(skills, ["kaggle-model-leak-scan"], status=1)
    python3_with(tmp_path)
    done, clones = setup_skills("kaggle-env", "--check")
    assert done.returncode == 1  # 動かせないスキルがあるうちは、成功にしない
    assert launcher_calls(skills) == [
        ["kaggle-discussion-sync", "status"],
        ["kaggle-model-sync", "status"],
        ["kaggle-model-leak-scan", "status"],
    ]
    assert clones == {}
    assert env_results(done.stdout) == {
        "kaggle-discussion-sync": "使える",
        "kaggle-writeup-fetch": "対象外",  # 起動部の無い版。python3 に不足は見つからないが、使えるとは言わない
        "kaggle-model-sync": "まだ",  # 終了コード 3 は、使える Python が無い
        "kaggle-model-leak-scan": "不明",  # ほかの終了コードは、起動部が確かめられなかった
    }
    # 環境がすでにあって使えないときは、kaggle-env では直らない。理由はスキルの出力にあるので、そこを指す
    [not_ready] = [line for line in done.stdout.splitlines() if line.startswith("  まだ    kaggle-model-sync")]
    assert "上のこのスキルの出力" in not_ready and "環境がまだ無いとき" in not_ready
    give_launchers(skills, ["kaggle-model-sync", "kaggle-model-leak-scan"], status=0)
    ready, _ = setup_skills("kaggle-env", "--check")
    assert ready.returncode == 0, ready.stdout + ready.stderr


def test_setup_script_check_fails_for_a_skill_without_a_launcher_that_python3_cannot_run(setup_skills, tmp_path):
    """起動部の無い版は、python3 に足りないものがあれば「まだ」。確かめるのに、そのスキルのコードは実行しない。"""
    skills = tmp_path / "skills"
    setup_skills("kaggle-skills", **fake_repos())
    give_launchers(skills, ["kaggle-model-sync", "kaggle-model-leak-scan", "kaggle-discussion-sync"])
    python3_with(tmp_path, dotenv="raise ImportError")  # requests と yaml はあるが、dotenv が無い
    done, _ = setup_skills("kaggle-env", "--check")
    assert done.returncode == 1
    assert env_results(done.stdout)["kaggle-writeup-fetch"] == "まだ"
    [line] = [line for line in done.stdout.splitlines() if line.startswith("  まだ")]
    assert "dotenv" in line and "requests" not in line and "yaml" not in line
    python3_with(tmp_path, yaml="raise ImportError")
    # どれも起動部の無い版でも、--check は python3 を確かめて結果を出す
    for name in FAKE_VERSIONS:
        (skills / name / "scripts" / "skill_env.py").unlink(missing_ok=True)
    old, _ = setup_skills("kaggle-env", "--check")
    assert old.returncode == 1 and launcher_calls(skills)[3:] == []
    assert env_results(old.stdout) == {
        "kaggle-discussion-sync": "まだ",
        "kaggle-writeup-fetch": "まだ",
        "kaggle-model-sync": "対象外",  # yaml を使わない
        "kaggle-model-leak-scan": "対象外",
    }


def test_setup_script_says_that_python3_does_not_start_and_runs_no_launcher(setup_skills, tmp_path):
    """python3 が起動しないと、起動部もスキルも動かない。環境を作る案内は出さず、原因を言う。"""
    skills = tmp_path / "skills"
    setup_skills("kaggle-skills", **fake_repos())
    give_launchers(skills, list(FAKE_VERSIONS))
    fake_python3(tmp_path, "echo 'pyenv: python3: command not found' >&2; exit 127")
    installed, _ = setup_skills("kaggle-skills", **fake_repos())
    assert installed.returncode == 0  # スキル自体は入っている
    [notice] = notices(installed.stdout)
    assert "python3" in notice and "kaggle-env" not in notice
    assert "pyenv: python3: command not found" in notice  # 直し方は原因で変わるので、python3 の言ったことを見せる
    for args in (["kaggle-env"], ["kaggle-env", "--check"], ["kaggle-env", "--python", sys.executable]):
        done, _ = setup_skills(*args)
        assert done.returncode == 1 and "pyenv: python3: command not found" in done.stderr, args
        # スキルごとに同じ失敗を並べず、原因を 1 回だけ言って止まる
        assert "python3 が起動しません" in done.stderr and "== 結果" not in done.stdout, args
    assert launcher_calls(skills) == []


@pytest.mark.parametrize(
    ("without_launcher", "stubs", "expected"),
    [
        # Writeup 取得は、必要な Python の版を文書にしていないので、版では注意を出さない
        (["kaggle-writeup-fetch"], {"sitecustomize": pretend_version(3, 9, 6)}, {}),
        (["kaggle-writeup-fetch"], {"yaml": "raise ImportError"}, {"kaggle-writeup-fetch": ["yaml"]}),
        (["kaggle-model-sync"], {"yaml": "raise ImportError"}, {}),  # モデル一覧は yaml を使わない
        (
            ["kaggle-model-sync"],
            {"sitecustomize": pretend_version(3, 10, 9)},
            {"kaggle-model-sync": ["3.11", "3.10"]},
        ),
        (["kaggle-discussion-sync"], {"sitecustomize": pretend_version(3, 10, 9)}, {}),
        # 2 つのうち、足りないもののあるスキルだけを名指しする
        (
            ["kaggle-discussion-sync", "kaggle-writeup-fetch"],
            {"sitecustomize": pretend_version(3, 9, 6)},
            {"kaggle-discussion-sync": ["3.10", "3.9"]},
        ),
        (
            ["kaggle-model-sync", "kaggle-writeup-fetch"],
            {"yaml": "raise ImportError"},
            {"kaggle-writeup-fetch": ["yaml"]},
        ),
        (
            ["kaggle-model-sync", "kaggle-discussion-sync"],
            {"sitecustomize": pretend_version(3, 10, 9), "yaml": "raise ImportError"},
            {"kaggle-model-sync": ["3.11", "3.10"], "kaggle-discussion-sync": ["yaml"]},
        ),
    ],
    ids=[
        "writeup-old",
        "writeup-no-yaml",
        "models-no-yaml",
        "models-old",
        "discussion-3.10",
        "one-of-two-old",
        "one-of-two-no-yaml",
        "two-for-different-reasons",
    ],
)
def test_setup_script_warns_about_python3_only_for_the_skills_that_it_cannot_run(
    setup_skills, tmp_path, without_launcher, stubs, expected
):
    """起動部の無い版は python3 をそのまま使う。注意は、足りないもののあるスキルと、そのスキルに足りないものだけを言う。"""
    skills = tmp_path / "skills"
    setup_skills("kaggle-skills", **fake_repos())
    give_launchers(skills, [name for name in FAKE_VERSIONS if name not in without_launcher])
    python3_with(tmp_path, **stubs)
    done, _ = setup_skills("kaggle-skills", **fake_repos())
    assert done.returncode == 0
    if not expected:
        assert notices(done.stdout) == []
        return
    [notice] = notices(done.stdout)
    # 「 スキル名（足りないもの）」の並びを {スキル名: 足りないもの} にする
    named = dict(re.findall(r" (kaggle-[\w-]+)（([^）]*)）", notice.split(":", 2)[2]))
    assert set(named) == set(expected)
    for name, words in expected.items():
        assert all(word in named[name] for word in words)
        assert "yaml" in words or "yaml" not in named[name]


def test_setup_script_checks_python3_without_reading_modules_of_the_current_folder(setup_skills, tmp_path):
    """python3 -c は、いまのフォルダのファイルを import する。スキルは自分のフォルダから動くので、確認もそこを読まない。"""
    setup_skills("kaggle-skills", **fake_repos())
    python3_with(tmp_path, yaml="raise ImportError")
    project = tmp_path / "project"
    project.mkdir()
    (project / "yaml.py").write_text("open('imported.txt', 'w').close()\n")
    done = subprocess.run(
        ["bash", str(ROOT / "tools/setup_agent_skills.sh"), "kaggle-env", "--check"],
        capture_output=True,
        text=True,
        cwd=project,
        env=os.environ
        | {
            "PATH": f"{tmp_path / 'bin'}{os.pathsep}{os.environ['PATH']}",
            "HOME": str(tmp_path / "home"),
            "CLAUDE_SKILLS_DIR": str(tmp_path / "skills"),
            "FAKE_GIT_LOG": str(tmp_path / "git.log"),
        },
    )
    assert env_results(done.stdout)["kaggle-writeup-fetch"] == "まだ"  # いまのフォルダの yaml.py を、有るものに数えない
    assert not (project / "imported.txt").exists()


def test_setup_script_checks_the_python3_of_the_folder_it_is_called_from(setup_skills, tmp_path):
    """python3 がフォルダごとに決まる環境（相対パスの PATH など）では、スキルを動かすときと同じ python3 を確かめる。"""
    setup_skills("kaggle-skills", **fake_repos())
    python3_with(tmp_path, yaml="raise ImportError")  # PATH の絶対パスの側の python3 には yaml が無い
    project = tmp_path / "project"
    local = project / "localbin"
    local.mkdir(parents=True)
    full = tmp_path / "full"
    full.mkdir()
    for name in ("requests", "yaml", "dotenv"):
        (full / f"{name}.py").write_text("")
    (local / "python3").write_text(f"#!/bin/sh\nPYTHONPATH='{full}' exec '{sys.executable}' \"$@\"\n")
    (local / "python3").chmod(0o755)
    done = subprocess.run(
        ["bash", str(ROOT / "tools/setup_agent_skills.sh"), "kaggle-env", "--check"],
        capture_output=True,
        text=True,
        cwd=project,
        env=os.environ
        | {
            "PATH": f"localbin{os.pathsep}{tmp_path / 'bin'}{os.pathsep}{os.environ['PATH']}",
            "HOME": str(tmp_path / "home"),
            "CLAUDE_SKILLS_DIR": str(tmp_path / "skills"),
            "FAKE_GIT_LOG": str(tmp_path / "git.log"),
        },
    )
    assert env_results(done.stdout)["kaggle-writeup-fetch"] == "対象外", done.stdout + done.stderr


def test_setup_script_prints_its_usage_and_nothing_of_its_code(setup_skills):
    done, _ = setup_skills()
    assert done.returncode == 2
    for command in ("status", "kaggle-skills", "kaggle-env", "nstack", "mcp", "pstack"):
        assert f"tools/setup_agent_skills.sh {command}" in done.stdout
    assert "set -euo" not in done.stdout and "ROOT=" not in done.stdout


def test_setup_script_status_shows_installed_versions_and_missing_skills(setup_skills, tmp_path):
    setup_skills("kaggle-skills", **fake_repos(), FAKE_GIT_FAIL="ccc3333")
    done, clones = setup_skills("status")
    assert done.returncode == 0, done.stderr
    expected = {name: f"あり  {name} ({version})" for name, version in FAKE_VERSIONS.items()}
    assert reported(done.stdout) == expected | {"kaggle-model-sync": "なし  kaggle-model-sync"}
    assert clones == {} and not (tmp_path / "skills" / "kaggle-model-sync").exists()  # status は何も変えない


def test_tools_mentioned_in_docs_exist():
    modules = {p.stem for p in (ROOT / "tools").glob("*.py")}
    for doc in DOCS:
        for name in re.findall(r"python -m tools\.(\w+)", doc.read_text(encoding="utf-8")):
            assert name in modules, f"{doc.relative_to(ROOT)}: tools.{name} はありません"


def test_ci_verifies_the_evaluator_freeze():
    """凍結中の評価器を書き換えた PR が、テストが通るだけで緑にならないようにする。"""
    workflow = yaml.safe_load((ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8"))
    steps = workflow["jobs"]["check"]["steps"]
    freeze = next(step for step in steps if "tools.evaluator_lock" in step.get("run", ""))
    # 凍結の記録ごと書き換えた変更は、前のコミットの記録と比べないと分からない
    assert freeze["run"] == 'python -m tools.evaluator_lock verify --base "$BASE"'
    assert freeze["env"] == {"BASE": "${{ github.event.pull_request.base.sha || github.event.before }}"}
    checkout = next(step for step in steps if step.get("uses", "").startswith("actions/checkout@"))
    assert checkout["with"]["fetch-depth"] == 0  # 既定では1コミットしか取らず、前のコミットを読めない
    assert freeze["if"] == "${{ !cancelled() }}"  # lint やテストが落ちても、評価器の変更は報告する
