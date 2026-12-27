"""サンプル実験用の合成データ（実コンペでは使わない）。

設計ドキュメント: docs/agentic_kaggle.md（「実験フォルダの構成」）
関連: experiments/exp000_sample/pipeline.py, experiments/expA00_sample/pipeline.py

テンプレートを新しい環境に入れた直後に、データ無しでパイプラインが最後まで通ることを
確かめるためのもの。線形の成分と交互作用の成分を混ぜてあり、線形モデルと木のモデルで
誤差の出方が変わるので、アンサンブルの手順も試せる。
"""

from __future__ import annotations

import numpy as np
import pandas as pd

ID_COL = "id"
TARGET_COL = "target"


def make_sample_data(
    n_train: int = 500,
    n_test: int = 200,
    n_features: int = 10,
    seed: int = 0,
    noise: float = 0.5,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """(train, test, sample_submission) を返す。同じ引数なら常に同じデータになる。"""
    if n_features < 2:
        raise ValueError("n_features は 2 以上にしてください")
    rng = np.random.default_rng(seed)
    n = n_train + n_test
    features = rng.normal(size=(n, n_features))
    coef = rng.normal(size=n_features)
    # 交互作用の強さは、線形モデルと木のモデルがほぼ互角になり、混ぜると良くなる程度にしてある
    signal = features @ coef + 1.0 * features[:, 0] * features[:, 1]
    target = signal + rng.normal(scale=noise, size=n)

    frame = pd.DataFrame(features, columns=[f"f{i}" for i in range(n_features)])
    frame.insert(0, ID_COL, np.arange(n))
    train = frame.iloc[:n_train].assign(**{TARGET_COL: target[:n_train]}).reset_index(drop=True)
    test = frame.iloc[n_train:].reset_index(drop=True)
    sample_submission = pd.DataFrame({ID_COL: test[ID_COL].to_numpy(), TARGET_COL: 0.0})
    return train, test, sample_submission
