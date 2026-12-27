---
name: kaggle-score-check
description: 「CV が改善した」という結果を、成果物から数字を取り直して検証する。ベスト更新を報告する前、提出する実験を決める前、改善幅が小さいとき、スコアが良すぎるときに使う。実装した文脈を引き継がない別のエージェントが確認する。
argument-hint: "<候補の exp/run> [基準の exp/run]"
context: fork
agent: score-skeptic
---

次の実験結果を検証してください。

対象: $ARGUMENTS

1つ目が候補、2つ目が比較の基準です。基準が書かれていなければ、`docs/results.tsv` の中で
候補より前に記録された、比較可能（comparable=yes、status が crash/discard でない、eval_state が changed でない、候補と同じ系列 series）な実験のうち CV が最良のものを基準にします。

成果物は `output/experiments/<exp>/<run>/`（`results.json`、`oof.csv`、`test_pred.csv`）、
実行ログは `logs/runs/`、台帳は `docs/results.tsv`、指標は `competition/metric.py` にあります。
`python` が直接使えなければ `uv run python` を使ってください。

あなたの定義にある7項目を上から順に確認し、決められた形で報告してください。
数字はすべて自分で取り直し、確認できなかった項目は「未確認」と書いて判定を「追試が必要」にします。
ファイルは書き換えません。
