# Code Review Results (5-Reviewer Parallel Review)

**Scope**: last-commit (effective: last-commit)
**Reviewers**: Claude-1=opus, Claude-2=sonnet (effort=max) / Codex-1=gpt-6.3-astra, Codex-2=gpt-6.2-sol (reasoning=xhigh) / CodeRabbit
**Logs**: <一時フォルダ>/logs

---

## Review by Claude-1 (opus)

# レビュー結果: `62a7558`（37e620b..5322ff3 のガードレール変更）

Critical はありません。変更の大半は信用できない CV を比較や提出から外すもので、新しいリークや採点の誤りは見つかりませんでした。先に直してほしいのは Warning の 4 件で、スコアの信頼性に関わるのは 1 と 2 です。

変更後のコードと、関係するテスト・文書を読んで確認しました。テスト、lint、`make verify` は実行していません。失敗例はコードから追ったもので、動かして再現したものではありません。

## Critical

なし。

## Warning

### 1. 検証の切り方を書く前に学習した run が「比較可能」のまま残る

- **場所**: `tools/collect_results.py:279-284`（`cv_problem`）、`utils/runner.py:88-119` と `196-197`、`utils/artifacts.py:350`
- **問題**: 今回、`time_column` を書いたあとに既存の run を確かめ直す検査が入りました。ただし、見ているのは `train_on` だけなので、次の 2 つが通ります。
  - **`group_column` や `strategy` を書く前に kfold で学習した run**: 書いたあとも比較可能のままで、提出の事前検査とアンサンブルも通ります。`TODO.md:59` に既知の制約として載っていますが、`docs/agentic_kaggle.md:154` からは group が対象外だと読み取れません。
  - **`train_on="past"` で、`times` を渡さずに学習した run**: `utils/runner.py:196` は `times` が無いと fold の順番の検査を黙って飛ばします。`time_column` を書いたあとも通り、`TODO.md` にも記載がありません。`tests/test_collect_results.py:783-784` は、この動作を正しいものとして固定しています。
- **影響**: 正しい分割の run ができるまで、リークした CV がベストとして台帳とセッション開始時の表示に出ます。
- **直し方**:
  - fold 表の `strategy` と、`groups` と `times` を確かめたかどうかを `results.json` の `folds` に記録します。
  - `cv_problem` でそれを `[validation]` と照合し、合わない run と記録の無い run を比較対象外にします。
  - アンサンブルの記録（`tools/hill_climb.py:482-499`）には、メンバー全員で一致した値を引き継ぎます。
  - この差分で `SCHEMA_VERSION` を 4 に上げるので、同じ版に入れれば学習し直しは 1 回で済みます。

### 2. `utils/competition.py` が、凍結の対象にも編集前の確認の対象にも入っていない

- **場所**: `utils/evaluator.py:29-38`、`.claude/hooks/protect_paths.py:64-78`、`.claude/hooks/guard_bash.py:121-135`
- **問題**: `cv_problem` が `load_competition()` の結果で判定するようになり、このファイルは比較できるかどうかを左右します（学習前の検査 `utils/runner.py:94` も同じです）。それでも、変更して評価器の `digest` は変わらず、`make verify` も通り、編集前の確認も入りません。
- **影響**: たとえば `[validation] group_col = "patient"` という綴り間違いのエラーを消そうとして、`DEFAULTS` に `group_col` を足したとします。エラーは消えますが、`group_column` は空のままなので group の検査は働きません。group を無視した kfold の CV が「凍結中・比較可能」として残ります。
- **直し方**:
  - `DEFAULT_FILES` に足し、写しのある `.claude/hooks/session_context.py:35-44`、`protect_paths.py:80-93`、`docs/agentic_kaggle.md:57-67` も合わせます。系列が変わるので、未凍結のいまが適しています。
  - 凍結の対象にしない場合も、`ASK_FILES` と `GUARDED` の両方には足してください（一致は `tests/test_guard_bash.py:1095` が確かめています）。

### 3. `[evaluator]` の綴り間違いで、セッション開始時の表示だけが「凍結中」になる

- **場所**: `.claude/hooks/session_context.py:106-109`（対応する検査は `utils/evaluator.py:102-106`）
- **問題**: `files` 以外の項目をエラーにする検査が、同じ判定を写している `evaluator_code` に入っていません。凍結後に `[evaluator]` へ `file = ["a.py"]` と書くと、`make verify` は「変更あり」（終了コード 5）、表示は「凍結中」になります。119 行の docstring と `docs/agentic_kaggle.md:74` は、同じ判定だと書いています。
- **影響**: 学習は `code_digest()` のエラーで止まるので、誤った CV は記録されません。ただし、足したつもりのファイルが凍結から外れていることが、最初に見る表示では分かりません。
- **直し方**: `evaluator_code` でも `files` 以外の項目があれば `ValueError` にします。`tests/test_hooks.py:686-693` の一覧に `'[evaluator]\nfile = ["a.py"]\n'` を足してください。

### 4. `cv.score` が数値でない記録で、`tools.submit` が理由を出さずに落ちる

- **場所**: `tools/submit.py:815` と `595-596`
- **問題**: `preflight` は正しくエラーを返します。しかし、それを表示する 837-841 行より前に `compose_message` が `float(info['cv'])` を呼び、例外で落ちます。`load_results` は `cv.score` の型を確かめません。`save_results` は JSON にできない値を文字列で書く（`utils/artifacts.py:365`）ので、自作ループがテンソルを入れるとこの形になります。
- **影響**: 何も送っていないのに終了コードが 1 になります。36-38 行の説明では、1 は「受け付けられたかは不明」、2 が「提出していない」です。`TODO.md:80` の「例外で落ちずに理由を表示して止まる」にも反します。
- **直し方**: 815-816 行を、エラーで終わる判定（839-841 行）のあとへ移します。`tests/test_submit.py:1284-1300` は `preflight` しか呼んでいないので、dry-run の `main` でも回して終了コード 2 を確かめてください。

## Suggestion

1. **アンサンブルの CV が、メンバーの指定順で変わることがある**（`tools/hill_climb.py:78`）
   - float64 のメンバーが無く、float32 と整数が混ざると、先に並べたほうの正解で採点します。2^24 を超える整数の正解では値が変わります。
   - R2-01 の注記にはありますが、docstring と `docs/agentic_kaggle.md:194` にはありません。float64、整数、float32 の順で選べば解消します。
2. **`test_pred.csv` だけハッシュが無い**（`utils/artifacts.py:355-359`、`tools/hill_climb.py:243-265`）
   - 学習後に書き換わっていてもそのまま混ぜるので、nested の CV とテスト予測が別のモデルのものになりえます。
   - `test_pred.sha256` を記録し、`_load_test_preds` で照合してください。`submission.csv` には同じ検査があります（283-288 行）。
3. **`cv.target_dtype` の null を「型が違う」と扱う**（`utils/artifacts.py:61`）
   - `utils/cv.py:76` は未設定のとき null を書きます。`oof.csv` を残さない自作ループの記録は読み込みで失敗し、「CV を確かめられない」という本来の理由が出ません。
   - `(str, type(None))` にしてください。
4. **`[evaluator]` の書き間違いがトレースバックになるツールがある**
   - `EvaluatorError` は `RuntimeError` なので、`tools/collect_results.py:310`、`tools/hill_climb.py:421`、`tools/push_kaggle.py:132`、`tools/evaluator_lock.py:49` では受け止められません。
   - `CompetitionError` と同じように、理由を表示して終わる形にそろえてください。
5. **fold 表の作成時に、`[validation]` の値と照合していない**（`tools/make_folds.py:51-55`）
   - `group_column` を書いたコンペでも、`--strategy kfold` の表ができます。学習は `utils/runner.py` が止めますが、凍結してから気づくことになります。
   - ここでも `strategy` と `group_column` を比べてください。
6. **`competition.toml` の構文エラーが「未設定」と表示される**（`.claude/hooks/session_context.py:87-94`）
   - 締切と今日の提出数も消え、`docs/agentic_kaggle.md:283` の「その項目だけ『読めません』と出す」と違います。
   - 空として扱うのは、ファイルか `tomllib` が無いときだけにしてください。

## Good

- **CV の確かめ直し**（`tools/collect_results.py:207-312`）: 行数、fold、正解、fold ごとのスコア、`oof.csv` のハッシュまで照合し、台帳・提出・アンサンブルで共用しています。
- **正解の型の復元**（`utils/artifacts.py:206-232`）: float32 の正解を CSV から読み直すと、アンサンブルの RMSE が 4 から 0 に見える不具合を直し、再発防止テストもあります（`tests/test_hill_climb.py:653`）。
- **凍結記録の改ざん検出**（`utils/evaluator.py:265-304`、CI）: 記録の削除と手での書き換えを見つけます。新しいブランチの最初の push も扱えています。
- **提出の直列化**（`tools/submit.py:174-195`、`712`）: 残り枠の確認から記録までをロックし、終了コード 0 だけでは提出済みとみなしません。
- **文字列 group の欠損検出**（`utils/folds.py:139-145`）: 欠損が `"nan"` という group に変わる前に止めます。

## 観点ごとの結果

| 観点 | 結果 |
|---|---|
| リーク、指標、OOF、テストデータ、再現性 | 問題なし |
| 分割 | Warning 1、Suggestion 5 |
| スタッキングとアンサンブル | Suggestion 1、2。nested の重み選びは問題なし |
| 評価器 | Warning 2、3。未凍結なので再凍結は不要 |
| 失敗の扱い | Warning 4、Suggestion 3、4、6 |
| 提出と外部への書き込み、シェルと秘密情報 | dry-run の既定、送信直前の再確認、認証情報の扱いは問題なし |
| 学習と推論の一致 | `kernel/` は差分に無く、読んだ範囲では食い違いなし |
| テスト | 変えた挙動にはテストあり。不足は Warning 1、3、4 に記載 |
| ルール | 確認できない（下記） |

外した検査として見つけたのは、CV を結び付けない `--untracked` の提出で `cv_problem` を省く点です。理由は `docs/agentic_kaggle.md:208` にあり、妥当だと思います。`TODO.md` の 46、60、62〜64、67 行にある既知の制約は、重ねて指摘していません。

## 差分だけでは確認できなかったこと

- kaggle CLI の実際の出力（`Submission ref:` と `Successfully submitted to` の文言。特に `--kernel` での提出）
- 外部データや学習済みモデルの利用が `[rules]` に沿っているか（`competition.toml` が未記入）
- nstack が `[evaluator]` に `files` 以外の項目を書くか（書く場合、今回の変更で学習が止まります）
- Kaggle 上での推論が学習と一致するか
- Claude Code の `onFailure: block` の動作と、Windows でのロック

---

## Review by Claude-2 (sonnet)

# レビュー結果（commit 62a7558）

**Critical はありません。** スコアが黙って信用できなくなる経路は、読んだ範囲では見つかりませんでした。指摘は Warning 1件と Suggestion 4件です。コードを読んだだけのレビューで、テストと lint は実行していません（このセッションには Bash がありません）。ファイルは変更していません。

## Critical

なし。

## Warning

### W1. `[evaluator]` の項目名を間違えても、セッション開始の表示は「凍結中」のまま

**場所**: `.claude/hooks/session_context.py:106-115`（本体側の検査は `utils/evaluator.py:102-106`）

**問題**: `utils/evaluator.py` は `files` 以外の項目を拒否しますが、フック側の写しの `evaluator_code()` にはこの検査がありません。凍結後に `competition/experiment.toml` が次のようになると、判定が割れます。

```toml
[evaluator]
file = ["competition/post.py"]   # files の綴り違い。files = [] と extra = 1 の併記でも同じ
```

- `make verify` は「変更あり」と判定し、学習も `code_digest()` で止まります（`utils/runner.py:161`）。
- セッション開始の表示は、一覧が空だとみなして「凍結中（世代 N）」と出します。

**影響**: 学習が止まるので、汚れた CV は残りません。ただし、最初に読む状態表示が、壊れた設定を正常と伝えます。`docs/agentic_kaggle.md:74` の「同じ判定をする」という説明とも合いません。

**修正**: 一覧の型を確かめた直後に次を足し、`tests/test_hooks.py:686-693` の入力に上の2例を加えます。

```python
if unknown := [key for key in section if key != "files"]:
    raise ValueError(f"{SPEC_FILE} の [evaluator] に、読まない項目があります: {', '.join(unknown)}")
```

## Suggestion

### S1. `cv.score` が壊れた記録だと、不合格の理由を出さずに落ちる

**場所**: `tools/submit.py:500`, `:596`, `:815`

**問題**: `preflight` は正しくエラーを返します。しかし `main` はエラーを表示する前に `compose_message` を呼び、`float(info['cv'])` が `"x"` や `[]` で例外になります。`load_results` は `cv.score` の型を確かめていません。

**影響**: 何も送っていないのに、終了コードが 1 になります。このツールで 1 は「受け付けられたか不明」の意味です（`:36`）。壊れた項目のテスト（`tests/test_submit.py:1284`）は `preflight` しか呼ばないので、この経路を検出できません。

**修正**: `info["cv"]` には数値だけを入れます。あわせて、`cli` フィクスチャで終了コード 2 を確かめるテストを足します。

```python
score = results.get("cv", {}).get("score")
info["cv"] = score if type(score) in (int, float) else ""
```

### S2. 時刻順を確かめていない `train_on="past"` の実行が、比較対象に残る

**場所**: `utils/runner.py:196-197`, `tools/collect_results.py:279-284`, `tools/hill_climb.py:351`

**問題**: fold が時刻順かの確認は、`times` を渡したときだけ走ります。`time_column` を書く前は `times` は任意です。書いたあとの判定は、記録の `train_on == "past"` しか見ません。

**影響**: 手作りの時系列 fold 表が実は時刻順でないと、未来の行で学習した CV が台帳・提出・アンサンブルを通ります。たとえば「行の順＝時刻の順」と思い込んで表を作った場合です。条件がいくつも重なったときに限ります。

**修正**: 時刻順を確認したことを `results.json` の `cv` に記録し、`time_column` があるときはその記録を必須にします。`SCHEMA_VERSION` も上げます。

### S3. CI の凍結検査は、main にもう一度 push すると通ってしまう

**場所**: `.github/workflows/ci.yml:54-55`, `utils/evaluator.py:273-287`

**問題**: push では直前のコミットと比べます。凍結の記録を消す、または手で書き換える push は落ちます。しかし次の無関係な push では、比較元が改変後のコミットになります。削除なら「比較元に記録が無い」、書き換えなら「比較元と同じ」となって通ります。

**影響**: 一度 main に入った改変は、以後の CI では分かりません。`docs/agentic_kaggle.md:73` の「防げないもの」にも書かれていません。

**修正**: 必須チェック付きのブランチ保護で main への直接 push を止め、この限界を docs に書きます。仕組みで塞ぐなら、凍結の記録を変えたコミットを順にすべて照合します。

### S4. 整数ラベルと小数ラベルの実験を混ぜると、指標によっては落ちる

**場所**: `tools/hill_climb.py:75-80`

**問題**: `int64` と `float32` のメンバーが混ざると、正解が `float64` になります。クラス番号を添字に使う指標は `IndexError` になり、`:437` の `except EnsembleError` では受けられません。

**影響**: 例外で落ちるので、誤ったスコアは出ません。

**修正**: 整数型のメンバーがいて、値がすべて整数なら、整数型にそろえます。

## Good

- `cv_problem` が `oof.csv` から CV を計算し直し、ハッシュと fold・正解の fingerprint も照合します。台帳・提出・アンサンブルが同じ関数を使うので、`results.json` の数字だけを直しても通りません。
- 再計算の条件は学習時とそろっています。OOF は `float64` のまま `round_trip` で読み直し、正解は学習時の型に戻しています。
- `competition.toml` の綴り違いを黙って無視しなくなりました。group の欠損は、分割の前に拒否します。
- Kaggle に送るコードから評価器のファイルが欠けると止まります。

## ルールごとの確認結果

| ルール | 結果 |
|---|---|
| リーク | 問題なし。アンサンブルの nested の重みは、fold k 以外（`past` では前の fold だけ）で選んでいます |
| 分割 | S2 のほかは問題なし |
| 指標 | 問題なし。再計算も `competition/metric.py` を使っています |
| OOF | 問題なし。id の重複、行数、fold、正解を照合しています |
| 学習と推論の一致 | 問題なし |
| テストデータ | 問題なし。値や行数の埋め込みはありません |
| スタッキングとアンサンブル | S4 のほかは問題なし |
| 評価器 | 読んだ範囲では、検査を緩める変更はありません。凍結の記録が無いので再凍結は不要です。取り込んだ先では、以前の形式の実行が比較対象外になり、学習し直しが必要です |
| 再現性 | 問題なし |
| 失敗の扱い | W1、S1、S3 |
| 提出と外部への書き込み | 問題なし。dry-run が既定のままで、トークンの表示には確認が入ります |
| 外部データ・学習済みモデル | 該当する変更なし |
| テスト | W1 と S1 の経路にテストがありません |

## 確認できなかったこと

- テスト、lint、ガード用のコマンド一覧の実行。`guard_bash.py` は変更した挙動を読んだだけで、回避の手口は試していません。
- GitHub 上での CI の実際の挙動。
- nstack が作る `experiment.toml` の `[evaluator]` に、`files` 以外の項目があるか。あれば、今回の拒否で学習が止まります。
- 既知の未修正点として、`[evaluator] files` に書いた `output/` 配下のファイルは守られません（`TODO.md:62`、R2-20）。今回の指摘には数えていません。

---

## Review by Codex-1 (gpt-6.3-astra)

# コードレビュー

対象コミット `62a7558`（`37e620b..5322ff3` の変更）

**判定は修正後の再レビューを推奨します。** Critical 3件を確認しました。特に、予測値が全く変わらないのにアンサンブルの RMSE が 1.0 から 0.0 に改善し、比較可能な結果として保存される問題は、合成データで再現できています。

## Critical

### C1. アンサンブルの指定順によって正解が変わり、架空の CV 改善が発生する

**該当箇所** `tools/hill_climb.py:69–80,113–142`、`utils/artifacts.py:245–258`

`target_fingerprint()` は数値を float32 に丸めて比較します。一方、`_common_target()` は float64 のメンバーがなければ、先に指定されたメンバーの正解を採用します。

以下の4行・2 foldの合成データで再現しました。

| メンバー | 正解の型 | 保存された正解 | 予測値 | 単体 RMSE |
|---|---|---:|---:|---:|
| A | int64 | 100000001 | 100000000 | 1.0 |
| B | float32 | 100000000 | 99999999 | 1.0 |

| 指定順 | アンサンブル予測 | nested RMSE | comparable | 再採点 |
|---|---:|---:|---|---|
| A → B | 100000000 | 1.0 | true | 合格 |
| B → A | 100000000 | **0.0** | true | 合格 |

両方とも同じ系列に入りました。予測能力の改善がなくても、台帳上で最高スコアを更新できます。

**修正案**

- ID ごとに対応づけた、丸める前の正解を採点の基準として固定する。
- float32 の fingerprint 一致だけで正解の同一性を確定しない。
- 正解の差を安全に解消できない組み合わせは比較対象外にする。
- 上記データでメンバーの指定順を反転する回帰テストを追加する。

### C2. 時刻列を設定する前の未来リークを含む実験が、再採点・提出検査を通る

**該当箇所** `tools/collect_results.py:279–284`、`tools/hill_climb.py:350–359`、`utils/runner.py:109–119,196–197`、`tests/test_collect_results.py:773–784`

追加された検査は `train_on == "past"` を確認しています。しかし、`past` が保証するのは fold 番号の大小関係です。実際の時刻順の検査は `times` を渡した場合だけ行われます。

以下の条件で `run_experiment()` を使って再現しました。

```python
folds = [-1, 0, 1, 1]
times = [10, 1, 2, 3]
train_on = "past"
```

fold 0 の検証時刻は 1 ですが、学習側に時刻 10 が入ります。

| 検査 | 結果 |
|---|---|
| `time_column` 設定前、`times` なしで実行 | 完了 |
| 設定後に同じ分割を新規実行 | FoldError |
| 設定後に古い結果を `cv_problem()` で再検査 | **合格** |
| 古い結果の提出事前検査 | **合格** |

追加テストも `train_on` の記録を `"past"` に変更するだけで合格を期待しており、この問題を検出できません。

**修正案**

`results.json` に、時刻順の検査実施有無、対象列、ID と時刻の fingerprint を保存してください。時系列コンペでは、現在の検証条件と一致する記録がない実験を、再検証または再学習まで比較・提出対象外にします。

同様に、後から追加された `group_column` や `strategy` に対する過去の実験の扱いも確認が必要です。

### C3. アンサンブルが使用した OOF と、検証した OOF が別の実行になり得る

**該当箇所** `tools/hill_climb.py:93–114,338–359,400–425`、`tools/collect_results.py:291–304`

`load_runs()` で予測値を読み込んだ後、`member_facts()` と `cv_problem()` がディスク上の成果物を再度読み込みます。

この間に同じ run が再実行されると、先に読み込んだ予測値を、再実行後の `results.json` と OOF で検証することになります。

読み込みの途中で成果物を差し替える合成テストで再現しました。

| 項目 | RMSE | comparable |
|---|---:|---|
| 読み込み時の A（debug） | 0.0 | false |
| 再実行後の A | 1.0 | true |
| B | 2.0 | true |
| 保存されたアンサンブル | **0.0** | **true** |

アンサンブル自身の再採点も合格しました。新しい SHA-256 検査では、この実行の取り違えを防げません。

**修正案**

- 各メンバーの `results.json` と OOF を一度だけ読み込み、実際に使用する内容のハッシュを検証する。
- `member_facts()` に検証済みの記録と配列を渡す。
- 保存するメンバー情報に、使用した OOF のハッシュを残す。
- 読み込み途中で run が更新される回帰テストを追加する。

## Warning

### W1. ref のない提出が、直前の別の提出に誤って統合される

**該当箇所** `tools/submit.py:228–245,683–694,720–722`、`tools/check_submission.py:96–118`

送信開始時に記録する `seen` は ref の集合だけです。以下の順序で誤統合が発生します。

1. 20秒前に同じメッセージで提出し、ref が空の行が残る。
2. 今回の提出を開始する。
3. `make lb` が前回の行に ref `100` と LB を補う。
4. 今回の提出も受理されるが、ref は出力されない。

再現テストでは、今回の提出が ref `100` に統合され、2回の提出が台帳上で1回になりました。前回の LB も残ります。

提出枠の過少計上と、別モデルへの LB の紐付けが起きます。

**修正案** ref が空の行も含めて送信前の行を識別できるようにし、既存行への ref 補完を新規提出として扱わないでください。対応を確定できない場合は別行で記録します。

### W2. 成果物が消えた実験は、新しい CV 検査を受けずにベストとして残る

**該当箇所** `tools/collect_results.py:322–344,392–399,438–474`

`scan_results()` は成果物が存在する実験だけを検査します。`merge()` はスキャンされなかった既存行の `comparable=yes` を維持します。

そのため、`output/` が存在しない clone 直後の環境では、旧 schema の実験や、`time_column` 設定前の `train_on=rest` の実験がベストとして残り得ます。

**修正案** 台帳の行と手書きメモは保存し、現在の成果物から検証できない行には「未検証」の状態を付けてベスト選択から除外してください。少なくとも現在の `[validation]` との照合は全行に適用する必要があります。

### W3. `comparable` と実験状態の矛盾を検出していない

**該当箇所** `utils/artifacts.py:369–389`、`tools/collect_results.py:214–217`、`tools/submit.py:501–521`、`tests/test_submit.py:584–587`

`load_results()` は項目の型を検査しますが、項目間の整合性までは確認しません。

全 fold の debug 実験について、`comparable` だけを `true` に変更したところ、次の状態で再採点・提出検査・アンサンブルのメンバー検査をすべて通りました。

```json
{
  "debug": true,
  "comparable": true,
  "not_comparable_reasons": ["debug 実行"]
}
```

さらに変更されたテストは、`evaluator.status="changed"` でも理由欄に debug だけが書かれていれば、`--allow-partial` で通すことを期待しています。

**修正案** `debug`、使用 fold、行数、評価器状態から必須の比較除外理由を再構築し、記録と矛盾した場合は拒否してください。`--allow-partial` の適用前にも同じ検査が必要です。

### W4. 削除された凍結対象を含まないコード Dataset が作成できる

**該当箇所** `tools/push_kaggle.py:130–133`、`utils/evaluator.py:95–109`、`kernel/inference.py:380–389`

追加された `missing` の検査対象が次の条件で絞られています。

```python
if (root / rel).is_file() and rel not in shipped
```

ローカルから既に消えているファイルは検査されません。また、現在のファイル一覧だけを参照するため、凍結記録にある未生成の fold 表も検出できません。

推論側では fold 表がない場合に再生成する経路があり、学習時と異なる分割になる可能性があります。

**修正案** 凍結記録と、対象 run が使用した fold 表・設定・評価コードを最終送信一覧と突き合わせてください。必要なファイルが存在しない場合はファイル名を示して停止します。

### W5. `output/` に明示的に追加した評価器が、凍結対象の増減検査から外れる

**該当箇所** `utils/evaluator.py:41,115,128,205–212`、`.claude/hooks/session_context.py:115,137–138`

`GENERATED_PREFIX = "output/"` に一致するすべてのファイルが、評価器の digest と対象増減の検査から除外されます。

例えば `[evaluator] files = ["output/helper.py"]` という明示的な指定を追加しても、凍結状態が維持されます。評価に使う補助コードが変わっても同じ系列として扱われる原因になります。

**修正案** 例外を自動収集する `output/folds/*.csv` に限定するか、`output/` 内の任意ファイルを追加指定できないようにしてください。

### W6. 別コンペの LB を除去する処理が、同じ数値の LB を区別できない

**該当箇所** `tools/collect_results.py:364–367,393–406,426–434`

既存 LB の出どころを `(exp, run, public_lb)` だけで判別し、現在のコンペに同じ LB があれば残しています。

以下の条件で、別モデルの LB が残ることを確認しました。

- 現在の実験の CV は `0.5`
- 既存台帳の別コンペ由来の LB は `0.1`
- 現在のコンペへの提出は CV `0.3`、LB `0.1`

結果として、CV `0.5` に LB `0.1` が残り、誤った Gap `-0.4` が生成されます。

**修正案** LB の出典として competition、ref、提出時 CV を保持し、現在の実験と一致する提出だけを引き継いでください。手入力した LB も区別できる形が望ましいです。

### W7. 壊れた `cv.score` により提出 CLI が事前検査結果を表示する前に落ちる

**該当箇所** `tools/submit.py:500,595–596,815,839–841`、`tests/test_submit.py:1282–1300`

`cv.score` が `"x"` や `[]` の場合、`preflight()` はエラーを追加しますが、その後の `compose_message()` が先に `float()` を実行して例外になります。

提出していないことを示す終了コード 2 と理由が表示されません。追加された破損テストは `preflight()` までしか検査していないため、この経路を検出できません。

**修正案** エラー判定を通過した後に `compose_message()` を呼び、`CliRunner` でも破損した各種スコアについて終了コード 2 と未送信を確認してください。

### W8. 自律ループの再確認後にも、送信までにロック待ちが発生する

**該当箇所** `tools/submit.py:683–685,705–706,859–860`、`tools/loop_guard.py:223–241`

追加されたループ状態の再確認後、`send_and_record()` が提出台帳のロックを取得します。この待機中にループが始まっても、そのまま送信に進みます。

**修正案** 台帳読み込み後にも確認し、さらにループ開始と送信開始が競合しないよう、両者に共通の排他制御を設けてください。

## Suggestion

| 該当箇所 | 指摘と修正案 |
|---|---|
| `tools/hill_climb.py:78–80` | `np.result_type("int64", "uint64")` は float64 になります。整数ラベルを添字に使う指標が落ちるため、実際の値域を確認して整数型を選択するか、表現できない組み合わせを明示的に拒否してください。 |
| `.claude/hooks/session_context.py:106–110` | `[evaluator]` の未知のキーを検査していません。`utils/evaluator.py:102–106` が変更ありと判定する設定でも、開始時表示は凍結中になります。未知キーの検査を共通化してください。 |
| `.claude/hooks/session_context.py:410–417` | フックの自己点検が常に `tools[0]` の入力を使用しています。Bash だけ正常で MCP の判定が壊れている場合を検出できません。ツールごとの入力を用意し、コマンドとツール名の組で結果を保存してください。 |
| `.claude/hooks/session_context.py:378–390` | 開始・再開・圧縮のたびに登録コマンド全体を `shell=True` で実行します。自己点検による副作用を避けるため、対応する起動形式を検証し、想定外の登録は警告する設計が安全です。 |
| `utils/evaluator.py:288–297` | 再凍結の世代増加幅と追加履歴数の一致を確認していません。世代 1 から 3 へ履歴1件だけ追加しても通ります。追加履歴の世代連続性と各理由を検査してください。 |
| `tools/check_submission.py:205–209`、`tools/upload_model.py:85–92` | コンペ名を引数で指定した採点確認とモデルアップロードでは、設定の綴り検査が実行されません。`docs/agentic_kaggle.md:51` の説明と挙動を一致させてください。 |

## Good

以下の変更については、確認した範囲で問題を認めませんでした。

- **グループ分割** — `utils/folds.py:99,139–155`  
  NumPy による文字列化の前に欠損を検出する修正は妥当です。既存 fold の再利用時と `-1` を含むグループ重複検査も維持されています。
- **OOF・指標** — `tools/collect_results.py:207–231,234–309`  
  ID、行数、fold、正解、予測値の有限性を検査し、共通の `competition.metric` で全体および fold 別の再採点を行っています。保存後の予測入れ替えを SHA-256 で検出する改善も有効です。
- **時系列アンサンブルの重み選択** — `tools/hill_climb.py:229–240`  
  正しく時系列分割されたメンバーでは、対象 fold より前の fold だけで重みを選び、最初の fold は等重みになります。
- **提出形式・外部送信** — `tools/submit.py:470–486,839–846`、`tools/push_kaggle.py:243–246`  
  sample_submission の検査と dry-run 既定が維持されています。形式検査を省略した記録を残す変更も適切です。
- **認証情報** — `.claude/hooks/guard_bash.py:1303–1310,1396–1401`  
  トークン表示の確認追加と、日本語に隣接したコマンドの検出改善を確認しました。差分に実際の認証情報の埋め込みは見当たりません。
- **再現性** — `utils/artifacts.py:324–329,342–359`  
  学習開始時の評価器 digest を維持する修正と、OOF ハッシュの記録追加は適切です。モデル seed と fold seed の混同を新たに発生させる変更もありません。

## 検証結果と確認できなかったこと

| 検証項目 | 結果 |
|---|---|
| 読み取り専用で実行可能な pytest | **248 passed、735 deselected、EXIT=0** |
| Bash ガードのコマンド集 | 428件の期待判定と一致 |
| Critical 3件の合成データによる再現 | すべて再現 |
| `evaluator_lock verify --base HEAD^` | 未凍結・世代 0、EXIT=0 |
| 実際の Kaggle 提出・アップロード | 実行なし |

一時ファイルを必要とするテストの実行は、読み取り専用環境での権限申請が自動承認処理に拒否されました。返された理由は `approval request failed` です。全テスト、実ファイルを使った並行実行、GitHub Actions は未検証です。今回の結果は Codex による個別レビューです。

また、以下は差分だけでは判断できません。

- 実データでの患者・ユーザー・時系列の重複、および特徴量生成・early stopping のリーク。
- 実モデルの学習と Kaggle 推論での特徴量、欠損、カテゴリ処理の一致。
- 外部データ・学習済みモデルの利用規約への適合。`competition/competition.toml:37–41` は未設定です。
- 本番リポジトリでの評価器変更理由と再凍結履歴。レビュー対象環境には凍結記録がありません。
- 通常の `train_on="rest"` に残る間接的な楽観バイアス。`docs/agentic_kaggle.md:191` に記載された既知の制約です。

**最優先は C1〜C3 の回帰テスト追加と修正です。** 現状では、保存済み CV の再採点に合格しても、正解の選択、時系列の妥当性、使用した OOF の実行元まで保証できません。

---

## Review by Codex-2 (gpt-6.2-sol)

`62a7558` をレビューしました。比較可能な CV として残る問題が3件あります。時系列の検査漏れと、アンサンブルの引数順による CV の変化は、合成データで再現しました。

## Critical

- **時刻順を検証していない過去の run が、時系列コンペでも比較・提出に使えます。** `cv_problem` は `train_on="past"` を確認しますが、時刻順の検査を実施した記録は求めません。時刻列を設定する前に `times` を渡さず、最新行を `fold=-1` に置いた run は、全 fold の学習に未来行を使っていても検査を通りました。時刻列と照合した fold 表の fingerprint を検査成功時に保存し、時系列コンペではその記録を集計・提出・アンサンブルで必須にしてください。[tools/collect_results.py:279](tools/collect_results.py:279) · [utils/runner.py:196](utils/runner.py:196)
- **異なる正解を混ぜると、メンバーの指定順だけでアンサンブルの CV が変わります。** `float64` の正解 `100000000` と `100000001` は `float32` に丸めると同じ fingerprint になります。両メンバーの予測を `100000000` に固定すると、指定順を逆にしただけで nested RMSE が `0` から `1` に変わりました。同じ型の正解は ID 整列後に値を厳密に照合し、異なる浮動小数点型は高精度側からの型変換で一致を確認してください。整数同士の型統一も、`int64` と `uint64` の組み合わせで `float64` へ昇格するため、値を保持できる整数型を明示的に選ぶ必要があります。[tools/hill_climb.py:69](tools/hill_climb.py:69) · [tools/hill_climb.py:113](tools/hill_climb.py:113)
- **既知のリークがある `rest` の nested CV が、引き続き台帳のベスト候補になります。** 外側 fold のスコアを測るとき、重み選びに使う他 fold の OOF は、外側 fold の正解で学習したモデルが生成しています。今回の文書にも小標本で RMSE が 3.6% 楽観的になった実測があり、実装はその値を比較用 CV として保存します。外側 fold ごとにその fold を除いてベースモデルの内側 OOF を作るか、現行の値を診断用として保存し、順位付けから外してください。[tools/hill_climb.py:231](tools/hill_climb.py:231) · [tools/hill_climb.py:470](tools/hill_climb.py:470) · [docs/agentic_kaggle.md:191](docs/agentic_kaggle.md:191)

## Warning

- **ref が返らない提出を、直前の別の提出に誤って統合します。** 同じメッセージの30秒前の提出を `make lb` が送信中に初めて補うと、その古い ref と LB が今回のファイルに紐づき、台帳は2件を1件と数えます。`--wait` も古い ref を追います。送信ごとに一意な識別子をメッセージに持たせて照合し、識別できない場合は ref なしの行として残してください。[tools/submit.py:228](tools/submit.py:228) · [tools/submit.py:876](tools/submit.py:876)
- **別コンペと偶然同じ値の手入力 LB が消えます。** 実験名・run 名・LB の数値だけで出所を推定するため、別コンペの提出時 CV が違う場合でも、手入力した LB と Gap が集計で消えることを再現しました。自動転記時にコンペと ref を保存し、出所を確認できる行だけ自動で除去してください。[tools/collect_results.py:364](tools/collect_results.py:364) · [tools/collect_results.py:393](tools/collect_results.py:393)
- **OOF の採点とハッシュ照合が別々の読み込みです。** 同じ run を再実行する途中で集計やアンサンブルを始めると、読み込んだ予測と照合したファイルが別の版になり得ます。アンサンブルはメンバー読み込み後に検証で再読込します。ハッシュを照合した同じバイト列から ID・正解・予測を読み、検証済みの配列をアンサンブルまで渡してください。[tools/collect_results.py:291](tools/collect_results.py:291) · [tools/hill_climb.py:400](tools/hill_climb.py:400)
- **セッション開始時の自己点検が MCP の判定動作を確認していません。** 全ツールに対して `tools[0]` の入力で起動し、結果をコマンド文字列だけで再利用します。Bash で確認を返し、MCP では返さないフックも「有効」と表示されます。ツールごとに実際の入力形式で点検し、Bash が成功して MCP だけ失敗するケースを回帰テストに追加してください。[.claude/hooks/session_context.py:410](.claude/hooks/session_context.py:410)

## Suggestion

- **評価器設定の検証を共用してください。** `verify` は `[evaluator]` 内の未知キーを拒否しますが、セッション表示は無視するため、`files` の綴り違いがあってもファイル一覧が変わらなければ「凍結中」と表示します。標準ライブラリだけで動く一覧の読み込み処理を共用し、両方の判定をテストしてください。[.claude/hooks/session_context.py:106](.claude/hooks/session_context.py:106) · [utils/evaluator.py:98](utils/evaluator.py:98)

## Good

- 公式指標の呼び出し、OOF の ID・行数・fold の照合、debug・一部 fold の既定の提出拒否、提出・送信の dry-run 既定、提出形式の照合を確認しました。指標本体、seed の扱い、学習・推論のパイプラインに差分はなく、前処理のリークやテストデータの埋め込みを新たに導入する変更は見当たりませんでした。レビュー対象のチェックアウトに凍結記録はありません。
- 指標・CV・一部の回帰テストは **41件合格**しました。一時ファイルを使うテストは追加実行の承認要求が失敗したため未実行です。実データの分割・前処理、外部データや学習済みモデルの利用条件、実際の Kaggle CLI・GitHub Actions・Claude Code での動作は未確認です。今回は `review4` の個別レビューとして実施しました。

---

## Review by CodeRabbit

_CodeRabbit skipped: `cr` CLI not installed (`curl -fsSL https://cli.coderabbit.ai/install.sh | sh`)._

---

_Generated by review4 skill_
