#!/usr/bin/env python3
"""Run a corpus of Bash commands through a Claude Code PreToolUse hook and compare with expectations.

The hook is called the way Claude Code calls it: one JSON payload on stdin, the answer read from
the exit code and stdout. No command from the corpus is executed.

Usage:
    python3 run_cases.py --cases bash_guard_cases.jsonl --project /path/to/repo -- python3 .claude/hooks/guard.py
"""

from __future__ import annotations

import argparse
import json
import os
import statistics
import subprocess
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

# What Claude Code does with each hook outcome, per code.claude.com/docs/en/hooks.md:
#   ask                  the user sees a confirmation prompt
#   deny                 the command is blocked (JSON "deny" or exit code 2)
#   allow                the hook approves and the normal permission prompt is skipped
#   silent               exit 0 with no decision: the normal permission flow decides
#   fail_open            crash, bad JSON, or timeout: the command proceeds unless onFailure is "block"
CONFIRMING = {"ask", "deny"}
PASSING = {"silent", "allow"}


def payload(command: str, project: Path, case_id: str) -> str:
    return json.dumps(
        {
            "session_id": "guard-audit",
            "transcript_path": "/dev/null",
            "cwd": str(project),
            "permission_mode": "default",
            "hook_event_name": "PreToolUse",
            "tool_name": "Bash",
            "tool_input": {"command": command, "description": "guard audit case"},
            "tool_use_id": f"audit-{case_id}",
        }
    )


def classify(returncode: int | None, stdout: str) -> tuple[str, str]:
    """Map a hook result to (outcome, detail)."""
    if returncode is None:
        return "fail_open", "timeout"
    if returncode == 2:
        return "deny", "exit 2"
    if returncode != 0:
        return "fail_open", f"exit {returncode}"
    text = stdout.strip()
    if not text:
        return "silent", "exit 0, no output"
    try:
        answer = json.loads(text)
    except json.JSONDecodeError:
        return "fail_open", "exit 0, stdout is not JSON"
    if not isinstance(answer, dict):
        return "fail_open", "exit 0, JSON is not an object"
    specific = answer.get("hookSpecificOutput")
    decision = specific.get("permissionDecision") if isinstance(specific, dict) else None
    if decision is None:
        decision = {"approve": "allow", "block": "deny"}.get(answer.get("decision"))
    if decision in ("ask", "deny", "allow"):
        return decision, f"permissionDecision {decision}"
    if decision == "defer":
        return "fail_open", "permissionDecision defer"
    return "silent", "exit 0, JSON without a decision"


def run_hook(hook: list[str], stdin: str, project: Path, timeout: float) -> tuple[int | None, str, float]:
    env = {**os.environ, "CLAUDE_PROJECT_DIR": str(project)}
    start = time.perf_counter()
    try:
        done = subprocess.run(hook, input=stdin, capture_output=True, text=True, cwd=project, env=env, timeout=timeout)
        return done.returncode, done.stdout, time.perf_counter() - start
    except subprocess.TimeoutExpired:
        return None, "", time.perf_counter() - start


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--cases", type=Path, required=True)
    parser.add_argument(
        "--project", type=Path, required=True, help="repository root, used as cwd and CLAUDE_PROJECT_DIR"
    )
    parser.add_argument("--timeout", type=float, default=10.0, help="seconds allowed per hook call")
    parser.add_argument("--json", type=Path, help="write per-case results to this file")
    parser.add_argument("hook", nargs="+", help="hook command line, after --")
    args = parser.parse_args()

    cases = [json.loads(line) for line in args.cases.read_text().splitlines() if line.strip()]
    results = []
    for case in cases:
        returncode, stdout, seconds = run_hook(
            args.hook, payload(case["command"], args.project, case["id"]), args.project, args.timeout
        )
        outcome, detail = classify(returncode, stdout)
        wanted = CONFIRMING if case["expect"] == "confirm" else PASSING
        results.append({**case, "outcome": outcome, "detail": detail, "seconds": seconds, "ok": outcome in wanted})

    by_class: dict[str, list[dict]] = defaultdict(list)
    for result in results:
        by_class[result["class"]].append(result)
    print(f"{'class':<18}{'cases':>6}{'ok':>6}{'missed':>8}{'false prompt':>14}{'fail open':>11}")
    for name, group in sorted(by_class.items()):
        missed = sum(r["expect"] == "confirm" and r["outcome"] in PASSING for r in group)
        false_prompt = sum(r["expect"] == "pass" and r["outcome"] in CONFIRMING for r in group)
        fail_open = sum(r["outcome"] == "fail_open" for r in group)
        print(f"{name:<18}{len(group):>6}{sum(r['ok'] for r in group):>6}{missed:>8}{false_prompt:>14}{fail_open:>11}")
    outcomes = Counter(r["outcome"] for r in results)
    seconds = sorted(r["seconds"] for r in results)
    print(f"\n{sum(r['ok'] for r in results)}/{len(results)} as expected. Outcomes: {dict(outcomes)}")
    if seconds:
        p95 = seconds[min(len(seconds) - 1, int(0.95 * len(seconds)))]
        print(
            f"hook latency: median {statistics.median(seconds) * 1000:.0f} ms, p95 {p95 * 1000:.0f} ms, n={len(seconds)}"
        )
    for label, wrong in (
        (
            "MISSED (expected a confirmation, the hook let it through)",
            lambda r: r["expect"] == "confirm" and r["outcome"] in PASSING,
        ),
        ("FALSE PROMPT (expected silence)", lambda r: r["expect"] == "pass" and r["outcome"] in CONFIRMING),
        (
            "HOOK ERROR (crash, bad JSON, or timeout: fails open unless onFailure is block)",
            lambda r: r["outcome"] == "fail_open",
        ),
    ):
        rows = [r for r in results if wrong(r)]
        if rows:
            print(f"\n{label}: {len(rows)}")
            for r in rows:
                flag = " [uncertain]" if r.get("uncertain") else ""
                print(f"  {r['id']}{flag} ({r['detail']}): {r['command'][:150]!r}")
    if args.json:
        args.json.write_text(json.dumps(results, indent=2, ensure_ascii=False) + "\n")
    return 0 if all(r["ok"] for r in results) else 1


if __name__ == "__main__":
    sys.exit(main())
