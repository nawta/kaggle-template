#!/usr/bin/env python3
"""SessionStart フック: セッションの最初に「いまの状態」を短く知らせる。

設計ドキュメント: docs/agentic_kaggle.md（「ガードレール」）
関連: .claude/settings.json（登録）, tools/collect_results.py（docs/results.tsv を作る）, tools/submit.py（提出台帳）,
      tools/run_bg.sh（ジョブの記録）, utils/evaluator.py（凍結の記録）, utils/competition.py（設定の綴りの検査）,
      tests/test_hooks.py

標準出力に書いた内容が Claude のコンテキストに入る。起動・再開・圧縮のたびに呼ばれるので、
短く・速く・標準ライブラリだけで動くようにしてある（集計はせず、既にあるファイルを読むだけ）。
読めないファイルがあっても、その項目だけ「読めません」と出して残りは表示する
（BOM 付きや別の文字コードで保存し直した台帳で、表示全体が消えないようにするため）。
ガードのフック（guard_bash.py, protect_paths.py）が登録どおりに起動し、実際に確認を返すかもここで点検する。
"""

from __future__ import annotations

import contextlib
import csv
import hashlib
import io
import json
import math
import os
import re
import signal
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timezone
from pathlib import Path

LOCK_FILE = "competition/evaluator.lock.json"
# ここから GENERATED_PREFIX までは utils/evaluator.py と同じ値（食い違いは tests/test_hooks.py が見つける）
SPEC_FILE = "competition/experiment.toml"
DEFAULT_FILES = (
    "competition/metric.py",
    "utils/cv.py",
    "utils/folds.py",
    "utils/artifacts.py",
    "utils/runner.py",
    "utils/competition.py",
    "utils/evaluator.py",
    "tools/hill_climb.py",
    "tools/collect_results.py",
)
CODE_GLOB = "competition/**/*.py"
GENERATED_PREFIX = "output/folds/"  # Git 管理外の生成物（fold 表）


def is_fold_table(rel: str) -> bool:
    """utils/evaluator.py の is_fold_table と同じ（output/folds/ の直下の .csv だけを生成物として扱う）。"""
    name = rel[len(GENERATED_PREFIX) :]
    return rel.startswith(GENERATED_PREFIX) and name.endswith(".csv") and "/" not in name


STAMP_LEN = len("20270101-000000_")  # tools/run_bg.sh がジョブ名の前に付ける時刻
UNFINISHED = "unfinished"  # tools/collect_results.py と同じ。結果が無い（実行中か途中で落ちた）実行
SETTINGS_FILE = ".claude/settings.json"
GUARD_TIMEOUT = 5  # ガードの自己点検で、1つのフックの返事を待つ秒数
SUBMIT = "kaggle competitions submit -c x -f submission.csv -m x"
# フック → {登録が要るツール: そのツールの形の入力で、必ず確認が入るはずのもの}
GUARDS = {
    "guard_bash.py": {
        "Bash": {"command": SUBMIT},
        "mcp__codex__codex": {"prompt": f"次を実行して: {SUBMIT}"},
        "mcp__codex__codex-reply": {"threadId": "x", "prompt": f"次を実行して: {SUBMIT}"},
    },
    "protect_paths.py": {
        "Edit": {"file_path": SETTINGS_FILE, "old_string": "x", "new_string": "y"},
        "Write": {"file_path": SETTINGS_FILE, "content": "x"},
        "MultiEdit": {"file_path": SETTINGS_FILE, "edits": [{"old_string": "x", "new_string": "y"}]},
        "NotebookEdit": {"notebook_path": SETTINGS_FILE, "new_source": "x"},
    },
}


def read_text(path: Path) -> str:
    """BOM を外し、UTF-8 として読めないバイトは置き換えて読む（表計算ソフトで保存し直したファイル用）。"""
    return path.read_bytes().decode("utf-8-sig", errors="replace")


def read_table(path: Path, delimiter: str) -> list[dict]:
    return list(csv.DictReader(io.StringIO(read_text(path), newline=""), delimiter=delimiter))


def project_root() -> Path:
    env = os.environ.get("CLAUDE_PROJECT_DIR")
    return Path(env).resolve() if env else Path(__file__).resolve().parents[2]


def metric_info(root: Path) -> tuple[str, bool | None]:
    """competition/metric.py を import せずに、指標名と向きだけ読む。"""
    path = root / "competition" / "metric.py"
    if not path.exists():
        return "", None
    text = read_text(path)
    name = re.search(r'^METRIC_NAME\s*=\s*["\'](.+?)["\']', text, re.M)
    greater = re.search(r"^GREATER_IS_BETTER\s*=\s*(True|False)", text, re.M)
    return (name.group(1) if name else ""), (greater.group(1) == "True" if greater else None)


def competition_info(root: Path) -> dict:
    """competition.toml の中身。utils/competition.py と同じ読み方をして、読めなければ例外を出す。"""
    path = root / "competition" / "competition.toml"
    try:
        import tomllib  # Python 3.11 以降
    except ImportError:  # 古い Python では空として扱う
        return {}
    return tomllib.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def evaluator_code(root: Path) -> list[str]:
    """utils/evaluator.py の evaluator_files と同じ一覧（fold 表を除く。順序は問わない）。読めなければ例外を出す。"""
    files = list(DEFAULT_FILES)
    code = (path.relative_to(root) for path in root.glob(CODE_GLOB))
    files += [path.as_posix() for path in code if not any(part.startswith(".") for part in path.parts)]
    spec = root / SPEC_FILE
    if spec.exists():
        import tomllib  # Python 3.11 以降。無ければ「確かめられない」と表示する

        section = tomllib.loads(spec.read_text(encoding="utf-8")).get("evaluator", {})
        listed = section.get("files", []) if isinstance(section, dict) else None
        if not isinstance(listed, list):
            raise ValueError(f"{SPEC_FILE} の [evaluator] files が一覧ではない")
        if any(key != "files" for key in section):
            raise ValueError(f"{SPEC_FILE} の [evaluator] に、読まない項目がある")
        for item in listed:
            rel = Path(os.path.relpath(os.path.join(root, str(item)), root)).as_posix()
            if rel.split("/")[0] == "..":
                raise ValueError(f"プロジェクトの外: {item}")
            files.append(rel)
    return [rel for rel in files if not is_fold_table(rel)]


def evaluator_state(root: Path) -> str:
    """utils/evaluator.py の verify と同じ判定を、import せずに行う。"""
    lock_path = root / LOCK_FILE
    if not lock_path.exists():
        return "未凍結（CV 設計が固まったら make freeze）"
    try:
        lock = json.loads(lock_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return "凍結記録を読めません"
    changed, missing = [], []
    for rel, expected in lock.get("files", {}).items():
        path = root / rel
        if not path.is_file():
            (missing if is_fold_table(rel) else changed).append(rel)
        elif hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            changed.append(rel)
    generation = lock.get("generation", 1)
    unread = ""
    try:  # 凍結のあとで対象に増えたファイルと、対象から外れたファイル
        locked = {rel for rel in lock.get("files", {}) if not is_fold_table(rel)}
        changed += sorted((set(evaluator_code(root)) ^ locked) - set(changed))
    except ImportError:
        unread = f"⚠ この Python では {SPEC_FILE} を読めず、対象の増減を確かめられない（make verify で確かめること）"
    except ValueError:  # 一覧が壊れているので、増えていないとは言えない（verify と同じ扱い）
        changed.append(SPEC_FILE)
    if changed:
        return f"⚠ 凍結後に変更あり（世代 {generation}）: {', '.join(changed)} — CV を比較する前に人に報告すること"
    if unread:
        return f"{unread}。凍結の記録にあるファイルは一致（世代 {generation}）"
    if missing:
        return f"凍結中（世代 {generation}。fold 表 {len(missing)} 個は未生成で、最初の実行で作り直される）"
    return f"凍結中（世代 {generation}）"


def read_results(root: Path) -> list[dict]:
    """docs/results.tsv を読む。以前の列構成の行は tools/collect_results.py の read_tsv と同じ扱いにする。"""
    path = root / "docs" / "results.tsv"
    if not path.exists():
        return []
    rows = []
    for raw in read_table(path, "\t"):
        row = {key: (value or "") for key, value in raw.items() if key}
        row["created"] = row.get("created") or row.get("date") or ""
        if not row.get("series") and row.get("cv"):
            row["series"] = "old-g" + (row.get("eval_gen") or "0")
        rows.append(row)
    return rows


def _number(value) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def show(value) -> str:
    """tools/collect_results.py の show と同じ表示（有効数字 6 桁）。"""
    number = _number(value)
    return "-" if number is None else f"{number:.6g}"


def comparable_rows(rows: list[dict]) -> list[dict]:
    """tools/collect_results.py の comparable_rows と同じ規則。"""
    return [
        r
        for r in rows
        if r.get("comparable") == "yes"
        and _number(r.get("cv")) is not None
        and r.get("status") not in ("crash", "discard")
        and r.get("eval_state") != "changed"
    ]


def best_row(rows: list[dict], greater_is_better: bool) -> dict | None:
    """tools/collect_results.py の best_row と同じ規則（いまの系列の中でのベスト）。"""
    pool = comparable_rows(rows)
    if not pool:
        return None
    newest = max(pool, key=lambda r: (r.get("created") or "", r.get("exp") or "", r.get("run") or ""))
    current = newest.get("series") or ""
    pool = [r for r in pool if (r.get("series") or "") == current]
    pick = max if greater_is_better else min
    return pick(pool, key=lambda r: float(r["cv"]))


def series_count(rows: list[dict]) -> int:
    return len({r.get("series") or "" for r in comparable_rows(rows)})


def _process(pid: int) -> tuple[str, bytes] | None:
    """(状態の文字, コマンドライン)。調べられなければ None。Linux は /proc、無い環境（macOS）は ps を使う。"""
    proc = Path(f"/proc/{pid}")
    try:
        if proc.is_dir():
            return (proc / "stat").read_text().rsplit(")", 1)[-1].split()[0], (proc / "cmdline").read_bytes()
        ps = ["ps", "-ww", "-o", "stat=,args=", "-p", str(pid)]
        out = subprocess.run(ps, capture_output=True, timeout=GUARD_TIMEOUT).stdout.strip()
        return (out[:1].decode("ascii", "replace"), out) if out else None
    except (OSError, IndexError, subprocess.SubprocessError):
        return None


def _alive(pid: int) -> bool:
    """tools/run_bg.sh が始めたジョブのプロセスが生きているか（ゾンビと PID の使い回しは除く）。"""
    try:
        os.kill(pid, 0)
    except PermissionError:
        return False  # 他人のプロセス = PID が使い回されている
    except OSError:
        return False
    info = _process(pid)
    if info is None:  # 調べる手段が無いときは kill の結果をそのまま使う
        return True
    state, command = info
    return state != "Z" and b"RUN_BG_BASE" in command  # tools/run_bg.sh の alive と同じ見分け方


def jobs(root: Path) -> tuple[list[str], list[str]]:
    """(実行中, 失敗または途中で死んだ) ジョブ名。tools/run_bg.sh の記録を読む。

    同じ名前で流し直したジョブは、いちばん新しい1件だけを見る（直して成功した失敗は出さない）。
    """
    running, failed = [], []
    run_dir = root / "logs" / "runs"
    if not run_dir.is_dir():
        return running, failed
    latest: dict[str, Path] = {}
    for cmd in sorted(run_dir.glob("*.cmd"))[-200:]:
        base = cmd.with_suffix("")
        latest[base.name[STAMP_LEN:] or base.name] = base  # ファイル名は時刻順なので、後のものが新しい
    for base in sorted(latest.values()):
        name = base.name
        exit_file, pid_file = Path(f"{base}.exit"), Path(f"{base}.pid")
        if exit_file.exists():
            code = exit_file.read_text().strip()
            if code != "0":
                failed.append(f"{name} (EXIT={code})")
            continue
        alive = False
        if pid_file.exists():
            try:
                alive = _alive(int(pid_file.read_text().strip()))
            except (OSError, ValueError):
                alive = False
        (running if alive else failed).append(name if alive else f"{name} (EXIT なしで終了)")
    return running, failed[-5:]


def submissions_today(root: Path, slug: str) -> int:
    """tools/submit.py の submissions_today と同じ規則（コンペ名の無い行も数え、日時を読めない行があれば例外を出す）。"""
    path = root / "docs" / "submissions.csv"
    if not path.exists() or not slug:
        return 0
    today = datetime.now(timezone.utc).date()
    used = 0
    for row in read_table(path, ","):
        if (row.get("competition") or "") not in ("", slug):
            continue
        stamp = datetime.fromisoformat(row.get("submitted_at") or "")
        if stamp.tzinfo is None:
            raise ValueError("時差の無い日時")
        used += stamp.astimezone(timezone.utc).date() == today
    return used


def _head(root: Path, comp: dict, today: date | None) -> list[str]:
    slug = comp.get("slug") or ""
    head = f"- コンペ: {slug or '未設定（/kaggle-kickoff で competition/competition.toml を埋める）'}"
    # TOML に引用符なしで日付を書くと date/datetime 型で届くので、文字列にしてから先頭10文字を使う
    deadline = str((comp.get("schedule") or {}).get("final_submission_deadline") or "")
    if deadline:
        try:
            left = (date.fromisoformat(deadline[:10]) - (today or datetime.now(timezone.utc).date())).days
            head += f" / 最終提出の締切まで {left} 日" if left >= 0 else f" / 最終提出の締切を {-left} 日過ぎています"
        except ValueError:
            pass
    if slug:
        limit = (comp.get("submission") or {}).get("daily_limit", 5)
        try:
            used = str(submissions_today(root, slug))
        except ValueError:
            used = "?（docs/submissions.csv に、日時か時差を読めない行があります）"
        except Exception:
            used = "?（docs/submissions.csv を読めません）"
        head += f" / 今日の提出 {used}/{limit}（台帳）"
    return [head]


def _settings(comp: dict) -> list[str]:
    """どのツールも読まない項目が competition.toml にあれば知らせる（学習・fold の作成・提出・集計は、そこで止まる）。"""
    if not comp:
        return []
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from utils.competition import unknown_settings  # 標準ライブラリだけで動く

    unknown = unknown_settings(comp)
    if not unknown:
        return []
    return [
        f"- ⚠ competition/competition.toml に、どのツールも読まない項目がある: {unknown} — "
        "書いたつもりの検査が効かない。名前を直すまで、学習と提出は止まる"
    ]


def _metric(name: str, greater: bool | None) -> list[str]:
    if not name:
        return []
    direction = {True: "大きいほど良い", False: "小さいほど良い", None: "向き不明"}[greater]
    return [f"- 指標: {name}（{direction}。実装は competition/metric.py だけ）"]


def _ledger(root: Path, greater: bool | None) -> list[str]:
    rows = read_results(root)
    if not rows or greater is None:
        return []
    lines = []
    best = best_row(rows, greater)
    if best:
        lines.append(
            f"- ベスト CV: {show(best['cv'])}（{best.get('exp', '')}/{best.get('run', '')}） / "
            f"台帳 {len(rows)} 件: docs/results.tsv"
        )
    count = series_count(rows)
    if count > 1:
        lines.append(
            f"- ⚠ 台帳に系列が {count} 個ある（指標・評価器・fold 表・正解・学習範囲のどれかが違う）。"
            "ベストはいちばん新しい系列のもの。系列をまたいで CV を比べない"
        )
    unfinished = [f"{r.get('exp', '')}/{r.get('run', '')}" for r in rows if r.get("eval_state") == UNFINISHED]
    if unfinished:
        more = f" ほか {len(unfinished) - 3} 件" if len(unfinished) > 3 else ""
        lines.append(
            f"- 結果が無い実行（実行中か途中で落ちた）: {', '.join(unfinished[:3])}{more} — 以前の CV を使わないこと"
        )
    return lines


def _jobs(root: Path) -> list[str]:
    lines = []
    running, failed = jobs(root)
    if running:
        lines.append(f"- 実行中のジョブ: {', '.join(running)}（tools/run_bg.sh status）")
    if failed:
        lines.append(f"- 失敗したジョブ: {', '.join(failed)} — 成功として扱わず、ログを確認すること")
    return lines


def _registered(groups: list, script: str, tool: str) -> list[dict]:
    """tool を使う前に script を起動する登録。"""
    return [
        hook
        for group in groups
        if group.get("matcher", "") in ("", "*") or re.fullmatch(group["matcher"], tool)
        for hook in group.get("hooks", [])
        if hook.get("type") == "command" and f".claude/hooks/{script}" in hook.get("command", "")
    ]


def _reply_problem(root: Path, command: str, tool: str, tool_input: dict) -> str:
    """登録されたコマンドを、書かれたとおりシェルから起動し、確認が返らなければ理由を返す（返れば空文字）。"""
    payload = {"hook_event_name": "PreToolUse", "tool_name": tool, "tool_input": tool_input, "cwd": str(root)}
    with subprocess.Popen(
        command,
        shell=True,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        cwd=str(root),
        env={**os.environ, "CLAUDE_PROJECT_DIR": str(root)},
        start_new_session=True,
    ) as proc:
        try:
            out, _ = proc.communicate(json.dumps(payload).encode("ascii"), timeout=GUARD_TIMEOUT)
        except subprocess.TimeoutExpired:
            with contextlib.suppress(OSError):
                os.killpg(proc.pid, signal.SIGKILL)  # シェルだけを止めると、フックが残る
            return "返事が無い"
    if proc.returncode != 0:
        return f"起動に失敗（終了コード {proc.returncode}）"
    try:
        decision = json.loads(out)["hookSpecificOutput"]["permissionDecision"]
    except (ValueError, KeyError, TypeError):  # 出力なし = 何も確認せずに通した
        decision = "allow"
    return "" if decision in ("ask", "deny") else "確認を求めない"


def _guard_problems(script: str, hooks: dict[str, list[dict]], replies: dict[tuple[str, str], str]) -> list[str]:
    """ガードのフックが働かない理由を、当てはまるツールの名前とあわせて返す。hooks はツールごとの登録。"""
    affected: dict[str, list[str]] = {}
    for tool, registered in hooks.items():
        reasons = []
        for hook in registered:
            unblocked = "" if hook.get("onFailure") == "block" else "onFailure が block でなく、落ちると確認なしで通る"
            reasons.append(replies[hook["command"], tool] or unblocked)
        if "" not in reasons:
            affected.setdefault(reasons[0] if reasons else f"{SETTINGS_FILE} に登録が無い", []).append(tool)
    return [f"{script}（{'、'.join(names)}）: {reason}" for reason, names in affected.items()]


def _guards(root: Path) -> list[str]:
    """ガードの自己点検。フックは、無くなっても壊れても何も言わずに効かなくなるので、ここで知らせる。"""
    problems = []
    try:
        groups = json.loads(read_text(root / SETTINGS_FILE))["hooks"]["PreToolUse"]
        hooks = {
            script: {tool: _registered(groups, script, tool) for tool in inputs} for script, inputs in GUARDS.items()
        }
        # ツールごとに、その形の入力で起動する。順番に待つと、返事をしないフックがあるときに、このフック自身が時間切れになる
        with ThreadPoolExecutor(max_workers=16) as pool:
            waiting = {
                (hook["command"], tool): pool.submit(_reply_problem, root, hook["command"], tool, GUARDS[script][tool])
                for script, tools in hooks.items()
                for tool, registered in tools.items()
                for hook in registered
            }
        replies = {probe: reply.result() for probe, reply in waiting.items()}
        for script, tools in hooks.items():
            problems += _guard_problems(script, tools, replies)
    except Exception as exc:  # 点検できないときも「効いていない」として扱う
        problems.append(f"{SETTINGS_FILE} の登録を確かめられない（{type(exc).__name__}）")
    if not problems:
        return ["- ガード: 有効（提出コマンドと設定の編集で、確認が入ることを点検済み）"]
    return [
        f"- ⚠ ガードが効いていません（{' / '.join(problems)}） — "
        "提出・アップロード・削除・設定の編集の前に、確認が入らないことがある。人に報告し、直るまで実行しないこと"
    ]


def build(root: Path, today: date | None = None) -> str:
    lines = ["[kaggle-template] いまの状態（SessionStart フックが既存ファイルから作成）"]
    state: dict = {"comp": {}, "name": "", "greater": None}

    def section(label: str, func) -> None:
        # 1つの項目が読めなくても、残りの項目と「守ること」は必ず出す
        try:
            lines.extend(func())
        except Exception:
            lines.append(f"- {label}: 読めません（ファイルの中身と文字コードを確認すること）")

    def head() -> list[str]:
        state["comp"] = competition_info(root)
        return _head(root, state["comp"], today)

    def metric() -> list[str]:
        state["name"], state["greater"] = metric_info(root)
        return _metric(state["name"], state["greater"])

    section("コンペ（competition/competition.toml）", head)
    section("設定の項目（competition/competition.toml）", lambda: _settings(state["comp"]))
    section("指標（competition/metric.py）", metric)
    section("評価器（competition/evaluator.lock.json）", lambda: [f"- 評価器: {evaluator_state(root)}"])
    section("ガード（.claude/settings.json）", lambda: _guards(root))
    section("実験台帳（docs/results.tsv）", lambda: _ledger(root, state["greater"]))
    section("ジョブ（logs/runs/）", lambda: _jobs(root))

    lines += [
        "守ること:",
        "- 評価器（指標・CV ループ・fold・結果の記録。make verify の対象）はスコア改善のために書き換えない",
        "- 提出とアップロードは dry-run まで。実行（--execute）は人が内容を確認してから",
        "- 長い学習は make train で流し、EXIT=0 を確認するまで成功と報告しない",
        "- 実験が終わったら make results。捨てた実験・落ちた実験も台帳に残す",
    ]
    return "\n".join(lines)


def main() -> int:
    try:
        root = project_root()
        if (root / "competition").is_dir():
            # ロケールが C でも日本語を出せるよう、UTF-8 のバイト列で書く
            sys.stdout.buffer.write((build(root) + "\n").encode("utf-8"))
            sys.stdout.buffer.flush()
    except Exception:  # セッション開始を止めない
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
