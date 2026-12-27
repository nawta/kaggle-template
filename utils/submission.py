"""提出ファイルの形式検査。

設計ドキュメント: docs/agentic_kaggle.md（「提出の手順」）
関連: tools/submit.py（提出前に必ず呼ぶ）, tests/test_submission.py

提出枠は1日あたり数回しかない。形式エラーで枠を捨てないよう、sample_submission と
突き合わせて「列名・行数・id の集合と並び・欠損・無限大」を提出前に確認する。

sample_submission 自体に id の重複や欠損がある形式（1つの id に複数行、空欄のままの列など）では、
重複や欠損そのものは誤りとせず、sample と同じになっているかだけを見る。
"""

from __future__ import annotations

from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd

from utils.artifacts import read_id_csv


def validate_submission(
    sub: pd.DataFrame,
    sample: pd.DataFrame,
    *,
    id_col: str | None = None,
    check_order: bool = True,
) -> list[str]:
    """問題点の一覧を返す。空リストなら形式は sample_submission と一致している。"""
    problems: list[str] = []
    id_col = id_col or sample.columns[0]

    if list(sub.columns) != list(sample.columns):
        missing = [c for c in sample.columns if c not in sub.columns]
        extra = [c for c in sub.columns if c not in sample.columns]
        detail = []
        if missing:
            detail.append(f"足りない列 {missing}")
        if extra:
            detail.append(f"余分な列 {extra}")
        if not detail:
            detail.append("列の順番が違う")
        problems.append(f"列が sample_submission と違います: {'、'.join(detail)}")
    if len(sub) != len(sample):
        problems.append(f"行数が違います: 提出 {len(sub)} 行 / sample {len(sample)} 行")
    if id_col not in sub.columns or id_col not in sample.columns:
        problems.append(f"id 列 {id_col!r} がありません")
        return problems

    sub_ids = sub[id_col].astype(str)
    sample_ids = sample[id_col].astype(str)
    repeated_in_sample = bool(sample_ids.duplicated().any())
    if not repeated_in_sample and sub_ids.duplicated().any():
        problems.append(f"id が重複しています（例: {sub_ids[sub_ids.duplicated()].head(3).tolist()}）")
    if set(sub_ids) != set(sample_ids):
        lacking = sorted(set(sample_ids) - set(sub_ids))[:3]
        unknown = sorted(set(sub_ids) - set(sample_ids))[:3]
        problems.append(f"id の集合が違います: 足りない例 {lacking} / 余分な例 {unknown}")
    elif repeated_in_sample and Counter(sub_ids) != Counter(sample_ids):
        problems.append("id ごとの行数が sample_submission と違います")
    elif check_order and len(sub) == len(sample) and not (sub_ids.to_numpy() == sample_ids.to_numpy()).all():
        problems.append("id の並びが sample_submission と違います")

    for col in sub.columns:
        if col == id_col:
            continue
        values = sub[col]
        empty_in_sample = col in sample.columns and bool(sample[col].isna().any())
        if values.isna().any() and not empty_in_sample:
            problems.append(f"列 {col!r} に欠損が {int(values.isna().sum())} 個あります")
        if pd.api.types.is_numeric_dtype(values) and np.isinf(values.to_numpy(dtype=float, na_value=np.nan)).any():
            problems.append(f"列 {col!r} に無限大があります")
        if col in sample.columns and not sample[col].isna().all():
            want_numeric = pd.api.types.is_numeric_dtype(sample[col])
            if want_numeric != pd.api.types.is_numeric_dtype(values):
                problems.append(f"列 {col!r} の型が違います: 提出 {values.dtype} / sample {sample[col].dtype}")
    return problems


def check_submission_file(sub_path, sample_path, *, id_col: str | None = None, **kwargs) -> list[str]:
    """ファイルを読んで `validate_submission` を呼ぶ。

    id 列は文字列のまま読んで比べる。"001" と 1 のように、数値として読むと同じに見える
    id の表記の違い（Kaggle 側では別の id として扱われる）を見逃さないため。
    """
    sub_path, sample_path = Path(sub_path), Path(sample_path)
    if not sub_path.exists():
        return [f"提出ファイルがありません: {sub_path}"]
    if not sample_path.exists():
        return [f"sample_submission がありません: {sample_path}"]
    sample = read_id_csv(sample_path, id_col)
    id_col = id_col or sample.columns[0]
    try:
        sub = read_id_csv(sub_path, id_col)
    except ValueError as exc:  # id 列が無い、空のファイルなど
        return [f"提出ファイルを読めません: {exc}"]
    return validate_submission(sub, sample, id_col=id_col, **kwargs)


def assert_valid_submission(sub: pd.DataFrame, sample: pd.DataFrame, **kwargs) -> None:
    problems = validate_submission(sub, sample, **kwargs)
    if problems:
        raise ValueError("提出ファイルの形式に問題があります:\n- " + "\n- ".join(problems))
