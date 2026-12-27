"""実験の成果物（OOF・テスト予測・results.json）の保存と読込。

設計ドキュメント: docs/agentic_kaggle.md（「実験台帳」）
関連: utils/cv.py（CVResult）, utils/evaluator.py（凍結状態）, tools/collect_results.py（集計）,
      tools/hill_climb.py（OOF を使うアンサンブル）, tests/test_artifacts.py

決まりごと（全実験で同じ形にする。アンサンブルと誤差分析がこの形を前提にする）:
  output/experiments/<exp>/<run>/
    results.json    CV・fold別スコア・seed・git・設定・凍結状態（機械可読の台帳の元）
    oof.csv         id, fold, target*, pred*   全学習行ぶん（未検証の行は pred が空）
    test_pred.csv   id, pred*                  fold 平均のテスト予測
    submission.csv  提出ファイル（utils/submission.py で検査してから提出）
"""

from __future__ import annotations

import json
import subprocess
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd

from utils import evaluator
from utils.cv import CVResult
from utils.folds import FOLD_COL

RESULTS_FILE = "results.json"
OOF_FILE = "oof.csv"
TEST_PRED_FILE = "test_pred.csv"
SCHEMA_VERSION = 1


class ArtifactError(ValueError):
    pass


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


def pred_columns(frame: pd.DataFrame) -> list[str]:
    return [c for c in frame.columns if c == "pred" or c.startswith("pred_")]


def target_columns(frame: pd.DataFrame) -> list[str]:
    return [c for c in frame.columns if c == "target" or c.startswith("target_")]


def load_oof(path) -> pd.DataFrame:
    """oof.csv を読む。ディレクトリを渡したらその中の oof.csv を読む。"""
    path = Path(path)
    if path.is_dir():
        path = path / OOF_FILE
    frame = pd.read_csv(path)
    if FOLD_COL not in frame.columns or not pred_columns(frame) or not target_columns(frame):
        raise ArtifactError(f"{path} は oof.csv の形式（id, fold, target*, pred*）ではありません")
    return frame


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
    return value


def save_results(
    output_dir,
    *,
    exp_name: str,
    cv: CVResult,
    config: dict | None = None,
    seed: int | None = None,
    fold_fingerprint: str | None = None,
    debug: bool = False,
    extra: dict | None = None,
    root: Path | None = None,
) -> Path:
    """results.json を書く。集計（tools/collect_results.py）はこのファイルだけを読む。

    debug 実行や一部 fold だけの実行は `comparable: false` になり、ベスト更新の対象外になる。
    """
    root = root or evaluator.project_root()
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    frozen = evaluator.verify(root)
    record = {
        "schema_version": SCHEMA_VERSION,
        "exp_name": exp_name,
        "created_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "metric": {"name": cv.metric_name, "greater_is_better": cv.greater_is_better},
        "cv": cv.to_dict(),
        "comparable": not (debug or cv.is_partial),
        "debug": bool(debug),
        "seed": seed,
        "folds": {"fingerprint": fold_fingerprint},
        "git": git_info(root),
        "evaluator": frozen,
        "elapsed_sec": round(cv.elapsed_sec, 3),
        "artifacts": {
            name: name for name in (OOF_FILE, TEST_PRED_FILE, "submission.csv") if (output_dir / name).exists()
        },
        "config": config or {},
        "extra": extra or {},
    }
    path = output_dir / RESULTS_FILE
    path.write_text(json.dumps(_jsonable(record), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return path


def load_results(path) -> dict:
    path = Path(path)
    if path.is_dir():
        path = path / RESULTS_FILE
    return json.loads(path.read_text(encoding="utf-8"))
