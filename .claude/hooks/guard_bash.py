#!/usr/bin/env python3
"""PreToolUse フック（Bash と、Codex の MCP ツール）: 取り消せない操作の前に、人の確認を挟む。

設計ドキュメント: docs/agentic_kaggle.md（「ガードレール」）
関連: .claude/settings.json（登録）, .claude/hooks/protect_paths.py（ファイル編集側）,
      tools/submit.py, tools/push_kaggle.py, tools/upload_model.py, Makefile, tests/test_hooks.py

確認を求めるもの（ask）:
  - Kaggle への提出            1日の提出枠を使い、取り消せない
  - Kaggle へのアップロード     Dataset / ノートブック / モデルの作成・更新・削除
  - Kaggle の認証トークンの表示  会話とログに残る
  - 評価器の再凍結、fold の作り直し   過去の CV と比較できなくなる
  - input/ の生データを消す・書き換えるコマンド
  - 凍結中の評価器ファイルをシェルから書き換えるコマンド
  - ガードレール自体（.claude/hooks/、許可の設定、送信ツール）と提出台帳を、シェルから書き換える・消すコマンド
  - 自律ループを終えるコマンドと、その記録（output/autoloop.json）の書き換え   上限と送信の禁止が外れる
  - 人だけが使う環境変数（KAGGLE_ALLOW_EVALUATOR_EDIT）の設定、確認を外した別エージェントの起動
  - Hugging Face Hub への作成・アップロード・削除  リポジトリは既定で公開される

dry-run（tools.submit を --execute なしで実行、など）と、読むだけのコマンドは確認なしで通す。

判定のしかた:
  1. コマンド文字列を、単語・制御演算子（; && || | & 改行 括弧）・リダイレクトに分ける。
     引用符・コメント・行継続・ヒアドキュメントを解釈し、`$(…)` とバッククォートとプロセス置換の
     中身は別のコマンドとして取り出す
  2. 単純なコマンドごとに、先頭から単語を見て「何のコマンドか」を決める。sudo や uv run のような
     前置きは読み飛ばす。grep や echo のような読むだけのコマンドは、引数の中身を見ない
     （`grep -rn rm utils/` や `git commit -m "…kaggle competitions submit…"` で止めないため）。
     kaggle CLI は「読むだけ・手元に書くだけ」と分かっている動詞だけを通し、それ以外は確認する
  3. パスは、いまのディレクトリの候補すべてに対して解決する。`cd X` のあとは「X に移れた場合」と
     「移れなかった場合（元の場所）」の両方を候補にする（`cd X && …` の間だけは X だけを使う）。
     プロジェクトの場所がシンボリックリンクでも当たるよう、書かれたままのパスと実体のパスの両方で比べる。
     大文字小文字を区別しないファイルシステム（macOS の既定など）では、`Input/` を input/ と同じ場所とみなす
  4. find・xargs・`$(…)`・for・while read が扱うファイルは「どこから、どんな名前のものを拾うか」で
     判定する（`find . -name "*.pyc" -delete` は通し、`find . -name "*.csv" -delete` は確認する）
  5. 手順 1〜4 で読み切れないところは、粗い照合（scan）で送信のコマンドだけを探す。知らないコマンドに
     渡された文字列、深すぎる入れ子、閉じていない引用符、読めない入力、解析中のエラーや時間切れが対象

追えないもの（ここをすり抜けた変更は、`make verify` のハッシュ照合と提出台帳で検出する）:
  - ファイルに書かれたスクリプトの中身（`bash run.sh`、`python clean.py`）。同じコマンドの中で
    ヒアドキュメントから書き出して実行するスクリプトだけは中身を見る。渡した引数の中の送信のコマンドは探す
  - 値の分からない変数、関数の引数、ssh 先やコンテナの中のパス
  - claude に渡す指示の文章（起動した先でも、このフックが働く。フックを外す指定は確認する）
  - git の merge / pull / rebase / stash のように、履歴ごと作業ツリーを書き換える操作

標準ライブラリだけで動く（古い Python 3 でも動く書き方にしてある）。想定外のエラーで無関係な作業を
止めないよう、粗い照合で送信のコマンドが見つからなければ通す。
"""

from __future__ import annotations

import ast
import fnmatch
import json
import os
import re
import signal
import sys

LOCK_FILE = "competition/evaluator.lock.json"
MAX_DEPTH = 4  # 入れ子（bash -c、$(…)、find -exec など）を追う深さ
MAX_DIRS = 6  # いまのディレクトリの候補として覚えておく数
TIME_LIMIT = 8.0  # 解析にかける秒数。フックの時間切れ（.claude/settings.json の timeout）より短くする

HOOKS_DIR = ".claude/hooks"
ALLOW_ENV = "KAGGLE_ALLOW_EVALUATOR_EDIT"  # protect_paths.py が見る環境変数

MSG_SUBMIT = (
    "Kaggle への提出です。1日の提出枠を1つ使い、取り消せません。事前検査（make submit）の結果を確認しましたか。"
)
MSG_UPLOAD = "Kaggle へのアップロードです（Dataset / ノートブック）。送る内容と公開範囲を確認してください。"
MSG_KAGGLE_WRITE = "Kaggle 上のデータを作成・更新・削除するコマンドです。内容を確認してください。"
MSG_KAGGLE_UNKNOWN = (
    "読むだけと確認できない kaggle コマンドです。提出やアップロードではないか、内容を確認してください。"
)
MSG_TOKEN = "Kaggle の認証トークンを表示するコマンドです。トークンが会話とログに残ります。ログインの確認だけなら表示は要りません。"
MSG_PUSH = "Kaggle へのアップロードです（コードまたは推論ノートブック）。dry-run の表示内容を確認しましたか。"
MSG_MODEL = "学習済みモデルを Kaggle Dataset としてアップロードします。dry-run で送るファイルを確認しましたか。"
MSG_REFREEZE = (
    "評価器の再凍結です。世代が上がり、これまでの CV とは比較できなくなります。評価器を直した理由は妥当ですか。"
)
MSG_FOLDS = "共有 fold を作り直します。過去の実験の OOF と比較・アンサンブルできなくなります。"
MSG_INPUT = "input/ の生データを変更・削除する可能性があるコマンドです。生データは読み取り専用として扱います。"
MSG_CLEAN = "git clean -x は Git 管理外のファイル（input/ の生データ、output/ の成果物と fold 表）も消します。"
MSG_WORKTREE = (
    "凍結中の評価器を含む作業ツリーを、git が書き戻す可能性があるコマンドです。"
    "評価器は書き換えず、直す必要があるなら人に相談してください。"
)
MSG_GUARDRAIL = (
    "ガードレール（フックと許可の設定）自体を、シェルから変更しようとしています。意図した変更か確認してください。"
)
MSG_LEDGER = (
    "提出台帳（docs/submissions.csv）をシェルから書き換える・消す可能性があるコマンドです。"
    "今日の提出数はこの台帳から数えます。"
)
MSG_LOOP = (
    "自律ループを終える、またはその記録（output/autoloop.json）を変えるコマンドです。試行数・時間の上限と、"
    "ループ中の送信の禁止が外れるので、人が結果を確認してから終えます。"
)
MSG_ENFORCER = (
    "提出・アップロードの前の確認、自律ループの上限、評価器の凍結、コンペの設定の検査を実装しているファイルを、"
    "シェルから変更しようとしています。"
    "確認や上限が外れる変更になっていないか確認してください。"
)
MSG_COMPETITION = "コンペの不変情報（締切・提出回数・ルール）を、シェルから書き換えようとしています。"
MSG_OVERRIDE = (
    "評価器の編集を許可する環境変数（KAGGLE_ALLOW_EVALUATOR_EDIT）を設定するコマンドです。"
    "この変数は、人が Claude Code を起動するときに付けるものです。"
)
MSG_AGENT = (
    "確認やサンドボックスを外して、別のエージェントを起動するコマンドです。"
    "起動した先では、このガードも人の確認も働きません。"
)
MSG_HF = (
    "Hugging Face Hub への作成・アップロード・削除です。リポジトリは既定で公開され、取り消せません。"
    "送る内容と公開範囲を確認してください。"
)


# 凍結していなくても、シェルからの書き換えを確認する場所。protect_paths.py が編集の前に確認するものと同じ
# （utils/evaluator.py は、凍結すると評価器の一覧に入って守られるので、ここには書かない。utils/competition.py は、
# 提出と学習の前の検査が凍結の前から使うので書く）
GUARDED = {
    HOOKS_DIR: MSG_GUARDRAIL,
    ".claude/settings.json": MSG_GUARDRAIL,
    ".claude/settings.local.json": MSG_GUARDRAIL,
    "docs/submissions.csv": MSG_LEDGER,
    "tools/submit.py": MSG_ENFORCER,
    "tools/push_kaggle.py": MSG_ENFORCER,
    "tools/upload_model.py": MSG_ENFORCER,
    "tools/_kaggle.py": MSG_ENFORCER,
    "tools/evaluator_lock.py": MSG_ENFORCER,
    "tools/loop_guard.py": MSG_ENFORCER,
    "utils/competition.py": MSG_ENFORCER,
    "output/autoloop.json": MSG_LOOP,
    "Makefile": MSG_ENFORCER,
    "competition/competition.toml": MSG_COMPETITION,
}


def msg_kept(rel: str) -> str:
    return (
        f"凍結中の評価器（{rel}）をシェルから書き換える可能性があるコマンドです。"
        "評価器は書き換えず、直す必要があるなら人に相談してください。"
    )


# ---- kaggle CLI（2.2.6 の cli.py から）------------------------------------------------


def _reads(words: str, **groups) -> dict:
    """読むだけ、または手元のファイルに書くだけの動詞の表。値が None の動詞は、後ろに何が続いても通す。"""
    return dict(dict.fromkeys(words.split()), **groups)


_MODEL_VERSIONS = _reads("list files download init")
_MODEL_INSTANCES = _reads("get list files init", versions=_MODEL_VERSIONS, v=_MODEL_VERSIONS)
_BENCHMARK_TASKS = _reads("list status download log logs models")
# グループ → 通してよい動詞。ここに無い動詞は、版が上がって増えた書き込みかもしれないので確認する。
# "*" は「ほかの単語はすべて読むだけ」（`pages <コンペ名>` は `pages list <コンペ名>` の省略形）、False は書き込み
KAGGLE_READS = {
    "competitions": _reads(
        "list files download submissions submission leaderboard team-submissions submission-limits "
        "submission-download episodes replay logs hosts init topics topic-messages",
        pages={"*": None, "create": False, "update": False, "delete": False},
        settings=_reads("get"),
        solution=_reads("status"),
        data={},
    ),
    "datasets": _reads("list files download init metadata status topics"),  # metadata --update は別に見る
    "kernels": _reads("list files get init pull output status logs topics"),
    "models": _reads(
        "get list init topics",
        instances=_MODEL_INSTANCES,
        i=_MODEL_INSTANCES,
        variations=_MODEL_INSTANCES,
        v=_MODEL_INSTANCES,
    ),
    "files": {},
    "forums": _reads("list topics"),
    "benchmarks": _reads("auth init quota topics leaderboard", tasks=_BENCHMARK_TASKS, t=_BENCHMARK_TASKS),
    "config": _reads("view set unset"),
    "auth": _reads("login"),
    "quota": None,
    "search": None,
}
KAGGLE_ALIASES = {
    "c": "competitions",
    "d": "datasets",
    "k": "kernels",
    "m": "models",
    "f": "forums",
    "b": "benchmarks",
}
KAGGLE_NAMES = {"kaggle", "kaggle.cli"}
# 書き込み（最後の1つは認証トークンの表示）だと分かっている動詞。理由の文言を選ぶときと、文章の中かもしれない場所を
# 粗く照合するときに使う
KAGGLE_WRITE_VERBS = set(
    "submit create version push update delete upload publish launch host-add run revoke print-access-token".split()
)
# Python の API で、Kaggle と Hugging Face Hub に書き込む関数
KAGGLE_API_WRITE = re.compile(
    r"\b(competition_submit\w*|dataset_create_\w+|dataset_delete\w*|kernels_push\w*|kernel_push\w*"
    r"|models?_(?:instance_|instance_version_)?(?:create|update|delete)\w*|dataset_upload|model_upload"
    r"|notebook_output_upload)\s*\("
)
HF_API_WRITE = re.compile(
    r"\b(?:(?:upload_file|upload_folder|upload_large_folder|create_repo|delete_repo|push_to_hub)\s*\("
    r"|push_to_hub\s*=\s*True\b)"
)
HF_COMMANDS = {"hf", "huggingface-cli"}

# ---- 別のエージェント ---------------------------------------------------------------
AGENTS = {"claude", "claude-code", "codex"}
# 人の確認、サンドボックス、プロジェクトのフックのどれかを外す指定（引数の一部として探す）
AGENT_BYPASS = (
    "dangerously-skip-permissions",
    "bypassPermissions",
    "--bare",
    "--safe-mode",
    "disableAllHooks",
    "dangerously-bypass-approvals-and-sandbox",
    "--yolo",
    "danger-full-access",
)

TOOL = re.compile(r"(?:^|/)tools[./](submit|push_kaggle|upload_model|evaluator_lock|make_folds|loop_guard)(?:\.py)?$")
TOOL_NAMES = ("submit", "push_kaggle", "upload_model", "evaluator_lock", "make_folds", "loop_guard")
# インタプリタに渡したコードの中で、送信系のツールを --execute 付きで呼んでいるか
TOOL_IN_CODE = re.compile(r"tools[./](submit|push_kaggle|upload_model)\b")
# コードの中から、自律ループを終える関数（か、コマンド全体の入口）を呼んでいるか
LOOP_IN_CODE = re.compile(r"\bloop_guard\.(?:stop|cli)\b|\btools\.loop_guard\s+import\b[^\n;]*\b(?:stop|cli)\b")
MAKE_EXECUTE_TARGETS = {
    "submit-execute": MSG_SUBMIT,
    "push-code-execute": MSG_PUSH,
    "push-kernel-execute": MSG_PUSH,
    "upload-model-execute": MSG_MODEL,
}
# make に渡す変数のうち、ツールの引数になるもの（MSG や REASON のような自由記述は見ない）
MAKE_ARG_VARIABLES = ("ARGS", "FILE", "EXP", "RUNS", "NUM", "DIR", "NAME", "JOB")
MAKE_VALUE_OPTIONS = "CfIoWl"  # 値を取る短いオプション（-C dir など）

SHELLS = {"bash", "sh", "zsh", "dash", "ksh", "fish"}
SHELL_VALUE_OPTIONS = {"--rcfile", "--init-file"}  # シェルの、次の引数を値に取る長いオプション
# su・script・runuser・flock の、実行するコマンドを渡すオプション。`-qc 'cmd'` のように、ほかの短いオプションとまとめても書ける
COMMAND_OPTION = re.compile(r"^(?:-[A-Za-z]*?c|--(?:session-)?c[a-z]*(?:=|$))(.*)$", re.S)
INSTALLERS = {"add", "install"}  # この後ろの kaggle は、パッケージの名前かもしれない（`uv add kaggle datasets`）
OPAQUE = "opaque"  # _check_one の返す値: 中身の分からないスクリプト。後ろの単語に、送信のコマンドが無いかだけを見る
CODEX_TOOLS = "mcp__codex__"  # Codex の MCP ツールの名前の先頭
INTERPRETERS = re.compile(r"^(python[\d.]*|pypy[\d.]*|perl|ruby|node)$")
STDIN_RUNNERS = {"at", "batch", "crontab"}  # 標準入力に書かれたコマンドを、あとで実行するもの
SSH_VALUE_OPTION = re.compile(r"^-[BbcDEeFIiJLlmOoPpQRSWw]$")  # ssh の、次の引数を値に取るオプション
SPACED = re.compile(r"[\s(;|&]", re.A)  # 文字列に包んで渡されたコマンドかもしれない引数
# 名前がその場に書いてあるコマンド: `$(which kaggle)` の中身と、`${KAGGLE:-kaggle}` の既定値
_WHICH = r"(?:which|whence|command\s+-v|type\s+-[pP])\s+(?:-\w+\s+)*([\w./-]+)"
WHICH = re.compile(r"\b" + _WHICH)
DEFAULTED = re.compile(r"^\$\{\w+:?[-=]([\w./-]+)\}$")

# ---- 粗い照合（scan）の単位 -----------------------------------------------------------
# 引用符・括弧・カンマも単語の切れ目として扱う（JSON や Python のリストの中のコマンドも読むため）
SCAN_TOKEN = re.compile(r"[;|&()`\n>]|[^\s;|&()`>'\"\\,{}\[\]<]+", re.A)
SCAN_BREAKS = set(";|&()`\n>")
SCAN_NAME = re.compile(r"[=:/@]")  # `--cmd=kaggle` や `/opt/bin/kaggle` から、最後の名前を取り出す
NEAR = 6  # kaggle や hf の後ろで、動詞を探す単語の数（`models instances versions create` で4つ）
CONTINUED = re.compile(r"\\\r?\n|\\\\\\n")  # 行継続（JSON の中では、改行も \\n と書かれる）
WHICH_CALL = re.compile(r"(?:\$\(|`)\s*" + _WHICH + r"[^()`]*[)`]")  # `$(which kaggle)` は、名前だけに置き換えて読む
ATTACHED = re.compile(r"^-[A-Za-z]*m(?=tools[./]|kaggle)")  # `python -mtools.submit` の `-m`
ESCAPED = re.compile(r"\\[nrt]")  # JSON の文字列の中の改行やタブ
# 文章の中では、日本語や句読点が空白なしでコマンドに隣り合う（`、kaggle … submitを実行`、`… push.`）
NOT_ASCII = re.compile(r"[^\x00-\x7f]+|\\u[0-9a-fA-F]{4}")
PROSE_MARKS = "*_~#!?:."

# ---- インタプリタに渡したコードの見かた ----------------------------------------------
STRING = re.compile(r"""(['"])((?:\\.|(?!\1).)*)\1""", re.S)
SHELL_OUT = re.compile(
    r"os\.system|os\.popen|subprocess|Popen|check_call|check_output|os\.exec|pexpect|\bsystem\s*\(|execSync|spawnSync|`"
)
# Python のコード（構文木で読む）: シェルのコマンドを実行する関数、ファイルを消す・動かす・書く関数とメソッド
PY_SHELL = set(
    (
        "os.system os.popen subprocess.run subprocess.call subprocess.check_call subprocess.check_output "
        "subprocess.Popen subprocess.getoutput subprocess.getstatusoutput run call check_call check_output "
        "Popen system "
    ).split()
)
PY_DELETE = {"os.remove", "os.unlink", "os.rmdir", "os.removedirs", "os.truncate", "shutil.rmtree", "rmtree", "remove"}
PY_MOVE = {"shutil.move", "os.rename", "os.replace", "os.renames", "move"}  # 第1引数を消し、第2引数に書く
PY_COPY = {"shutil.copy", "shutil.copy2", "shutil.copyfile", "shutil.copytree", "copy", "copy2", "copyfile", "copytree"}
PY_PATH_CALLS = set(
    (
        "Path PurePath PosixPath pathlib.Path str os.fspath os.path.abspath "
        "os.path.expanduser os.path.normpath os.path.realpath abspath expanduser"
    ).split()
)
PY_RECEIVER_WRITE = {"write_text", "write_bytes", "touch"}  # p.write_text(…): p に書く
PY_RECEIVER_DELETE = {"unlink", "rmdir"}  # p.unlink(): p を消す
PY_RECEIVER_MOVE = {"rename", "replace"}  # p.rename(q): パスに対する呼び出しのときだけ（str.replace と区別する）
PY_ARGUMENT_WRITE = set(
    (
        "to_csv to_parquet to_pickle to_feather to_json to_excel to_hdf save savez savez_compressed savetxt "
        "save_model savefig dump write_csv write_parquet "
    ).split()
)
# Python 以外（perl / ruby / node）と、構文木にできなかったコード: 書き込みらしい呼び出しを文字列で探す
WRITE_CALL = re.compile(
    r"open\([^)]*,\s*['\"][wax+]|write_text|write_bytes|\.to_(?:csv|parquet|pickle|feather|json|excel)\("
    r"|unlink\s*\(|rmtree\(|os\.remove\(|os\.rmdir\(|shutil\.(?:move|copy\w*)\(|os\.(?:rename|replace)\(|truncate\("
    r"|writeFile\w*\(|appendFile\w*\(|unlinkSync\(|rmSync\(|rmdirSync\(|renameSync\(|createWriteStream\("
    r"|File\.(?:write|delete|rename)\(|FileUtils\.\w+"
)
# 書き込み先のパスが、その場に文字列で書かれている形（[正規表現, ((パスが入るグループ番号, 消す操作か), ...)]）
WRITE_TARGETS = (
    (re.compile(r"""open\(\s*(['"])((?:(?!\1).)+)\1\s*,\s*['"][wax+]"""), ((2, False),)),
    (re.compile(r"""(['"])((?:(?!\1).)+)\1\s*\)\s*\.(?:write_text|write_bytes|touch)\("""), ((2, False),)),
    (re.compile(r"""(['"])((?:(?!\1).)+)\1\s*\)\s*\.(?:unlink|rename|replace|rmdir|truncate)\("""), ((2, True),)),
    (re.compile(r"""\.to_(?:csv|parquet|pickle|feather|json|excel)\(\s*(['"])((?:(?!\1).)+)\1"""), ((2, False),)),
    (
        re.compile(
            r"""(?:os\.remove|os\.unlink|os\.rmdir|os\.truncate|rmtree|unlink|unlinkSync|rmSync|rmdirSync"""
            r"""|File\.delete|FileUtils\.rm\w*)\s*\(\s*(['"])((?:(?!\1).)+)\1"""
        ),
        ((2, True),),
    ),
    (
        re.compile(
            r"""(?:shutil\.move|os\.rename|os\.replace|renameSync|File\.rename|FileUtils\.mv)"""
            r"""\(\s*(['"])((?:(?!\1).)+)\1\s*,\s*(['"])((?:(?!\3).)+)\3"""
        ),
        ((2, True), (4, False)),
    ),
    (re.compile(r"""shutil\.copy\w*\(\s*(['"])(?:(?!\1).)+\1\s*,\s*(['"])((?:(?!\2).)+)\2"""), ((3, False),)),
    (
        re.compile(r"""(?:writeFile\w*|appendFile\w*|createWriteStream|File\.write)\(\s*(['"])((?:(?!\1).)+)\1"""),
        ((2, False),),
    ),
)
# 読むだけの呼び出しに渡された文字列（書き込み先が分からないときに、候補から外す）
READ_ARGUMENT = re.compile(
    r"""(?:read_\w+|\bload\w*|\bopen|listdir|glob|exists|isfile|isdir|readFileSync|File\.read)\(\s*(['"])((?:(?!\1).)+)\1\s*[,)]"""
)

GLOB_CHARS = re.compile(r"[*?\[]")
ASSIGNMENT = re.compile(r"^([A-Za-z_][A-Za-z0-9_]*)=(.*)$", re.S)
VARIABLE = re.compile(r"\$\{([A-Za-z_][A-Za-z0-9_]*|[0-9@*])\}|\$([A-Za-z_][A-Za-z0-9_]*|[0-9@*])")
BRACES = re.compile(r"\{([^{}]*,[^{}]*)\}")
PLACEHOLDER = re.compile("\x00(\\d+)\x00")  # 置換や列挙の結果が入る場所の目印
MAX_BRACE_VARIANTS = 64

# ---- コマンドの分類 -----------------------------------------------------------------
KEYWORDS = set("if then elif else fi do done while until ! { } time case esac function".split())
PREFIXES = {"builtin", "command", "exec", "nohup"}
# この後ろにコマンドが続くと分かっているもの。これ以外の知らない単語の後ろでは、読むだけのコマンドと同じ名前の
# 単語（`docker exec test …`、`tmux new -s test …`）が出てきても、そこで打ち切らない
WRAPPERS = KEYWORDS | PREFIXES | {"sudo", "env", "xargs", "parallel", "timeout", "nice", "stdbuf", "setsid"}
ASSIGNING = {"export", "declare", "local", "readonly", "typeset"}
DELETE_COMMANDS = {"rm", "rmdir", "unlink", "shred", "truncate"}
COPY_COMMANDS = {"cp", "install", "ln", "rsync", "scp"}
COMPRESSORS = {"gzip", "gunzip", "bzip2", "bunzip2", "xz", "unxz", "lzma", "compress", "uncompress"}
KEEPING_COMPRESSORS = {"zstd", "unzstd", "zstdmt", "lz4"}  # 既定で元のファイルを残すもの
FILE_COMMANDS = (
    DELETE_COMMANDS
    | COPY_COMMANDS
    | COMPRESSORS
    | KEEPING_COMPRESSORS
    | {
        "mv",
        "tee",
        "sponge",
        "dd",
        "sed",
        "sort",
        "uniq",
        "curl",
        "wget",
        "unzip",
        "tar",
        "zip",
        "awk",
        "gawk",
        "patch",
    }
)
# 読むだけ・表示するだけのコマンド。これが出てきたら、その引数はコマンドとして見ない
READ_ONLY = set(
    (
        "grep egrep fgrep rg ag ack cat bat less more head tail wc ls ll dir tree echo printf diff cmp comm "
        "stat file du df pwd date which whereis type whoami id hostname uname basename dirname realpath "
        "readlink md5sum sha1sum sha256sum cksum nl od xxd hexdump strings cut tr jq yq column fold fmt rev "
        "tac seq yes sleep true false test [ [[ ps top free nvidia-smi pgrep printenv history man help alias "
        "set unset shopt ulimit umask wait jobs return exit break continue mkdir touch chmod chown gh pip "
        "pip3 export declare local readonly typeset read for select : source . pytest ruff wandb kill pkill killall "
    ).split()
)
# find の -name に書かれていても、生データや評価器には当たらない名前（キャッシュ類）
SAFE_NAMES = set(
    (
        "__pycache__ *.pyc *.pyo .pytest_cache .ruff_cache .mypy_cache .ipynb_checkpoints .DS_Store "
        "*.egg-info Thumbs.db *.orig *.rej *~ *.swp .coverage "
    ).split()
)
FIND_GLOBAL_OPTIONS = ("-H", "-L", "-P")
FIND_NAME_FILTERS = ("-name", "-iname")
FIND_PATH_FILTERS = ("-path", "-ipath", "-wholename", "-iwholename", "-regex", "-iregex")
FIND_EXEC = ("-exec", "-execdir", "-ok", "-okdir")
FIND_WRITERS = ("-fprint", "-fprint0", "-fprintf", "-fls")


def project_root() -> str:
    """プロジェクトの場所（書かれたままの形。リンクの解決は Scope が両方の形を持って行う）。"""
    env = os.environ.get("CLAUDE_PROJECT_DIR")
    return env if env else os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def frozen_files(root) -> list:
    lock = os.path.join(str(root), LOCK_FILE)
    try:
        with open(lock, encoding="utf-8") as handle:
            return list(json.load(handle).get("files", {}))
    except (OSError, ValueError, AttributeError):
        return []


# ---- コマンド文字列を、単語・演算子・リダイレクトの列にする ---------------------------


HEREDOC = re.compile(r"""<<(-?)[ \t]*(?:'([^'\n]*)'|"([^"\n]*)"|\\?([A-Za-z_][\w.-]*))""")


def _heredoc(text: str, i: int, delimiter: str, strip: bool, inside: bool = False):
    """text[i:] から始まるヒアドキュメントの (本体, その次の位置) を返す。

    inside=True（`$(…)` の中）なら、`EOF)` のように閉じ括弧が続く行も区切りとみなす（bash も受け付ける）。
    """
    lines = []
    while i < len(text):
        end = text.find("\n", i)
        end = len(text) if end == -1 else end
        line = text[i:end]
        bare = line.lstrip("\t") if strip else line
        if inside and bare.startswith(delimiter + ")"):
            return "\n".join(lines), end - len(bare) + len(delimiter)
        i = min(end + 1, len(text))
        if bare == delimiter:
            break
        lines.append(line)
    return "\n".join(lines), i


def _substitutions(body: str) -> list:
    """引用符なしの区切りで始まるヒアドキュメントの本体で、シェルが実行する `$(…)` とバッククォートの中身。"""
    out = []
    i = 0
    while i < len(body):
        if body[i] == "\\":
            i += 2
        elif body.startswith("$(", i):
            inner, i, _ = _balanced(body, i + 2)
            out.append(inner)
        elif body[i] == "`":
            end = body.find("`", i + 1)
            end = len(body) if end == -1 else end
            out.append(body[i + 1 : end])
            i = end + 1
        else:
            i += 1
    return out


def _balanced(text: str, start: int):
    """text[start:] から、対応する閉じ括弧までを返す。(中身, 閉じ括弧の次の位置, 閉じていたか)"""
    depth, i, n = 1, start, len(text)
    waiting = []  # 本体がまだ出てきていないヒアドキュメント。本体の中の引用符と括弧は数えない
    while i < n:
        ch = text[i]
        if text.startswith("<<", i):
            here = None if text.startswith("<<<", i) else HEREDOC.match(text, i)
            if here:
                waiting.append((here.group(2) or here.group(3) or here.group(4) or "", bool(here.group(1))))
            i = here.end() if here else i + (3 if text.startswith("<<<", i) else 2)
            continue
        if ch == "\n" and waiting:
            i += 1
            while waiting:
                i = _heredoc(text, i, *waiting.pop(0), inside=True)[1]
            continue
        if ch == "#" and text[i - 1] in " \t\n":  # コメント
            end = text.find("\n", i)
            i = n if end == -1 else end
            continue
        if ch == "\\":
            i += 2
            continue
        if ch == "'":
            end = text.find("'", i + 1)
            i = n if end == -1 else end + 1
            continue
        if ch == '"':
            i += 1
            while i < n and text[i] != '"':
                i += 2 if text[i] == "\\" else 1
            i += 1
            continue
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0:
                return text[start:i], i + 1, True
        i += 1
    return text[start:], n, False


def lex(command: str, registry: list):
    """コマンド文字列を [種類, 文字列] の列にする。例外は出さない。

    種類: word / op（; && || | |& & 改行 括弧）/ write / read（リダイレクトの相手）/ heredoc / herestring
    heredoc だけは、3つ目に「本体の中でシェルが実行する置換」の目印の並びを持つ。
    引用符は外す。`#` から行末まではコメントとして捨てる。`$(…)`・バッククォート・プロセス置換の
    中身は registry に足し、単語の中には目印（\\0番号\\0）を残す。
    戻り値: (列, 引用符や括弧が閉じていなかったか)
    """
    # 行継続（バックスラッシュ + 改行）はつなげる。NUL は目印に使うので、入力に混ざっていたら捨てる
    text = command.replace("\x00", "").replace("\\\n", "")
    items = []
    buf = []
    state = {"started": False, "pending": None, "strip": False, "open": False, "quoted": False}
    waiting = []  # 本体をまだ読んでいないヒアドキュメント（区切りの単語, タブを外すか, 本体を展開するか, items の要素）
    i, n = 0, len(text)

    def mark(inner: str) -> str:
        registry.append(inner)
        return f"\x00{len(registry) - 1}\x00"

    def flush() -> None:
        if state["started"]:
            word, kind = "".join(buf), state["pending"]
            if kind == "heredoc":
                item = ["heredoc", "", []]
                items.append(item)
                waiting.append((word, state["strip"], not state["quoted"], item))
            elif kind == "dup-out":
                if not (word.isdigit() or word == "-"):
                    items.append(["write", word])  # `>& file` は、標準出力と標準エラーをファイルへ送る
            elif kind == "dup-in":
                pass  # `<&3` はファイル記述子の複製
            elif kind:
                items.append([kind, word])
            else:
                items.append(["word", word])
            state["pending"] = None
        del buf[:]
        state["started"] = False

    def redirect(kind: str, length: int) -> int:
        if state["started"] and "".join(buf).isdigit():
            del buf[:]  # `2>` の `2` はファイル記述子の番号で、引数ではない
            state["started"] = False
        flush()
        state["pending"], state["quoted"] = kind, False
        return length

    def control(op: str) -> int:
        flush()
        state["pending"] = None
        items.append(["op", op])
        return len(op)

    while i < n:
        ch = text[i]
        if ch in "\\'\"":
            state["quoted"] = True  # 区切りの単語に引用符があれば、ヒアドキュメントの本体は展開されない
        if ch == "\\" and i + 1 < n:
            buf.append(text[i + 1])
            state["started"] = True
            i += 2
        elif ch == "'":
            end = text.find("'", i + 1)
            if end == -1:
                state["open"] = True
                end = n
            buf.append(text[i + 1 : end])
            state["started"] = True
            i = end + 1
        elif ch == '"':
            j = i + 1
            while j < n and text[j] != '"':
                if text[j] == "\\" and j + 1 < n:
                    # 二重引用符の中のバックスラッシュは、特別な文字（$ ` " \ 改行）の前でだけ消える
                    buf.append(text[j + 1] if text[j + 1] in '$`"\\\n' else text[j : j + 2])
                    j += 2
                elif text.startswith("$(", j):
                    inner, j, closed = _balanced(text, j + 2)
                    state["open"] = state["open"] or not closed
                    buf.append(mark(inner))
                elif text[j] == "`":
                    end = text.find("`", j + 1)
                    end = n if end == -1 else end
                    buf.append(mark(text[j + 1 : end]))
                    j = end + 1
                else:
                    buf.append(text[j])
                    j += 1
            if j >= n:
                state["open"] = True
            state["started"] = True
            i = j + 1
        elif text.startswith("$(", i) or text.startswith("<(", i) or text.startswith(">(", i):
            inner, i, closed = _balanced(text, i + 2)
            state["open"] = state["open"] or not closed
            buf.append(mark(inner))
            state["started"] = True
        elif text.startswith("$'", i):
            end = i + 2
            while end < n and text[end] != "'":
                end += 2 if text[end] == "\\" else 1
            buf.append(text[i + 2 : end])
            state["started"] = True
            i = end + 1
        elif ch == "`":
            end = text.find("`", i + 1)
            if end == -1:
                state["open"] = True
                end = n
            buf.append(mark(text[i + 1 : end]))
            state["started"] = True
            i = end + 1
        elif ch == "#" and not state["started"]:
            end = text.find("\n", i)
            i = n if end == -1 else end  # コメント。改行は残す
        elif ch == "\n":
            flush()
            i += 1
            while waiting:  # この行で始まったヒアドキュメントの本体を読む
                delimiter, strip, expands, item = waiting.pop(0)
                item[1], i = _heredoc(text, i, delimiter, strip)
                if expands:
                    item[2] = [mark(inner) for inner in _substitutions(item[1])]
            state["pending"] = None
            items.append(["op", "\n"])
        elif ch == ";":
            i += control(";;" if text.startswith(";;", i) else ";")
        elif ch == "&":
            if text.startswith("&&", i):
                i += control("&&")
            elif text.startswith("&>>", i):
                i += redirect("write", 3)
            elif text.startswith("&>", i):
                i += redirect("write", 2)
            else:
                i += control("&")
        elif ch == "|":
            i += control("||" if text.startswith("||", i) else ("|&" if text.startswith("|&", i) else "|"))
        elif ch in "()":
            i += control(ch)
        elif ch == "<":
            if text.startswith("<<<", i):
                i += redirect("herestring", 3)
            elif text.startswith("<<-", i):
                state["strip"] = True
                i += redirect("heredoc", 3)
            elif text.startswith("<<", i):
                state["strip"] = False
                i += redirect("heredoc", 2)
            elif text.startswith("<&", i):
                i += redirect("dup-in", 2)
            elif text.startswith("<>", i):
                i += redirect("write", 2)
            else:
                i += redirect("read", 1)
        elif ch == ">":
            if text.startswith(">>", i):
                i += redirect("write", 2)
            elif text.startswith(">&", i):
                i += redirect("dup-out", 2)
            elif text.startswith(">|", i):
                i += redirect("write", 2)
            else:
                i += redirect("write", 1)
        elif ch in " \t\r":
            flush()
            i += 1
        else:
            buf.append(ch)
            state["started"] = True
            i += 1
    flush()
    return items, state["open"]


class Command:
    """単純なコマンド1つ（引数の並びと、リダイレクト・ヒアドキュメント）。op は直前の制御演算子。"""

    def __init__(self, op: str) -> None:
        self.op = op
        self.argv = []
        self.targets = []  # > や >> の宛先
        self.sources = []  # < の相手
        self.heredocs = []
        self.expansions = []  # ヒアドキュメントの本体の中で実行される置換の目印
        self.herestrings = []

    def empty(self) -> bool:
        return not (self.argv or self.targets or self.sources or self.heredocs or self.herestrings)


def group(items: list) -> list:
    """lex の結果を、Command と括弧（"(" / ")"）の列にまとめる。"""
    out = []
    current = Command("")
    for item in items:
        kind, text = item[0], item[1]
        if kind == "op":
            if not current.empty():
                out.append(current)
                current = Command("")
            if text in ("(", ")"):
                out.append(text)
                current = Command("")
            elif not (text == "\n" and current.op in ("&&", "||", "|", "|&")):
                current.op = text  # `a &&` のあとの改行は、続きの行というだけ
        elif kind == "word":
            current.argv.append(text)
        elif kind == "write":
            current.targets.append(text)
        elif kind == "read":
            current.sources.append(text)
        elif kind == "heredoc":
            current.heredocs.append(text)
            current.expansions += item[2]
        elif kind == "herestring":
            current.herestrings.append(text)
    if not current.empty():
        out.append(current)
    return out


def simple_commands(command: str) -> list:
    """[(引数の並び, 書き込みリダイレクトの宛先の並び), ...] を返す（テストと確認用）。"""
    commands = group(lex(command, [])[0])
    return [(cmd.argv, cmd.targets) for cmd in commands if not isinstance(cmd, str)]


# ---- どのファイルに当たるか -----------------------------------------------------------


class Found:
    """find・git ls-files・`$(…)`・for の並びなどが指すファイルの集まり。

    origins   探し始める場所（exact=True なら、対象そのものの並び）
    names     名前の絞り込み（-name のパターン）。None なら絞り込みなし
    patterns  パス全体の絞り込み（[種類, パターン]。種類は path か regex）
    tracked   Git 管理下のファイルだけ（input/ の生データは含まれない）
    harmless  空のフォルダだけ（消しても中身は失われない）
    """

    def __init__(self, origins, names=None, patterns=None, exact=False, tracked=False, harmless=False) -> None:
        self.origins = list(origins)
        self.names = names
        self.patterns = patterns
        self.exact = exact
        self.tracked = tracked
        self.harmless = harmless


def _unique(values) -> list:
    out = []
    for value in values:
        if value not in out:
            out.append(value)
    return out


def _real(path: str) -> str:
    try:
        return os.path.realpath(path)
    except (OSError, ValueError):
        return path


def _is_dir(path: str) -> bool:
    try:
        return os.path.isdir(path)
    except (OSError, ValueError):
        return False


def _listdir(path: str) -> list:
    try:
        return os.listdir(path)
    except (OSError, ValueError):
        return []


def _ignores_case(root: str) -> bool:
    """root の中で、大文字小文字だけが違う名前が同じファイルを指すか（OS の種類では決めず、実際に引いて確かめる）。"""
    for name in _listdir(root):
        other = name.swapcase()
        if other == name or any(ord(ch) > 127 for ch in name):
            continue
        try:
            return os.path.samestat(os.lstat(os.path.join(root, name)), os.lstat(os.path.join(root, other)))
        except FileNotFoundError:
            return False
        except OSError:
            continue  # 読めないファイル。別の名前で確かめる
    return False


def glob_relations(pattern: str, target: str, folded: bool = False) -> set:
    """glob のパターン（絶対パス）と target の関係を返す。

    same    パターンが target そのものに当たる
    inside  パターンが target の中のパスに当たりうる
    above   パターンが target を含む上位のフォルダに当たる
    `*` と `?` は `/` をまたがない。`**` は何階層でもまたぐものとして扱う（安全側）。
    folded=True なら大文字小文字を区別しない。ただし `*` などを含む部分は、シェルが区別して照合する。
    """

    def fits(name: str, part: str) -> bool:
        if folded and not GLOB_CHARS.search(part):
            return name.casefold() == part.casefold()
        return fnmatch.fnmatchcase(name, part)

    wanted = [part for part in pattern.split("/") if part]
    actual = [part for part in target.split("/") if part]

    def matches(count: int) -> bool:
        return all(fits(actual[i], wanted[i]) for i in range(count))

    out = set()
    if "**" not in wanted:
        if len(wanted) == len(actual) and matches(len(wanted)):
            out.add("same")
        elif len(wanted) < len(actual) and matches(len(wanted)):
            out.add("above")
        elif len(wanted) > len(actual) and matches(len(actual)):
            out.add("inside")
        return out
    head = wanted[: wanted.index("**")]
    last = wanted[-1]
    if len(head) > len(actual):
        return {"inside"} if all(fits(actual[i], head[i]) for i in range(len(actual))) else out
    if not all(fits(actual[i], head[i]) for i in range(len(head))):
        return out
    out.add("inside")  # `**` は target の中まで降りていける
    if last == "**" or fits(actual[-1], last):
        out.add("same")
    if any(fits(part, last) for part in actual[len(head) : -1]):
        out.add("above")
    return out


def expand_braces(token: str) -> list:
    """`{a,b}` を展開した文字列の一覧（`rm -rf {input,output}` のような書き方を見落とさないため）。"""
    out = [token]
    for _ in range(8):
        grown = []
        for item in out:
            match = BRACES.search(item)
            if match is None:
                grown.append(item)
            else:
                grown += [item[: match.start()] + part + item[match.end() :] for part in match.group(1).split(",")]
        if grown == out or len(grown) > MAX_BRACE_VARIANTS:
            break
        out = grown
    return out


class Scope:
    """プロジェクトの場所・いまのディレクトリの候補・守る対象と、コマンドの中で決まる変数をまとめたもの。"""

    def __init__(self, root, cwd, frozen: list) -> None:
        lexical = os.path.normpath(str(root))
        self.roots = _unique([lexical, _real(lexical)])
        self.folded = _ignores_case(lexical)  # 大文字小文字だけが違うパスを、同じ場所とみなすか
        self.start = os.path.normpath(str(cwd))  # コマンドを始めたときのディレクトリ
        self.dirs = [self.start]  # いまのディレクトリの候補（cd が失敗した場合の元の場所も残す）
        self.sure = None  # 直前の `cd X &&` が成功した前提で使える候補
        self.stack = []  # pushd で積んだ「移る前の候補」
        self.locked = bool(frozen)  # 評価器が凍結されているか
        self.input_forms = self._target_forms("input")
        # 書き換えを確認するファイル。凍結の記録と GUARDED は、凍結していなくても守る。両方に当たるものは評価器として扱う
        self.guarded = {rel: reason for rel, reason in GUARDED.items() if rel not in frozen}
        self.kept = {rel: self._target_forms(rel) for rel in [LOCK_FILE] + sorted(frozen) + list(self.guarded)}
        self.variables = {}  # `d=input; rm -rf $d` のように、同じコマンドの中で決まる変数
        self.registry = []  # 目印の番号 → 置換の中身（文字列）か、ファイルの集まり（Found）
        self.checked = set()  # 中身を調べ終えた置換の番号
        self.scripts = {}  # ヒアドキュメントから書き出したファイル → その中身
        self.aliases = {}  # `alias kg=kaggle` で決めた名前 → 中身
        # 同じパスを、守る対象の数だけ調べ直さないための控え
        self.resolved = {}  # forms の結果
        self.identities = {}  # パス → 装置番号と i ノード番号（無ければ None）

    def _target_forms(self, rel: str) -> list:
        forms = []
        for root in self.roots:
            path = os.path.normpath(os.path.join(root, rel))
            forms += [path, _real(path)]
        return _unique(forms)

    def child(self) -> Scope:
        """括弧や置換の中を調べるための写し（cd や変数の変更を外へ持ち出さない。目印の表は共有する）。"""
        other = Scope.__new__(Scope)
        other.__dict__.update(self.__dict__)
        other.dirs, other.stack = list(self.dirs), list(self.stack)
        other.sure = None if self.sure is None else list(self.sure)
        other.variables = dict(self.variables)
        other.scripts = dict(self.scripts)
        return other

    # -- いまのディレクトリ --
    def active(self) -> list:
        return self.sure if self.sure is not None else self.dirs

    def chdir(self, token: str) -> None:
        text = self.expand(token)
        if text == "-" or "$" in text or "\x00" in text:
            self.sure = None  # 行き先が分からない。候補はそのまま
            return
        text = os.path.expanduser(text)
        moved = _unique(os.path.normpath(os.path.join(base, text)) for base in self.active())
        dirs = _unique(moved + self.dirs)
        if len(dirs) > MAX_DIRS:  # cd の多い長いスクリプト。新しい候補と、始めたときの場所を残す
            dirs = _unique(dirs[: MAX_DIRS - 1] + [self.start])
        self.dirs = dirs
        self.sure = moved

    # -- 変数と目印 --
    def expand(self, token: str) -> str:
        """分かっている変数（コマンド内の代入、CLAUDE_PROJECT_DIR、PWD）を値に置き換える。"""
        known = {"HOME": os.path.expanduser("~")}
        known.update(self.variables)
        known.update({"CLAUDE_PROJECT_DIR": self.roots[0], "PWD": self.active()[0]})

        def swap(match) -> str:
            return known.get(match.group(1) or match.group(2), match.group(0))

        return VARIABLE.sub(swap, token)

    def mark(self, found) -> str:
        self.registry.append(found)
        return f"\x00{len(self.registry) - 1}\x00"

    def found_for(self, token: str):
        """目印を含む token が指すファイルの集まり（分からなければ None）。"""
        match = PLACEHOLDER.search(token)
        if match is None or int(match.group(1)) >= len(self.registry):
            return None
        entry = self.registry[int(match.group(1))]
        if isinstance(entry, str):
            entry = lister_of_text(entry, self)
        return entry

    # -- パスの照合 --
    def forms(self, token: str) -> list:
        """token が指す場所（候補のディレクトリごとに、書かれたままの形と実体の形）。"""
        if "\x00" in token:
            return []
        key = (token, tuple(self.active()))
        if key not in self.resolved:
            text = os.path.expanduser(token)
            forms = []
            for base in self.active():
                path = os.path.normpath(os.path.join(base, text))
                forms += [path, _real(path)]
            self.resolved[key] = _unique(forms)
        return self.resolved[key]

    def _same_file(self, a: str, b: str) -> bool:
        """同じ場所か（大文字小文字を区別しないファイルシステムで、表記だけが違う場合を拾う）。"""
        for path in (a, b):
            if path not in self.identities:
                try:
                    status = os.stat(path)
                    self.identities[path] = (status.st_dev, status.st_ino)
                except (OSError, ValueError):
                    self.identities[path] = None
        return self.identities[a] is not None and self.identities[a] == self.identities[b]

    def fold(self, path: str) -> str:
        """パスを比べるときの形（大文字小文字を区別しないファイルシステムでは、そろえた形）。"""
        return path.casefold() if self.folded else path

    def _hits(self, token: str, targets: list, delete: bool, tree: bool) -> bool:
        """token が targets のどれかを指すか。

        tree=True なら「target の中」も、delete=True なら「target を含む上位のフォルダ」も当たりとする。
        """
        if GLOB_CHARS.search(token):
            safe = _base(token.rstrip("/")) in SAFE_NAMES  # `**/*.pyc` のようなキャッシュの名前
            for path in self.forms(token):
                for target in targets:
                    relations = glob_relations(path, target, self.folded)
                    if "same" in relations or (delete and "above" in relations):
                        return True
                    if tree and "inside" in relations and not safe:
                        return True
            return False
        for path in self.forms(token):
            near = self.fold(path)
            for target in targets:
                far = self.fold(target)
                if near == far or self._same_file(path, target):
                    return True
                if tree and near.startswith(far + os.sep):
                    return True
                if delete and far.startswith(near.rstrip(os.sep) + os.sep):
                    return True
        return False

    def touches_input(self, token: str, delete: bool = False) -> bool:
        if "$" in token and re.search(r"(^|/)input(/|$)", self.fold(token)):
            return True  # 展開できない変数を含むパスは、名前で安全側に判定する
        return self._hits(token, self.input_forms, delete, True)

    def kept_hit(self, token: str, delete: bool = False):
        """token が指す、書き換えを確認するファイル（ルートからの相対パス。無ければ None）。"""
        for rel in self.kept:
            if self._reaches(token, rel, delete):
                return rel
        return None

    def why(self, rel: str) -> str:
        """self.kept の rel を書き換える前に確認する理由。"""
        return self.guarded.get(rel) or msg_kept(rel)

    def _reaches(self, token: str, rel: str, delete: bool) -> bool:
        """token が self.kept の rel を指すか。delete=True なら、rel を含む上位のフォルダも当たりとする。"""
        if rel == LOCK_FILE:
            above = self.locked  # 凍結していないときは、凍結の記録そのものを指す操作だけを見る
        elif rel in self.guarded:
            # まだ無いファイルは、上位のフォルダを消しても失われない。`git checkout .` のような
            # プロジェクト全体への操作は、評価器を凍結しているときだけ止める
            exists = os.path.exists(self.kept[rel][0])
            if not exists and GLOB_CHARS.search(token):
                return False  # glob は、いまあるファイルにしか広がらない
            above = exists and not self._covers_root(token)
        else:
            above = True
        return self._hits(token, self.kept[rel], delete and above, rel == HOOKS_DIR)

    def _covers_root(self, token: str) -> bool:
        return any(
            root == path or root.startswith(path.rstrip(os.sep) + os.sep)
            for path in map(self.fold, self.forms(token))
            for root in map(self.fold, self.roots)
        )

    def written(self, token: str, delete: bool = False):
        """token に書き込む・消すと問題になるなら、その理由を返す。"""
        token = self.expand(token)
        match = PLACEHOLDER.search(token)
        if match is not None:
            head, tail = token[: match.start()], PLACEHOLDER.sub("x", token[match.end() :])
            found = self.found_for(token)
            if head:  # `/tmp/{}` のように、置換の結果がパスの途中の名前として使われている
                return self.written(head + "x" + tail, delete)
            if not tail:
                return self.found_reason(found)
            # `$f/tmp` や `"$(pwd)/input"` のように、置換の結果にパスを足している
            if found is None:  # 何が入るか分からない。プロジェクトのルートかいまのディレクトリだった場合を調べる
                return _first(self.written(base + tail, delete) for base in _unique([self.roots[0], self.active()[0]]))
            if found.exact:
                return _first(self.written(origin + tail, delete) for origin in found.origins if "\x00" not in origin)
            return self.found_reason(found)
        for variant in expand_braces(token):
            if self.touches_input(variant, delete):
                return MSG_INPUT
            rel = self.kept_hit(variant, delete)
            if rel:
                return self.why(rel)
        return None

    # -- 列挙されたファイルの集まりの判定 --
    def found_reason(self, found, depth: int = 0):
        """found のファイルを消す・書き換えると問題になるなら、その理由を返す。"""
        if found is None or found.harmless or depth > MAX_DEPTH:
            return None
        for origin in found.origins:
            origin = self.expand(origin)
            if "\x00" in origin:
                reason = self.found_reason(self.found_for(origin), depth + 1)
            elif found.exact:
                reason = self.written(origin, delete=True)
            else:
                reason = _first(self._search_reason(variant, found) for variant in expand_braces(origin))
            if reason:
                return reason
        return None

    def _search_reason(self, origin: str, found: Found):
        filtered = bool(found.names or found.patterns)
        if self.touches_input(origin):
            return MSG_INPUT  # input/ の中から探している。名前で絞っても生データに当たる
        if not found.tracked and self.touches_input(origin, delete=True):
            # input/ を含む上位のフォルダから探している
            if not filtered:
                return MSG_INPUT
            if found.names and not all(name in SAFE_NAMES for name in found.names):
                return MSG_INPUT  # キャッシュ以外の名前（*.csv など）は、生データにも当たりうる
            if found.patterns and self._pattern_hits(origin, "input", found.patterns, inside=True):
                return MSG_INPUT
        for rel in self.kept:
            if not self._reaches(origin, rel, True):
                continue
            if not filtered:
                return self.why(rel)
            files = [os.path.basename(rel)] + (_listdir(self.kept[rel][0]) if rel == HOOKS_DIR else [])
            if found.names and any(fnmatch.fnmatch(f.lower(), name.lower()) for f in files for name in found.names):
                return self.why(rel)
            if found.patterns and self._pattern_hits(origin, rel, found.patterns, inside=rel == HOOKS_DIR):
                return self.why(rel)
        return None

    def _pattern_hits(self, origin: str, rel: str, patterns: list, inside: bool) -> bool:
        """find の -path / -regex が、プロジェクト内の rel（inside=True ならその中のファイル）に当たりうるか。"""
        shown = []
        for base in self.forms(origin):
            for root in self.roots:
                target = os.path.join(root, rel)
                if self.fold(target + os.sep).startswith(self.fold(base.rstrip(os.sep) + os.sep)):
                    tail = target.split(os.sep)[len(base.rstrip(os.sep).split(os.sep)) :]
                    shown.append("/".join([origin.rstrip("/")] + tail) if tail else origin)
        candidates = _unique(shown + ([path + "/x" for path in shown] if inside else []))
        for kind, pattern in patterns:
            for path in candidates:
                try:
                    if kind == "path" and fnmatch.fnmatch(path, pattern):
                        return True
                    if kind == "regex" and re.fullmatch(pattern, path):
                        return True
                except re.error:
                    return True  # 読めない正規表現は、当たるものとして扱う
        return False


# ---- 列挙するコマンド（find・git ls-files・grep -l など）の読み取り ----------------------


def _base(token: str) -> str:
    return token.rsplit("/", 1)[-1]


def _paths(args: list) -> list:
    """オプション以外の引数（`--` より後ろはすべて）。"""
    out = []
    literal = False
    for arg in args:
        if literal or not arg.startswith("-") or arg == "-":
            out.append(arg)
        elif arg == "--":
            literal = True
    return out


def _first(reasons):
    for reason in reasons:
        if reason:
            return reason
    return None


def _strip_leading(argv: list) -> list:
    """先頭の代入・予約語・前置き（builtin / command / exec / nohup）を外す。"""
    rest = list(argv)
    while rest and (ASSIGNMENT.match(rest[0]) or rest[0] in KEYWORDS or rest[0] in PREFIXES):
        rest = rest[1:]
    return rest


def find_parts(args: list):
    """find の引数を (列挙されるファイルの集まり, アクションの並び) に分ける。

    アクション: ("delete",) / ("exec", 単語の並び) / ("write", ファイル)
    """
    i = 0
    while i < len(args) and (args[i] in FIND_GLOBAL_OPTIONS or re.match(r"^-(O\d|D)", args[i])):
        i += 2 if args[i] == "-D" else 1
    starts = []
    while i < len(args) and not (args[i].startswith("-") or args[i] in ("(", ")", "!")):
        starts.append(args[i])
        i += 1
    names, patterns, actions = [], [], []
    branches, negated = 1, False
    empty = directories = False
    while i < len(args):
        arg = args[i]
        value = args[i + 1] if i + 1 < len(args) else ""
        if arg in ("!", "-not"):
            negated = True
            i += 1
            continue
        if arg in ("-o", "-or"):
            branches += 1
        elif arg in FIND_NAME_FILTERS:
            if not negated:
                names.append(value)
            i += 1
        elif arg in FIND_PATH_FILTERS:
            if not negated:
                patterns.append(["regex" if "regex" in arg else "path", value])
            i += 1
        elif arg == "-empty":
            empty = True
        elif arg == "-type":
            directories = value == "d"
            i += 1
        elif arg == "-delete":
            actions.append(("delete",))
        elif arg in FIND_EXEC:
            end = i + 1
            while end < len(args) and args[end] not in (";", "+"):
                end += 1
            actions.append(("exec", args[i + 1 : end]))
            i = end
        elif arg in FIND_WRITERS:
            actions.append(("write", value))
            i += 1
        negated = False
        i += 1
    if branches > len(names) + len(patterns):
        names, patterns = [], []  # 絞り込みの無い分岐がある（`-name x -o -type f`）: 絞り込みなしとして扱う
    found = Found(starts or ["."], names or None, patterns or None, harmless=empty and directories)
    return found, actions


def lister(argv: list, scope: Scope):
    """argv がファイルを列挙するコマンドなら、その集まりを返す（分からなければ None）。"""
    rest = _strip_leading(argv)
    while rest and _base(rest[0]) in ("sudo", "env", "command"):
        rest = rest[1:]
    if not rest:
        return None
    name, args = _base(rest[0]), rest[1:]
    if name == "find":
        return find_parts(args)[0]
    if name == "git":
        while args and args[0].startswith("-"):
            args = args[2:] if args[0] in ("-C", "-c") else args[1:]
        if args[:1] == ["ls-files"]:
            specs = _paths(args[1:])
            if not specs:
                return Found(["."], tracked=True)
            # `experiments/*.py` は「experiments の中の *.py」。絞り込みの無い指定が1つでもあれば、名前では絞らない
            origins = [os.path.dirname(GLOB_CHARS.split(spec, maxsplit=1)[0] + "x") or "." for spec in specs]
            globs = [_base(spec) for spec in specs if GLOB_CHARS.search(spec)]
            return Found(_unique(origins), globs if len(globs) == len(specs) else None, tracked=True)
        if args[:1] == ["grep"]:
            specs = args[args.index("--") + 1 :] if "--" in args else []
            return Found(specs or ["."], tracked=True)
        return None
    if name in ("grep", "egrep", "fgrep", "rg", "ag", "ack"):
        has_pattern = any(arg in ("-e", "-f", "--regexp", "--file", "--files") for arg in args)
        paths = _paths(args) if has_pattern else _paths(args)[1:]
        return Found(paths or ["."])
    if name in ("fd", "fdfind"):
        paths = _paths(args)[1:]
        extensions = [args[i + 1] for i, arg in enumerate(args[:-1]) if arg in ("-e", "--extension")]
        return Found(paths or ["."], ["*." + ext.lstrip(".") for ext in extensions] or None)
    if name in ("ls", "echo"):
        return Found(_paths(args) or (["."] if name == "ls" else []), exact=True)
    if name == "printf":
        return Found(_paths(args)[1:], exact=True)
    return None


def lister_of_text(text: str, scope: Scope):
    """`$(…)` の中身が列挙するファイルの集まり（最初のコマンドで判断する）。"""
    for cmd in group(lex(text, scope.registry)[0]):
        if not isinstance(cmd, str) and cmd.argv:
            return lister(cmd.argv, scope)
    return None


# ---- コマンドごとの判定 --------------------------------------------------------------


def _unresolved(word: str) -> bool:
    """実行するまで値が決まらない単語か（変数、置換の目印、Python の式の代わりに入れた `?`）。"""
    return "$" in word or "\x00" in word or word == "?"


def _near(words: list, start: int) -> list:
    """words[start:] の先頭から、オプション以外の単語を NEAR 個まで（1つのコマンドの切れ目まで）。"""
    out = []
    for index in range(start, len(words)):
        if len(out) == NEAR or words[index] in SCAN_BREAKS:
            break
        if not words[index].startswith("-"):
            out.append(words[index])
    return out


def _kaggle_call(near: list):
    """kaggle の後ろの単語を読み、(グループ, 動詞, 通してよいか) を返す。kaggle CLI の呼び出しとして読めなければ None。"""
    group_name = KAGGLE_ALIASES.get(near[0], near[0]) if near else ""
    if group_name not in KAGGLE_READS:
        return None
    node, verb = KAGGLE_READS[group_name], ""
    for word in near[1:]:
        if node is None:
            break
        verb = word
        node = False if _unresolved(verb) else node.get(verb, node.get("*", False))
        if node is False:
            return group_name, verb, False
    return group_name, verb, True  # 動詞が足りないときは、使い方が表示されるだけ


def _msg_kaggle(group_name: str, verb: str) -> str:
    if verb == "submit":
        return MSG_SUBMIT
    if verb == "print-access-token":
        return MSG_TOKEN
    if verb not in KAGGLE_WRITE_VERBS:
        return MSG_KAGGLE_UNKNOWN
    return MSG_UPLOAD if group_name in ("datasets", "kernels") else MSG_KAGGLE_WRITE


def _check_kaggle(rest: list):
    """kaggle CLI の呼び出しが、読むだけ（または手元に書くだけ）と分からなければ理由を返す。"""
    near = _near(rest, 0)
    if not near or "-h" in rest or "--help" in rest:  # 版や使い方の表示だけ
        return None
    call = _kaggle_call(near)
    if call is None:
        return MSG_KAGGLE_UNKNOWN  # 知らないグループ
    group_name, verb, safe = call
    # argparse はオプション名の省略（`--upd`）も受け付ける
    if verb == "metadata" and any(arg.startswith("--u") for arg in rest):
        return MSG_UPLOAD
    return None if safe else _msg_kaggle(group_name, verb)


def _kaggle_write(near: list):
    """kaggle の呼び出しかどうか確かでない単語の並びが、書き込みの形をしていれば理由を返す（未知の動詞は数えない）。"""
    call = _kaggle_call(near)
    if call is None or call[2] or not (call[1] in KAGGLE_WRITE_VERBS or _unresolved(call[1])):
        return None
    return _msg_kaggle(call[0], call[1])


def _hf_write(near: list):
    """huggingface-cli / hf の後ろの単語が、Hub に書き込む形をしていれば理由を返す。"""
    verb, after = near[0] if near else "", near[1:3]
    writes = (
        verb in ("upload", "upload-large-folder")
        or (verb in ("repo", "repos") and after[:1] in (["create"], ["delete"], ["delete-files"]))
        or (verb == "repo-files" and "delete" in after)
    )
    return MSG_HF if writes else None


def _check_hf(rest: list):
    return None if "-h" in rest or "--help" in rest else _hf_write(_near(rest, 0))


def _check_api(code: str):
    """Python のコードに、Kaggle か Hugging Face Hub へ書き込む呼び出しがあるか。"""
    api = KAGGLE_API_WRITE.search(code)
    if api:
        return MSG_SUBMIT if "submit" in api.group(1) else MSG_UPLOAD
    return MSG_HF if HF_API_WRITE.search(code) else None


def _check_agent(rest: list):
    """別のエージェントを、確認・サンドボックス・プロジェクトのフックのどれかを外して起動するか。"""
    for i, arg in enumerate(rest):
        # 空白を含む引数は指示の文章。設定の値（`-c 'sandbox_mode = "…"'`）だけは中を見る
        if " " in arg and not (i and rest[i - 1] in ("-c", "--config", "--settings")):
            continue
        if any(flag in arg for flag in AGENT_BYPASS):
            return MSG_AGENT
    sources = _option_value(rest, "--setting-sources", "--setting-sources")
    return MSG_AGENT if sources is not None and "project" not in sources else None


def _codex_text(rest: list, stdin_text: list, scope: Scope) -> str:
    """codex に渡る文章（引数、標準入力、引数の中の `$(cat <<'EOF' …)` の中身）。"""

    def inner(match) -> str:
        index = int(match.group(1))
        entry = scope.registry[index] if index < len(scope.registry) else None
        return entry if isinstance(entry, str) else ""

    return PLACEHOLDER.sub(inner, "\n".join([" ".join(rest)] + stdin_text))


def _overrides(word: str) -> bool:
    """`KAGGLE_ALLOW_EVALUATOR_EDIT=1` の形か。"""
    return word.startswith(ALLOW_ENV + "=") and word[len(ALLOW_ENV) + 1 :] not in ("", "0")


def scan(text: str, prose: bool = False):
    """文字列の中から、送信のコマンドらしい並びだけを粗く探し、あれば理由を返す。

    シェルの文として読めないもの（JSON、別の言語のコード、壊れた引用符）も受け取る。単語を先頭から
    1回だけ見るので、長い入力でも時間は長さに比例する。引用符の区別はしないが、読むだけのコマンド
    （`grep "kaggle kernels push" …`）の引数は数えない。ファイルの操作は見ない。
    prose=True はエージェントへの指示の文章で、`read` や `test` で始まる文も読み飛ばさず、日本語や句読点と
    隣り合ったコマンドも読む。
    """
    text = WHICH_CALL.sub(r" \1 ", ESCAPED.sub("\n", CONTINUED.sub(" ", text)))
    if prose:
        text = NOT_ASCII.sub(" ", text)
    words = [ATTACHED.sub("", word) for word in SCAN_TOKEN.findall(text)]
    if prose:
        words = [word for word in (word.strip(PROSE_MARKS) for word in words) if word]
    head = True  # コマンドの先頭の単語か
    quiet = None  # いまのコマンドが読むだけのものなら、その名前
    held = None  # echo の引数に見つけた理由。実行する相手やファイルに渡されたら返す
    piped = False  # 直前の切れ目がパイプか
    follow = None  # 後ろの単語とあわせて判定するもの（tools/ のツール、make、エージェント）
    for i, word in enumerate(words):
        if word == ">":
            if held and quiet:
                return held
            continue
        if word in SCAN_BREAKS:
            found = _check_api(words[i - 1] + "(") if word == "(" and i and not quiet else None
            if found:
                return found
            head, quiet, piped = True, None, word == "|"
            continue
        name = SCAN_NAME.split(word)[-1]
        if head and not (name in ASSIGNING or name in WRAPPERS or ASSIGNMENT.match(word) or word.startswith("-")):
            head = False
            if (
                held
                and piped
                and (name in SHELLS or name in STDIN_RUNNERS or name == "ssh" or INTERPRETERS.match(name))
            ):
                return held
            quiet = name if not prose and (name in READ_ONLY or name == "git") else None
        found = None
        if _overrides(word):
            found = MSG_OVERRIDE
        elif name in KAGGLE_NAMES:  # 引用符の区別が無く、説明文の中かもしれないので、--help があっても見る
            found = _kaggle_write(_near(words, i + 1))
        elif name in HF_COMMANDS:
            found = _hf_write(_near(words, i + 1))
        elif TOOL.search(word):
            follow = TOOL.search(word).group(1)
        elif name in ("make", "gmake"):
            follow = "make"
        elif name in AGENTS:
            follow = "agent"
        elif follow == "make":
            found = _check_make([word], {}) or (MSG_PUSH if word == "--execute" else None)
        elif follow == "agent":
            found = _check_agent([word])
        elif follow:
            found = _check_tool(follow, [word])
        if found and not quiet:
            return found
        if found and quiet in ("echo", "printf"):
            held = found
    return None


def _check_tool(name: str, rest: list):
    if name == "submit" and "--execute" in rest:
        return MSG_SUBMIT
    if name == "push_kaggle" and "--execute" in rest:
        return MSG_PUSH
    if name == "upload_model" and "--execute" in rest:
        return MSG_MODEL
    if name == "evaluator_lock" and "refreeze" in rest:
        return MSG_REFREEZE
    if name == "make_folds" and "--force" in rest:
        return MSG_FOLDS
    if name == "loop_guard" and "stop" in rest:
        return MSG_LOOP
    return None


def _check_make(rest: list, env: dict):
    targets, variables = [], dict(env)
    i = 0
    while i < len(rest):
        arg = rest[i]
        assigned = ASSIGNMENT.match(arg)
        if arg in ("-n", "--just-print", "--dry-run", "--recon"):
            return None  # make 自身の dry-run。コマンドは表示されるだけで実行されない
        if arg.startswith("-") and not arg.startswith("--"):
            letters = arg[1:]
            taking = [pos for pos, ch in enumerate(letters) if ch in MAKE_VALUE_OPTIONS]
            if "n" in (letters[: taking[0]] if taking else letters):
                return None
            if taking and taking[0] == len(letters) - 1:
                i += 1  # `-C dir` のように、次の引数が値
        elif assigned:
            variables[assigned.group(1)] = assigned.group(2)
        elif not arg.startswith("-"):
            targets.append(arg)
        i += 1
    for target in targets:
        if target in MAKE_EXECUTE_TARGETS:
            return MAKE_EXECUTE_TARGETS[target]
        if target.endswith("-execute"):
            return MSG_UPLOAD
    if "refreeze" in targets:
        return MSG_REFREEZE
    if "loop-stop" in targets:
        return MSG_LOOP
    words = []
    for name in MAKE_ARG_VARIABLES:
        words += str(variables.get(name, "")).split()
    if "--execute" in words:
        return MSG_SUBMIT if any(target.startswith("submit") for target in targets) else MSG_PUSH
    if "folds" in targets and "--force" in words:
        return MSG_FOLDS
    return None


def _in_place(name: str, args: list) -> bool:
    """sed / perl / awk が、ファイルをその場で書き換える指定になっているか。"""
    if name in ("awk", "gawk"):
        joined = " ".join(args)
        return "-i inplace" in joined or "-iinplace" in joined or "--include=inplace" in joined
    pattern = r"^-[nrEsuz]*i" if name == "sed" else r"^-[pnlaswWcSuUtT0-9]*i"
    return any(arg.startswith("--in-place") or re.match(pattern, arg) for arg in args)


def _flags(args: list) -> str:
    """まとめて書かれた短いオプションの文字（`-rf` → "rf"）。"""
    return "".join(arg[1:] for arg in args if arg.startswith("-") and not arg.startswith("--"))


def _option_value(args: list, short: str, long: str):
    """`-t DIR` / `-tDIR` / `--target-directory DIR` / `--target-directory=DIR` の値。"""
    for i, arg in enumerate(args):
        if arg in (short, long) and i + 1 < len(args):
            return args[i + 1]
        if long and arg.startswith(long + "="):
            return arg[len(long) + 1 :]
        if short and arg.startswith(short) and len(arg) > len(short) and not arg.startswith("--"):
            return arg[len(short) :]
    return None


def _check_files(name: str, args: list, scope: Scope, depth: int = 0):
    """ファイルを消す・上書きするコマンドが、input/ か凍結中の評価器に触れるか。"""
    paths = _paths(args)
    flags = _flags(args)
    if name in DELETE_COMMANDS:
        return _first(scope.written(path, delete=True) for path in paths)
    if name == "mv" or name in COPY_COMMANDS:
        target_dir = _option_value(args, "-t", "--target-directory")
        sources = paths if target_dir else paths[:-1]
        dest = target_dir or (paths[-1] if len(paths) >= 2 else None)
        recursive = name in ("mv", "rsync") or any(ch in flags for ch in "rRa") or "--recursive" in args
        reasons = [scope.written(source, delete=True) for source in sources] if name == "mv" else []
        if dest:
            reasons.append(scope.written(dest, delete=name == "rsync"))
            expanded = scope.expand(dest)
            if dest.endswith("/") or any(_is_dir(form) for form in scope.forms(expanded)):
                # フォルダを宛先にした上書き（`cp new.py utils/`）。フォルダごとの複写は、中のファイルも上書きする
                for source in sources:
                    inner = dest.rstrip("/") + "/" + _base(scope.expand(source).rstrip("/"))
                    reasons.append(scope.written(inner, delete=recursive))
            if name == "rsync" and any(arg.startswith("--delete") for arg in args):
                reasons.append(scope.written(dest, delete=True))
        return _first(reasons)
    if name in ("tee", "sponge"):
        return _first(scope.written(path) for path in paths)
    if name == "dd":
        return _first(scope.written(arg[3:]) for arg in args if arg.startswith("of="))
    if name in ("sed", "perl"):
        return _first(scope.written(path) for path in paths) if _in_place(name, args) else None
    if name in ("awk", "gawk"):
        reasons = [scope.written(path) for path in paths[1:]] if _in_place(name, args) else []
        for program in paths[:1]:
            reasons += [scope.written(match.group(1)) for match in re.finditer(r'>>?\s*"([^"]+)"', program)]
            for match in re.finditer(r'system\(\s*"((?:\\.|[^"])*)"', program):
                reasons.append(analyze(match.group(1), scope.child(), depth + 1))
        return _first(reasons)
    if name in COMPRESSORS:
        keeps = any(ch in flags for ch in "kclt") or any(
            arg.split("=")[0] in ("--keep", "--stdout", "--to-stdout", "--list", "--test") for arg in args
        )
        return None if keeps else _first(scope.written(path, delete=True) for path in paths)
    if name in KEEPING_COMPRESSORS:
        return _first(scope.written(path, delete=True) for path in paths) if "--rm" in args else None
    if name == "sort":
        out = _option_value(args, "-o", "--output")
        return scope.written(out) if out else None
    if name == "uniq":
        return scope.written(paths[1]) if len(paths) >= 2 else None
    if name == "curl":
        out = _option_value(args, "-o", "--output")
        if out:
            return scope.written(out)
        if "O" in flags or "--remote-name" in args or "--remote-name-all" in args:
            return scope.written(_option_value(args, "", "--output-dir") or ".")
        return None
    if name == "wget":
        out = _option_value(args, "-O", "--output-document")
        if out == "-":
            return None
        return scope.written(out or _option_value(args, "-P", "--directory-prefix") or ".")
    if name == "unzip":
        if "o" not in flags:
            return None  # 上書きの指定が無ければ、既にあるファイルは書き換えない
        return scope.written(_option_value(args, "-d", "") or ".")
    if name == "tar":
        mode = (args[0] if args and not args[0].startswith("-") else "") + flags
        archive = _option_value(args, "", "--file")
        for i, arg in enumerate(args[:-1]):
            if not arg.startswith("--") and arg.endswith("f") and (arg.startswith("-") or i == 0):
                archive = args[i + 1]
        members = [path for path in paths if path != archive and path != (args[0] if args else "")]
        if "x" in mode or "--extract" in args or "--get" in args:
            return scope.written(_option_value(args, "-C", "--directory") or ".")
        reasons = [scope.written(archive)] if archive else []
        if "--remove-files" in args:
            reasons += [scope.written(member, delete=True) for member in members]
        return _first(reasons)
    if name == "zip":
        reasons = [scope.written(paths[0])] if paths else []
        if "m" in flags or "--move" in args:
            reasons += [scope.written(path, delete=True) for path in paths[1:]]
        return _first(reasons)
    if name == "patch":
        where = _option_value(args, "-d", "--directory")
        reasons = [scope.written(path) for path in paths[:1]] + ([scope.written(where)] if where else [])
        return _first(reasons) or (MSG_WORKTREE if scope.locked else None)
    return None


def _check_find(args: list, cmd: Command, scope: Scope, depth: int):
    found, actions = find_parts(args)
    for action in actions:
        if action[0] == "delete":
            reason = scope.found_reason(found)
        elif action[0] == "write":
            reason = scope.written(action[1])
        else:  # -exec: 見つかったファイル（{}）に対して実行されるコマンドを調べる
            mark = scope.mark(found)
            words = [word.replace("{}", mark) for word in action[1]]
            reason = _check_words(words, cmd, scope, depth + 1, None, {})
        if reason:
            return reason
    return None


def _check_git(args: list, scope: Scope):
    scope = scope.child()  # `git -C dir` での移動を、後ろのコマンドに持ち越さない
    rest = list(args)
    while rest and rest[0].startswith("-"):
        if rest[0] == "-C" and len(rest) > 1:
            scope.chdir(rest[1])
            if scope.sure is not None:
                scope.dirs = list(scope.sure)
        rest = rest[2:] if rest[0] in ("-C", "-c") else rest[1:]
    if not rest:
        return None
    sub, rest = rest[0], rest[1:]
    if sub == "clean":
        return MSG_CLEAN if ("x" in _flags(rest) or "X" in _flags(rest)) else None
    staged = "--staged" in rest or "S" in _flags(rest)
    index_only = "--cached" in rest or (staged and not ("--worktree" in rest or "W" in _flags(rest)))
    if sub in ("checkout", "restore", "rm", "mv") and not index_only:
        for path in _paths(rest):  # `git checkout -- .` のように、フォルダごと書き戻す指定も見る
            rel = scope.kept_hit(path, delete=True)
            if rel:
                return scope.why(rel)
    if not scope.locked:
        return None
    if sub == "reset" and any(arg in ("--hard", "--merge", "--keep") for arg in rest):
        return MSG_WORKTREE
    if sub in ("checkout", "switch") and (
        "f" in _flags(rest) or any(a in ("--force", "--discard-changes") for a in rest)
    ):
        return MSG_WORKTREE
    if sub in ("apply", "am"):
        return MSG_WORKTREE
    return None


def _literals(code: str) -> list:
    return [match.group(2) for match in STRING.finditer(code)]


def _py_name(node) -> str:
    """呼び出している関数の名前（`os.path.join` のようにドットでつないだ形。分からなければ空）。"""
    parts = []
    while isinstance(node, ast.Attribute):
        parts.append(node.attr)
        node = node.value
    if isinstance(node, ast.Name):
        parts.append(node.id)
        return ".".join(reversed(parts))
    return ""


def _py_text(node):
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    text = getattr(node, "s", None)  # 古い Python の文字列ノード
    return text if isinstance(text, str) else None


class PyValue:
    """Python の式が表すパス。text は1つに決まったときの値、parts は式に出てくる文字列、unknown は辿れない名前があったか。"""

    def __init__(self, text=None, parts=None, unknown=False, path=False) -> None:
        self.text = text
        self.parts = list(parts or ([] if text is None else [text]))
        self.unknown = unknown
        self.path = path  # Path(...) で作られた値か（.rename / .replace をファイルの操作とみなす根拠）


def _py_join(values: list, separator: str) -> PyValue:
    parts = [part for value in values for part in value.parts]
    unknown = any(value.unknown for value in values)
    path = any(value.path for value in values)
    if values and all(value.text is not None for value in values):
        if separator:
            text = values[0].text
            for value in values[1:]:
                text = value.text if value.text.startswith("/") else text.rstrip("/") + separator + value.text
        else:
            text = "".join(value.text for value in values)
        return PyValue(text, parts, unknown, path)
    return PyValue(None, parts, unknown, path)


def _py_value(node, assigned: dict, depth: int = 0) -> PyValue:
    """式を、分かる範囲でパスの文字列にする（変数は代入を辿る。分からない部分は unknown にする）。"""
    text = _py_text(node)
    if text is not None:
        return PyValue(text)
    if depth > MAX_DEPTH:
        return PyValue(unknown=True)
    if isinstance(node, ast.JoinedStr):  # f"…{x}…"
        pieces = []
        for value in node.values:
            inner = value.value if isinstance(value, ast.FormattedValue) else value
            pieces.append(_py_value(inner, assigned, depth + 1))
        return _py_join(pieces, "")
    if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Div, ast.Add)):
        sides = [_py_value(node.left, assigned, depth + 1), _py_value(node.right, assigned, depth + 1)]
        joined = _py_join(sides, "/" if isinstance(node.op, ast.Div) else "")
        joined.path = joined.path or isinstance(node.op, ast.Div)
        return joined
    if isinstance(node, ast.Name):
        values = [_py_value(value, assigned, depth + 1) for value in assigned.get(node.id, [])]
        if len(values) == 1:
            return values[0]
        # 代入が無い（関数の引数など）か、複数ある。出てくる文字列すべてを候補にする
        unknown = not values or any(value.unknown for value in values)
        return PyValue(None, [part for value in values for part in value.parts], unknown, any(v.path for v in values))
    if isinstance(node, ast.Call):
        name = _py_name(node.func)
        arguments = [_py_value(arg, assigned, depth + 1) for arg in node.args]
        if name in PY_PATH_CALLS:
            joined = _py_join(arguments, "/") if arguments else PyValue(".")
            joined.path = joined.path or "Path" in name
            return joined
        if name in ("os.path.join", "join"):
            return _py_join(arguments, "/")
        if name in ("glob.glob", "glob.iglob", "glob", "iglob") and arguments:
            return arguments[0]  # パターンそのものが、列挙されるパス
        if name in ("os.listdir", "os.scandir", "listdir", "scandir"):
            return _py_join((arguments or [PyValue(".")])[:1] + [PyValue("*")], "/")
        if isinstance(node.func, ast.Attribute):
            receiver = _py_value(node.func.value, assigned, depth + 1)
            if node.func.attr == "joinpath":
                return _py_join([receiver] + arguments, "/")
            if node.func.attr in ("glob", "rglob", "iterdir"):  # Path("x").glob("*.csv") が列挙するパス
                middle = [PyValue("**")] if node.func.attr == "rglob" else []
                joined = _py_join([receiver] + middle + (arguments[:1] or [PyValue("*")]), "/")
                joined.path = True
                return joined
            if node.func.attr in ("resolve", "absolute", "expanduser"):
                return receiver
            parts = receiver.parts + [part for value in arguments for part in value.parts]
            # with_name などはパスを返す。read_text などの戻り値は、もうパスではない
            return PyValue(None, parts, True, receiver.path and node.func.attr.startswith("with_"))
        return PyValue(None, [part for value in arguments for part in value.parts], True)
    if isinstance(node, ast.Attribute):
        receiver = _py_value(node.value, assigned, depth + 1)
        if node.attr == "parent" and receiver.text is not None:
            return PyValue(os.path.dirname(receiver.text.rstrip("/")) or ".", receiver.parts, receiver.unknown, True)
        return PyValue(None, receiver.parts, True, receiver.path)
    if isinstance(node, ast.Subscript):
        return PyValue(None, _py_value(node.value, assigned, depth + 1).parts, True)
    return PyValue(unknown=True)


def _py_assignments(tree) -> dict:
    """変数名 → 代入された式の並び（`p = Path("x")`、`for p in …`。`with open(…) as f` の f は対象外）。"""
    assigned = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    assigned.setdefault(target.id, []).append(node.value)
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name) and node.value is not None:
            assigned.setdefault(node.target.id, []).append(node.value)
        elif isinstance(node, getattr(ast, "NamedExpr", ())) and isinstance(node.target, ast.Name):
            assigned.setdefault(node.target.id, []).append(node.value)
        elif isinstance(node, (ast.For, ast.comprehension)) and isinstance(node.target, ast.Name):
            # `for name in ["input", "tmp"]` は要素を1つずつ、`for p in Path("input").glob("*")` は式そのものを候補にする
            elements = node.iter.elts if isinstance(node.iter, (ast.List, ast.Tuple, ast.Set)) else [node.iter]
            assigned.setdefault(node.target.id, []).extend(elements)
    return assigned


def _py_targets(tree, assigned: dict):
    """コードの中で、消す・動かす・書き込む対象になっている式を集める。

    戻り値: ([(式の値 PyValue, 消す操作か), ...], [シェルで実行される文字列, ...])
    """
    targets, shell = [], []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        name = _py_name(node.func)
        method = node.func.attr if isinstance(node.func, ast.Attribute) else ""
        args = list(node.args)
        keywords = {keyword.arg: keyword.value for keyword in node.keywords if keyword.arg}
        if name in PY_SHELL and args:
            first = args[0]
            if isinstance(first, (ast.List, ast.Tuple)):
                words = [_py_value(element, assigned) for element in first.elts]
                shell.append(" ".join(word.text if word.text is not None else "?" for word in words))
            else:
                value = _py_value(first, assigned)
                # 値の分からない部分は `?` でつないだ形でも見る（f"kaggle competitions {verb} …"）
                shell += [value.text] if value.text is not None else value.parts + ["?".join(value.parts)]
        elif name in PY_DELETE and args:
            targets.append((_py_value(args[0], assigned), True))
        elif name in PY_MOVE and len(args) >= 2:
            targets += [(_py_value(args[0], assigned), True), (_py_value(args[1], assigned), False)]
        elif name in PY_COPY and len(args) >= 2:
            targets.append((_py_value(args[1], assigned), name.endswith("copytree")))
        elif name == "open" or method == "open":
            mode = args[1] if name == "open" and len(args) > 1 else (args[0] if method == "open" and args else None)
            mode = _py_text(keywords.get("mode", mode)) or ""
            if any(letter in mode for letter in "wax+"):
                where = args[0] if name == "open" and args else getattr(node.func, "value", None)
                if where is not None:
                    targets.append((_py_value(where, assigned), False))
        elif method in PY_RECEIVER_WRITE or method in PY_RECEIVER_DELETE:
            targets.append((_py_value(node.func.value, assigned), method in PY_RECEIVER_DELETE))
        elif method in PY_RECEIVER_MOVE:
            receiver = _py_value(node.func.value, assigned)
            if receiver.path:  # パスに対する rename / replace だけ（文字列の replace や表の rename は数えない）
                targets.append((receiver, True))
                targets += [(_py_value(arg, assigned), False) for arg in args[:1]]
        elif method in PY_ARGUMENT_WRITE:
            # json.dump(値, ファイル) の1つ目は書き込む値で、書き込み先ではない
            for arg in (args[1:] or args if method == "dump" else args) + list(keywords.values()):
                if isinstance(arg, ast.Call) and _py_name(arg.func) == "open":
                    continue  # 開いた先のパスは、open の呼び出しとして別に見る
                value = _py_value(arg, assigned)
                if value.text is not None or value.parts:
                    targets.append((value, False))
                elif value.unknown and isinstance(arg, (ast.Name, ast.Attribute, ast.BinOp, ast.JoinedStr, ast.Call)):
                    targets.append((value, False))
    return targets, shell


def _check_python(code: str, scope: Scope, depth: int):
    """Python のコードを構文木で読み、書き込み先を式の単位で判定する。読めなければ SyntaxError を送出する。"""
    tree = ast.parse(code)
    assigned = _py_assignments(tree)
    targets, shell = _py_targets(tree, assigned)
    for text in shell:  # os.system や subprocess で実行されるコマンド
        reason = analyze(text, scope.child(), depth + 1)
        if reason:
            return reason
    unknown = False
    for value, delete in targets:
        if value.text is not None:
            reason = scope.written(value.text, delete)
        else:  # 1つのパスに決まらない。式に出てくる文字列を、それぞれパスとして見る
            reason = _first(scope.written(part) for part in value.parts if part and "\n" not in part)
        if reason:
            return reason
        unknown = unknown or value.unknown
    if unknown:
        # 書き込み先を辿れなかった（関数の引数や設定の値など）。コードが凍結中の評価器やガードレールのパスを
        # 名指ししているなら、それを書き換えている可能性が高いので確認する（台帳や送信ツールは、読むだけのことも多いので除く）
        for node in ast.walk(tree):
            text = _py_text(node)
            if text and "\n" not in text and len(text) < 300 and not GLOB_CHARS.search(text):
                rel = scope.kept_hit(text)
                if rel and (rel not in scope.guarded or rel.startswith(".claude/")):
                    return scope.why(rel)
    return None


def _check_code(code: str, scope: Scope, depth: int, python: bool = False):
    """インタプリタに渡したコードが、外へ送るか、input/ や守っているファイルに書き込みそうか。"""
    tool = TOOL_IN_CODE.search(code, 0, max(code.rfind("--execute"), 0))
    if tool:
        return MSG_SUBMIT if tool.group(1) == "submit" else MSG_PUSH
    if LOOP_IN_CODE.search(code):
        return MSG_LOOP
    api = _check_api(code)
    if api:
        return api
    if python:
        try:
            return _check_python(code, scope, depth)
        except (SyntaxError, ValueError):
            pass  # シェルの変数が埋め込まれているなど、Python として読めない。下の粗い見かたに切り替える
    literals = _literals(code)
    if SHELL_OUT.search(code):  # コードの中からシェルのコマンドを実行している
        for text in literals + [" ".join(literals)]:
            reason = analyze(text, scope.child(), depth + 1)
            if reason:
                return reason
    calls = len(WRITE_CALL.findall(code))
    tied = []
    for pattern, groups in WRITE_TARGETS:
        for match in pattern.finditer(code):
            tied += [(match.group(index), delete) for index, delete in groups]
    reason = _first(scope.written(path, delete) for path, delete in tied)
    if reason or len(tied) >= calls:
        return reason
    # 書き込み先を文字列から読み取れない呼び出しがある。読むだけの呼び出しに渡された文字列を除いて、
    # コードに出てくる文字列を書き込み先の候補として見る
    read_only = {match.group(2) for match in READ_ARGUMENT.finditer(code)}
    pool = [text for text in literals if text and "\n" not in text and text not in read_only]
    return _first(scope.written(path) for path in pool)


def _interpreter_parts(name: str, rest: list):
    """インタプリタの引数を (コードの並び, モジュール名, スクリプトのパス, 残りの引数) に分ける。"""
    python = name.startswith(("python", "pypy"))
    code_letters = "c" if python else ("ep" if name == "node" else ("eE" if name == "perl" else "e"))
    value_letters = "WX" if python else ("I" if name == "perl" else "rIE" if name == "ruby" else "r")
    codes, module = [], None
    i = 0
    while i < len(rest):
        arg = rest[i]
        if arg in ("-", "--"):
            break
        if not arg.startswith("-"):
            # コードを -e で渡したあとの引数は、スクリプトではなくデータのファイル
            return (codes, module, None, rest[i:]) if codes else (codes, module, arg, rest[i + 1 :])
        if arg.startswith("--"):
            i += 1
            continue
        letters = arg[1:]
        for pos, ch in enumerate(letters):
            attached = letters[pos + 1 :]
            if ch in code_letters:
                codes.append(attached or (rest[i + 1] if i + 1 < len(rest) else ""))
                if not attached:
                    i += 1
                if python:  # python は -c のあとをすべてコードへの引数として渡す
                    return codes, module, None, rest[i + 1 :]
                break
            if ch == "m" and python:
                module = attached or (rest[i + 1] if i + 1 < len(rest) else "")
                return codes, module, None, rest[i + (1 if attached else 2) :]
            if ch in value_letters:  # 値を取るオプション。残りの文字か次の引数が値
                if not attached:
                    i += 1
                break
            if ch in "Mm" and name == "perl":
                break  # -MModule。残りの文字はモジュール名
        i += 1
    return codes, module, None, []


def _check_interpreter(name: str, rest: list, cmd: Command, scope: Scope, depth: int, stdin_text: list):
    """(知っているコードか, 理由) を返す。中身の分からないモジュールとスクリプトは OPAQUE。"""
    python = name.startswith(("python", "pypy"))
    codes, module, script, after = _interpreter_parts(name, rest)
    if module:
        if module in ("kaggle", "kaggle.cli"):
            return True, _check_kaggle(after)
        if module.startswith("huggingface_hub."):
            return True, _check_hf(after)
        for tool in TOOL_NAMES:
            if module == "tools." + tool:
                return True, _check_tool(tool, after)
        return OPAQUE, None
    if script:
        for tool in TOOL_NAMES:  # `cd tools && python submit.py --execute` のように、場所を移ってから起動した場合
            wanted = [os.path.join(root, "tools", tool + ".py") for root in scope.roots]
            if any(scope.fold(form) in map(scope.fold, wanted) for form in scope.forms(scope.expand(script))):
                return True, _check_tool(tool, after)
        body = _script_body(script, scope)
        return (OPAQUE, None) if body is None else (True, _check_code(body, scope, depth, python))
    if not codes:
        codes = stdin_text  # 標準入力から読むコード（ヒアドキュメントなど）
    reasons = [_check_code(code, scope, depth, python) for code in codes]
    if name == "perl" and _in_place(name, rest):
        reasons.append(_check_files(name, rest, scope, depth))
    return True, _first(reasons)


def _script_body(path: str, scope: Scope):
    """同じコマンドの中でヒアドキュメントから書き出したスクリプトなら、その中身。"""
    for form in scope.forms(scope.expand(path)):
        if form in scope.scripts:
            return scope.scripts[form]
    return None


def _shell_options(rest: list):
    """シェルの引数を (短いオプションの文字, 残りの引数) に分ける。オプションは、スクリプト名の前にあるものだけ。"""
    letters = ""
    i = 0
    while i < len(rest) and rest[i][:1] in ("-", "+") and len(rest[i]) > 1:
        arg = rest[i]
        i += 1
        if arg == "--":
            break
        if arg.startswith("--"):
            i += arg in SHELL_VALUE_OPTIONS
            continue
        letters += arg[1:] if arg[0] == "-" else ""
        i += arg[-1] in "oO"  # `-euo pipefail`、`-O extglob`
    return letters, rest[i:]


def _shell_texts(name: str, rest: list, scope: Scope, stdin_text: list):
    """シェルなどが文字列として実行するコマンドの一覧 [(文字列, 位置引数の並び), ...]。スクリプトの中身が分からなければ None。"""
    if name == "eval":
        return [(" ".join(rest), [])]
    if name in STDIN_RUNNERS:
        return [(text, []) for text in stdin_text]
    if name not in SHELLS:  # su・script・runuser・flock。-c は、利用者名などの後ろにも書ける
        found = [(i, match.group(1)) for i, match in enumerate(map(COMMAND_OPTION.match, rest)) if match]
        # `-c'cmd'` や `--command=cmd` のように、値がつながっていることもある
        return [
            (value, rest[i + 1 :]) if value else ("".join(rest[i + 1 : i + 2]), rest[i + 2 :]) for i, value in found
        ]
    letters, operands = _shell_options(rest)
    if "c" in letters:
        return [(operands[0], operands[1:])] if operands else []
    if operands and operands[0] != "-" and "s" not in letters:  # `bash -s -- 引数` は、標準入力から読む
        body = _script_body(operands[0], scope)
        return None if body is None else [(body, operands)]
    return [(text, []) for text in stdin_text]  # スクリプトの指定が無ければ、標準入力を実行する


def _fill(rest: list, mark: str, name: str) -> list:
    """xargs / parallel の引数に、上流から来るファイルの目印を入れる（置き換え文字があればそこへ、無ければ末尾へ）。"""
    replace = "{}" if name == "parallel" else None
    defined = -1  # 置き換え文字を決めている引数の位置（そこは置き換えない）
    for i, arg in enumerate(rest):
        if arg == "-I" and i + 1 < len(rest):
            replace, defined = rest[i + 1], i + 1
        elif arg.startswith("-I") and len(arg) > 2:
            replace, defined = arg[2:], i
        elif arg in ("-i", "--replace"):
            replace = "{}"
        elif arg.startswith("-i") and len(arg) > 2:
            replace, defined = arg[2:], i
        elif arg.startswith("--replace="):
            replace, defined = arg[len("--replace=") :], i
    if replace and any(replace in arg for i, arg in enumerate(rest) if i != defined):
        return [arg if i == defined else arg.replace(replace, mark) for i, arg in enumerate(rest)]
    return list(rest) + [mark]


def _named(token: str, scope: Scope) -> str:
    """`$(which kaggle)` や `${KAGGLE:-kaggle}` のように、名前がその場に書いてあるコマンドならその名前。"""
    match = PLACEHOLDER.search(token)
    entry = scope.registry[int(match.group(1))] if match and int(match.group(1)) < len(scope.registry) else None
    if isinstance(entry, str) and match.end() == len(token):
        found = WHICH.search(entry)
    else:
        found = DEFAULTED.match(token)
    # 既定値が読むだけのコマンドでも、変数に別のコマンドが入っているかもしれない
    return found.group(1) if found and _base(found.group(1)) not in READ_ONLY else token


def _reads_stdin(rest: list) -> bool:
    """ssh に実行するコマンドが渡されていない（標準入力が、接続先のシェルで実行される）か。"""
    words = [
        arg for i, arg in enumerate(rest) if not arg.startswith("-") and not (i and SSH_VALUE_OPTION.match(rest[i - 1]))
    ]
    return len(words) <= 1


def _check_one(argv: list, i: int, cmd: Command, scope: Scope, depth: int, env: dict, stdin_text: list, at_head, sends):
    """argv[i] をコマンドの名前とみなして判定し、(知っているコマンドか, 理由) を返す（スクリプトの起動では OPAQUE も返す）。

    at_head はその単語が確かにコマンドの位置にあるか。sends=True なら外へ送るコマンドだけを見て、ファイルの操作は見ない。
    """
    token = argv[i]
    named = _named(token, scope)
    name = _base(named)
    tool = TOOL.search(token)
    if tool:
        return True, _check_tool(tool.group(1), argv[i + 1 :])
    if at_head and scope.scripts:  # 書き出したばかりのスクリプトを、`./run.sh` や `source run.sh` で実行する
        body = _script_body(argv[i + 1] if name in ("source", ".") and i + 1 < len(argv) else token, scope)
        if body is not None:
            return True, analyze(body, scope.child(), depth + 1) or scan(body)
    if _overrides(token):
        return True, MSG_OVERRIDE
    if name in KAGGLE_NAMES:
        if at_head or _kaggle_call(_near(argv, i + 1)) is not None:
            reason = _check_kaggle(argv[i + 1 :])
            package = reason == MSG_KAGGLE_UNKNOWN and INSTALLERS.intersection(argv[:i])
            return True, None if package else reason
        return False, None  # `docker compose run kaggle …` のように、kaggle が別の意味で出てきた
    if name in HF_COMMANDS:
        return False, _hf_write(_near(argv, i + 1)) and _check_hf(argv[i + 1 :])
    if name in AGENTS:
        reason = _check_agent(argv[i + 1 :])
        if name == "codex" and not reason:  # Codex にはこのフックが効かず、サンドボックスの設定も分からない
            reason = scan(_codex_text(argv[i + 1 :], stdin_text, scope), prose=True)
        return True, reason
    if name in ("make", "gmake"):
        passed = {key: scope.variables[key] for key in MAKE_ARG_VARIABLES if key in scope.variables}
        passed.update(env)
        return True, _check_make(argv[i + 1 :], passed)
    if INTERPRETERS.match(name):
        return _check_interpreter(name, argv[i + 1 :], cmd, scope, depth, stdin_text)
    if name in SHELLS or name in STDIN_RUNNERS or name in ("eval", "su", "script", "runuser", "flock"):
        texts = _shell_texts(name, argv[i + 1 :], scope, stdin_text)
        if texts is None:
            return False, None  # 中身の分からないスクリプト。`docker run …` のような知らないコマンドと同じに扱う
        for text, positional in texts:
            inner = scope.child()
            for index, value in enumerate(positional):
                inner.variables[str(index)] = value
            inner.variables["@"] = inner.variables["*"] = " ".join(positional[1:])
            reason = analyze(text, inner, depth + 1)
            if reason:
                return True, reason
        return name in SHELLS or name == "eval", None
    if name == "ssh" and _reads_stdin(argv[i + 1 :]):
        return False, scan("\n".join(stdin_text))  # 接続先のパスは追わないので、送信のコマンドだけを探す
    if name in ("chmod", "chown"):
        # 実行できない・読めないフックは働かない
        hits = [scope.kept_hit(path, delete=True) for path in _paths(argv[i + 1 :])]
        return True, MSG_GUARDRAIL if any((rel or "").startswith(".claude/") for rel in hits) else None
    if name in READ_ONLY:
        return True, None
    if _unresolved(named):
        return False, _kaggle_write(_near(argv, i + 1))
    if sends:
        return False, None
    if name == "git":
        return True, _check_git(argv[i + 1 :], scope)
    if name == "find":
        return True, _check_find(argv[i + 1 :], cmd, scope, depth)
    if name in FILE_COMMANDS:
        return True, _check_files(name, argv[i + 1 :], scope, depth)
    return False, None


def _check_words(argv: list, cmd: Command, scope: Scope, depth: int, stdin, env: dict, stdin_text=None):
    """単語の並びを先頭から見て、何のコマンドかを決めて判定する。"""
    i = 0
    wrapped = False  # 知らない単語の後ろか（`docker run …`、`conda run -n test …`）
    settled = False  # 知っているコマンドが見つかったか。それでも、イメージや環境の名前だったときに備えて送信だけは探す
    while i < len(argv):
        name = _base(argv[i])
        if name in ("xargs", "parallel"):
            filled = _fill(argv[i + 1 :], scope.mark(stdin), name)
            if name == "parallel":  # `parallel 'gzip {}'` のように、コマンドを1つの文字列で渡した形
                filled = [word for arg in filled for word in (arg.split() if " " in arg else [arg])]
            argv = argv[: i + 1] + filled
            i += 1
            continue
        if name == "run_bg.sh" and argv[i + 1 : i + 2] == ["start"]:
            # tools/run_bg.sh start <名前> [--] <コマンド…>。外すのは名前の直後の `--` だけ（後ろの `--` はコマンド自身のもの）
            argv = argv[i + 4 :] if argv[i + 3 : i + 4] == ["--"] else argv[i + 3 :]
            i, wrapped, settled = 0, False, False
            continue
        if name == "watch":
            i += 1
            while i < len(argv) and argv[i].startswith("-"):  # watch 自身のオプション。後ろのオプションはコマンドのもの
                i += 2 if argv[i] in ("-n", "--interval", "-q", "--equexit") else 1
            # 既定では空白でつないでシェルに渡り、-x なら引数のまま実行される。両方の読み方で見る
            argv = argv[i:]
            reason = analyze(" ".join(argv), scope.child(), depth + 1)
            if reason:
                return reason
            i, wrapped, settled = 0, False, False
            continue
        value = i > 0 and argv[i - 1].startswith("-")  # 直前のオプションの値かもしれない（`-s test`）
        at_head = not (wrapped or value)
        known, reason = _check_one(argv, i, cmd, scope, depth, env, stdin_text or [], at_head, settled)
        if reason or (known is True and at_head):
            return reason
        if known and (not (wrapped and value) or name in SHELLS or INTERPRETERS.match(name)):
            settled = True
        wrapped = wrapped or not (value or name in WRAPPERS or argv[i].startswith("-") or ASSIGNMENT.match(argv[i]))
        i += 1
    if settled:
        return None
    # 知っているコマンドが無かった。引用符で包んで渡された文字列の中に、送信のコマンドが無いかを探す
    return scan("\n".join(token for token in argv if SPACED.search(token)))


def _bind(argv: list, scope: Scope, stdin):
    """代入・for・read を読んで変数を覚える。(残りの引数の並び, このコマンドにだけ渡る環境変数) を返す。"""
    assigned = []
    while argv:
        match = ASSIGNMENT.match(argv[0])
        if match is None:
            break
        assigned.append(match.groups())
        argv = argv[1:]
    env = {}
    if argv and argv[0] in ASSIGNING:
        assigned += [match.groups() for match in map(ASSIGNMENT.match, argv[1:]) if match]
        argv = []
    if argv:  # `X=1 cmd` の形。その cmd にだけ渡る（後ろのコマンドの展開には効かない）
        env = {name: scope.expand(value) for name, value in assigned}
    else:
        for name, value in assigned:
            scope.variables[name] = scope.expand(value)
    if len(argv) >= 3 and argv[0] == "for" and argv[2] == "in":
        scope.variables[argv[1]] = scope.mark(Found([scope.expand(item) for item in argv[3:]], exact=True))
    reader = _strip_leading(argv)
    if reader[:1] == ["read"]:
        for name in _paths(reader[1:]):
            scope.variables[name] = scope.mark(stdin)
    return argv, env


def _stdin(cmd: Command, pipeline: list, loop_end, scope: Scope):
    """このコマンドの標準入力に流れてくるものを返す: (ファイルの集まり, 文字列の並び)。"""
    found, texts = None, list(cmd.heredocs) + list(cmd.herestrings)
    if cmd.op in ("|", "|&") and pipeline:
        first = pipeline[0]
        found = lister(first.argv, scope)
        head = _strip_leading(first.argv)
        if head[:1] in (["echo"], ["printf"]):
            texts.append(" ".join(_paths(head[1:])))
        texts += list(first.heredocs) + list(first.herestrings)
    for source in list(cmd.sources) + (list(loop_end.sources) if loop_end is not None else []):
        if "\x00" in source:  # `done < <(find …)` のような、プロセス置換からの入力
            found = found or scope.found_for(source)
    return found, texts


def _check_command(cmd: Command, scope: Scope, depth: int, pipeline: list, loop_end):
    # 単語の中に入っていたコマンド置換（`$(…)`、バッククォート、プロセス置換）を先に調べる
    for word in cmd.argv + cmd.targets + cmd.sources + cmd.herestrings + cmd.expansions:
        for match in PLACEHOLDER.finditer(word):
            index = int(match.group(1))
            entry = scope.registry[index] if index < len(scope.registry) else None
            if isinstance(entry, str) and index not in scope.checked:
                scope.checked.add(index)
                reason = analyze(entry, scope.child(), depth + 1)
                if reason:
                    return reason

    for target in cmd.targets:  # > や >> の宛先
        reason = scope.written(target)
        if reason:
            return reason
    written = "\n".join(cmd.heredocs)
    if not written and _strip_leading(cmd.argv)[:1] in (["echo"], ["printf"]):
        written = " ".join(_paths(_strip_leading(cmd.argv)[1:]))
    if written and cmd.targets:  # ヒアドキュメントや echo から書き出したファイル。あとで実行されたら中身を見る
        for target in cmd.targets:
            for form in scope.forms(scope.expand(target)):
                scope.scripts[form] = written

    stdin, stdin_text = _stdin(cmd, pipeline, loop_end, scope)
    argv, env = _bind(list(cmd.argv), scope, stdin)
    if any(_overrides(ALLOW_ENV + "=" + values[ALLOW_ENV]) for values in (env, scope.variables) if ALLOW_ENV in values):
        return MSG_OVERRIDE
    head = _strip_leading(argv)
    if head[:1] == ["alias"]:
        scope.aliases.update(match.groups() for match in map(ASSIGNMENT.match, head[1:]) if match)
    elif head and head[0] in scope.aliases:
        argv = scope.aliases[head[0]].split() + head[1:]
    if head[:1] in (["cd"], ["pushd"], ["popd"]):
        where = [arg for arg in head[1:] if not arg.startswith("-") or arg == "-"]
        if head[0] == "popd":
            if scope.stack:
                scope.dirs, scope.sure = scope.stack.pop(), None
        else:
            if head[0] == "pushd":
                scope.stack.append(list(scope.dirs))
            scope.chdir(where[0] if where else "~")
        return None

    # 値の分かる変数は展開してから見る（`T=submit-execute; make $T`、`CMD='kaggle … submit'; $CMD`）。
    # 引用符なしの展開は空白で分かれるので、分けた形でも見る（引用符の有無はここでは分からない）
    whole = [scope.expand(token) for token in argv]
    pieces = []
    for index, after in enumerate(whole):
        pieces += after.split() if after != argv[index] and len(after.split()) > 1 else [after]
    for words in [whole] if pieces == whole else [whole, pieces]:
        reason = _check_words(words, cmd, scope, depth, stdin, env, stdin_text)
        if reason:
            return reason
    return None


def _match_loops(commands: list) -> dict:
    """while / until / for の位置 → 対応する done のコマンド（`done < <(…)` の入力を読むため）。"""
    stack, out = [], {}
    for index, cmd in enumerate(commands):
        if isinstance(cmd, str) or not cmd.argv:
            continue
        if cmd.argv[0] in ("while", "until", "for"):
            stack.append(index)
        elif cmd.argv[0] == "done" and stack:
            out[stack.pop()] = cmd
    return out


def _run(commands: list, scope: Scope, depth: int):
    saved = []  # 括弧（サブシェル）に入る前のディレクトリの候補
    pipeline = []  # いまのパイプラインで、ここまでに出てきたコマンド
    loops = _match_loops(commands)
    for index, cmd in enumerate(commands):
        if cmd == "(":
            saved.append((list(scope.dirs), list(scope.stack)))
            scope.sure = None
            continue
        if cmd == ")":
            if saved:  # サブシェルの中での cd は、外には残らない
                scope.dirs, scope.stack = saved.pop()
            scope.sure = None
            continue
        if cmd.op not in ("|", "|&"):
            pipeline = []
        if cmd.op != "&&":
            scope.sure = None  # `cd X && …` の続きでなければ、cd が失敗していた場合も考える
        try:
            reason = _check_command(cmd, scope, depth, pipeline, loops.get(index))
        except Exception:  # 1つのコマンドを読めなくても、粗い照合だけはして、残りのコマンドも調べる
            reason = scan("\n".join([" ".join(cmd.argv)] + cmd.heredocs + cmd.herestrings))
        if reason:
            return reason
        pipeline.append(cmd)
    return None


def analyze(text: str, scope: Scope, depth: int):
    if not text:
        return None
    if depth > MAX_DEPTH:
        return scan(text)
    items, unclosed = lex(text, scope.registry)
    reason = _run(group(items), scope, depth)
    if reason is None and unclosed and "\n" in text:
        # 引用符が閉じていない。後ろの行が文字列の中身として読み飛ばされないよう、行ごとにも見る
        for line in text.split("\n"):
            items, _ = lex(line, scope.registry)
            reason = _run(group(items), scope.child(), depth + 1)
            if reason:
                break
    return scan(text) if reason is None and unclosed else reason


def decide(command: str, frozen=None, root=None, cwd=None):
    """確認が必要なら理由を返す。不要なら None。

    frozen は凍結中のファイル（ルートからの相対パス）。root と cwd を省くと、
    プロジェクトのルートをいまのディレクトリとして判定する。
    """
    root = str(root) if root else project_root()
    scope = Scope(root, str(cwd) if cwd else root, list(frozen or []))
    return analyze(command, scope, 0)


class OutOfTime(BaseException):
    """解析が TIME_LIMIT 秒を超えた（途中の `except Exception` で握りつぶされないよう BaseException にする）。"""


def _expire(signum, frame) -> None:
    raise OutOfTime


def _strings(value) -> list:
    """JSON の値に含まれる文字列（入れ子の中も）。"""
    if isinstance(value, dict):
        value = list(value.values())
    if isinstance(value, list):
        return [text for item in value for text in _strings(item)]
    return [value] if isinstance(value, str) else []


def judge(raw: str):
    """フックに渡された JSON を読んで判定する。想定した形でなければ例外を出す。"""
    payload = json.loads(raw)
    if str(payload.get("tool_name", "")).startswith(CODEX_TOOLS):  # シェルの `codex exec …` と同じ検査をする
        texts = _strings(payload["tool_input"])
        return _check_agent(texts) or scan("\n".join(texts), prose=True)
    command = payload["tool_input"].get("command", "")
    if not isinstance(command, str):
        raise TypeError("command")
    if not command:
        # コマンドが空。入力の形が変わって別のキーに入っているかもしれないので、入力全体から送信のコマンドを探す
        return scan(raw)
    root = project_root()
    return decide(command, frozen_files(root), root, payload.get("cwd") or None)


def main() -> int:
    raw = sys.stdin.buffer.read().decode("utf-8", "replace")
    timer = hasattr(signal, "setitimer")  # Windows には無い
    try:
        if timer:
            signal.signal(signal.SIGALRM, _expire)
            signal.setitimer(signal.ITIMER_REAL, TIME_LIMIT)
        try:
            reason = judge(raw)
        finally:
            if timer:
                signal.setitimer(signal.ITIMER_REAL, 0)
    except (Exception, OutOfTime) as exc:
        # フックの不具合で無関係なコマンドは止めない。ただし、入力に送信のコマンドらしい並びがあれば確認する
        sys.stderr.write(f"guard_bash: could not decide ({type(exc).__name__})\n")
        reason = scan(raw, prose=CODEX_TOOLS in raw)
    if reason is None:
        return 0
    output = {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "ask",
            "permissionDecisionReason": reason,
        }
    }
    # ロケールが C でも落ちないよう、日本語は \uXXXX の形で出す（JSON として読めば元に戻る）
    print(json.dumps(output, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
