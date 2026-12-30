"""exp000_sample の本体: 合成データに Ridge 回帰を当てる最小の実験。

設計ドキュメント: docs/agentic_kaggle.md（「実験フォルダの構成」）
関連: run.py（Hydra の入口）, utils/runner.py（共通の流れ）, utils/sample_data.py,
      kernel/inference.py（コードコンペでは推論側がこのファイルを import する）

このファイルは Hydra にも wandb にも依存しない。テストと Kaggle の推論ノートブックから
そのまま import できるようにするため。
（ExpConfig は Hydra の構造化設定として登録されるので、型注釈を文字列化する
`from __future__ import annotations` はこのファイルでは使わない）

新しい実験を作るとき:
  1. フォルダごとコピーする（人間用 exp{NNN}_名前 / Claude 用 exp{A-Z}{NN}_名前）
  2. load_data・make_fit_predict・make_submission を書き換える
  3. 分割・採点・保存は utils/ の共通コードに任せ、ここに書き直さない
"""

from collections.abc import Callable
from dataclasses import asdict, dataclass, field, is_dataclass
from pathlib import Path

import pandas as pd
from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler

from utils.cv import CVResult
from utils.runner import ExperimentData, run_experiment, start_run
from utils.sample_data import ID_COL, TARGET_COL, make_sample_data
from utils.seed import seed_everything


@dataclass
class ExpConfig:
    debug: bool = False
    seed: int = 7  # モデルの seed
    folds: list[int] = field(default_factory=lambda: [0, 1, 2, 3, 4])  # 回す fold
    # 共有 fold。seed を変えても分割は変えない。条件を変えるなら fold_name も変える
    fold_name: str = "sample"
    fold_strategy: str = "kfold"
    n_splits: int = 5
    fold_seed: int = 42
    # モデル
    alpha: float = 1.0
    # サンプル用の合成データ（実コンペでは消す）
    n_train: int = 500
    n_test: int = 200
    n_features: int = 10
    data_seed: int = 0


def load_data(cfg, input_dir) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """(train, test, sample_submission) を返す。

    実コンペでは input_dir/<slug>/ の train.csv・test.csv・sample_submission.csv を読む。
    ここで行を落としたり並べ替えたりしない（落とすなら理由と件数をログに出す）。
    """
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
        # 標準化の平均・分散も学習側の行だけから求める（検証側を混ぜるとリークになる）
        scaler = StandardScaler().fit(x_train[train_idx])
        model = Ridge(alpha=cfg.alpha, random_state=cfg.seed)
        model.fit(scaler.transform(x_train[train_idx]), y_train[train_idx])
        return model.predict(scaler.transform(x_train[valid_idx])), model.predict(scaler.transform(x_test))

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
