---
name: kaggle-submit
description: Kaggle への提出を、事前検査 → 人の承認 → 実行 → スコアの記録の順で行う。提出は1日の回数が限られ、取り消せないので、人が明示的に呼んだときだけ使う。
argument-hint: "<提出する exp/run または submission.csv のパス> [メッセージ]"
disable-model-invocation: true
---

# Kaggle への提出

対象: $ARGUMENTS

提出枠は1日数回で、使ったら戻りません。エージェントが行うのは事前検査（dry-run）までです。
**実際の提出コマンドは、検査結果を人に見せて「提出してよい」と言われてから実行します。**

## 1. 提出する価値があるか

提出は「CV では分からないこと」を確かめるために使います。次のどれかに当てはまるかを先に答える。

- CV と LB の対応をまだ確かめていない（最初の1回）
- CV が fold のばらつきを超えて改善し、`/kaggle-score-check` を通った
- 学習とテストの分布の違いなど、LB でしか測れない仮説の検証
- 最終提出の候補を決めるための確認

「とりあえず出してみる」「CV は変わらないが念のため」は提出しない。

## 2. 事前検査（何も送らない）

```
make submit FILE=output/experiments/<exp>/<run>/submission.csv MSG="<何を変えたか>"
```

表示を確認する。

- 形式: sample_submission と列・行数・id の集合と並び・欠損が一致しているか（id は文字列として比べる。`001` を `1` と書いた提出は不合格）
- 実験と CV: `results.json` から読んだ実験名と CV。比較対象外の結果（debug、一部 fold など）は不合格になる
- 提出枠: 今日の残り回数（Kaggle に問い合わせた値。取れなければ台帳から数えた値）
- 警告: 評価器が凍結後に変わっている、未コミットの変更がある状態で学習した、締切が近い

エラーが1つでもあれば提出しない。警告は内容を人に伝える。

## 3. 人に確認する

次をまとめて示し、提出してよいかを尋ねる。

- 何を提出するか（実験名、基準からの変更点、CV と基準との差）
- なぜ今提出するのか（上の4つのどれか）
- 今日の残り回数と、提出後の残り
- 事前検査の警告

## 4. 提出する（承認を得てから）

```
make submit-execute FILE=output/experiments/<exp>/<run>/submission.csv MSG="<何を変えたか>"
```

- 実行時にもう一度確認が入る（フックと設定の ask ルール）。`make submit` に `ARGS=--execute` を渡しても提出にはならない。提出するのは `make submit-execute` だけ。
- 提出が受け付けられると（出力に `Submission ref:` が出ると）、`docs/submissions.csv` に1行記録される。メッセージの先頭に実験名と CV が自動で付く。
- 終了コード 1 は「受け付けられなかった」で、台帳には記録されない。出力をそのまま人に伝え、原因が分かるまで再実行しない（同じ失敗で枠を減らさないため）。受け付けられたか分からないときは、`kaggle competitions submissions <slug>` で確かめてから判断する。
- 採点まで待つなら `ARGS="--wait 600"`（秒。0 は 12 時間まで）。終了コード 3 は「提出済みだが採点エラー」、124 は「採点待ちの時間切れ」。どちらも提出枠は使われていて、台帳に行が残る。
- コード提出型のコンペは `/kaggle-code-competition` の手順で、`--kernel <user>/<slug> --kernel-version <N>` を両方付ける。

## 5. スコアを記録する

```
make lb          # 採点状況を確認し、台帳に LB を書き戻す（待つなら ARGS="--watch"）
make results     # docs/experiments.md の表に CV・LB・Gap を並べる
```

- LB の値と、CV との差（Gap）を人に報告する。Gap がこれまでの実験と大きく違えば、その事実を伝え、`/kaggle-error-analysis` を提案する。
- `SESSION_NOTES.md` と `docs/hypotheses.md` に LB の結果を書く。
- 採点エラーになった場合は、エラーの文言と提出ファイルの検査結果を並べて報告する。

## してはいけないこと

- 人の承認なしに `--execute` を付けて実行する
- 形式検査を `--skip-validation` で飛ばす（sample_submission が無いコンペで、人が了承した場合を除く）
- LB の値を見て、評価器（指標・fold）や CV の計算方法を変える
- 1日の枠を使い切る提案をする（最後の1回は、形式エラーなどのやり直し用に残す）
