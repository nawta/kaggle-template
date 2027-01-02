#!/usr/bin/env bash
# エージェント用の外部スキルと MCP を用意する（このリポジトリには同梱していないもの）。
#
# 設計ドキュメント: docs/agentic_kaggle.md（「外部スキルとの関係」）
# 関連: .claude/skills/kaggle-research/SKILL.md, .claude/skills/kaggle-autoloop/SKILL.md, .nstack/config.toml
#
# 使い方（リポジトリのルートで）:
#   tools/setup_agent_skills.sh status          何が入っているかを表示する（何も変更しない）
#   tools/setup_agent_skills.sh kaggle-skills   Discussion 同期 / Writeup 取得 / モデル一覧 / 公開モデルの調査スキルを clone または更新する
#   tools/setup_agent_skills.sh kaggle-env [--check | --python PATH]
#                                               スキル用の仮想環境を作り、必要なライブラリを PyPI から入れる（python3 が古い端末向け）。
#                                               --check は、各スキルが Python を見つけられるかを確かめるだけで、何も入れない
#   tools/setup_agent_skills.sh nstack [--dry-run]
#                                               nstack を clone し、このプロジェクトに /nstack と RStack スキルを入れる
#   tools/setup_agent_skills.sh mcp             user スコープの MCP サーバーの登録コマンドを表示する
#   tools/setup_agent_skills.sh pstack          pstack プラグインの入れ方を表示する
#
# 別リポジトリで管理しているスキルのコードは、このテンプレートにコピーしない。clone 先は ~/.claude/skills/（Git 管理外）。
# 環境変数で上書きできる: KAGGLE_DISCUSSION_SKILL_REPO, KAGGLE_WRITEUP_SKILL_REPO, KAGGLE_MODEL_SKILL_REPO,
# KAGGLE_LEAKSCAN_SKILL_REPO, NSTACK_REPO, NSTACK_DIR, CLAUDE_SKILLS_DIR
# スキル用の仮想環境の場所は、各スキルの起動部が KAGGLE_SKILLS_VENV から読む（既定は ~/.local/share/kaggle-skills/venv）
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

# 起動部の無い版のスキルが python3 に求めるもの: <スキル名>=<Python 3 の最小の minor（文書に無ければ 0）>:<モジュール,...>
PLAIN_PYTHON_NEEDS=(
  "kaggle-discussion-sync=10:requests,yaml,dotenv"
  "kaggle-writeup-fetch=0:requests,yaml,dotenv"
  "kaggle-model-sync=11:requests"
  "kaggle-model-leak-scan=11:requests"
)

# python3 が起動するか。スキルのコマンドも、スキルの起動部も、python3 で始まる
python3_starts() {
  python3 -c '' >/dev/null 2>&1
}

# python3 が起動しない理由（エラーの 1 行目。何も出なければ「理由は不明」）
python3_error() {
  local error
  error="$(python3 -c '' 2>&1 >/dev/null | head -n 1)" || true
  echo "${error:-理由は不明}"
}

# 起動部の無い版のスキル（引数）が python3 に求めるもののうち、足りないものを「, 」区切りで出す（無ければ何も出さない）。
# スキルのコードは実行しない。確かめるのは、Python の版と PLAIN_PYTHON_NEEDS のモジュールだけ
python3_lacks() {
  local need
  for need in "${PLAIN_PYTHON_NEEDS[@]}"; do
    [[ "${need%%=*}" == "$1" ]] || continue
    need="${need#*=}"
    # スキルのスクリプトは自分のフォルダから import するので、いまのフォルダのファイルは読ませない（python3 -c は
    # いまのフォルダを検索先の先頭に足す）。フォルダは移らない。python3 がフォルダごとに決まる環境（相対パスの PATH、
    # フォルダごとに版を選ぶ仕組み）で、スキルを動かすときと同じ python3 を確かめるため
    (python3 -c '
import sys
sys.path[:] = [folder for folder in sys.path if folder != ""]
minimum = int(sys.argv[1])
missing = [] if sys.version_info >= (3, minimum) else ["Python 3.%d+ (now %d.%d)" % ((minimum,) + tuple(sys.version_info[:2]))]
for name in sys.argv[2].split(","):
    try:
        __import__(name)
    except Exception:
        missing.append(name)
print(", ".join(missing))
' "${need%%:*}" "${need#*:}" 2>/dev/null) || echo "確認のコードが失敗した"
  done
}

# 起動部の無い版のスキル（引数）のうち、python3 に足りないものがあるスキルを、足りないものと一緒に知らせる
check_python() {
  local name missing lines=""
  for name in "$@"; do
    missing="$(python3_lacks "$name")"
    if [[ -n "$missing" ]]; then lines+=" ${name}（${missing}）"; fi
  done
  if [[ -n "$lines" ]]; then
    echo "注意: 起動部の無い版のスキルは python3 をそのまま使います。次のスキルは、括弧の中のものが足りないので、入れるまで動きません:${lines}"
  fi
}

# 起動部（scripts/skill_env.py）を持つ版のスキルか。起動部は、python3 が古くても、使える Python を自分で探す
has_launcher() {
  [[ -f "$SKILLS_DIR/$1/scripts/skill_env.py" ]]
}

# 導入済みのスキルを動かす Python について、分かることを表示する。スキルのコードは実行しない
# （取得したばかりのコードを動かすのは、利用者が kaggle-env を頼んだときだけにする）
check_python_for_skills() {
  local entry name with="" without=()
  for entry in "${EXTERNAL_SKILLS[@]}"; do
    name="${entry%%=*}"
    [[ -f "$SKILLS_DIR/$name/SKILL.md" ]] || continue
    if has_launcher "$name"; then with+=" $name"; else without+=("$name"); fi
  done
  if [[ -z "$with" && ${#without[@]} -eq 0 ]]; then return 0; fi
  if ! python3_starts; then
    echo "注意: python3 が起動しません（$(python3_error)）。スキルのコマンドは python3 <スクリプト> で始まるので、python3 が起動するようになるまで、どのスキルも動きません"
    return 0
  fi
  if [[ -n "$with" ]]; then
    echo "起動部のある版（${with# }）が Python を見つけられるかは、tools/setup_agent_skills.sh kaggle-env --check で確かめられます（各スキルの scripts/skill_env.py を実行します）"
  fi
  if [[ ${#without[@]} -gt 0 ]]; then check_python "${without[@]}"; fi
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

# 起動部のある導入済みのスキルを、「<必要な Python 3 の minor> <スキル名>」の行で出す。環境を作るとき（setup）は、
# minor の大きい順に並べる（同じ minor は一覧の順）。minor は起動部の設定 scripts/skill_env.json から読み、
# 読めなければ 0 とする。スキルのコードは実行しない
launcher_queue() {
  local entry name
  for entry in "${EXTERNAL_SKILLS[@]}"; do
    name="${entry%%=*}"
    if [[ -f "$SKILLS_DIR/$name/SKILL.md" ]] && has_launcher "$name"; then
      echo "$(python3 -c '
import json, sys
try:
    print(int(json.load(open(sys.argv[1], encoding="utf-8"))["python"][1]))
except Exception:
    print(0)
' "$SKILLS_DIR/$name/scripts/skill_env.json" 2>/dev/null || echo 0) $name"
    fi
  done | if [[ "$1" == "setup" ]]; then sort -s -rn -k1,1; else cat; fi
}

# 導入済みのスキルの clone 元と版（どのコードを実行するのかを、実行の前に見せる）。
# 実行するのはフォルダにあるファイルなので、コミットと違うところがあれば、そのことも言う
skill_source() {
  local dest="$SKILLS_DIR/$1" origin="" version=""
  if is_repo "$dest"; then
    origin="$(git -C "$dest" config --get remote.origin.url 2>/dev/null | hide_userinfo)" || origin=""
    version="$(git -C "$dest" rev-parse --short HEAD 2>/dev/null)" || version=""
    if [[ -n "$version" && -n "$(git -C "$dest" status --porcelain 2>/dev/null)" ]]; then
      version+="（未コミットの変更か、追跡していないファイルがあります）"
    fi
  fi
  echo "clone 元: ${origin:-不明}、版: ${version:-不明}"
}

# 起動部（scripts/skill_env.py）を持つ導入済みのスキルごとに、スキル用の仮想環境を用意する。--check では、
# 使える Python があるかを確かめるだけにする。どちらもスキルのコードを実行し、環境の用意はライブラリを
# PyPI から入れるので、kaggle-skills とは別のコマンドにしてある。環境の場所と中身は、各スキルの起動部が決める。
# 起動部の終了コード: status は、使える Python があれば 0、無ければ 3。setup は、環境ができれば 0、できなければ 3
cmd_kaggle_env() {
  local action="setup" base=() resolved
  if [[ "${1:-}" == "--check" ]]; then
    action="status"
    if [[ $# -gt 1 ]]; then
      echo "kaggle-env: --check は、ほかの引数と一緒には使えません: $2" >&2
      return 2
    fi
  elif [[ $# -gt 0 ]]; then
    if [[ "$1" != "--python" ]]; then
      echo "kaggle-env: 知らない引数です: $1（使えるのは --check か --python PATH）" >&2
      return 2
    fi
    if [[ $# -lt 2 || -z "$2" ]]; then
      echo "kaggle-env: --python には、環境の元にする Python のパスが要ります" >&2
      return 2
    fi
    if [[ $# -gt 2 && "$3" == "--check" ]]; then
      echo "kaggle-env: --check は、ほかの引数と一緒には使えません: $1" >&2
      return 2
    fi
    if [[ $# -gt 2 ]]; then
      echo "kaggle-env: 知らない引数です: $3（使えるのは --check か --python PATH）" >&2
      return 2
    fi
    # command -v は、シェルの組み込みや関数にも成功する。PATH のファイルに解決して、Python 3 として起動するかを見る。
    # 版が足りるかは、スキルごとに違うので、各スキルの起動部が確かめる
    resolved="$(type -P -- "$2")" || resolved=""
    # 終了コードだけでは、何も実行せずに 0 で終わるプログラムを見分けられないので、答えを読む
    if [[ -z "$resolved" || ! -x "$resolved" ]] ||
      [[ "$("$resolved" -c 'import sys; print("python", sys.version_info[0])' 2>/dev/null)" != "python 3" ]]; then
      echo "kaggle-env: --python に渡されたものは、起動する Python 3 ではありません: $2" >&2
      return 2
    fi
    base=(--python "$resolved")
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
  if [[ "$with_launcher" == "0" && "$action" == "setup" ]]; then
    echo "入っているスキルは、どれも起動部（scripts/skill_env.py）の無い版です。tools/setup_agent_skills.sh kaggle-skills で更新してください" >&2
    return 1
  fi
  if ! python3_starts; then
    echo "kaggle-env: python3 が起動しません（$(python3_error)）。スキルの起動部もコマンドも python3 で始まるので、先に python3 が起動するようにしてください（--python は、環境の元にする Python を選ぶだけです）" >&2
    return 1
  fi
  local report="" failed=0 code missing minimum blocked_minimum=0 blocked_by=""
  # 入っていないスキルと、起動部の無い版を、先に結果に入れる
  for entry in "${EXTERNAL_SKILLS[@]}"; do
    name="${entry%%=*}"
    dest="$SKILLS_DIR/$name"
    if [[ ! -f "$dest/SKILL.md" ]]; then
      report+="  なし    $name"$'\n'
      continue
    fi
    if has_launcher "$name"; then continue; fi
    missing=""
    if [[ "$action" == "status" ]]; then missing="$(python3_lacks "$name")"; fi
    if [[ -n "$missing" ]]; then
      report+="  まだ    ${name}（起動部 scripts/skill_env.py の無い版。python3 に足りないもの: ${missing}）"$'\n'
      failed=1
    elif [[ "$action" == "status" ]]; then
      report+="  対象外  ${name}（起動部 scripts/skill_env.py の無い版。python3 の版と requests などの不足は見つからないが、ほかは確かめていない）"$'\n'
    else
      report+="  対象外  ${name}（起動部 scripts/skill_env.py の無い版。まず tools/setup_agent_skills.sh kaggle-skills で更新し、それでも無ければ、python3 に必要なものを直接入れてください）"$'\n'
    fi
  done
  # 起動部のある版。環境は共用なので、作るときは、必要な Python の版が高いスキルから始める。
  # そのスキルが失敗したら、それより低い版で足りるスキルには作らせない（古い Python の環境ができて、失敗したスキルが使えなくなる）
  while read -r minimum name <&3; do
    [[ -n "$name" ]] || continue
    dest="$SKILLS_DIR/$name"
    if [[ "$action" == "setup" && "$minimum" -lt "$blocked_minimum" ]]; then
      report+="  飛ばした ${name}（${blocked_by} の準備が失敗したので、実行していません。${blocked_by} は Python 3.${blocked_minimum} 以上が要り、ここで環境を作ると、それより古い Python の環境になることがあります。上の ${blocked_by} の出力を直してから、もう一度実行してください）"$'\n'
      failed=1
      continue
    fi
    echo "== ${name}（$(skill_source "$name")）"
    code=0
    # bash 3.2 は、空の配列をそのまま展開すると set -u で止まる
    python3 "$dest/scripts/skill_env.py" "$action" ${base[@]+"${base[@]}"} </dev/null || code=$?
    if [[ "$code" != "0" ]]; then
      failed=1
      if [[ "$action" == "setup" && "$minimum" -gt "$blocked_minimum" ]]; then
        blocked_minimum="$minimum"
        blocked_by="$name"
      fi
    fi
    case "$action:$code" in
      setup:0) report+="  できた  $name"$'\n' ;;
      setup:*) report+="  失敗    ${name}（終了コード ${code}）"$'\n' ;;
      status:0) report+="  使える  $name"$'\n' ;;
      status:3) report+="  まだ    ${name}（使える Python がありません。試した Python と理由は、上のこのスキルの出力にあります。環境がまだ無いときは tools/setup_agent_skills.sh kaggle-env で作れます）"$'\n' ;;
      status:*) report+="  不明    ${name}（scripts/skill_env.py status が終了コード ${code} で終わりました。上の出力を読んでください）"$'\n' ;;
    esac
  done 3<<<"$(launcher_queue "$action")"
  echo
  if [[ "$action" == "status" ]]; then
    echo "== 結果（各スキルを動かす Python。何も入れていません）"
  else
    echo "== 結果（スキル用の仮想環境。場所は上の各スキルの出力にあります）"
  fi
  printf '%s' "$report"
  if [[ "$failed" == "1" ]]; then
    if [[ "$action" == "status" ]]; then
      echo "まだ動かせないスキルがあります" >&2
    else
      echo "環境を用意できなかったスキルがあります。上の出力を読んで直してから、もう一度実行してください" >&2
    fi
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
    # 先頭のコメント（2 行目から、コメントでない最初の行の前まで）が使い方
    awk 'NR > 1 { if (!/^#/) exit; sub(/^# ?/, ""); print }' "${BASH_SOURCE[0]}"
    exit 2
    ;;
esac
