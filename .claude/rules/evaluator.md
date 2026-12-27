---
paths:
  - "competition/**"
  - "utils/cv.py"
  - "utils/folds.py"
  - "utils/runner.py"
  - "utils/artifacts.py"
---

# 評価まわり（指標・CV・fold・成果物）を触るときの決まり

ここは全実験の比較の土台です。変更すると、過去の CV と比較できなくなります。

- **指標の実装は `competition/metric.py` の1か所だけ。** 他の場所に同じ指標を書かない。変えたら `tests/test_metric.py` の期待値を「公式の定義から手計算した値」に更新する（実装を写して期待値を作らない）。
- **凍結後（`competition/evaluator.lock.json` がある状態）は書き換えない。** スコアを上げる目的での変更は禁止。評価器のバグを見つけたら、編集せずに根拠（再現手順と影響する実験）を人に報告する。直すのは人の判断で、直したら `make refreeze REASON=...`。世代が変わった CV 同士は比較しない。
- **`competition/competition.toml` は公式ページから転記した事実だけを書く。** 推測で埋めない。空欄は「未確認」として扱い、確認できたら出典（ページ名と日付）をコミットメッセージに残す。
- **成果物の形式（`results.json`・`oof.csv`・`test_pred.csv`）を変えるときは、読む側も同時に直す。** `tools/collect_results.py`、`tools/hill_climb.py`、`tools/submit.py`、`.claude/hooks/session_context.py` がこの形式を前提にしている。`SCHEMA_VERSION` を上げる。
- **検査を緩める変更は理由を書く。** `utils/cv.py` の行数・NaN・fold の検査は、実際に起きた事故を止めるためのもの。外すならテストと一緒に、なぜ不要になったかを残す。
