"""expA00_sample の本体: exp000_sample と同じデータ・同じ fold に、勾配ブースティングを当てる。

設計ドキュメント: docs/agentic_kaggle.md（「実験フォルダの構成」「アンサンブル」）
関連: run.py（Hydra の入口）, utils/runner.py（共通の流れ）, utils/sample_data.py,
      experiments/exp000_sample/pipeline.py（線形モデル版）, tools/hill_climb.py

Claude 用の実験フォルダ（exp{A-Z}{NN}_）の例。exp000_sample と違うのはモデルだけで、
共有 fold（fold_name="sample"）を使うので、2つの OOF はそのままアンサンブルできる:
  python -m tools.hill_climb output/experiments/exp000_sample/001 output/experiments/expA00_sample/001 --name sample

このファイルは Hydra にも wandb にも依存しない（ExpConfig は Hydra の構造化設定として
登録されるので、`from __future__ import annotations` は使わない）。
"""

from collections.abc import Callable
from dataclasses import asdict, dataclass, field, is_dataclass
from pathlib import Path

import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor

from utils.cv import CVResult
from utils.runner import ExperimentData, run_experiment, start_run
from utils.sample_data import ID_COL, TARGET_COL, make_sample_data
from utils.seed import seed_everything


@dataclass
class ExpConfig:
    debug: bool = False
    seed: int = 7  # モデルの seed
    folds: list[int] = field(default_factory=lambda: [0, 1, 2, 3, 4])  # 回す fold
    # 共有 fold。exp000_sample と同じ表を使う（条件を変えるなら fold_name も変える）
    fold_name: str = "sample"
    fold_strategy: str = "kfold"
    n_splits: int = 5
    fold_seed: int = 42
    # モデル
    learning_rate: float = 0.1
    max_iter: int = 200
    max_depth: int = 3
    # サンプル用の合成データ（実コンペでは消す）
    n_train: int = 500
    n_test: int = 200
    n_features: int = 10
    data_seed: int = 0


def load_data(cfg, input_dir) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """(train, test, sample_submission) を返す。実コンペでは input_dir/<slug>/ から読む。"""
    return make_sample_data(cfg.n_train, cfg.n_test, cfg.n_features, seed=cfg.data_seed)


def feature_columns(train: pd.DataFrame) -> list[str]:
    return [c for c in train.columns if c not in (ID_COL, TARGET_COL)]


def make_fit_predict(cfg, train: pd.DataFrame, test: pd.DataFrame) -> Callable:
    """fold ごとに呼ばれる関数を作る。学習データに fit する処理はすべてこの中で行う。"""
    cols = feature_columns(train)
    x_train = train[cols].to_numpy()
    y_train = train[TARGET_COL].to_numpy()
    x_test = test[cols].to_numpy()

    def fit_predict(train_idx, valid_idx, fold):
        # early_stopping は無効にしている。検証 fold を止め時の判断に使うと CV が楽観的になるため。
        # 使うなら学習側の行から止め時用のデータを切り出す
        model = HistGradientBoostingRegressor(
            learning_rate=cfg.learning_rate,
            max_iter=cfg.max_iter,
            max_depth=cfg.max_depth,
            early_stopping=False,
            random_state=cfg.seed,
        )
        model.fit(x_train[train_idx], y_train[train_idx])
        return model.predict(x_train[valid_idx]), model.predict(x_test)

    return fit_predict


def make_submission(test_ids, test_pred) -> pd.DataFrame:
    return pd.DataFrame({ID_COL: test_ids, TARGET_COL: test_pred})


def run(cfg, *, exp_name: str, output_dir, input_dir, folds_dir, config: dict | None = None, logger=None) -> CVResult:
    """実験を1回実行する。cfg は ExpConfig でも Hydra の DictConfig でもよい。"""
    # 前回の成果物を消し、「実行中」の印を置く。データの読み込みで落ちた再実行のあとに、
    # 前回の結果が成功した結果のように残るのを防ぐため、何よりも先に呼ぶ
    start_run(output_dir, exp_name)
    seed_everything(cfg.seed)  # データの読み込みや特徴量で乱数を使っても再現するよう、最初に固定する
    train, test, sample_submission = load_data(cfg, input_dir)
    if config is None and is_dataclass(cfg):
        config = asdict(cfg)
    data = ExperimentData(
        train_ids=train[ID_COL].to_numpy(),
        y=train[TARGET_COL].to_numpy(),
        test_ids=test[ID_COL].to_numpy(),
        sample_submission=sample_submission,
        id_col=ID_COL,
    )
    return run_experiment(
        exp_name=exp_name,
        output_dir=output_dir,
        data=data,
        fit_predict=make_fit_predict(cfg, train, test),
        seed=cfg.seed,
        fold_path=Path(folds_dir) / f"{cfg.fold_name}.csv",
        fold_strategy=cfg.fold_strategy,
        n_splits=cfg.n_splits,
        fold_seed=cfg.fold_seed,
        use_folds=list(cfg.folds),
        make_submission=make_submission,
        config=config,
        debug=cfg.debug,
        logger=logger,
    )
