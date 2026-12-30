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
  - メンバーの results.json と oof.csv は1回だけ読み、混ぜる予測と確かめる中身を同じにする。提出ファイルとテスト予測も、
    そのとき読んだ記録のハッシュと照合する（途中で同じ実行が学習し直されても、2つの実行の値が混ざらないようにする）
  - 一部 fold だけの OOF は受け付けない
  - 重みを OOF 全体で選んだスコアは楽観的なので、fold を跨いだ入れ子の評価（nested）も出す。
    他の実験と比べるときは nested の値を使う
  - 過去だけで学習したメンバー（train_on="past"）では、nested の重みも過去の fold だけで選ぶ
  - 比較対象外の実験（debug・行を絞った実行・評価器が変更された状態の実行・oof.csv から CV を再現できない実行）を混ぜたら、
    アンサンブルも比較対象外として記録する。評価器のコードや指標が今と違う状態で学習した
    メンバー（台帳で別の系列になる実験）を混ぜたときも同じ
  - 正解は、メンバーが学習したときの型（results.json の cv.target_dtype）に戻して指標へ渡す。CSV から型を推測すると
    float32 の正解が別の値になり、同じ予測を混ぜただけで CV が変わる
  - 型の違うメンバーの正解は、粗いほうの型に丸めて完全に一致するときだけ同じとみなす。重み選びと採点には、いちばん細かい型の
    メンバーの正解を使う（整数のメンバーがいれば整数。クラス番号を添字に使う指標があるため）。メンバーの並び順では変わらない
  - 書き出す前に、失敗しうる計算をすべて済ませる。そのうえで前回の成果物を消してから書く
    （同じ名前で作り直したときに、前回の提出ファイルと今回の結果が同じフォルダに混ざらないようにする）
  - 指標が計算できない（NaN / inf）組み合わせが出たら止める。NaN は大小比較がすべて偽になり、
    黙って「改善なし」として扱われてしまうため
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import click
import numpy as np
import pandas as pd

from tools.collect_results import cv_problem
from utils import artifacts as A
from utils import competition as C
from utils.cv import CVResult, target_dtype
from utils.folds import FOLD_COL, TRAIN_ONLY, fold_fingerprint

WEIGHTS_FILE = "weights.json"


class EnsembleError(ValueError):
    pass


@dataclass(frozen=True)
class Member:
    """混ぜる実験1本。混ぜた OOF と、それを確かめたときの記録を組にして持ち、あとからディスクの記録を読み直さない。"""

    name: str
    run_dir: Path
    oof_sha256: str
    record: dict | None  # results.json の中身。読めなければ None
    unreadable: str = ""  # record を読めなかった理由
    cv_problem: str = ""  # CV を信用できない理由（台帳と同じ検査）


def _read(name: str, path: Path) -> bytes:
    try:
        return path.read_bytes()
    except OSError as exc:
        raise EnsembleError(f"{name}: {path.name} を読めません（{exc}）") from exc


def _hashes(recorded: str, actual: str) -> str:
    return f"SHA-256: 記録 {recorded[:12]}… / このファイル {actual[:12]}…"


def _read_member(run_dir: Path, name: str) -> tuple[Member, bytes]:
    """results.json と oof.csv を1回ずつ読み、同じ実行のものだと確かめて、oof.csv の中身と一緒に返す。

    results.json が無いメンバーや、ハッシュを記録していない以前の版のメンバーは確かめられないので、
    比較対象外にする理由として残す（member_facts）。
    """
    content = _read(name, run_dir / A.OOF_FILE)
    digest = hashlib.sha256(content).hexdigest()
    path = run_dir / A.RESULTS_FILE
    try:
        record = A.load_results(path)
    except (OSError, ValueError) as exc:
        unreadable = f"の results.json を読めない（{exc}）" if path.exists() else "に results.json が無い"
        return Member(name, run_dir, digest, None, unreadable=unreadable), content
    recorded = (record.get("oof") or {}).get("sha256")
    if recorded and recorded != digest:
        raise EnsembleError(
            f"{name}: oof.csv が、results.json を書いた実行のものと違います（{_hashes(recorded, digest)}）。学習のあとで"
            "書き換えられたか、いま学習し直しています。学習が終わってからやり直すか、学習し直してください"
        )
    return Member(name, run_dir, digest, record, cv_problem=cv_problem(record, run_dir, content)), content


def _verified_content(member: Member, file_name: str, key: str) -> bytes:
    """そのメンバーの実行が書いたと確かめられたファイルの中身。確かめられなければエラーにする。

    混ぜた結果は新しい成果物として記録され、あとの検査（提出の事前検査など）では見分けられなくなるため。
    """
    refusal = f"{member.name}: {file_name} を混ぜられません"
    if member.record is None:
        raise EnsembleError(f"{refusal}。この実行{member.unreadable}ので、この実行が書いたファイルかを確かめられません")
    recorded = (member.record.get(key) or {}).get("sha256")
    if not recorded:
        raise EnsembleError(
            f"{refusal}。results.json に {file_name} のハッシュ（{key}.sha256）がなく、この実行が書いたファイルかを"
            "確かめられません（記録を始める前の版の実行なら、学習し直すと混ぜられます）"
        )
    content = _read(member.name, member.run_dir / file_name)
    digest = hashlib.sha256(content).hexdigest()
    if digest != recorded:
        raise EnsembleError(f"{refusal}。内容が、この実行が書いたものと違います（{_hashes(recorded, digest)}）")
    return content


def _same_target(a: np.ndarray, b: np.ndarray) -> bool:
    """2つの正解が同じか。小数の型があれば粗いほうに丸めてから比べ、整数どうしは値をそのまま比べる。

    float32 に丸めた正解のメンバーと丸めていない正解のメンバーは混ぜてよいが、同じ型で値が違えば別の正解。
    """
    floats = [values.dtype for values in (a, b) if values.dtype.kind == "f"]
    if floats:
        coarse = min(floats, key=lambda dtype: dtype.itemsize)
        return np.array_equal(a.astype(coarse), b.astype(coarse), equal_nan=True)
    # 型の違う整数は Python の整数で比べる（int64 と uint64 は、numpy の版によって float64 に丸めて比べられる）
    return np.array_equal(a, b) if a.dtype == b.dtype else a.tolist() == b.tolist()


def _fineness(values: np.ndarray) -> tuple[int, int, bool]:
    """正解の型の細かさ。整数 > 小数 > bool の順で、同じ種類なら幅の広いほう、同じ幅なら符号付き。

    整数のメンバーと同じ正解（_same_target）なら、ほかのメンバーの値も整数なので、整数を選んでも値は落ちない。
    整数どうしは値が等しいので、どの整数の型を選んでも、すべての値を表せる。
    """
    dtype = values.dtype
    return {"b": 0, "f": 1}.get(dtype.kind, 2), dtype.itemsize, dtype.kind == "i"


def load_runs(run_dirs: list[Path]) -> tuple[pd.DataFrame, dict[str, np.ndarray], list[Member]]:
    """各実験の OOF を読み、先頭の実験の id 順にそろえて返す。

    戻り値: (id・fold・target を持つ基準の表, {実験名: 予測 (n, k)}, 読んだ実験の一覧)
    正解は、どの2つの実験でも同じことを確かめ（_same_target）、いちばん細かい型の実験のものを使う（_fineness）。
    """
    if len(run_dirs) < 2:
        raise EnsembleError("アンサンブルには2つ以上の実験が必要です")
    base: pd.DataFrame | None = None
    preds: dict[str, np.ndarray] = {}
    members: list[Member] = []
    targets: list[np.ndarray] = []
    for run_dir in map(Path, run_dirs):
        name = "/".join(run_dir.parts[-2:])
        if name in preds:
            raise EnsembleError(f"同じ実験が2回指定されています: {name}")
        member, content = _read_member(run_dir, name)
        dtype = ((member.record or {}).get("cv") or {}).get("target_dtype") or ""
        try:
            frame, target = A.load_oof(content), A.oof_targets(content, dtype)
        except ValueError as exc:  # CSV として読めない、列が足りない、記録された型に戻せない
            raise EnsembleError(f"{name}: oof.csv を読めません（{exc}）") from exc
        id_col = frame.columns[0]
        if frame[id_col].duplicated().any():
            raise EnsembleError(f"{name}: OOF の id が重複しています")
        value_cols = [*A.target_columns(frame), *A.pred_columns(frame)]
        text_cols = [c for c in value_cols if not pd.api.types.is_numeric_dtype(frame[c])]
        if dtype == "str":  # 数字だけのラベルは、CSV から読むと数値に見える
            text_cols = text_cols or A.target_columns(frame)
        if text_cols:
            raise EnsembleError(
                f"{name}: 数値でない列があります（{text_cols}）。重み付き平均は、予測が数値（回帰値や確率）で、"
                "正解も数値で保存された OOF にだけ使えます。ラベルを文字列で持つ場合は、数値に直して保存してください"
            )
        target = target.reshape(len(frame), -1)
        if target.dtype == object:  # 型が混ざった列（bool と整数など）は、数値にまとめる
            target = target.astype(float)
        if not dtype and target.dtype.kind == "f":
            # 型の記録が無い。float32 で学習した値かもしれないので、粗い値とみなす
            target = target.astype(np.float32)
        if base is None:
            base = frame
            base_id = id_col
        else:
            if set(frame[id_col].astype(str)) != set(base[base_id].astype(str)):
                raise EnsembleError(f"{name}: OOF の id の集合が {run_dirs[0]} と違います")
            order = pd.Index(frame[id_col].astype(str)).get_indexer(base[base_id].astype(str))
            frame, target = frame.iloc[order].reset_index(drop=True), target[order]
            if not (frame[FOLD_COL].to_numpy() == base[FOLD_COL].to_numpy()).all():
                raise EnsembleError(
                    f"{name}: fold の割り当てが {run_dirs[0]} と違います。"
                    "共有 fold（output/folds/）を使って学習し直した OOF だけを混ぜてください"
                )
            for other, known in zip(members, targets, strict=True):
                if known.shape != target.shape or not _same_target(target, known):
                    raise EnsembleError(f"{name}: 正解ラベルが {other.name} と違います")
        pred = frame[A.pred_columns(frame)].to_numpy(dtype=float)
        scored = frame[FOLD_COL].to_numpy() != TRAIN_ONLY
        if not np.isfinite(pred[scored]).all():
            raise EnsembleError(f"{name}: OOF に未予測の行があります（全 fold を回した実験だけを指定してください）")
        if preds and pred.shape != next(iter(preds.values())).shape:
            raise EnsembleError(f"{name}: 予測の列数が他の実験と違います")
        preds[name] = pred
        members.append(member)
        targets.append(target)
    assert base is not None
    finest = max(targets, key=_fineness)
    for i, column in enumerate(A.target_columns(base)):
        base[column] = finest[:, i]
    return base, preds, members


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
    *,
    train_on: str = "rest",
    **kwargs,
) -> np.ndarray:
    """fold k の行の重みを「fold k 以外の行」だけで選んで作ったブレンド OOF。

    重み選びに使っていない行で評価するので、アンサンブルの素直な CV 推定になる。
    train_on="past"（過去だけで学習したメンバー）では、fold k より前の fold だけで選ぶ。前の fold が無い
    最初の fold は、正解を見ずに先に決めた値として、等しい重みを使う。
    """
    out = np.full_like(next(iter(preds.values())), np.nan)
    for fold in sorted(f for f in np.unique(folds) if f != TRAIN_ONLY):
        inner = (folds != TRAIN_ONLY) & ((folds < fold) if train_on == "past" else (folds != fold))
        if inner.any():
            weights, _, _ = hill_climb(
                y[inner], {k: v[inner] for k, v in preds.items()}, metric_fn, greater_is_better, **kwargs
            )
        else:
            weights = dict.fromkeys(preds, 1.0 / len(preds))
        mask = folds == fold
        out[mask] = blend({k: v[mask] for k, v in preds.items()}, weights)
    return out


def _load_test_preds(members: list[Member]) -> tuple[pd.DataFrame, dict[str, np.ndarray]] | None:
    """各実験の test_pred.csv を読む。そろっていなければ None。その実行が書いたと確かめられないファイルは混ぜない。"""
    if not all((member.run_dir / A.TEST_PRED_FILE).exists() for member in members):
        return None
    base = None
    out: dict[str, np.ndarray] = {}
    for member in members:
        name = member.name
        # id は文字列のまま（"001" を 1 にして書き戻さない）
        frame = A.read_id_csv(_verified_content(member, A.TEST_PRED_FILE, "test_pred"))
        id_col = frame.columns[0]
        if base is None:
            base = frame
        elif frame[id_col].astype(str).tolist() != base[base.columns[0]].astype(str).tolist():
            raise EnsembleError(f"{name}: test_pred.csv の id の並びが他の実験と違います")
        try:
            out[name] = frame[A.pred_columns(frame)].to_numpy(dtype=float)
        except (TypeError, ValueError) as exc:
            raise EnsembleError(f"{name}: test_pred.csv に数値でない予測があります（{exc}）") from exc
        if out[name].size == 0 or not np.isfinite(out[name]).all():
            raise EnsembleError(f"{name}: test_pred.csv の予測が空か、NaN/inf を含んでいます")
        if out[name].shape != next(iter(out.values())).shape:
            raise EnsembleError(f"{name}: test_pred.csv の予測の列数が他の実験と違います")
    assert base is not None
    return base, out


def blend_submission_files(members: list[Member], weights: dict[str, float]) -> pd.DataFrame:
    """各実験の submission.csv を重み付き平均する。

    提出する値が予測値そのもの（回帰値や確率）のときだけ意味がある。ラベルや順位を提出する
    コンペでは使えないので、数値でない列や、整数だけの列（クラス番号や順位とみなす）があれば
    エラーにする。id は文字列のまま扱い、読んだとおりに書き戻す。
    その実行が書いたファイルだと確かめられないもの（学習のあとで書き換えたものなど）も混ぜない。
    """
    base: pd.DataFrame | None = None
    total: np.ndarray | None = None
    for member in members:
        name = member.name
        if not (member.run_dir / A.SUBMISSION_FILE).exists():
            raise EnsembleError(f"{name}: submission.csv がありません")
        frame = A.read_id_csv(_verified_content(member, A.SUBMISSION_FILE, "submission"))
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


def member_facts(
    members: list[Member],
    *,
    digest: str | None = None,
    metric_name: str | None = None,
    time_column: str = "",
) -> tuple[list[str], str, dict | None]:
    """メンバーの results.json から、(アンサンブルを比較対象外にする理由, 学習範囲 train_on, 確かめた検証の条件) を集める。

    検証の条件（folds.validation）は、全員が同じ条件を確かめて学習したときだけその値を返す（違えば None）。

    results.json が無いメンバーは、比較してよい実験かどうかを確かめられないので理由に入れる。
    digest（いまの評価器のコードのハッシュ）と metric_name（いまの指標）を渡すと、それと違う状態で
    学習したメンバーも理由に入れる。アンサンブルの結果は「いまの評価器」の系列に記録されるので、
    別の系列のメンバーを混ぜたものを、いまの系列の実験と同列に並べないため。
    time_column（コンペの時刻の列）を渡すと、未来の行も使って学習したメンバーがいればエラーにする。
    """
    reasons: list[str] = []
    train_on: set[str] = set()
    for member in members:
        name, record = member.name, member.record
        if record is None:
            if time_column:
                raise EnsembleError(
                    f"メンバー {name} {member.unreadable}ので、過去だけで学習したかを確かめられません。このコンペは時刻の列 "
                    f"{time_column} で検証を切ります（competition/competition.toml の [validation]）。"
                    "確かめられる実験だけを混ぜてください"
                )
            reasons.append(f"メンバー {name} {member.unreadable}")
            continue
        member_scope = str((record.get("cv") or {}).get("train_on", "rest"))
        if time_column and member_scope != "past":
            raise EnsembleError(
                f"{name}: train_on={member_scope!r} で学習した実験です。このコンペは時刻の列 {time_column} で検証を切る"
                "（competition/competition.toml の [validation]）ので、未来の行で学習した OOF は混ぜられません。"
                "train_on='past' で学習し直してください"
            )
        train_on.add(member_scope)
        if member.cv_problem:
            reasons.append(f"メンバー {name} の CV を信用できない（{member.cv_problem}）")
        if not record.get("comparable", False):
            why = "、".join(record.get("not_comparable_reasons") or []) or "理由の記録なし"
            reasons.append(f"メンバー {name} が比較対象外（{why}）")
        member_digest = str((record.get("evaluator") or {}).get("digest") or "")
        if digest is not None and member_digest != digest:
            reasons.append(
                f"メンバー {name} は評価器のコードが今と違う状態で学習されている"
                f"（{member_digest or '記録なし'} / 今は {digest}）"
            )
        member_metric = str((record.get("metric") or {}).get("name") or "")
        if metric_name is not None and member_metric != metric_name:
            reasons.append(f"メンバー {name} の指標（{member_metric or '記録なし'}）が今の指標（{metric_name}）と違う")
    if len(train_on) > 1:
        reasons.append(f"メンバーの学習範囲（train_on）が揃っていない: {sorted(train_on)}")
    checked = [((member.record or {}).get("folds") or {}).get("validation") for member in members]
    shared = checked[0] if all(conditions == checked[0] for conditions in checked) else None
    return reasons, (train_on.pop() if len(train_on) == 1 else "rest"), shared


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
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._=+-]*", name):
        click.echo("エラー: --name は英数字と . _ = + - だけにしてください（出力フォルダの名前になります）", err=True)
        sys.exit(2)
    out_dir = root / "output" / "experiments" / "ensemble" / name
    if any(Path(d).resolve() == out_dir.resolve() for d in dirs):
        click.echo(f"エラー: 出力先（{out_dir.relative_to(root)}）と同じフォルダがメンバーに入っています", err=True)
        sys.exit(2)
    try:
        time_column = C.load_competition(root)["validation"]["time_column"]
        evaluator_state = A.evaluator.verify(root) | {"digest": A.evaluator.code_digest(root)}
        base, preds, members = load_runs(dirs)
        tests = _load_test_preds(members)
    except (EnsembleError, A.ArtifactError, C.CompetitionError, A.evaluator.EvaluatorError) as exc:
        click.echo(f"エラー: {exc}", err=True)
        sys.exit(2)

    folds = base[FOLD_COL].to_numpy()
    # 正解は load_runs が決めた型のまま使う（クラス番号を添字に使う指標があるので、整数を float に直さない）
    y = base[A.target_columns(base)].to_numpy()
    scored = folds != TRAIN_ONLY
    args = {"max_iter": max_iter, "min_delta": min_delta, "weight_step": weight_step}
    sub = {k: v[scored] for k, v in preds.items()}

    # ここから書き出しの直前まで: 失敗しうる計算をすべて済ませる（途中で失敗しても、前回の成果物には触れない）
    try:
        member_reasons, train_on, validation = member_facts(
            members, digest=evaluator_state["digest"], metric_name=metric.METRIC_NAME, time_column=time_column
        )
        weights, optimistic, history = hill_climb(y[scored], sub, metric.score, metric.GREATER_IS_BETTER, **args)
        singles = {k: float(metric.score(_squeeze(y[scored]), _squeeze(v))) for k, v in sub.items()}
        nested = nested_oof(y, folds, preds, metric.score, metric.GREATER_IS_BETTER, train_on=train_on, **args)
        nested_score = float(metric.score(_squeeze(y[scored]), _squeeze(nested[scored])))
        if not np.isfinite(nested_score):
            raise EnsembleError(f"nested の CV が有限ではありません（{nested_score}）")
        used_folds = sorted(int(f) for f in np.unique(folds) if f != TRAIN_ONLY)
        fold_scores = {
            f: float(metric.score(_squeeze(y[folds == f]), _squeeze(nested[folds == f]))) for f in used_folds
        }
        test_blend = None if tests is None else _squeeze(blend(tests[1], weights))
        submission = blend_submission_files(members, weights) if blend_submissions else None
    except EnsembleError as exc:
        click.echo(f"エラー: {exc}", err=True)
        sys.exit(2)
    best_single = metric.best(singles.values())

    click.echo("単体: " + ", ".join(f"{k}={v:.6g}" for k, v in singles.items()))
    click.echo("重み: " + ", ".join(f"{k}={w:.3f}" for k, w in weights.items() if w > 0))
    click.echo(f"ブレンド CV（重みを全 OOF で選択・楽観的）: {optimistic:.6g}")
    click.echo(f"ブレンド CV（nested・比較にはこちらを使う）  : {nested_score:.6g}")
    if not metric.is_improvement(nested_score, best_single):
        click.echo("注意: nested の CV は単体の最良を上回っていません。このアンサンブルは採用しない方が安全です")
    for reason in member_reasons:
        click.echo(f"注意: {reason}。このアンサンブルは比較対象外として記録します")

    # 前回の成果物（提出ファイルや重みを含む）を消してから書く。途中で止まった場合は「実行中」の印だけが残る
    A.start_run(out_dir, f"ensemble/{name}")
    (out_dir / WEIGHTS_FILE).unlink(missing_ok=True)
    id_col = base.columns[0]
    A.save_oof(out_dir, base[id_col], _squeeze(y), _squeeze(nested), folds, id_col=id_col)
    if tests is not None:
        test_base = tests[0]
        A.save_test_pred(out_dir, test_base[test_base.columns[0]], test_blend, id_col=test_base.columns[0])
    else:
        click.echo("注意: test_pred.csv が揃っていないので、テスト予測のブレンドは作っていません")
    if submission is not None:
        submission.to_csv(out_dir / A.SUBMISSION_FILE, index=False)
        click.echo("submission.csv を同じ重みで平均しました（提出値が予測値そのもののコンペでだけ有効）")
    (out_dir / WEIGHTS_FILE).write_text(json.dumps(weights, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    cv = CVResult(
        oof=nested,
        test_pred=None,
        fold_scores=fold_scores,
        cv_score=nested_score,
        used_folds=used_folds,
        all_folds=used_folds,
        n_rows=len(folds),
        n_scored=int(scored.sum()),
        metric_name=metric.METRIC_NAME,
        greater_is_better=metric.GREATER_IS_BETTER,
        elapsed_sec=time.time() - started,
        train_on=train_on,
        target_dtype=target_dtype(y),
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
        evaluator_state=evaluator_state,
        not_comparable=member_reasons,
        validation=validation,
        extra={
            "member_oof_sha256": {member.name: member.oof_sha256 for member in members},
            "weights": weights,
            "single_scores": singles,
            "cv_optimistic": optimistic,
            "cv_nested": nested_score,
            "history": history,
        },
        root=root,
    )
    click.echo(
        f"保存しました: {out_dir.relative_to(root)}（oof.csv は nested のブレンド。次の段のスタッキングにも使えます）"
    )


if __name__ == "__main__":
    main()
