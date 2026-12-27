"""コードコンペ用の推論スクリプト（Kaggle の script kernel として実行する雛形）。

設計ドキュメント: docs/agentic_kaggle.md（「コードコンペの経路」）
関連: kernel/README.md, tools/push_kaggle.py（コードとこのスクリプトの送信）,
      experiments/<exp>/pipeline.py（学習と同じ前処理・モデルをここから import する）

ローカルでも Kaggle でも同じコードが動くよう、パスは引数で受ける:
  python kernel/inference.py --exp exp000_sample --code-dir . --output-dir tmp/kaggle_out

Kaggle 上では引数なしで動く（/kaggle/input 以下からコードとデータを探す）。
前処理・特徴量・モデルは experiments/<exp>/pipeline.py のものをそのまま使い、ここに書き写さない
（学習と推論で前処理がずれる事故を防ぐため）。
"""

from __future__ import annotations

import argparse
import importlib
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("WANDB_MODE", "offline")  # インターネット不可の環境で wandb が止まらないようにする

# TODO(competition): コンペに合わせて書き換える
EXP = "exp000_sample"  # 使う実験フォルダ
CODE_DATASET = "<slug>-code"  # tools/push_kaggle.py code で送った Dataset 名
KAGGLE_INPUT = Path("/kaggle/input")
KAGGLE_WORKING = Path("/kaggle/working")


def find_input(name: str, root: Path = KAGGLE_INPUT, max_depth: int = 3) -> Path | None:
    """/kaggle/input 以下から `name` という名前のフォルダを探す。

    入力の置き場所（/kaggle/input/<name> か /kaggle/input/competitions/<name> など）が
    変わっても動くよう、決め打ちせずに探す。
    """
    if not root.is_dir():
        return None
    level = [root]
    for _ in range(max_depth):
        children = [child for parent in level for child in sorted(parent.iterdir()) if child.is_dir()]
        for child in children:
            if child.name == name:
                return child
        level = children
    return None


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--exp", default=EXP, help="experiments/ 以下のフォルダ名")
    parser.add_argument("--code-dir", type=Path, default=None, help="utils/ や experiments/ があるフォルダ")
    parser.add_argument("--input-dir", type=Path, default=None, help="コンペのデータがあるフォルダ")
    parser.add_argument("--output-dir", type=Path, default=None, help="submission.csv の出力先")
    return parser.parse_args()


def main() -> None:
    started = time.time()
    args = parse_args()
    on_kaggle = KAGGLE_WORKING.is_dir()

    code_dir = args.code_dir or (find_input(CODE_DATASET) if on_kaggle else Path.cwd())
    if code_dir is None or not (code_dir / "utils").is_dir():
        raise SystemExit(f"コードが見つかりません: {code_dir}（CODE_DATASET か --code-dir を確認）")
    sys.path.insert(0, str(code_dir))
    output_dir = args.output_dir or (KAGGLE_WORKING if on_kaggle else Path("tmp/kaggle_out"))
    output_dir.mkdir(parents=True, exist_ok=True)
    input_dir = args.input_dir or (KAGGLE_INPUT if on_kaggle else code_dir / "input")

    pipeline = importlib.import_module(f"experiments.{args.exp}.pipeline")
    from utils.cv import run_cv
    from utils.folds import make_folds
    from utils.seed import seed_everything
    from utils.submission import assert_valid_submission

    cfg = pipeline.ExpConfig()
    seed_everything(cfg.seed)
    train, test, sample_submission = pipeline.load_data(cfg, input_dir)

    # TODO(competition): 重いモデルはローカルで学習し、tools/upload_model.py で送った重みを
    # ここで読み込んで予測するだけにする。下は「ノートブックの中で学習し直す」軽いモデル向けの例。
    # fold はこの場で作り直している（予測に使うだけで、CV の比較には使わない）。
    folds = make_folds(train[pipeline.ID_COL], n_splits=cfg.n_splits, seed=cfg.fold_seed, id_col=pipeline.ID_COL)[
        "fold"
    ].to_numpy()
    cv = run_cv(train[pipeline.TARGET_COL].to_numpy(), folds, pipeline.make_fit_predict(cfg, train, test))
    print(f"CV {cv.metric_name}={cv.cv_score:.6f}（ノートブック内での再学習）")

    submission = pipeline.make_submission(test[pipeline.ID_COL].to_numpy(), cv.test_pred)
    assert_valid_submission(submission, sample_submission)
    submission.to_csv(output_dir / "submission.csv", index=False)
    print(f"submission.csv を書き出しました: {output_dir}（{len(submission)} 行、{time.time() - started:.1f} 秒）")


if __name__ == "__main__":
    main()
