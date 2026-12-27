"""実験1回ぶんの共通の流れ（seed 固定 → 共有 fold → CV → 成果物の保存）。

設計ドキュメント: docs/agentic_kaggle.md（「実験フォルダの構成」）
関連: utils/cv.py, utils/folds.py, utils/artifacts.py, utils/submission.py,
      experiments/exp000_sample/pipeline.py（呼び出し例）, tests/test_runner.py

実験フォルダ側に書くのは「データの読み方・特徴量・モデル」だけにして、
分割・採点・保存の形式はここで全実験共通にする。形式が揃っているので、
どの実験の OOF もそのままアンサンブル（tools/hill_climb.py）と誤差分析に回せる。
"""

from __future__ import annotations

import hashlib
import re
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from utils import artifacts, evaluator
from utils import competition as competition_config
from utils.cv import CVResult, run_cv
from utils.folds import load_or_make_folds
from utils.seed import seed_everything
from utils.submission import assert_valid_submission

SUBMISSION_FILE = "submission.csv"
MAX_RUN_NAME = 100


@dataclass
class ExperimentData:
    """共通の流れが必要とする最小限のデータ。特徴量やモデルは fit_predict の中に閉じ込める。"""

    train_ids: np.ndarray
    y: np.ndarray
    test_ids: np.ndarray | None = None
    groups: np.ndarray | None = None
    sample_submission: pd.DataFrame | None = None
    id_col: str = "id"


def run_name(choice: str, overrides=()) -> str:
    """出力フォルダの名前を決める。設定番号に、コマンドラインで上書きした項目を足す。

    例: exp=001 → "001" / exp=001 exp.seed=1 → "001_seed=1" / exp=001 exp.debug=true → "001_debug"

    上書きした実行や debug 実行が、同じ番号の本番の結果を黙って上書きしないようにするため。
    `env.*`（出力先などの環境）の上書きは名前に含めない。
    """
    extras, debug = [], False
    for raw in overrides:
        item = str(raw).strip().lstrip("+~")
        if not item.startswith("exp."):
            continue
        key, _, value = item[len("exp.") :].partition("=")
        if key == "debug":
            debug = value.strip().lower() == "true"
            continue
        extras.append(re.sub(r"[^\w.=-]+", "-", f"{key}={value}"))
    name = "_".join([str(choice), *sorted(extras)])
    if len(name) > MAX_RUN_NAME:  # 上書きが多いときは、短い名前 + 内容のハッシュにする
        name = f"{name[: MAX_RUN_NAME - 9]}_{hashlib.sha256(name.encode()).hexdigest()[:8]}"
    return f"{name}_debug" if debug else name


def _clear_previous(output_dir: Path) -> None:
    """前回の成果物を消す。途中で落ちた再実行が、前回の結果のせいで成功に見えるのを防ぐ。"""
    for name in (artifacts.RESULTS_FILE, artifacts.OOF_FILE, artifacts.TEST_PRED_FILE, SUBMISSION_FILE):
        (output_dir / name).unlink(missing_ok=True)


def run_experiment(
    *,
    exp_name: str,
    output_dir,
    data: ExperimentData,
    fit_predict: Callable,
    seed: int,
    fold_path,
    fold_strategy: str = "kfold",
    n_splits: int = 5,
    fold_seed: int = 42,
    stratify_bins: int | None = None,
    use_folds=None,
    train_on: str = "rest",
    allow_row_subset: bool = False,
    make_submission: Callable | None = None,
    config: dict | None = None,
    debug: bool = False,
    logger=None,
) -> CVResult:
    """実験を1回実行し、oof.csv / test_pred.csv / submission.csv / results.json を書く。

    Args:
        fit_predict: `(train_idx, valid_idx, fold) -> (valid_pred, test_pred)`。utils.cv.run_cv を参照。
        seed: モデルの seed。fold の分割には使わない（seed を変えても分割は変わらない）。
        fold_path: 共有 fold 表の置き場所。無ければ fold_* の条件で作って保存する。
        use_folds: 回す fold。debug=True のときは先頭の1つだけ回す。
        train_on: "rest" か "past"（utils.cv.run_cv を参照）。results.json に記録される。
        allow_row_subset: 学習データが fold 表の一部の行だけでも続ける（結果は比較対象外になる）。
        make_submission: `(test_ids, test_pred) -> DataFrame`。sample_submission があれば形式を検査する。

    提出ファイルの作成や検査で失敗しても、CV の結果（results.json）は書いてから例外を送出する。
    """
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    _clear_previous(output_dir)
    # 学習を始める時点の状態を記録する（学習中のコミットや編集を結果に混ぜない）
    git_state = artifacts.git_info()
    evaluator_state = evaluator.verify()
    evaluator_state["digest"] = evaluator.code_digest()
    seed_everything(seed)

    assignment = load_or_make_folds(
        fold_path,
        data.train_ids,
        y=data.y if fold_strategy in ("stratified", "stratified_group") else None,
        groups=data.groups,
        n_splits=n_splits,
        seed=fold_seed,
        strategy=fold_strategy,
        stratify_bins=stratify_bins,
        id_col=data.id_col,
        allow_subset=allow_row_subset,
    )
    folds = assignment.folds
    if logger is not None:
        if assignment.created:
            logger.info(
                f"fold 表を新しく作りました: {fold_path}（{fold_strategy}, n_splits={n_splits}, seed={fold_seed}）"
            )
        if len(folds) != assignment.n_table:
            logger.warning(
                f"学習データは fold 表 {assignment.n_table} 行のうち {len(folds)} 行だけです（結果は比較対象外）"
            )
    selected = None if use_folds is None else [int(f) for f in use_folds]
    if debug:
        selected = (selected or sorted(int(f) for f in np.unique(folds) if f >= 0))[:1]
        if logger is not None:
            logger.info(f"debug: fold {selected} だけを回します（結果は比較対象外）")

    cv = run_cv(data.y, folds, fit_predict, use_folds=selected, train_on=train_on, seed=seed, logger=logger)

    artifacts.save_oof(output_dir, data.train_ids, data.y, cv.oof, folds, id_col=data.id_col)
    submission_error: Exception | None = None
    if cv.test_pred is not None and data.test_ids is not None:
        artifacts.save_test_pred(output_dir, data.test_ids, cv.test_pred, id_col=data.id_col)
        if make_submission is not None:
            try:
                submission = make_submission(data.test_ids, cv.test_pred)
                if data.sample_submission is not None:
                    settings = competition_config.load_competition().get("submission", {})
                    assert_valid_submission(
                        submission,
                        data.sample_submission,
                        id_col=settings.get("id_column") or None,
                        check_order=bool(settings.get("check_row_order", True)),
                    )
                submission.to_csv(output_dir / SUBMISSION_FILE, index=False)
            except Exception as exc:  # CV の結果は残してから知らせる
                submission_error = exc

    artifacts.save_results(
        output_dir,
        exp_name=exp_name,
        cv=cv,
        config=config,
        seed=seed,
        fold_fingerprint=assignment.fingerprint,
        target_fp=artifacts.target_fingerprint(data.train_ids, data.y),
        n_fold_table=assignment.n_table,
        debug=debug,
        git=git_state,
        evaluator_state=evaluator_state,
        extra={"submission_error": repr(submission_error)} if submission_error else None,
    )
    if submission_error is not None:
        raise submission_error
    return cv
