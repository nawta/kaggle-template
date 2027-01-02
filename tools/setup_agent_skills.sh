#!/usr/bin/env bash
# エージェント用の外部スキルと MCP を用意する（このリポジトリには同梱していないもの）。
#
# 設計ドキュメント: docs/agentic_kaggle.md（「外部スキルとの関係」）
# 関連: .claude/skills/kaggle-research/SKILL.md, .claude/skills/kaggle-autoloop/SKILL.md, .nstack/config.toml
#
# 使い方（リポジトリのルートで）:
#   tools/setup_agent_skills.sh status          何が入っているかを表示する（何も変更しない）
#   tools/setup_agent_skills.sh kaggle-skills   Discussion 同期 / Writeup 取得 / モデル一覧 / 公開モデルの調査スキルを clone または更新する
#   tools/setup_agent_skills.sh kaggle-env [--python PATH]
#                                               スキル用の仮想環境を作り、必要なライブラリを PyPI から入れる（python3 が古い端末向け）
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

# アドレスの認証情報（https://user:token@host の user:token@）と、? や # から後ろを消す。
# パスワードに / や ? が入っていても漏らさないよう、最後の @ までを消す。git@github.com:owner/repo.git はそのまま残る。
# @ と、? か # の両方があるアドレスは、どこまでが認証情報かを決められない（パスワードの中の ? か、クエリの中の @ か）。
# どちらに読んでも漏れないよう、スキームだけを残して丸ごと伏せる
hide_userinfo() {
  LC_ALL=C sed -E \
    -e 's,([A-Za-z][A-Za-z0-9+.-]*)://[^[:space:]]*@[^[:space:]]*[?#][^[:space:]]*,\1://***,g' \
    -e 's,([A-Za-z][A-Za-z0-9+.-]*)://[^[:space:]]*[?#][^[:space:]]*@[^[:space:]]*,\1://***,g' \
    -e 's,://[^[:space:]]*@,://,g' \
    -e 's,(://[^[:space:]?#]*)[?#][^[:space:]]*,\1,g'
}

# 認証情報を含むアドレスは、画面では隠しても clone の中に残る（ssh://git@host の git は秘密ではない）
warn_stored_credentials() {
  if [[ "$1" != ssh://* && "$(printf '%s' "$1" | hide_userinfo)" != "$1" ]]; then
    echo "注意: 認証情報や ? 以降を含むアドレスは、clone の git の設定にそのまま保存されます。SSH か credential helper を使うほうが安全です"
  fi
}

announce_clone() {
  echo "clone: $(printf '%s' "$1" | hide_userinfo) -> $2"
  warn_stored_credentials "$1"
}

# git のエラーにもアドレスが出るので、出力ごと通す（終了コードは pipefail で git のものが返る）
run_git() {
  git "$@" 2>&1 | hide_userinfo
}

# フォルダ自身が git リポジトリのルートか（.git がファイルの worktree や submodule も含む）。
# 親フォルダのリポジトリの中にあるだけのフォルダは含めない
is_repo() {
  [[ "$(git -C "$1" rev-parse --show-toplevel 2>/dev/null)" -ef "$1" ]]
}

# この実行が作った、clone が終わっていないフォルダ。残すと、次の実行が導入済みとみなしてしまう
UNFINISHED=""
discard_unfinished() {
  if [[ -n "$UNFINISHED" ]]; then rm -rf -- "$UNFINISHED"; fi
  UNFINISHED=""
}
trap discard_unfinished EXIT  # Ctrl-C で止められたときも消す

# clone または更新する。失敗したら、理由を PROBLEM に入れて 1 を返す
clone_or_pull() {
  local repo="$1" dest="$2" origin
  PROBLEM=""
  if is_repo "$dest"; then
    echo "更新: $dest"
    origin="$(git -C "$dest" config --get remote.origin.url)" || origin=""
    if [[ "$origin" != "$repo" ]]; then
      echo "注意: 導入済みの clone 元（origin）は $(printf '%s' "${origin:-なし}" | hide_userinfo) で、指定の $(printf '%s' "$repo" | hide_userinfo) とは違います。origin のまま更新します（認証情報だけの違いは、ここには表示されません）"
    fi
    warn_stored_credentials "$origin"
    run_git -C "$dest" pull --ff-only || PROBLEM="git pull に失敗しました"
  elif [[ -L "$dest" && ! -e "$dest" ]]; then
    PROBLEM="$dest はリンク先のないシンボリックリンクです（上書きしません）"
  elif [[ -e "$dest" ]]; then
    echo "スキップ: $dest は既にあり、git リポジトリではありません（上書きしません）"
    if [[ -e "$dest/.git" ]]; then PROBLEM="$dest/.git を git が読めないので、更新できません"; fi
  else
    announce_clone "$repo" "$dest"
    # mkdir が成功したときだけ、消してよい「この実行が作ったフォルダ」とみなす
    { mkdir -p "$(dirname "$dest")" && mkdir "$dest" && UNFINISHED="$dest" &&
      run_git clone "$repo" "$dest" && UNFINISHED=""; } || PROBLEM="git clone に失敗しました"
    discard_unfinished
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
  # リポジトリでないフォルダで git を呼ぶと、親フォルダのリポジトリの版が返ってしまう
  if is_repo "$dest"; then version="$(git -C "$dest" rev-parse --short HEAD 2>/dev/null)" || version="版は不明"; fi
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
  echo "  $(mark "$HOME/.kaggle/kaggle.json")~/.kaggle/kaggle.json（Writeup スキルと、古い版の Discussion 同期はこちらを使う。モデル一覧、公開モデルの調査、改良版の Discussion 同期は無くても動く）"
}

# スキルのスクリプトを動かす python3 に足りないものがあれば、注意を表示する
check_python() {
  local missing
  missing="$(python3 -c '
import sys
missing = [] if sys.version_info >= (3, 11) else ["Python 3.11+ (now %d.%d)" % sys.version_info[:2]]
for name in ("requests", "yaml"):
    try:
        __import__(name)
    except Exception:
        missing.append(name)
print(", ".join(missing))
' 2>/dev/null)" || missing="python3 (does not start)"
  if [[ -n "$missing" ]]; then
    echo "注意: スキルのコマンドは python3 を使いますが、この環境には足りないものがあります: ${missing}。入れるまで動かないスキルがあります"
  fi
}

# 起動部（scripts/skill_env.py）を持つ版のスキルか。起動部は、python3 が古くても、使える Python を自分で探す
has_launcher() {
  [[ -f "$SKILLS_DIR/$1/scripts/skill_env.py" ]]
}

# 導入済みのスキルを動かす Python があるかを確かめて、足りなければ注意を表示する（何も入れない）
check_python_for_skills() {
  local entry name unready="" without_launcher=0
  for entry in "${EXTERNAL_SKILLS[@]}"; do
    name="${entry%%=*}"
    [[ -f "$SKILLS_DIR/$name/SKILL.md" ]] || continue
    if has_launcher "$name"; then
      python3 "$SKILLS_DIR/$name/scripts/skill_env.py" status >/dev/null 2>&1 || unready+=" $name"
    else
      without_launcher=1
    fi
  done
  if [[ -n "$unready" ]]; then
    echo "注意: 使える Python が見つからないスキルがあります:${unready}。tools/setup_agent_skills.sh kaggle-env で、スキル用の仮想環境を作れます（requests などを PyPI から入れます）"
  fi
  # 起動部の無い版は python3 をそのまま使うので、python3 自体に足りないものを知らせる
  if [[ "$without_launcher" == "1" ]]; then check_python; fi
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
  echo "スキルのスクリプトは python3 <スクリプト> で動かします。必要なパッケージは各スキルの scripts/requirements.txt にあります（requests、pyyaml、python-dotenv、urllib3 2.3 以上）"
  echo "モデル一覧と公開モデルの調査は Python 3.11 以上、Discussion 同期は 3.10 以上が要ります。"
  echo "起動部（scripts/skill_env.py）のある版は、python3 が古くても、スキル用の仮想環境か PATH の新しい Python を自分で探します。"
  echo "Writeup 取得は ~/.kaggle/kaggle.json を読みます。Discussion 同期は、--all を持つ改良版なら認証が無くても動きます（古い版は ~/.kaggle/kaggle.json が要ります）。"
  echo "モデル一覧と公開モデルの調査は認証を使いません。"
  echo
  echo "== 結果（${SKILLS_DIR}。括弧の中は入っている版のコミット）"
  printf '%s' "$report"
  if [[ -n "$usable" ]]; then echo "Claude Code を再起動すると${usable} が使えます"; fi
  check_python_for_skills
  if [[ "$failed" == "1" ]]; then
    echo "導入または更新できなかったスキルがあります。上の理由を直してから、もう一度実行してください" >&2
    return 1
  fi
}

# 起動部を持つ導入済みのスキルごとに、スキル用の仮想環境を用意する。ライブラリを PyPI から入れるので、
# kaggle-skills とは別のコマンドにしてある。環境の場所と中身は、各スキルの scripts/skill_env.py が決める
cmd_kaggle_env() {
  local base=()
  if [[ $# -gt 0 ]]; then
    if [[ "$1" != "--python" ]]; then
      echo "kaggle-env: 知らない引数です: $1（使えるのは --python PATH だけ）" >&2
      return 2
    fi
    if [[ $# -lt 2 || -z "$2" ]]; then
      echo "kaggle-env: --python には、環境の元にする Python のパスが要ります" >&2
      return 2
    fi
    if [[ $# -gt 2 ]]; then
      echo "kaggle-env: 知らない引数です: $3（使えるのは --python PATH だけ）" >&2
      return 2
    fi
    base=(--python "$2")
  fi
  local entry name dest installed=0 with_launcher=0
  for entry in "${EXTERNAL_SKILLS[@]}"; do
    name="${entry%%=*}"
    [[ -f "$SKILLS_DIR/$name/SKILL.md" ]] || continue
    installed=1
    if has_launcher "$name"; then with_launcher=1; fi
  done
  if [[ "$installed" == "0" ]]; then
    echo "外部スキルが入っていません。先に tools/setup_agent_skills.sh kaggle-skills を実行してください" >&2
    return 1
  fi
  if [[ "$with_launcher" == "0" ]]; then
    echo "入っているスキルは、どれも起動部（scripts/skill_env.py）の無い版です。tools/setup_agent_skills.sh kaggle-skills で更新してください" >&2
    return 1
  fi
  local report="" failed=0 code
  for entry in "${EXTERNAL_SKILLS[@]}"; do
    name="${entry%%=*}"
    dest="$SKILLS_DIR/$name"
    if [[ ! -f "$dest/SKILL.md" ]]; then
      report+="  なし    $name"$'\n'
      continue
    fi
    if ! has_launcher "$name"; then
      report+="  対象外  ${name}（起動部 scripts/skill_env.py の無い版。python3 に必要なものを直接入れてください）"$'\n'
      continue
    fi
    echo "== $name"
    code=0
    # bash 3.2 は、空の配列をそのまま展開すると set -u で止まる
    python3 "$dest/scripts/skill_env.py" setup ${base[@]+"${base[@]}"} || code=$?
    if [[ "$code" == "0" ]]; then
      report+="  できた  $name"$'\n'
    else
      report+="  失敗    ${name}（終了コード ${code}）"$'\n'
      failed=1
    fi
  done
  echo
  echo "== 結果（スキル用の仮想環境。場所は上の各スキルの出力にあります）"
  printf '%s' "$report"
  if [[ "$failed" == "1" ]]; then
    echo "環境を用意できなかったスキルがあります。上の出力を読んで直してから、もう一度実行してください" >&2
    return 1
  fi
}

cmd_nstack() {
  local dry_run=0 arg
  for arg in "$@"; do
    if [[ "$arg" == "--dry-run" ]]; then dry_run=1; fi
  done
  if [[ ! -x "$NSTACK_DIR/bin/nstack" ]]; then
    announce_clone "$NSTACK_REPO" "$NSTACK_DIR"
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
  kaggle-env)
    shift
    cmd_kaggle_env "$@"
    ;;
  nstack)
    shift
    cmd_nstack "$@"
    ;;
  mcp) cmd_mcp ;;
  pstack) cmd_pstack ;;
  *)
    sed -n '2,19p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'
    exit 2
    ;;
esac
