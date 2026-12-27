#!/usr/bin/env python3
"""PreToolUse フック（Bash）: 取り消せない操作の前に、人の確認を挟む。

設計ドキュメント: docs/agentic_kaggle.md（「ガードレール」）
関連: .claude/settings.json（登録）, .claude/hooks/protect_paths.py（ファイル編集側）,
      tools/submit.py, tools/push_kaggle.py, tools/upload_model.py, Makefile, tests/test_hooks.py

確認を求めるもの（ask）:
  - Kaggle への提出            1日の提出枠を使い、取り消せない
  - Kaggle へのアップロード     Dataset / ノートブック / モデルの作成・更新・削除
  - 評価器の再凍結、fold の作り直し   過去の CV と比較できなくなる
  - input/ の生データを消す・書き換えるコマンド
  - 凍結中の評価器ファイルをシェルから書き換えるコマンド

dry-run（tools.submit を --execute なしで実行、など）と、読むだけのコマンドは確認なしで通す。

判定のしかた:
  コマンドを「; && || | 改行」で区切った単純なコマンドの列にし、引用符を外した引数の並びで見る
  （行継続、`cd` での移動、`bash -c "…"` と `$(…)` の中身も追う）。文字列の部分一致ではなく
  引数の単位で見るので、`2>/dev/null` や `docker run --rm` のような無関係な記号では止まらない。
  変数展開やスクリプトの中身までは追えないので、完全ではない。すり抜けた変更は
  `make verify`（ハッシュの照合）と提出台帳で検出する。
標準ライブラリだけで動く（古い Python 3 でも動く書き方にしてある）。想定外のエラーでは何もせず通す。
"""

from __future__ import annotations

import fnmatch
import json
import os
import re
import sys
from pathlib import Path

LOCK_FILE = "competition/evaluator.lock.json"

MSG_SUBMIT = (
    "Kaggle への提出です。1日の提出枠を1つ使い、取り消せません。事前検査（make submit）の結果を確認しましたか。"
)
MSG_UPLOAD = "Kaggle へのアップロードです（Dataset / ノートブック）。送る内容と公開範囲を確認してください。"
MSG_KAGGLE_WRITE = "Kaggle 上のデータを作成・更新・削除するコマンドです。内容を確認してください。"
MSG_PUSH = "Kaggle へのアップロードです（コードまたは推論ノートブック）。dry-run の表示内容を確認しましたか。"
MSG_MODEL = "学習済みモデルを Kaggle Dataset としてアップロードします。dry-run で送るファイルを確認しましたか。"
MSG_REFREEZE = (
    "評価器の再凍結です。世代が上がり、これまでの CV とは比較できなくなります。評価器を直した理由は妥当ですか。"
)
MSG_FOLDS = "共有 fold を作り直します。過去の実験の OOF と比較・アンサンブルできなくなります。"
MSG_INPUT = "input/ の生データを変更・削除する可能性があるコマンドです。生データは読み取り専用として扱います。"
MSG_CLEAN = "git clean -x は Git 管理外のファイル（input/ の生データ、output/ の成果物と fold 表）も消します。"


def msg_frozen(rel: str) -> str:
    return (
        f"凍結中の評価器（{rel}）をシェルから書き換える可能性があるコマンドです。"
        "評価器は書き換えず、直す必要があるなら人に相談してください。"
    )


# kaggle CLI のうち、Kaggle 側に書き込むサブコマンド（2.2.6 の一覧から）。読むだけのもの
# （list / files / download / submissions / status / logs / output / pull / init など）は含めない
KAGGLE_WRITE_VERBS = {
    "create",
    "version",
    "push",
    "update",
    "delete",
    "upload",
    "publish",
    "launch",
    "host-add",
    "run",
    "--update",
}
TOOL = re.compile(r"(?:^|/)tools[./](submit|push_kaggle|upload_model|evaluator_lock|make_folds)(?:\.py)?$")
MAKE_EXECUTE_TARGETS = {
    "submit-execute": MSG_SUBMIT,
    "push-code-execute": MSG_PUSH,
    "push-kernel-execute": MSG_PUSH,
    "upload-model-execute": MSG_MODEL,
}
SHELLS = {"bash", "sh", "zsh", "dash", "ksh", "fish"}
# 取りこぼしに備えた粗い照合（引用符や変数の中に埋め込まれた提出コマンド）
RAW_SUBMIT = re.compile(
    r"\bkaggle\b[^\n;|&]*\b(competitions|c)\b[^\n;|&]*\bsubmit\b(?!-)"
    r"|\bcompetition_submit\w*\s*\("
    r"|\btools[./]submit\b[^\n;|&]*--execute\b"
)
# インタプリタの -c / -e に渡したコードが、ファイルに書き込みそうかどうか
WRITE_CALL = re.compile(
    r"open\([^)]*,\s*['\"][wax+]|write_text|write_bytes|\.to_(csv|parquet|pickle|feather|json)\("
    r"|unlink\(|rmtree\(|os\.remove\(|shutil\.(move|copy)|\.rename\(|truncate\("
)
INTERPRETERS = re.compile(r"^(python[\d.]*|perl|ruby|node)$")
GLOB_CHARS = re.compile(r"[*?\[]")

DELETE_COMMANDS = {"rm", "rmdir", "unlink", "shred", "truncate"}
COPY_COMMANDS = {"cp", "install", "ln", "rsync", "scp"}
GIT_REWRITE = {"checkout", "restore", "reset", "apply", "stash"}
FIND_ACTIONS = {"-delete", "-exec", "-execdir", "-ok", "-okdir"}
FIND_FILTERS = {"-name", "-iname", "-path", "-ipath", "-wholename", "-regex", "-iregex"}
OPERATOR_CHARS = ";&|()<>\n"


def project_root() -> Path:
    env = os.environ.get("CLAUDE_PROJECT_DIR")
    return Path(env).resolve() if env else Path(__file__).resolve().parents[2]


def frozen_files(root: Path) -> list:
    lock = root / LOCK_FILE
    if not lock.exists():
        return []
    try:
        return list(json.loads(lock.read_text(encoding="utf-8")).get("files", {}))
    except (OSError, ValueError):
        return []


# ---- コマンド文字列を、単純なコマンドの列にする ------------------------------------


def tokenize(command: str) -> list:
    """(文字列, 演算子か) の列にする。引用符は外す。例外は出さない。

    閉じていない引用符は、文字列の終わりまで続くものとして扱う。
    バッククォート（コマンド置換）はコマンドの区切りとして扱う。
    """
    text = command.replace("\\\n", "")  # 行継続（バックスラッシュ + 改行）はつなげる
    tokens = []
    buf = []
    started = False
    i, n = 0, len(text)

    def flush() -> None:
        nonlocal started
        if started:
            tokens.append(("".join(buf), False))
        del buf[:]
        started = False

    while i < n:
        ch = text[i]
        if ch == "\\" and i + 1 < n:
            buf.append(text[i + 1])
            started = True
            i += 2
        elif ch == "'":
            end = text.find("'", i + 1)
            end = n if end == -1 else end
            buf.append(text[i + 1 : end])
            started = True
            i = end + 1
        elif ch == '"':
            j = i + 1
            while j < n and text[j] != '"':
                if text[j] == "\\" and j + 1 < n:
                    j += 1
                buf.append(text[j])
                j += 1
            started = True
            i = j + 1
        elif ch == "`":
            flush()
            tokens.append((";", True))
            i += 1
        elif ch == "\n":
            flush()
            tokens.append(("\n", True))
            i += 1
        elif ch in OPERATOR_CHARS:
            if started and ch in "<>" and "".join(buf).isdigit():
                del buf[:]  # `2>` の `2` はファイル記述子の番号で、引数ではない
                started = False
            flush()
            j = i
            while j < n and text[j] in OPERATOR_CHARS and text[j] != "\n":
                j += 1
            tokens.append((text[i:j], True))
            i = j
        elif ch in " \t\r":
            flush()
            i += 1
        else:
            buf.append(ch)
            started = True
            i += 1
    flush()
    return tokens


def simple_commands(command: str) -> list:
    """[(引数の並び, 書き込みリダイレクトの宛先の並び), ...] を返す。"""
    commands = []
    argv = []
    targets = []
    pending = None  # 直前がリダイレクト演算子なら "write" / "read"
    for text, is_operator in tokenize(command):
        if is_operator:
            if ">" in text:
                pending = "write"
            elif "<" in text:
                pending = "read"
            else:
                pending = None
                if argv or targets:
                    commands.append((argv, targets))
                argv, targets = [], []
            continue
        if pending == "write":
            targets.append(text)  # `2>&1` の `1` も入るが、ファイル名としては無害
        elif pending != "read":
            argv.append(text)
        pending = None
    if argv or targets:
        commands.append((argv, targets))
    return commands


# ---- パスの判定 ------------------------------------------------------------------


def _same(a: Path, b: Path) -> bool:
    """同じ場所か（シンボリックリンク越しや、大文字小文字を区別しない環境も含めて）。"""
    try:
        return a.exists() and b.exists() and os.path.samefile(str(a), str(b))
    except OSError:
        return False


class Scope:
    """プロジェクトの場所・いまのディレクトリ・守る対象をまとめたもの。"""

    def __init__(self, root: Path, cwd: Path, frozen: list) -> None:
        self.root = Path(os.path.normpath(str(root)))
        self.cwd = Path(os.path.normpath(str(cwd)))
        self.input_dir = self.root / "input"
        # 凍結の記録そのものは、凍結していなくても守る対象にする
        self.frozen = {rel: self.root / rel for rel in [LOCK_FILE, *frozen]}

    def absolute(self, token: str) -> Path:
        text = token
        for name, value in (("CLAUDE_PROJECT_DIR", str(self.root)), ("PWD", str(self.cwd))):
            text = text.replace("${" + name + "}", value).replace("$" + name, value)
        text = os.path.expanduser(text)
        return Path(os.path.normpath(os.path.join(str(self.cwd), text)))

    def chdir(self, token: str) -> None:
        if token and token != "-" and "$" not in token:
            self.cwd = self.absolute(token)

    def _hits(self, token: str, target: Path, *, delete: bool, tree: bool) -> bool:
        """token が target を指すか。

        tree=True なら「target の中」も、delete=True なら「target を含む上位のフォルダ」も当たりとする。
        """
        path = self.absolute(token)
        if GLOB_CHARS.search(token):
            pattern = str(path)
            if fnmatch.fnmatch(str(target), pattern):
                return True
            static = Path(GLOB_CHARS.split(pattern, maxsplit=1)[0])
            return tree and (static == target or target in static.parents)
        if path == target or _same(path, target):
            return True
        if tree:
            for parent in path.parents:
                if parent == target or _same(parent, target):
                    return True
            try:
                resolved = path.resolve()
                real = target.resolve()
                if resolved == real or real in resolved.parents:
                    return True
            except (OSError, RuntimeError):
                pass
        return delete and path in target.parents

    def touches_input(self, token: str, *, delete: bool = False) -> bool:
        if "$" in token and re.search(r"(^|/)input(/|$)", token):
            return True  # 展開できない変数を含むパスは、名前で安全側に判定する
        return self._hits(token, self.input_dir, delete=delete, tree=True)

    def frozen_hit(self, token: str, *, delete: bool = False):
        for rel, path in self.frozen.items():
            if self._hits(token, path, delete=delete, tree=False):
                return rel
        return None

    def written(self, token: str, *, delete: bool = False):
        """token に書き込む・消すと問題になるなら、その理由を返す。"""
        if self.touches_input(token, delete=delete):
            return MSG_INPUT
        rel = self.frozen_hit(token, delete=delete)
        return msg_frozen(rel) if rel else None


# ---- 1つの単純なコマンドの判定 ------------------------------------------------------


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


def _option_value(args: list, short: str, long: str):
    """`-t DIR` / `--target-directory DIR` / `--target-directory=DIR` の値。"""
    for i, arg in enumerate(args):
        if arg in (short, long) and i + 1 < len(args):
            return args[i + 1]
        if arg.startswith(long + "="):
            return arg[len(long) + 1 :]
    return None


def _check_kaggle(rest: list):
    if "submit" in rest:
        return MSG_SUBMIT
    if any(arg in KAGGLE_WRITE_VERBS for arg in rest):
        upload = any(arg in ("datasets", "d", "kernels", "k") for arg in rest)
        return MSG_UPLOAD if upload else MSG_KAGGLE_WRITE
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
    return None


def _check_make(rest: list):
    targets = [arg for arg in rest if not arg.startswith("-") and "=" not in arg]
    for target in targets:
        if target in MAKE_EXECUTE_TARGETS:
            return MAKE_EXECUTE_TARGETS[target]
        if target.endswith("-execute"):
            return MSG_UPLOAD
    if "refreeze" in targets:
        return MSG_REFREEZE
    joined = " ".join(rest)
    if "--execute" in joined:
        return MSG_SUBMIT if any(t.startswith("submit") for t in targets) else MSG_PUSH
    if "folds" in targets and "--force" in joined:
        return MSG_FOLDS
    return None


def _first(reasons):
    for reason in reasons:
        if reason:
            return reason
    return None


def _check_files(name: str, args: list, scope: Scope):
    """ファイルを消す・上書きするコマンドが、input/ か凍結中の評価器に触れるか。"""
    paths = _paths(args)
    if name in DELETE_COMMANDS:
        return _first(scope.written(path, delete=True) for path in paths)
    if name == "mv" or name in COPY_COMMANDS:
        target_dir = _option_value(args, "-t", "--target-directory")
        sources = paths if target_dir else paths[:-1]
        dest = target_dir or (paths[-1] if len(paths) >= 2 else None)
        reasons = []
        if name == "mv":
            reasons += [scope.written(source, delete=True) for source in sources]
        if dest:
            reasons.append(scope.written(dest))
            if dest.endswith("/") or scope.absolute(dest).is_dir():
                # `cp new.py utils/` のように、フォルダを宛先にした上書き
                reasons += [scope.written(dest.rstrip("/") + "/" + _base(s.rstrip("/"))) for s in sources]
            if name == "rsync" and any(arg.startswith("--delete") for arg in args):
                reasons.append(scope.written(dest, delete=True))
        return _first(reasons)
    if name == "tee":
        return _first(scope.written(path) for path in paths)
    if name == "dd":
        return _first(scope.written(arg[3:]) for arg in args if arg.startswith("of="))
    if name in ("sed", "perl"):
        in_place = any(
            arg.startswith("--in-place") or (arg.startswith("-") and not arg.startswith("--") and "i" in arg[1:])
            for arg in args
        )
        return _first(scope.written(path) for path in paths) if in_place else None
    if name == "find":
        starts = []
        for arg in args:
            if arg.startswith("-") or arg in ("(", "!"):
                break
            starts.append(arg)
        if not any(arg in FIND_ACTIONS for arg in args):
            return None
        filtered = any(arg in FIND_FILTERS for arg in args)
        reasons = []
        for start in starts or ["."]:
            reasons.append(scope.written(start))  # input/ の中から探して消す
            if not filtered:  # 絞り込みなしで、input/ や評価器を含む上位のフォルダから消す
                reasons.append(scope.written(start, delete=True))
        return _first(reasons)
    return None


def _check_git(args: list, scope: Scope):
    rest = list(args)
    while rest and rest[0].startswith("-"):
        if rest[0] == "-C" and len(rest) > 1:
            scope.chdir(rest[1])
        rest = rest[2:] if rest[0] in ("-C", "-c") else rest[1:]
    if not rest:
        return None
    sub, rest = rest[0], rest[1:]
    if sub == "clean":
        flags = "".join(arg[1:] for arg in rest if arg.startswith("-") and not arg.startswith("--"))
        if "x" in flags or "X" in flags:
            return MSG_CLEAN
    if sub in GIT_REWRITE:
        for path in _paths(rest):
            rel = scope.frozen_hit(path)
            if rel:
                return msg_frozen(rel)
    return None


def _check_code(rest: list, scope: Scope):
    """`python -c "…"` のコードが、input/ か凍結中の評価器に書き込みそうか。"""
    for j, arg in enumerate(rest[:-1]):
        if arg not in ("-c", "-e"):
            continue
        code = rest[j + 1]
        if not WRITE_CALL.search(code):
            continue
        for rel in scope.frozen:
            if rel in code:
                return msg_frozen(rel)
        if re.search(r"(^|[\"'/\s(])input/", code):
            return MSG_INPUT
    return None


def _nested(argv: list, index: int) -> list:
    """argv[index] のコマンドが、文字列として別のコマンドを実行する場合、その文字列を返す。"""
    name = _base(argv[index])
    rest = argv[index + 1 :]
    if name in SHELLS or name in ("su", "script", "flock"):
        for i, arg in enumerate(rest[:-1]):
            if arg == "-c" or (arg.startswith("-") and not arg.startswith("--") and arg.endswith("c")):
                return [rest[i + 1]]
    if name == "eval":
        return [" ".join(rest)]
    if name == "watch":
        return [" ".join(_paths(rest))]
    return []


def _check_argv(argv: list, targets: list, scope: Scope, depth: int):
    while argv and re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", argv[0]):
        argv = argv[1:]  # 先頭の環境変数の指定
    if argv and argv[0] in ("cd", "pushd"):
        if len(argv) > 1:
            scope.chdir(argv[1])
        return None

    for target in targets:  # > や >> の宛先
        reason = scope.written(target)
        if reason:
            return reason

    for i, token in enumerate(argv):
        name = _base(token)
        rest = argv[i + 1 :]
        reason = None
        tool = TOOL.search(token)
        if name == "kaggle":
            reason = _check_kaggle(rest)
        elif tool:
            reason = _check_tool(tool.group(1), rest)
        elif name in ("make", "gmake"):
            reason = _check_make(rest)
        elif name == "git":
            reason = _check_git(rest, scope)
        elif name in DELETE_COMMANDS or name in COPY_COMMANDS or name in ("mv", "tee", "dd", "sed", "perl", "find"):
            reason = _check_files(name, rest, scope)
        if reason is None and INTERPRETERS.match(name):
            reason = _check_code(rest, scope)
        if reason is None and depth < 3:
            reason = _first(_decide(text, scope, depth + 1) for text in _nested(argv, i))
        if reason:
            return reason

    if depth < 3:  # "$(…)" のように、引用符の中に入ったコマンド置換
        for token in argv:
            if "$(" in token and (" " in token or "\t" in token):
                reason = _decide(token.replace("$(", " ; ").replace(")", " ; "), scope, depth + 1)
                if reason:
                    return reason
    return None


def _decide(command: str, scope: Scope, depth: int):
    for argv, targets in simple_commands(command):
        reason = _check_argv(argv, targets, scope, depth)
        if reason:
            return reason
    return None


def decide(command: str, frozen=None, root=None, cwd=None):
    """確認が必要なら理由を返す。不要なら None。

    frozen は凍結中のファイル（ルートからの相対パス）。root と cwd を省くと、
    プロジェクトのルートをいまのディレクトリとして判定する。
    """
    root = Path(root) if root else project_root()
    scope = Scope(root, Path(cwd) if cwd else root, list(frozen or []))
    reason = _decide(command, scope, 0)
    if reason is None and RAW_SUBMIT.search(command.replace("\\\n", "")):
        reason = MSG_SUBMIT
    return reason


def main() -> int:
    try:
        payload = json.load(sys.stdin)
        command = str((payload.get("tool_input") or {}).get("command") or "")
        root = project_root()
        reason = decide(command, frozen_files(root), root, payload.get("cwd") or None) if command else None
    except Exception as exc:  # フックの不具合でコマンドを止めない
        sys.stderr.write(f"guard_bash: could not decide ({type(exc).__name__})\n")
        return 0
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
