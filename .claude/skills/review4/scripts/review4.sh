#!/usr/bin/env bash
# review4.sh - 複数モデルの並列コードレビュー（Claude x2 + Codex x2 + CodeRabbit）
#
# 設計ドキュメント: docs/review4.md
# 関連ファイル: ../SKILL.md（統合の手順）, ../reviewers.env（モデルと推論の深さ）,
#               AGENTS.md の「## Code Review Rules」（レビュー観点の唯一の置き場所）
#
# Usage: bash review4.sh [staged|unstaged|all|last-commit|branch]
#   staged      - staged changes のみ (default)。空の場合は last-commit にフォールバック
#   unstaged    - unstaged changes と、未追跡の新規ファイル
#   all         - staged + unstaged + 未追跡。すべて空の場合は last-commit にフォールバック
#   last-commit - 直近コミット (HEAD)
#   branch      - ベースブランチ（REVIEW_BASE、既定 main）から分岐して以降の全変更
#
# モデル名と推論の深さは reviewers.env の1か所で管理する（同名の環境変数があればそちらが優先）。
# 各レビュアーの標準エラーは logs/review4/<日時>/ に残す（失敗の原因を後から読めるようにするため）。

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(git rev-parse --show-toplevel 2>/dev/null || pwd)"
# 以降の git コマンドはリポジトリのルートで実行する。サブディレクトリから呼ばれると、
# `git diff -- .` がそのディレクトリ以下の変更しか拾わず、差分が空に見えるため
cd "$ROOT"

# --- 設定の読み込み（環境変数 > reviewers.env > このファイルの既定値） ---
CONFIG_FILE="${REVIEW4_CONFIG:-$SCRIPT_DIR/../reviewers.env}"
if [ -f "$CONFIG_FILE" ]; then
  while IFS= read -r line || [ -n "$line" ]; do
    line="${line%%#*}"
    case "$line" in
      *=*) ;;
      *) continue ;; # 「=」のない行（空行・コメントだけの行）は無視
    esac
    key="${line%%=*}"
    value="${line#*=}"
    key="$(printf '%s' "$key" | tr -d '[:space:]')"
    value="$(printf '%s' "$value" | sed -e 's/^[[:space:]]*//' -e 's/[[:space:]]*$//')"
    case "$value" in # KEY="value" や KEY='value' と書かれていたら、引用符を外す
      \"*\") value="${value#\"}" && value="${value%\"}" ;;
      \'*\') value="${value#\'}" && value="${value%\'}" ;;
    esac
    case "$key" in
      "" | *[!A-Z0-9_]*) continue ;;
    esac
    if [ -z "${!key+x}" ]; then
      export "$key=$value"
    fi
  done <"$CONFIG_FILE"
fi

CLAUDE_MODEL_1="${CLAUDE_MODEL_1:-opus}"
CLAUDE_MODEL_2="${CLAUDE_MODEL_2:-sonnet}"
CLAUDE_EFFORT="${CLAUDE_EFFORT:-max}"
CODEX_MODEL_1="${CODEX_MODEL_1:-gpt-6.3-astra}"
CODEX_MODEL_2="${CODEX_MODEL_2:-gpt-6.2-sol}"
CODEX_REASONING="${CODEX_REASONING:-xhigh}"
CODEX_PROFILE="${CODEX_PROFILE:-}"

CLAUDE_TIMEOUT="${CLAUDE_TIMEOUT:-3600}"         # 秒
CODEX_TIMEOUT="${CODEX_TIMEOUT:-3600}"           # 秒
CODEX_MAX_RETRIES="${CODEX_MAX_RETRIES:-3}"
CODERABBIT_TIMEOUT="${CODERABBIT_TIMEOUT:-1800}" # 秒
REVIEW_BASE="${REVIEW_BASE:-main}"
REVIEW_MAX_BYTES="${REVIEW_MAX_BYTES:-600000}"   # これを超える差分は途中で切る
UNTRACKED_MAX_BYTES="${UNTRACKED_MAX_BYTES:-200000}"

SCOPE="${1:-staged}"

# --- 作業ディレクトリとログ ---
TMPDIR_REVIEW="$(mktemp -d)"
trap 'rm -rf "$TMPDIR_REVIEW"' EXIT
LOG_DIR="${REVIEW4_LOG_DIR:-$ROOT/logs/review4/$(date +%Y%m%d-%H%M%S)}"
mkdir -p "$LOG_DIR"

CONTEXT_FILE="$TMPDIR_REVIEW/context.txt"
INPUT_FILE="$TMPDIR_REVIEW/input.txt"
OUT_CLAUDE1="$TMPDIR_REVIEW/claude1.md"
OUT_CLAUDE2="$TMPDIR_REVIEW/claude2.md"
OUT_CODEX1="$TMPDIR_REVIEW/codex1.md"
OUT_CODEX2="$TMPDIR_REVIEW/codex2.md"
OUT_CR="$TMPDIR_REVIEW/coderabbit.md"

log() { echo "=== [review4] $* ===" >&2; }

# --- git diff 収集 ---
log "Collecting git diff (scope: $SCOPE)"

case "$SCOPE" in
  staged | unstaged | all | last-commit | branch) ;;
  *)
    echo "Error: Unknown scope '$SCOPE'. Use staged|unstaged|all|last-commit|branch" >&2
    exit 1
    ;;
esac

# uv.lock のような機械生成ファイルは差分から外す
EXCLUDES=(':(exclude)uv.lock')

has_staged_diff() { [ -n "$(git diff --cached --name-only 2>/dev/null)" ]; }
has_unstaged_diff() { [ -n "$(git diff --name-only 2>/dev/null)" ] || [ -n "$(git ls-files --others --exclude-standard 2>/dev/null)" ]; }
has_commit() { git rev-parse --verify HEAD >/dev/null 2>&1; }
branch_base() { git merge-base HEAD "$REVIEW_BASE" 2>/dev/null || git merge-base HEAD "origin/$REVIEW_BASE" 2>/dev/null; }

# HEAD のコミットそのものの差分（マージコミットは第1親との差分）。
# `git log -1 -- <パス>` だと「そのパスに触れた直近のコミット」になり、HEAD とは限らない
show_head() {
  git show --diff-merges=first-parent "$@" HEAD -- . "${EXCLUDES[@]}" 2>/dev/null ||
    git show -m --first-parent "$@" HEAD -- . "${EXCLUDES[@]}"
}

# 未追跡の新規ファイル（git diff には出ない）を、差分と同じ形で出す。
# 日本語などのファイル名が "\343\201…" の形に変換されないよう、NUL 区切りで受け取る
untracked_diff() {
  local f size
  git -c core.quotePath=false ls-files -z --others --exclude-standard | while IFS= read -r -d '' f; do
    [ -f "$f" ] || continue
    size=$(wc -c <"$f")
    if [ "$size" -gt "$UNTRACKED_MAX_BYTES" ] || ! grep -Iq . "$f" 2>/dev/null; then
      echo "# (未追跡ファイル $f は大きいかバイナリのため省略: ${size} bytes)"
      continue
    fi
    git -c core.quotePath=false diff --no-index -- /dev/null "$f" || true
  done
}

# ステージング領域が空の場合は last-commit にフォールバック
EFFECTIVE_SCOPE="$SCOPE"
if [ "$SCOPE" = "staged" ] && ! has_staged_diff; then
  if has_commit; then
    log "No staged changes. Falling back to last-commit."
    EFFECTIVE_SCOPE="last-commit"
  fi
elif [ "$SCOPE" = "all" ] && ! has_staged_diff && ! has_unstaged_diff; then
  if has_commit; then
    log "No staged/unstaged changes. Falling back to last-commit."
    EFFECTIVE_SCOPE="last-commit"
  fi
fi

BASE_COMMIT=""
if [ "$EFFECTIVE_SCOPE" = "branch" ]; then
  BASE_COMMIT="$(branch_base || true)"
  if [ -z "$BASE_COMMIT" ]; then
    echo "Error: ベースブランチ '$REVIEW_BASE' との分岐点が見つかりません（REVIEW_BASE で指定）" >&2
    exit 1
  fi
fi

{
  echo "# Git Status"
  echo '```'
  git status --short
  echo '```'
  echo

  case "$EFFECTIVE_SCOPE" in
    staged)
      echo "# Staged Changes (git diff --cached)"
      echo '```diff'
      git diff --cached -- . "${EXCLUDES[@]}"
      echo '```'
      ;;
    unstaged)
      echo "# Unstaged Changes (git diff) + untracked files"
      echo '```diff'
      git diff -- . "${EXCLUDES[@]}"
      untracked_diff
      echo '```'
      ;;
    all)
      echo "# Staged Changes (git diff --cached)"
      echo '```diff'
      git diff --cached -- . "${EXCLUDES[@]}"
      echo '```'
      echo
      echo "# Unstaged Changes (git diff) + untracked files"
      echo '```diff'
      git diff -- . "${EXCLUDES[@]}"
      untracked_diff
      echo '```'
      ;;
    last-commit)
      echo "# Last Commit ($(git log -1 --format='%h %s' 2>/dev/null))"
      echo '```diff'
      show_head --format=fuller -p
      echo '```'
      ;;
    branch)
      echo "# Branch Changes (${BASE_COMMIT:0:7}..HEAD, base: $REVIEW_BASE)"
      echo '```'
      git log --oneline "$BASE_COMMIT..HEAD"
      echo '```'
      echo '```diff'
      git diff "$BASE_COMMIT" HEAD -- . "${EXCLUDES[@]}"
      echo '```'
      ;;
  esac
} >"$CONTEXT_FILE"

# diff が空かチェック (実質的な内容があるか)
case "$EFFECTIVE_SCOPE" in
  staged) has_content=$(has_staged_diff && echo 1 || echo 0) ;;
  unstaged) has_content=$(has_unstaged_diff && echo 1 || echo 0) ;;
  all) has_content=$({ has_staged_diff || has_unstaged_diff; } && echo 1 || echo 0) ;;
  last-commit) has_content=$(has_commit && [ -n "$(show_head --format= --name-only)" ] && echo 1 || echo 0) ;;
  branch) has_content=$([ -n "$(git diff --name-only "$BASE_COMMIT" HEAD)" ] && echo 1 || echo 0) ;;
esac

if [ "$has_content" = "0" ]; then
  log "No changes detected. Nothing to review."
  echo "No changes detected for scope: $SCOPE (effective: $EFFECTIVE_SCOPE)"
  exit 0
fi

DIFF_SIZE=$(wc -c <"$CONTEXT_FILE")
TRUNCATED=""
if [ "$DIFF_SIZE" -gt "$REVIEW_MAX_BYTES" ]; then
  # 切った位置が行（や文字）の途中になるので、最後の不完全な1行は捨てる
  head -c "$REVIEW_MAX_BYTES" "$CONTEXT_FILE" | sed '$d' >"$CONTEXT_FILE.cut"
  mv "$CONTEXT_FILE.cut" "$CONTEXT_FILE"
  printf '\n```\n\n(差分が %s bytes あり、%s bytes で切りました。スコープを分けて再実行してください)\n' "$DIFF_SIZE" "$REVIEW_MAX_BYTES" >>"$CONTEXT_FILE"
  TRUNCATED="yes"
  log "Context truncated ($DIFF_SIZE -> $REVIEW_MAX_BYTES bytes)"
fi
log "Context collected ($DIFF_SIZE bytes, effective scope: $EFFECTIVE_SCOPE)"

# --- レビュープロンプト ---
# 観点は AGENTS.md の「## Code Review Rules」から取る（Codex の PR レビューと同じ基準を使うため）
extract_review_rules() {
  [ -f "$ROOT/AGENTS.md" ] || return 0
  awk '/^## Code Review Rules/{flag=1; next} /^## /{flag=0} flag' "$ROOT/AGENTS.md"
}

REVIEW_RULES="$(extract_review_rules)"
if [ -z "$REVIEW_RULES" ]; then
  REVIEW_RULES="- リーク: 前処理・エンコーディング・特徴選択を検証データ込みで fit していないか。分割がグループや時系列の構造を守っているか
- 指標: 学習中の評価と競技の指標が一致しているか。指標の実装が1か所か
- OOF: 行数と並びが学習データと一致するか。行を黙って落としていないか
- 学習と推論の一致: 前処理、特徴の順序、欠損の扱いが同じか
- テストデータ: 値や統計をコードに埋め込んでいないか
- 提出形式、再現性（seed・設定の保存）、失敗の握りつぶし"
fi

{
  cat <<'REVIEW_PROMPT'
You are an expert reviewer of machine-learning competition (Kaggle) code. Review the following changes thoroughly.
A bug here does not crash: it silently produces a validation score that cannot be trusted. Hunt for those first.

Review rules for this repository (the project's own checklist):
REVIEW_PROMPT
  echo "$REVIEW_RULES"
  cat <<'REVIEW_PROMPT'

Also check ordinary correctness: logic errors, off-by-one and index misalignment, unhandled edge cases,
errors that are swallowed, missing tests for changed behaviour, and shell/secret handling in tools.

Output format:
- Use markdown, written in Japanese
- Group findings by severity: Critical > Warning > Suggestion > Good
- For each finding give: file path, line reference, what is wrong, why it matters for the score or for reproducibility, and a concrete fix
- Say which rules you checked and found no problem with, and which you could not check from the diff alone
- Do not invent problems. If the change looks correct, say so briefly
REVIEW_PROMPT
  echo
  cat "$CONTEXT_FILE"
} >"$INPUT_FILE"

# --- 実行の共通部品 ---
KILL_GRACE="${REVIEW4_KILL_GRACE:-10}" # TERM を送ってから KILL するまで待つ秒数

# プロセスと、その子・孫プロセスの PID を並べる（CLI が起動した子プロセスを残さないため）。
# 親が先に終わると子を辿れなくなるので、シグナルを送る前に呼んで結果を取っておく
descendants() {
  local pid="$1" child
  for child in $(pgrep -P "$pid" 2>/dev/null || true); do
    descendants "$child"
  done
  echo "$pid"
}

# send_signal <シグナル> <PID...>
send_signal() {
  local sig="$1" pid
  shift
  for pid in "$@"; do
    kill "-$sig" "$pid" 2>/dev/null || true
  done
}

# どれか1つでも動いていれば 0。終了済みで回収待ちのプロセス（ゾンビ）は動いていないものとして扱う
any_running() {
  local pid stat
  for pid in "$@"; do
    kill -0 "$pid" 2>/dev/null || continue
    stat="$(ps -o stat= -p "$pid" 2>/dev/null | tr -d ' ' || true)"
    if [[ -n "$stat" && "$stat" != Z* ]]; then return 0; fi
  done
  return 1
}

# run_with_timeout <秒> <stdout> <stderr> <command...>  標準入力は INPUT_FILE。タイムアウトは 124 を返す。
# TERM を無視する CLI でも戻ってこられるよう、猶予のあと KILL する
run_with_timeout() {
  local limit="$1" out="$2" err="$3"
  shift 3
  "$@" <"$INPUT_FILE" >"$out" 2>"$err" &
  local pid=$!
  local waited=0
  while kill -0 "$pid" 2>/dev/null; do
    if [ "$waited" -ge "$limit" ]; then
      local pids grace=0
      pids="$(descendants "$pid" | tr '\n' ' ')"
      # shellcheck disable=SC2086  # PID の並びを、空白で分けて渡す
      send_signal TERM $pids
      # shellcheck disable=SC2086
      while any_running $pids && [ "$grace" -lt "$KILL_GRACE" ]; do
        sleep 1
        grace=$((grace + 1))
      done
      # shellcheck disable=SC2086
      send_signal KILL $pids
      wait "$pid" 2>/dev/null || true
      return 124
    fi
    sleep 2
    waited=$((waited + 2))
  done
  wait "$pid"
}

# 失敗したレビュアーの出力欄に、原因の手がかり（標準エラーの末尾）を残す
write_failure() {
  local out="$1" label="$2" reason="$3" err="$4"
  {
    echo "_${label} はレビューを返せませんでした（${reason}）。ログ: ${err#"$ROOT"/}_"
    if [ -s "$err" ]; then
      echo
      echo '```'
      tail -n 15 "$err"
      echo '```'
    fi
  } >"$out"
}

run_claude() {
  local model="$1" out="$2" label="$3" err="$LOG_DIR/$4.stderr.log"
  log "Starting $label ($model, effort=${CLAUDE_EFFORT:-default})"
  if ! command -v claude >/dev/null 2>&1; then
    : >"$err"
    write_failure "$out" "$label" "claude コマンドが見つかりません" "$err"
    return 0
  fi
  local cmd=(claude -p --model "$model" --disallowed-tools "Bash Edit Write NotebookEdit" --no-session-persistence)
  if [ -n "$CLAUDE_EFFORT" ]; then
    cmd=(env "CLAUDE_CODE_EFFORT_LEVEL=$CLAUDE_EFFORT" "${cmd[@]}")
  fi
  local code=0
  run_with_timeout "$CLAUDE_TIMEOUT" "$out" "$err" "${cmd[@]}" || code=$?
  if [ "$code" -eq 124 ]; then
    log "$label timed out (${CLAUDE_TIMEOUT}s)"
    write_failure "$out" "$label" "${CLAUDE_TIMEOUT} 秒でタイムアウト" "$err"
  elif [ "$code" -ne 0 ] || [ ! -s "$out" ]; then
    log "$label failed (exit=$code)"
    write_failure "$out" "$label" "exit=$code" "$err"
  else
    log "$label completed"
  fi
}

run_coderabbit() {
  local out="$1" label="CodeRabbit" err="$LOG_DIR/coderabbit.stderr.log"
  log "Starting $label"
  : >"$err"
  if ! command -v cr >/dev/null 2>&1; then
    log "$label skipped: cr command not found"
    echo "_${label} skipped: \`cr\` CLI not installed (\`curl -fsSL https://cli.coderabbit.ai/install.sh | sh\`)._" >"$out"
    return 0
  fi
  local cmd=(cr --plain)
  case "$EFFECTIVE_SCOPE" in
    last-commit) cmd=(cr --base HEAD~1 --plain) ;;
    branch) cmd=(cr --base "$REVIEW_BASE" --plain) ;;
  esac
  local code=0
  run_with_timeout "$CODERABBIT_TIMEOUT" "$out" "$err" "${cmd[@]}" || code=$?
  if [ "$code" -ne 0 ]; then
    log "$label failed (exit=$code)"
    write_failure "$out" "$label" "exit=${code}。未ログインなら \`cr auth login\`" "$err"
  else
    log "$label completed"
  fi
}

# Codex は3段階で試す: 1) 指定モデル + 推論の深さ（または profile） 2) 指定モデルのみ 3) アカウントの既定モデル
# モデル名は入れ替わりが速いので、名前が通らなくなってもレビュー自体は返るようにしてある
run_codex() {
  local model="$1" out="$2" label="$3" tag="$4"
  local attempt=1
  if ! command -v codex >/dev/null 2>&1; then
    : >"$LOG_DIR/$tag.stderr.log"
    write_failure "$out" "$label" "codex コマンドが見つかりません" "$LOG_DIR/$tag.stderr.log"
    return 0
  fi
  while [ "$attempt" -le "$CODEX_MAX_RETRIES" ]; do
    local err="$LOG_DIR/$tag.attempt$attempt.stderr.log"
    local cmd=(codex exec -s read-only)
    local how="account default"
    case "$attempt" in
      1)
        if [ -n "$CODEX_PROFILE" ]; then
          cmd+=(--profile "$CODEX_PROFILE")
          how="profile=$CODEX_PROFILE"
        else
          cmd+=(-m "$model")
          how="$model"
          if [ -n "$CODEX_REASONING" ]; then
            cmd+=(-c "model_reasoning_effort=\"$CODEX_REASONING\"")
            how="$model, reasoning=$CODEX_REASONING"
          fi
        fi
        ;;
      2)
        cmd+=(-m "$model")
        how="$model"
        ;;
    esac
    cmd+=(-)
    log "Starting $label ($how) [attempt $attempt/$CODEX_MAX_RETRIES]"
    local code=0
    run_with_timeout "$CODEX_TIMEOUT" "$out" "$err" "${cmd[@]}" || code=$?
    if [ "$code" -eq 0 ] && [ -s "$out" ]; then
      log "$label completed (attempt $attempt, $how)"
      if [ "$attempt" -gt 1 ]; then
        printf '\n\n_注: %s は指定どおりの設定では実行できず、「%s」で実行しました。reviewers.env を確認してください。_\n' "$label" "$how" >>"$out"
      fi
      return 0
    fi
    if [ "$code" -eq 124 ]; then
      # 時間切れは設定を変えて試し直しても同じだけ待つことになるので、ここで打ち切る
      log "$label timed out (${CODEX_TIMEOUT}s, attempt $attempt)"
      write_failure "$out" "$label" "${CODEX_TIMEOUT} 秒でタイムアウト" "$err"
      return 0
    fi
    log "$label failed (exit=$code, attempt $attempt/$CODEX_MAX_RETRIES)"
    attempt=$((attempt + 1))
  done
  write_failure "$out" "$label" "${CODEX_MAX_RETRIES} 回試して失敗" "$LOG_DIR/$tag.attempt$CODEX_MAX_RETRIES.stderr.log"
}

# --- 5レビュアー並列実行 ---
log "Launching 5 reviewers in parallel (logs: ${LOG_DIR#"$ROOT"/})"

run_claude "$CLAUDE_MODEL_1" "$OUT_CLAUDE1" "Claude-1" "claude1" &
PID_C1=$!
run_claude "$CLAUDE_MODEL_2" "$OUT_CLAUDE2" "Claude-2" "claude2" &
PID_C2=$!
run_codex "$CODEX_MODEL_1" "$OUT_CODEX1" "Codex-1" "codex1" &
PID_CX1=$!
run_codex "$CODEX_MODEL_2" "$OUT_CODEX2" "Codex-2" "codex2" &
PID_CX2=$!
run_coderabbit "$OUT_CR" &
PID_CR=$!

log "Waiting for all reviewers (PIDs: $PID_C1 $PID_C2 $PID_CX1 $PID_CX2 $PID_CR)"
wait $PID_C1 $PID_C2 $PID_CX1 $PID_CX2 $PID_CR || true
log "All reviewers completed"

CODEX_NOTE="reasoning=${CODEX_REASONING:-default}"
if [ -n "$CODEX_PROFILE" ]; then CODEX_NOTE="profile=$CODEX_PROFILE"; fi

# --- 結果統合出力 ---
cat <<EOF
# Code Review Results (5-Reviewer Parallel Review)

**Scope**: ${SCOPE} (effective: ${EFFECTIVE_SCOPE})${TRUNCATED:+ / 差分が大きいため途中で切っています}
**Reviewers**: Claude-1=${CLAUDE_MODEL_1}, Claude-2=${CLAUDE_MODEL_2} (effort=${CLAUDE_EFFORT:-default}) / Codex-1=${CODEX_MODEL_1}, Codex-2=${CODEX_MODEL_2} (${CODEX_NOTE}) / CodeRabbit
**Logs**: ${LOG_DIR#"$ROOT"/}

---

## Review by Claude-1 (${CLAUDE_MODEL_1})

$(cat "$OUT_CLAUDE1")

---

## Review by Claude-2 (${CLAUDE_MODEL_2})

$(cat "$OUT_CLAUDE2")

---

## Review by Codex-1 (${CODEX_MODEL_1})

$(cat "$OUT_CODEX1")

---

## Review by Codex-2 (${CODEX_MODEL_2})

$(cat "$OUT_CODEX2")

---

## Review by CodeRabbit

$(cat "$OUT_CR")

---

_Generated by review4 skill_
EOF
