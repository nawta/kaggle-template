"""共有 fold（CV 分割）の作成・保存・読込。

設計ドキュメント: docs/agentic_kaggle.md（「共有 fold」）
関連: utils/cv.py（fold を使って OOF を作る）, utils/evaluator.py（凍結対象）,
      tools/make_folds.py（CLI）, tests/test_folds.py

なぜ共有するか:
  実験ごとに分割を作り直すと OOF 同士が比較できず、スタッキングやアンサンブルでリークする。
  fold は「id → fold 番号」の表として一度だけ作り、全実験が id で突き合わせて使う。
  行の順番ではなく id で合わせるので、前処理で行を並べ替えたり絞り込んだりしてもずれない。

fold 番号の意味:
  0 以上  その番号の fold でちょうど1回だけ検証される行
  -1      検証に使わない行（常に学習側。時系列の先頭ブロックや外部データなど）
"""

from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.model_selection import GroupKFold, KFold, StratifiedGroupKFold, StratifiedKFold

FOLD_COL = "fold"
TRAIN_ONLY = -1
STRATEGIES = ("kfold", "stratified", "group", "stratified_group")


class FoldError(ValueError):
    """fold の作成・突き合わせで不整合が見つかったときのエラー。"""


def make_folds(
    ids,
    *,
    y=None,
    groups=None,
    n_splits: int = 5,
    seed: int = 42,
    strategy: str = "kfold",
    stratify_bins: int | None = None,
    id_col: str = "id",
) -> pd.DataFrame:
    """`id_col` と `fold` の2列からなる fold 表を作る。

    strategy は明示して選ぶ（検証設計はコンペで最も重要な判断なので自動推定しない）。
      kfold             ランダム分割
      stratified        y の分布を fold 間で揃える（回帰は stratify_bins で分位ビンに切る）
      group             同じ group を必ず同じ fold に入れる（患者・ユーザー・動画など）
      stratified_group  group を保ったまま y の分布も揃える
    時系列などの独自分割は、自分で fold 列を作って `save_folds` に渡す。
    """
    if strategy not in STRATEGIES:
        raise FoldError(f"strategy は {STRATEGIES} のいずれかにしてください: {strategy!r}")
    ids = pd.Series(np.asarray(ids), name=id_col)
    n = len(ids)
    if n == 0:
        raise FoldError("ids が空です")
    if ids.duplicated().any():
        dup = ids[ids.duplicated()].head(5).tolist()
        raise FoldError(f"ids が重複しています（例: {dup}）。行を一意に識別する列を渡してください")
    if n_splits < 2 or n_splits > n:
        raise FoldError(f"n_splits は 2 以上 {n} 以下にしてください: {n_splits}")

    y_arr = None
    if strategy in ("stratified", "stratified_group"):
        if y is None:
            raise FoldError(f"strategy={strategy} には y が必要です")
        y_arr = np.asarray(y)
        if len(y_arr) != n:
            raise FoldError(f"y の長さ({len(y_arr)})が ids({n})と一致しません")
        if stratify_bins:
            y_arr = pd.qcut(pd.Series(y_arr), q=stratify_bins, labels=False, duplicates="drop").to_numpy()
    g_arr = None
    if strategy in ("group", "stratified_group"):
        if groups is None:
            raise FoldError(f"strategy={strategy} には groups が必要です")
        g_arr = np.asarray(groups)
        if len(g_arr) != n:
            raise FoldError(f"groups の長さ({len(g_arr)})が ids({n})と一致しません")

    dummy = np.zeros(n)
    if strategy == "kfold":
        splits = KFold(n_splits=n_splits, shuffle=True, random_state=seed).split(dummy)
    elif strategy == "stratified":
        splits = StratifiedKFold(n_splits=n_splits, shuffle=True, random_state=seed).split(dummy, y_arr)
    elif strategy == "group":
        splits = _group_kfold_splits(g_arr, n_splits, seed)
    else:
        splits = StratifiedGroupKFold(n_splits=n_splits, shuffle=True, random_state=seed).split(dummy, y_arr, g_arr)

    fold = np.full(n, TRAIN_ONLY, dtype=int)
    for k, (_, valid_idx) in enumerate(splits):
        fold[valid_idx] = k
    if (fold == TRAIN_ONLY).any():
        raise FoldError("どの fold にも入らない行ができました（分割器の実装を確認してください）")
    if g_arr is not None:
        assert_no_group_overlap(fold, g_arr)
    return pd.DataFrame({id_col: ids.to_numpy(), FOLD_COL: fold})


def _group_kfold_splits(groups: np.ndarray, n_splits: int, seed: int):
    """GroupKFold を seed 付きで回す。

    GroupKFold は group の大きさ順に貪欲に割り当てるので、同じ大きさの group 同士の
    並びだけが結果を左右する。group の番号を seed で振り直して、その並びを再現可能にする
    （shuffle 引数は scikit-learn の版によって無いため使わない）。
    """
    series = pd.Series(groups)
    if series.isna().any():
        raise FoldError("groups に欠損があります。欠損を埋めてから渡してください")
    codes, uniq = pd.factorize(series)
    if len(uniq) < n_splits:
        raise FoldError(f"group の種類({len(uniq)})が n_splits({n_splits})より少ないです")
    remap = np.random.default_rng(seed).permutation(len(uniq))
    return GroupKFold(n_splits=n_splits).split(np.zeros(len(series)), groups=remap[codes])


def assert_no_group_overlap(fold, groups) -> None:
    """同じ group が複数の fold にまたがっていたらエラーにする。"""
    frame = pd.DataFrame({"fold": np.asarray(fold), "group": np.asarray(groups)})
    frame = frame[frame["fold"] != TRAIN_ONLY]
    spread = frame.groupby("group")["fold"].nunique()
    bad = spread[spread > 1]
    if len(bad):
        raise FoldError(
            f"{len(bad)} 個の group が複数 fold にまたがっています（例: {bad.index[:5].tolist()}）。"
            "group リークになるので分割を作り直してください"
        )


def fold_fingerprint(folds: pd.DataFrame, id_col: str | None = None) -> str:
    """fold 表の内容を表す短いハッシュ。行の順番には依存しない。"""
    id_col = id_col or _id_column(folds)
    pairs = sorted(zip(folds[id_col].astype(str), folds[FOLD_COL].astype(int), strict=True))
    digest = hashlib.sha256()
    for key, value in pairs:
        digest.update(f"{key}\t{value}\n".encode())
    return digest.hexdigest()[:16]


def _id_column(folds: pd.DataFrame) -> str:
    cols = [c for c in folds.columns if c != FOLD_COL]
    if FOLD_COL not in folds.columns or len(cols) != 1:
        raise FoldError(f"fold 表は「id 列」と「{FOLD_COL}」の2列にしてください: {list(folds.columns)}")
    return cols[0]


def _meta_path(path: Path) -> Path:
    return path.with_suffix(path.suffix + ".meta.json")


def save_folds(folds: pd.DataFrame, path, *, meta: dict | None = None) -> Path:
    """fold 表を CSV に保存し、隣に作成条件（meta）を残す。"""
    path = Path(path)
    id_col = _id_column(folds)
    if folds[id_col].duplicated().any():
        raise FoldError("fold 表の id が重複しています")
    path.parent.mkdir(parents=True, exist_ok=True)
    folds[[id_col, FOLD_COL]].to_csv(path, index=False)
    info = {
        "created_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "id_col": id_col,
        "n_rows": int(len(folds)),
        "n_folds": int(folds.loc[folds[FOLD_COL] != TRAIN_ONLY, FOLD_COL].nunique()),
        "fingerprint": fold_fingerprint(folds, id_col),
        **(meta or {}),
    }
    _meta_path(path).write_text(json.dumps(info, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return path


def load_folds(path) -> pd.DataFrame:
    path = Path(path)
    folds = pd.read_csv(path)
    _id_column(folds)
    return folds


def load_folds_meta(path) -> dict:
    meta = _meta_path(Path(path))
    return json.loads(meta.read_text(encoding="utf-8")) if meta.exists() else {}


def align_folds(folds: pd.DataFrame, ids, *, id_col: str | None = None) -> np.ndarray:
    """`ids` の並びに合わせた fold 番号の配列を返す。

    fold 表に無い id や、重複した id があればエラーにする（黙って落とさない）。
    """
    id_col = id_col or _id_column(folds)
    ids = pd.Series(np.asarray(ids))
    if ids.duplicated().any():
        raise FoldError(f"渡された ids が重複しています（例: {ids[ids.duplicated()].head(5).tolist()}）")
    if folds[id_col].duplicated().any():
        raise FoldError("fold 表の id が重複しています")
    table = pd.Series(folds[FOLD_COL].to_numpy(), index=folds[id_col].astype(str).to_numpy())
    aligned = table.reindex(ids.astype(str).to_numpy())
    missing = aligned.isna()
    if missing.any():
        examples = ids[missing.to_numpy()].head(5).tolist()
        raise FoldError(
            f"fold 表に無い id が {int(missing.sum())} 件あります（例: {examples}）。"
            "データを増やした・id の型が変わった可能性があります。fold を作り直すなら凍結を解除してからにしてください"
        )
    return aligned.to_numpy().astype(int)


def fold_summary(fold, y=None) -> pd.DataFrame:
    """fold ごとの行数（と y の平均）を返す。分割の偏りを目で確認するためのもの。"""
    frame = pd.DataFrame({"fold": np.asarray(fold)})
    if y is not None and np.asarray(y).ndim == 1:
        frame["y"] = np.asarray(y, dtype=float)
        return frame.groupby("fold")["y"].agg(n="size", y_mean="mean", y_std="std").reset_index()
    return frame.groupby("fold").size().rename("n").reset_index()


def load_or_make_folds(
    path,
    ids,
    *,
    y=None,
    groups=None,
    n_splits: int = 5,
    seed: int = 42,
    strategy: str = "kfold",
    stratify_bins: int | None = None,
    id_col: str = "id",
) -> tuple[np.ndarray, str]:
    """共有 fold 表があれば読み、無ければ作って保存する。

    戻り値は (ids の並びに合わせた fold 番号, fingerprint)。
    既存の表と引数（strategy / n_splits / seed）が食い違うときはエラーにする。
    黙って作り直すと、過去の実験の OOF と比較できなくなるため。
    """
    path = Path(path)
    if path.exists():
        folds = load_folds(path)
        meta = load_folds_meta(path)
        wanted = {"strategy": strategy, "n_splits": n_splits, "seed": seed}
        diff = {k: (meta[k], v) for k, v in wanted.items() if k in meta and meta[k] != v}
        if diff:
            raise FoldError(
                f"既存の fold 表 {path} の作成条件が引数と違います: {diff}（既存, 引数）。"
                "別名で保存するか、過去の実験と比較できなくなることを承知のうえで作り直してください"
            )
    else:
        folds = make_folds(
            ids,
            y=y,
            groups=groups,
            n_splits=n_splits,
            seed=seed,
            strategy=strategy,
            stratify_bins=stratify_bins,
            id_col=id_col,
        )
        save_folds(
            folds,
            path,
            meta={"strategy": strategy, "n_splits": n_splits, "seed": seed, "stratify_bins": stratify_bins},
        )
    return align_folds(folds, ids), fold_fingerprint(folds)
