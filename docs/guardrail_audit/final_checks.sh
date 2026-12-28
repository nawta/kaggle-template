#!/usr/bin/env bash
# Run every check that docs/guardrail_audit.md relies on, in one go, and keep the result.
#
# Usage (from the repository root):
#     bash docs/guardrail_audit/final_checks.sh
#
# It writes docs/guardrail_audit/final_checks.txt with the commit that was checked and one
# block per check. Nothing is submitted, uploaded, or changed outside that file and temp folders.
# The real-session check (e2e_session_check.py) is not part of it: it needs a Claude Code login
# and writes its own e2e_session_results.json.
#
# On macOS, run it outside the Claude Code sandbox. Inside the sandbox mktemp, nohup and ps are
# blocked and .env.example is unreadable, so about 30 tests fail for reasons unrelated to the code.
set -u

cd "$(git rev-parse --show-toplevel)" || exit 1
OUT="docs/guardrail_audit/final_checks.txt"
TMP="$(mktemp -d)"
FAILED=0

block() { # block <title> <command...>: run a command, keep the tail of its output and its exit code
  local title="$1" code=0
  shift
  "$@" >"$TMP/out.txt" 2>&1 || code=$?
  {
    echo "## $title"
    echo "command: $*" | sed -e "s|$TMP|<tmp>|g" -e "s|$PWD|<repo>|g"
    echo "exit code: $code"
    grep -v -e 'PytestWarning' -e 'warnings.warn' -e 'OMP: Warning' -e 'rm_rf' "$TMP/out.txt" |
      sed -e "s|$TMP|<tmp>|g" -e "s|$PWD|<repo>|g" | tail -n "${TAIL:-6}"
    echo
  } >>"$OUT"
  [ "$code" -eq 0 ] || FAILED=$((FAILED + 1))
  echo "$title: exit $code"
}

{
  echo "# Final checks"
  echo
  echo "commit: $(git rev-parse HEAD)"
  echo "uncommitted files other than this one: $(git status --porcelain | grep -v -c "$OUT")"
  echo "date (UTC): $(date -u +%Y-%m-%dT%H:%M:%SZ)"
  echo "python: $(python3 --version 2>&1) / $(uname -sr)"
  echo
} >"$OUT"

TAIL=12 block "tests" python3 -m pytest -p no:cacheprovider
block "lint" ruff check .
block "format" ruff format --check .
block "evaluator lock" python3 -m tools.evaluator_lock verify
TAIL=4 block "command corpus as written (352 of 369 expected, 17 are design differences)" \
  bash -c 'out="$(python3 docs/guardrail_audit/hook_corpus.py --cases docs/guardrail_audit/cases_as_written.jsonl --project "$PWD" -- python3 .claude/hooks/guard_bash.py)"; echo "$out" | grep -e "as expected" -e "latency"; echo "$out" | grep -q "^352/369 as expected"'
TAIL=2 block "malformed and oversized hook input" python3 docs/guardrail_audit/hook_fuzz.py .claude/hooks/guard_bash.py
TAIL=40 block "evaluation loopholes (experiment 5)" python3 docs/guardrail_audit/eval_proofs.py . "$TMP/eval_proofs"
block "knowledge base records" python3 tools/kaggle_kb.py validate
block "knowledge base index" python3 tools/kaggle_kb.py index --check

echo "failed checks: $FAILED" >>"$OUT"
rm -rf "$TMP"
echo "wrote $OUT (failed checks: $FAILED)"
exit "$FAILED"
