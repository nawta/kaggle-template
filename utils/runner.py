"""実験1回ぶんの共通の流れ（seed 固定 → 共有 fold → CV → 成果物の保存）。

設計ドキュメント: docs/agentic_kaggle.md（「実験フォルダの構成」）
関連: utils/cv.py, utils/folds.py, utils/artifacts.py, utils/submission.py,
      experiments/exp000_sample/pipeline.py（呼び出し例）, tests/test_sample_experiment.py

実験フォルダ側に書くのは「データの読み方・特徴量・モデル」だけにして、
分割・採点・保存の形式はここで全実験共通にする。形式が揃っているので、
どの実験の OOF もそのままアンサンブル（tools/hill_climb.py）と誤差分析に回せる。
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from utils import artifacts
from utils.cv import CVResult, run_cv
from utils.folds import load_or_make_folds
from utils.seed import seed_everything
from utils.submission import assert_valid_submission

SUBMISSION_FILE = "submission.csv"


@dataclass
class ExperimentData:
    """共通の流れが必要とする最小限のデータ。特徴量やモデルは fit_predict の中に閉じ込める。"""

    train_ids: np.ndarray
    y: np.ndarray
    test_ids: np.ndarray | None = None
    groups: np.ndarray | None = None
    sample_submission: pd.DataFrame | None = None
    id_col: str = "id"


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
        make_submission: `(test_ids, test_pred) -> DataFrame`。sample_submission があれば形式を検査する。
    """
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    seed_everything(seed)

    folds, fingerprint = load_or_make_folds(
        fold_path,
        data.train_ids,
        y=data.y if fold_strategy in ("stratified", "stratified_group") else None,
        groups=data.groups,
        n_splits=n_splits,
        seed=fold_seed,
        strategy=fold_strategy,
        stratify_bins=stratify_bins,
        id_col=data.id_col,
    )
    selected = None if use_folds is None else [int(f) for f in use_folds]
    if debug:
        selected = (selected or sorted(int(f) for f in np.unique(folds) if f >= 0))[:1]
        if logger is not None:
            logger.info(f"debug: fold {selected} だけを回します（結果は比較対象外）")

    cv = run_cv(data.y, folds, fit_predict, use_folds=selected, train_on=train_on, logger=logger)

    artifacts.save_oof(output_dir, data.train_ids, data.y, cv.oof, folds, id_col=data.id_col)
    if cv.test_pred is not None and data.test_ids is not None:
        artifacts.save_test_pred(output_dir, data.test_ids, cv.test_pred, id_col=data.id_col)
        if make_submission is not None:
            submission = make_submission(data.test_ids, cv.test_pred)
            if data.sample_submission is not None:
                assert_valid_submission(submission, data.sample_submission)
            submission.to_csv(output_dir / SUBMISSION_FILE, index=False)

    artifacts.save_results(
        output_dir,
        exp_name=exp_name,
        cv=cv,
        config=config,
        seed=seed,
        fold_fingerprint=fingerprint,
        debug=debug,
    )
    return cv
