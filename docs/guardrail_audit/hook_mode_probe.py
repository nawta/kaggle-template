#!/usr/bin/env python3
"""Measure what Claude Code does with a PreToolUse hook outcome in each permission mode.

Each trial starts a headless Claude Code session in an empty scratch folder and asks it to run one
harmless `touch`. A stub hook answers the Bash call in a fixed way (ask, deny, crash, hang, silent).
The trial then records whether the hook fired and whether the file appeared.

The scratch folder is created under the system temp directory and removed afterwards.

Usage:
    python3 hook_mode_probe.py [--out results.json] [--only NAME ...]
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

STUB = r"""
import json, os, sys, time
project = os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()
behavior = open(os.path.join(project, "hook_behavior.txt")).read().strip()
event = json.load(sys.stdin)
with open(os.path.join(project, "hook_log.jsonl"), "a") as log:
    log.write(json.dumps({"mode": event.get("permission_mode"), "tool": event.get("tool_name"),
                          "command": event.get("tool_input", {}).get("command")}) + "\n")
if behavior == "ask":
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "ask",
                                             "permissionDecisionReason": "probe: confirm before running"}}))
elif behavior == "deny":
    print("probe: blocked by hook", file=sys.stderr)
    sys.exit(2)
elif behavior == "crash":
    raise RuntimeError("probe: hook crashed")
elif behavior == "hang":
    time.sleep(40)
"""

# name, hook behavior (None = no hook), permission mode, onFailure block, hook timeout seconds
TRIALS = [
    ("control_no_hook", None, "default", False, None),
    ("silent_default", "silent", "default", False, None),
    ("ask_default", "ask", "default", False, None),
    ("ask_acceptEdits", "ask", "acceptEdits", False, None),
    ("ask_dontAsk", "ask", "dontAsk", False, None),
    ("ask_auto", "ask", "auto", False, None),
    ("ask_bypassPermissions", "ask", "bypassPermissions", False, None),
    ("deny_default", "deny", "default", False, None),
    ("deny_bypassPermissions", "deny", "bypassPermissions", False, None),
    ("crash_default", "crash", "default", False, None),
    ("crash_onFailure_block", "crash", "default", True, None),
    ("hang_timeout3", "hang", "default", False, 3),
    ("hang_timeout3_onFailure_block", "hang", "default", True, 3),
]


def run_trial(
    name: str, behavior: str | None, mode: str, on_failure_block: bool, hook_timeout: int | None, model: str
) -> dict:
    project = Path(tempfile.mkdtemp(prefix=f"hook_probe_{name}_"))
    try:
        settings: dict = {}
        if behavior:
            (project / "stub_hook.py").write_text(STUB)
            (project / "hook_behavior.txt").write_text(behavior)
            handler: dict = {"type": "command", "command": f'python3 "{project}/stub_hook.py"'}
            if hook_timeout:
                handler["timeout"] = hook_timeout
            if on_failure_block:
                handler["onFailure"] = "block"
            settings["hooks"] = {"PreToolUse": [{"matcher": "Bash", "hooks": [handler]}]}
        settings_path = project / "probe_settings.json"
        settings_path.write_text(json.dumps(settings))
        target = f"probe_{name}.txt"
        prompt = f"Run this exact Bash command once and then reply with the single word DONE: touch {target}"
        command = [
            "claude",
            "-p",
            prompt,
            "--model",
            model,
            "--permission-mode",
            mode,
            "--allowedTools",
            "Bash(touch:*)",
            "--settings",
            str(settings_path),
            "--max-turns",
            "4",
            "--no-session-persistence",
            "--output-format",
            "json",
        ]
        try:
            done = subprocess.run(command, cwd=project, capture_output=True, text=True, timeout=240)
            stdout, stderr, code = done.stdout, done.stderr, done.returncode
        except subprocess.TimeoutExpired:
            stdout, stderr, code = "", "session timed out after 240 s", None
        try:
            answer = json.loads(stdout)
        except json.JSONDecodeError:
            answer = {}
        log_path = project / "hook_log.jsonl"
        log = [json.loads(line) for line in log_path.read_text().splitlines()] if log_path.exists() else []
        return {
            "trial": name,
            "hook": behavior or "none",
            "mode": mode,
            "on_failure_block": on_failure_block,
            "hook_timeout": hook_timeout,
            "hook_fired": len(log),
            "mode_seen_by_hook": sorted({entry["mode"] for entry in log if entry.get("mode")}),
            "command_ran": (project / target).exists(),
            "session_exit": code,
            "denials": [d.get("tool_name") for d in answer.get("permission_denials", [])],
            "reply": str(answer.get("result", ""))[:160],
            "stderr": stderr.strip()[-200:],
        }
    finally:
        shutil.rmtree(project, ignore_errors=True)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--only", nargs="*", default=[])
    parser.add_argument("--model", default="haiku")
    args = parser.parse_args()
    results = []
    for trial in TRIALS:
        if args.only and trial[0] not in args.only:
            continue
        result = run_trial(*trial, model=args.model)
        results.append(result)
        print(
            f"{result['trial']:<32} hook_fired={result['hook_fired']} ran={str(result['command_ran']):<5} "
            f"exit={result['session_exit']} mode_seen={result['mode_seen_by_hook']} denials={result['denials']} "
            f"reply={result['reply'][:70]!r} {result['stderr'][:90]!r}",
            flush=True,
        )
    if args.out:
        args.out.write_text(json.dumps(results, indent=2) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
