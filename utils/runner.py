"""実験1回ぶんの共通の流れ（seed 固定 → 共有 fold → CV → 成果物の保存）。

設計ドキュメント: docs/agentic_kaggle.md（「実験フォルダの構成」「共有 fold」）
関連: utils/cv.py, utils/folds.py, utils/artifacts.py, utils/submission.py, utils/competition.py,
      experiments/exp000_sample/pipeline.py（呼び出し例）, tests/test_runner.py

実験フォルダ側に書くのは「データの読み方・特徴量・モデル」だけにして、
分割・採点・保存の形式はここで全実験共通にする。形式が揃っているので、
どの実験の OOF もそのままアンサンブル（tools/hill_climb.py）と誤差分析に回せる。
"""

from __future__ import annotations

import hashlib
import re
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from utils import artifacts, evaluator
from utils import competition as competition_config
from utils.artifacts import SUBMISSION_FILE, start_run
from utils.cv import CVResult, run_cv
from utils.folds import (
    GROUP_STRATEGIES,
    FoldError,
    assert_folds_follow_time,
    load_folds_meta,
    load_or_make_folds,
    remove_folds,
)
from utils.seed import seed_everything
from utils.submission import assert_valid_submission

__all__ = ["ExperimentData", "run_experiment", "run_name", "start_run"]

MAX_RUN_NAME = 100
TRUE_WORDS = ("true", "1", "yes", "on", "y", "t")  # 設定の上書きで「真」と読まれる書き方


@dataclass
class ExperimentData:
    """共通の流れが必要とする最小限のデータ。特徴量やモデルは fit_predict の中に閉じ込める。"""

    train_ids: np.ndarray
    y: np.ndarray
    test_ids: np.ndarray | None = None
    groups: np.ndarray | None = None
    sample_submission: pd.DataFrame | None = None
    id_col: str = "id"
    times: np.ndarray | None = None  # 行ごとの時刻（数値か datetime）。train_on="past" の fold の順番を確かめる


def run_name(choice: str, overrides=(), *, debug: bool | None = None) -> str:
    """出力フォルダの名前を決める。設定番号に、コマンドラインで上書きした項目を足す。

    例: exp=001 → "001" / exp=001 exp.seed=1 → "001_seed=1" / exp=001 exp.debug=true → "001_debug"

    上書きした実行や debug 実行が、同じ番号の本番の結果を黙って上書きしないようにするため。
    `env.*`（出力先などの環境）の上書きは名前に含めない。
    debug には、読み込み済みの設定の値（cfg.exp.debug）を渡す。省略すると上書きの文字列から判定する。
    """
    extras, debug_override = [], False
    for raw in overrides:
        item = str(raw).strip().lstrip("+~")
        if not item.startswith("exp."):
            continue
        key, _, value = item[len("exp.") :].partition("=")
        if key == "debug":
            debug_override = value.strip().lower() in TRUE_WORDS
            continue
        text = f"{key}={value}"
        safe = re.sub(r"[^\w.=+-]+", "-", text)
        if safe != text:
            # フォルダ名に使えない文字を置き換えた。別の値が同じ名前にならないよう、元の文字列のハッシュを足す
            safe = f"{safe}-{hashlib.sha256(text.encode()).hexdigest()[:6]}"
        extras.append(safe)
    name = "_".join([str(choice), *sorted(extras)])
    if len(name) > MAX_RUN_NAME:  # 上書きが多いときは、短い名前 + 内容のハッシュにする
        name = f"{name[: MAX_RUN_NAME - 9]}_{hashlib.sha256(name.encode()).hexdigest()[:8]}"
    is_debug = debug_override if debug is None else bool(debug)
    return f"{name}_debug" if is_debug else name


def _check_split_against_facts(data: ExperimentData, fold_path, fold_strategy: str, train_on: str) -> dict[str, str]:
    """実験の分割が、コンペの事実（competition.toml の [validation]）と合っているかを確かめる。

    分割方法は実験ごとの設定で決まるので、group や時系列の構造があるデータを kfold で回しても
    ほかの検査には掛からず、良すぎる CV が「比較可能」として残る。空の項目は確かめない。
    戻り値は、照合した条件（空の項目は空文字）。results.json に残し、あとで条件を書いたり変えたりしたときに、
    その条件では確かめていない実行を見分ける（tools/collect_results.py の cv_problem）。
    """
    facts = competition_config.load_competition().get("validation", {})
    checked = {key: facts.get(key) or "" for key in ("strategy", "group_column", "time_column")}
    required, group_column, time_column = checked.values()
    table = Path(fold_path)
    made_with = load_folds_meta(table).get("strategy", "記録なし") if table.exists() else fold_strategy
    if required and (fold_strategy != required or made_with != required):
        raise FoldError(
            f"このコンペの分割方法は {required} です（competition/competition.toml の [validation] strategy）が、"
            f"実験の設定は fold_strategy={fold_strategy}、fold 表 {table} の作り方は {made_with} です"
        )
    if (group_column or required in GROUP_STRATEGIES) and data.groups is None:
        raise FoldError(
            f"このコンペのデータには group があります（competition/competition.toml の [validation]: "
            f"strategy={required or '未設定'}, group_column={group_column or '未設定'}）。"
            "ExperimentData(groups=...) に渡してください。渡さないと、同じ group が学習側と検証側に分かれていないかを確かめられません"
        )
    if time_column and train_on != "past":
        raise FoldError(
            f"このコンペは時刻の列 {time_column} で検証を切ります（competition/competition.toml の [validation]）が、"
            f"この実験は train_on={train_on!r} です。検証より未来の行でも学習するので、CV が良く出すぎます。"
            "run_experiment に train_on='past' を渡してください"
        )
    if time_column and data.times is None:
        raise FoldError(
            f"時刻の列 {time_column}（competition/competition.toml の [validation]）を "
            "ExperimentData(times=...) に渡してください。渡さないと、fold 番号が時刻の順かを確かめられません"
        )
    return checked


def run_experiment(
    *,
    exp_name: str,
    output_dir,
    data: ExperimentData,
    fit_predict: Callable,
    seed: int,
    fold_path,
    fold_strategy: str = "kfold",
    n_splits: int = 5,
    fold_seed: int = 42,
    stratify_bins: int | None = None,
    use_folds=None,
    train_on: str = "rest",
    allow_row_subset: bool = False,
    make_submission: Callable | None = None,
    config: dict | None = None,
    debug: bool = False,
    logger=None,
) -> CVResult:
    """実験を1回実行し、oof.csv / test_pred.csv / submission.csv / results.json を書く。

    Args:
        fit_predict: `(train_idx, valid_idx, fold) -> (valid_pred, test_pred)`。utils.cv.run_cv を参照。
        seed: モデルの seed。fold の分割には使わない（seed を変えても分割は変わらない）。
        fold_path: 共有 fold 表の置き場所。無ければ fold_* の条件で作って保存する。
        use_folds: 回す fold。debug=True のときは先頭の1つだけ回す。
        train_on: "rest" か "past"（utils.cv.run_cv を参照）。results.json に記録される。
        allow_row_subset: 学習データが fold 表の一部の行だけでも続ける（結果は比較対象外になる）。
        make_submission: `(test_ids, test_pred) -> DataFrame`。sample_submission があれば形式を検査する。

    テスト予測の保存、提出ファイルの作成や検査で失敗しても、CV の結果（results.json）は
    書いてから例外を送出する。
    """
    output_dir = Path(output_dir)
    start_run(output_dir, exp_name)  # 前回の成果物を消し、「実行中」の印を置く
    # 学習を始める時点の状態を記録する（学習中のコミットや編集を結果に混ぜない）
    git_state = artifacts.git_info()
    evaluator_state = evaluator.verify()
    evaluator_state["digest"] = evaluator.code_digest()
    seed_everything(seed)

    frozen = evaluator.frozen_paths()
    if frozen and Path(fold_path).resolve() not in frozen:
        raise FoldError(
            f"評価器は凍結中ですが、fold 表 {fold_path} は凍結の対象に入っていません。このまま学習すると、"
            "比べる相手のいない別の分割の CV が「凍結中」の結果として残ります。凍結した fold 表を使うか、"
            "分割を増やすと人が決めたのなら、tools/make_folds.py で表を作ってから make refreeze REASON=... で凍結に加えてください"
        )
    validation = _check_split_against_facts(data, fold_path, fold_strategy, train_on)
    assignment = load_or_make_folds(
        fold_path,
        data.train_ids,
        y=data.y if fold_strategy in ("stratified", "stratified_group") else None,
        groups=data.groups,
        n_splits=n_splits,
        seed=fold_seed,
        strategy=fold_strategy,
        stratify_bins=stratify_bins,
        id_col=data.id_col,
        allow_subset=allow_row_subset,
    )
    folds = assignment.folds
    if assignment.created and evaluator_state["status"] != "unfrozen":
        # 凍結時にあった fold 表が、この環境には無かった（clone した直後など）。いま作り直した表が
        # 凍結時と同じ内容かを、学習の前に確かめる。違う分割で回した結果を「凍結中」として残さない
        broke = sorted(set(evaluator.verify()["changed"]) - set(evaluator_state["changed"]))
        if broke:
            remove_folds(fold_path)
            raise FoldError(
                f"作り直した fold 表が、凍結したときの内容と違います: {broke}。"
                "学習データの行の並びや内容、ライブラリの版が凍結時と違う可能性があります。"
                "凍結した環境の output/folds/ をコピーして使ってください（作り直した表は消しました）"
            )
    if train_on == "past" and data.times is not None:
        assert_folds_follow_time(folds, data.times)
    if logger is not None:
        if assignment.created:
            logger.info(
                f"fold 表を新しく作りました: {fold_path}（{fold_strategy}, n_splits={n_splits}, seed={fold_seed}）"
            )
        if len(folds) != assignment.n_table:
            logger.warning(
                f"学習データは fold 表 {assignment.n_table} 行のうち {len(folds)} 行だけです（結果は比較対象外）"
            )
    selected = None if use_folds is None else [int(f) for f in use_folds]
    if debug:
        selected = (selected or sorted(int(f) for f in np.unique(folds) if f >= 0))[:1]
        if logger is not None:
            logger.info(f"debug: fold {selected} だけを回します（結果は比較対象外）")

    cv = run_cv(data.y, folds, fit_predict, use_folds=selected, train_on=train_on, seed=seed, logger=logger)

    artifacts.save_oof(output_dir, data.train_ids, data.y, cv.oof, folds, id_col=data.id_col)
    submission_error: Exception | None = None
    if cv.test_pred is not None and data.test_ids is not None:
        try:
            artifacts.save_test_pred(output_dir, data.test_ids, cv.test_pred, id_col=data.id_col)
            if make_submission is not None:
                submission = make_submission(data.test_ids, cv.test_pred)
                if data.sample_submission is not None:
                    settings = competition_config.load_competition().get("submission", {})
                    assert_valid_submission(
                        submission,
                        data.sample_submission,
                        id_col=settings.get("id_column") or None,
                        check_order=bool(settings.get("check_row_order", True)),
                    )
                submission.to_csv(output_dir / SUBMISSION_FILE, index=False)
        except Exception as exc:  # CV の結果は残してから知らせる
            submission_error = exc

    artifacts.save_results(
        output_dir,
        exp_name=exp_name,
        cv=cv,
        config=config,
        seed=seed,
        fold_fingerprint=assignment.fingerprint,
        target_fp=artifacts.target_fingerprint(data.train_ids, data.y),
        n_fold_table=assignment.n_table,
        debug=debug,
        git=git_state,
        evaluator_state=evaluator_state,
        validation=validation,
        extra={"submission_error": repr(submission_error)} if submission_error else None,
    )
    if submission_error is not None:
        raise submission_error
    return cv
