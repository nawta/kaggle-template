---
name: kaggle-leak-audit
description: 実験コードのリークと検証設計の穴を監査する。新しい実験を全 fold で回す前、CV が急に良くなったとき、CV と LB が食い違ったとき、スタッキングや target encoding を入れたときに使う。実装した文脈を引き継がない別のエージェントが確認する。
argument-hint: "<実験フォルダ名（例: expA03_te）> [気になっている点]"
context: fork
agent: leak-auditor
---

次の実験を監査してください。

対象: $ARGUMENTS

コードは `experiments/<フォルダ>/`（`pipeline.py`・`run.py`・`exp/*.yaml`）、共通の流れは `utils/runner.py` と `utils/cv.py`、
指標は `competition/metric.py`、コンペの事実は `competition/competition.toml` と `competition/overview.md`、
成果物は `output/experiments/<フォルダ>/<run>/` にあります。`python` が直接使えなければ `uv run python` を使ってください。

あなたの定義にある観点を1つずつ確認し、決められた形で報告してください。
「気になっている点」が書かれていれば、それを最初に調べます。
CV と LB の食い違いが理由の場合は、`docs/results.tsv` の CV・LB・Gap の並びも見て、
食い違いがこの実験から始まったのか、以前からあったのかを切り分けてください。
ファイルは書き換えません。
