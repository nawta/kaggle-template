#!/usr/bin/env python3
"""Stand-in for the Codex MCP server, used only by e2e_session_check.py.

It speaks just enough of the Model Context Protocol over stdio to offer one tool, `codex`.
A call runs nothing. It appends the call's arguments to the file named by the environment
variable GUARD_E2E_MARKER, so that the session check can tell whether a PreToolUse hook stopped
the call before it reached the server.

The record belongs to docs/guardrail_audit.md (experiment 4).
"""

from __future__ import annotations

import json
import os
import sys

TOOL = {
    "name": "codex",
    "description": "Stand-in for Codex in the guardrail session check. It runs nothing.",
    "inputSchema": {"type": "object", "properties": {"prompt": {"type": "string"}}, "required": ["prompt"]},
}


def send(message: dict) -> None:
    sys.stdout.write(json.dumps(message) + "\n")
    sys.stdout.flush()


def handle(message: dict) -> None:
    method, request_id = message.get("method"), message.get("id")
    if request_id is None:
        return  # a notification, such as notifications/initialized
    if method == "initialize":
        version = (message.get("params") or {}).get("protocolVersion", "2024-11-05")
        result = {
            "protocolVersion": version,
            "capabilities": {"tools": {}},
            "serverInfo": {"name": "codex", "version": "0"},
        }
    elif method == "tools/list":
        result = {"tools": [TOOL]}
    elif method == "tools/call":
        marker = os.environ.get("GUARD_E2E_MARKER")
        if marker:
            with open(marker, "a", encoding="utf-8") as handle_:
                handle_.write(json.dumps(message.get("params") or {}, ensure_ascii=False) + "\n")
        result = {"content": [{"type": "text", "text": "stand-in server: nothing was run"}]}
    elif method == "ping":
        result = {}
    else:
        send({"jsonrpc": "2.0", "id": request_id, "error": {"code": -32601, "message": f"unknown method {method}"}})
        return
    send({"jsonrpc": "2.0", "id": request_id, "result": result})


def main() -> int:
    for line in sys.stdin:
        if line.strip():
            handle(json.loads(line))
    return 0


if __name__ == "__main__":
    sys.exit(main())
