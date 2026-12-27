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

指標（`competition/metric.py`）、CV ループ（`utils/cv.py`）、fold の作り方（`utils/folds.py`）、作成済みの fold 表（`output/folds/*.csv`）を「評価器」と呼びます。エージェントがスコアを上げようとして評価側を緩めてしまう事故を防ぐため、評価器は凍結します。

- `make freeze REASON="..."` が各ファイルの SHA-256 を `competition/evaluator.lock.json` に記録する（`utils/evaluator.py`）。
- 凍結中は、編集フックが評価器への書き込みを拒否する。
- `make verify` がハッシュを照合し、変更があれば終了コード 5 で知らせる。`results.json` にも学習時点の状態（`frozen` / `changed` / `unfrozen`）と世代が残る。
- 評価器にバグが見つかったら、人が判断して直し、`make refreeze REASON="..."` で世代を上げる。**世代が違う CV 同士は比較しない**（台帳のベストは最新世代の中で選ぶ）。

凍結対象は、`competition/experiment.toml` に `[evaluator] files` があればその一覧、無ければ上の既定です。形式は nstack の `research freeze` と同じなので、nstack を使う場合も同じファイルを共有できます。

ハッシュは「変更を検出する」仕組みで、「変更を不可能にする」仕組みではありません。シェル経由の書き換えはフックをすり抜けることがあり、その場合は `make verify` と台帳の表示で気づく設計です。

## 共有 fold

実験ごとに分割を作り直すと、OOF 同士を比べられず、アンサンブルでリークします。fold は「id → fold 番号」の表として一度だけ作り、全実験が使います（`utils/folds.py`、`tools/make_folds.py`）。

- 分割方法（`kfold` / `stratified` / `group` / `stratified_group`）は明示して選ぶ。検証の切り方はコンペで最も重要な判断なので、自動では決めない。
- 突き合わせは行番号ではなく id で行う。前処理で行を並べ替えても絞っても、fold はずれない。fold 表に無い id や重複した id はエラーになる。
- fold 番号 `-1` は「検証に使わず、常に学習側」の行。時系列の先頭ブロックや外部データに使う。`run_cv(train_on="past")` にすると、番号の小さい fold と `-1` の行だけで学習する（未来を学習に入れない）。
- 既存の表と違う条件（分割方法、fold 数、seed）で作り直そうとするとエラーになる。黙って作り直すと、過去の OOF と比べられなくなるため。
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

スコアは fold スコアの平均ではなく、検証済みの全行の OOF をまとめて計算します。指標は既定で `competition/metric.py` を使うので、実験ごとに別の指標で測ることがありません。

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
- `pipeline.py` を Hydra から切り離してあるのは、テストと、コード提出型コンペの推論スクリプト（`kernel/inference.py`）から同じコードを import するため。
- `run.py` から `pipeline.py` は相対 import。フォルダをコピーして新しい実験を作ったとき、コピー元の pipeline を読んでしまう事故を防ぐ。
- `exp000_sample`（Ridge 回帰）と `expA00_sample`（勾配ブースティング）は、合成データ（`utils/sample_data.py`）で最後まで動く見本。同じ共有 fold を使うので、2つの OOF をそのままアンサンブルできる（`make sample`）。
- wandb の `mode` は、debug のときだけ `disabled` を指定し、それ以外は環境変数 `WANDB_MODE` に従う（Kaggle のノートブックでは `offline`）。

## 実験台帳

実験の記録を人の手書きに頼ると、抜けと書き間違いが出ます。実行のたびに機械可読の記録を残し、表はそこから作ります。

- **`results.json`**（`utils/artifacts.py`）: CV、fold 別スコア、回した fold、seed、fold の fingerprint、git のコミットと未コミット変更の有無、評価器の状態と世代、設定、所要時間。debug や一部 fold の実行は `comparable: false`。
- **`oof.csv` / `test_pred.csv`**: 全実験で同じ列（id、fold、target、pred）。アンサンブルと誤差分析がこの形を前提にする。
- **`docs/results.tsv`**（`tools/collect_results.py`、`make results`）: 全実験の一覧。自動で埋まる列と、人が書く列（`status`、`note`）を分けてあり、再集計しても人が書いた列は消えない。
- **`docs/experiments.md`**: 目印（`results:begin` 〜 `results:end`）の間の表だけを自動生成する。知見の欄は手書きのまま残る。

`status` は keep / discard / crash の3つです。良かった実験だけでなく、捨てた実験と落ちた実験も1行残します。同じ失敗を繰り返さないためと、単体では弱いモデルがアンサンブルで効くことがあるためです。

提出すると `docs/submissions.csv` に1行入り、`make lb` が LB を書き戻し、`make results` が CV・LB・Gap を並べます。

## アンサンブル

`tools/hill_climb.py` は、保存済みの OOF から重みを探します。単体で最良のモデルから始め、「いまのブレンド × (1 − w) + モデル × w」が最も良くなるモデルと重みを格子探索で選び、改善が止まるまで繰り返します。重みは 0 以上で合計 1 です。

- 混ぜる前に、すべての OOF が同じ id・同じ正解・同じ fold であることを確かめる。fold が違う OOF を混ぜるとリークで良く見えるため、エラーで止める。一部 fold だけの OOF も受け付けない。
- 重みを OOF 全体で選んで同じ OOF で測った値は、必ず良く見える。そこで、fold k の重みを fold k 以外の行で選んで測った値（nested）も出す。他の実験と比べるのは nested の方で、`results.json` の CV にも nested を入れる。
- 出力は `output/experiments/ensemble/<名前>/` に通常の実験と同じ形で保存される。台帳に載り、次の段のスタッキングの入力にもなる。

負の重み、順位平均、幾何平均には対応していません（単純な加重平均のみ）。

## 提出の手順

提出は1日数回の限られた資源で、取り消せません。`tools/submit.py` は既定で何も送らず、事前検査の結果と実行されるコマンドを表示します。

- 形式: `utils/submission.py` が sample_submission と突き合わせる（列、行数、id の集合と並び、欠損、無限大、型）。
- 実験の状態: 同じフォルダの `results.json` を読み、debug や一部 fold の結果は不合格にする。評価器の変更や未コミットの変更は警告する。
- 提出枠: `kaggle competitions submission-limits` に問い合わせ、取れなければ台帳から今日（UTC）の提出数を数える。残り 0 なら不合格。
- `--execute` を付けたときだけ `kaggle competitions submit` を実行し、台帳に記録する。メッセージの先頭に実験名と CV を付けるので、Kaggle の提出一覧から実験を逆引きできる。

Kaggle の Python SDK は版によって属性名や状態の型が変わるので、ツールは CLI の JSON 出力を読み、camelCase と snake_case のどちらでも受けられるようにしています（`tools/_kaggle.py`）。

## コードコンペの経路

コード提出型のコンペでは、ローカルで学習し、Kaggle のノートブックでは推論だけを行います（`kernel/`、`tools/push_kaggle.py`、`tools/upload_model.py`）。

1. 重みを Dataset にする（`tools.upload_model`）
2. `utils/`・`competition/`・実験フォルダのソースを Dataset にする（`tools.push_kaggle code`）
3. 推論スクリプトを push する（`tools.push_kaggle kernel`。インターネット設定、`competition_sources`、雛形の消し忘れを検査）
4. ノートブックの出力を提出する（`tools.submit --kernel`）

どれも dry-run が既定です。推論スクリプトは実験の `pipeline.py` を import し、パスを引数で受けるので、ローカルでも同じコードが動きます。フォルダ名が `kaggle/` でなく `kernel/` なのは、Python の `kaggle` パッケージと名前がぶつかるのを避けるためです。

## 長時間ジョブ

`tools/run_bg.sh` は、ジョブを端末から切り離して実行し、ログの最終行に `EXIT=<終了コード>` を必ず書きます。

- 成功の根拠は `EXIT=0` の1行だけ。ログの途中にスコアが出ていても、この行が無ければ成功ではない。
- 状態は running / done / failed(N) / died の4つ。died は `EXIT` を書かずにプロセスが消えた状態で、メモリ不足による強制終了が典型。
- 無人で走るジョブに判断をさせない。設定・fold・seed・出力先は流す前に決める。
- セッション開始時の表示に、実行中のジョブと失敗したジョブが出る。

## ガードレール

Claude Code のフック（`.claude/settings.json`、`.claude/hooks/`）で、取り返しのつかない操作と評価の土台を守ります。

| フック | タイミング | 何をするか |
|---|---|---|
| `session_context.py` | セッション開始・再開・圧縮後 | コンペ、締切、今日の提出数、指標、評価器の状態、ベスト CV、ジョブを短く表示する |
| `protect_paths.py` | ファイル編集の前 | `input/`、凍結中の評価器、凍結記録への書き込みを拒否。`competition.toml` とガードレール自体の変更は人に確認 |
| `guard_bash.py` | シェルコマンドの前 | 提出、Kaggle へのアップロード、再凍結、fold の作り直し、`input/` の削除や書き換えの前に人に確認 |
| `format_python.py` | ファイル編集の後 | ruff で整形と import の並べ替え |

- dry-run のコマンドは確認なしで通る。確認が入るのは実際に外へ書き込むときだけ。
- フックは標準ライブラリだけで書いてあり、フック自身の不具合では作業を止めない（判定できなければ通す）。
- 人が評価器を直すときは、環境変数 `KAGGLE_ALLOW_EVALUATOR_EDIT=1` を付けて Claude Code を起動する。
- `git push` は確認の対象にしていない（個人設定の許可リストに従う）。
- Codex にはこのフックは効かない。Codex では `AGENTS.md` のルールと、`make check`・`make verify` による検出が頼りになる。

加えて、`.claude/rules/` に場所ごとの決まり（`experiments/`、評価まわり、`kernel/`、共通コード）を置いてあり、その場所のファイルを触ったときだけ読み込まれます。

「改善した」という報告と、リークの有無は、実装した文脈を引き継がないサブエージェント（`score-skeptic`、`leak-auditor`）が成果物から確かめます。自分の作業を自分で採点しないためです。

## 再現性

- `utils/seed.py` の `seed_everything` を `run_experiment` の最初に呼ぶ。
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
- **Kaggle への通信**: 提出、提出枠の問い合わせ、提出一覧、Dataset とノートブックの送信。コマンドの組み立てと出力の解釈は、CLI のソースとドキュメントに合わせてテストしてあるが、実際の応答では試していない。
- **Docker イメージ**: `v174` のタグが `gcr.io/kaggle-gpu-images/python` と `gcr.io/kaggle-images/python` に存在するかは `make image-check` で確認する。イメージ内での `uv pip install --system` も未実行。
- **`uv.lock`**: 生成していない。`make lock` で作ってコミットする。Python 3.13 で依存が解決できない場合は `.python-version` を 3.12 に戻す。
- **型検査（ty）**: 実行していない。`make typecheck` は参考扱いで、CI には入れていない。
- **Claude Code のフックと設定**: 判定ロジックはテスト済みだが、実際の Claude Code のセッションでの発火は確認していない。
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
