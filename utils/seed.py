"""乱数シードの固定。

設計ドキュメント: docs/agentic_kaggle.md（「再現性」）
関連: experiments/<exp>/pipeline.py（実験の最初に呼ぶ）, utils/cv.py（各 fold の学習の直前に呼ぶ）
"""

from __future__ import annotations

import os
import random

import numpy as np


def seed_everything(seed: int, *, deterministic: bool = False) -> None:
    """random / numpy / torch（入っていれば）のシードを固定する。

    deterministic=True にすると cuDNN を決定的にする（遅くなる）。
    PYTHONHASHSEED は子プロセスにだけ効く点に注意。
    """
    os.environ["PYTHONHASHSEED"] = str(seed)
    random.seed(seed)
    np.random.seed(seed)
    try:
        import torch
    except ImportError:
        return
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)
    if deterministic:
        torch.backends.cudnn.deterministic = True
        torch.backends.cudnn.benchmark = False
