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
/kaggle-kickoff   事実の転記 → 指標とテスト → EDA → 分割を決めて共有 fold → ベースライン → make freeze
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
| コンペの事実（slug、締切、提出回数、ルール、コード提出型か） | `competition/competition.toml` | 人が公式ページから転記。エージェントの編集には確認が入る |
| 指標 | `competition/metric.py` | コンペ開始時に実装し、凍結 |
| 方針と分担 | `KAGGLE_DIRECTION.md` | 人 |
| 全コンペ共通のルール | `AGENTS.md`（Claude Code 固有は `CLAUDE.md`） | 人が承認したもの |
| 仮説の一覧 | `docs/hypotheses.md` | エージェントが提案、人が採否と優先順位 |
| 効かなかった施策 | `docs/anti_patterns.md` | 実験のたびに追記 |

`competition/competition.toml` は `utils/competition.py` が読み、提出ツールとセッション開始時の表示が使います。標準ライブラリだけで読めるようにしてあります。

## 評価コードの凍結

次の5つのファイルと、作成済みの fold 表（`output/folds/*.csv`）を「評価器」と呼びます。エージェントがスコアを上げようとして評価側を緩めてしまう事故を防ぐため、評価器は凍結します。

| ファイル | 役割 |
|---|---|
| `competition/metric.py` | 指標 |
| `utils/cv.py` | CV ループと OOF の検査 |
| `utils/folds.py` | fold の作り方と突き合わせ |
| `utils/artifacts.py` | 結果の記録（「比較してよい実験か」をここで決める） |
| `utils/runner.py` | 実験1回ぶんの共通の流れ |

指標や CV ループだけを凍結しても、結果を記録する側を書き換えれば、debug の結果を「比較可能」として残せてしまいます。そのため、記録する側も凍結の対象にしています。

- `make freeze REASON="..."` が各ファイルの SHA-256 を `competition/evaluator.lock.json` に記録する（`utils/evaluator.py`）。
- 凍結中は、編集フックが評価器への書き込みを拒否する。
- `make verify` がハッシュを照合し、変更があれば終了コード 5 で知らせる。`results.json` にも、学習を始めた時点の状態（`frozen` / `changed` / `unfrozen`）、世代、評価器のコードの内容を表すハッシュ（`digest`）が残る。`changed` の状態で学習した結果は `comparable: false` になる。
- 評価器にバグが見つかったら、人が判断して直し、`make refreeze REASON="..."` で世代を上げる。**評価器のコードが違う CV 同士は比較しない**。台帳は `digest` が違う実験を別の「系列」に分け、ベストは系列の中でだけ選ぶ（「実験台帳」の節）。評価器を直したら、ベースラインを流し直して新しい系列の基準を作る。

凍結対象は、`competition/experiment.toml` に `[evaluator] files` があればその一覧、無ければ上の既定です。どちらの場合も、作成済みの fold 表は必ず対象に入ります（一覧に書き忘れただけで fold 表が凍結から外れるのを防ぐため）。形式は nstack の `research freeze` と同じなので、nstack を使う場合も同じファイルを共有できます。

fold 表は Git 管理外（`output/`）です。別の環境に clone した直後は fold 表が無いので、`make verify` は「未生成」と表示し、書き換えとしては扱いません。最初の実行で同じ条件の表が作り直され、内容が凍結時と違えば変更として検出されます。乱数の実装が違う環境でも同じ分割を使いたい場合は、`git add -f output/folds/<名前>.csv output/folds/<名前>.csv.meta.json` で fold 表をコミットします。

ハッシュは「変更を検出する」仕組みで、「変更を不可能にする」仕組みではありません。シェル経由の書き換えはフックをすり抜けることがあり、その場合は `make verify` と台帳の表示で気づく設計です。

## 共有 fold

実験ごとに分割を作り直すと、OOF 同士を比べられず、アンサンブルでリークします。fold は「id → fold 番号」の表として一度だけ作り、全実験が使います（`utils/folds.py`、`tools/make_folds.py`）。

- 分割方法（`kfold` / `stratified` / `group` / `stratified_group`）は明示して選ぶ。検証の切り方はコンペで最も重要な判断なので、自動では決めない。
- 突き合わせは行番号ではなく id で行う。前処理で行を並べ替えても、fold はずれない。fold 表に無い id や重複した id はエラーになる。
- id は文字列として保存し、文字列として比べる。`001` のように先頭に 0 が付く id や `NA` という id が、CSV の読み書きで別の値に変わらないようにするため。実験側で id を数値として読んでいて表記が合わないときは、エラーの文面が `dtype=str` で読むよう案内する。
- 学習データが fold 表の一部の行しか含まないとき（前処理で行が落ちたとき）はエラーにする。意図して絞る場合は `allow_row_subset=True` を渡し、その結果は比較対象外として記録される。
- group を渡したのに分割方法が group を見ないもの（`kfold` / `stratified`）だったら、エラーにする。既存の表を使い回すときも、渡された group が fold をまたいでいないかを毎回確かめる。
- fold 番号 `-1` は「検証に使わず、常に学習側」の行。時系列の先頭ブロックや外部データに使う。`run_cv(train_on="past")` にすると、番号の小さい fold と `-1` の行だけで学習する（未来を学習に入れない）。
- 既存の表と違う条件（分割方法、fold 数、seed、分位ビンの数）で作り直そうとするとエラーになる。黙って作り直すと、過去の OOF と比べられなくなるため。表が作成後に書き換えられていた場合（作成時に記録した fingerprint と合わない場合）もエラーになる。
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
- 出力先は `output/experiments/<exp>/<番号>` で、コマンドラインで上書きした項目と debug は名前に足される（`001_seed=1`、`001_debug`）。上書きした実行や debug の実行が、同じ番号の本番の結果を上書きしないようにするため。
- 実行の最初に、出力先にある前回の成果物を消す。途中で落ちた再実行のあとに、前回の `results.json` が成功した結果のように残るのを防ぐ。
- 提出ファイルの作成や形式検査で失敗しても、CV の結果（`results.json`）は保存してからエラーにする。
- `pipeline.py` を Hydra から切り離してあるのは、テストと、コード提出型コンペの推論スクリプト（`kernel/inference.py`）から同じコードを import するため。
- `run.py` から `pipeline.py` は相対 import。フォルダをコピーして新しい実験を作ったとき、コピー元の pipeline を読んでしまう事故を防ぐ。
- `exp000_sample`（Ridge 回帰）と `expA00_sample`（勾配ブースティング）は、合成データ（`utils/sample_data.py`）で最後まで動く見本。同じ共有 fold を使うので、2つの OOF をそのままアンサンブルできる（`make sample`）。
- wandb の `mode` は、debug のときだけ `disabled` を指定し、それ以外は環境変数 `WANDB_MODE` に従う（Kaggle のノートブックでは `offline`）。

## 実験台帳

実験の記録を人の手書きに頼ると、抜けと書き間違いが出ます。実行のたびに機械可読の記録を残し、表はそこから作ります。

- **`results.json`**（`utils/artifacts.py`）: CV、fold 別スコア、回した fold、seed、fold 表と正解の fingerprint、学習に使う行の範囲（`train_on`）、git のコミットと未コミット変更の有無、評価器の状態・世代・`digest`、設定、所要時間。git と評価器の状態は、学習を始めた時点のものを記録する。
- **`oof.csv` / `test_pred.csv`**: 全実験で同じ列（id、fold、target、pred）。アンサンブルと誤差分析がこの形を前提にする。id は文字列のまま読み書きする。
- **`docs/results.tsv`**（`tools/collect_results.py`、`make results`）: 全実験の一覧。自動で埋まる列と、人が書く列（`status`、`note`）を分けてあり、再集計しても人が書いた列は消えない。
- **`docs/experiments.md`**: 目印（`results:begin` 〜 `results:end`）の間の表だけを自動生成する。知見の欄は手書きのまま残る。

`status` は keep / discard / crash の3つです。良かった実験だけでなく、捨てた実験と落ちた実験も1行残します。同じ失敗を繰り返さないためと、単体では弱いモデルがアンサンブルで効くことがあるためです。結果が無いまま crash にした行は、流し直して結果ができると印が外れます。

### 比べてよい実験だけを比べる

`results.json` の `comparable` が `false` になるのは、debug 実行、一部の fold だけの実行、評価器が凍結後に変更された状態での実行、学習データの一部の行だけでの実行です。理由は `not_comparable_reasons` に入ります。

`comparable` が `true` でも、土台が違う実験どうしは比べられません。台帳は次の5つがすべて同じ実験を1つの**系列**にまとめ、ベストは系列の中でだけ選びます。

| 系列を分けるもの | 分かれる例 |
|---|---|
| 指標の名前 | 指標を置き換えた |
| 評価器のコードの `digest` | 指標や CV ループを直した、再凍結した |
| fold 表の fingerprint | 分割を作り直した、別名の fold 表を使った |
| 正解の fingerprint | 目的変数を変換したまま（log を取ったままなど）採点した |
| `train_on` | 時系列用の「過去だけで学習」と通常の学習 |

表に載るベストとセッション開始時の表示は、いちばん新しい実験が属する系列のものです。系列が複数あるときは、その旨と系列ごとのベストが表に出ます。

提出すると `docs/submissions.csv` に1行入り、`make lb` が LB を書き戻し、`make results` が CV・LB・Gap（LB − CV）を並べます。LB は「その CV のモデル」を提出したときの値だけを載せます。提出後に同じ番号で学習し直して CV が変わった場合、以前の LB は表から外れます。

## アンサンブル

`tools/hill_climb.py` は、保存済みの OOF から重みを探します。単体で最良のモデルから始め、「いまのブレンド × (1 − w) + モデル × w」が最も良くなるモデルと重みを格子探索で選び、改善が止まるまで繰り返します。重みは 0 以上で合計 1 です。

- 混ぜる前に、すべての OOF が同じ id・同じ正解・同じ fold であることを確かめる。fold が違う OOF を混ぜるとリークで良く見えるため、エラーで止める。一部 fold だけの OOF も受け付けない。
- 重みを OOF 全体で選んで同じ OOF で測った値は、必ず良く見える。そこで、fold k の重みを fold k 以外の行で選んで測った値（nested）も出す。他の実験と比べるのは nested の方で、`results.json` の CV にも nested を入れる。
- 出力は `output/experiments/ensemble/<名前>/` に通常の実験と同じ形で保存される。fold 表と正解の fingerprint もメンバーと同じ形で記録するので、台帳ではメンバーと同じ系列に並び、次の段のスタッキングの入力にもなる。
- 比較対象外の実験や `results.json` の無い実験を混ぜたアンサンブルは、比較対象外として記録する。
- 指標が計算できない（NaN・無限大）組み合わせが出たら止める。NaN は大小比較がすべて偽になるので、黙って「改善なし」として扱われてしまうため。
- `--blend-submissions` は、数値の予測値をそのまま提出する形式でだけ使える。文字列の列や整数だけの列（クラス番号や順位）があればエラーにする。

負の重み、順位平均、幾何平均には対応していません（単純な加重平均のみ）。正解を文字列のラベルで保存した OOF も対象外です。

## 提出の手順

提出は1日数回の限られた資源で、取り消せません。`tools/submit.py` は既定で何も送らず、事前検査の結果と実行されるコマンドを表示します。

- 形式: `utils/submission.py` が sample_submission と突き合わせる（列、行数、id の集合と並び、欠損、無限大、型）。id は文字列のまま比べるので、`001` を `1` と書いた提出は不合格になる。sample 自体に id の重複や空欄がある形式では、sample と同じ形になっているかだけを見る。
- 実験の状態: 同じフォルダの `results.json` を読み、比較対象外の結果（debug、一部 fold など）は不合格にする。評価器の変更や未コミットの変更は警告する。
- 提出枠: `kaggle competitions submission-limits` に問い合わせ、取れなければ台帳から今日（UTC）の提出数を数える。残り 0 なら不合格。
- `--execute` を付けたときだけ `kaggle competitions submit` を実行する。メッセージの先頭に実験名と CV を付けるので、Kaggle の提出一覧から実験を逆引きできる。
- 提出が受け付けられたら（CLI が `Submission ref:` を出したら）、その時点で台帳に記録する。そのあとで CLI が非ゼロで終わっても、提出枠は消費されているため。
- 採点待ち（`--wait`）は CLI に任せず、台帳に記録したあとでこのツールが状態を問い合わせる。採点エラーは終了コード 3、時間切れは 124 で、どちらの場合も台帳の行は残る。
- 台帳は、別名で書いてから置き換える。表計算ソフトで開いて保存した台帳（先頭に BOM が付く、列が足される）もそのまま読める。
- ref の無い台帳の行は、メッセージが同じで提出時刻の差が 30 分以内の提出にだけ対応づける。

Kaggle の Python SDK は版によって属性名や状態の型が変わるので、ツールは CLI の JSON 出力を読み、camelCase と snake_case のどちらでも受けられるようにしています（`tools/_kaggle.py`）。

## コードコンペの経路

コード提出型のコンペでは、ローカルで学習し、Kaggle のノートブックでは推論だけを行います（`kernel/`、`tools/push_kaggle.py`、`tools/upload_model.py`）。

1. 重みを Dataset にする（`tools.upload_model`）
2. `utils/`・`competition/`・実験フォルダのソースと、コンペの設定（`competition/competition.toml`）、共有 fold 表を Dataset にする（`tools.push_kaggle code`）
3. 推論スクリプトを push する（`tools.push_kaggle kernel`。インターネット設定、`competition_sources`、雛形の消し忘れを検査）
4. ノートブックの出力を提出する（`tools.submit --kernel ... --kernel-version ...`）

どれも dry-run が既定で、`--execute` を付けたときだけ送ります。`make` では、送るターゲットは名前の末尾が `-execute` のもの（`make push-code-execute` など）だけで、dry-run のターゲットに `ARGS=--execute` を渡しても実行されません。

- 推論スクリプトは、実験の `pipeline.py` の `run` をそのまま呼ぶ。設定は `exp/<番号>.yaml` を `ExpConfig` の既定値に重ね（Hydra と同じ結果になる）、fold はコードの Dataset に入っている共有 fold 表を使う。処理・設定・fold の3つを学習と共有するので、推論側に処理を書き写さない。パスは引数で受けるので、ローカルでも同じコードが動く。
- kaggle CLI は、Dataset やノートブックの送信に失敗しても終了コード 0 のまま「… error: see previous output」とだけ出すことがある。ツールは成功の文言を確認し、確認できなければ非ゼロで終了する（失敗は 1、どちらとも分からないときは 3）。
- `kernel-metadata.json` に `enable_internet` を書かないと、kaggle CLI は true として送る。インターネット不可のコンペでは、明示的に `"false"` と書いていなければ検査で止める。
- 実験フォルダの中の認証情報らしい名前のファイル（`kaggle.json`、名前に token・secret・credentials を含むもの）、隠しファイル、`wandb/` などの実行時の記録は送らない。dry-run の表示に「送らない」ファイルとして出る。

フォルダ名が `kaggle/` でなく `kernel/` なのは、Python の `kaggle` パッケージと名前がぶつかるのを避けるためです。

## 長時間ジョブ

`tools/run_bg.sh` は、ジョブを端末から切り離して実行し、ログの最終行に `EXIT=<終了コード>` を必ず書きます。

- 成功の根拠は `EXIT=0` の1行だけ。ログの途中にスコアが出ていても、この行が無ければ成功ではない。
- 状態は running / done / failed(N) / died の4つ。died は `EXIT` を書かずにプロセスが消えた状態で、メモリ不足による強制終了が典型。`stop` で止めたジョブは `EXIT=143` が記録され、failed(143) になる（子プロセスごと止める）。
- 記録に残った PID が別のプロセスに使い回されていても（再起動のあとなど）、running とは表示しない。
- 同じ名前で流し直したジョブは、いちばん新しい1件を見る。
- 無人で走るジョブに判断をさせない。設定・fold・seed・出力先は流す前に決める。
- セッション開始時の表示に、実行中のジョブと失敗したジョブが出る。

## ガードレール

Claude Code のフック（`.claude/settings.json`、`.claude/hooks/`）で、取り返しのつかない操作と評価の土台を守ります。

| フック | タイミング | 何をするか |
|---|---|---|
| `session_context.py` | セッション開始・再開・圧縮後 | コンペ、締切、今日の提出数、指標、評価器の状態、ベスト CV、ジョブを短く表示する |
| `protect_paths.py` | ファイル編集の前 | `input/`、凍結中の評価器、凍結記録への書き込みを拒否。`competition.toml`、ガードレール自体、許可の設定（`.claude/settings.json` と `.claude/settings.local.json`）の変更は人に確認 |
| `guard_bash.py` | シェルコマンドの前 | 提出、Kaggle への作成・更新・削除、再凍結、fold の作り直し、`input/` と凍結中の評価器の削除や書き換えの前に人に確認 |
| `format_python.py` | ファイル編集の後 | ruff で整形と import の並べ替え |

- dry-run のコマンドと読むだけのコマンドは確認なしで通る。確認が入るのは実際に外へ書き込むときだけ。
- `guard_bash.py` は、コマンドを「; && || | 改行」で区切り、引用符を外した引数の並びで判定する。行継続、`cd` での移動、`bash -c "…"` や `$(…)` の中、`make submit ARGS=--execute` のような渡し方、モジュール名でなくパスでの起動（`python tools/submit.py`）も追う。引数の単位で見るので、`2>/dev/null` や `docker run --rm` のような関係のない記号では止まらない。
- `input/` がデータ用ディスクへのシンボリックリンクでも、リンク越しの指定と実体のパスでの指定の両方を止める。
- 変数の展開やスクリプトファイルの中身までは追えない。提出コマンドだけは、文字列全体に対する粗い照合も重ねてある（コミットメッセージに提出コマンドの文字列を書いたときにも確認が出る）。
- フックは標準ライブラリだけで書いてあり、フック自身の不具合では作業を止めない（判定できなければ通す）。判定結果は ASCII の JSON で出すので、日本語を出力できないロケールでも落ちない。
- 人が評価器を直すときは、環境変数 `KAGGLE_ALLOW_EVALUATOR_EDIT=1` を付けて Claude Code を起動する。
- `git push` は確認の対象にしていない（個人設定の許可リストに従う）。
- Codex にはこのフックは効かない。Codex では `AGENTS.md` のルールと、`make check`・`make verify` による検出が頼りになる。

加えて、`.claude/rules/` に場所ごとの決まり（`experiments/`、評価まわり、`kernel/`、共通コード）を置いてあり、その場所のファイルを触ったときだけ読み込まれます。

「改善した」という報告と、リークの有無は、実装した文脈を引き継がないサブエージェント（`score-skeptic`、`leak-auditor`）が成果物から確かめます。自分の作業を自分で採点しないためです。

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
| [nstack](https://github.com/nawta/nstack) | 依頼を種類ごとの進め方に振り分ける。research の進め方は、評価器の凍結・試行の記録・予算の管理を持つ | `tools/setup_agent_skills.sh nstack`。設定は `.nstack/config.toml` |
| [pstack](https://github.com/cursor/plugins/tree/main/pstack) | エンジニアリングの手順集（Claude Code のプラグイン） | `tools/setup_agent_skills.sh pstack` に表示される手順 |

2つの Kaggle スキルは別のリポジトリで管理しているため、コードはこのテンプレートにコピーしていません。`/kaggle-research` がそれらを呼び、無ければ公式 CLI で代用します。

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

実装した環境にはネットワークと一部のライブラリが無く、次は実機で確かめていません。

- **Hydra と wandb を通した実行**: `run.py` の入口は、hydra・omegaconf・wandb の代用品を使った動作確認だけ。本物での確認は `tests/test_sample_experiment.py` の結合テスト（両ライブラリがある環境と CI で実行される）と `make sample`。
- **Kaggle への通信**: 提出、提出枠の問い合わせ、提出一覧、Dataset とノートブックの送信。コマンドの組み立てと出力の解釈は、kaggle CLI 2.2.6 のソースとドキュメントに合わせてテストしてあるが、実際の応答では試していない。送信の成否は CLI の英語の文言（`is being created`、`successfully`、`creation error`、`push error`）で判定しているので、文言が変わると「成功を確認できない」（終了コード 3）になる。提出一覧は `--page-size 100` で取り、受け付けられなければ既定の件数で取り直す。
- **Docker イメージ**: `v174` のタグが `gcr.io/kaggle-gpu-images/python` と `gcr.io/kaggle-images/python` に存在するかは `make image-check` で確認する。イメージ内での `uv pip install --system` も未実行。
- **`uv.lock`**: 生成していない。`make lock` で作ってコミットする。Python 3.13 で依存が解決できない場合は `.python-version` を 3.12 に戻す。
- **型検査（ty）**: 実行していない。`make typecheck` は参考扱いで、CI には入れていない。
- **Claude Code のフックと設定**: 判定ロジックはテスト済みだが、実際の Claude Code のセッションでの発火は確認していない。大文字小文字を区別しないファイルシステム（macOS の既定）での `Input/` のような指定は、同じファイルかどうかの判定（`os.path.samefile`）で止まる作りにしてあるが、Linux でしか試していない。
- **macOS での長時間ジョブ**: `setsid` が無い環境では bash のジョブ制御で同じ動作にしてある。Linux で `setsid` を隠して試しただけで、macOS の実機では試していない。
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
