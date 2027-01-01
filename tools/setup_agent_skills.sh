#!/usr/bin/env bash
# エージェント用の外部スキルと MCP を用意する（このリポジトリには同梱していないもの）。
#
# 設計ドキュメント: docs/agentic_kaggle.md（「外部スキルとの関係」）
# 関連: .claude/skills/kaggle-research/SKILL.md, .claude/skills/kaggle-autoloop/SKILL.md, .nstack/config.toml
#
# 使い方（リポジトリのルートで）:
#   tools/setup_agent_skills.sh status          何が入っているかを表示する（何も変更しない）
#   tools/setup_agent_skills.sh kaggle-skills   Discussion 同期 / Writeup 取得 / モデル一覧 / 公開モデルの調査スキルを clone または更新する
#   tools/setup_agent_skills.sh nstack [--dry-run]
#                                               nstack を clone し、このプロジェクトに /nstack と RStack スキルを入れる
#   tools/setup_agent_skills.sh mcp             user スコープの MCP サーバーの登録コマンドを表示する
#   tools/setup_agent_skills.sh pstack          pstack プラグインの入れ方を表示する
#
# 別リポジトリで管理しているスキルのコードは、このテンプレートにコピーしない。clone 先は ~/.claude/skills/（Git 管理外）。
# 環境変数で上書きできる: KAGGLE_DISCUSSION_SKILL_REPO, KAGGLE_WRITEUP_SKILL_REPO, KAGGLE_MODEL_SKILL_REPO,
# KAGGLE_LEAKSCAN_SKILL_REPO, NSTACK_REPO, NSTACK_DIR, CLAUDE_SKILLS_DIR
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SKILLS_DIR="${CLAUDE_SKILLS_DIR:-$HOME/.claude/skills}"
# 外部スキルの一覧: <スキル名>=<clone 元>
EXTERNAL_SKILLS=(
  "kaggle-discussion-sync=${KAGGLE_DISCUSSION_SKILL_REPO:-git@github.com:nawta/Kaggle_Discussion_MCP.git}"
  "kaggle-writeup-fetch=${KAGGLE_WRITEUP_SKILL_REPO:-git@github.com:nawta/Kaggle_WriteUp_SKILL.git}"
  "kaggle-model-sync=${KAGGLE_MODEL_SKILL_REPO:-git@github.com:nawta/Kaggle_Models_SKILL.git}"
  "kaggle-model-leak-scan=${KAGGLE_LEAKSCAN_SKILL_REPO:-git@github.com:nawta/Kaggle_LeakScan_SKILL.git}"
)
NSTACK_REPO="${NSTACK_REPO:-https://github.com/nawta/nstack.git}"
NSTACK_DIR="${NSTACK_DIR:-$HOME/src/nstack}"

mark() {
  if [[ -e "$1" ]]; then echo "あり  "; else echo "なし  "; fi
}

# アドレスの認証情報（https://user:token@host の user:token@）を消す。git@github.com:owner/repo.git はそのまま残る
hide_userinfo() {
  LC_ALL=C sed 's#://[^/[:space:]]*@#://#g'
}

# git のエラーにもアドレスが出るので、出力ごと通す（終了コードは pipefail で git のものが返る）
run_git() {
  git "$@" 2>&1 | hide_userinfo
}

# clone または更新する。失敗したら、理由を PROBLEM に入れて 1 を返す
clone_or_pull() {
  local repo="$1" dest="$2"
  PROBLEM=""
  if [[ -d "$dest/.git" ]]; then
    echo "更新: $dest"
    run_git -C "$dest" pull --ff-only || PROBLEM="git pull に失敗しました"
  elif [[ -e "$dest" ]]; then
    echo "スキップ: $dest は既にあり、git リポジトリではありません（上書きしません）"
  else
    echo "clone: $(printf '%s' "$repo" | hide_userinfo) -> $dest"
    { mkdir -p "$(dirname "$dest")" && run_git clone "$repo" "$dest"; } || PROBLEM="git clone に失敗しました"
  fi
  if [[ -z "$PROBLEM" && ! -f "$dest/SKILL.md" ]]; then PROBLEM="$dest に SKILL.md がありません"; fi
  [[ -z "$PROBLEM" ]]
}

# 外部スキルの有無と版を1行で表示する
skill_line() {
  local name="$1" dest="$SKILLS_DIR/$1" version="版は不明"
  if [[ ! -f "$dest/SKILL.md" ]]; then
    echo "なし  $name"
    return
  fi
  # .git が無いフォルダで git を呼ぶと、親フォルダのリポジトリの版が返ってしまう
  if [[ -d "$dest/.git" ]]; then version="$(git -C "$dest" rev-parse --short HEAD 2>/dev/null)" || version="版は不明"; fi
  echo "あり  $name ($version)"
}

cmd_status() {
  echo "== このリポジトリのスキル（.claude/skills/）"
  local d
  for d in "$ROOT"/.claude/skills/*/; do
    [[ -f "$d/SKILL.md" ]] && echo "  $(basename "$d")"
  done
  echo "== 外部スキル（${SKILLS_DIR}）"
  local entry
  for entry in "${EXTERNAL_SKILLS[@]}"; do
    echo "  $(skill_line "${entry%%=*}")"
  done
  if [[ -e "$SKILLS_DIR/review4" ]]; then
    echo "  注意: $SKILLS_DIR/review4 があります。同名スキルは personal 側が優先されるので、"
    echo "        このリポジトリの review4 を使うなら personal 側を消すか別名にしてください"
  fi
  echo "== nstack"
  echo "  $(mark "$NSTACK_DIR/bin/nstack")$NSTACK_DIR"
  echo "  $(mark "$ROOT/.claude/skills/nstack/SKILL.md")このプロジェクトへの /nstack スキル"
  echo "  $(mark "$ROOT/.nstack/config.toml").nstack/config.toml"
  echo "== コマンド"
  local c
  for c in uv kaggle claude codex cr gh; do
    if command -v "$c" >/dev/null 2>&1; then echo "  あり  $c"; else echo "  なし  $c"; fi
  done
  echo "== Kaggle の認証"
  if [[ -n "${KAGGLE_API_TOKEN:-}" ]]; then echo "  あり  環境変数 KAGGLE_API_TOKEN"; fi
  echo "  $(mark "$HOME/.kaggle/access_token")~/.kaggle/access_token"
  echo "  $(mark "$HOME/.kaggle/kaggle.json")~/.kaggle/kaggle.json（Writeup スキルはこちらを使う。ほかの 3 つは無くても動く）"
}

cmd_kaggle_skills() {
  local entry name report="" usable="" failed=0
  for entry in "${EXTERNAL_SKILLS[@]}"; do
    name="${entry%%=*}"
    clone_or_pull "${entry#*=}" "$SKILLS_DIR/$name" || failed=1
    report+="  $(skill_line "$name")${PROBLEM:+: $PROBLEM}"$'\n'
    if [[ -f "$SKILLS_DIR/$name/SKILL.md" ]]; then usable+=" /$name"; fi
  done
  echo
  echo "スキルのスクリプトは python3 で直接動きます。必要なパッケージは各スキルの scripts/requirements.txt にあります（requests、pyyaml、python-dotenv、urllib3 2.3 以上）"
  echo "モデル一覧と公開モデルの調査は Python 3.11 以上、Discussion 同期は 3.10 以上が要ります（python3 --version で確認）。"
  echo "Writeup 取得は ~/.kaggle/kaggle.json を読みます。Discussion 同期は認証があれば使い、無くても動きます。"
  echo "モデル一覧と公開モデルの調査は認証を使いません。"
  echo
  echo "== 結果（${SKILLS_DIR}。括弧の中は入っている版のコミット）"
  printf '%s' "$report"
  if [[ -n "$usable" ]]; then echo "Claude Code を再起動すると${usable} が使えます"; fi
  if [[ "$failed" == "1" ]]; then
    echo "導入または更新できなかったスキルがあります。上の理由を直してから、もう一度実行してください" >&2
    return 1
  fi
}

cmd_nstack() {
  local dry_run=0 arg
  for arg in "$@"; do
    if [[ "$arg" == "--dry-run" ]]; then dry_run=1; fi
  done
  if [[ ! -x "$NSTACK_DIR/bin/nstack" ]]; then
    echo "clone: $(printf '%s' "$NSTACK_REPO" | hide_userinfo) -> $NSTACK_DIR"
    if [[ "$dry_run" == "1" ]]; then
      # --dry-run では何も変更しない。clone していないと install.sh の dry-run も実行できないので、ここで終わる
      echo "dry-run: clone していません。--dry-run を外すと、clone してからこのプロジェクトにスキルを入れます"
      return 0
    fi
    mkdir -p "$(dirname "$NSTACK_DIR")"
    run_git clone "$NSTACK_REPO" "$NSTACK_DIR"
  fi
  # /nstack と RStack スキルを、このプロジェクトの .claude/skills/ と .agents/skills/ に入れる
  # （生成物は絶対パスを含むので .gitignore 済み）
  "$NSTACK_DIR/install.sh" --host both --scope project --project-dir "$ROOT" "$@"
  echo
  echo "確認: $NSTACK_DIR/bin/nstack doctor"
  echo "設定: $ROOT/.nstack/config.toml（profile は research、自動 push / merge / deploy は無効）"
}

cmd_mcp() {
  cat <<'EOF'
このリポジトリの .mcp.json には、認証が要らない codex と deepwiki だけを入れてあります。
kaggle / paper-search / github は認証や個人のパスに依存するので、user スコープに登録して使います。
登録内容（エンドポイントと起動コマンド）は logs/Log_2026-04-18.md の表にあります。

  claude mcp list     # 登録済みのサーバーと接続状態を確認

同じ名前のサーバーが .mcp.json（project）と user スコープの両方にあると、project 側の定義が使われます。
EOF
}

cmd_pstack() {
  cat <<'EOF'
pstack（cursor/plugins のエンジニアリング手順集）は Claude Code のプラグインとして入れます:

  /plugin marketplace add cursor/plugins
  /plugin install pstack@cursor-plugins

入れると /pstack:<スキル名> で呼べます。このテンプレートの kaggle-autoloop / kaggle-score-check は、
pstack の hillclimb・benchmark-checklist の考え方を Kaggle 用に書き直したもので、pstack が無くても動きます。
EOF
}

case "${1:-}" in
  status) cmd_status ;;
  kaggle-skills) cmd_kaggle_skills ;;
  nstack)
    shift
    cmd_nstack "$@"
    ;;
  mcp) cmd_mcp ;;
  pstack) cmd_pstack ;;
  *)
    sed -n '2,17p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'
    exit 2
    ;;
esac
