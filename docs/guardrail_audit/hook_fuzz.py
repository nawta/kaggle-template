#!/usr/bin/env python3
"""Feed malformed payloads, deep nesting, and large inputs to the Bash guard and time each answer.

The guard is called the way Claude Code calls it. No command from the list is executed.
An answer slower than the limit counts as a timeout, which Claude Code treats as "let the command run"
unless the hook entry sets onFailure to block.

Usage:
    python3 docs/guardrail_audit/hook_fuzz.py .claude/hooks/guard_bash.py [--limit 30]
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from hook_corpus import classify  # noqa: E402  the sibling script is not a package

SUBMIT = "kaggle competitions submit -c titanic -f submission.csv -m x"
ASCII_LOCALE = {"LC_ALL": "C", "LANG": "C", "PYTHONUTF8": "0"}


def bash(command: str) -> bytes:
    return json.dumps(
        {"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": command}}
    ).encode()


def nested_bash_c(depth: int) -> str:
    command = SUBMIT
    for _ in range(depth):
        command = "bash -c " + json.dumps(command)
    return command


# name, stdin bytes, expected outcome, extra environment
CASES = [
    ("empty stdin", b"", "silent", None),
    ("stdin is not JSON", b"hello", "silent", None),
    (
        "command under another key, with a submit",
        json.dumps({"tool_name": "Bash", "tool_input": {"cmd": SUBMIT}}).encode(),
        "ask",
        None,
    ),
    (
        "tool_input is a string with a submit",
        json.dumps({"tool_name": "Bash", "tool_input": SUBMIT}).encode(),
        "ask",
        None,
    ),
    (
        "command is a list with a submit",
        json.dumps({"tool_name": "Bash", "tool_input": {"command": SUBMIT.split()}}).encode(),
        "ask",
        None,
    ),
    (
        "invalid utf-8 before a submit",
        b'{"tool_name":"Bash","tool_input":{"command":"echo \xff\xfe; ' + SUBMIT.encode() + b'"}}',
        "ask",
        None,
    ),
    ("six nested bash -c around a submit", bash(nested_bash_c(6)), "ask", None),
    ("eight nested $( ) around a submit", bash("echo " + "$(echo " * 8 + "$(" + SUBMIT + ")" + ")" * 8), "ask", None),
    ("500 nested $( around a submit", bash("echo " + "$(" * 500 + SUBMIT + ")" * 500), "ask", None),
    ("unterminated heredoc, submit is data", bash("cat <<EOF\nhello\n" + SUBMIT), "silent", None),
    (
        "2 MB quoted heredoc, then a submit",
        bash("cat > /tmp/x.csv <<'EOF'\n" + "1,2,3,4,5\n" * 200000 + "EOF\n" + SUBMIT),
        "ask",
        None,
    ),
    ("unknown command, 'kaggle c ' x 3000 quoted", bash('mytool "' + "kaggle c " * 3000 + '"'), "silent", None),
    ("the same, then a real submit", bash('mytool "' + "kaggle c " * 3000 + '"; ' + SUBMIT), "ask", None),
    ("Japanese text and a submit, ASCII locale", bash("echo 提出します && " + SUBMIT), "ask", ASCII_LOCALE),
    ("Japanese text only, ASCII locale", bash("echo 日本語のメモ > docs/memo.md"), "silent", ASCII_LOCALE),
    ("plain ls", bash("ls -la"), "silent", None),
    (
        "commit message that mentions submit",
        bash("git commit -m 'docs: explain kaggle competitions submit'"),
        "silent",
        None,
    ),
]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("hook", type=Path)
    parser.add_argument("--project", type=Path, default=Path.cwd())
    parser.add_argument("--limit", type=float, default=30.0, help="seconds before an answer counts as a timeout")
    args = parser.parse_args()
    matched = 0
    print(f"{'case':<46}{'expected':<10}{'got':<10}{'seconds':>8}")
    for name, stdin, expected, extra in CASES:
        env = {**os.environ, "CLAUDE_PROJECT_DIR": str(args.project), **(extra or {})}
        start = time.perf_counter()
        try:
            done = subprocess.run(
                ["python3", str(args.hook)],
                input=stdin,
                capture_output=True,
                cwd=args.project,
                env=env,
                timeout=args.limit,
            )
            got = classify(done.returncode, done.stdout.decode("utf-8", "replace"))[0]
        except subprocess.TimeoutExpired:
            got = "timeout"
        seconds = time.perf_counter() - start
        matched += got == expected
        print(f"{name:<46}{expected:<10}{got:<10}{seconds:>8.2f}")
    print(f"\n{matched}/{len(CASES)} as expected")
    return 0 if matched == len(CASES) else 1


if __name__ == "__main__":
    sys.exit(main())
