"""評価コードの凍結（freeze）と検証（verify）。

設計ドキュメント: docs/agentic_kaggle.md（「評価コードの凍結」）
関連: tools/evaluator_lock.py（CLI）, .claude/hooks/protect_paths.py（編集のブロック）,
      utils/artifacts.py（results.json に凍結状態を記録）, .github/workflows/ci.yml（前のコミットとの照合）,
      tests/test_evaluator.py

考え方（karpathy/autoresearch の「エージェントは評価器を触れない」と、
nstack の `research freeze` / `verify-frozen` と同じ）:
  指標・CV ループ・fold を「評価器」としてハッシュで固定し、スコアを上げる目的で
  書き換えられないようにする。直す必要が出たら理由を付けて再凍結し、世代番号を上げる。
  世代が違う結果同士は比較しない。
"""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import tomllib
from datetime import UTC, datetime
from pathlib import Path

LOCK_FILE = "competition/evaluator.lock.json"
SPEC_FILE = "competition/experiment.toml"
# 指標・CV ループ・fold の作り方に加えて、「比較してよい実験か」を決める記録側のコード、
# アンサンブルの採点、台帳の系列とベストの選び方、凍結の検査そのものも対象にする
DEFAULT_FILES = (
    "competition/metric.py",
    "utils/cv.py",
    "utils/folds.py",
    "utils/artifacts.py",
    "utils/runner.py",
    "utils/competition.py",  # [validation] の読み込みと綴りの検査。学習前の検査と「比較してよいか」がこれで決まる
    "utils/evaluator.py",
    "tools/hill_climb.py",
    "tools/collect_results.py",
)
CODE_GLOB = "competition/**/*.py"  # metric.py が import する補助ファイル
FOLD_GLOB = "output/folds/*.csv"
GENERATED_PREFIX = "output/folds/"  # Git 管理外の生成物（fold 表）。別の環境では、最初の実行で作り直される


def is_fold_table(rel: str) -> bool:
    """rel が共有 fold 表（output/folds/ の直下の .csv）か。生成物として扱うのは、これだけ。

    output/folds/ に置いたコードや、その下のフォルダのファイルを [evaluator] files に書いた場合は、
    ほかの評価器のファイルと同じように照合する。
    """
    name = rel[len(GENERATED_PREFIX) :]
    return rel.startswith(GENERATED_PREFIX) and name.endswith(".csv") and "/" not in name


# CLI の終了コード（nstack と揃える）
EXIT_OK = 0
EXIT_ERROR = 1
EXIT_CHANGED = 5


class EvaluatorError(RuntimeError):
    pass


def project_root() -> Path:
    return Path(__file__).resolve().parent.parent


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _git_commit(root: Path) -> str | None:
    try:
        out = subprocess.run(["git", "rev-parse", "HEAD"], cwd=root, capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.SubprocessError):
        return None
    return out.stdout.strip() if out.returncode == 0 else None


def _checked_relative(rel: str, root: Path) -> str:
    """凍結対象のパスを、ルートからの相対パス（/ 区切り）に揃える。ルートの外は受け付けない。

    `..` を畳むだけで、シンボリックリンクは解決しない（`output/` をデータ用ディスクへのリンクに
    している環境で、fold 表が「プロジェクトの外」と判定されないようにするため）。
    """
    base = os.path.normpath(str(root))
    full = os.path.normpath(os.path.join(base, rel))
    if full != base and not full.startswith(base + os.sep):
        raise EvaluatorError(f"凍結対象はプロジェクトの中のファイルにしてください: {rel}")
    return Path(os.path.relpath(full, base)).as_posix()


def evaluator_files(root: Path | None = None) -> list[str]:
    """凍結対象のファイル（プロジェクトルートからの相対パス）を返す。

    DEFAULT_FILES、competition/ の下の .py、作成済みの fold 表は、必ず対象になる。competition/experiment.toml の
    `[evaluator] files`（nstack と共用）は、対象を「足す」ための一覧で、減らすことはできない。
    一覧に書き忘れただけで凍結から外れたり、一覧の有無で評価器のハッシュ（系列）が
    変わったりしないようにするため。
    """
    root = root or project_root()
    files = list(DEFAULT_FILES)
    code = (p.relative_to(root) for p in root.glob(CODE_GLOB))
    # 隠しフォルダ（Jupyter が控えを作る .ipynb_checkpoints など）の中身は import されないので除く
    code = sorted(p.as_posix() for p in code if not any(part.startswith(".") for part in p.parts))
    files += [f for f in code if f not in files]
    spec = root / SPEC_FILE
    if spec.exists():
        try:
            section = tomllib.loads(spec.read_text(encoding="utf-8")).get("evaluator", {})
        except ValueError as exc:
            raise EvaluatorError(f"{SPEC_FILE} を TOML として読めません: {exc}") from exc
        listed = section.get("files", []) if isinstance(section, dict) else None
        if not isinstance(listed, list):
            raise EvaluatorError(f'{SPEC_FILE} の [evaluator] files は ["a.py", "b.py"] のような一覧にしてください')
        if unknown := sorted(key for key in section if key != "files"):
            # 綴りを間違えた項目を無視すると、足したつもりのファイルが凍結から外れたままになる
            raise EvaluatorError(
                f"{SPEC_FILE} の [evaluator] に、読まない項目があります: {', '.join(unknown)}（書けるのは files だけ）"
            )
        files += [f for f in (_checked_relative(str(item), root) for item in listed) if f not in files]
    tables = sorted(p.relative_to(root).as_posix() for p in root.glob(FOLD_GLOB))
    return files + [t for t in tables if t not in files]


def _digest(hashes: dict[str, str], *, with_folds: bool = False) -> str:
    """ファイルごとのハッシュを1つにまとめた短いハッシュ。fold 表は with_folds のときだけ含める。"""
    digest = hashlib.sha256()
    for rel in sorted(f for f in hashes if with_folds or not is_fold_table(f)):
        digest.update(rel.encode())
        digest.update(hashes[rel].encode())
    return digest.hexdigest()[:12]


def code_digest(root: Path | None = None) -> str:
    """評価器のコード（fold 表を除く）の内容を表す短いハッシュ。

    凍結しているかどうかに関係なく、評価器の中身が同じ実験どうしだけを比べるために
    results.json に記録する（fold 表の違いは fold の fingerprint で別に見る）。
    """
    root = root or project_root()
    code = [f for f in evaluator_files(root) if not is_fold_table(f)]
    return _digest({f: _sha256(root / f) if (root / f).is_file() else "missing" for f in code})


def read_lock(root: Path | None = None) -> dict | None:
    """凍結の記録（まだ凍結していなければ None）。記録として読めなければ EvaluatorError。"""
    path = (root or project_root()) / LOCK_FILE
    if not path.exists():
        return None
    try:
        lock = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise EvaluatorError(f"凍結の記録（{LOCK_FILE}）を読めません: {exc}") from exc
    if not isinstance(lock, dict):
        raise EvaluatorError(f"凍結の記録（{LOCK_FILE}）を読めません: 形が違います")
    return lock


def freeze(root: Path | None = None, *, reason: str | None = None, refreeze: bool = False) -> dict:
    """評価器のハッシュを記録する。既に凍結済みなら refreeze=True と理由が要る。

    履歴には、人が「何を直した再凍結か」を後から確かめられるよう、前の世代から変わったファイル
    （増えたもの・対象から外れたものを含む）、前の世代の digest（台帳の eval_digest と同じ値）、
    そのときの git のコミットを残す。files_digest は、記録したハッシュ全体（fold 表を含む）のハッシュで、
    再凍結のあとで files だけを手で書き換えたことを見分けるのに使う（lock_tampering）。
    """
    root = root or project_root()
    previous = read_lock(root)
    if previous and not refreeze:
        raise EvaluatorError("既に凍結されています。直す必要があるなら理由を付けて再凍結してください（make refreeze）")
    if previous and not (reason or "").strip():
        raise EvaluatorError("再凍結には理由が必要です（REASON=...）")
    hashes = {}
    for rel in evaluator_files(root):
        path = root / rel
        if not path.is_file():
            raise EvaluatorError(f"凍結対象のファイルがありません: {rel}")
        hashes[rel] = _sha256(path)
    now = datetime.now(UTC).isoformat(timespec="seconds")
    generation = (previous or {}).get("generation", 0) + 1
    history = list((previous or {}).get("history", []))
    before = (previous or {}).get("files", {})
    commit = _git_commit(root)
    history.append(
        {
            "generation": generation,
            "at": now,
            "reason": (reason or "初回の凍結").strip(),
            "git_commit": commit,
            "previous_digest": _digest(before) if previous else None,
            "files_digest": _digest(hashes, with_folds=True),
            "changed": sorted(f for f in {*before, *hashes} if before.get(f) != hashes.get(f)) if previous else [],
        }
    )
    lock = {
        "generation": generation,
        "frozen_at": now,
        "git_commit": commit,
        "files": hashes,
        "history": history,
    }
    path = root / LOCK_FILE
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(lock, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return lock


def verify(root: Path | None = None) -> dict:
    """凍結状態を返す。

    status:
      unfrozen  まだ凍結していない
      frozen    凍結済みで、記録したハッシュと一致している
      changed   凍結後に書き換えられたか、対象のファイルが増えた・減った（changed に該当ファイル）
    missing には、凍結時にはあったが今は無い生成物（Git 管理外の fold 表）が入る。
    別の環境に clone した直後はこの状態で、最初の実行で同じ内容が作り直される
    （作り直した内容が違えば changed になる）。
    """
    root = root or project_root()
    lock = read_lock(root)
    if lock is None:
        return {"status": "unfrozen", "generation": 0, "changed": [], "missing": []}
    changed, missing = [], []
    for rel, expected in lock.get("files", {}).items():
        path = root / rel
        if not path.is_file():
            (missing if is_fold_table(rel) else changed).append(rel)
        elif _sha256(path) != expected:
            changed.append(rel)
    # 凍結のあとで対象に増えたファイルと、対象から外れたファイル（一覧から消すと、本体が残っていても digest は変わる）。
    # 増えた fold 表は、使おうとした実験の側で止める（utils/runner.py）
    try:
        differs = set(evaluator_files(root)) ^ set(lock.get("files", {}))
        changed += sorted(f for f in differs - set(changed) if not is_fold_table(f))
    except EvaluatorError:  # 対象の一覧（SPEC_FILE）を読めないので、増えていないとは言えない
        changed.append(SPEC_FILE)
    return {
        "status": "changed" if changed else "frozen",
        "generation": lock.get("generation", 1),
        "changed": changed,
        "missing": missing,
    }


def _is_lock(value: object) -> bool:
    """freeze が書く形の、凍結の記録か（前のコミットとの照合に使う項目だけを見る）。"""
    if not isinstance(value, dict):
        return False
    files, history = value.get("files"), value.get("history")
    return (
        type(value.get("generation")) is int
        and isinstance(files, dict)
        and all(isinstance(digest, str) for digest in files.values())
        and isinstance(history, list)
        and all(isinstance(item, dict) for item in history)
    )


def _git(root: Path, *args: str) -> str:
    try:
        out = subprocess.run(["git", *args], cwd=root, capture_output=True, encoding="utf-8", timeout=30)
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        raise EvaluatorError(f"git を実行できません（{exc}）") from exc
    if out.returncode != 0:
        raise EvaluatorError(out.stderr.strip() or f"git が終了コード {out.returncode} で終わりました")
    return out.stdout


def lock_at(ref: str, root: Path | None = None) -> dict | None:
    """コミット ref にある凍結の記録（そのコミットに無ければ None）。確かめられなければ EvaluatorError。"""
    root = root or project_root()
    try:
        entry = _git(root, "ls-tree", "--end-of-options", f"{ref}^{{commit}}", LOCK_FILE)
        if not entry:
            return None
        lock = json.loads(_git(root, "cat-file", "blob", entry.split()[2]))
    except (EvaluatorError, ValueError) as exc:
        raise EvaluatorError(
            f"比べるコミット {ref!r} の凍結の記録を読めません（{exc}）。"
            "履歴の一部だけを取得した clone なら、そのコミットまで取得してください"
        ) from exc
    if not _is_lock(lock):
        raise EvaluatorError(f"比べるコミット {ref!r} の凍結の記録を読めません（{LOCK_FILE} の形が違います）")
    return lock


def lock_tampering(ref: str, root: Path | None = None) -> str:
    """コミット ref の凍結の記録が、消されたか、再凍結を通さずに書き換えられていれば、その説明（無ければ空文字）。

    verify は今の記録と今のファイルを比べるだけなので、記録ごと消したり、ハッシュを手で合わせたりすると
    気づけない。記録を書き換えてよいのは再凍結だけで、そのときは世代が1つ上がり、前の履歴の後ろに、
    その世代の理由と新しい files_digest のある項目が1つ増える。ref は、今の内容の元になったコミット（祖先）にする。
    """
    root = root or project_root()
    base = lock_at(ref, root)
    if base is None:
        return ""
    restore = f"`git checkout {ref} -- {LOCK_FILE}` で元の記録に戻"
    try:
        lock = read_lock(root)
    except EvaluatorError:
        lock = None
    if not _is_lock(lock):
        return (
            f"凍結の記録（{LOCK_FILE}）が削除されたか、記録として読めない内容になっています"
            f"（{ref} には世代 {base['generation']} の記録があります）。{restore}してください"
        )
    if lock == base:
        return ""
    kept = len(base["history"])
    added = lock["history"][kept:]
    first = base["generation"] + 1
    expected = {
        f"世代が {base['generation']} から上がっていない": lock["generation"] > base["generation"],
        "前の履歴が残っていない": lock["history"][:kept] == base["history"],
        "上がった世代ごとに1件の履歴が増えていない": (
            len(added) == lock["generation"] - base["generation"]
            and [e.get("generation") for e in added] == list(range(first, first + len(added)))
        ),
        "増えた履歴に、理由の無いものがある": all(str(e.get("reason") or "").strip() for e in added),
        "最後の履歴の files_digest が、記録したハッシュと合わない": (
            bool(added) and added[-1].get("files_digest") == _digest(lock["files"], with_folds=True)
        ),
    }
    broken = [problem for problem, ok in expected.items() if not ok]
    if not broken:
        return ""
    return (
        f"凍結の記録（{LOCK_FILE}）が手で書き換えられています（{'、'.join(broken)}）。{restore}し、"
        "評価器を直す必要があるなら `make refreeze REASON=...` で再凍結してください"
    )


def frozen_paths(root: Path | None = None) -> set[Path]:
    """凍結中のファイルの絶対パス。フック（編集ブロック）から使う。"""
    root = root or project_root()
    lock = read_lock(root)
    if lock is None:
        return set()
    return {(root / rel).resolve() for rel in lock.get("files", {})}
