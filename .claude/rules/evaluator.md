---
paths:
  - "competition/**"
  - "utils/cv.py"
  - "utils/folds.py"
  - "utils/runner.py"
  - "utils/artifacts.py"
  - "utils/evaluator.py"
  - "utils/competition.py"
  - "tools/hill_climb.py"
  - "tools/collect_results.py"
---

# 評価まわり（指標・CV・fold・成果物）を触るときの決まり

ここは全実験の比較の土台です。変更すると、過去の CV と比較できなくなります。

- **指標の実装は `competition/metric.py` の1か所だけ。** 他の場所に同じ指標を書かない。変えたら `tests/test_metric.py` の期待値を「公式の定義から手計算した値」に更新する（実装を写して期待値を作らない）。
- **評価器は、`competition/` の下の `.py`・`utils/cv.py`・`utils/folds.py`・`utils/artifacts.py`・`utils/runner.py`・`utils/competition.py`・`utils/evaluator.py`・`tools/hill_climb.py`・`tools/collect_results.py` と、fold 表（`output/folds/`）。** 結果を記録する側（「比較してよい実験か」を決めるコード）、アンサンブルの採点、台帳でベストを選ぶコードも含む。
- **凍結後（`competition/evaluator.lock.json` がある状態）は書き換えない。** スコアを上げる目的での変更は禁止。対象のファイルを増やすことも減らすことも変更として扱われ、以後の実験は比較対象外になる（`competition/` に `.py` を足す、`[evaluator] files` に書き足す、そこから消す、など）。評価器のバグを見つけたら、編集せずに根拠（再現手順と影響する実験）を人に報告する。直すのは人の判断で、直したら `make refreeze REASON=...`。
- **評価器のコードが変わった CV 同士は比較しない。** 台帳では別の系列になり、ベストは系列の中でだけ選ばれる。凍結前でも、評価器のファイルを編集したらベースラインを流し直して基準を作り直す。
- **`competition/competition.toml` は公式ページから転記した事実だけを書く。** 推測で埋めない。空欄は「未確認」として扱い、確認できたら出典（ページ名と日付）をコミットメッセージに残す。`[validation]`（分割方法、グループの列、時刻の列）は、書いた項目だけを `utils/runner.py` が実験のたびに照合し、合わない実験を止める。雛形に無い項目（綴りの間違いを含む）があれば、学習・fold の作成・集計・提出・送信は、その名前と書ける項目を示して止まる。
- **成果物の形式（`results.json`・`oof.csv`・`test_pred.csv`）を変えるときは、読む側も同時に直す。** `tools/collect_results.py`、`tools/hill_climb.py`、`tools/submit.py`、`.claude/hooks/session_context.py` がこの形式を前提にしている。`SCHEMA_VERSION` を上げる。CV の確かめ直し（`tools/collect_results.py` の `cv_problem`）は、台帳・提出の事前検査・アンサンブルが共用している。ここで確かめられない実行は、比較にも、CV を結び付けた提出にも使えない。`oof.csv` は学習のあとで書き換えない（記録したハッシュと違うと、確かめられない実行になる）。
- **検査を緩める変更は理由を書く。** `utils/cv.py` の行数・NaN・fold の検査は、実際に起きた事故を止めるためのもの。外すならテストと一緒に、なぜ不要になったかを残す。
