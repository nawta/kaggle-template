#!/usr/bin/env bash
# 長時間ジョブをバックグラウンドで実行し、ログと終了コードを必ず残す。
#
# 設計ドキュメント: docs/agentic_kaggle.md（「長時間ジョブ」）
# 関連: .claude/skills/kaggle-long-job/SKILL.md, .claude/hooks/session_context.py, tests/test_tools_misc.py
#
# 使い方（リポジトリのルートで）:
#   tools/run_bg.sh start <name> -- <command...>   開始してすぐ戻る
#   tools/run_bg.sh status                          一覧: running / done / failed(N) / died
#   tools/run_bg.sh tail <name> [行数]              ログの末尾
#   tools/run_bg.sh wait <name> [秒]                終了まで待ち、ジョブの終了コードで戻る
#   tools/run_bg.sh stop <name>                     このスクリプトで始めたジョブを止める（TERM。止まらなければ KILL）
#
# ログの最終行に `EXIT=<終了コード>` が付く。これが無いのにプロセスが居なければ
# 「途中で死んだ（OOM など）」であり、成功ではない。ログに数字が出ていても成功扱いにしない。
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
RUN_DIR="${RUN_BG_DIR:-$ROOT/logs/runs}"
mkdir -p "$RUN_DIR"

die() {
  echo "エラー: $*" >&2
  exit 2
}

check_name() {
  [[ "${1:-}" =~ ^[A-Za-z0-9._-]+$ ]] || die "ジョブ名は英数字と . _ - だけにしてください: '${1:-}'"
}

# 記録ファイルの名前は <日付8桁>-<時刻6桁>_<ジョブ名>。時刻の部分は桁数を決めて照合する
# （`*_baseline` のような後ろ一致だと、baseline が exp001_baseline の記録まで拾ってしまう）
STAMP_GLOB='[0-9][0-9][0-9][0-9][0-9][0-9][0-9][0-9]-[0-9][0-9][0-9][0-9][0-9][0-9]'

# 同じ名前で一番新しいジョブのパス（拡張子なし）。無ければ空文字。
# 展開結果は名前順 = 時刻順なので、最後の1件が最新
latest() {
  local newest=""
  local f
  for f in "$RUN_DIR"/${STAMP_GLOB}_"$1".cmd; do
    [[ -e "$f" ]] || continue
    newest="$f"
  done
  echo "${newest%.cmd}"
}

# このスクリプトが始めた包みのシェルが生きているか。
# ゾンビと、再起動などで別のプロセスに使い回された PID は「生きていない」として扱う
alive() {
  local pid="$1"
  [[ "$pid" =~ ^[0-9]+$ ]] || return 1
  kill -0 "$pid" 2>/dev/null || return 1
  local stat args
  stat="$(ps -o stat= -p "$pid" 2>/dev/null | tr -d ' ' || true)"
  if [[ "$stat" == Z* ]]; then return 1; fi
  # 包みのシェルは、コマンドラインに自分のスクリプト（RUN_BG_BASE を含む）を持つ。
  # 名前に run_bg を含むだけの別のプロセス（`run_bg.sh wait` など）とは区別する
  args="$(ps -ww -o args= -p "$pid" 2>/dev/null || true)"
  if [[ -n "$args" && "$args" != *RUN_BG_BASE* ]]; then return 1; fi
  return 0
}

state_of() {
  local base="$1"
  if [[ -f "$base.exit" ]]; then
    local code
    code="$(cat "$base.exit")"
    if [[ "$code" == "0" ]]; then echo "done"; else echo "failed($code)"; fi
  elif [[ -f "$base.pid" ]] && alive "$(cat "$base.pid")"; then
    echo "running"
  else
    echo "died"
  fi
}

cmd_start() {
  local name="${1:-}"
  check_name "$name"
  shift
  if [[ "${1:-}" == "--" ]]; then shift; fi
  [[ $# -gt 0 ]] || die "実行するコマンドがありません（tools/run_bg.sh start <name> -- <command...>）"

  local prev
  prev="$(latest "$name")"
  if [[ -n "$prev" && "$(state_of "$prev")" == "running" ]]; then
    die "同じ名前のジョブが実行中です: ${name}（別名にするか、stop してから始めてください）"
  fi

  local base
  base="$RUN_DIR/$(date +%Y%m%d-%H%M%S)_$name"
  while [[ -e "$base.cmd" ]]; do # 同じ秒に同じ名前で始めたときは、前の記録を上書きしないよう1秒ずらす
    sleep 1
    base="$RUN_DIR/$(date +%Y%m%d-%H%M%S)_$name"
  done
  rm -f "$base.pid" "$base.exit"
  printf '%q ' "$@" >"$base.cmd"
  echo >>"$base.cmd"
  {
    echo "# started: $(date -u +%Y-%m-%dT%H:%M:%SZ)"
    echo "# cwd: $PWD"
    echo "# command: $(cat "$base.cmd")"
  } >"$base.log"

  # ジョブを専用のプロセスグループに入れる（stop で子・孫プロセスごと止めるため）。
  # setsid が無い環境（macOS）では、ジョブ制御を有効にして同じ状態を作る
  local launcher=(nohup)
  if command -v setsid >/dev/null 2>&1; then launcher=(setsid nohup); else set -m; fi

  # 包みのシェルが自分の PID を書き、コマンドの終了コードをログと .exit に必ず残す。
  # stop（TERM）で止められたときも EXIT=143 を残す
  RUN_BG_BASE="$base" "${launcher[@]}" bash -c '
    echo $$ >"$RUN_BG_BASE.pid"
    finish() {
      echo "EXIT=$1" >>"$RUN_BG_BASE.log"
      echo "$1" >"$RUN_BG_BASE.exit"
      exit "$1"
    }
    trap "finish 143" TERM
    trap "finish 130" INT
    "$@"
    finish $?
  ' run_bg "$@" >>"$base.log" 2>&1 </dev/null &
  disown 2>/dev/null || true

  local i
  for i in 1 2 3 4 5 6 7 8 9 10; do
    [[ -f "$base.pid" ]] && break
    sleep 0.2
  done
  echo "started: $name (pid $(cat "$base.pid" 2>/dev/null || echo '?'))"
  echo "log: ${base#"$ROOT"/}.log"
  echo "確認: tools/run_bg.sh status / tools/run_bg.sh tail $name"
}

cmd_status() {
  local found=0
  local f
  for f in "$RUN_DIR"/*.cmd; do
    [[ -e "$f" ]] || continue
    found=1
    local base="${f%.cmd}"
    printf '%-12s %s\n' "$(state_of "$base")" "$(basename "$base")"
  done
  if [[ "$found" == "0" ]]; then echo "ジョブはありません"; fi
}

need_job() {
  check_name "${1:-}"
  local base
  base="$(latest "$1")"
  [[ -n "$base" ]] || die "ジョブが見つかりません: $1"
  echo "$base"
}

cmd_tail() {
  local base
  base="$(need_job "${1:-}")"
  local lines="${2:-40}"
  [[ "$lines" =~ ^[0-9]+$ ]] || die "行数は整数にしてください: '$lines'"
  echo "[$(state_of "$base")] $(basename "$base")"
  tail -n "$lines" "$base.log"
}

cmd_wait() {
  local base
  base="$(need_job "${1:-}")"
  local timeout="${2:-0}"
  [[ "$timeout" =~ ^[0-9]+$ ]] || die "待つ秒数は 0 以上の整数にしてください: '$timeout'"
  local waited=0
  while [[ "$(state_of "$base")" == "running" ]]; do
    if [[ "$timeout" != "0" && "$waited" -ge "$timeout" ]]; then
      echo "まだ実行中です（${waited} 秒待ちました）: $(basename "$base")"
      exit 124
    fi
    sleep 5
    waited=$((waited + 5))
  done
  local state
  state="$(state_of "$base")"
  echo "[$state] $(basename "$base")"
  tail -n 15 "$base.log"
  case "$state" in
    done) exit 0 ;;
    died) exit 137 ;;
    *) exit "$(cat "$base.exit")" ;;
  esac
}

cmd_stop() {
  local base
  base="$(need_job "${1:-}")"
  if [[ "$(state_of "$base")" != "running" ]]; then
    echo "実行中ではありません: $(basename "$base") [$(state_of "$base")]"
    return 0
  fi
  local pid
  pid="$(cat "$base.pid")"
  local pgid
  pgid="$(ps -o pgid= -p "$pid" 2>/dev/null | tr -d ' ' || true)"
  # signal_job <シグナル>: setsid で分けた自分のプロセスグループごと送る（グループを分けられなかった場合は子と本体へ）
  signal_job() {
    if [[ -n "$pgid" && "$pgid" == "$pid" ]]; then
      kill "-$1" -- "-$pid" 2>/dev/null || true
    else
      pkill "-$1" -P "$pid" 2>/dev/null || true
      kill "-$1" "$pid" 2>/dev/null || true
    fi
  }
  signal_job TERM
  echo "停止を要求しました: $(basename "$base") (pid $pid)"

  # TERM で止まるのを少し待つ。止まらないジョブ（シグナルを無視している、応答しない）は KILL する
  local grace="${RUN_BG_STOP_GRACE:-10}" waited=0
  [[ "$grace" =~ ^[0-9]+$ ]] || die "RUN_BG_STOP_GRACE は 0 以上の整数にしてください: '$grace'"
  while [[ "$(state_of "$base")" == "running" && "$waited" -lt "$grace" ]]; do
    sleep 1
    waited=$((waited + 1))
  done
  if [[ "$(state_of "$base")" == "running" ]]; then
    signal_job KILL
    sleep 0.5
    # 包みのシェルも KILL されるので、終了の記録はここで代わりに残す（137 = 128 + KILL）
    if [[ ! -f "$base.exit" ]]; then
      echo "EXIT=137" >>"$base.log"
      echo 137 >"$base.exit"
    fi
    echo "TERM で止まらなかったので KILL しました: $(basename "$base") [$(state_of "$base")]"
  else
    echo "停止しました: $(basename "$base") [$(state_of "$base")]"
  fi
}

case "${1:-}" in
  start)
    shift
    cmd_start "$@"
    ;;
  status) cmd_status ;;
  tail)
    shift
    cmd_tail "$@"
    ;;
  wait)
    shift
    cmd_wait "$@"
    ;;
  stop)
    shift
    cmd_stop "$@"
    ;;
  *)
    awk 'NR > 1 && /^#/ { sub(/^# ?/, ""); print; next } NR > 1 { exit }' "${BASH_SOURCE[0]}"
    exit 2
    ;;
esac
