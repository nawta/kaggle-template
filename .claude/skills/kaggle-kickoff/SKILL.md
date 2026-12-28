---
name: kaggle-kickoff
description: 新しい Kaggle コンペを始めるときの立ち上げ手順。コンペ情報の転記、指標の実装とテスト、EDA、CV 設計と共有 fold、ベースライン、評価器の凍結までを順に進める。「コンペを始める」「このコンペに参加する」「セットアップして」と言われたときに使う。
argument-hint: "[コンペの slug または URL]"
---

# コンペの立ち上げ

対象: $ARGUMENTS

最初の数日で決めた「指標の実装」と「検証の切り方」が、その後のすべての実験の土台になります。
ここを急ぐと、後で全実験をやり直すことになります。各段階の終わりで人に確認を取り、勝手に先へ進みません。

## 進め方

進捗は `TODO.md` に書き、段階ごとにコミットします。

### 1. 事実を集めて転記する

1. 公式の Overview / Data / Evaluation / Rules を読む。`kaggle competitions pages list <slug> --page-name rules --content`（`description`・`evaluation` も同様）、kaggle MCP、または人に貼ってもらう。読めなかったページは読めなかったと伝える。
2. `competition/competition.toml` を埋める（編集時に確認が入る）。書くのは公式ページにあった事実だけ。分からない項目は空のままにし、推測で埋めない。
3. `pyproject.toml` の `name` と、実験の `WANDB_PROJECT_NAME` をコンペ名に変える。
4. ルールで確認すること: 外部データと学習済みモデルの可否、1日の提出回数、最終提出の本数、チームの上限、コード提出型かどうか（実行時間・インターネット・GPU）。

### 2. 指標を実装し、手計算と突き合わせる

1. `competition/metric.py` の `METRIC_NAME`・`GREATER_IS_BETTER`・`score` を Evaluation ページの定義どおりに書く。平均の取り方、クリップ、丸め、クラスの重みまで確認する。
2. `tests/test_metric.py` の期待値を、公式の説明や例から**手で計算した値**に差し替える。実装を写して期待値を作らない。
3. 公式や Discussion に指標のコードがあれば、同じ入力で値が一致するか確かめる。
4. `make test` が通ることを確認する。

### 3. データを置いて EDA する

1. ルールへの同意は人がブラウザで行う。済んだら `kaggle competitions download <slug> -p input/<slug>` で取得して展開する。`input/` は以後読み取り専用。
2. EDA の結果を `competition/overview.md` にまとめる。必ず見るもの:
   - id は一意か。学習データ内、学習とテストの間に重複や酷似した行はないか
   - 同じ患者・ユーザー・動画・日付のような「まとまり」があるか。テストはそのまとまりで分かれているか
   - 時刻の列があるか。テストは学習より未来か
   - 目的変数の分布、欠損、外れ値。学習とテストで分布が違う列はないか
   - 目的変数と不自然に強く相関する列（リークの候補）はないか
3. 図は `docs/figs/eda/` に保存し、何が見えるかを1行添える。

### 4. 検証の切り方を人と決める

1. 「テストがどう切られているか」に合わせた分割を提案する。根拠（EDA のどの事実から決めたか）と、別案を取らなかった理由を書く。似たコンペで検証がどう外れたかは `python3 tools/kaggle_kb.py similar …` と `python3 tools/kaggle_kb.py search --scope patterns --category validation_strategy` で引き、根拠に id を添える（`/kaggle-kb`）。
2. 人の承認を得てから、決めた切り方を `competition/competition.toml` の `[validation]` に書く（編集時に確認が入る）。分割方法（`strategy`）、まとまりの列（`group_column`）、時刻の列（`time_column`）のうち、このコンペに当てはまるものを埋める。**fold を作る前、最初の実験の前に書く。** 書いた項目は、fold の作成時（`tools/make_folds.py`）と実験のたび（`utils/runner.py`）に確かめられ、合わないものは止まる。空のままだと、グループや時刻を無視した分割でも通る。あとから書くと、それまでに学習した実行は比較対象外になり、学習し直しが要る。
3. 共有 fold を作る:
   ```
   make folds ARGS="--train input/<slug>/train.csv --id-col <id> --strategy <kfold|stratified|group|stratified_group> ..."
   ```
   時系列などの独自分割は、fold 列を自分で作って `utils.folds.save_folds` に渡す（先頭ブロックは fold=-1）。`time_column` を書いたコンペでは、`make folds` は表を作らずに止まる。
4. 表示された fold ごとの行数と目的変数の平均を確認する。

### 5. ベースラインを通す

1. `experiments/exp000_sample`（Claude が実行するなら `expA00_sample`）をコピーし、`load_data`・`make_fit_predict`・`make_submission` をコンペ用に書き換える。設定の `fold_name` を作った fold 表の名前にする。
2. `make debug EXP=<フォルダ>` で1 fold だけ通す。
3. 全 fold を `make train EXP=<フォルダ> NUM=001` で流し、`EXIT=0` を確認してから `make results`。
4. `competition/competition.toml` の `sample_submission` を設定し、`make submit FILE=... MSG="baseline"` の事前検査が通ることを確かめる（提出はまだしない）。

### 6. 評価器を凍結する

指標のテストと分割に人が納得したら `make freeze REASON="..."`。以後、指標・CV ループ・fold は書き換えません（フックが止めます）。

### 7. CV と LB の対応を1回だけ確かめる

人の承認を得て、ベースラインを1回提出する（`/kaggle-submit`）。CV と LB の値、差を `make lb` と `make results` で台帳に残す。大きく食い違うなら、実験を重ねる前に分割を見直す。

### 8. 方針を書く

1. `KAGGLE_DIRECTION.md` に、このコンペで何を狙うか・人とエージェントの分担を書く。
2. `competition/experiment.template.toml` を `competition/experiment.toml` にコピーし、問い・仮説・打ち切り条件・予算を埋める。
3. `/kaggle-kb` と `/kaggle-research` で過去の類似コンペと Discussion を調べ、仮説の一覧（`docs/hypotheses.md`）を作る。

## 終わったら報告すること

各段階の状態（済 / 未 / 保留）、確認できなかった公式情報、CV 設計の根拠、ベースラインの CV と LB。
