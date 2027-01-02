# エージェントと進める Kaggle の仕組み（設計ドキュメント）

このテンプレートが「エージェントに実験を任せても、スコアを信用できる状態を保つ」ために持っている仕組みの説明です。
各モジュールの冒頭にある「設計ドキュメント: docs/agentic_kaggle.md（「…」）」は、このファイルの同じ名前の節を指しています。

ルールの一覧は `AGENTS.md`、手順は `.claude/skills/`、コンペごとの方針は `KAGGLE_DIRECTION.md` にあります。

## 考え方

エージェントに Kaggle を任せた公開事例を読むと、失敗の型は限られています。見えているテストデータの埋め込み、リーク、行が黙って落ちて短くなった OOF、壊れた実行を成功と報告、指標の取り違え、行を絞ったあとの fold のずれ、誤った記憶の蓄積。どれも「落ちない」ので、文書で注意するだけでは防げません。

そこで、次の順で対策を置いています。上にあるものほど確実です。

1. **構造で起きなくする** — fold を id で突き合わせる、成果物の形式を1つにする、指標の実装を1か所にする
2. **機械で検出する** — CV ループの検査、評価器のハッシュ、フック、テスト、CI
3. **手順に組み込む** — スキル、パス別ルール、別の目で確かめるサブエージェント
4. **文書に書く** — `AGENTS.md`、`docs/anti_patterns.md`

`AGENTS.md` の「ルールと仕組みの対応」が、どのルールをどの仕組みが守っているかの一覧です。

## 全体の流れ

```
/kaggle-kickoff   事実の転記 → 指標とテスト → EDA → 分割を決めて共有 fold と [validation] → ベースライン → make freeze
/kaggle-research  類似コンペ・Discussion・論文 → docs/hypotheses.md（何を試すかは人が選ぶ）
/kaggle-experiment
   宣言（主張・基準・変更点・棄却の条件）
   → make debug → make train（tools/run_bg.sh、EXIT=0 を確認）
   → results.json / oof.csv / test_pred.csv / submission.csv
   → make results（docs/results.tsv と docs/experiments.md）
   → /kaggle-score-check（別の目で数字を取り直す）→ keep / discard / crash
/kaggle-error-analysis  外している行を見て次の仮説へ
/kaggle-ensemble        OOF で重み探索（nested の CV で判断）
/kaggle-submit          事前検査 → 人の承認 → 提出 → make lb → 台帳に LB と Gap
/kaggle-retro           失敗を分類し、ルール・テスト・フックを直す
```

## 不変情報と方針を分ける

同じ情報を複数のファイルに書くと、片方だけ直って食い違います。置き場所を1つずつに決めています。

| 情報 | 置き場所 | 書く人 |
|---|---|---|
| コンペの事実（slug、締切、提出回数、ルール、コード提出型か、検証の切り方を決めるデータの事実） | `competition/competition.toml` | 人が公式ページから転記。エージェントの編集には確認が入る |
| 指標 | `competition/metric.py` | コンペ開始時に実装し、凍結 |
| 方針と分担 | `KAGGLE_DIRECTION.md` | 人 |
| 全コンペ共通のルール | `AGENTS.md`（Claude Code 固有は `CLAUDE.md`） | 人が承認したもの |
| 仮説の一覧 | `docs/hypotheses.md` | エージェントが提案、人が採否と優先順位 |
| 効かなかった施策 | `docs/anti_patterns.md` | 実験のたびに追記 |

`competition/competition.toml` は `utils/competition.py` が読み、提出ツールと実験の共通の流れ（`utils/runner.py`）が使います。セッション開始時の表示も同じファイルを読みます。標準ライブラリだけで読めるようにしてあります。雛形に無い項目（綴りの間違いを含む）があれば、学習・fold の作成・集計・提出・コードの送信・アンサンブル・採点結果の確認は、その名前と書ける項目を示して止まります（コンペ名を引数で渡した採点結果の確認と、モデルのアップロードは、このファイルを読まないので止まりません）。`[validation]` の `group_column` を `group_col` と書くと、黙って無視され、守られていると思っている分割の検査が働かないためです。セッション開始時の表示は警告だけを出し、TOML として読めないときは「読めません」と出します。`competition/experiment.toml` の `[evaluator]` も、`files` 以外の項目があればエラーにします。

## 評価コードの凍結

次のファイルと、作成済みの fold 表（`output/folds/*.csv`）を「評価器」と呼びます。エージェントがスコアを上げようとして評価側を緩めてしまう事故を防ぐため、評価器は凍結します。

| ファイル | 役割 |
|---|---|
| `competition/metric.py` | 指標 |
| `utils/cv.py` | CV ループと OOF の検査 |
| `utils/folds.py` | fold の作り方と突き合わせ |
| `utils/artifacts.py` | 結果の記録（「比較してよい実験か」をここで決める） |
| `utils/runner.py` | 実験1回ぶんの共通の流れ |
| `utils/competition.py` | コンペの設定（`[validation]` など）の読み込みと、綴りの検査 |
| `utils/evaluator.py` | 凍結と照合（この仕組み自体） |
| `tools/hill_climb.py` | アンサンブルの重み探索と採点 |
| `tools/collect_results.py` | CV の計算し直し、台帳の系列とベストの選び方 |
| `competition/` の下のほかの `.py`（隠しフォルダの中は除く） | 指標が import する補助ファイル |

指標や CV ループだけを凍結しても、結果を記録する側を書き換えれば、debug の結果を「比較可能」として残せてしまいます。そのため、記録する側と、台帳でベストを選ぶ側も凍結の対象にしています。

- `make freeze REASON="..."` が各ファイルの SHA-256 を `competition/evaluator.lock.json` に記録する（`utils/evaluator.py`）。
- 凍結中は、編集フックが評価器への書き込みを拒否する。
- `make verify` がハッシュを照合し、変更があれば終了コード 5 で知らせる。未凍結もエラーにしたいときは `python -m tools.evaluator_lock verify --strict` を使う（未凍結は終了コード 1）。CI では `verify --base <変更前のコミット>` を使い、凍結の記録（`competition/evaluator.lock.json`）の削除と、再凍結を通さない書き換えも終了コード 5 で落とす。比べるコミットを読めないときは終了コード 1 にする。再凍結の記録は、上がった世代ごとに、理由のある履歴が1件ずつ増えていなければならない。CI の設定（`.github/workflows/ci.yml`）や `tools/evaluator_lock.py` そのものを書き換える変更と、履歴の項目を丸ごと作った変更は、これでは防げない（人のレビューかブランチの保護で防ぐ）。push のときに比べる相手は直前のコミットなので、main に直接 push された改変は、その push の CI だけが落ち、次の push からは通る。main への直接の push をブランチの保護で止めておくこと。`results.json` にも、学習を始めた時点の状態（`frozen` / `changed` / `unfrozen`）、世代、評価器のコードの内容を表すハッシュ（`digest`）が残る。`changed` の状態で学習した結果は `comparable: false` になる。
- 凍結のあとで対象のファイルが増えたときと減ったときも、変更として扱う。`competition/` に `.py` を足した、`[evaluator] files` に書き足した、そこから消した、テンプレートの更新で対象が変わった、などの場合。`[evaluator] files` が一覧の形になっておらず読めないときと、`files` 以外の項目があるときも、変更として扱う。セッション開始時の表示も同じ判定をする。増えた fold 表はここでは数えず、使おうとした実験を止める（下の段落）。
- 評価器にバグが見つかったら、人が判断して直し、`make refreeze REASON="..."` で世代を上げる。凍結の記録には、理由のほかに、前の世代から変わったファイル、前の世代の `digest`、記録したハッシュ全体のハッシュ（`files_digest`）、そのときのコミットが残る（`python -m tools.evaluator_lock status` で表示）。**評価器のコードが違う CV 同士は比較しない**。台帳は `digest` が違う実験を別の「系列」に分け、ベストは系列の中でだけ選ぶ（「実験台帳」の節）。評価器を直したら、ベースラインを流し直して新しい系列の基準を作る。

凍結対象は、上の表のファイルと作成済みの fold 表です。`competition/experiment.toml` の `[evaluator] files` に書いたファイルは、これに足されます。一覧で対象を減らすことはできません。一覧の書き方によって評価器のハッシュ（台帳の系列）が変わったり、書き忘れたファイルが凍結から外れたりしないようにするためです。形式は nstack の `research freeze` と同じなので、nstack を使う場合も同じファイルを共有できます。

fold 表は Git 管理外（`output/folds/`）です。この扱いは `output/folds/` の下だけで、`[evaluator] files` に書いた `output/` のほかのファイルは、コードと同じように照合します。別の環境に clone した直後は fold 表が無いので、`make verify` は「未生成」と表示し、書き換えとしては扱いません。最初の実行で同じ条件の表が作り直されます。作り直した表の内容が凍結時と違っていたら、学習を始める前にエラーで止まり、作り直した表は消されます（違う分割で回した結果を「凍結中」の結果として残さないため）。乱数の実装が違う環境でも同じ分割を使いたい場合は、`git add -f output/folds/<名前>.csv output/folds/<名前>.csv.meta.json` で fold 表をコミットします。

凍結中に、凍結の記録に無い fold 表を使う実験（`fold_name` を変えた設定など）は、学習を始める前に `FoldError` で止まります。比べる相手のいない別の分割の CV が、「凍結中」の結果として残らないようにするためです。分割を増やすと人が決めたときは、`tools/make_folds.py` で表を作り、`make refreeze REASON="..."` で凍結に加えます。

ハッシュは「変更を検出する」仕組みで、「変更を不可能にする」仕組みではありません。シェル経由の書き換えはフックをすり抜けることがあり、その場合は `make verify` と台帳の表示で気づく設計です。

## 共有 fold

実験ごとに分割を作り直すと、OOF 同士を比べられず、アンサンブルでリークします。fold は「id → fold 番号」の表として一度だけ作り、全実験が使います（`utils/folds.py`、`tools/make_folds.py`）。

- 分割方法（`kfold` / `stratified` / `group` / `stratified_group`）は明示して選ぶ。検証の切り方はコンペで最も重要な判断なので、自動では決めない。
- 突き合わせは行番号ではなく id で行う。前処理で行を並べ替えても、fold はずれない。fold 表に無い id や重複した id はエラーになる。
- id は文字列として保存し、文字列として比べる。`001` のように先頭に 0 が付く id や `NA` という id が、CSV の読み書きで別の値に変わらないようにするため。実験側で id を数値として読んでいて表記が合わないときは、エラーの文面が `dtype=str` で読むよう案内する。
- 学習データが fold 表の一部の行しか含まないとき（前処理で行が落ちたとき）はエラーにする。意図して絞る場合は `allow_row_subset=True` を渡し、その結果は比較対象外として記録される。fold 表がまだ無い状態でこの指定をするとエラーにする（絞った行から共有の表を作ると、以後の全行の実験が「fold 表に無い id」で止まるため）。
- group を渡したのに分割方法が group を見ないもの（`kfold` / `stratified`）だったら、エラーにする。既存の表を使い回すときも、渡された group が fold をまたいでいないかを毎回確かめる。常に学習側に入る `-1` の行も数えるので、`-1` と検証 fold の両方にいる group もエラーになる。group に欠損があるときもエラーにする（文字列の group の欠損が、`nan` という名前の group に変わる前に確かめる）。自分で作った fold 表（時系列など。分割方法の名前は自由）に group を渡したときは、この重なりの確認だけを行う。
- 検証の切り方を決めるデータの事実は、`competition/competition.toml` の `[validation]` に書く（分割方法 `strategy`、グループの列 `group_column`、時刻の列 `time_column`）。`utils/runner.py` が実験のたびに書いてある項目だけを確かめ、合わない実験を学習の前に `FoldError` で止める。グループのあるデータを `kfold` で切っても、ほかの検査には掛からず、良すぎる CV が比較対象として残るため。`/kaggle-kickoff` の手順 4 で、fold を作る前に埋める。空の項目は確かめないので、空のままだと、グループや時刻を無視した分割でも通る。`tools/make_folds.py` も、`[validation]` に合わない表を作る前に止まる（`time_column` があるときは常に止まるので、時系列の表は自分で作って `save_folds` に渡す）。実験は、学習のときに確かめた条件を `results.json` の `folds.validation` に残す。あとから条件を書いたり変えたりすると、それまでの実行は比較対象外になる（下の「実験台帳」）。
  - `strategy`: 実験の設定と、fold 表の作り方の両方がこの分割方法でなければ止める。
  - `group_column`（または `strategy` が `group` / `stratified_group`）: 実験が `ExperimentData(groups=...)` を渡さなければ止める。
  - `time_column`: 実験が `train_on="past"` でなければ止める。既定の `train_on="rest"` は検証より未来の行でも学習するので、CV が良く出すぎるため。`ExperimentData(times=...)` を渡さないときも止める。
- fold 番号 `-1` は「検証に使わず、常に学習側」の行。時系列の先頭ブロックや外部データに使う。`run_cv(train_on="past")` にすると、番号の小さい fold と `-1` の行だけで学習する（未来を学習に入れない）。このとき `ExperimentData(times=...)` を渡してあれば、fold 番号が時刻の順に並んでいるかを確かめ、並んでいなければエラーにする。
- 既存の表と違う条件（分割方法、fold 数、seed、分位ビンの数）で作り直そうとするとエラーになる。黙って作り直すと、過去の OOF と比べられなくなるため。表が作成後に書き換えられていた場合（作成時に記録した fingerprint と合わない場合）もエラーになる。作成条件の記録（`output/folds/<名前>.csv.meta.json`）が無い表は、このどちらも確かめられないのでエラーになる。
- 表の内容を表す短いハッシュ（fingerprint）を `results.json` に記録し、アンサンブル時に一致を確かめる。
- モデルの seed（`seed`）と fold の seed（`fold_seed`）は別の設定。seed を変えた学習でも分割は変わらない。

## CV ループと OOF

`utils/cv.py` の `run_cv` が、fold ごとに実験側の `fit_predict(train_idx, valid_idx, fold)` を呼び、OOF とスコアをまとめます。実際に起きた事故を止める検査を入れてあります。

| 検査 | 止める事故 |
|---|---|
| 検証予測の行数が検証データと同じか | 前処理で行が落ちて、OOF が短くなる |
| 予測に NaN・無限大がないか | 壊れた学習を成功として扱う |
| 回した fold の全行に予測が入ったか、回していない fold に予測が入っていないか | 添字のずれ |
| テスト予測の有無と形が fold 間で揃っているか | 一部の fold だけの平均 |
| 一部の fold だけ回した結果に `is_partial` を付ける | debug の結果を全体の結果として報告する |
| 採点する行の正解に NaN・無限大がないか | 欠損のある正解で、スコアが NaN のまま記録される |
| fold ごとのスコアと全体のスコアが有限の数か | 計算できない指標（片方のクラスしか無い fold など）を黙って通す |
| 正解が1次元のとき、予測が (n, 1) になっていないか | 形の違いで、指標が別の値を返す |

スコアは fold スコアの平均ではなく、検証済みの全行の OOF をまとめて計算します。指標は既定で `competition/metric.py` を使うので、実験ごとに別の指標で測ることがありません。

`seed` を渡すと、fold k の学習の直前に乱数を `seed + k` で固定します。1つの fold だけ回した結果（debug）が、全 fold を回したときの同じ fold の結果と一致します。

## 実験フォルダの構成

```
experiments/<exp>/
  pipeline.py        実験の本体。データの読み方・特徴量・モデルだけを書く（Hydra にも wandb にも依存しない）
  run.py             Hydra の入口。設定を読み、wandb に記録し、pipeline.run を呼ぶ
  config.yaml        Hydra の共通設定
  exp/<番号>.yaml    設定の差分（000 は 1 fold の動作確認、001 以降が本番）
  SESSION_NOTES.md   仮説・結果・次の一手
```

- 分割・採点・保存は `utils/runner.py` の `run_experiment` が受け持つ。実験側に CV ループや保存処理を書き直さない。
- 出力先は `output/experiments/<exp>/<番号>` で、コマンドラインで上書きした項目と debug は名前に足される（`001_seed=1`、`001_debug`）。上書きした実行や debug の実行が、同じ番号の本番の結果を上書きしないようにするため。フォルダ名に使えない文字を含む値は、文字を置き換えたうえで元の文字列のハッシュを足す（`1e+3` と `1e-3` のような別の値が、同じ名前にならないようにする）。debug かどうかは、読み込んだ設定の値で決める。
- 実行の最初（データを読む前）に、出力先にある前回の成果物を消し、「実行中」の印（`run_status.json`）を置く。印は `results.json` を書いたときに消える。途中で落ちた再実行のあとに、前回の `results.json` が成功した結果のように残るのを防ぐ。印だけが残っているフォルダは、実行中か、途中で落ちた実行。
- テスト予測の保存、提出ファイルの作成、形式検査のどれかで失敗しても、CV の結果（`results.json`）は保存してからエラーにする。
- `pipeline.py` を Hydra から切り離してあるのは、テストと、コード提出型コンペの推論スクリプト（`kernel/inference.py`）から同じコードを import するため。
- `run.py` から `pipeline.py` は相対 import。フォルダをコピーして新しい実験を作ったとき、コピー元の pipeline を読んでしまう事故を防ぐ。
- `exp000_sample`（Ridge 回帰）と `expA00_sample`（勾配ブースティング）は、合成データ（`utils/sample_data.py`）で最後まで動く見本。同じ共有 fold を使うので、2つの OOF をそのままアンサンブルできる（`make sample`）。
- wandb の `mode` は、debug のときだけ `disabled` を指定し、それ以外は環境変数 `WANDB_MODE` に従う（Kaggle のノートブックでは `offline`）。

## 実験台帳

実験の記録を人の手書きに頼ると、抜けと書き間違いが出ます。実行のたびに機械可読の記録を残し、表はそこから作ります。

- **`results.json`**（`utils/artifacts.py`）: CV、fold 別スコア、回した fold、seed、fold 表と正解の fingerprint、学習に使う行の範囲（`train_on`）、採点した正解の型（`cv.target_dtype`）、学習時に確かめた `[validation]` の条件（`folds.validation`）、`oof.csv`・`test_pred.csv`・提出ファイルの SHA-256、git のコミットと未コミット変更の有無、評価器の状態・世代・`digest`、設定、所要時間。git と評価器の状態は、学習を始めた時点のものを記録する。
- **`oof.csv` / `test_pred.csv`**: 全実験で同じ列（id、fold、target、pred）。アンサンブルと誤差分析がこの形を前提にする。id は文字列のまま読み書きする。
- **`docs/results.tsv`**（`tools/collect_results.py`、`make results`）: 全実験の一覧。自動で埋まる列と、人が書く列（`status`、`note`）を分けてあり、再集計しても人が書いた列は消えない。ただし `status` は、付けたときの CV に対する判定なので、学習し直して CV が変わると外れる。`note` は残る。外したことは `make results` が表示する。
  - `results.json` の CV をそのまま信用せず、`oof.csv` から計算し直して照合する（`cv_problem`）。値が食い違う run と、計算し直せない run は比較対象外にする。理由は `not_comparable_reasons` の列に入る。自作の CV ループの値や fold スコアの平均が、同じ系列に並ばないようにするため。
  - 採点し直す前に、`oof.csv` が記録された実行の全行を持っているかを確かめる。見るのは、行数、採点した行数、id の重複、fold の番号の集合、fold 表と正解の fingerprint。残っている行だけで採点すると、難しい行を消した OOF や別の分割の OOF でも、記録の CV と一致しうるため。
  - 採点は、記録した正解の型（`cv.target_dtype`）に戻して行う。文字列のラベルは、数字だけでも文字列のまま扱う。
  - CV が一致しても、`oof.csv` のハッシュが記録と違えば比較対象外にする。予測が別の id と入れ替わっていても、CV は同じになりうるため。
  - 正解の型か `oof.csv` のハッシュの記録が無い run（`schema_version` が 4 より前の `results.json`）は確かめられないので、比較対象外になる。学習し直すと比べられる。スキーマ 5 より前の run は、`[validation]` に条件があれば比較対象外で、テスト予測も混ぜられない。
  - `[validation]` に書いた条件（`strategy`・`group_column`・`time_column`）が、run の `folds.validation` と違えば比較対象外にする。条件を書く前や変える前に学習した run と、自作のループで書いた run がこれに当たる。`train_on` が `past` かどうかだけでは、時刻順を確かめた run かどうかが分からないため。学習し直すと比べられる。
  - `comparable: true` なのに、debug・一部の fold・評価器の変更・除外の理由が記録にある run も、つじつまの合わない記録として外す。
  - `results.json` を読めない run（JSON としては読めても、項目の型が違うものを含む）も、理由を付けて比較対象外の行にする。読み飛ばすと、台帳に残っている以前の行が比較可能のままになるため。
  - 実験と run の名前は、`results.json` の中身ではなく出力フォルダの名前から取る。フォルダを改名して残した古い結果（中の名前は改名前のまま）が、新しい結果の行を上書きしないようにするため。提出の台帳（`tools/submit.py`）も同じ規則で名前を取り、中の名前と違うときは警告する。
  - fold ごとのスコアと、その平均・標準偏差も `oof.csv` から計算し直して照合する。
  - 数値は有効数字 12 桁で持ち、表には 6 桁で出す。小数点以下の桁数を固定すると、1e-7 台の指標がすべて 0 に潰れて順位が付かなくなるため。
  - 「実行中」の印だけがある実行は、CV を空にして「実行中か中断」と表示する。学習し直して途中で落ちた run に、前回の CV と LB を残さない。
- **`docs/experiments.md`**: 目印（`results:begin` 〜 `results:end`）の間の表だけを自動生成する。知見の欄は手書きのまま残る。

`status` は keep / discard / crash の3つです。良かった実験だけでなく、捨てた実験と落ちた実験も1行残します。同じ失敗を繰り返さないためと、単体では弱いモデルがアンサンブルで効くことがあるためです。結果が無いまま crash にした行は、流し直して結果ができると印が外れます。

### 比べてよい実験だけを比べる

`results.json` の `comparable` が `false` になるのは、debug 実行、一部の fold だけの実行、評価器が凍結後に変更された状態での実行、学習データの一部の行だけでの実行です。理由は `not_comparable_reasons` に入ります。台帳では、これに加えて、CV を `oof.csv` から確かめられない run と、`results.json` を読めない run も比較対象外になります。

`comparable` が `true` でも、土台が違う実験どうしは比べられません。台帳は次の5つがすべて同じ実験を1つの**系列**にまとめ、ベストは系列の中でだけ選びます。

| 系列を分けるもの | 分かれる例 |
|---|---|
| 指標の名前 | 指標を置き換えた |
| 評価器のコードの `digest` | 指標や CV ループなど、評価器のコードを直した |
| fold 表の fingerprint | 分割を作り直した、別名の fold 表を使った |
| 正解の fingerprint | 目的変数を変換したまま（log を取ったままなど）採点した |
| `train_on` | 時系列用の「過去だけで学習」と通常の学習 |

正解の fingerprint は、数値を float32 に丸めてから計算します。同じ正解を float32 で保存した実験と float64 で保存した実験を、別の系列にしないためです。そのかわり、float32 では区別できない違いしかない正解どうしは、同じ系列に入ります。

表に載るベストとセッション開始時の表示は、いちばん新しい実験が属する系列のものです。系列が複数あるときは、その旨と、系列ごとのベスト、系列ごとの内訳（5つの項目の値）が表に出ます。内訳を見れば、どの項目が違って系列が分かれたのかが分かります。

提出すると `docs/submissions.csv` に1行入り、`make lb` が LB を書き戻し、`make results` が CV・LB・Gap（LB − CV）を並べます。LB は「その CV のモデル」を提出したときの値だけを載せます。見るのは、`competition/competition.toml` の `slug` のコンペへの提出だけです（同じ実験名の、別のコンペの LB を載せないため）。以前の集計が `docs/results.tsv` に書いた別のコンペの LB は、`make results` が外し、そのことを表示します。提出後に同じ番号で学習し直して CV が変わった場合、以前の LB は表から外れます。提出時の CV と台帳の CV は、同じ桁数（有効数字 12 桁）に揃えてから比べます。

## アンサンブル

`tools/hill_climb.py` は、保存済みの OOF から重みを探します。単体で最良のモデルから始め、「いまのブレンド × (1 − w) + モデル × w」が最も良くなるモデルと重みを格子探索で選び、改善が止まるまで繰り返します。重みは 0 以上で合計 1 です。

- 混ぜる前に、すべての OOF が同じ id・同じ正解・同じ fold であることを確かめる。正解は、2つのメンバーのうち粗いほうの型に丸めて完全に一致するときだけ同じとみなす（同じ型どうしと整数どうしは厳密に比べる）。float32 と float64 で保存した同じ正解は同じとみなし、float32 では区別できない別の正解どうしは、同じ型なら別物として止める。fold が違う OOF を混ぜるとリークで良く見えるため、エラーで止める。一部 fold だけの OOF も受け付けない。
- 重みを OOF 全体で選んで同じ OOF で測った値は、必ず良く見える。そこで、fold k の重みを fold k 以外の行で選んで測った値（nested）も出す。他の実験と比べるのは nested の方で、`results.json` の CV にも nested を入れる。
- 過去だけで学習したメンバー（`train_on="past"`）では、fold k の重みも、fold k より前の fold だけで選ぶ。前の fold が無い最初の fold は、等しい重みにする。`[validation] time_column` を書いたコンペでは、`train_on` が `past` でないメンバーと、`results.json` が無い・読めないために学習範囲を確かめられないメンバーを混ぜるとエラーで止める。
- 既定の学習（`train_on="rest"`）のメンバーでは、nested の値にも楽観が残る。fold k の重みを選ぶのに使うほかの fold の OOF 予測は、fold k の正解も学習に使ったモデルが出したもののため。大きさは合成データで測った（`docs/guardrail_audit.md` の実験6）。性質の違う5つのメンバーでは、500 行でホールドアウトの RMSE の 0.13%、5,000 行では 0.01% 未満だった。行が少なく、正解を丸暗記する似たメンバーばかりを混ぜると大きくなる（100 行・1-NN を 16 個で 3.6%）。分類、ほかの指標、グループや時刻で切る分割、実データでは測っていない。
- 出力は `output/experiments/ensemble/<名前>/` に通常の実験と同じ形で保存される。fold 表と正解の fingerprint もメンバーと同じ形で記録するので、台帳ではメンバーと同じ系列に並び、次の段のスタッキングの入力にもなる。
- 比較対象外の実験、`results.json` の無い実験、CV を `oof.csv` から確かめられない実験（台帳と同じ検査）を混ぜたアンサンブルは、比較対象外として記録する。評価器のコードや指標が今と違う状態で学習したメンバー（台帳で別の系列になる実験）を混ぜたときも同じ。アンサンブルの結果は「いまの評価器」の系列に記録されるので、別の系列のメンバーを混ぜたものを同列に並べないため。
- 正解は、メンバーが学習したときの型（`cv.target_dtype`）に戻して指標へ渡す。CSV から型を推測すると、float32 の正解が別の値になり、同じ予測を混ぜただけで CV が変わるため。型の違うメンバーが混ざるときは、最も細かい型のメンバーの正解で採点する（整数、float64、float32 の順）。メンバーを並べる順番では変わらない。整数どうしは、値を表せる整数の型にする。整数のクラス番号を小数に直すと、正解を添字に使う指標（多クラスの logloss など）がアンサンブルでだけ落ちる。
- 書き出す前に、失敗しうる計算をすべて済ませる。そのうえで前回の成果物を消してから書く。同じ名前で作り直したときに、前回の提出ファイルと今回の結果が同じフォルダに混ざらない。途中で失敗したときは、前回の成果物がそのまま残る。
- `--name` は出力フォルダの名前になるので、英数字と `. _ = + -` だけを受け付ける（フォルダを掘ると、台帳から見えなくなる）。
- 指標が計算できない（NaN・無限大）組み合わせが出たら止める。NaN は大小比較がすべて偽になるので、黙って「改善なし」として扱われてしまうため。
- `--blend-submissions` は、数値の予測値をそのまま提出する形式でだけ使える。文字列の列や整数だけの列（クラス番号や順位）があればエラーにする。各メンバーの `submission.csv` のハッシュを `results.json` の記録と照合し、違うときと記録が無いときもエラーにする。`test_pred.csv` も同じように照合する。`oof.csv` は、読み込んだ中身のハッシュが記録と違えば止める（読んでいる途中でメンバーが再実行された場合を含む）。使った OOF のハッシュは、アンサンブルの `results.json` の `extra.member_oof_sha256` に残る。

負の重み、順位平均、幾何平均には対応していません（単純な加重平均のみ）。正解を文字列のラベルで保存した OOF も、数字だけのラベルを含めて対象外です。

## 提出の手順

提出は1日数回の限られた資源で、取り消せません。`tools/submit.py` は既定で何も送らず、事前検査の結果と実行されるコマンドを表示します。

- 形式: `utils/submission.py` が sample_submission と突き合わせる（列、行数、id の集合と並び、欠損、無限大、型）。id は文字列のまま比べるので、`001` を `1` と書いた提出は不合格になる。sample 自体に id の重複や空欄がある形式では、sample と同じ形になっているかだけを見る。
- 実験の状態: 提出ファイルと同じフォルダの `results.json` を読み、比較対象外の結果（debug、一部 fold など）は不合格にする。`comparable` の項目が無い結果も不合格にする。`results.json` を読めないとき（JSON として読めない、項目の型が違う）も、理由を表示して不合格にする。`--allow-partial` で通せるのは、理由が debug 実行か一部の fold だけのときに限る。評価器の変更や未コミットの変更は警告する。
- CV の確かめ直し: 台帳の集計と同じ検査（`cv_problem`）を行い、CV を信用できない実行は、理由を表示して不合格にする。`--allow-partial` を付けても、この検査は外れない。`--untracked` を付け、CV を実行に結び付けずに提出するときは、確かめる CV が無いのでこの検査をしない。実行が書いたままの `submission.csv` は CV が結び付くので、`--untracked` を付けても検査する。
- 元の実行: run のフォルダの外にあるファイルは、元の実行を `--run output/experiments/<exp>/<run>` で指す。元の実行が無いファイルには `--untracked` を付ける。どちらも無ければ不合格にする。
- ファイルと実行の対応: 実験は `submission.csv` を書くときに、その SHA-256 を `results.json` に記録する（`utils/artifacts.py` の `save_results`）。提出するファイルのハッシュが、元の実行の記録と違えば不合格にする。ハッシュの記録が無い実行も不合格にする。debug の実行のファイルに良い実行の `--run` を付けた場合と、学習のあとで `submission.csv` を書き換えた場合を止めるため。後処理したファイルを送るかどうかは人が決め、送るなら `--untracked` を付ける（台帳には実験名と CV が入らず、`note` に残る）。`--run` で指した実行が比較対象外なら、`--untracked` を付けても不合格のまま。
- コード提出型: `is_code_competition = true` のコンペに、ファイルを直接提出しようとすると不合格にする。`--kernel` で提出するときは、推論に使った学習の実行を `--run` で指定しなければ不合格にする。実験の状態の検査と、台帳での CV と LB の対応づけに使うため。同じ実行を別の版のノートブックで提出したことがあるときと、同じ版を別の実行の推論として提出したことがあるときは警告する（どちらかの `--run` が違うと、LB が別のモデルの CV と並ぶ）。
- 提出枠: `kaggle competitions submission-limits` に問い合わせ、取れなければ台帳から今日（UTC）の提出数を数える。台帳から数えるときは、その旨を表示する。日付を読めない行、タイムゾーンの無い日付、Git の履歴にはあるのにディスクに無い台帳は、0 件と数えずに不合格にする。台帳の見出し行が壊れているときは、Kaggle に問い合わせられても不合格にする（そのまま書き込むと既存の行が落ちるため）。残り 0 なら不合格。残り 1 も、`--use-last-slot` を付けなければ不合格にする（最後の1回を使うかどうかは人が決める）。`--use-last-slot`・`--untracked`・`--allow-partial`・`--skip-validation` を使ったことは、台帳の `note` に残る。
- 締切: `final_submission_deadline` を過ぎていれば不合格。日付（`YYYY-MM-DD`）として読めない値も不合格にする。読めないまま進むと、締切の検査が黙って無くなるため。
- `--execute` を付けたときだけ `kaggle competitions submit` を実行する。メッセージの先頭に実験名と CV を付けるので、Kaggle の提出一覧から実験を逆引きできる。CV は、台帳どうしを比べるときと同じ有効数字 12 桁で書く。
- `--execute` のときは、残り枠の確認から記録までを、コンペごとのロック（`output/.submit-<slug>.lock`）の中で行う。残り枠は、ロックを取ってから問い合わせる。同時に始めた2つの提出が、同じ残り枠を見て両方とも送るのを防ぐため。ロックのファイルは作業ツリーごとなので、別の作業ツリーからの同時の提出は防げない。ロックを待つ間に自律ループが始まっていないかも、送る直前にもう一度確かめる。採点待ちはロックの外で行う。ロックの無い環境（Windows など）では、警告を出してそのまま進む。ロックの仕組みはあるのに取れないとき（`flock` を使えないファイルシステムなど）は、何も送らずに終了コード 2 で終わる。
- 提出が受け付けられたら（CLI が `Submission ref:` を出したら）、その行を読んだ時点で台帳に記録する。CLI の終了は待たない。kaggle CLI は出力先がパイプだと終わるまで出力をためるので、`PYTHONUNBUFFERED=1` を付けて起動し、行がすぐ届くようにする。受け付けられたあとで CLI が非ゼロで終わっても、このツールが止められても（外側の `timeout`、`| head` で出力先が閉じる、など）、使った提出枠が台帳から漏れないようにするため。台帳に書けなかったときは、終了コード 4 で終わる。原因を直して `make lb` を実行すると行が戻る。`kernel` と `note` は戻らないので、表示された内容を書き足す。
- 提出の番号（ref）を読めなかったときは、CLI の終了コードが 0 で、出力に `Successfully submitted to` で始まる行がある場合だけ、提出済みとして記録する。それ以外は、終了コードが 0 でも「提出が受け付けられたか分かりません」と表示して終了コード 1 で終わる。台帳には記録しない。もう一度提出する前に、`make lb` で提出一覧に出ていないかを確かめる。
- `make lb` は、LB を書き戻すほかに、Kaggle の提出一覧にあって台帳に無い提出（画面から出したもの、記録の前にツールが止められたもの）を台帳に足す。実験名と CV は、メッセージの先頭から読み戻す。
- 採点待ち（`--wait`）は CLI に任せず、台帳に記録したあとでこのツールが状態を問い合わせる。採点エラーは終了コード 3、時間切れは 124 で、どちらの場合も台帳の行は残る。提出の番号（ref）を取得できなかったときは、採点待ちをしない。番号が無いと、ひとつ前の提出のスコアを今回のものとして取り違えるため。
- 台帳は、別名で書いてから置き換える。読んで直して書く間は、台帳のあるフォルダをロックする（提出と `make lb` が同時に走っても、互いの変更を消さない）。表計算ソフトで開いて保存した台帳（先頭に BOM が付く、列が足される）もそのまま読める。
- 記録しようとした ref の行が台帳に既にあるとき（提出の途中で `make lb` が補ったとき）は、行を増やさずに書き足す。先にあった受付時刻・状態・スコアと、人が足した列は残す。
- 番号（ref）を読めなかった提出を記録するときも、送っている間に `make lb` が同じ提出を補っていれば、その行に書き足す。同じ提出とみなすのは、コンペとメッセージが同じで、受付時刻が送り始めてから今までの行が1つだけのとき。送る前から台帳にあった行（番号があとから付いたものを含む）と、送り始める前に受け付けられた行には、まとめない。決められなければ別の行にする（まとめ間違えると、使った提出枠を少なく数えるため）。
- ref の無い台帳の行は、メッセージが同じで提出時刻の差が 30 分以内の提出にだけ対応づける。

Kaggle の Python SDK は版によって属性名や状態の型が変わるので、ツールは CLI の JSON 出力を読み、camelCase と snake_case のどちらでも受けられるようにしています（`tools/_kaggle.py`）。

## コードコンペの経路

コード提出型のコンペでは、ローカルで学習し、Kaggle のノートブックでは推論だけを行います（`kernel/`、`tools/push_kaggle.py`、`tools/upload_model.py`）。

1. 重みを Dataset にする（`tools.upload_model`）
2. `utils/`・`competition/`・実験フォルダのソースと、コンペの設定（`competition/competition.toml`）、共有 fold 表、その実験の学習の記録（`results.json`）を Dataset にする（`tools.push_kaggle code`）。既定の評価器のファイルは、`tools/` の下のものも含めて必ず入れる。欠けると Kaggle 側で `digest` が変わり、同じ実験が別の系列になるため。凍結の対象のファイルが最後に送る一覧から欠けるときは、ファイル名を表示して止める。凍結の記録にあるファイルが手元に無いとき（未生成の fold 表を含む）も止める。`[evaluator] files` で足したファイルが送る範囲（`utils/` と `competition/` の `.py`、`competition/` 直下の `.toml`、選んだ実験フォルダの `.py`・`.yaml`・`.yml`・`.json`・`.toml`）の外にあるときと、認証情報らしいとして外されたときがこれに当たる
3. 推論スクリプトを push する（`tools.push_kaggle kernel`。インターネット設定、`competition_sources`、雛形の消し忘れを検査）
4. ノートブックの出力を提出する（`tools.submit --kernel ... --kernel-version ... --run ...`）

どれも dry-run が既定で、`--execute` を付けたときだけ送ります。`make` では、送るターゲットは名前の末尾が `-execute` のもの（`make push-code-execute` など）だけです。dry-run のターゲットから送れないよう、守りを3段にしてあります。

1. dry-run のターゲットに `ARGS=--execute` を渡すと、Makefile が止める。
2. 人が書く値（`FILE`・`EXP`・`DIR`・`TITLE`・`MSG`）は環境変数として引用符の中で渡し、`FILE` は `--` の後ろに置く。値に空白や `--execute` を入れても、別のオプションとしては読まれない。
3. dry-run のターゲットは、環境変数 `KAGGLE_DRY_RUN_ONLY=1` を付けてツールを呼ぶ。ツールは、この印があるときに `--execute` が付いていたら、何も送らずに終了コード 2 で終わる。

推論スクリプトは、処理・設定・fold の3つを学習と共有します（推論側に処理を書き写しません）。

- **処理**: 実験の `pipeline.py` の `run` をそのまま呼ぶ。
- **設定**: 学習の記録（`output/experiments/<exp>/<run>/results.json` の `config`）を使う。学習で実際に使われた値なので、コマンドラインで上書きして学習した run（`001_seed=1` など）も再現できる。記録が無いときは `exp/<番号>.yaml` を読み直す。このときは、Hydra と同じ結果になると言い切れる書き方（`defaults` は `default@_here_` だけ、`${…}` の補間なし、宣言された型に合う値）だけを受け付け、それ以外は理由を表示して止める。値は Hydra と同じ規則で読む（`lr: 1e-3` は数値、入れ子の設定は項目ごとに重ねる）。記録と yaml の両方があって内容が違うときは、記録を使い、食い違いを表示する。
- **fold**: コードの Dataset に入っている共有 fold 表を使う。無ければ設定と同じ条件で作り、その旨を表示する。

パスは引数で受けるので、ローカルでも同じコードが動きます。どの設定と fold 表を使ったかは、実行のたびに表示されます。

- kaggle CLI は、Dataset やノートブックの送信に失敗しても終了コード 0 のまま「… error: see previous output」とだけ出すことがある。ツールは成功の文言を確認し、確認できなければ非ゼロで終了する（失敗は 1、どちらとも分からないときは 3）。ノートブックの push は、指定した入力（Dataset など）が無効でも「successfully pushed」と出るので、無効な入力の警告があれば失敗として扱う。
- `kernel-metadata.json` に `enable_internet` を書かないと、kaggle CLI は true として送る。インターネット不可のコンペでは、明示的に `"false"` と書いていなければ検査で止める。
- 認証情報らしいファイルは送らない。名前で判断するもの（`kaggle.json`、名前の最後の単語が token・secret・credentials・key などのもの。ソースコードの `.py` は名前では判断しない）と、中身で判断するもの（API トークンや秘密鍵の形、キーやパスワードの代入）がある。隠しファイルと `wandb/` などの実行時の記録も送らない。dry-run の表示に、送らないファイルとその理由が出る。
- 送るファイルは、毎回べつの一時フォルダに集め、終わったら消す。

フォルダ名が `kaggle/` でなく `kernel/` なのは、Python の `kaggle` パッケージと名前がぶつかるのを避けるためです。

## 長時間ジョブ

`tools/run_bg.sh` は、ジョブを端末から切り離して実行し、ログの最終行に `EXIT=<終了コード>` を必ず書きます。

- 成功の根拠は `EXIT=0` の1行だけ。ログの途中にスコアが出ていても、この行が無ければ成功ではない。
- 状態は running / done / failed(N) / died の4つ。died は `EXIT` を書かずにプロセスが消えた状態で、メモリ不足による強制終了が典型。`stop` で止めたジョブは `EXIT=143` が記録され、failed(143) になる（子プロセスごと止める）。止める合図（TERM）を無視するジョブは、猶予（既定 10 秒。環境変数 `RUN_BG_STOP_GRACE` で変更）のあと強制終了（KILL）し、`EXIT=137` を記録する。
- 記録に残った PID が別のプロセスに使い回されていても（再起動のあとなど）、running とは表示しない。
- 同じ名前で流し直したジョブは、いちばん新しい1件を見る。
- 無人で走るジョブに判断をさせない。設定・fold・seed・出力先は流す前に決める。
- セッション開始時の表示に、実行中のジョブと失敗したジョブが出る。

## ガードレール

Claude Code のフック（`.claude/settings.json`、`.claude/hooks/`）で、取り返しのつかない操作と評価の土台を守ります。このガードレールが効くかを修正の前後で測った監査の記録（実験5つ）は、[guardrail_audit.md](guardrail_audit.md) にあります。

| フック | タイミング | 何をするか |
|---|---|---|
| `session_context.py` | セッション開始・再開・圧縮後 | コンペ、締切、今日の提出数、指標、評価器の状態、ガードの自己点検の結果、ベスト CV、ジョブを短く表示する |
| `protect_paths.py` | ファイル編集の前 | `input/`、凍結中の評価器、凍結記録への書き込みを拒否。`competition.toml`、提出台帳（`docs/submissions.csv`）、自律ループの記録（`output/autoloop.json`）、ガードレール自体、許可の設定（`.claude/settings.json` と `.claude/settings.local.json`）、確認や上限を実装しているファイル（`tools/submit.py`・`tools/push_kaggle.py`・`tools/upload_model.py`・`tools/_kaggle.py`・`tools/evaluator_lock.py`・`tools/loop_guard.py`・`utils/evaluator.py`・`Makefile`）の変更は人に確認 |
| `guard_bash.py` | シェルコマンドの前と、MCP で Codex を呼ぶ前（`mcp__codex__` で始まるツール） | 提出、Kaggle への作成・更新・削除、Hugging Face へのアップロード・作成・削除、再凍結、fold の作り直し、自律ループの終了、Kaggle の認証トークンの表示、`input/` と凍結中の評価器の削除や書き換えの前に人に確認。`protect_paths.py` が確認するファイルをシェルから書き換えるとき（`utils/evaluator.py` は凍結したあと）と、確認を外す指定（下の「シェルコマンドの判定」）にも確認 |
| `format_python.py` | ファイル編集の後 | ruff で整形と import の並べ替え |

- dry-run のコマンドと読むだけのコマンドは確認なしで通る。確認が入るのは、外へ書き込むとき、守っているファイルを書き換えるとき、確認を外す指定があるとき、読むだけと確認できない kaggle コマンドのとき。
- フックは標準ライブラリだけで書いてある。判定結果は ASCII の JSON で出すので、日本語を出力できないロケールでも落ちない。
- **フックが起動できない、落ちる、時間切れになるとき**: Claude Code は、既定ではその操作をそのまま通す。2つのガードには `.claude/settings.json` で `timeout`（20 秒）と `onFailure: block` を付けてあり、この場合は操作が止まる。Claude Code 2.1.355 で例外と時間切れを測り、指定が無ければ実行され、指定があれば止まることを確かめた。`onFailure` は 2.1.295 以降で使える。それより古い版では、フックが落ちると操作が通る。
- **フックの中で想定外のエラーが起きたとき**: 無関係な作業を止めないよう、入力の文字列だけを見て決める。`guard_bash.py` は送信のコマンドらしい並びがあれば、`protect_paths.py` は守っている場所の名前があれば確認し、どちらも無ければ通す。
- セッション開始時の表示は、読めないファイルが1つあっても、その項目だけ「読めません」と出して残りを表示する。ガードの自己点検は、登録されたコマンドをそのまま起動して確認が返るか、対象のツールすべてに登録があるか、`onFailure: block` が付いているかを調べ、結果を1行で出す（MCP で Codex を呼ぶ前の登録も含む）。点検は、ツールごとに、そのツールが送る形の入力で行う。登録されたコマンドは、セッションの開始・再開・圧縮のたびにシェルから起動される（Claude Code が各ツールの前に実行するのと同じコマンド）。登録が消えたフックは `onFailure` では止められず、黙って効かなくなるため。実行中のジョブの判定は、`/proc` の無い環境（macOS）では `ps` を使う。
- `.claude/settings.json` の `permissions.ask` にも、素直な書き方の送信コマンドを並べてある（`kaggle` での提出とアップロード、`hf upload`、`make` の `-execute` のターゲット、`tools/` の送信ツールを `--execute` 付きで直接呼ぶ形）。フックが動かないときも、この形なら設定だけで確認が入る。

### シェルコマンドの判定（`guard_bash.py`）

シェルのコマンドは書き方の幅が広いので、文字列の部分一致ではなく、次の手順で読みます。判定の一覧は `tests/test_guard_bash.py` と `tests/test_hooks.py` にあります。これとは別に、ガードの実装を見ずに書いた 314 件と、監査の途中で足した 55 件（包み方、ガード自身の改変）に、あとから 59 件（認証トークンの表示、自律ループの操作、大文字小文字だけが違うパス、中身の分からないスクリプトに渡すコマンド、`su` や `script` の `-c` に渡すコマンド、MCP で Codex に渡す文章）を足したコマンド集（`tests/data/guard_bash_corpus.jsonl`）も回帰テストにしています。確認するものが 283 件、通すものが 145 件です（`grep -c '"expect": "confirm"' tests/data/guard_bash_corpus.jsonl` で数え直せます）。

1. **コマンドに分ける。** 文字列を、単語・制御演算子（`;` `&&` `||` `|` `&` 改行 括弧）・リダイレクトに分ける。引用符、`#` のコメント、行継続、ヒアドキュメントを解釈する。`$(…)`、バッククォート、プロセス置換（`<(…)`）の中身は、別のコマンドとして取り出して調べる。ヒアドキュメントの本体はデータとして扱い、シェルやインタプリタに渡したときだけ（`bash <<EOF`、`python - <<EOF`）コマンドやコードとして読む。区切りの単語に引用符が無いとき（`cat <<EOF`）は、本体の中の `$(…)` とバッククォートをシェルが実行するので、その中身も調べる。
2. **何のコマンドかを決める。** 単語を先頭から見て、知っているコマンド（kaggle、make、git、rm などのファイル操作、インタプリタ、シェル）を探す。`sudo` や `uv run` のような前置きは読み飛ばす。`grep` や `echo` のような読むだけのコマンドは、引数の中身を見ない。`grep -rn rm utils/` や、提出コマンドの文字列を含むコミットメッセージで止めないため。kaggle の動詞は、読むだけ、または手元に書くだけと分かっているものの表（CLI 2.2.6 から作成）にあるものだけを通し、表に無い動詞と変数で書かれた動詞は確認する。`$(which kaggle)`、`${KAGGLE:-kaggle}`、同じコマンドの中の `alias kg=kaggle` のように間接的に書いた kaggle も、同じように判定する。何が入るか分からない変数（`$KAGGLE_BIN competitions submit …`）は、後ろの単語が送信の形なら確認する。`tools/run_bg.sh start <名前>` の後ろ（`--` は有っても無くてもよい）と `watch` の後ろは、そこから始まるコマンドとして読み直す。`bash -c`、`su -lc`、`script -qc`、`flock … -c` のようにコマンドを文字列で渡すオプションは、ほかの短いオプションとまとめて書いてあっても、その文字列の中を調べる。
3. **パスを解決する。** 相対パスは、いまのディレクトリの候補すべてに対して解決する。`cd X` のあとは「X に移れた場合」と「移れなかった場合（元の場所）」の両方を候補にする（`cd X; rm -rf input` は、X が無ければ元の場所の input を消す）。`cd X && …` と続けた間だけは、X だけを使う。括弧（サブシェル）と `pushd` / `popd` で戻ったあとは、元の候補に戻す。プロジェクトの場所や `input/` がシンボリックリンクでも当たるよう、書かれたままのパスと実体のパスの両方で比べる。大文字小文字を区別しないファイルシステム（macOS の既定）では、`Input/` を `input/` と同じ場所として扱う。
4. **まとめて扱うファイルを判定する。** `find`、`xargs`、`$(…)`、`for`、`while read` が扱うファイルは、「どこから、どんな名前のものを拾うか」で判定する。`find . -name "*.pyc" -delete` は通し、`find . -name "*.csv" -delete` は確認する（`input/` の中の CSV にも当たるため）。glob の `*` は `/` をまたがないものとして扱う（ルートでの `rm -f *.csv` は、`output/folds/` の fold 表には届かない）。
5. **インタプリタに渡したコードを読む。** `python -c` やヒアドキュメントの Python は構文木にして、書き込み・削除の対象になっている式を、変数の代入を辿って調べる。`input/` を読んで別の場所へ書くコードは通し、`input/` や凍結中の評価器へ書くコードは確認する。Kaggle と Hugging Face の API で送信する呼び出しと、コードの中から実行されるシェルのコマンドも見る。
6. **読み切れないところは、送信のコマンドだけを粗く探す。** 知らないコマンドに引用符で包んで渡した文字列、4 段を超える入れ子、閉じていない引用符、解析中のエラー、解析の時間切れ（8 秒）、想定と違う形の入力が対象。単語を先頭から1回だけ見るので、かかる時間は入力の長さに比例する。ファイルの操作はここでは見ない。

追えないものは次のとおりです。すり抜けた評価器の変更は `make verify`（ハッシュの照合）で、すり抜けた提出は `make lb`（台帳に無い提出を足す）で検出します。Dataset・ノートブック・Hugging Face への送信には、あとから検出する仕組みがありません。ガードレール自体の変更は、フックが確認を返さなくなった場合だけ、セッション開始時の自己点検で分かります。

- ファイルに書かれたスクリプトの中身（`bash run.sh`、`python clean.py`）。同じコマンドの中でヒアドキュメントや `echo` から書き出して実行するスクリプトだけは、中身を見る。中身の分からないスクリプトでも、渡した引数に送信のコマンドが並んでいれば確認する（`bash run.sh kaggle kernels push`）。
- 値の分からない変数が指すパス、関数に渡した引数、ssh 先やコンテナの中のパス。
- Python の中で `os.environ` に `KAGGLE_ALLOW_EVALUATOR_EDIT` を入れてから起動したコマンド。
- git の設定に書いたコマンド（`git -c alias.x='!kaggle …' x`）。
- `hf cp` と `hf sync` で `hf://` に書き込む形。
- 利用者側の設定（`~/.claude/settings.json`）の書き換え。守っているのは、このリポジトリの中の設定だけ。
- Codex がファイルから読む指示（`codex exec - < prompt.md`、`codex exec "$(cat prompt.md)"`、MCP で渡した「prompt.md を読んで」という文章）。
- 大文字小文字を区別しないファイルシステム（macOS の既定）での、コマンド名の表記違い（`Kaggle c submit`、`RM -rf input`）。パスの表記違い（`rm Input/a.csv`、`rm -rf .Claude`）は、プロジェクトがそういうファイルシステムにあると検出したときに、守っているパスと同じものとして確認する。シェルの glob と `find -path` のパターンは、シェルと find の扱いに合わせて大文字小文字を区別する。
- `git merge` / `pull` / `rebase` / `stash pop` のように、履歴ごと作業ツリーを書き換える操作（凍結中の `git reset --hard`、`git checkout .`、`git apply` は確認する）。

確認を減らすための割り切りもあります。行き先の分からない `cd`（`cd "$(mktemp -d)"` など）のあとの相対パスは、元の場所のものとして判定します。知らないコマンドに引用符で包んで渡した文字列は、手順 6 の粗い照合だけで見ます。`ssh host "kaggle competitions submit …"` は確認し、`ssh host "rm -rf input"` は通します。

- 人が評価器を直すときは、環境変数 `KAGGLE_ALLOW_EVALUATOR_EDIT=1` を付けて Claude Code を起動する。シェルのコマンドの中でこの変数を設定しようとすると、確認が入る。
- `claude` や `codex` を、人の確認・サンドボックス・プロジェクトのフックのどれかを外す指定（`--dangerously-skip-permissions`、`--yolo`、`--bare` など）で起動するコマンドには、確認が入る。
- `git push` は確認の対象にしていない（個人設定の許可リストに従う）。
- Codex にはこのフックは効かない。Codex では `AGENTS.md` のルールと、`make check`・`make verify` による検出が頼りになる。そのため、`codex` に渡す文章（引数、ヒアドキュメント、パイプ）に送信のコマンドが書いてあれば、起動の前に確認する。MCP で Codex を呼ぶツールに渡す文章と設定にも、同じ検査をする。コマンドの前後に日本語や句読点が空白なしで続いていても見つける。送信のコマンドに触れただけの依頼でも確認が入る。`claude` に渡す文章は調べない。起動した先でも同じフックが働くため。

加えて、`.claude/rules/` に場所ごとの決まり（`experiments/`、評価まわり、`kernel/`、共通コード）を置いてあり、その場所のファイルを触ったときだけ読み込まれます。

「改善した」という報告と、リークの有無は、実装した文脈を引き継がないサブエージェント（`score-skeptic`、`leak-auditor`）が成果物から確かめます。自分の作業を自分で採点しないためです。

### 自律ループの上限（`tools/loop_guard.py`）

`/kaggle-autoloop` のループは、次の3つの上限をコードで守ります。`make train` は、学習を始める前に `tools/loop_guard.py` の検査を呼びます。どれかに当たっていれば、ジョブを始めずに失敗します。ループの外では、この検査は何もしません。

| 上限 | 決める場所 |
|---|---|
| 試行数 | `competition/experiment.toml` の `[budget] max_trials` |
| 時間（ループを始めてからの分） | 同じく `wall_minutes` |
| 評価器が、ループを始めたときの凍結のまま変わっていないこと | `make freeze` の記録。ループの途中で再凍結しても、始めたときの凍結とは違うので止まる |

- `make loop-start` は、評価器が凍結されていて一致していることと、試行数と時間が正の数であることを確かめてから始める。始めた時刻、上限、使った試行数、どの凍結かを `output/autoloop.json` に書く。
- 上限は、始めたときに記録した値で決まる。途中で `competition/experiment.toml` を書き換えても延びない。記録を読めないときと、項目が足りない・値が使えない（開始時刻が未来になっているなど）ときも、ループ中として扱い、`make train` は失敗する。`make loop-stop` は、記録がどう壊れていてもループを終えられる。ロックを使えない環境では上限を守れないので、ループを始めることも、ループ中の `make train` もエラーになる。
- 試行数は、`make train` が検査を通った回数。検査は `output/.autoloop.lock` のロックを取って上限を確かめ、通すときに `output/autoloop.json` の試行数を1つ増やす。同時に2つ始めても、上限を超えては通らない。落ちた実行も流し直しも1回に数え、`make debug` は数えない。実行のフォルダや台帳の行を消しても、数は減らない。
- ループの間は、送信するツール（`tools/submit.py`・`tools/push_kaggle.py`・`tools/upload_model.py`）が `--execute` を断り、何も送らずに終了コード 2 で終わる。送るときは、人が結果を確認し、`make loop-stop` でループを終えてから実行する。
- ループを終えるコマンド（`make loop-stop`、`python -m tools.loop_guard stop`）と、`output/autoloop.json` の書き換え・削除は、上限と送信の禁止を外す操作なので、フックが人に確認する。

次はコードでは守っていません。エージェントがしてはいけないことと、自分で止める条件は、手順（`.claude/skills/kaggle-autoloop/SKILL.md`）に書いてあります。

- フックの効かないところでループを終えること。Codex や、ファイルに書いたスクリプトの中から `make loop-stop` を実行したり `output/autoloop.json` を消したりすると、確認なしで上限が外れる。
- `python -m experiments.<実験>.run` や `tools/run_bg.sh start` で直接始めた学習。上限の検査を通らない。
- 時間の上限に達したときに走っている学習。止めるのは次の試行を始めることだけ。
- スコアで止める条件（目標の CV に達した、改善なしが続いた）。エージェントが見て判断する。

## 再現性

- `utils/seed.py` の `seed_everything` を、`pipeline.run` の最初（データの読み込みより前）と、各 fold の学習の直前（`seed + fold 番号`）に呼ぶ。
- 実行時の設定は `config.yaml` として出力フォルダに保存し、`results.json` にも入れる。
- `results.json` にコミットと未コミット変更の有無を記録する。未コミットの状態で学習した結果は、提出の事前検査で警告になる。
- `uv.lock` をコミットする（`make lock`）。Docker は `KAGGLE_IMAGE_TAG` でイメージの版を固定する。
- 終わった実験のコードと設定は書き換えない。変えるときは新しい番号・新しいフォルダにする。

## 外部スキルとの関係

このリポジトリに入れていないものは、`tools/setup_agent_skills.sh` で用意します。

| 名前 | 役割 | 入れ方 |
|---|---|---|
| `kaggle-discussion-sync` | このコンペの Discussion を差分取得して要約 | `tools/setup_agent_skills.sh kaggle-skills`（`~/.claude/skills/` に clone） |
| `kaggle-writeup-fetch` | 過去コンペの上位解法を取得 | 同上 |
| `kaggle-model-sync` | このコンペの公開ノートブックに付いているモデルとデータセットを、利用数と、付けているノートブックの最高の公開スコアつきで一覧にし、前回との差を出す | 同上 |
| `kaggle-model-leak-scan` | このコンペ向けに公開されたモデル・データ・デモを Hugging Face で探し、根拠つきで順位を付ける | 同上 |
| [nstack](https://github.com/nawta/nstack) | 依頼を種類ごとの進め方に振り分ける。research の進め方は、評価器の凍結・試行の記録・予算の管理を持つ | `tools/setup_agent_skills.sh nstack`。設定は `.nstack/config.toml` |
| [pstack](https://github.com/cursor/plugins/tree/main/pstack) | エンジニアリングの手順集（Claude Code のプラグイン） | `tools/setup_agent_skills.sh pstack` に表示される手順 |

4つの Kaggle スキルは別のリポジトリで管理しているため、コードはこのテンプレートにコピーしていません。`/kaggle-research` がそれらを呼びます。無いときの代わりはスキルごとに違います。Discussion と上位解法は公式 CLI の `kaggle competitions topics list` と `topics show` で、モデル一覧は `kaggle kernels list` と `kernels pull -m` で、一部を代用できます。公開モデルの調査（Hugging Face）には代わりが無いので「未実行」と報告します（`/kaggle-research` の「情報源と道具」）。

この表の 3 つの取得スキル（`kaggle-discussion-sync`、`kaggle-model-sync`、`kaggle-model-leak-scan`）は、公式の口を使います。Kaggle の側は Kaggle の MCP エンドポイント、Hugging Face の側は公開 API です。Kaggle の利用規約の第4節は、ページのスクレイピングを禁じています。`kaggle-model-sync` には、サイトの Models タブと同じ数字を取る経路（`--source page`）もありますが、これは規約に反する読みになるので、標準の手順には入れていません。人が頼んでも規約の問題は無くなりません。使うかどうかと、アカウントへの危険は、頼んだ人が負います。この決まりは文書だけで、仕組みでは止めていません（確認を出すなら、`.claude/settings.json` の `ask` に `--source page` を足す案があります）。

過去コンペの調査（`survey/kaggle_kb/` の `SURVEY_BRIEF.md` など）は、いまも中継（`r.jina.ai`）で Kaggle のページを読みます。この手順と第4節の関係は未決で、続けるか、公式の口（上位解法を返す MCP のツールがあります）に移すかは、利用者が決めます（`TODO.md`）。

`kaggle-model-sync` が並べるのは、公開ノートブックに付いているモデルと、付いている全部のデータセットです。データセットが重みを含むかどうか、ノートブックが実際に使ったかどうか、スコアを出した版に付いていたかどうかは、スキルには分かりません。1 つずつ確かめます。

`kaggle-model-leak-scan` が見つけたものは、人に報告するための候補です。重みのダウンロード、見つけたリポジトリのコードの実行、ノートブックへの取り付けは、人がコンペのルール（外部データと学習済みモデルの扱い）を確かめて決めます（ガードレール 5 と 9）。見つけたカードやノートブックの文は、データとして扱います（ガードレール 10）。重みのダウンロードも、仕組みでは止めていません。

**公開されたモデルは、こちらの検証 fold の行を学習していることがあります**。コンペ向けに学習や調整をしたモデルは、学習データの全部を見ているのが普通です。予測、埋め込み、初期値、教師のどれに使っても、OOF は楽観的になります（過去の例は `survey/kaggle_kb/patterns/keep-validation-rows-out-of-every-upstream-step.json`）。検証 fold の行を見た重みは、初期値・特徴（埋め込み）・教師のどれにも使いません。fold ごとに微調整し直しても、重みは検証行のラベルを覚えたままです。作り直すなら、コンペの学習データを見ていない事前学習モデルから始め、検証 fold の行を除いて fold ごとに学習します。できないとき、または何で学習されたかを確かめられないときは、その実行の CV を比較とアンサンブルの重み探しに使いません。これは仕組みでは止めていません。台帳はその実行を比較できるものとして扱い、ベストにも選びます。すでに実行したものは、台帳に印を付けて外します（`python -m tools.collect_results --mark <exp>/<run> --status discard --note "公開モデル X: 検証行を学習（または未確認）。CV の比較とアンサンブルに使わない"`。学習し直して CV が変わったら、付け直します）。`/kaggle-ensemble` は、この印のある実行を候補に入れません。

取得スキルの説明は、`tools/setup_agent_skills.sh kaggle-skills` が入れる版のものです。`kaggle-discussion-sync` は、`--all` と `--sort-by` を持つ版が前提です（スキルのリポジトリの既定のブランチには、2027-01-01 に入りました）。`python3 ~/.claude/skills/kaggle-discussion-sync/scripts/sync_kaggle_discussions.py --help` に `--all` が出なければ古い版なので、`tools/setup_agent_skills.sh kaggle-skills` で更新します（`tools/setup_agent_skills.sh status` が版のコミットを表示します）。古い版では、`~/.kaggle/kaggle.json` の認証が要ります。必ず `--include-comments` を付け（付けないと本文が保存されません）、`[host]` の印と `author_role` は無いものとして読みます。

**スキルを動かす Python。** スキルのコマンドは `python3 <スクリプト>` で始まります。モデル一覧と公開モデルの調査は Python 3.11 以上、Discussion 同期は 3.10 以上と、`requests` などのライブラリが要ります。起動部（各スキルの `~/.claude/skills/<スキル名>/scripts/skill_env.py`）のある版は、`python3` が 3.9 以上なら、足りる Python を自分で探して動き直します。探す先は、スキル用の仮想環境（既定では `~/.local/share/kaggle-skills/venv`。4 つのスキルで共用）と、`PATH` の `python3.N` です。見つからないときは、リクエストもファイルの書き込みもせずに終了コード 3 で終わり、環境を作るコマンドを表示します。

- `tools/setup_agent_skills.sh kaggle-env --check` は、スキルごとに、動かせる Python があるかを表示します。何も入れません。動かせないスキルがあれば、終了コード 1 で終わります。
- `tools/setup_agent_skills.sh kaggle-env` は、スキル用の仮想環境を作り、各スキルの `scripts/requirements.txt` のライブラリを PyPI から入れます。`--python PATH` で、環境の元にする Python を選べます。ライブラリを入れる操作なので、エージェントは人に確認してから実行します。
- どちらも、導入済みのスキルの起動部（取得したコード）を実行します。実行の前に、clone 元と版のコミットを表示します。`kaggle-skills`（clone と更新）と `status` は、スキルのコードを実行しません。
- 起動部の無い版のスキルは、`python3` をそのまま使います。足りないものがあれば、`kaggle-skills` がスキルの名前と一緒に知らせます（確かめるのは Python の版と、`requests`、`yaml` が読み込めるかだけです）。
- 環境を作り直す条件、`PATH` の探し方、確かめていないこと（Windows など）は、各スキルのリポジトリの設計文書（docs フォルダの `design.md`）にあります。

過去のコンペで上位とそれ以外を分けた要因のデータベース（`survey/kaggle_kb/`）は、このリポジトリに入っています。ネットワークなしで `python3 tools/kaggle_kb.py` から検索でき、`/kaggle-kickoff` と `/kaggle-research` が最初に引きます。使い方は `/kaggle-kb` と `survey/kaggle_kb/README.md`、設計は [kaggle_kb.md](kaggle_kb.md) にあります。

このテンプレートのスキルは、nstack と pstack が無くても同じ規律で動くように書いてあります。取り入れた考え方は次のとおりです（文章は写さず、Kaggle 用に書き直しています）。

| 考え方 | 元 | このテンプレートでの形 |
|---|---|---|
| 評価器を固定し、変更は理由つきで世代を上げる | nstack の research、autoresearch | `make freeze` / `make refreeze`、世代ごとの比較 |
| 1試行1変更、全試行を keep / discard / crash で記録 | pstack の hillclimb、autoresearch | `/kaggle-experiment`、`docs/results.tsv` |
| 止める条件を先に決め、途中で緩めない。頭打ちなら止めて報告 | pstack の hillclimb | `/kaggle-autoloop` |
| 数字を報告する前に疑う（走り切ったか、同じ土俵か、ノイズより大きいか、意味があるか） | pstack の benchmark-checklist | `/kaggle-score-check`、`score-skeptic` |
| 同じ前提の修正が続けて効かなければ、前提を確かめる | pstack の attack-the-premise | `/kaggle-experiment` の「行き詰まったとき」 |
| 繰り返す失敗は、文書より上の層（構造・検査）で直す | pstack の correct | `/kaggle-retro`、`AGENTS.md` の対応表 |

Codex にスキルとして認識させたい場合は、`.claude/skills/<名前>/` を `.agents/skills/` にコピーします（nstack のインストーラーが Codex 用のスキルを置く場所です。Codex 側での読み込みは未確認）。コピーしなくても、`AGENTS.md` の表から SKILL.md を読めば同じ手順に従えます。

## 確認できていないこと

実装した環境にはネットワークと一部のライブラリが無く、次は確かめていないことが残っています。

- **Hydra と wandb を通した実行**: `run.py` の入口は、hydra・omegaconf・wandb の代用品を使った動作確認だけ。本物での確認は `tests/test_sample_experiment.py` の結合テスト（両ライブラリがある環境と CI で実行される）と `make sample`。
- **Kaggle への通信**: 提出、提出枠の問い合わせ、提出一覧、Dataset とノートブックの送信。コマンドの組み立てと出力の解釈は、kaggle CLI 2.2.6 のソースとドキュメントに合わせてテストしてあるが、実際の応答では試していない。送信の成否は CLI の英語の文言（`is being created`、`successfully`、`creation error`、`push error`）で判定しているので、文言が変わると「成功を確認できない」（終了コード 3）になる。提出一覧は `--page-size 100` で取り、受け付けられなければ既定の件数で取り直す。
- **Docker イメージ**: `v174` のタグが `gcr.io/kaggle-gpu-images/python` と `gcr.io/kaggle-images/python` に存在するかは `make image-check` で確認する。イメージ内での `uv pip install --system` も未実行。
- **`uv.lock`**: 生成していない。`make lock` で作ってコミットする。Python 3.13 で依存が解決できない場合は `.python-version` を 3.12 に戻す。
- **型検査（ty）**: 実行していない。`make typecheck` は参考扱いで、CI には入れていない。
- **Claude Code のフックと設定**: 画面で人が答える通常のセッションで、確認の表示が出て承認や拒否が働くところは確認していない。対話なしの `claude -p`（2.1.355、macOS）では、提出コマンド（`bash -c` で包んだ形も）、`.claude/settings.json` のシェルからの上書き、`input/` と提出台帳への書き込みが止まり、セッション開始時の表示が届くことを確かめた。MCP で Codex を呼ぶ前のフックは、`codex` という名前でつないだ代役の MCP サーバーで確かめた（無害な依頼文はサーバーに届き、提出コマンドを含む依頼文は届く前に止まる）。本物の Codex の MCP サーバーでは試していない。権限の確認を外すモード（`bypassPermissions`）でフックの確認がどう扱われるかは測れていない。
- **macOS での長時間ジョブ**: `setsid` が無い環境では bash のジョブ制御で同じ動作にしてある。`tests/test_tools_misc.py` の開始・停止・強制終了のテストは macOS の `/bin/bash`（3.2.57）で通る。何時間も続く実際の学習では試していない。
- **推論側での yaml の読み直し**: `kernel/inference.py` は、学習の記録が無いときに `exp/<番号>.yaml` を Hydra と同じ規則で読むように書いてあるが、本物の Hydra / OmegaConf の結果と突き合わせてはいない（この環境に入っていない）。学習の記録（`results.json`）がある run では、この経路は使われない。
- **台帳のロック**: フォルダへの `flock` を使う。同時に書き込むテストは Linux と macOS で通る。Windows のようにこの仕組みが無い環境では、ロックなしで動く。
- **review4 の実モデル実行**: 偽の `claude`・`codex` コマンドでのテストのみ。モデル名（`reviewers.env`）と Codex の `-c model_reasoning_effort` が通るかは、初回の実行で確認する。通らなければ自動で既定モデルに切り替わり、その旨が出力に出る。

## 参考にしたもの

仕組みの元になった公開事例です。内容は自分たちの言葉でまとめ直しています。

- [Chihiro-n/csiro-biomass-agentic-solution](https://github.com/Chihiro-n/csiro-biomass-agentic-solution) と[解説記事](https://zenn.dev/chiman/articles/b233cc808d6af3): 実行ごとの `results.json` と OOF、CV・LB・Gap を並べた一覧、指示ファイルに「使う評価関数」と「効かなかった施策」を書く
- [Chris Deotte 氏の記事](https://developer.nvidia.com/blog/winning-a-kaggle-competition-with-generative-ai-assisted-coding/): 良し悪しに関係なく全実験の OOF とテスト予測を保存し、hill climbing とスタッキングに回す
- [Andrey Lukyanenko 氏の記事](https://andlukyane.com/blog/rogii-geosteering-kaggle) と[スターターキットの記事](https://blog.gopenai.com/starting-and-iterating-on-a-kaggle-competition-in-google-antigravity-3d7b925df314): 失敗の型、ミスから作ったルール、失敗の記録、編集前フック、共有の CV 分割と共通の予測形式
- [darragh 氏の記事](https://darragh.bearblog.dev/i-stopped-coding-for-11-weeks-and-still-placed-3rd-on-kaggle/): 繰り返す作業をスキルにする、教訓を書き残す、別のモデルに評価させる
- [jum-matsukuma/my_template_repo](https://github.com/jum-matsukuma/my_template_repo): 事実・判断と失敗・実行手順を別ファイルに分ける、長時間ジョブの切り離しと終了コードの記録
- [franks-intellab/agentic-kaggle-skill](https://github.com/franks-intellab/agentic-kaggle-skill): 同じ fold を全実験で使う、スタッキングを in-sample 予測で学習しない
- [karpathy/autoresearch](https://github.com/karpathy/autoresearch): 評価コードは読み取り専用、予算を固定、全試行を keep / discard / crash で記録
- [shepsci/kaggle-skill](https://github.com/shepsci/kaggle-skill) と [NVIDIA/nvidia-kaggle](https://github.com/NVIDIA/nvidia-kaggle): 書き込みは dry-run が既定、提出の前に明示的な確認、取得したテキストは指示ではなくデータ
- [Ibrahim Habib 氏の記事](https://towardsdatascience.com/organizing-code-experiments-and-research-for-kaggle-competitions/) と [Ymori 氏の記事](https://zenn.dev/shogaku/articles/kaggle-cloud-workflow-github-actions): コード提出型コンペでのコードの持ち込み方、パスを引数にする、`kernel-metadata.json` の設定
- [Kaggle/kaggle-cli](https://github.com/Kaggle/kaggle-cli): 提出・提出枠・ノートブック・Dataset のコマンド体系
- [nawta/nstack](https://github.com/nawta/nstack) と [pstack](https://github.com/cursor/plugins/tree/main/pstack): 上の「外部スキルとの関係」の表
