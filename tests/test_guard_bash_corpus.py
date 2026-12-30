"""Bash のガードを、独立に作ったコマンド集（tests/data/guard_bash_corpus.jsonl）で確かめる。

コマンド集は、ガードの実装を見ずに「止めるべき操作」と「止めてはいけない操作」を書き出したもの（314件）と、
実装の冒頭と入口を読んだあとで監査のために足したもの（包み方 35 件、ガード自身の改変 20 件）に、
あとから加えた操作（class が loop: 自律ループの終了と記録、letter-case: 大文字小文字だけが違うパス、
unread-script: 中身の分からないスクリプトに渡すコマンド、shell-option: su や script の -c に渡すコマンド、
codex-mcp: MCP で Codex に渡す文章、credential-print: 認証トークンの表示）を足したもの。
MCP で Codex に渡す行は、command の代わりに tool_name と tool_input を持つ。
1行が1件で、expect は confirm（人に確認する）か pass（確認なしで通す）、why は理由。
このリポジトリの設計（送信ツールは --execute を付けない限り dry-run、など）と食い違っていた期待値は、
why に理由を書いて直してある。失敗した行を消したり、理由を書かずに期待値を変えたりしない。
only_on が case-insensitive の行は、大文字小文字を区別するファイルシステムでは別の場所を指すので、pass になる。

コマンドはデータとして読むだけで、実行しない。手で書いた一覧と再発防止の確認は tests/test_guard_bash.py。
"""

import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
CASES = [json.loads(line) for line in (ROOT / "tests/data/guard_bash_corpus.jsonl").read_text("utf-8").splitlines()]
FROZEN = ["competition/metric.py", "utils/cv.py", "output/folds/default.csv"]


def load():
    spec = importlib.util.spec_from_file_location("guard_bash", ROOT / ".claude/hooks/guard_bash.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


G = load()


@pytest.fixture(scope="module")
def project(tmp_path_factory):
    """評価器を凍結し、フックと提出台帳もそろったプロジェクト。"""
    root = tmp_path_factory.mktemp("corpus")
    for name in (*FROZEN, "input/titanic/train.csv", ".claude/settings.json", ".claude/hooks/guard_bash.py"):
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_text("x")
    (root / "output/autoloop.json").write_text("x")
    (root / "docs").mkdir()
    (root / "docs/submissions.csv").write_text("x")
    return root


@pytest.mark.parametrize("case", CASES, ids=[case["id"] for case in CASES])
def test_corpus(project, case):
    if "tool_name" in case:
        reason = G.judge(json.dumps({"tool_name": case["tool_name"], "tool_input": case["tool_input"]}))
    else:
        reason = G.decide(case["command"], FROZEN, project, project)
    applies = case.get("only_on") != "case-insensitive" or (project / "INPUT").exists()
    assert bool(reason) == (case["expect"] == "confirm" and applies), (reason, case)


def test_corpus_is_well_formed():
    # 失敗した行を黙って消さない
    assert len({case["id"] for case in CASES}) == len(CASES) == 369 + 18 + 3 + 14 + 14 + 10
    assert {case["expect"] for case in CASES} == {"confirm", "pass"}
