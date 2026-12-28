"""共有 fold 表を作る CLI。

設計ドキュメント: docs/agentic_kaggle.md（「共有 fold」）
関連: utils/folds.py（本体）, utils/evaluator.py（作った表は凍結対象になる）, utils/competition.py（[validation] の条件）,
      utils/runner.py（同じ条件を学習の前にも確かめる）, tests/test_tools_misc.py

使い方（リポジトリのルートで）:
  python -m tools.make_folds --train input/<slug>/train.csv --id-col id \
      --strategy stratified --target-col target --n-splits 5 --seed 42

出力: output/folds/<name>.csv と、作成条件を書いた <name>.csv.meta.json
"""

from __future__ import annotations

import sys
from pathlib import Path

import click
import pandas as pd

from utils import competition as C
from utils import evaluator as E
from utils import folds as F


def forbidden_split(facts: dict, strategy: str, group_col: str | None) -> str:
    """作ろうとしている分割が、コンペの条件（competition.toml の [validation]）と合わなければ、その理由（合えば空文字）。

    合わない表は、作れても学習の前に utils/runner.py が止める。凍結したあとで気づくことにならないよう、作る前に確かめる。
    """
    required, group_column, time_column = (facts.get(k) or "" for k in ("strategy", "group_column", "time_column"))
    by_hand = "このツールでは作れないので、fold 列を自分で作り、utils.folds.save_folds で保存してください"
    if time_column:
        return f"[validation] の time_column は {time_column} です。時刻の順に切る分割は、{by_hand}"
    if required and strategy != required:
        fix = f"--strategy {required} を指定してください" if required in F.STRATEGIES else by_hand
        return f"[validation] の strategy は {required} ですが、--strategy は {strategy} です。{fix}"
    if group_column and group_col != group_column:
        return (
            f"[validation] の group_column は {group_column} ですが、--group-col は {group_col or '指定なし'} です。"
            f"--group-col {group_column} と、group を守る --strategy（{' か '.join(F.GROUP_STRATEGIES)}）を指定してください"
        )
    return ""


@click.command()
@click.option("--train", "train_path", required=True, type=click.Path(exists=True, dir_okay=False, path_type=Path))
@click.option("--id-col", required=True, help="行を一意に識別する列")
@click.option("--strategy", type=click.Choice(F.STRATEGIES), required=True, help="分割方法（自動では選ばない）")
@click.option("--target-col", default=None, help="stratified 系で使う目的変数の列")
@click.option("--group-col", default=None, help="group 系で使うグループの列")
@click.option("--n-splits", default=5, show_default=True)
@click.option("--seed", default=42, show_default=True)
@click.option("--stratify-bins", default=None, type=int, help="回帰の目的変数を分位ビンに切る数")
@click.option("--name", default="default", show_default=True, help="fold 表の名前")
@click.option("--force", is_flag=True, help="既存の表を上書きする（過去の実験と比較できなくなる）")
def main(
    train_path: Path,
    id_col: str,
    strategy: str,
    target_col: str | None,
    group_col: str | None,
    n_splits: int,
    seed: int,
    stratify_bins: int | None,
    name: str,
    force: bool,
) -> None:
    root = E.project_root()
    try:
        facts = C.load_competition(root)["validation"]
    except C.CompetitionError as exc:  # [validation] の綴りが違うまま分割を作ると、間違った表が凍結まで進む
        click.echo(f"エラー: {exc}", err=True)
        sys.exit(2)
    if reason := forbidden_split(facts, strategy, group_col):
        click.echo(f"エラー: {C.CONFIG_FILE} の {reason}", err=True)
        sys.exit(2)
    out = root / "output" / "folds" / f"{name}.csv"
    frozen = out.resolve() in E.frozen_paths(root)
    if out.exists() and not force:
        hint = "この表は凍結中です。" if frozen else ""
        click.echo(
            f"エラー: {out} は既にあります。{hint}別の --name にするか、--force で上書きしてください"
            "（上書きすると過去の実験の CV と比較できなくなります）",
            err=True,
        )
        sys.exit(2)
    if frozen:
        click.echo("警告: 凍結中の fold 表を作り直します。終わったら `make refreeze REASON=...` が必要です", err=True)

    cols = list(dict.fromkeys(c for c in (id_col, target_col, group_col) if c))
    if train_path.suffix == ".parquet":
        frame = pd.read_parquet(train_path)[cols]
    else:
        # id は文字列のまま読む（"001" を 1 に、"NA" を欠損にしない）。fold 表は id を文字列で持つので、
        # 実験側でも同じ表記で読めていれば一致する。目的変数と group は通常どおり読む
        frame = pd.read_csv(train_path, usecols=cols)
        frame[id_col] = pd.read_csv(train_path, usecols=[id_col], dtype=str, keep_default_na=False)[id_col].to_numpy()
    try:
        folds = F.make_folds(
            frame[id_col],
            y=frame[target_col] if target_col else None,
            groups=frame[group_col] if group_col else None,
            n_splits=n_splits,
            seed=seed,
            strategy=strategy,
            stratify_bins=stratify_bins,
            id_col=id_col,
        )
    except F.FoldError as exc:
        click.echo(f"エラー: {exc}", err=True)
        sys.exit(1)
    F.save_folds(
        folds,
        out,
        meta={
            "strategy": strategy,
            "n_splits": n_splits,
            "seed": seed,
            "stratify_bins": stratify_bins,
            "source": str(train_path),
            "target_col": target_col,
            "group_col": group_col,
        },
    )
    click.echo(f"保存しました: {out.relative_to(root)}（fingerprint {F.fold_fingerprint(folds)}）")
    summary = F.fold_summary(folds[F.FOLD_COL], frame[target_col] if target_col else None)
    click.echo(summary.to_string(index=False))
    click.echo("分割に問題がなければ `make freeze` で評価器として固定してください")


if __name__ == "__main__":
    main()
