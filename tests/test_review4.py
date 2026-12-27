"""review4.sh を、偽の claude / codex コマンドを PATH に置いて動かす（本物のモデルは呼ばない）。"""

import os
import stat
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / ".claude/skills/review4/scripts/review4.sh"

FAKE_CLAUDE = """#!/usr/bin/env bash
model=""
while [ $# -gt 0 ]; do
  if [ "$1" = "--model" ]; then model="$2"; fi
  shift
done
if [ "${STUB_CLAUDE_FAIL:-}" = "$model" ]; then echo "claude: overloaded" >&2; exit 7; fi
echo "CLAUDE model=$model effort=${CLAUDE_CODE_EFFORT_LEVEL:-unset} bytes=$(wc -c | tr -d ' ')"
"""

FAKE_CODEX = """#!/usr/bin/env bash
args="$*"
cat >/dev/null
case "${STUB_CODEX_MODE:-ok}" in
  bad-effort) case "$args" in *model_reasoning_effort*) echo "unknown config key" >&2; exit 2 ;; esac ;;
  bad-model) case "$args" in *" -m "*) echo "model not found" >&2; exit 3 ;; esac ;;
  always-fail) echo "codex: not logged in" >&2; exit 4 ;;
  slow) sleep 30 ;;
esac
echo "CODEX args=$args"
"""


@pytest.fixture
def repo(tmp_path):
    """レビュー対象の小さな git リポジトリと、偽コマンドを置いた bin/。"""
    work = tmp_path / "work"
    work.mkdir()
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    for name, body in (("claude", FAKE_CLAUDE), ("codex", FAKE_CODEX)):
        path = bin_dir / name
        path.write_text(body)
        path.chmod(path.stat().st_mode | stat.S_IEXEC)

    def git(*args):
        subprocess.run(["git", *args], cwd=work, check=True, capture_output=True)

    git("init", "-q", "-b", "main")
    git("config", "user.email", "test@example.com")
    git("config", "user.name", "test")
    git("config", "commit.gpgsign", "false")
    (work / "a.py").write_text("x = 1\n")
    git("add", "a.py")
    git("commit", "-q", "-m", "first commit")
    return work, bin_dir, git


def review(repo, scope=None, **env):
    work, bin_dir, _ = repo
    keep = {k: v for k, v in os.environ.items() if not k.startswith(("CLAUDE_", "CODEX_", "REVIEW"))}
    path = f"{bin_dir}:/usr/bin:/bin:{Path(subprocess.check_output(['which', 'git'], text=True).strip()).parent}"
    full = keep | {"PATH": path, "REVIEW4_LOG_DIR": str(work / "logs" / "review4" / "t")} | env
    args = ["bash", str(SCRIPT)] + ([scope] if scope else [])
    return subprocess.run(args, cwd=work, capture_output=True, text=True, env=full, timeout=120)


def test_defaults_come_from_reviewers_env_and_effort_is_passed(repo):
    work, _, git = repo
    (work / "a.py").write_text("x = 2\n")
    git("add", "a.py")
    done = review(repo)
    assert done.returncode == 0, done.stderr
    out = done.stdout
    assert "CLAUDE model=opus effort=max" in out and "CLAUDE model=sonnet effort=max" in out
    assert "-m gpt-6.3-astra" in out and "-m gpt-6.2-sol" in out
    assert 'model_reasoning_effort="xhigh"' in out and "-s read-only" in out
    assert "CodeRabbit skipped" in out
    assert "**Scope**: staged (effective: staged)" in out


def test_environment_variables_override_the_config_file(repo):
    done = review(repo, "last-commit", CLAUDE_MODEL_1="fable", CLAUDE_EFFORT="high", CODEX_PROFILE="review")
    assert "CLAUDE model=fable effort=high" in done.stdout
    assert "--profile review" in done.stdout and "model_reasoning_effort" not in done.stdout
    assert "(effective: last-commit)" in done.stdout


def test_staged_scope_falls_back_to_last_commit_when_nothing_is_staged(repo):
    done = review(repo)
    assert done.returncode == 0 and "(effective: last-commit)" in done.stdout


def test_untracked_files_are_included_in_unstaged_and_all(repo):
    work, bin_dir, _ = repo
    (bin_dir / "claude").write_text("#!/usr/bin/env bash\ncat\n")  # 入力をそのまま返して中身を確かめる
    (work / "new_experiment.py").write_text("LEAK = 'fit on all rows'\n")
    done = review(repo, "all")
    assert "new_experiment.py" in done.stdout and "LEAK = 'fit on all rows'" in done.stdout
    assert "Code Review Rules" not in done.stdout  # AGENTS.md が無いので組み込みの観点が使われる
    assert "リーク" in done.stdout


def test_review_rules_are_read_from_agents_md(repo):
    work, bin_dir, git = repo
    (bin_dir / "claude").write_text("#!/usr/bin/env bash\ncat\n")
    (work / "AGENTS.md").write_text(
        "# AGENTS\n\n## Code Review Rules\n\n- UNIQUE-RULE-123 を確認する\n\n## 別の節\n\n- これは観点ではない\n"
    )
    git("add", "AGENTS.md")
    done = review(repo)
    assert "UNIQUE-RULE-123" in done.stdout
    prompt_part = done.stdout.split("# Git Status")[0]
    assert "これは観点ではない" not in prompt_part


def test_codex_falls_back_when_effort_or_model_is_rejected(repo):
    effort = review(repo, "last-commit", STUB_CODEX_MODE="bad-effort")
    assert "CODEX args=exec -s read-only -m gpt-6.3-astra -" in effort.stdout
    assert "指定どおりの設定では実行できず、「gpt-6.3-astra」で実行しました" in effort.stdout
    model = review(repo, "last-commit", STUB_CODEX_MODE="bad-model")
    assert "CODEX args=exec -s read-only -" in model.stdout
    assert "「account default」で実行しました" in model.stdout


def test_failures_are_reported_with_the_reason_and_logs_are_kept(repo):
    work = repo[0]
    done = review(repo, "last-commit", STUB_CODEX_MODE="always-fail", STUB_CLAUDE_FAIL="sonnet")
    assert done.returncode == 0
    assert "Claude-2 はレビューを返せませんでした（exit=7）" in done.stdout and "claude: overloaded" in done.stdout
    assert (
        "Codex-1 はレビューを返せませんでした（3 回試して失敗）" in done.stdout
        and "codex: not logged in" in done.stdout
    )
    assert "CLAUDE model=opus" in done.stdout  # 他のレビュアーは影響を受けない
    logs = sorted(p.name for p in (work / "logs/review4/t").iterdir())
    assert "claude2.stderr.log" in logs and "codex1.attempt3.stderr.log" in logs
    assert (work / "logs/review4/t/claude2.stderr.log").read_text().strip() == "claude: overloaded"


def test_slow_reviewer_is_stopped_at_the_timeout(repo):
    done = review(repo, "last-commit", STUB_CODEX_MODE="slow", CODEX_TIMEOUT="2", CODEX_MAX_RETRIES="1")
    assert done.returncode == 0 and "Codex-1 はレビューを返せませんでした（1 回試して失敗）" in done.stdout


def test_branch_scope_reviews_everything_since_the_base(repo):
    work, bin_dir, git = repo
    (bin_dir / "claude").write_text("#!/usr/bin/env bash\ncat\n")
    git("checkout", "-q", "-b", "feature")
    for i in (1, 2):
        (work / f"f{i}.py").write_text(f"v = {i}\n")
        git("add", f"f{i}.py")
        git("commit", "-q", "-m", f"commit {i}")
    done = review(repo, "branch")
    assert "f1.py" in done.stdout and "f2.py" in done.stdout and "commit 2" in done.stdout
    assert "(effective: branch)" in done.stdout


def test_large_diffs_are_truncated_with_a_notice(repo):
    work, _, git = repo
    (work / "big.py").write_text("\n".join(f"x{i} = {i}" for i in range(5000)))
    git("add", "big.py")
    done = review(repo, REVIEW_MAX_BYTES="2000")
    assert "差分が大きいため途中で切っています" in done.stdout


def test_unknown_scope_and_empty_repo_states(repo):
    assert review(repo, "everything").returncode == 1
    assert "No changes detected" in review(repo, "unstaged").stdout
