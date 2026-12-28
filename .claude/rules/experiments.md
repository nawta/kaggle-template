---
paths:
  - "experiments/**"
---

# 実験フォルダを触るときの決まり

- **終わった実験は書き換えない。** 設定だけ変えるなら `exp/<番号>.yaml` を足す。コードを変えるならフォルダをコピーして新しい実験にする（人間用 `exp{NNN}_名前`、Claude 用 `exp{A-Z}{NN}_名前`）。過去の結果を再現できなくなるため。
- **実験側に書くのは「データの読み方・特徴量・モデル」だけ。** 分割・採点・保存は `utils/runner.py` に任せる。CV ループや指標を実験フォルダに書き直さない。
- **学習データに fit する処理は `fit_predict` の中で行う。** 標準化、target encoding、欠損補完、特徴選択、early stopping の止め時など。fold の外で全データに fit するとリークになる。
- **行を黙って落とさない。** 学習データが fold 表より少ないと、共通の流れがエラーで止める。意図して絞るなら理由と件数をログに出し、`run_experiment(allow_row_subset=True)` を渡す（その結果は比較対象外になる）。
- **fold は行番号ではなく id で突き合わせる（`utils/folds.py`）。** id は文字列として比べるので、先頭に 0 が付く id は `dtype=str` で読む。提出ファイルの id も同じ表記のまま書く。
- **グループや時系列の構造があるデータは、分割方法で守る。** `ExperimentData(groups=...)` を渡し、`fold_strategy` を `group` か `stratified_group` にする（group を渡したのに `kfold` のままだとエラーになる）。時系列は fold を時間順に振り、`train_on="past"` を使う。`ExperimentData(times=...)` も渡すと、fold 番号が時刻の順かどうかを確かめられる。`competition/competition.toml` の `[validation]` に書いてある項目と合わない実験は、学習の前に `FoldError` で止まる。`time_column` が書いてあれば、`train_on="past"` と `times` の両方が必須になる。止まったら `[validation]` を消さずに、実験の側を直す。
- **テストデータの中身をコードに埋め込まない。** 見えているテストの値・統計・行数に依存する分岐や定数を書かない。推論時に手に入らない列を特徴に使わない。
- **モデルの seed と fold の seed は別物。** `seed` を変えても分割は変えない。分割を変えるなら `fold_name` を変え、別の系列として扱う。凍結中は、凍結の記録に無い fold 表を使う実験が `FoldError` で止まる。分割を増やすかどうかは人が決める。増やすときは `tools/make_folds.py` で表を作り、`make refreeze REASON=...` で凍結に加える。
- **`run.py` から `pipeline.py` は相対 import のままにする。** コピー元の pipeline を読み込む事故を防ぐため。
- **新しいフォルダには `SESSION_NOTES.md` を置く。** 仮説・結果（CV と LB の数値）・次の一手を書く。
- 全 fold を回す前に `exp.debug=true` で1 fold だけ通し、形式エラーを先に潰す（出力先は `<番号>_debug` で、本番の結果とは別になる）。長い学習は `make train` で流す（`/kaggle-long-job`）。
