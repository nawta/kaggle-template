"""実験の成果物（OOF・テスト予測・results.json）の保存と読込。

設計ドキュメント: docs/agentic_kaggle.md（「実験台帳」）
関連: utils/cv.py（CVResult）, utils/evaluator.py（凍結状態）, tools/collect_results.py（集計）,
      tools/hill_climb.py（OOF を使うアンサンブル）, tools/submit.py（提出ファイルのハッシュの照合）,
      tests/test_artifacts.py

決まりごと（全実験で同じ形にする。アンサンブルと誤差分析がこの形を前提にする）:
  output/experiments/<exp>/<run>/
    results.json    CV・fold別スコア・seed・git・設定・凍結状態（機械可読の台帳の元）
    oof.csv         id, fold, target*, pred*   全学習行ぶん（未検証の行は pred が空）
    test_pred.csv   id, pred*                  fold 平均のテスト予測。内容のハッシュを results.json に残す
    submission.csv  提出ファイル（utils/submission.py で検査してから提出）。内容のハッシュを results.json に残す
    run_status.json 実行中の印。始めるときに書き、results.json を書いたら消す。
                    これだけが残っていれば「実行中か、途中で落ちた」実行
"""

from __future__ import annotations

import hashlib
import io
import json
import subprocess
from datetime import UTC, datetime
from enum import Enum
from pathlib import Path

import numpy as np
import pandas as pd

from utils import evaluator
from utils.cv import CVResult, target_dtype
from utils.folds import FOLD_COL
from utils.folds import fold_fingerprint as table_fingerprint

RESULTS_FILE = "results.json"
OOF_FILE = "oof.csv"
TEST_PRED_FILE = "test_pred.csv"
SUBMISSION_FILE = "submission.csv"
STATUS_FILE = "run_status.json"
RUN_FILES = (RESULTS_FILE, OOF_FILE, TEST_PRED_FILE, SUBMISSION_FILE)
# 3: submission.sha256（提出してよいファイルか）と cv.target_dtype（CV を確かめ直せるか）を足した
# 4: oof.sha256（学習のあとで書き換えられていないか）を足した
# 5: folds.validation（学習したときに確かめた [validation] の条件）と test_pred.sha256（CV と同じ実行の予測か）を足した
# 3 と 4 の項目が無い以前の成果物は、読めるが、提出や比較には使えない。5 の項目が無い成果物は、[validation] に条件が
# 書いてあれば比較に使えず、テスト予測をアンサンブルに混ぜられない
SCHEMA_VERSION = 5
# results.json の項目の型。無い項目は許すが、あるのに型が違えば壊れた記録とみなす（load_results）
RECORD_TYPES = {
    "exp_name": str,
    "metric": dict,
    "cv": dict,
    "comparable": bool,
    "not_comparable_reasons": list,
    "debug": bool,
    "folds": dict,
    "target": dict,
    "git": dict,
    "evaluator": dict,
    "oof": dict,
    "test_pred": dict,
    "submission": dict,
}
# 入れ子の項目の型。ファイルを作らなかった実行のハッシュや、呼び出し側が渡さなかった項目は null になるので、None も記録として読む
NESTED_TYPES = {
    "cv": {"used_folds": list, "all_folds": list, "target_dtype": (str, type(None))},
    "folds": {"validation": (dict, type(None))},
    "oof": {"sha256": (str, type(None))},
    "test_pred": {"sha256": (str, type(None))},
    "submission": {"sha256": (str, type(None))},
}


class ArtifactError(ValueError):
    pass


def start_run(output_dir, exp_name: str = "") -> Path:
    """実行の最初に呼ぶ。前回の成果物を消し、「実行中」の印を置く。

    途中で落ちた再実行のあとに、前回の results.json が成功した結果のように残るのを防ぐ。
    データの読み込みで落ちる場合にも効くよう、実験側（pipeline.run）の先頭で呼ぶ。
    印は save_results が消す。印だけが残っている実行を、台帳は比較対象から外す。
    """
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    for name in RUN_FILES:
        (output_dir / name).unlink(missing_ok=True)
    record = {
        "status": "running",
        "exp_name": exp_name,
        "started_at": datetime.now(UTC).isoformat(timespec="seconds"),
    }
    path = output_dir / STATUS_FILE
    path.write_text(json.dumps(record, ensure_ascii=False) + "\n", encoding="utf-8")
    return path


def file_sha256(path) -> str:
    """ファイルの内容の SHA-256。提出ファイルが、その実行の書いたものかを確かめるのに使う。"""
    with Path(path).open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def git_info(root: Path | None = None) -> dict:
    """現在のコミットと、未コミットの変更があるかを返す。git が無ければ None を入れる。"""
    root = root or evaluator.project_root()

    def run(*args: str) -> str | None:
        try:
            out = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, timeout=10)
        except (OSError, subprocess.SubprocessError):
            return None
        return out.stdout.strip() if out.returncode == 0 else None

    status = run("status", "--porcelain")
    return {
        "commit": run("rev-parse", "HEAD"),
        "branch": run("rev-parse", "--abbrev-ref", "HEAD"),
        "dirty": None if status is None else bool(status),
    }


def _columns(prefix: str, values: np.ndarray) -> dict[str, np.ndarray]:
    values = np.asarray(values)
    if values.ndim == 1:
        return {prefix: values}
    if values.ndim == 2:
        return {f"{prefix}_{i}": values[:, i] for i in range(values.shape[1])}
    raise ArtifactError(f"{prefix} は1次元か2次元にしてください: shape={values.shape}")


def save_oof(output_dir, ids, y_true, oof, folds, *, id_col: str = "id") -> Path:
    """OOF を id・fold・正解と一緒に保存する。行数が合わなければエラー。"""
    ids = np.asarray(ids)
    n = len(ids)
    for name, arr in (("y_true", y_true), ("oof", oof), ("folds", folds)):
        if len(np.asarray(arr)) != n:
            raise ArtifactError(f"{name} の行数 {len(np.asarray(arr))} が ids の行数 {n} と合いません")
    if pd.Series(ids).duplicated().any():
        raise ArtifactError("ids が重複しています")
    frame = pd.DataFrame({id_col: ids, FOLD_COL: np.asarray(folds)})
    for key, col in {**_columns("target", y_true), **_columns("pred", oof)}.items():
        frame[key] = col
    path = Path(output_dir) / OOF_FILE
    path.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(path, index=False)
    return path


def save_test_pred(output_dir, ids, test_pred, *, id_col: str = "id") -> Path:
    ids = np.asarray(ids)
    test_pred = np.asarray(test_pred)
    if len(test_pred) != len(ids):
        raise ArtifactError(f"test_pred の行数 {len(test_pred)} が ids の行数 {len(ids)} と合いません")
    if not np.isfinite(test_pred.astype(float)).all():
        raise ArtifactError("test_pred に NaN/inf があります")
    frame = pd.DataFrame({id_col: ids})
    for key, col in _columns("pred", test_pred).items():
        frame[key] = col
    path = Path(output_dir) / TEST_PRED_FILE
    path.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(path, index=False)
    return path


def _value_columns(frame: pd.DataFrame, prefix: str) -> list[str]:
    # 先頭列は id。id 列の名前が target_id や pred_id でも、値の列として数えない
    return [c for c in frame.columns[1:] if c == prefix or c.startswith(f"{prefix}_")]


def pred_columns(frame: pd.DataFrame) -> list[str]:
    """予測の列（pred または pred_0, pred_1, ...）。先頭の id 列は含めない。"""
    return _value_columns(frame, "pred")


def target_columns(frame: pd.DataFrame) -> list[str]:
    """正解の列（target または target_0, ...）。先頭の id 列は含めない。"""
    return _value_columns(frame, "target")


def _csv(source):
    """pd.read_csv に渡す読み元。bytes（ハッシュを確かめ終わったファイルの中身）も、ファイルと同じように読めるようにする。"""
    return io.BytesIO(source) if isinstance(source, bytes) else source


def read_id_csv(source, id_col: str | None = None) -> pd.DataFrame:
    """CSV（パスか、読み込み済みの中身の bytes）を、id 列（既定は先頭の列）だけ文字列のまま読む。

    pandas の既定の読み方だと "001" が 1 に、"NA" が欠損に変わり、id での突き合わせや
    提出ファイルの id が壊れる。値の列は通常どおり読む（空欄や "nan" は欠損になる）。
    """
    label = "CSV" if isinstance(source, bytes) else source
    columns = list(pd.read_csv(_csv(source), nrows=0).columns)
    if not columns:
        raise ArtifactError(f"{label} に列がありません")
    id_col = id_col or columns[0]
    if id_col not in columns:
        raise ArtifactError(f"{label} に id 列 {id_col!r} がありません（列: {columns}）")
    # round_trip: 書いた値とビット単位で同じ値を読む（既定の高速な読み方は、最後の桁がずれることがある）
    frame = pd.read_csv(_csv(source), float_precision="round_trip")
    ids = pd.read_csv(_csv(source), usecols=[id_col], dtype=str, keep_default_na=False)[id_col]
    frame[id_col] = ids.to_numpy()
    return frame


def _oof_source(source) -> bytes | Path:
    """oof.csv の読み元。フォルダを渡したらその中の oof.csv、bytes を渡したらその中身。"""
    if isinstance(source, bytes):
        return source
    path = Path(source)
    return path / OOF_FILE if path.is_dir() else path


def load_oof(source) -> pd.DataFrame:
    """oof.csv を読む。ディレクトリを渡したらその中の oof.csv を読む。id は文字列のまま読む。

    読み込み済みの中身（bytes）も渡せる。ハッシュを確かめた中身と、採点や混ぜ合わせに使う中身を同じにするため。
    """
    source = _oof_source(source)
    frame = read_id_csv(source)
    if FOLD_COL not in frame.columns or not pred_columns(frame) or not target_columns(frame):
        label = OOF_FILE if isinstance(source, bytes) else source
        raise ArtifactError(f"{label} は oof.csv の形式（id, fold, target*, pred*）ではありません")
    return frame


def oof_targets(source, dtype: str = "") -> np.ndarray:
    """oof.csv の正解を、採点したときの型（results.json の cv.target_dtype）で返す。1列なら1次元にする。

    float32 の正解は CSV から float64 で読むと末尾がずれ、"001" や "NA" のようなラベルは数値や欠損に
    変わる。採点し直すときに、学習したときと同じ値になるようにする。dtype を省略すると、読んだままの型で返す。
    整数の型に入らない値（uint8 の 256 など）は、別の値に変わる前にエラーにする。source は load_oof と同じ。
    """
    source = _oof_source(source)
    columns = target_columns(pd.read_csv(_csv(source), nrows=0))
    if dtype == "str":
        frame = pd.read_csv(_csv(source), usecols=columns, dtype=str, keep_default_na=False)
    else:
        frame = pd.read_csv(_csv(source), usecols=columns, float_precision="round_trip")
    values = frame[columns].to_numpy()
    if dtype not in ("", "str"):
        try:
            kind = np.dtype(dtype)
        except (TypeError, ValueError) as exc:  # 型の名前でない文字列（壊れた記録）
            raise ArtifactError(f"記録された正解の型（{dtype!r}）を型として読めません") from exc
        with np.errstate(invalid="ignore"):  # 欠損を整数にする警告。変わったかどうかは次の行で確かめる
            restored = values.astype(kind)
        if restored.dtype.kind in "iub" and not (restored == values).all():
            raise ArtifactError(f"{OOF_FILE} の正解に、記録された型（{dtype}）では表せない値があります")
        values = restored
    return values[:, 0] if values.shape[1] == 1 else values


def target_fingerprint(ids, y) -> str:
    """正解ラベルの内容を表す短いハッシュ（行の順番には依存しない）。

    目的変数を変換したまま採点した実験（log を取ったままなど）は、指標の値が別物になる。
    正解が同じ実験どうしだけを比べられるよう、results.json に記録する。
    数値は float32 に丸めてから比べる。同じ正解を float32 で読んだ実験と float64 で読んだ実験、
    メモリ上の値と oof.csv から読み直した値が、別の正解として扱われないようにするため
    （float32 で区別できない違いだけの正解は、同じ正解とみなす）。
    文字列のラベルは、数字だけでも文字列のまま区別する（"01" と "1" は別のラベル）。
    """
    order = np.argsort(np.asarray(ids).astype(str), kind="stable")
    values = np.asarray(y)[order]
    if values.ndim == 2 and values.shape[1] == 1:
        values = values[:, 0]  # (n, 1) と (n,) は同じ正解として扱う
    if values.dtype == object and target_dtype(values) != "str":
        try:  # 数値を object 型で持っているだけなら、数値として扱う
            values = values.astype(np.float64)
        except (TypeError, ValueError):
            pass
    digest = hashlib.sha256(str(values.shape[1:]).encode())
    if np.issubdtype(values.dtype, np.number) or np.issubdtype(values.dtype, np.bool_):
        canonical = np.ascontiguousarray(values, dtype=np.float32) + np.float32(0.0)  # -0.0 は 0.0 に揃える
        canonical[np.isnan(canonical)] = np.nan  # NaN のビット表現を1つに揃える
        digest.update(canonical.tobytes())
    else:
        digest.update("\x1f".join(str(v) for v in values.ravel()).encode())
    return digest.hexdigest()[:12]


def _jsonable(value):
    if isinstance(value, dict):
        return {str(k): _jsonable(v) for k, v in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [_jsonable(v) for v in value]
    if isinstance(value, np.generic):
        return value.item()
    if isinstance(value, np.ndarray):
        return value.tolist()
    if isinstance(value, Path):
        return str(value)
    if isinstance(value, Enum):
        return value.name  # 設定の列挙型は名前で残す（Hydra の yaml と同じ表記。推論側が名前から戻す）
    return value


def not_comparable_reasons(
    *, partial: bool, debug: bool, evaluator_state: dict, row_subset: bool, extra: list[str] | None = None
) -> list[str]:
    """この実行を他の実験と比べてはいけない理由の一覧（空なら比較可能）。"""
    reasons = list(extra or [])
    if debug:
        reasons.append("debug 実行")
    if partial:
        reasons.append("一部の fold だけ")
    if evaluator_state.get("status") == "changed":
        reasons.append("評価器が凍結後に変更されている")
    if row_subset:
        reasons.append("学習データの一部の行だけ")
    return reasons


def record_state_reasons(record: dict) -> list[str]:
    """results.json の状態（debug・回した fold・評価器・行数）から分かる、他の実験と比べてはいけない理由。

    comparable と not_comparable_reasons の欄は見ない。この2つが状態と食い違う記録を見分けるのに使う。
    load_results で読めた記録なら、ほかの項目が壊れていても例外にしない。
    """
    cv, folds = record.get("cv") or {}, record.get("folds") or {}
    used, every = ({str(fold) for fold in cv.get(key) or []} for key in ("used_folds", "all_folds"))
    return not_comparable_reasons(
        partial=used != every,
        debug=bool(record.get("debug")),
        evaluator_state=record.get("evaluator") or {},
        row_subset=folds.get("n_table") is not None and folds["n_table"] != cv.get("n_rows"),
    )


def save_results(
    output_dir,
    *,
    exp_name: str,
    cv: CVResult,
    config: dict | None = None,
    seed: int | None = None,
    fold_fingerprint: str | None = None,
    target_fp: str | None = None,
    n_fold_table: int | None = None,
    debug: bool = False,
    git: dict | None = None,
    evaluator_state: dict | None = None,
    not_comparable: list[str] | None = None,
    validation: dict | None = None,
    extra: dict | None = None,
    root: Path | None = None,
) -> Path:
    """results.json を書く。集計（tools/collect_results.py）はこのファイルだけを読む。

    git と evaluator_state は、学習を始める時点の状態を渡す（省略すると今の状態を使う。
    学習中のコミットや編集が、結果の記録に混ざらないようにするため）。
    debug 実行・一部 fold だけの実行・評価器が変更された状態での実行・行を絞った実行は
    `comparable: false` になり、ベスト更新の対象外になる。呼び出し側が知っている理由
    （比較不可の実験を混ぜたアンサンブルなど）は not_comparable で足す。
    validation は、学習の前に確かめた [validation] の条件（utils/runner.py が渡す）。渡さなければ、どの条件も
    確かめていない実行として記録する。
    fold_fingerprint・target_fp・cv.target_dtype のうち渡されなかったものは、先に保存した oof.csv から取る。
    """
    root = root or evaluator.project_root()
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    state = dict(evaluator_state) if evaluator_state is not None else evaluator.verify(root)
    if "digest" not in state:
        state["digest"] = evaluator.code_digest(root)
    row_subset = n_fold_table is not None and cv.n_rows != n_fold_table
    reasons = not_comparable_reasons(
        partial=cv.is_partial, debug=debug, evaluator_state=state, row_subset=row_subset, extra=not_comparable
    )
    cv_record = cv.to_dict()
    if (output_dir / OOF_FILE).exists() and not (fold_fingerprint and target_fp and cv_record["target_dtype"]):
        oof = load_oof(output_dir)
        y = oof_targets(output_dir, cv_record["target_dtype"] or "")
        cv_record["target_dtype"] = cv_record["target_dtype"] or target_dtype(y)
        fold_fingerprint = fold_fingerprint or table_fingerprint(oof[[oof.columns[0], FOLD_COL]])
        target_fp = target_fp or target_fingerprint(oof[oof.columns[0]], y)

    def written(name: str) -> dict:
        path = output_dir / name
        return {"sha256": file_sha256(path) if path.exists() else None}

    record = {
        "schema_version": SCHEMA_VERSION,
        "exp_name": exp_name,
        "created_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "metric": {"name": cv.metric_name, "greater_is_better": cv.greater_is_better},
        "cv": cv_record,
        "comparable": not reasons,
        "not_comparable_reasons": reasons,
        "debug": bool(debug),
        "seed": seed,
        "folds": {"fingerprint": fold_fingerprint, "n_table": n_fold_table, "validation": validation},
        "target": {"fingerprint": target_fp},
        "git": git if git is not None else git_info(root),
        "evaluator": state,
        "elapsed_sec": round(cv.elapsed_sec, 3),
        "artifacts": {
            name: name for name in (OOF_FILE, TEST_PRED_FILE, SUBMISSION_FILE) if (output_dir / name).exists()
        },
        "oof": written(OOF_FILE),
        "test_pred": written(TEST_PRED_FILE),
        "submission": written(SUBMISSION_FILE),
        "config": config or {},
        "extra": extra or {},
    }
    path = output_dir / RESULTS_FILE
    # default=str: 設定に JSON にできない型が入っていても、学習が終わったあとの保存で落とさない
    text = json.dumps(_jsonable(record), ensure_ascii=False, indent=2, default=str)
    path.write_text(text + "\n", encoding="utf-8")
    (output_dir / STATUS_FILE).unlink(missing_ok=True)  # 結果が書けたので「実行中」の印を外す
    return path


def load_results(path) -> dict:
    """results.json を読む。JSON として読めても、項目の型が違う（壊れた）記録は ArtifactError にする。"""
    path = Path(path)
    if path.is_dir():
        path = path / RESULTS_FILE
    record = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(record, dict):
        raise ArtifactError(f"{path.name} の中身が記録の形をしていません")
    wrong = [key for key, kind in RECORD_TYPES.items() if key in record and not isinstance(record[key], kind)]
    for parent, kinds in NESTED_TYPES.items():
        inner = record.get(parent, {}) if parent not in wrong else {}
        wrong += [f"{parent}.{key}" for key, kind in kinds.items() if key in inner and not isinstance(inner[key], kind)]
    if "not_comparable_reasons" not in wrong and not all(
        isinstance(reason, str) for reason in record.get("not_comparable_reasons", [])
    ):
        wrong.append("not_comparable_reasons")
    if wrong:
        raise ArtifactError(f"{path.name} の項目の型が違います: {', '.join(wrong)}")
    return record
