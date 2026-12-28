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
from typing import NamedTuple

import numpy as np
import pandas as pd
from sklearn.model_selection import GroupKFold, KFold, StratifiedGroupKFold, StratifiedKFold

FOLD_COL = "fold"
TRAIN_ONLY = -1
STRATEGIES = ("kfold", "stratified", "group", "stratified_group")
GROUP_STRATEGIES = ("group", "stratified_group")


class FoldError(ValueError):
    """fold の作成・突き合わせで不整合が見つかったときのエラー。"""


class FoldAssignment(NamedTuple):
    """`load_or_make_folds` の戻り値。"""

    folds: np.ndarray  # 渡した ids の並びに合わせた fold 番号
    fingerprint: str  # fold 表の内容を表す短いハッシュ
    created: bool  # 今回の呼び出しで表を新しく作ったか
    n_table: int  # fold 表の行数（渡した ids がその一部だけなら、これより少ない）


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

    if groups is not None and strategy not in ("group", "stratified_group"):
        raise FoldError(
            f"groups を渡していますが、strategy={strategy} は group を見ません（同じ group が学習側と検証側に分かれます）。"
            "strategy を group か stratified_group にするか、groups を渡さないでください"
        )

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
        _reject_missing_groups(groups)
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
    codes, uniq = pd.factorize(series)
    if len(uniq) < n_splits:
        raise FoldError(f"group の種類({len(uniq)})が n_splits({n_splits})より少ないです")
    remap = np.random.default_rng(seed).permutation(len(uniq))
    return GroupKFold(n_splits=n_splits).split(np.zeros(len(series)), groups=remap[codes])


def _reject_missing_groups(groups) -> None:
    """欠損した group があればエラーにする。

    np.asarray を通す前に確かめる（["A", nan] の nan が、文字列の "nan" という group に変わるため）。
    """
    if pd.Series(groups, dtype=object).isna().any():
        raise FoldError("groups に欠損があります。欠損を埋めてから渡してください")


def assert_no_group_overlap(fold, groups) -> None:
    """同じ group が、ある検証 fold の学習側と検証側の両方にいたらエラーにする。

    fold=-1 の行は必ず学習側に入るので、-1 と検証 fold にまたがる group も重なりとして数える。
    """
    _reject_missing_groups(groups)  # groupby は欠損の group を黙って外す
    frame = pd.DataFrame({"fold": np.asarray(fold), "group": np.asarray(groups)})
    spread = frame.groupby("group")["fold"].nunique()
    bad = spread[spread > 1]
    if len(bad):
        raise FoldError(
            f"{len(bad)} 個の group が複数 fold（常に学習側の -1 を含む）にまたがっています（例: {bad.index[:5].tolist()}）。"
            "group リークになるので分割を作り直してください"
        )


def assert_folds_follow_time(fold, times) -> None:
    """fold 番号が時刻の順に並んでいなければエラーにする（train_on="past" の前提）。

    fold=-1 の行は常に学習側なので、最初の検証 fold より後の時刻があってはいけない。
    境目の同じ時刻が隣の fold に分かれるのは許す（未来を学習に入れてはいないため）。
    """
    fold = np.asarray(fold)
    series = pd.Series(times).reset_index(drop=True)
    if len(series) != len(fold):
        raise FoldError(f"times の長さ({len(series)})が fold({len(fold)})と一致しません")
    if not (pd.api.types.is_numeric_dtype(series) or pd.api.types.is_datetime64_any_dtype(series)):
        raise FoldError(f"times は数値か datetime で渡してください（文字列は時刻の順に並ばない）: dtype={series.dtype}")
    if series.isna().any():
        raise FoldError("times に欠損があります。時刻の分からない行をどう扱うかを決めてから渡してください")
    latest = None
    for number, part in series.groupby(fold):  # fold 番号の小さい順（-1 が先頭）
        if latest is not None and part.min() < latest:
            raise FoldError(
                f"fold 番号が時刻の順に並んでいません。fold {number} に {part.min()} の行がありますが、"
                f"それより番号の小さい fold に {latest} の行があります（未来の行で学習することになります）"
            )
        latest = part.max()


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


def remove_folds(path) -> None:
    """fold 表と、隣の作成条件（meta）を消す。作り直した表が使えないと分かったときに使う。"""
    path = Path(path)
    path.unlink(missing_ok=True)
    _meta_path(path).unlink(missing_ok=True)


def save_folds(folds: pd.DataFrame, path, *, meta: dict | None = None) -> Path:
    """fold 表を CSV に保存し、隣に作成条件（meta）を残す。"""
    path = Path(path)
    id_col = _id_column(folds)
    # id は文字列として書き、読むときも文字列として読む（"001" が 1 に化けるのを防ぐ）。
    # 改行は固定する（OS によってハッシュが変わらないようにするため）
    table = pd.DataFrame({id_col: folds[id_col].astype(str), FOLD_COL: folds[FOLD_COL].astype(int)})
    if table[id_col].duplicated().any():  # 1 と "1" のように、文字列にすると同じになる id も重複として扱う
        raise FoldError("fold 表の id が重複しています")
    path.parent.mkdir(parents=True, exist_ok=True)
    table.to_csv(path, index=False, lineterminator="\n")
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
    """fold 表を読む。id 列は文字列のまま読む（"001" や "NA" を数値や欠損に変換しない）。"""
    path = Path(path)
    id_col = _id_column(pd.read_csv(path, nrows=0))
    return pd.read_csv(path, dtype={id_col: str, FOLD_COL: int}, keep_default_na=False)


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
            "データが増えたか、id の表記が fold 表と違います（fold 表は id を文字列で持つので、"
            "先頭に 0 が付く id は dtype=str で読んでください）。fold 表を作り直すと過去の実験と比較できなくなります"
        )
    return aligned.to_numpy().astype(int)


def fold_summary(fold, y=None) -> pd.DataFrame:
    """fold ごとの行数（と y の平均）を返す。分割の偏りを目で確認するためのもの。"""
    frame = pd.DataFrame({"fold": np.asarray(fold)})
    if y is not None and np.asarray(y).ndim == 1:
        values = pd.Series(np.asarray(y))
        if pd.api.types.is_numeric_dtype(values) and not pd.api.types.is_bool_dtype(values):
            frame["y"] = values.astype(float)
            return frame.groupby("fold")["y"].agg(n="size", y_mean="mean", y_std="std").reset_index()
        # 文字列などのラベルは、fold ごとのクラス別件数を返す
        table = pd.crosstab(frame["fold"], values.astype(str).to_numpy())
        table.insert(0, "n", table.sum(axis=1))
        return table.reset_index()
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
    allow_subset: bool = False,
) -> FoldAssignment:
    """共有 fold 表があれば読み、無ければ作って保存する。

    次の場合はエラーにする（どれも、黙って通すと過去の実験と比べられない CV ができる）:
      - 既存の表の作成条件（strategy / n_splits / seed / stratify_bins）が引数と違う
      - 既存の表が作成後に書き換えられている（meta の fingerprint と合わない）
      - 既存の表に meta（作成条件の記録）が無く、上の2つを確かめられない
      - 渡した ids が fold 表の一部しか含まない（前処理で行が落ちている）。意図して絞るなら allow_subset=True
      - groups を渡したのに、同じ group が複数の fold にまたがっている
      - 表がまだ無いのに allow_subset=True（絞った行から共有の表を作ってしまう）
    """
    path = Path(path)
    created = not path.exists()
    if created and allow_subset:
        raise FoldError(
            f"fold 表 {path} がまだありません。行を絞った実行（allow_subset=True）から共有の fold 表を作ると、"
            "以後の全行の実験が「fold 表に無い id」で止まります。先に全行で1回実行するか、"
            "tools/make_folds.py で表を作ってください"
        )
    if created:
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
        folds = load_folds(path)  # 以後の実行と同じ経路（ファイルから読む）で確かめる
    else:
        # 自分で作った fold 表（時系列など。strategy は自由な名前）は、下で実際の重なりを確かめる
        if groups is not None and strategy in ("kfold", "stratified"):
            raise FoldError(
                f"groups を渡していますが、strategy={strategy} は group を見ません。"
                "group を守る fold 表（strategy=group / stratified_group）を使ってください"
            )
        folds = load_folds(path)
        meta = load_folds_meta(path)
        if not meta:
            raise FoldError(
                f"fold 表 {path} の作成条件の記録 {_meta_path(path)} がありません。"
                "作成条件も、作成後の書き換えも確かめられません。表と一緒にコピーするか、save_folds で保存し直してください"
            )
        wanted = {"strategy": strategy, "n_splits": n_splits, "seed": seed, "stratify_bins": stratify_bins}
        diff = {k: (meta[k], v) for k, v in wanted.items() if k in meta and meta[k] != v}
        if diff:
            raise FoldError(
                f"既存の fold 表 {path} の作成条件が引数と違います: {diff}（既存, 引数）。"
                "別名で保存するか、過去の実験と比較できなくなることを承知のうえで作り直してください"
            )
        if meta.get("fingerprint") != fold_fingerprint(folds):
            raise FoldError(
                f"fold 表 {path} が作成後に書き換えられています（meta の fingerprint と一致しません）。"
                "意図した変更なら save_folds で保存し直してください"
            )

    aligned = align_folds(folds, ids)
    if len(aligned) != len(folds) and not allow_subset:
        raise FoldError(
            f"fold 表の {len(folds)} 行のうち {len(folds) - len(aligned)} 行が、渡された学習データにありません。"
            "前処理で行が落ちていないか確認してください（意図して絞る場合は allow_subset=True。その結果は比較対象外になります）"
        )
    if groups is not None:
        if len(np.asarray(groups)) != len(aligned):
            raise FoldError(f"groups の長さ({len(np.asarray(groups))})が ids({len(aligned)})と一致しません")
        assert_no_group_overlap(aligned, groups)
    return FoldAssignment(aligned, fold_fingerprint(folds), created, len(folds))
