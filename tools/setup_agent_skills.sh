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
DISCUSSION_REPO="${KAGGLE_DISCUSSION_SKILL_REPO:-git@github.com:nawta/Kaggle_Discussion_MCP.git}"
WRITEUP_REPO="${KAGGLE_WRITEUP_SKILL_REPO:-git@github.com:nawta/Kaggle_WriteUp_SKILL.git}"
MODEL_REPO="${KAGGLE_MODEL_SKILL_REPO:-git@github.com:nawta/Kaggle_Models_SKILL.git}"
LEAKSCAN_REPO="${KAGGLE_LEAKSCAN_SKILL_REPO:-git@github.com:nawta/Kaggle_LeakScan_SKILL.git}"
NSTACK_REPO="${NSTACK_REPO:-https://github.com/nawta/nstack.git}"
NSTACK_DIR="${NSTACK_DIR:-$HOME/src/nstack}"

mark() {
  if [[ -e "$1" ]]; then echo "あり  "; else echo "なし  "; fi
}

clone_or_pull() {
  local repo="$1" dest="$2"
  if [[ -d "$dest/.git" ]]; then
    echo "更新: $dest"
    git -C "$dest" pull --ff-only
  elif [[ -e "$dest" ]]; then
    echo "スキップ: $dest は既にあり、git リポジトリではありません（上書きしません）"
  else
    echo "clone: $repo -> $dest"
    mkdir -p "$(dirname "$dest")"
    git clone "$repo" "$dest"
  fi
}

cmd_status() {
  echo "== このリポジトリのスキル（.claude/skills/）"
  local d
  for d in "$ROOT"/.claude/skills/*/; do
    [[ -f "$d/SKILL.md" ]] && echo "  $(basename "$d")"
  done
  echo "== 外部スキル（${SKILLS_DIR}）"
  echo "  $(mark "$SKILLS_DIR/kaggle-discussion-sync/SKILL.md")kaggle-discussion-sync"
  echo "  $(mark "$SKILLS_DIR/kaggle-writeup-fetch/SKILL.md")kaggle-writeup-fetch"
  echo "  $(mark "$SKILLS_DIR/kaggle-model-sync/SKILL.md")kaggle-model-sync"
  echo "  $(mark "$SKILLS_DIR/kaggle-model-leak-scan/SKILL.md")kaggle-model-leak-scan"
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
  clone_or_pull "$DISCUSSION_REPO" "$SKILLS_DIR/kaggle-discussion-sync"
  clone_or_pull "$WRITEUP_REPO" "$SKILLS_DIR/kaggle-writeup-fetch"
  clone_or_pull "$MODEL_REPO" "$SKILLS_DIR/kaggle-model-sync"
  clone_or_pull "$LEAKSCAN_REPO" "$SKILLS_DIR/kaggle-model-leak-scan"
  echo
  echo "4つのスキルのスクリプトは python3 で直接動きます。必要なパッケージ: requests pyyaml python-dotenv"
  echo "モデル一覧と公開モデルの調査は Python 3.11 以上、Discussion 同期は 3.10 以上が要ります（python3 --version で確認）。"
  echo "Writeup 取得は ~/.kaggle/kaggle.json を読みます。Discussion 同期は認証があれば使い、無くても動きます。"
  echo "モデル一覧と公開モデルの調査は認証を使いません。"
  echo "Claude Code を再起動すると /kaggle-discussion-sync /kaggle-writeup-fetch /kaggle-model-sync /kaggle-model-leak-scan が使えます"
}

cmd_nstack() {
  local dry_run=0 arg
  for arg in "$@"; do
    if [[ "$arg" == "--dry-run" ]]; then dry_run=1; fi
  done
  if [[ ! -x "$NSTACK_DIR/bin/nstack" ]]; then
    echo "clone: $NSTACK_REPO -> $NSTACK_DIR"
    if [[ "$dry_run" == "1" ]]; then
      # --dry-run では何も変更しない。clone していないと install.sh の dry-run も実行できないので、ここで終わる
      echo "dry-run: clone していません。--dry-run を外すと、clone してからこのプロジェクトにスキルを入れます"
      return 0
    fi
    mkdir -p "$(dirname "$NSTACK_DIR")"
    git clone "$NSTACK_REPO" "$NSTACK_DIR"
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
