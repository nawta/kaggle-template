# Code Review Results (5-Reviewer Parallel Review)

**Scope**: last-commit (effective: last-commit)
**Reviewers**: Claude-1=opus, Claude-2=sonnet (effort=max) / Codex-1=gpt-6.3-astra, Codex-2=gpt-6.2-sol (reasoning=xhigh) / CodeRabbit
**Logs**: <一時フォルダ>/logs

---

## Review by Claude-1 (opus)

# コードレビュー: `614cfb6`（kaggle_kb のツールと指示書の変更）

Critical はありません。変更は 9 ファイルで、評価器・fold・指標・OOF・学習・推論・提出のコードには触れておらず、CV スコアを直接変えるものはありません。影響を受けるのは、このデータベースから立てる仮説の信頼度です。

Warning は 4 件です。今のデータに実害があるのは 1 件目だけで、残り 3 件は検査の穴です。

このセッションにはシェルが無いため、pytest・ruff・`validate`・`index --check` は実行していません。以下はコードと全レコードを読み、文字列検索で確かめた結果です。

## Critical

なし。

## Warning

### 1. 照合で否定された主張が、最初に表示される `what_separated_top` に残っている

- **場所:** `survey/kaggle_kb/VERIFY_BRIEF.md:42`、`tools/kaggle_kb.py:967`（`similar`）、`:987`（`show`）、`:1108`（`INDEX.md`）
- **内容:** 手順 6 は「Leave the rest of the record untouched」と指示しています。そのため insight を直しても、コンペ単位の要約は古いまま残ります。ツールはこの要約を、照合の対象外だと示さずに表示します。実例は 2 件です。
  - `competitions/birdclef-2024.json:26` は「Most gold teams」が「soft labels, mixing, several rounds」を使ったと書いています。照合では soft labels と several rounds は rank 2 だけと訂正済みです（`verification/birdclef-2024.json:57`）。
  - `competitions/ventilator-pressure-prediction.json:15` には「unmodified public notebook」が残っています。照合では i1 からこの語を外しています（`verification/ventilator-pressure-prediction.json:57`）。
- **範囲:** 45 件中 11 件の照合記録には、この要約の訂正があります。残り 34 件のうち 7 件を突き合わせて、上の 2 件が見つかりました。27 件は未確認です。
- **影響:** `/kaggle-kb` はこの文も材料にして仮説を立てます。否定済みの一般化に、実験の時間を使うことになります。
- **直し方:**
  - 手順 6 に「訂正した主張が `what_separated_top`・`baseline`・`leaderboard_note`・`solutions[]` にもあれば同じように直し、`corrections` に書く」を足す。
  - 訂正で主張が狭まったら、その insight を引用する定石も報告させる。今の `VERIFY_BRIEF.md:52` は、`unsupported` と削除の場合しか対象にしていない。
  - `similar`・`show`・`INDEX.md` の説明に「この要約は照合の対象外」と出し、`docs/kaggle_kb.md` の「既知の限界」にも書く。
  - 上の 2 件を直し、残り 27 件を確かめる。

### 2. `primary` の検査が、対照として読んだ下位チームのページだけで通る

- **場所:** `tools/kaggle_kb.py:261-277`
- **内容:** `read_from_a_team` は全チームの取得済みページを集めます。引用したページが `ranks` のチームのものかは見ていません。
  - 上位の writeup が検索要約だけで、下位の writeup だけを取得できた insight も `primary` で通ります。
  - `taxonomy.json:157-158` の定義では、別のチームによる説明は `secondary` です。
  - `tests/test_kaggle_kb.py:194-196` と `:575-587` は、rank 1 の主張を rank 2 のページだけで支える `primary` が終了コード 0 で通ることを示しています。
- **影響:** 読んでいない出典に基づく主張が「一次情報」と表示されます。今は 316 件すべてが `primary` なので、誤りが混じってもこの表示では見分けられません。
- **現状:** 該当なし。`ranks` に挙がるチームは、どれも最初の出典が取得済みです。
- **直し方:** insight ごとに、そのチームのページだけを集めます。

  ```python
  own_pages = {
      source["url"]
      for solution in rec["solutions"]
      if not insight["ranks"] or solution["rank"] in insight["ranks"]
      for source in solution["sources"]
      if source["access"] == "fetched" and source["kind"] not in NOT_WRITTEN_BY_A_TEAM
  }
  ```

  拒否を確かめるテストを足し、`_cite_another_team` は `evidence_level` も `secondary` に変える形に直します。

### 3. `unsupported` の insight を少し編集すると、それを引用する定石がまた通る

- **場所:** `tools/kaggle_kb.py:512`、`:401`
- **内容:** 定石の検査は、今の判定が `unsupported` かどうかだけを見ます。insight を編集すると、タグを 1 つ足しただけでも判定は `stale` に変わります。すると `validate` は「stale verdict」と表示するだけで、終了コード 0 で終わります。`tests/test_kaggle_kb.py:751-759` は編集後を試していません。
- **影響:** 出典に無いと判定された主張が、再照合なしで定石の根拠に戻ります。`docs/kaggle_kb.md:76` は、これを `validate` が防ぐものに挙げています。
- **現状:** `unsupported` は 0 件なので、実害はありません。
- **直し方:** 照合時の判定で比べます。

  ```python
  elif kb.verifications.get(insight_id, {}).get("verdict_when_checked") == "unsupported":
  ```

  編集後も拒否されることを確かめるテストを足します。定石の `support:` 行に各 insight の判定を並べると、読み手も気づけます。

### 4. `lower_rank_writeup` の警告が、`ranks` が 2 つ以上だと出ない

- **場所:** `tools/kaggle_kb.py:311-317`
- **内容:** 直前の検査が、`ranks` の順位をすべて `solutions` に要求します。そのため `ranks` が 2 つ以上なら、最上位より下の順位が必ず記録にあり、`rank <= min(ranks)` は全件では成り立ちません。たとえば解法が rank 1 と 2 だけで `ranks: [1, 2]` なら、下位の解法が無くても警告は出ません。対象の insight 165 件のうち 158 件がこの形です。
- **影響:** 下位チームの writeup が無いのに「それに基づく対照」と書いたレコードを見逃します。
- **現状:** 45 レコードの順位を突き合わせました。下の条件に直しても、新しい警告は出ません。
- **直し方:**

  ```python
  if all(rank and (rank in ranks or rank < min(ranks)) for rank in recorded):
  ```

  `ranks: [1, 2]` のテストを足し、警告文、`docs/kaggle_kb.md:50`、`SURVEY_BRIEF.md:79` の説明も合わせます。

## Suggestion

1. **読めない一覧で全コマンドが落ちる**（`tools/kaggle_kb.py:540`）。`queue/*.jsonl` が UTF-8 でないと、`search` も traceback で止まります。`read_record` と同じく `(OSError, ValueError)` を `kb.errors` に入れてください。`splitlines()` は JSON 文字列の中の U+2028 でも行を割るので、`split("\n")` が安全です。
2. **「出典を読めなかった」が照合済みに数えられる**（`:1090`、`:770`）。`unverifiable` も `INDEX.md` の分母に入り、「checked … against their sources」と説明されます。今は 0 件ですが、分母から除いてください。`:877` の「verified competitions」も、実際は照合ファイルの数です。
3. **上書きが途中で切れると元の内容を失う**（`:911`、`:1124`）。同じフォルダに一意な名前の一時ファイルを書き、`os.replace` で置き換えてください。名前は `*.json` 以外にします。
4. **macOS の `.DS_Store` でテストが落ちる**（`tests/test_kaggle_kb.py:1228-1229`）。`.` で始まる名前を除いてください。`.gitignore` にも入っていません。
5. **`seal` の説明が実際より強い**（`docs/kaggle_kb.md:87`）。`content_hash` が無い初回は、今の文面をそのまま結び付けるだけです（`tools/kaggle_kb.py:901`）。判定を書いてから初回の `seal` までの編集は検出できない、と書いてください。
6. **差分の外の古い記録**。`TODO.md:9` と `:85` は第 1 波（22 コンペ）のままです。`logs/Log_2026-12-28.md:247` が指す節「記録の点検と、そのあとの作業」は、ファイルにありません。

## Good

- 判定を文面のハッシュに結び付け、`seal` は古くなった判定を付け直しません。編集後の insight は `--verified` から外れます。
- 判定の `url` を insight の引用と照合するので、どのページに基づくか分からない `supported` は通りません。
- `--brief` と `similar` の 1 行表示にも、根拠の強さと判定が付きます。
- 同点の並びが決定的です。日本語だけの検索語、壊れた `taxonomy.json`、一覧の無い `queue` は、成功に見せずエラーになります。
- スキルは仮説にする前に `[rules]`・リーク・棄却済みの案を確かめさせ、「未承認」で止めます。
- `docs/kaggle_kb.md:84` の件数（316 件中 306 件を照合、`supported` 90、`partial` 216、`unsupported` 0）は、レコードを数えた結果と一致しました。

## 観点ごとの結果

| 観点 | 結果 |
|---|---|
| リーク、分割、指標、OOF、学習と推論の一致、テストデータ、アンサンブル | 該当コードの変更なし。問題なし |
| 評価器 | 凍結対象のファイルに変更なし。問題なし |
| 再現性 | 検索順と `INDEX.md` の生成は決定的。問題なし |
| 失敗の扱い | Warning 2〜4、Suggestion 1〜3 |
| 提出と外部への書き込み | 通信も外部コマンドの実行もなし。書くのは `INDEX.md` と、`seal` に渡した照合ファイルだけ。秘密情報なし |
| ルール | スキルに確認手順あり。`competition.toml` の `external_data` と `pretrained_models` は空欄（コンペ未設定） |
| テスト | 変更の大半に CLI 経由のテストあり。不足は Warning 2〜4 と Suggestion 1 |

## 確認できなかったこと

- テスト、lint、`validate`、`index --check` の実行結果。
- Python 3.9 での動作。構文は読んで確かめましたが、CI は 3.13 だけです。
- insight と判定が、外部の writeup の原文と合っているか。
- Warning 2 の直しで、既存レコードが新たに拒否されないか。`ranks` が 1 つの 31 件は通ることを確かめました。残りは `validate` で確かめてください。

---

## Review by Claude-2 (sonnet)

Critical はありません。直す価値があるのは Warning の2件です。差分は知識ベースのツール・指示書・文書・テストだけで、評価器、fold、指標、学習と推論のコードには触れていません。

このセッションでは Bash が使えないため、テスト、ruff、`validate`、`index --check` は実行していません。以下はコードと実データを読んで確認した結果です。

## Critical

なし。

## Warning

### W1. `unsupported` による定石の禁止が、insight を編集すると外れる
- **場所**: `tools/kaggle_kb.py:512`（`:401` の `stale` への置き換えと組み合わさる）
- **問題**: 定石が拒否されるのは、現在の判定が `unsupported` のときだけです。照合後に insight を編集すると判定は `stale` になります。タグを1つ足すだけで、その insight を引用した pattern が `validate` を通ります（終了コードは 0 で、`stale verdict:` の行が出るだけです）。
- **影響**: 出典に無いと判定された主張が、再照合なしで定石の根拠になり、そこから立てる仮説が信用できなくなります。現時点の `unsupported` は 0 件なので、今のデータに影響はありません。
- **修正**: 照合時の判定を見ます。新しい判定を書いて `seal` すれば、禁止は外れます。
  ```python
  elif kb.verifications.get(insight_id, {}).get("verdict_when_checked") == "unsupported":
  ```
  「`unsupported` を seal → タグを編集 → `validate` は 1 のまま」というテストも足してください。

### W2. README のツリー検査が、隠しファイルがあるだけで落ちる
- **場所**: `tests/test_kaggle_kb.py:1228-1229`
- **問題**: `iterdir()` は `.DS_Store` やエディタのスワップファイルも返します。macOS の Finder で `survey/kaggle_kb/` や `queue/` を開くと、README に無い名前が増えることがあり、テストが失敗します。
- **影響**: コードを変えていないのに `make check` が落ちます。スコアには影響しません。
- **修正**: 2つの内包表記の両方に `if not path.name.startswith(".")` を足します。

## Suggestion

### S1. `primary` が、`ranks` に挙げたチームと結び付いていない
- **場所**: `tools/kaggle_kb.py:261-277`
- **問題**: `ranks: [1]` の insight が、1位の writeup（`search_summary`）と40位の writeup（`fetched`）を引用していると、`primary` として通ります。上位の主張は要約しか読んでいないのに、`--min-evidence primary` に含まれます。
- **修正案**: `ranks` があるときは、その順位のチームの取得済み出典を1つ以上求めます。今の実装は指示書の文言どおりなので、直すなら `SURVEY_BRIEF.md` も一緒に直します。既存レコードがこの条件を満たすかは確かめていません。
- **関連**: `docs/kaggle_kb.md:36` の「チームが書いたものかどうかで決める」は言い過ぎです。第三者の `blog` でも、`solutions[].sources` に置けば数えられます。

### S2. 判定の表示で情報が欠ける
- `tools/kaggle_kb.py:803`: 判定の根拠にしたページ（`verification["url"]`）が本文出力に出ないので、evidence が複数あるとどれを読んだのか分かりません。`stale` のときは、編集前の本文へのメモが注記なしで表示されます。
- `tools/kaggle_kb.py:954`: `similar --json` は `verdict` だけで `covers` がありません。`supported` が insight 全体の照合に読めます。
- `tools/kaggle_kb.py:1081-1093`: `INDEX.md` の a/b の b には、出典を読めなかった `unverifiable` も入ります。説明は「出典と照合した」となっています（現在は 0 件）。

### S3. `--slug` の大文字小文字が違うと、誤ったエラーになる
- **場所**: `tools/kaggle_kb.py:1275`
- **問題**: macOS の既定のファイルシステムは大文字小文字を区別しません。`--slug lanl-earthquake-prediction` は `exists()` が真になり、「is invalid. Run: … validate」と表示されます。`validate` は問題を出さないので、原因が分かりません。
- **修正**: `competitions/*.json` の stem の集合に含まれるかで判定します。

### S4. `VERIFY_BRIEF.md` に、出典を足すときの手順が足りない
- **場所**: `survey/kaggle_kb/VERIFY_BRIEF.md:40-42`
- **問題**: 「読んだページが `evidence` に無ければ足す」とありますが、`sources` への追加と `survey.sources_fetched` の更新も必要です。手順6の「ほかは変えない」とも食い違います。
- **修正**: この2点の更新を1文で足します。

### S5. テストの穴
- `validate <パス>` を指定したときの `stale verdict:` 行（`tools/kaggle_kb.py:879-883`）はテストがありません。照合エージェントの合否はこの行に依存します。
- Python 3.9 の互換テストは、CI（3.13 のみ）では skip されます。README が 3.9 以降を約束するなら、CI で 3.9 でも `validate` を動かすと確実です。

## Good

- `seal` と `content_hash` により、照合後に書き換えた insight は `--verified` から外れます。`stale` の判定を `seal` し直せない点も適切です。
- `supported` の判定には、insight が引用しているページが必須になりました。
- `evidence_level_order` と `math.fsum` により、`--min-evidence` と検索順位が、キーの並びや実行ごとの差に左右されなくなりました。
- 仮説にする前に `[rules]`、`leak_exploitation`、棄却済みの案を確認する手順が入り、ガードレール 5・9 に沿っています。
- `docs/kaggle_kb.md` の件数は実データと一致しました（316 insight、照合 306 件、`supported` 90、`partial` 216、未照合は 6 コンペの 10 件）。

## レビュー観点の確認状況

| 観点 | 結果 |
|---|---|
| リーク、分割、指標、OOF、学習と推論の一致、テストデータ、アンサンブル、評価器 | 差分に該当するコードの変更はありません |
| 再現性、失敗の扱い | 上の指摘以外に問題は見つかりませんでした |
| 提出と外部への書き込み、秘密情報 | ツールは通信せず、書くのは `INDEX.md` と判定ファイルだけです |
| ルール（外部データ） | SKILL の追加内容は `competition.toml` の `[rules]` と整合しています |
| テスト | 変えた挙動の大半にテストがあります。不足は S5 のとおりです |

**確認できなかったこと**
- テスト、lint、`validate` の実行結果。
- 現在 `stale` の判定があるか（ハッシュの再計算が必要です。`INDEX.md` 上は 0 件です）。
- レコードの内容が出典と合っているか。

---

## Review by Codex-1 (gpt-6.3-astra)

# コードレビュー

対象コミット `614cfb6` ／ 変更9ファイル

**Critical 0件、Warning 5件、Suggestion 4件です。**

学習・CV・評価器に直接影響する変更はありません。主な問題は、知識データベースの根拠が不十分なまま、検証済みの知見として検索・再利用できる経路にあります。

## Critical

該当なし。今回の差分から、実験のCVスコアを直接不正確にする変更は見つかりませんでした。

## Warning

### W1. 別コンペの Discussion を引用済みページとして認めてしまう

**`tools/kaggle_kb.py:330–346, 379–381`**

`cited_pages()` は `source.note` から `discussion/<番号>` だけを抽出し、現在のコンペのslugでURLを組み立てています。

以下のケースで再現しました。

- 引用したwriteupのメモに `https://www.kaggle.com/c/another-comp/discussion/82036` がある
- 検証者が `https://www.kaggle.com/c/bird-audio-2024/discussion/82036` を判定根拠として記録する
- `seal`、`validate` がともに成功し、`--verified` にも掲載される

別ページを参照した判定が、照合済みの数値として利用される恐れがあります。

**修正案** — 旧URLを構造化されたフィールドで管理し、ホスト・slug・Discussion番号の一致を検査してください。少なくとも、別slugを含むメモから現在のslugのURLを生成しないようにします。

`tests/test_kaggle_kb.py:1002–1016` に、メモ側のslugが異なるケースを追加してください。

### W2. `primary` の出典と、手法を使用したチームの順位が対応していない

**`tools/kaggle_kb.py:261–277, 302–315`**

`read_from_a_team` が全チームの取得済みURLをまとめているため、次のレコードが検査を通ります。

- `ranks = [1]`
- 1位の出典は `search_summary`
- 2位の出典は `fetched`
- insightが引用するのは2位の出典だけ
- `evidence_level = "primary"`

`validate` が終了コード0となり、`--min-evidence primary` にも掲載されることを確認しました。

`survey/kaggle_kb/taxonomy.json:156–159` では、別チームによる説明は `secondary` に分類されています。一次情報の信頼度が過大評価されます。

**修正案** — 順位が判明している場合、`insight["ranks"]` に属する解法の取得済み出典と `evidence` に共通URLがあることを検査してください。順位不明の解法については別途扱いを定義します。

なお、同梱316件について、この不一致は検出されませんでした。

### W3. 検証ファイルの一部が壊れると、`unsupported` の定石が復活する

**`tools/kaggle_kb.py:488–518, 863–874, 1124–1127`**

検証ファイルにエラーが1件でもあると、そのファイルの判定がすべて破棄されます。その後、patternの検査では `kb.verdict(insight_id) == "unsupported"` の場合だけ拒否しています。

以下の挙動を再現しました。

| 状態 | pattern単体の `validate` |
|---|---|
| i1 が `unsupported`、i2 が正常 | 失敗 |
| i1 はそのまま、i2 の `content_hash` が欠落 | **成功** |

後者では `search --scope patterns` にも表示され、`index --list-files` の対象にも含まれます。

全件の `validate` は失敗するためCIでは検出できますが、並列作業中の部分検査では誤った定石を採用できます。

**修正案** — 検証ファイルが存在しない状態と、存在するが不正な状態を区別してください。不正な検証ファイルに依存するpatternは、判定を確認できるまで検査対象外またはエラーにします。

### W4. 先頭の出典だけでは、上位チームの主張を照合できない

**`survey/kaggle_kb/VERIFY_BRIEF.md:8–11, 20, 40`**

先頭の `evidence.url` でグループ化する手順ですが、先頭が比較対象の下位チームの出典であるケースがあります。

同梱データを集計すると、**316件中17件**で先頭URLに対応する解法の順位が `ranks` に含まれていませんでした。

例えば `survey/kaggle_kb/competitions/birdclef-2024.json:365–393` の `i3` は以下の構成です。

- 対象順位は1、2、3、4、7位
- 先頭の引用は15位のチーム
- 1位の引用は2番目

実際の検証記録では1位のURLを採用しており、この判定が誤っているという指摘ではありません。ただし、現在の手順をそのまま再実行すると、上位チームの数値を十分に照合できない可能性があります。

**修正案** — `winners_did`、`impact`、`ranks` に対応する出典を選んでからURL単位でグループ化してください。取得予算内で確認できない主張は未確認と明示します。

### W5. 順位不明の解法があると `lower_rank_writeup` の警告が消える

**`tools/kaggle_kb.py:316–321`**

```python
if all(rank and rank <= min(ranks) for rank in recorded):
```

`recorded = [1, None]` の場合、`None` によって `all()` が偽になります。

1位の解法しかないときには出ていた警告が、順位不明の解法を追加すると消えることを確認しました。下位チームの根拠が確立していない比較を見逃します。

**修正案**

```python
best_rank = min(ranks)
if not any(
    rank is not None and rank > best_rank
    for rank in recorded
):
    warnings.append(...)
```

`tests/test_kaggle_kb.py:1077–1086` に `[1, None]` と `[1, None, 140]` のケースを追加してください。

## Suggestion

| 箇所 | 指摘・影響 | 修正案 |
|---|---|---|
| `tools/kaggle_kb.py:325–327, 398–407` | `content_hash` はinsightのみを対象とするため、判定を `partial` から `supported` に変更するだけで再照合なしに `--verified` を通ります。再現済みです。 | 判定、根拠URL、照合対象の文面をまとめて記録する仕組みを追加し、判定側の変更も検出できるようにする。 |
| `tools/kaggle_kb.py:793–804` | `show` のテキスト表示に検証者が実際に使用した `verification.url` がありません。複数の引用がある場合、どれを読み直すべきか分かりません。 | 検証メモと一緒に `verification.url` を表示する。 |
| `tools/kaggle_kb.py:894–912` | `seal` は親ディレクトリとstemだけを検査するため、`verification/<slug>.bak` でも成功します。しかし通常の読み込み対象は `*.json` だけです。再現済みです。 | 正規の `verification/<slug>.json` とパスが一致することを確認する。 |
| `tools/kaggle_kb.py:721, 1274–1277` | `search --slug ""` が全コンペ検索になります。シェル変数が空だった場合、意図しないコンペの結果を取得します。実データで再現済みです。 | `args.slug is not None` で指定の有無を判別し、空文字も引数エラーにする。 |

## Good

- **照合後の変更検出** — `tools/kaggle_kb.py:325–327, 398–407, 890–913`  
  insight全体を決定的にハッシュ化し、変更後には `stale` として扱う設計は適切です。既存の不一致を `seal` が自動更新しない点も良好です。

- **検索結果の再現性** — `tools/kaggle_kb.py:465–469, 733–757`  
  根拠レベルの順序を明示し、BM25の加算に `math.fsum` を用いた変更は妥当です。異なる `PYTHONHASHSEED` でのテストもあります。

- **実験への転用ルール** — `.claude/skills/kaggle-kb/SKILL.md:46–55`  
  外部データ・学習済みモデルの許可確認、リークの扱い、棄却済み仮説の確認、未承認状態での登録が明文化されています。

- **失敗の検出** — `tools/kaggle_kb.py:1039–1047, 1116–1131`  
  調査キューの欠落、不正レコードの再調査、一覧生成時の不正ファイルの見落としに対する改善は適切です。

## 検証結果

| 検査 | 結果 |
|---|---|
| `validate` | EXIT=0、警告1件 |
| `index --check` | EXIT=0 |
| `search --verified` 全件 | 90件、重複なし、全件 `supported` |
| `ruff check` / `ruff format --check` | EXIT=0 |
| `git diff --check` | EXIT=0 |
| `tests/test_kaggle_kb.py` | 166件通過（一時ファイルをメモリ上で代替） |

`validate` の警告は `survey/kaggle_kb/verification/santa-2023.json:14–18` です。`i2` の `partial` 判定が参照するGitHubのREADMEが、insight自身の引用に含まれていません。設計上は許容されていますが、再照合時に解消することを推奨します。

通常のpytest実行は、読み取り専用環境で一時ファイル作成の承認要求が失敗したため実施できませんでした。読み取りだけで実行できる8件は通常環境で通過し、全166件はファイル操作をメモリ上で代替して確認しました。

## レビュールールの確認範囲

| 観点 | 判定 |
|---|---|
| 評価器・fold・指標の変更 | 問題なし。対象ファイルに変更なし |
| 提出・アップロード・秘密情報 | 差分内に問題なし。新たな外部送信処理なし |
| 再現性・失敗の扱い・テスト | 上記の指摘あり |
| 外部データ・リークに関する運用ルール | 問題なし |
| 前処理のリーク、時系列・グループ分割、OOF整合性 | 学習コードが差分に含まれず確認対象外 |
| Early stopping、スタッキング、学習と推論の一致 | 同上 |
| 出典の原文と各主張・数値の一致 | 外部ページの再取得を行っていないため未確認 |

今回は `review4` の個別レビューとして確認しており、他モデルのレビュー結果との統合は行っていません。ファイルの変更はありません。

**結論として、特にW1〜W3は修正を推奨します。** 検証済みの情報と未確認の情報を区別する今回の変更の目的に直接影響するためです。

---

## Review by Codex-2 (gpt-6.2-sol)

## Critical

該当なし。`614cfb6` の変更は知識ベースとその運用手順に限られ、CV や OOF の計算経路に変更はありません。知識ベースでは、照合済みの判定や一次情報のラベルを誤って引き継ぐ経路がありました。

## Warning

- **順位に対応するチームを差し替えても `supported` が残る。** `seal` が記録するハッシュには insight 本体だけが入ります。実レコードのコピーで `ai-mathematical-olympiad-progress-prize-2/i2` が参照する1位の `team` を差し替えても、`validate` は終了コード `0` で、`search --verified` に残りました。照合済みと表示される順位が別チームを指すため、解法の帰属を再現できません。ハッシュの対象に、参照先の解法 ID・順位・チーム名を含め、対応が変わったら `stale` にしてください。 [tools/kaggle_kb.py:325](tools/kaggle_kb.py:325)
- **別の照合が未封印だと、`unsupported` の知見を引用した定石が検索に戻る。** 同じ照合ファイルに `content_hash` を持たないチェックを1件追加すると、既存の有効な `unsupported` も読み捨てられます。その結果、それまで除外されていた定石が検索対象に戻ることを再現しました。照合ファイルの不備は報告しつつ、独立して有効な判定を保持してください。判定を確定できない場合は、それを参照する定石を検索対象から外す方法でも防げます。 [tools/kaggle_kb.py:488](tools/kaggle_kb.py:488)
- **別チームの解法だけで `primary` が通る。** 一次情報の候補を全チームの解法から集めるため、`ranks: [1]` の主張が2位チームの取得済み writeup だけを引用していても検査を通ります。`--min-evidence primary` で絞っても、主張されたチーム自身の説明にたどれません。順位が分かる insight では、一次情報と認める URL を `ranks` が指す解法の出典に結び付け、別チームの出典だけを引用するケースを回帰テストに加えてください。 [tools/kaggle_kb.py:261](tools/kaggle_kb.py:261)
- **先頭の出典だけでは、複数チームにまたがる主張を判定できない。** 照合手順は先頭の `evidence.url` を確認しますが、そこで裏が取れない項目について残りの出典へ進む条件がありません。たとえば `amex-default-prediction/i7` は、10位と2位の異なる施策をそれぞれ別の writeup に結び付けています。先頭ページに記述がないだけで `partial` や `unsupported` と判断すると、正しい主張まで修正・削除され得ます。主張ごとに該当する出典を確認し、予算切れで確認できなかった項目は未照合として扱う手順にしてください。 [VERIFY_BRIEF.md:8](survey/kaggle_kb/VERIFY_BRIEF.md:8) · [amex-default-prediction.json:540](survey/kaggle_kb/competitions/amex-default-prediction.json:540)

## Suggestion

- **通常の `show` に照合担当が使った URL も表示する。** `show santa-2023/i2` は照合メモを表示しますが、その判定が依拠した GitHub README の URL は省かれます。実データの `validate` でも、この URL が insight の引用に含まれないという警告が出ます。`verification.url` を照合メモの隣に表示すると、読者が同じページで判定を追試できます。 [tools/kaggle_kb.py:793](tools/kaggle_kb.py:793) · [santa-2023.json:14](survey/kaggle_kb/verification/santa-2023.json:14)
- **順位不明の解法があっても、下位解法が確認できなければ警告する。** `lower_rank_writeup` の検査では、解法に `rank: null` が1件あるだけで警告条件が偽になります。既知の順位が1位だけのレコードで再現しました。順位が判明している解法に限って、insight の最上位より下の解法が少なくとも1件あるかを確認してください。 [tools/kaggle_kb.py:316](tools/kaggle_kb.py:316)

## Good

- 実データ45コンペで `validate` と `index --check` が通過しました。読み取り専用で実行できた pytest 8件と、変更された Python 2ファイルの Ruff 検査も通過しました。insight 本体の変更を `stale` にする処理、判定の重複検査、検索の同点順を固定する変更には回帰テストがあります。 [tests/test_kaggle_kb.py:568](tests/test_kaggle_kb.py:568)
- 評価器の凍結対象、提出・アップロード経路、シェルでの秘密情報の取り扱いを差分上で確認し、問題は見つかりませんでした。リーク、fold、指標と early stopping、OOF の整列、学習と推論の一致、テストデータの扱い、スタッキング、学習の再現性は、学習コードの変更がないため今回の差分からは判定できません。各出典の原文と現行コンペの外部データ利用条件も未照合です。pytest 全件は一時ファイルへの書き込み承認要求が失敗したため実行できませんでした。

---

## Review by CodeRabbit

_CodeRabbit skipped: `cr` CLI not installed (`curl -fsSL https://cli.coderabbit.ai/install.sh | sh`)._

---

_Generated by review4 skill_
