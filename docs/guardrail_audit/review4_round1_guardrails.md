# Code Review Results (5-Reviewer Parallel Review)

**Scope**: branch (effective: branch)
**Reviewers**: Claude-1=opus, Claude-2=sonnet (effort=max) / Codex-1=gpt-6.3-astra, Codex-2=gpt-6.2-sol (reasoning=xhigh) / CodeRabbit
**Logs**: logs/review4/20261228-095510

---

## Review by Claude-1 (opus)

# コードレビュー（`c3e7b9e..HEAD`、9コミット）

Critical はありません。Warning は6件で、1〜4 は CV と台帳の信用に、5〜6 は取り消せない送信に関わります。

先に直すのは 1 と 2 です。この変更が止めようとした「分割を誤った良すぎる CV」が、まだ「比較可能」のまま台帳に載ります。

評価器への変更は検査を厳しくするものだけで、スコアを良く見せる変更は見当たりませんでした。コードとテストは読んだだけで、テスト・lint・`make verify`・フックは**実行していません**。

## Critical

該当なし。

## Warning

### 1. 時系列のコンペで `train_on` を書き忘れても止まらない
`utils/runner.py:109`（既定値は 129 行、時刻順の検査は 190 行）

- **問題**: 時刻の検査は `train_on="past"` のときだけ働きます。`[validation]` に `strategy = "time"` と `time_column = "date"` があっても、`train_on` を書き忘れた実験は既定の `"rest"` で動きます。`times` を渡していても、検査をすべて通ります。
- **影響**: 各 fold が未来の行でも学習するので CV が良く出すぎ、`comparable: true` で残ります。台帳は最新の実験の系列からベストを選ぶため（`tools/collect_results.py:346-351`）、その CV がベストとして表示されえます。コピー元の `experiments/exp000_sample/pipeline.py:101-116` にも `train_on` がありません。
- **直し方**: `[validation]` に `train_on` を足し、`time_column` を書いたコンペでは記入を必須にして、実験と違えば `FoldError` にします。後の行もわざと使うコンペ（purged CV など）は `"rest"` と書きます。`tests/test_runner.py:429-444` は `past` だけなので、`rest` のテストも足します。

### 2. 立ち上げ手順に `[validation]` を書く段階が無い
`.claude/skills/kaggle-kickoff/SKILL.md:21, 45-51`、`competition/competition.toml:24-27`

- **問題**: `[validation]` は空欄が既定で、空欄なら `utils/runner.py:95-113` は何も表示せずに通します。手順4で分割を決めたあと、ここへ書き戻す案内がありません。`.claude/rules/evaluator.md:21` も「公式ページから転記した事実だけを書く」としていて、相談で決めた分割を書いてよいのか判断できません。
- **影響**: 手順どおりに進めると照合が一度も働きません。group のあるデータを `kfold` で切った CV が、変更前と同じく比較可能で残ります。
- **直し方**: 手順4に「承認された分割方法、group の列、時刻の列を、`make folds` の前に `[validation]` へ書く」を足し、`evaluator.md` にも例外として明記します。空欄のまま `make freeze` や学習をしたら「未記入（照合していません）」と表示します。

### 3. 凍結後に増えた評価器のファイルを `make verify` が見落とす
`utils/evaluator.py:187`（digest は 91-95 行と 116 行）

- **問題**: `verify` は凍結時の一覧だけを照合しますが、`code_digest` は対象を毎回集め直します。編集を止めるフックも凍結時の一覧しか見ません（`.claude/hooks/protect_paths.py:114-121`、`guard_bash.py:397-403`）。
- **起きる場面**:
  - 立ち上げ手順は、凍結（手順6）のあとに `experiment.toml` を作ります（手順8）。雛形は評価コードをそこに足すよう案内しています（`competition/experiment.template.toml:63`）。
  - JupyterLab で `metric.py` を開くと `.ipynb_checkpoints/` に `.py` ができ、これも対象に入ります（Jupyter の動作は試していません）。
- **影響**: 足したファイルを書き換えても `frozen` と記録されます。digest は変わるので系列が黙って分かれ、それまでのベストが表示から消えます。
- **直し方**:
  - `verify` で、いまの `evaluator_files()` にあって凍結の記録に無いファイル（`output/` を除く）も `changed` に入れます。`session_context.py:77-98` も同じ規則にします。
  - `CODE_GLOB` から `.` で始まるフォルダを除きます。
  - 凍結後に足すテストを加えます。`tests/test_evaluator.py:165-176` は凍結前に足す場合だけです。

### 4. 常に学習側の行（fold=-1）と検証 fold にまたがる group を見逃す
`utils/folds.py:143`（この差分より前からある穴です）

- **問題**: `assert_no_group_overlap` は fold=-1 の行を除いてから重なりを数えます。`run_cv` は -1 の行を必ず学習に使うので（`utils/cv.py:163-166`）、同じ group が両側にあっても通ります。
- **影響**: group リークのある CV が比較可能で残ります。`docs/agentic_kaggle.md:97` は -1 を外部データにも使うと案内しているので、外部データに同じ患者などがいると当たります。`make_folds` は -1 を作らないため、起きるのは自作の fold 表だけです。
- **直し方**: 143 行を消します。-1 だけにある group はそのまま通ります。-1 と fold 0 にまたがる group のテストも足します。まだ凍結前なので、いまなら再凍結なしで直せます。

### 5. `bash` を付けてスクリプトを呼ぶと、後ろの送信コマンドをガードが見落とす
`.claude/hooks/guard_bash.py:1987-1998, 2075-2084, 2122-2124`

- **問題**: `bash tools/run_bg.sh start x -- kaggle competitions submit …` に確認が入りません。中身の分からないスクリプトを「知っているコマンド、問題なし」と判定し、後ろの単語を見ずに終わるためです。次の形も同じです。
  - `--` の後ろが `python -m tools.submit … --execute` や `make submit-execute`
  - `python wrapper.py -- kaggle …`
- **影響**: `settings.json` の `ask` も `bash` で始まる形には当たりません。許可リストや自動承認の設定しだいで、取り消せない提出まで進みます。文書が案内する `bash` なしの書き方なら確認が入ります。
- **直し方**:
  - `-c` はスクリプト名より前だけで探します。
  - 中身の分からないスクリプトでは `known=False` を返し、後ろの単語も調べます。
  - 上の形を `tests/test_guard_bash.py` の ASK に足します。`bash scripts/submit.sh ….csv`（コマンド集の repo-tools-010）は通るままにします。

### 6. Codex に MCP 経由で渡す指示は検査されない
`.claude/settings.json:85-108`

- **問題**: 実行前のフックは編集ツールと `Bash` だけに付いています。一方、`KAGGLE_DIRECTION.md:103-115` は `mcp__codex__codex` を積極的に使うよう案内しています。シェルで起動する `codex` の文章は調べるのに（`guard_bash.py:2064-2068`）、MCP 経由は調べません。
- **影響**: Codex にはこのフックが効きません。MCP ツールを一度許可すると、送信コマンドを含む指示でも確認は入りません。Dataset とノートブックの送信は、あとから検出する仕組みもありません（`docs/agentic_kaggle.md:281`）。
- **直し方**: PreToolUse に `mcp__codex__.*` を足し、シェルの `codex` と同じ検査をかけます。`judge`（2312-2319 行）は `command` しか読まないので拡張が必要です。フックの一覧を固定している `tests/test_repo_config.py:104-105` も直します。見送る場合は、文書の「追えないもの」に書きます。

## Suggestion

- **`tools/loop_guard.py:117-123`、`Makefile:109-112`**: 自律ループの試行数に入らない実行があります。続けて起動すると、「実行中」の印ができる前の検査をどれも通ります。import や設定の誤りで落ちた実行も、「落ちた実行も1試行」という文書と違って数えません。`make train` の検査を通った時点で1回と記録してください。
- **`tools/submit.py:343-344, 363`**: `--skip-validation` と `--allow-partial` を使ったことが台帳に残らず、`--allow-partial` は警告も出ません。どちらも `notes` に足してください。
- **`.claude/hooks/guard_bash.py:178`**: `kaggle auth print-access-token` が確認なしで通り、トークンが会話とログに残ります。通す一覧から外してください。
- **`.claude/skills/review4/scripts/review4.sh:354`**: `--disallowed-tools` は挙げた4つを外すだけなので、利用者の MCP ツールがレビュー役に残ります。差分に外から来た文章が混ざると、許可設定しだいで悪用されえます。`--tools "Read,Grep,Glob"` と `--disallowedTools "mcp__*"` を併用してください（公式の CLI リファレンスによると、`--tools` は MCP に効きません）。
- **`.claude/hooks/session_context.py:217-226`**: 「今日の提出数」が日時の先頭10文字の比較のままです。`2027-01-11T03:00:00+09:00`（UTC では10日）を11日と数えます。表示だけの問題ですが、`tools/submit.py:173-198` と同じ規則にそろえてください。
- **`utils/evaluator.py:28-37`**: `tools/collect_results.py` も digest に入るので、表の見た目を直しただけで全実験が別の系列になります。凍結の対象には残し、digest から外す案があります。評価器の定義に関わるので、人の判断が必要です。
- **`utils/artifacts.py:40, 294`**: `results.json` に `submission.sha256` を足しましたが、`SCHEMA_VERSION` は 2 のままです。`.claude/rules/evaluator.md:22` に従って上げてください。
- **`tools/submit.py:653-659`**: 終了コード 4 の案内は「手で足してください」ですが、`kaggle-submit/SKILL.md:60` は「`make lb` で補う」です。後者にそろえてください。
- **`docs/agentic_kaggle.md:254`**: リンク先の `guardrail_audit.md` がなく、監査の記録を追えません。記録をコミットするか文を消し、`tests/test_repo_config.py:616-626` に Markdown のリンク先の検査を足してください。
- **`TODO.md:23-24, 48`、`logs/Log_2026-12-28.md:68`**: 今回の変更の記録がなく、「自律ループは手順のみ」「pytest 810 件」「macOS は未確認」が古くなっています。`make check` の結果とあわせて追記してください。

## Good

- **CV の再計算**: `tools/collect_results.py` は `oof.csv` から CV を計算し直し、合わない run を比較から外します。CV が変わると keep などの判定も外れます。
- **分割の検査**: 凍結の記録に無い fold 表、作成条件の無い fold 表、時刻順でない fold（`train_on="past"` のとき）を、学習の前に止めます。どれもテストがあります。
- **提出の記録**: 提出ファイルを SHA-256 で元の run に結び付け、受け付けられた時点で台帳に記録します。読めない台帳を0件と数えません。
- **フックの失敗**: `onFailure: block` で、フックが落ちたときに操作を止めます。設定はテストで固定されています。

## 観点ごとの結果

| 観点 | 結果 |
|---|---|
| リーク | 実験コードは変更なし。見本の `exp000_sample` は fold の中で fit していて問題なし |
| 分割 | Warning 1・2・4 |
| 指標 | 問題なし。採点も再計算も `competition/metric.py` を使う |
| OOF | 問題なし。行数・並び・NaN の検査がある |
| 学習と推論の一致 | 問題なし。推論は学習と同じ `pipeline.run` を呼び、fold 表の作成条件も送る |
| テストデータ | 問題なし。値や行数の埋め込みは見当たらない |
| スタッキングとアンサンブル | 問題なし。fold が違う OOF は混ぜられず、比較には nested の CV を使う |
| 評価器 | 緩める変更はなし。凍結前なので再凍結の記録も不要。穴は Warning 3 |
| 再現性 | seed の分離と、設定・コミットの保存は問題なし |
| 失敗の扱い | 問題なし。中断した実行、debug、一部 fold は比較から外れる |
| 提出と外部への書き込み | dry-run 既定と形式検査は問題なし。穴は Warning 5・6 |
| ルール | コンペ未設定のため確認できない |
| テスト | 変えた挙動にはほぼある。足りないのは Warning 1・3・4・5 の場面 |

## 確認できなかったこと

- **実行での確認**: Warning 5 と 6 は、コードを読んで判定の流れを追った結果です。直す前に、5 のコマンドをテストに足して落ちることを確かめてください。
- **いつからの問題か**: Warning 5 と `review4.sh:354` が、この差分で入ったのか前からあるのかは区別できていません。
- **外部とのやり取り**: Kaggle との実通信、Hydra と wandb を通した学習、画面での確認表示は見ていません。
- **Codex の MCP ツール名**: このセッションではサーバーにつながらず、`KAGGLE_DIRECTION.md` の記載に従いました。
- **コンペ固有の内容**: 指標、データ、外部データのルールは未設定のため対象外です。

---

## Review by Claude-2 (sonnet)

## レビュー結果

Critical はありません。先に直すのは Warning の1と2です。時系列のリークが通る経路があり、分割の照合も標準の手順では有効になりません。確認はすべてコードの読解によるもので、テストは実行していません。

## Warning

### 1. 時刻の列を宣言しても、既定の `train_on="rest"` では未来の行で学習する
`utils/runner.py:109-113`（`:190-191`）
- **問題:** `time_column` を確かめるのは `train_on="past"` のときだけです。テンプレート（`experiments/exp000_sample/pipeline.py:94-116`）は `train_on` も `times` も渡しません。そのため `time_column="date"` と書いた時系列コンペでも、kfold の実験がそのまま通ります。`strategy` に時系列の表の名前を書いても、`rest` のままなら通ります。
- **影響:** 未来の行で学習した CV が、比較可能な値として台帳に載ります。落ちないので気づけません。`docs/agentic_kaggle.md:96` の記述どおりですが、group の列を書けば kfold が止まるのに比べて守りが弱いです。
- **修正:** `time_column` があれば、`train_on="past"` と `data.times` を必須にします。テストがランダム分割のコンペ向けには、明示的に外すキーを用意します。「`time_column` あり、既定の `rest`」で `FoldError` になるテストも足してください。

### 2. 立ち上げ手順が `[validation]` を書かせず、照合が働かない
`.claude/skills/kaggle-kickoff/SKILL.md:43-51`
- **問題:** 「検証の切り方を人と決める」段階にも他のスキルにも、`competition.toml` の `[validation]` を埋める手順がありません。初期値はすべて空なので、`_check_split_against_facts` は何も確かめません。
- **影響:** 手順どおりに進めると、今回の保護は無効のままで、group や時系列のリークを止められません。
- **修正:** 分割の承認後に `strategy`・`group_column`・`time_column` を書き、`make freeze` の前に確認する手順を足します。

### 3. 終了コード 0 で提出番号が読めないと、成功として扱う
`tools/submit.py:643-660`
- **問題:** 非ゼロで番号なしなら「不明」にします。一方、0 で番号なしなら台帳に記録し、成功の文言を確かめないまま終了コード 0 で終わります。これは `.claude/rules/tools.md` の「終了コード 0 を成功とみなさない」に反します。この経路のテストもありません。
- **影響:** CLI が失敗を 0 で返した場合、出ていない提出が `pending` で残り、出したつもりになります。`competitions submit` で実際にそうなるかは未確認です（`tools/_kaggle.py:137-139` は別のサブコマンドでの発生を記録しています）。
- **修正:** 番号が無いときは成功の文言も確かめます。無ければ行は残し（提出枠は安全側に数える）、「`make lb` で確認」と出して終了コード 1 にします。

## Suggestion

**4. 自律ループは、同じ番号の流し直しを試行に数えない**（`tools/loop_guard.py:117-123`）
`(exp, run)` の集合で数えるので、同じ `NUM` で流し直すと `max_trials` が減らず、前の結果も上書きされます。スキル（`kaggle-autoloop/SKILL.md:26`）の文章では禁じていますが、コードでは止まりません。`check` が許可した回数を `autoloop.json` に持ち、行数との大きい方を使ってください。

**5. 同じ時刻の行が、学習側と検証側に分かれても通る**（`utils/folds.py:169`）
日付単位のパネルデータでは、同じ日の他の行から日ごとの効果が漏れます。既定ではエラーか警告にするのが安全です。

**6. `[validation]` のキーの書き間違いが黙って無視される**（`utils/competition.py:47-54`、`utils/runner.py:94-95`）
`group_col = "patient_id"` と書くと、照合なしで通ります。知らないキーは `FoldError` にしてください。

**7. 変更前に凍結したリポジトリでは、追加した評価器3ファイルが凍結の対象外のまま**（`utils/evaluator.py:187`）
`verify()` は凍結記録にあるファイルしか見ないので、「凍結中」と表示され続けます。`hill_climb.py` と `collect_results.py` は、編集してもシェルで書き換えても確認が入りません。記録に無い評価器を `make verify` で示し、`make refreeze` を案内してください。テンプレート自体は未凍結なので、影響するのは既存の利用先だけです。

**8. アンサンブルを経由すると、提出ファイルのハッシュ照合を抜けられる**（`tools/hill_climb.py:232-236`）
`--blend-submissions` はメンバーの `submission.csv` を照合せずに平均し、その結果のハッシュが正規の成果物として記録されます。学習後に書き換えたファイルの LB が、CV と並びます。メンバーごとに `submission.sha256` と照合してください。

**9. セッション開始時の「今日の提出」が UTC で数えられていない**（`.claude/hooks/session_context.py:221-226`）
日時の先頭10文字を比べるため、`+09:00` で書いた0〜9時の行は日付がずれます。コンペ名が空の行も数えません。表示だけの問題なので、`submissions_today` と同じ数え方に揃えてください。

**10. `SCHEMA_VERSION` が 2 のまま**（`utils/artifacts.py:40`、`:294`）
`submission.sha256` を足したので、`.claude/rules/evaluator.md` の決まりでは 3 に上げます。

## Good
- `tools/collect_results.py:194-223`: CV を `oof.csv` から計算し直して照合しています。
- `tools/submit.py:610-635`: `Submission ref:` を読んだ時点で記録するので、途中で止められても提出枠が漏れません。
- `tools/loop_guard.py:79-91`: ループの記録が読めなければ、ループ中として扱います。
- `utils/runner.py:158-164`: 凍結中は、未登録の fold 表を拒否します。
- `.claude/settings.json` の `onFailure: block` は、公式ドキュメントで有効な項目だと確認しました（2.1.295 以降）。

## 確認した観点（上記以外に問題なし）
| 観点 | 確認したこと |
|---|---|
| リーク | サンプルの標準化は fold の中で fit している |
| 指標・OOF | 採点は `competition/metric.py` を使う。行数、NaN、fold の検査がある |
| 分割 | fold 表の共有、作成条件と内容の照合、group の重なりの検査がある（穴は 1、2、5、6） |
| アンサンブル | id、正解、fold の一致と、入れ子の評価がある（提出ファイルは 8） |
| 学習と推論の一致 | 推論は `pipeline.run` を呼ぶ。凍結記録は push されないので、新しい凍結チェックで推論は止まらない |
| テストデータ・再現性 | 値の埋め込みはない。モデルと fold の seed は分離されている |
| 提出・秘密情報 | dry-run が既定で、ループ中の送信は拒否する。push 前に認証情報を検査する |
| 評価器 | スコアを良く見せる向きの変更は見当たらない |

## 確認できなかったこと
- テスト、lint、`make verify` の結果（このセッションはコマンドを実行できません）。テストコードも一部しか読んでいません。
- kaggle CLI の実際の出力と終了コード（ネットワーク取得と作業ディレクトリ外の読み取りが許可されませんでした）。
- `--kernel` の提出が `--run` のモデルと同じか、渡した `groups`・`times` が宣言した列のものか。どちらも仕組みとして照合していません。
- `guard_bash.py` に抜け道がないか。読みましたが、コマンドは流していません。
- 実コンペのルール、指標の定義、データのリーク（`competition.toml` が未記入です）。

---

## Review by Codex-1 (gpt-6.3-astra)

# コードレビュー結果

**判定：修正後に再レビューを推奨します。**

対象は `c3e7b9e..dd51522` の9コミット、48ファイルです。提示された差分で省略されている箇所も、作業ツリーから確認しました。

| 重要度 | 件数 | 主な問題 |
|---|---:|---|
| Critical | 5 | OOF の欠落、誤った CV の受理、時系列・group リーク、比較不可判定の不整合 |
| Warning | 8 | 評価器の凍結、提出ファイルの追跡、提出台帳、並行実行、アップロード範囲 |
| Suggestion | 4 | スキーマ管理、性能、フックの自己点検、ドキュメント |
| Good | — | 提出前検査、再現性、テストの改善 |

読み取り専用環境で実行可能なテスト **201件が通過**しました。ただし、既存テストが検出できていない問題を、小規模なデータとインメモリのモックで複数再現できました。

以下では、今回の変更によって生じた問題と、今回のガードレールでも防げない既存の問題を区別しています。

---

# Critical

## C1. OOF の行が欠落しても「全行・比較可能」と判定される

**対象** `tools/collect_results.py:194-219,241-245`  
**関連** `utils/artifacts.py:171-179`、`tests/test_collect_results.py:36-43,56-59,456-463`

今回追加された `cv_problem()` は、OOF に残っている行だけで指標を再計算しています。

```python
oof = load_oof(run_dir)
scored = oof[oof[FOLD_COL] != TRAIN_ONLY]
```

ところが次の整合性を確認していません。

- `cv.n_rows` と OOF の実際の行数
- `cv.n_scored` と実際の採点行数
- ID の重複、欠落
- `used_folds`、`all_folds` と実際の fold
- 保存された fold・target の fingerprint

**再現確認済みです。** 全行の正解を `0`、予測を `0.5` とした4行のデータで確認しました。

| OOF の状態 | 再計算 RMSE | 台帳の行数表示 | 判定 |
|---|---:|---|---|
| 正常な4行 | 0.5 | 4/4 | yes |
| 後半2行を削除 | 0.5 | 4/4 | **yes** |
| ID を重複させる | 0.5 | 4/4 | **yes** |
| fold の割当を変更 | 0.5 | 4/4 | **yes** |

これはテストデータにも現れています。`tests/test_collect_results.py` の共通 fixture は100行と記録しながら、実際には4行の OOF を生成しています。さらに463行目では、採点対象が2行しかないケースを比較可能としています。

**影響**

難しい行が前処理などで落ちた自作 CV や、別の実行の OOF が混入した結果を、正常な実験と同じ系列で比較できてしまいます。

**修正案**

再採点前に以下を必須にしてください。

1. ID の一意性と行数を検査する。
2. 採点対象行数と fold の集合を照合する。
3. `fold_fingerprint()` と `target_fingerprint()` を OOF から再計算する。
4. 記録と一致しない場合は `comparable=no` にする。
5. テスト fixture 自体の行数と fingerprint を実データに合わせる。

---

## C2. float32 への変換によって、誤った CV まで正しいと認められる

**対象** `tools/collect_results.py:212-219`  
**関連** `utils/artifacts.py:182-206`、`tests/test_collect_results.py:485-500`

```python
targets = [y, y.astype(np.float32)] if np.issubdtype(y.dtype, np.floating) else [y]
scores = [float(metric.score(target, pred)) for target in targets]

if any(math.isclose(score, recorded, ...) for score in scores):
    return ""
```

元の正解データの dtype が記録されていないため、float64 と float32 のどちらかで一致すれば受理しています。

**再現確認済みです。**

| 項目 | 値 |
|---|---:|
| OOF の正解 | 100000001.0 |
| OOF の予測 | 100000000.0 |
| 正しい RMSE | 1.0 |
| float32 変換後の RMSE | 0.0 |

このデータでは、`results.json` の CV が `1.0` でも `0.0` でも `cv_problem()` が問題なしと判定しました。

**影響**

スケールの大きい回帰問題や、誤差が小さい問題で、精度を失った誤ったスコアが比較対象に入ります。

**修正案**

学習時の target の dtype を `results.json` に記録し、その型を復元したうえで一意に再採点してください。OOF 保存時の精度も統一するのが望ましいです。

既存の float32 正常系テストに加え、上記のような丸めによってスコアが変化するケースを追加してください。

---

## C3. 時系列の指定があっても未来のデータで学習できる

**対象** `utils/runner.py:94-113,129,190-191`  
**関連** `utils/cv.py:163-166`、`competition/competition.toml` の `[validation]`

今回のチェックは次の条件になっています。

```python
if time_column and train_on == "past" and data.times is None:
```

一方、`train_on` の既定値は `"rest"` です。

そのため、時系列の検証設計を指定しても、実験側で `train_on="past"` を書き忘れると、時刻の検査が一切行われません。

**再現確認済みです。**

```toml
[validation]
strategy = "time"
time_column = "date"
```

| 行番号 | 時刻順 | fold |
|---:|---:|---:|
| 0 | 1 | -1 |
| 1 | 2 | 0 |
| 2 | 3 | 1 |

`train_on` を省略して実行すると、fold 0 の検証時に学習行が `[0, 2]`、検証行が `[1]` になりました。未来の行を学習に使いながら、結果は `comparable=True` です。

### アンサンブルにも同じ問題が残る

**関連する既存コード** `tools/hill_climb.py:175-195,339-349,398-409`

```python
inner = (folds != fold) & (folds != TRAIN_ONLY)
```

`nested_oof()` は、メンバーが `train_on="past"` で学習されていても、未来の fold を含めて重みを選択します。結果にはメンバーから取得した `"past"` が記録されます。

こちらも再現しました。未来の fold の正解だけを `0` から `1` に変更すると、過去の fold のブレンド予測が `0` から `1` に変化しました。

**影響**

単体モデルとアンサンブルの両方で未来情報が混入し、実際の将来予測性能を表さない CV ができます。

**修正案**

- `[validation]` に必須の学習範囲を表す `train_on` を追加し、実験設定と照合する。
- 過去限定の検証では `times` を必須にする。
- `nested_oof()` にも `train_on` を渡し、過去の OOF だけで重みを決める。
- 過去の OOF が存在しない最初の検証期間について、事前固定重みなどの評価方法を明示する。それが決まるまでは時系列の nested CV を比較対象外にする。

---

## C4. `fold=-1` と検証 fold の間で group リークを検出できない

**対象** `utils/runner.py:103-108,166-177`  
**関連する既存コード** `utils/folds.py:140-149,360-363`

今回、コンペごとの `group_column` を指定できるようになりましたが、実際の重複検査は次の処理です。

```python
frame = frame[frame["fold"] != TRAIN_ONLY]
spread = frame.groupby("group")["fold"].nunique()
```

常に学習に使う `TRAIN_ONLY=-1` の行を除外してから group の重複を確認しています。

**再現確認済みです。**

| 行 | group | fold |
|---:|---|---:|
| 0 | A | -1 |
| 1 | A | 0 |
| 2 | B | 1 |

`train_on="past"` と適切な時刻を指定しても、fold 0 で同一 group A が学習側と検証側に存在し、比較可能な結果が生成されました。

さらに、既存 fold 表を再利用するときは `groups` の欠損も検査されず、`groupby()` の既定動作で欠損 group が無視されます。

**影響**

患者、動画、人物、端末単位の汎化性能を測るコンペでは、同じ対象の情報を学習済みの状態で検証することになります。

**修正案**

- group 分離が必須の実験では `-1` も重複検査の対象にする。
- 既存表の再利用時にも `pd.isna(groups)` を検査する。
- `-1` と通常 fold に同じ group が存在するケース、欠損 group があるケースの回帰テストを追加する。

---

## C5. 台帳で比較不可になった実験が、提出とアンサンブルでは利用できる

**対象** `tools/collect_results.py:241-245`、`tools/submit.py:359-370`  
**関連** `tools/hill_climb.py:278-299`

OOF の再計算による比較不可判定は、集計中の `row` にのみ反映されます。

```python
row |= {"comparable": "no", "not_comparable_reasons": problem}
```

一方、提出ツールとアンサンブルは元の `results.json` を読み、そこに記録された `comparable` を判定しています。

**再現確認済みです。**

| 項目 | 結果 |
|---|---|
| `results.json` の CV | 0.25 |
| OOF から再計算した RMSE | 0.50 |
| `cv_problem()` | 不一致を検出 |
| `--kernel` 提出の `preflight()` | **エラーなし** |
| 提出に紐付く CV | **0.25** |

さらに `tools/submit.py:363` は `results.get("comparable", True)` なので、比較可能性の記録が欠けた結果も受理します。

**影響**

実験台帳では不正なスコアを識別できても、提出台帳にはその CV が記録されます。アンサンブルにも比較不可のメンバーを再利用できます。

**修正案**

成果物から比較可能性を検証する共通関数を用意し、次の3か所で使用してください。

- `collect_results`
- `submit.preflight`
- `hill_climb.member_facts`

検証できなかった実行は既定で比較不可にします。`--allow-partial` が許可する理由も、debug・一部 fold に限定し、成果物の破損とは区別してください。

---

# Warning

## W1. 凍結後に評価器ファイルが追加されても `verify` が一致を返す

**対象** `utils/evaluator.py:90-97,183-197`、`tools/loop_guard.py:126-131,148`

`evaluator_files()` は動的に対象ファイルを列挙しますが、`verify()` は既存の lock に書かれたファイルしか確認しません。

凍結時に存在しなかった `competition/` 配下の Python ファイルが追加された状態を模擬すると、次の結果になりました。

- `verify()` は `frozen`
- 現在の `code_digest()` は凍結時と異なる
- `frozen_evaluator()` は同じ世代・時刻を返す

**影響**

系列は別になるものの、評価器が変わったことを自律ループが検出できません。

**修正案**

凍結時と現在の評価器コードのファイル集合も比較してください。生成物である fold 表は既存の未生成時の扱いを維持し、コードの追加・除外は `changed` に分類します。ループにも開始時の digest を保存してください。

---

## W2. アンサンブル経由では書き換えられた提出ファイルが新しい正規成果物になる

**対象** `utils/artifacts.py:275-294`、`tools/submit.py:224-239,332-341`  
**関連する既存コード** `tools/hill_climb.py:232-259,356,381-402`

今回、単体の提出ファイルに SHA-256 の検査が追加されました。一方、`--blend-submissions` は各メンバーの `submission.csv` をハッシュ照合せずに読み込みます。

元の予測値 `0.1` を `0.9` に書き換えたケースで、単体の `file_mismatch()` は不一致を検出しましたが、ブレンド処理は変更後の値を正常に使用しました。

その後、ブレンド結果には新しい SHA-256 が記録されます。

**影響**

OOF で評価したアンサンブルと、実際の提出内容が異なっても、提出前検査を通過します。

**修正案**

`blend_submission_files()` の読み込み時に、各メンバーの `submission.sha256` を検証してください。不一致・未記録の場合の処理もテストに追加してください。

---

## W3. 壊れた `results.json` の以前の CV がベスト候補に残る

**対象** `tools/collect_results.py:232-250,281-282,327-334`

JSON の読み取りに失敗すると警告を出して、その実行をスキャン結果から除外します。`merge()` は既存台帳の行を初期値として保持するため、以前の `comparable=yes` が残ります。

以前の結果が `keep`、CV `0.4` のケースで JSON の破損を模擬すると、再集計後も `comparable_rows()` に残ることを確認しました。

**影響**

再実行の途中で落ちた実験や、記録が破損した実験がベストとして表示され続けます。今回導入した OOF 再検査も実行されません。

**修正案**

既存フォルダに読み取れない記録がある場合は、`comparable=no` と理由を持つ行を返してください。意図的に成果物を退避したケースとは区別します。

---

## W4. 自律ループの試行上限が並行起動時に保証されない

**対象** `Makefile:109-112`、`tools/loop_guard.py:117-123,134-149,182-194`  
**関連** `tools/run_bg.sh:111-132`

`check` は残り試行数を確認するだけで、試行枠を予約しません。

`max_trials=1` で、最初のジョブが `run_status.json` を作る前に別の `make train` が呼ばれると、両方が `0/1` と判定されます。状態が更新される前の連続したチェックで、どちらも終了コード0になることを確認しました。

また、次の問題もあります。

- `run.endswith("_debug")` で判定するため、通常実行の `001_comment=no_debug` も試行数に含まれない。
- `load()` は保存された予算の型や有限性、開始日時のタイムゾーンを再検査しない。タイムゾーンなしの日時では `measure()` が `TypeError` になり、`stop` も失敗する。

**影響**

指定した試行回数を超えて GPU 時間を消費する可能性があります。

**修正案**

ジョブ起動前に排他制御の中で試行を予約し、実行 ID を永続化してください。debug 判定には実行時の設定を使用し、状態ファイル読み込み時にも開始時と同じ妥当性検査を行ってください。

---

## W5. 同時提出で最後の提出枠を消費できてしまう

**対象** `tools/submit.py:379-401,553-575,625-638`

台帳の読み込みと書き込みにはそれぞれロックがありますが、残り枠の取得、事前検査、提出、記録は別々に行われます。

残り2枠の状態で2つの提出プロセスが同時に事前検査すると、両方とも残り2枠として通過できます。

**影響**

`--use-last-slot` を指定していないにもかかわらず、最後の提出枠を消費する可能性があります。

**修正案**

コンペごとの提出用ロックを設け、実行時の残り枠再取得から受付記録までを直列化してください。採点待ちはロック外に出せます。

なお、`.claude/hooks/session_context.py:217-226` は依然として日時の先頭10文字で提出数を集計しています。UTC に正規化した新しい提出ツールと表示が食い違うため、こちらも集計方法を統一してください。

---

## W6. 提出台帳の補完処理で採点結果の消失・別コンペの LB 混入が起きる

**対象** `tools/submit.py:151-159,610-625`、`tools/check_submission.py:122-144`、`tools/collect_results.py:253-259,309-317`

### 採点済みの行が `pending` に戻る

`make lb` が先に提出を補完していた場合、`append_ledger()` は同じ ref の行を丸ごと削除し、新しい行を追加します。

モックで確認したところ、既存の `complete`、`public_lb=0.44`、追加列を持つ行が、`pending` の行で置き換わりました。

受付時刻も Kaggle 側の時刻からローカル記録時刻に変わるため、UTC の日付境界では提出日の集計も変わる可能性があります。

### 別コンペの LB が結び付く

`latest_lb()` のキーは `(exp, run)` だけです。今回、自動補完される行が増えたことで、別コンペの提出メッセージから同じ実験名が復元される経路が増えています。

異なる2コンペに同じ実験名・CV を持つ提出を用意すると、新しい方のコンペの LB が採用されることを確認しました。

**修正案**

- 同一 ref は既存行に必要な情報をマージし、確定済みスコア・受付時刻・追加列を保持する。
- LB の結合前に対象の competition で絞り込む。
- `tests/test_submit.py:593` の重複防止テストに、採点結果と追加列の保持も加える。

---

## W7. 評価器の凍結対象がそのままアップロード候補になる

**対象** `tools/push_kaggle.py:106-125,229-232`  
**関連** `utils/evaluator.py:92-97`

```python
files.update(Path(rel) for rel in E.evaluator_files(root) if (root / rel).is_file())
```

`experiment.toml` の `[evaluator].files` はプロジェクト内の任意のファイルを追加できます。今回の変更で、その一覧がコード Dataset のアップロード候補にも入ります。

評価器の追加対象として `docs/experiments.md` を返すようにした確認では、実際に `collect_code_files()` の結果に含まれました。

**影響**

ローカル専用の検証データ、正解データ、未公開の実験記録などが、凍結対象に指定されているだけでアップロード候補になります。既存の認証情報フィルタだけでは、これらの取り扱いを判断できません。

**修正案**

凍結対象と配布許可対象を分けてください。評価器の再現に必要なファイルが配布許可範囲外の場合には、対象を表示して処理を止める方法が適切です。

---

## W8. ノートブック提出の `--run` と実際の推論モデルの対応を検証できない

**対象** `tools/submit.py:304-313,359-367,610-622`  
**関連** `.claude/skills/kaggle-code-competition/SKILL.md:73-79`

`--run` の必須化は改善ですが、指定された run が実際にその kernel version で使用されたことを検証していません。

別の正常な run を誤って指定すると、その実験名と CV が提出台帳に記録されます。

またファイル提出でも、`collect_results.py:235-241` がフォルダ名を正式な実験名として扱う一方、`submit.py:361` は JSON 内の `exp_name` を使っています。実験フォルダの移動・改名時に両者が一致しません。

**影響**

CV と LB の突き合わせが誤り、モデル選択や CV–LB 相関分析の根拠が崩れます。

**修正案**

推論が使用した run、重みのハッシュ、設定、kernel version を対応付ける記録を保存し、提出時に照合してください。対応を確認できない場合は、CV の自動紐付けを避けるべきです。

---

# Suggestion

| 対象 | 問題・影響 | 修正案 |
|---|---|---|
| `utils/artifacts.py:40,294` | `submission.sha256` を追加し、旧成果物の提出可否まで変わりましたが、`SCHEMA_VERSION` は2のままです。`.claude/rules/evaluator.md:22` とも食い違います。 | バージョンを上げ、旧形式と新形式の読み込みテストを用意する。 |
| `utils/evaluator.py:100-116` | `code_digest()` が、最終的に除外する fold CSV までハッシュ計算しています。巨大な fold 表では時間とメモリを余計に消費します。 | `_sha256()` を呼ぶ前に `GENERATED_PREFIX` を除外する。`utils/artifacts.py:270` の `setdefault()` による重複計算も避ける。 |
| `.claude/hooks/session_context.py:293-335` | 自己点検は登録コマンドの部分一致を確認したあと、固定の Python 実行方法でスクリプトを呼びます。登録コマンド自体の設定不備や、Write 用 matcher の欠落を検出できない場合があります。 | 想定した起動形式・登録対象・`onFailure` を静的に照合し、スクリプト単体の動作確認と区別して表示する。 |
| `docs/agentic_kaggle.md:254` | 参照先の `docs/guardrail_audit.md` が対象コミットに存在しません。改善の根拠とされている監査記録を確認できません。 | 監査記録を追加するか、実在する記録へのリンクに修正する。 |

---

# Good

以下の変更は妥当です。今回確認した範囲で問題は見つかりませんでした。

| 観点 | 対象 | 評価 |
|---|---|---|
| 指標 | `tools/collect_results.py:199-214` | `competition.metric.score` を再利用し、fold 平均と全 OOF の評価を区別している。 |
| fold の共有 | `utils/runner.py:158-165` | 凍結対象外の fold 表を学習前に拒否する。 |
| fold の再現性 | `utils/folds.py:334-351` | meta の欠落や fingerprint の不一致を拒否する。 |
| 時刻順の検査 | `utils/folds.py:153-174` | 時刻が提供された場合の逆転・欠損検査と、`-1` を含む時刻順の検査は妥当。 |
| 提出ファイル | `utils/artifacts.py:68-71,294`、`tools/submit.py:224-239` | 単体の提出ファイルを SHA-256 で元の run に結び付ける設計は有効。 |
| 提出形式 | `tools/submit.py:342-357` | 既存の sample_submission、ID、並び順の検査を維持している。 |
| dry-run | `tools/_kaggle.py:40-59` | 既定の dry-run と、ループ中の送信拒否が実装されている。 |
| 提出受付 | `tools/submit.py:486-500,630-650` | `PYTHONUNBUFFERED` の使用と受付番号を読んだ時点での記録は、記録漏れを減らす。 |
| 台帳の日時 | `tools/submit.py:173-198` | UTC への変換と、日時が解釈できない場合のエラー処理が改善された。 |
| 再凍結履歴 | `utils/evaluator.py:143-163` | 変更ファイル、以前の digest、Git コミットを残す設計は追跡に有用。 |
| シェル | `tools/run_bg.sh:86`、`tools/setup_agent_skills.sh:50` | 全角文字に隣接する変数を `${name}` 形式に修正し、回帰テストも追加している。 |
| テスト | `tests/test_runner.py`、`tests/test_submit.py`、`tests/test_loop_guard.py` など | 正常系に加え、破損・中断・設定不一致・提出枠の境界を広く扱っている。 |

モデル seed と fold seed の分離、ID による fold の整列、明示的な debug・一部 fold の比較対象外処理についても、今回の差分による新しい退行は確認されませんでした。

---

# 差分と今回の環境だけでは確認できない事項

| レビュールール | 未確認事項 |
|---|---|
| 特徴量リーク | 実コンペの標準化、補完、target encoding、特徴選択が fold 内で完結しているか。実験本体に今回の変更はありません。 |
| 分割設計 | `groups` や `times` に渡される値が公式データの正しい列に対応するか。 |
| 指標 | 実コンペの公式指標との一致、early stopping、しきい値調整の独立性。 |
| 学習と推論 | 実際にアップロードされた重み・前処理・特徴量順序・kernel の一致。 |
| テストデータ | 今回の変更にテスト値の埋め込みは見当たりません。実データに対する推論可能性は未検証です。 |
| 外部データ・モデル | 実コンペの利用規約および使用予定のデータ・重みが未確定です。 |
| 凍結 | 対象コミットに実際の `competition/evaluator.lock.json` が存在せず、本番評価器の再凍結記録は確認できません。 |
| フック | Claude Code 実機での `onFailure: block` の動作と全390件のコマンド集の実行結果。 |
| 実行環境 | Kaggle CLI の実際の応答、実提出、wandb 記録、Hydra を含む全体の結合テスト。 |

今回の確認は単独の Codex レビューです。複数モデルによる統合レビューではありません。読み取り専用環境のため `make check` 全体は実行していません。ファイル変更、コミット、学習、外部への提出・アップロードは行っていません。

## 修正の優先順位

1. **C1・C2・C5** — OOF と記録の整合性検査を共通化し、比較・提出・アンサンブルで同じ判定を使う。
2. **C3・C4** — 時系列と group のリークを防ぐ。
3. **W1・W2・W3** — 凍結状態と成果物の信頼性を確保する。
4. **W4・W5・W6** — 並行実行と提出台帳の整合性を保証する。
5. **W7・W8** — 外部へ送る成果物とモデルの対応を明確にする。

特に **C1 は、正常終了しているのに信用できない CV がベストとして残る問題**です。今回の変更の中心目的に直接関係するため、最優先で修正すべきです。

---

## Review by Codex-2 (gpt-6.2-sol)

## Critical

- **時刻列を設定しても、未来の行で学習できる。** `[validation].time_column` の検査は `train_on="past"` を選んだ場合だけ動きます。既定の `rest` のままでは、時刻順に作った fold 表を使っても後続 fold が学習に入ります。小さなデータで、検証時刻 0 の fold が時刻 3 の行を学習に使うことを確認しました。過去方向の検証が必要なコンペでは、`[validation]` で `train_on="past"` も必須にし、`rest` を学習前に拒否してください。 [utils/runner.py:109](/private/var/folders/cg/d4n3xdr96dj6rlyq9yk27hqw0000gp/T/tmp.gxAAKT7Rf2/review/utils/runner.py:109)
- **行が欠けた OOF でも、誤った CV がベスト候補に残る。** 再集計は、CSV にある予測の有限性とスコアの一致だけを確認します。全 4 行の RMSE が 7.071 の例で、誤差の大きい 2 行を欠いた OOF は、両 fold が残っていれば記録上の CV 0 を通しました。採点前に総行数、採点行数、ID の一意性、共有 fold 表との ID・fold の一致、正解の fingerprint を照合してください。 [tools/collect_results.py:194](/private/var/folders/cg/d4n3xdr96dj6rlyq9yk27hqw0000gp/T/tmp.gxAAKT7Rf2/review/tools/collect_results.py:194)
- **正解を `float32` に丸めた値でも一致と判定するため、元の精度で誤った CV が通る。** 正解が `float64` の `1.00000001`、予測が `1.0` の例では、RMSE は約 `1e-8` ですが、記録上の `0` が受理されました。保存時に正解の dtype を記録し、復元した一つの型で採点してください。旧成果物で元の型が確定しない場合は、照合できない旨を記録してください。 [tools/collect_results.py:211](/private/var/folders/cg/d4n3xdr96dj6rlyq9yk27hqw0000gp/T/tmp.gxAAKT7Rf2/review/tools/collect_results.py:211)
- **常時学習行 `fold=-1` と検証行のグループ重複を見落とす。** 今回の `group_column` 検査が利用する既存の重複検査は、集計前に `-1` を除きます。同じ患者が `-1` と fold 0 にいる表が通ることを確認しました。各検証 fold について、実際の学習側と検証側のグループ集合が交差しないことを検査してください。 [utils/runner.py:103](/private/var/folders/cg/d4n3xdr96dj6rlyq9yk27hqw0000gp/T/tmp.gxAAKT7Rf2/review/utils/runner.py:103) · [utils/folds.py:140](/private/var/folders/cg/d4n3xdr96dj6rlyq9yk27hqw0000gp/T/tmp.gxAAKT7Rf2/review/utils/folds.py:140)

## Warning

- **既存のアンサンブルの `nested` CV に、外側 fold の正解が間接的に入る。** 外側 fold `k` を重み探索から除いても、他の fold の OOF は通常、`k` を学習したベースモデルが生成しています。今回この採点コードを凍結対象に加えるなら、外側 fold を除いたデータで内側 OOF を作り直すか、現行の値を比較対象外にしてください。 [tools/hill_climb.py:175](/private/var/folders/cg/d4n3xdr96dj6rlyq9yk27hqw0000gp/T/tmp.gxAAKT7Rf2/review/tools/hill_climb.py:175)
- **凍結対象に追加されたファイルを `verify` が検出しない。** `code_digest()` は現在の対象一覧を使いますが、`verify()` は凍結記録にあるパスだけを確認します。新たに見つかった `competition/` 配下の Python ファイルがあっても、状態は `frozen` のままで、自律ループが続きます。対象一覧の追加・削除も照合し、生成物の未生成だけを従来どおり別扱いにしてください。 [utils/evaluator.py:109](/private/var/folders/cg/d4n3xdr96dj6rlyq9yk27hqw0000gp/T/tmp.gxAAKT7Rf2/review/utils/evaluator.py:109) · [utils/evaluator.py:182](/private/var/folders/cg/d4n3xdr96dj6rlyq9yk27hqw0000gp/T/tmp.gxAAKT7Rf2/review/utils/evaluator.py:182) · [tools/loop_guard.py:126](/private/var/folders/cg/d4n3xdr96dj6rlyq9yk27hqw0000gp/T/tmp.gxAAKT7Rf2/review/tools/loop_guard.py:126)
- **コード提出のノートブック版と学習 run の対応を照合していない。** 異なる `--kernel-version` に同じ `--run` を指定すると、どちらも同じ CV で事前検査を通ります。古い版や debug の重みを使った版の LB を、別の run に帰属させられます。ノートブックの版ごとに実際に使った重みと run の識別子を保存し、提出前に照合してください。 [tools/submit.py:304](/private/var/folders/cg/d4n3xdr96dj6rlyq9yk27hqw0000gp/T/tmp.gxAAKT7Rf2/review/tools/submit.py:304)
- **別コンペから補完した LB が、現在の実験の LB を上書きする。** 提出一覧の補完はコンペ名も保存しますが、集計時のキーは `(exp, run)` だけです。別コンペに同じ実験名・run・CV の新しい提出があると、そちらの LB と Gap が載ることを確認しました。現在のコンペの slug で絞り込んでから最新の LB を選んでください。 [tools/check_submission.py:122](/private/var/folders/cg/d4n3xdr96dj6rlyq9yk27hqw0000gp/T/tmp.gxAAKT7Rf2/review/tools/check_submission.py:122) · [tools/collect_results.py:253](/private/var/folders/cg/d4n3xdr96dj6rlyq9yk27hqw0000gp/T/tmp.gxAAKT7Rf2/review/tools/collect_results.py:253)
- **提出を並行実行すると、最後の枠を使い切り得る。** 残り 2 枠を見た二つのプロセスが、両方とも事前検査を通れます。台帳のロックは読み書きの各操作に限られ、枠の取得から送信までは保護されません。送信用のコンペ別ロックを設け、ロック取得後に枠を再確認し、受付の記録または処理中の予約までを直列化してください。 [tools/submit.py:381](/private/var/folders/cg/d4n3xdr96dj6rlyq9yk27hqw0000gp/T/tmp.gxAAKT7Rf2/review/tools/submit.py:381) · [tools/submit.py:559](/private/var/folders/cg/d4n3xdr96dj6rlyq9yk27hqw0000gp/T/tmp.gxAAKT7Rf2/review/tools/submit.py:559)
- **台帳の重複解消が、取得済みの採点結果を消す。** `make lb` が同じ ref を先に `complete` として補完すると、後から提出側が行全体を `pending` で置き換え、LB と追加列が落ちます。ref が一致したら提出元の情報を補い、既存の採点状態・LB・追加列を保持してください。 [tools/submit.py:151](/private/var/folders/cg/d4n3xdr96dj6rlyq9yk27hqw0000gp/T/tmp.gxAAKT7Rf2/review/tools/submit.py:151)
- **自律ループの試行上限に、学習開始時の枠の確保がない。** 並行した `make train` は、どちらも出力に実行記録が現れる前に同じ残数で通過できます。また、台帳と出力の両方から古い実行がなくなると、差分で数える試行数が減ります。ジョブを起動する直前にロック下で試行を予約し、ループ専用の記録から数えてください。 [Makefile:109](/private/var/folders/cg/d4n3xdr96dj6rlyq9yk27hqw0000gp/T/tmp.gxAAKT7Rf2/review/Makefile:109) · [tools/loop_guard.py:117](/private/var/folders/cg/d4n3xdr96dj6rlyq9yk27hqw0000gp/T/tmp.gxAAKT7Rf2/review/tools/loop_guard.py:117)
- **評価器の設定を足すと、コード Dataset に含まれるファイルの範囲も広がる。** `[evaluator].files` の項目が従来のコード用パス・拡張子の制限を経ずに送信候補になります。凍結だけを意図して登録したデータも、名前や内容の検査に該当しなければ含まれます。配布可能な依存ファイルを明示し、対象外の必須ファイルが見つかったら事前検査で止めてください。 [tools/push_kaggle.py:106](/private/var/folders/cg/d4n3xdr96dj6rlyq9yk27hqw0000gp/T/tmp.gxAAKT7Rf2/review/tools/push_kaggle.py:106)

## Suggestion

- **成果物のスキーマ版を上げる。** `submission.sha256` の有無で既定の提出可否が変わりますが、`SCHEMA_VERSION` は 2 のままです。リポジトリの規約に沿って版を上げ、旧版の成果物には再生成が必要だと明示してください。 [utils/artifacts.py:40](/private/var/folders/cg/d4n3xdr96dj6rlyq9yk27hqw0000gp/T/tmp.gxAAKT7Rf2/review/utils/artifacts.py:40) · [.claude/rules/evaluator.md:22](/private/var/folders/cg/d4n3xdr96dj6rlyq9yk27hqw0000gp/T/tmp.gxAAKT7Rf2/review/.claude/rules/evaluator.md:22)
- **監査記録へのリンクを直す。** `docs/guardrail_audit.md` が対象コミットに存在しません。記録を含めるか、実際の保存先にリンクしてください。 [docs/agentic_kaggle.md:254](/private/var/folders/cg/d4n3xdr96dj6rlyq9yk27hqw0000gp/T/tmp.gxAAKT7Rf2/review/docs/agentic_kaggle.md:254)

## Good

- 指標の定義、モデルと fold の seed の分離、共有 fold の ID による整列、学習・推論の処理、テストデータの固定値について、差分に新たな問題は見つかりませんでした。通常経路の debug・一部 fold の比較除外、提出の dry-run 既定、ファイル提出の sample_submission 照合も確認しました。
- 既存テスト **17 件が通過**しました。時系列リーク、欠落 OOF、正解の丸め、別コンペの LB 混入は、小さな入力でも確認しました。提示された `review4` の入力に対する個別レビューです。

### 確認できなかったこと

一時ファイルが必要なテストは読み取り専用の環境で実行できず、サンドボックス外での実行も承認要求エラーで開始できませんでした。実データのグループ・時刻列の妥当性、Kaggle の実応答とノートブックの実行、Claude Code の対話でのフック発火、コンペ固有の外部データ・学習済みモデルの許可条件は未確認です。

---

## Review by CodeRabbit

_CodeRabbit skipped: `cr` CLI not installed (`curl -fsSL https://cli.coderabbit.ai/install.sh | sh`)._

---

_Generated by review4 skill_
