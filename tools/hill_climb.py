"""OOF を使った hill climbing アンサンブル（重みの貪欲探索）。

設計ドキュメント: docs/agentic_kaggle.md（「アンサンブル」）
関連: utils/artifacts.py（oof.csv / test_pred.csv の形式）, competition/metric.py（指標）,
      tools/collect_results.py（結果は通常の実験と同じ台帳に載る）, tests/test_hill_climb.py

使い方（リポジトリのルートで）:
  python -m tools.hill_climb output/experiments/exp001_a/000 output/experiments/exp002_b/000 --name v1

やっていること（hill climbing。Caruana の ensemble selection に重みの線探索を足した形）:
  1. 単体で最良のモデルから始める
  2. 「いまのブレンド × (1 - w) + モデル × w」が最も良くなるモデルと重み w を探して採用する
  3. 改善が min-delta を下回ったら止める。重みは常に 0 以上・合計 1

守っていること:
  - すべての OOF が「同じ id・同じ正解・同じ fold」であることを確かめてから混ぜる
    （fold が違う OOF を混ぜると、アンサンブルの CV がリークで良く見える）
  - 一部 fold だけの OOF は受け付けない
  - 重みを OOF 全体で選んだスコアは楽観的なので、fold を跨いだ入れ子の評価（nested）も出す。
    他の実験と比べるときは nested の値を使う
  - 比較対象外の実験（debug・行を絞った実行・評価器が変更された状態の実行）を混ぜたら、
    アンサンブルも比較対象外として記録する
  - 指標が計算できない（NaN / inf）組み合わせが出たら止める。NaN は大小比較がすべて偽になり、
    黙って「改善なし」として扱われてしまうため
"""

from __future__ import annotations

import json
import sys
import time
from collections.abc import Callable
from pathlib import Path

import click
import numpy as np
import pandas as pd

from utils import artifacts as A
from utils import competition as C
from utils.cv import CVResult
from utils.folds import FOLD_COL, TRAIN_ONLY, fold_fingerprint


class EnsembleError(ValueError):
    pass


def load_runs(run_dirs: list[Path]) -> tuple[pd.DataFrame, dict[str, np.ndarray]]:
    """各実験の OOF を読み、先頭の実験の id 順にそろえて返す。

    戻り値: (id・fold・target を持つ基準の表, {実験名: 予測 (n, k)})
    """
    if len(run_dirs) < 2:
        raise EnsembleError("アンサンブルには2つ以上の実験が必要です")
    base: pd.DataFrame | None = None
    preds: dict[str, np.ndarray] = {}
    for run_dir in run_dirs:
        name = "/".join(Path(run_dir).parts[-2:])
        if name in preds:
            raise EnsembleError(f"同じ実験が2回指定されています: {name}")
        frame = A.load_oof(run_dir)
        id_col = frame.columns[0]
        if frame[id_col].duplicated().any():
            raise EnsembleError(f"{name}: OOF の id が重複しています")
        value_cols = [*A.target_columns(frame), *A.pred_columns(frame)]
        text_cols = [c for c in value_cols if not pd.api.types.is_numeric_dtype(frame[c])]
        if text_cols:
            raise EnsembleError(
                f"{name}: 数値でない列があります（{text_cols}）。重み付き平均は、予測が数値（回帰値や確率）で、"
                "正解も数値で保存された OOF にだけ使えます。ラベルを文字列で持つ場合は、数値に直して保存してください"
            )
        if base is None:
            base = frame
            base_id = id_col
        else:
            if set(frame[id_col].astype(str)) != set(base[base_id].astype(str)):
                raise EnsembleError(f"{name}: OOF の id の集合が {run_dirs[0]} と違います")
            frame = frame.set_index(frame[id_col].astype(str)).loc[base[base_id].astype(str)].reset_index(drop=True)
            if not (frame[FOLD_COL].to_numpy() == base[FOLD_COL].to_numpy()).all():
                raise EnsembleError(
                    f"{name}: fold の割り当てが {run_dirs[0]} と違います。"
                    "共有 fold（output/folds/）を使って学習し直した OOF だけを混ぜてください"
                )
            t_cols = A.target_columns(base)
            if A.target_columns(frame) != t_cols or not np.allclose(
                frame[t_cols].to_numpy(dtype=float), base[t_cols].to_numpy(dtype=float), equal_nan=True
            ):
                raise EnsembleError(f"{name}: 正解ラベルが {run_dirs[0]} と違います")
        pred = frame[A.pred_columns(frame)].to_numpy(dtype=float)
        scored = frame[FOLD_COL].to_numpy() != TRAIN_ONLY
        if not np.isfinite(pred[scored]).all():
            raise EnsembleError(f"{name}: OOF に未予測の行があります（全 fold を回した実験だけを指定してください）")
        if preds and pred.shape != next(iter(preds.values())).shape:
            raise EnsembleError(f"{name}: 予測の列数が他の実験と違います")
        preds[name] = pred
    assert base is not None
    return base, preds


def _squeeze(arr: np.ndarray) -> np.ndarray:
    return arr[:, 0] if arr.ndim == 2 and arr.shape[1] == 1 else arr


def hill_climb(
    y: np.ndarray,
    preds: dict[str, np.ndarray],
    metric_fn: Callable,
    greater_is_better: bool,
    *,
    max_iter: int = 50,
    min_delta: float = 0.0,
    weight_step: float = 0.02,
) -> tuple[dict[str, float], float, list[dict]]:
    """重み（0 以上・合計 1）、そのスコア、選択の履歴を返す。

    1回の反復で「どのモデルを、どの重みで混ぜるか」を格子探索する。重みを 1/2 ずつしか
    動かせない素朴な貪欲法だと、強いモデルに弱いモデルを少しだけ混ぜる解を見つけられないため。
    """
    if not 0.0 < weight_step < 1.0:
        raise EnsembleError(f"weight_step は 0 より大きく 1 より小さい値にしてください: {weight_step}")
    names = list(preds)
    sign = 1.0 if greater_is_better else -1.0
    grid = np.arange(weight_step, 1.0, weight_step)

    def evaluate(pred: np.ndarray) -> float:
        score = float(metric_fn(_squeeze(y), _squeeze(pred)))
        if not np.isfinite(score):
            raise EnsembleError(
                f"指標の値が有限ではありません（{score}）。正解や予測に欠損が無いか、"
                "指標がこのデータで計算できるか（1クラスしか無い fold など）を確認してください"
            )
        return score

    singles = {name: evaluate(preds[name]) for name in names}
    first = max(names, key=lambda n: sign * singles[n])
    weights = dict.fromkeys(names, 0.0)
    weights[first] = 1.0
    current = preds[first].copy()
    best = singles[first]
    history = [{"step": 0, "added": first, "weight": 1.0, "score": best}]

    for step in range(1, max_iter + 1):
        choice: tuple[float, str, float] | None = None
        for name in names:
            for w in grid:
                score = evaluate((1.0 - w) * current + w * preds[name])
                if choice is None or sign * (score - choice[0]) > 0:
                    choice = (score, name, float(w))
        assert choice is not None
        score, name, w = choice
        if sign * (score - best) <= min_delta:
            break
        weights = {k: v * (1.0 - w) for k, v in weights.items()}
        weights[name] += w
        current = (1.0 - w) * current + w * preds[name]
        best = score
        history.append({"step": step, "added": name, "weight": w, "score": best})

    total = sum(weights.values())
    return {name: weights[name] / total for name in names}, best, history


def blend(preds: dict[str, np.ndarray], weights: dict[str, float]) -> np.ndarray:
    return sum(weights[name] * preds[name] for name in preds)


def nested_oof(
    y: np.ndarray,
    folds: np.ndarray,
    preds: dict[str, np.ndarray],
    metric_fn: Callable,
    greater_is_better: bool,
    **kwargs,
) -> np.ndarray:
    """fold k の行の重みを「fold k 以外の行」だけで選んで作ったブレンド OOF。

    重み選びに使っていない行で評価するので、アンサンブルの素直な CV 推定になる。
    """
    out = np.full_like(next(iter(preds.values())), np.nan)
    for fold in sorted(f for f in np.unique(folds) if f != TRAIN_ONLY):
        inner = (folds != fold) & (folds != TRAIN_ONLY)
        weights, _, _ = hill_climb(
            y[inner], {k: v[inner] for k, v in preds.items()}, metric_fn, greater_is_better, **kwargs
        )
        mask = folds == fold
        out[mask] = blend({k: v[mask] for k, v in preds.items()}, weights)
    return out


def _load_test_preds(run_dirs: list[Path], names: list[str]) -> tuple[pd.DataFrame, dict[str, np.ndarray]] | None:
    base = None
    out: dict[str, np.ndarray] = {}
    for run_dir, name in zip(run_dirs, names, strict=True):
        path = Path(run_dir) / A.TEST_PRED_FILE
        if not path.exists():
            return None
        frame = A.read_id_csv(path)  # id は文字列のまま（"001" を 1 にして書き戻さない）
        id_col = frame.columns[0]
        if base is None:
            base = frame
        elif frame[id_col].astype(str).tolist() != base[base.columns[0]].astype(str).tolist():
            raise EnsembleError(f"{name}: test_pred.csv の id の並びが他の実験と違います")
        out[name] = frame[A.pred_columns(frame)].to_numpy(dtype=float)
    assert base is not None
    return base, out


def blend_submission_files(run_dirs: list[Path], names: list[str], weights: dict[str, float]) -> pd.DataFrame:
    """各実験の submission.csv を重み付き平均する。

    提出する値が予測値そのもの（回帰値や確率）のときだけ意味がある。ラベルや順位を提出する
    コンペでは使えないので、数値でない列や、整数だけの列（クラス番号や順位とみなす）があれば
    エラーにする。id は文字列のまま扱い、読んだとおりに書き戻す。
    """
    base: pd.DataFrame | None = None
    total: np.ndarray | None = None
    for run_dir, name in zip(run_dirs, names, strict=True):
        path = Path(run_dir) / "submission.csv"
        if not path.exists():
            raise EnsembleError(f"{name}: submission.csv がありません")
        frame = A.read_id_csv(path)
        id_col = frame.columns[0]
        values = frame.drop(columns=[id_col])
        if not all(pd.api.types.is_numeric_dtype(values[c]) for c in values.columns):
            raise EnsembleError(
                f"{name}: submission.csv に数値でない列があります（予測値を提出する形式でないと混ぜられません）"
            )
        labels = [c for c in values.columns if pd.api.types.is_integer_dtype(values[c])]
        if labels:
            raise EnsembleError(
                f"{name}: submission.csv の列 {labels} は整数だけです。クラス番号や順位を平均しても意味のある提出に"
                "なりません。test_pred.csv のブレンド（数値の予測）から提出ファイルを作り直してください"
            )
        if values.isna().any().any():
            raise EnsembleError(f"{name}: submission.csv に欠損があります")
        if base is None:
            base = frame
            total = np.zeros(values.shape, dtype=float)
        elif (
            list(frame.columns) != list(base.columns)
            or frame[id_col].astype(str).tolist() != base[base.columns[0]].astype(str).tolist()
        ):
            raise EnsembleError(f"{name}: submission.csv の列または id の並びが他の実験と違います")
        total += weights[name] * values.to_numpy(dtype=float)
    assert base is not None and total is not None
    out = base.copy()
    out[base.columns[1:]] = total
    return out


def member_facts(run_dirs: list[Path], names: list[str]) -> tuple[list[str], str]:
    """メンバーの results.json から、(アンサンブルを比較対象外にする理由, 学習範囲 train_on) を集める。

    results.json が無いメンバーは、比較してよい実験かどうかを確かめられないので理由に入れる。
    """
    reasons: list[str] = []
    train_on: set[str] = set()
    for run_dir, name in zip(run_dirs, names, strict=True):
        path = Path(run_dir) / A.RESULTS_FILE
        if not path.exists():
            reasons.append(f"メンバー {name} に results.json が無い")
            continue
        record = A.load_results(path)
        train_on.add(str((record.get("cv") or {}).get("train_on", "rest")))
        if not record.get("comparable", False):
            why = "、".join(record.get("not_comparable_reasons") or []) or "理由の記録なし"
            reasons.append(f"メンバー {name} が比較対象外（{why}）")
    if len(train_on) > 1:
        reasons.append(f"メンバーの学習範囲（train_on）が揃っていない: {sorted(train_on)}")
    return reasons, (train_on.pop() if len(train_on) == 1 else "rest")


@click.command()
@click.argument("run_dirs", nargs=-1, required=True, type=click.Path(exists=True, file_okay=False, path_type=Path))
@click.option("--name", required=True, help="アンサンブルの名前（出力先 output/experiments/ensemble/<name>）")
@click.option("--max-iter", default=50, show_default=True)
@click.option("--min-delta", default=0.0, show_default=True, help="この幅を超える改善だけ採用する")
@click.option("--weight-step", default=0.02, show_default=True, help="重みを探す刻み幅")
@click.option("--blend-submissions", is_flag=True, help="各実験の submission.csv も同じ重みで平均して書き出す")
def main(
    run_dirs: tuple[Path, ...], name: str, max_iter: int, min_delta: float, weight_step: float, blend_submissions: bool
) -> None:
    from competition import metric

    started = time.time()
    root = C.project_root()
    dirs = list(run_dirs)
    try:
        base, preds = load_runs(dirs)
        tests = _load_test_preds(dirs, list(preds))
    except (EnsembleError, A.ArtifactError) as exc:
        click.echo(f"エラー: {exc}", err=True)
        sys.exit(2)

    folds = base[FOLD_COL].to_numpy()
    y = base[A.target_columns(base)].to_numpy(dtype=float)
    scored = folds != TRAIN_ONLY
    args = {"max_iter": max_iter, "min_delta": min_delta, "weight_step": weight_step}
    sub = {k: v[scored] for k, v in preds.items()}
    member_reasons, train_on = member_facts(dirs, list(preds))

    try:
        weights, optimistic, history = hill_climb(y[scored], sub, metric.score, metric.GREATER_IS_BETTER, **args)
        singles = {k: float(metric.score(_squeeze(y[scored]), _squeeze(v))) for k, v in sub.items()}
        nested = nested_oof(y, folds, preds, metric.score, metric.GREATER_IS_BETTER, **args)
        nested_score = float(metric.score(_squeeze(y[scored]), _squeeze(nested[scored])))
        if not np.isfinite(nested_score):
            raise EnsembleError(f"nested の CV が有限ではありません（{nested_score}）")
    except EnsembleError as exc:
        click.echo(f"エラー: {exc}", err=True)
        sys.exit(2)
    best_single = metric.best(singles.values())

    click.echo("単体: " + ", ".join(f"{k}={v:.6f}" for k, v in singles.items()))
    click.echo("重み: " + ", ".join(f"{k}={w:.3f}" for k, w in weights.items() if w > 0))
    click.echo(f"ブレンド CV（重みを全 OOF で選択・楽観的）: {optimistic:.6f}")
    click.echo(f"ブレンド CV（nested・比較にはこちらを使う）  : {nested_score:.6f}")
    if not metric.is_improvement(nested_score, best_single):
        click.echo("注意: nested の CV は単体の最良を上回っていません。このアンサンブルは採用しない方が安全です")
    for reason in member_reasons:
        click.echo(f"注意: {reason}。このアンサンブルは比較対象外として記録します")

    out_dir = root / "output" / "experiments" / "ensemble" / name
    out_dir.mkdir(parents=True, exist_ok=True)
    id_col = base.columns[0]
    A.save_oof(out_dir, base[id_col], _squeeze(y), _squeeze(nested), folds, id_col=id_col)
    if tests is not None:
        test_base, test_preds = tests
        A.save_test_pred(
            out_dir, test_base[test_base.columns[0]], _squeeze(blend(test_preds, weights)), id_col=test_base.columns[0]
        )
    else:
        click.echo("注意: test_pred.csv が揃っていないので、テスト予測のブレンドは作っていません")
    if blend_submissions:
        try:
            blend_submission_files(dirs, list(preds), weights).to_csv(out_dir / "submission.csv", index=False)
        except EnsembleError as exc:
            click.echo(f"エラー: {exc}", err=True)
            sys.exit(2)
        click.echo("submission.csv を同じ重みで平均しました（提出値が予測値そのもののコンペでだけ有効）")

    used_folds = sorted(int(f) for f in np.unique(folds) if f != TRAIN_ONLY)
    cv = CVResult(
        oof=nested,
        test_pred=None,
        fold_scores={f: float(metric.score(_squeeze(y[folds == f]), _squeeze(nested[folds == f]))) for f in used_folds},
        cv_score=nested_score,
        used_folds=used_folds,
        all_folds=used_folds,
        n_rows=len(folds),
        n_scored=int(scored.sum()),
        metric_name=metric.METRIC_NAME,
        greater_is_better=metric.GREATER_IS_BETTER,
        elapsed_sec=time.time() - started,
        train_on=train_on,
    )
    # fold 表・正解・学習範囲をメンバーと同じ形で記録する（台帳でメンバーと同じ系列に並ぶ）
    A.save_results(
        out_dir,
        exp_name=f"ensemble/{name}",
        cv=cv,
        config={"members": [str(d) for d in dirs], **args},
        fold_fingerprint=fold_fingerprint(base[[id_col, FOLD_COL]]),
        target_fp=A.target_fingerprint(base[id_col], _squeeze(y)),
        n_fold_table=len(base),
        not_comparable=member_reasons,
        extra={
            "weights": weights,
            "single_scores": singles,
            "cv_optimistic": optimistic,
            "cv_nested": nested_score,
            "history": history,
        },
        root=root,
    )
    (out_dir / "weights.json").write_text(json.dumps(weights, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    click.echo(
        f"保存しました: {out_dir.relative_to(root)}（oof.csv は nested のブレンド。次の段のスタッキングにも使えます）"
    )


if __name__ == "__main__":
    main()
