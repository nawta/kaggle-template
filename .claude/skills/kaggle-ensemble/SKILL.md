---
name: kaggle-ensemble
description: 保存済みの OOF を使ってアンサンブル（hill climbing による重み探索、スタッキング）を作り、過学習していないかを確かめる。「アンサンブルして」「ブレンドして」「モデルを混ぜて」と言われたとき、比較可能な実験が2本以上たまったときに使う。
argument-hint: "[混ぜたい実験（exp/run）の一覧。省略時は台帳から候補を選ぶ]"
---

# アンサンブル

対象: $ARGUMENTS

全実験の OOF とテスト予測が同じ形・同じ fold で保存されているので、モデルを学習し直さずに混ぜ方を試せます。
ただし、混ぜ方を OOF で選ぶこと自体が OOF への当てはめです。素直な推定値（nested）を必ず見ます。

## 候補を選ぶ

`docs/results.tsv` から、次をすべて満たす実験だけを候補にする。

- `comparable` が yes（全 fold・非 debug）、`status` が crash / discard でない
- 評価器の世代（`eval_gen`）と fold の fingerprint が同じ
- `test_pred.csv` がある（提出まで作る場合）

discard にした実験でも、単体では弱いが他と誤差の出方が違うモデルは混ぜると効くことがある。候補から機械的に外さず、OOF の相関を見て決める。

## 重みを探す

```
make ensemble NAME=<名前> RUNS="output/experiments/<exp1>/<run> output/experiments/<exp2>/<run> ..."
```

- fold・id・正解が一致しない OOF が混ざっていると、ツールがエラーで止める（fold が違う OOF を混ぜるとリークで良く見える）。止まったら、その実験を共有 fold で回し直すか候補から外す。
- 出力は `output/experiments/ensemble/<名前>/`。`results.json` に重み・単体スコア・2種類の CV が入り、`make results` で台帳に載る。
- 提出する値が予測値そのもの（回帰値・確率）のコンペなら、`ARGS="--blend-submissions"` で `submission.csv` も同じ重みで平均できる。ラベルや順位を提出するコンペでは、`test_pred.csv` のブレンドから実験側の `make_submission` で作り直す。
- 重みを OOF の偶然に合わせすぎないよう、`ARGS="--min-delta <値>"` に fold のばらつき程度の値を入れる。

## 結果の読み方

| 表示 | 意味 |
|---|---|
| ブレンド CV（楽観的） | 重みを全 OOF で選び、同じ OOF で測った値。必ず良く見える |
| ブレンド CV（nested） | fold k の重みを fold k 以外で選んで測った値。**他の実験と比べるのはこちら** |

- nested が単体の最良を上回らなければ、そのアンサンブルは採用しない。
- 楽観的な値と nested の差が大きいなら、モデル数に対してデータが足りないか、似たモデルを入れすぎている。候補を減らす。
- 採用する前に `/kaggle-score-check ensemble/<名前> <単体の最良>` を通す。

## スタッキングをする場合

- 2段目のモデルは、1段目の **OOF 予測だけ**で学習する。1段目が学習に使った行への予測（in-sample）を入力にしない。
- 2段目も同じ共有 fold で CV する。fold を作り直さない。
- 2段目に元の特徴を足すときは、1段目と同じリークの観点で `/kaggle-leak-audit` を通す。
- hill climbing の出力（`oof.csv` は nested のブレンド）は、そのまま次の段の入力にできる。

## 最終提出に向けて

- 提出枠の最後の数日は、新しいモデルを足すより、seed を変えた学習の平均で安定させる方が効くことが多い。
- 最終提出は `competition/competition.toml` の `final_selections` 本。CV が最良で安定しているものと、LB が最良のものを1本ずつ、のように性格の違う組にする案を人に示す。選ぶのは人。
- Public LB に合わせて重みを手で調整しない。LB の件数が少ないと、そのまま Private で崩れる。
