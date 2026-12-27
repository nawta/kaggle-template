"""コードコンペ用の推論スクリプト（Kaggle の script kernel として実行する雛形）。

設計ドキュメント: docs/agentic_kaggle.md（「コードコンペの経路」）
関連: kernel/README.md, tools/push_kaggle.py（コードとこのスクリプトの送信）,
      experiments/<exp>/pipeline.py（学習と同じ処理をここから呼ぶ）, tests/test_tools_misc.py

ローカルでも Kaggle でも同じコードが動くよう、パスは引数で受ける:
  python kernel/inference.py --exp exp000_sample --run 001 --code-dir . --output-dir tmp/kaggle_out

Kaggle 上では引数なしで動く（/kaggle/input 以下からコードとデータを探す）。

学習のときと同じ結果になるよう、次の3つを学習と共有する（ここに書き写さない）:
  - 処理: experiments/<exp>/pipeline.py の `run` をそのまま呼ぶ
  - 設定: experiments/<exp>/exp/<run>.yaml を ExpConfig の既定値に重ねる（Hydra と同じ結果になる）
  - fold: コードの Dataset に入っている共有 fold 表（output/folds/）を使う。無ければ、設定と同じ
          条件で作る（分割方法・seed・group は pipeline が渡すものを使う）
"""

from __future__ import annotations

import argparse
import dataclasses
import importlib
import os
import shutil
import sys
import time
from pathlib import Path

os.environ.setdefault("WANDB_MODE", "offline")  # インターネット不可の環境で wandb が止まらないようにする

# TODO(competition): コンペに合わせて書き換える
COMPETITION = "<slug>"  # コンペの slug（/kaggle/input 以下のデータのフォルダ名）
EXP = "exp000_sample"  # 使う実験フォルダ
RUN = "001"  # 使う設定（experiments/<EXP>/exp/<RUN>.yaml）。"default" なら ExpConfig の既定値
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


def load_run_config(pipeline, exp_dir: Path, run: str):
    """ExpConfig の既定値に、exp/<run>.yaml の上書きを重ねた設定を返す。

    学習（Hydra）と同じ設定で推論するため。ExpConfig に無い項目が書かれていたら止める
    （綴りの違いで、学習と違う設定のまま推論するのを防ぐ）。
    """
    cfg = pipeline.ExpConfig()
    if run == "default":
        return cfg
    path = exp_dir / "exp" / f"{run}.yaml"
    if not path.is_file():
        raise SystemExit(f"設定ファイルがありません: {path}（--run か RUN を確認）")
    import yaml  # Kaggle のイメージに入っている。Hydra は推論側では使わない

    overrides = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    if not isinstance(overrides, dict):
        raise SystemExit(f"{path} は「項目: 値」の形で書いてください")
    overrides.pop("defaults", None)  # Hydra 用の指定（default@_here_）
    known = {f.name for f in dataclasses.fields(cfg)}
    unknown = sorted(set(overrides) - known)
    if unknown:
        raise SystemExit(f"{path} に ExpConfig に無い項目があります: {unknown}")
    return dataclasses.replace(cfg, **overrides)


def parse_args(argv=None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("--exp", default=EXP, help="experiments/ 以下のフォルダ名")
    parser.add_argument("--run", default=RUN, help='設定の番号（exp/<run>.yaml）。"default" は既定値')
    parser.add_argument("--competition", default=COMPETITION, help="コンペの slug（Kaggle 上で入力を探すのに使う）")
    parser.add_argument("--code-dir", type=Path, default=None, help="utils/ や experiments/ があるフォルダ")
    parser.add_argument("--input-dir", type=Path, default=None, help="コンペのデータがあるフォルダの親（input/）")
    parser.add_argument("--output-dir", type=Path, default=None, help="submission.csv の出力先")
    return parser.parse_args(argv)


def main(argv=None) -> None:
    started = time.time()
    args = parse_args(argv)
    on_kaggle = KAGGLE_WORKING.is_dir()

    code_dir = args.code_dir or (find_input(CODE_DATASET) if on_kaggle else Path.cwd())
    if code_dir is None or not (code_dir / "utils").is_dir():
        raise SystemExit(f"コードが見つかりません: {code_dir}（CODE_DATASET か --code-dir を確認）")
    code_dir = code_dir.resolve()
    sys.path.insert(0, str(code_dir))
    output_dir = args.output_dir or (KAGGLE_WORKING if on_kaggle else Path("tmp/kaggle_out"))
    output_dir.mkdir(parents=True, exist_ok=True)
    if args.input_dir is not None:
        input_dir = args.input_dir
    elif on_kaggle:
        # pipeline.load_data は <input_dir>/<slug>/ を読む。Kaggle 上の置き場所は探して決める
        competition_dir = None if "<" in args.competition else find_input(args.competition)
        input_dir = competition_dir.parent if competition_dir else KAGGLE_INPUT
    else:
        input_dir = code_dir / "input"

    pipeline = importlib.import_module(f"experiments.{args.exp}.pipeline")
    cfg = load_run_config(pipeline, code_dir / "experiments" / args.exp, args.run)
    if getattr(cfg, "debug", False):
        raise SystemExit("debug=true の設定では提出ファイルを作りません（1 fold だけの予測になるため）")

    # 学習のときと同じ fold 表を使う。コードの Dataset に入っていればそれを読む（読み取り専用でよい）
    work_dir = output_dir / "work"
    shipped = code_dir / "output" / "folds"
    fold_name = getattr(cfg, "fold_name", None)
    has_table = fold_name is not None and (shipped / f"{fold_name}.csv").is_file()
    folds_dir = shipped if has_table else work_dir / "folds"
    if not has_table:
        print("共有 fold 表がコードの中に無いので、設定と同じ条件で作ります（学習時と同じ表になるとは限りません）")

    # TODO(competition): 重いモデルはローカルで学習し、tools/upload_model.py で送った重みを
    # ここで読み込んで予測するだけにする。下は「ノートブックの中で学習し直す」軽いモデル向けの形。
    cv = pipeline.run(
        cfg,
        exp_name=f"{args.exp}/{args.run}",
        output_dir=work_dir,
        input_dir=input_dir,
        folds_dir=folds_dir,
    )
    print(f"CV {cv.metric_name}={cv.cv_score:.6f}（ノートブック内での再学習）")
    if cv.is_partial:
        print(f"注意: fold {cv.used_folds} だけで学習した予測です（全 fold は {cv.all_folds}）")

    produced = work_dir / "submission.csv"  # 形式の検査は pipeline.run（utils/runner.py）が済ませている
    if not produced.is_file():
        raise SystemExit("submission.csv が作られませんでした（pipeline.run が make_submission を渡しているか確認）")
    shutil.copyfile(produced, output_dir / "submission.csv")
    print(f"submission.csv を書き出しました: {output_dir}（{time.time() - started:.1f} 秒）")


if __name__ == "__main__":
    main()
