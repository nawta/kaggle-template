"""expA00_sample: Claude 用サンプル実験の入口（Hydra の設定読込と wandb の記録）。

設計ドキュメント: docs/agentic_kaggle.md（「実験フォルダの構成」）
関連: pipeline.py（実験の本体）, utils/env.py（EnvConfig）, utils/runner.py（共通の流れ）
命名規則: exp{A-Z}{NN}_ は Claude が実行する実験。方針を変えたらアルファベットを進める（AGENTS.md を参照）

実行（リポジトリのルートで）:
  uv run python -m experiments.expA00_sample.run exp=000            # exp/000.yaml を使う
  uv run python -m experiments.expA00_sample.run exp.debug=true     # 1 fold だけ・wandb 無効
"""

import sys
from dataclasses import dataclass, field
from pathlib import Path

import hydra
import wandb
from hydra.core.config_store import ConfigStore
from hydra.core.hydra_config import HydraConfig
from omegaconf import OmegaConf

from utils.env import EnvConfig
from utils.logger import get_logger
from utils.timing import trace

# 相対 import にしてある。フォルダをコピーしたとき、コピー元の pipeline を読んでしまう事故を防ぐため
from .pipeline import ExpConfig
from .pipeline import run as run_pipeline

WANDB_PROJECT_NAME = "kaggle-template"  # TODO: プロジェクト名に変更してください


####################
# Config 設定
####################
@dataclass
class Config:
    env: EnvConfig = field(default_factory=EnvConfig)
    exp: ExpConfig = field(default_factory=ExpConfig)


# hydra用にdefaultを設定
cs = ConfigStore.instance()
cs.store(name="default", group="env", node=EnvConfig)
cs.store(name="default", group="exp", node=ExpConfig)


####################
# 実験用コード
####################
@hydra.main(version_base=None, config_path=".", config_name="config")
def main(
    cfg: Config,
) -> None:  # Duck typing: cfgは実際にはDictConfigだが、Configクラスのように扱える
    exp_name = f"{Path(sys.argv[0]).parent.name}/{HydraConfig.get().runtime.choices.exp}"  # e.g. expA00_sample/default
    output_dir = Path(cfg.env.exp_output_dir) / exp_name
    output_dir.mkdir(parents=True, exist_ok=True)

    logger = get_logger(__name__, output_dir)
    logger.info("Start %s", exp_name)
    logger.info("output_dir: %s", output_dir)
    logger.info("Config: %s", cfg)

    exp_config = OmegaConf.to_container(cfg.exp, resolve=True)
    OmegaConf.save(cfg, output_dir / "config.yaml")  # 実行時の設定をそのまま残す

    wandb_run = wandb.init(
        project=WANDB_PROJECT_NAME,
        name=exp_name,
        notes=", ".join(HydraConfig.get().overrides.task),  # オーバーライドの内容
        config=exp_config,
        # debug 以外は指定しない。環境変数 WANDB_MODE（offline / disabled）が効くようにするため
        mode="disabled" if cfg.exp.debug else None,
    )
    try:
        with trace("run"):
            cv = run_pipeline(
                cfg.exp,
                exp_name=exp_name,
                output_dir=output_dir,
                input_dir=cfg.env.input_dir,
                folds_dir=cfg.env.folds_dir,
                config=exp_config,
                logger=logger,
            )
        wandb_run.log({f"fold{fold}/{cv.metric_name}": score for fold, score in cv.fold_scores.items()})
        wandb_run.summary.update(
            {
                f"cv/{cv.metric_name}": cv.cv_score,
                "cv/fold_mean": cv.fold_mean,
                "cv/fold_std": cv.fold_std,
                "cv/is_partial": cv.is_partial,
            }
        )
    finally:
        wandb_run.finish()


if __name__ == "__main__":
    main()
