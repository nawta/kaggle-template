# Code Review Results (5-Reviewer Parallel Review)

**Scope**: branch (effective: branch)
**Reviewers**: Claude-1=opus, Claude-2=sonnet (effort=max) / Codex-1=gpt-6.3-astra, Codex-2=gpt-6.2-sol (reasoning=xhigh) / CodeRabbit

---

## Review by Claude-1 (opus)

# レビュー結果: kaggle_kb の `sql` / `build-db`（`2aa3d75..0f0eb8a`）

Critical は 0 件、Warning は 1 件、Suggestion は 5 件です。マージ前に 1 を直すことを勧めます。学習・評価のコードに変更は無く、CV の値を直接変える差分ではありません。

このセッションではシェルが使えず、テスト・SQL・ruff は実行していません。以下はコードとデータを読んだ結果です。

1回目の指摘 22 件のうち、D1-03 は一部が残っています（下の 1）。D1-10 は文書化のみ、D1-20 は未対応と記録されているとおりです。ほかは、コードを読むかぎり直っています（D1-22 の残りは下の 5）。

## Critical

なし。

## Warning

### 1. カテゴリで絞る例が、リークを使う定石を印なしで返す

- **場所**: `survey/kaggle_kb/README.md:87`、`.claude/skills/kaggle-kb/SKILL.md:32`
- **問題**: `heuristic_categories` をつなぐ形になり、定石は2つ目以降のカテゴリでも見つかります。そのため、先頭が `leak_exploitation` の定石3件が、次の値で引いても出ます。この例は `primary_category` も `evidence_level` も選ばないので、リークの定石だと分かりません。

  | `c.category` の値 | 印なしで出る定石 |
  |---|---|
  | `postprocessing`、`problem_framing` | `use-test-set-structure-and-train-test-linkage` |
  | `data_understanding` | `audit-ids-order-and-file-metadata-for-leaks` |
  | `submission_selection_risk` | `probe-the-leaderboard-for-aggregates-only` |

  - 1行目の定石は `rule` に leak という語が無く、普通の後処理に見えます。例のまま `validation_strategy` で引けば混ざりません。
  - `show` と `search --scope patterns` のテキスト出力も定石のカテゴリを出しません（`tools/kaggle_kb.py:898-911`、差分より前から）。続けて `show` で読んでも気づけません。
- **影響**: README:122 と SKILL.md:59 が求める「`leak_exploitation` に入っていないか」を、出力から確かめられません。推論時に手に入らない情報を使う案が普通の仮説として `docs/hypotheses.md` に入り、信用できない CV につながるおそれがあります。
- **修正**:
  - 2か所の例の select に `h.primary_category, h.evidence_level` を足します。
  - `tests/test_kaggle_kb.py:2418` に「`heuristics` を読む例は `primary_category` を返す」という検査を足します。
  - `docs/guardrail_audit/findings_status_kb_db.tsv:4` の「the examples select primary_category, verdict and evidence_level」は、この例に当てはまらないので直します。
  - `primary_category` は先頭だけなので、2つ目以降に `leak_exploitation` を持つ定石（いまは無い）は見分けられません。そこまで防ぐなら、`heuristics` に全カテゴリを並べた列を足します。

## Suggestion

### 2. `--limit` に 2**63 以上を渡すと、まだトレースバックで止まる

- **場所**: `tools/kaggle_kb.py:1632`、`:1662-1667`、`tests/test_kaggle_kb.py:1973`
- **問題**: `islice` は `sys.maxsize` を超える値に `ValueError` を出しますが、`cmd_sql` はこれを受けません。d7fac20 のテストは 10**10 までです。
- **影響**: 誤った結果は出ませんが、終了コードが 2 ではなく 1 になります。
- **修正**: `limit` が `None` でなければ `min(limit, sys.maxsize)` を渡し、テストの値に `str(2**63)` を足します。

### 3. `.gitignore` が、SQLite がそばに作るファイルを覆っていない

- **場所**: `.gitignore:14`、`tests/test_kaggle_kb.py:2408`
- **問題**: `*.sqlite` は `kaggle_kb.sqlite-journal`、`-wal`、`-shm` に一致しません。README:111 は DB Browser で開くことを勧めていて、`build-db` もこれらが残る場合を想定しています（`tools/kaggle_kb.py:1545`）。
- **影響**: 編集中や異常終了のあとに `git add -A` すると、バイナリがコミットに入ります。ファイルがある間は、README のツリーのテスト（`tests/test_kaggle_kb.py:1315`）も落ちます。
- **修正**: `survey/kaggle_kb/*.sqlite-*` を足し、2408 行のテストにも3つの名前を足します。ツリーのテストでは、これらの名前を除きます。

### 4. 判定の列と説明に抜けが2つある

どちらも、いま当てはまるレコードは 0 件です。

- **場所**: `tools/kaggle_kb.py:1317-1328`、`survey/kaggle_kb/README.md:121`、`.claude/skills/kaggle-kb/SKILL.md:50`
- **問題**:
  - `insights` 表に `verdict_when_checked` がありません。`show` は「stale, was unsupported …」と以前の判定も出しますが（`:844-845`）、SQL では `stale` としか分かりません。
  - 照合していないものとして扱う判定の一覧に、`unverifiable`（出典を読めなかった）がありません。`INDEX.md` は照合済みに数えていません（`:1190-1191`）。
- **影響**: 出典に支持されなかった主張や、出典を確かめていない主張を、SQL の結果だけを見て根拠にしてしまいます。
- **修正**: 列を足し（`tests/test_kaggle_kb.py:1715` の `VERDICT_COLUMNS` も直す）、2か所の一覧に `unverifiable` を足します。

### 5. メモリーの上限が効かない2つの形が、設計文書に無い

- **場所**: `docs/kaggle_kb.md:102-109`
- **問題**: 台帳の D1-22 には、残っている形が2つ記録されています。巨大な1セル（断るがピーク 2.7 GB）と、とても長い列名の `--json`（通ってしまい 2.1 GB）です。「この版に入れていないもの」には、どちらもありません。
- **影響**: `:96` だけを読むと、メモリーは必ず約 20 MB で止まると受け取れます。
- **修正**: 一覧に1項目足します。

### 6. `TODO.md` と `logs/` に、この変更の記載が無い

- **場所**: `TODO.md`、`logs/`（台帳の D1-20）
- **影響**: AGENTS.md の決まりに合わず、変更の経緯を後から追えません。
- **修正**: 台帳にあるとおり、ブランチを統合するときに追記します。

## Good

- **検索との一致**: カテゴリとドメインの全部の値について、ビューと `search` が同じ id を返すことを実データで確かめています（`tests/test_kaggle_kb.py:1836-1869`）。1回目の Critical（D1-01）の再発を防げます。
- **省略キー**: スキーマが省略を許すキーを機械的に全部外して DB を組み立てるテストがあります（`:2146-2189`）。D1-07 と同じ型の `KeyError` を防げます。
- **欠けたデータ**: 入らなかったファイルを、`sql` の警告、`build-db` の終了コード 1、`skipped_files` 表で知らせます。
- **`sql` の制限**: 許可リストで読むだけに限り、時間・Ctrl-C・大きさで止めたときは途中の結果を出しません。
- **`build-db` の置き換え**: `application_id` で自分のファイルだけを見分け、置き換える直前にもう一度検査します。

## 確認した観点

- **問題なし**
  - 評価器: 対象ファイルに変更はありません。
  - 再現性: DB は JSON から毎回作り直せます。
  - 提出と外部への書き込み: 外へ送る処理はありません。残したレビュー原文にも、トークン、メールアドレス、個人のパスはありません。
- **指摘あり**: リーク（1）、失敗の扱い（2、4）、テスト（1、2、3）
- **該当するコードなし**: 分割、指標、OOF、学習と推論の一致、テストデータ、スタッキングとアンサンブル
- **確認できなかったもの**
  - テストと ruff の合否、文書に書かれた実行時間とメモリー量。
  - Python 3.9 と Windows での動作。CI は Ubuntu の Python 3.13 だけです。
  - 各レコードの内容が出典と合っているか。
  - ルール: コンペが未設定なので、`[rules]` に沿っているかは判断できません。

---

## Review by Claude-2 (sonnet)

# レビュー結果（`2aa3d75..0f0eb8a`）

Critical はありません。学習・評価・提出のコードには触れていないので、CV や OOF は変わりません。マージ前に直したいのは Warning の1件です。このセッションにはシェルが無いため、指摘はコードと実データを読んだ結果で、テストも SQL も実行していません。

## Critical

なし。

## Warning

### W1. 経験則の例クエリで、リーク利用の定石が普通の定石として出る

- **場所**: `survey/kaggle_kb/README.md:87`、`.claude/skills/kaggle-kb/SKILL.md:32`、`tools/kaggle_kb.py:1491-1502`（`heuristics` ビュー）
- **問題**: 例1はカテゴリの列を出しません。カテゴリ名を差し替えて使うと、`leak_exploitation` を持つ次の定石が、そうと分からないまま出ます。

| 差し替えるカテゴリ | 混ざる定石 |
|---|---|
| `postprocessing`、`problem_framing` | `use-test-set-structure-and-train-test-linkage` |
| `submission_selection_risk` | `probe-the-leaderboard-for-aggregates-only` |
| `data_understanding` | `audit-ids-order-and-file-metadata-for-leaks` |

- **例2と例3**: `primary_category` を出します。今の3件は `leak_exploitation` が先頭なので分かりますが、2番目以降に持つ定石が増えると同じように隠れます。
- **影響**: たとえば `probe-…` は「public LB で test の平均やクラス比を測り、予測をずらす」という手です。ガードレール 5 に触れる手が、仮説の候補になり得ます。README:122 と SKILL.md:59 は `leak_exploitation` かどうかを確かめるよう指示していますが、この出力では確かめられません。
- **関連（今回の変更前から）**: `show <id>` と `search` の定石表示（`render_pattern`、898-911 行）にもカテゴリが出ません。
- **記録の食い違い**: `findings_status_kb_db.tsv:4`（D1-03）は「例は `primary_category`、`verdict`、`evidence_level` を出す」としていますが、例1が出すのは `verdict` だけです。
- **直し方**: `heuristics` ビューに全カテゴリを見る列を足し、3つの例すべてで出します。

```sql
-- 定石の側
EXISTS (SELECT 1 FROM heuristic_categories AS k
        WHERE k.level = 'pattern' AND k.id = patterns.id AND k.category = 'leak_exploitation') AS uses_leak
-- insight の側
category = 'leak_exploitation' AS uses_leak
```

テストは、`leak_exploitation` を2番目に持つ定石が `uses_leak = 1` になることと、文書の例の出力に `uses_leak` があることを確かめます。

## Suggestion

### S1. 照合で否定された経緯が、SQL では分からない
- `tools/kaggle_kb.py:1317-1328, 1415-1421`: `insights` 表に `verdict_when_checked` がありません。`unsupported` だった insight を書き換えると `stale` としか出ず、`show` の「was unsupported」に当たる情報が落ちます。列を足してください。
- `README.md:121`、`SKILL.md:50`: 仮説扱いにする判定が `not checked` と `stale` だけです。`unverifiable` と `unsupported` も加えてください（今のデータには0件です）。

### S2. 根拠の insight が無い定石が、抜けるか根拠なしに見える
- `README.md:90`（例2）は `heuristic_competitions` と内部結合するので、59 件中 24 件の定石は出ません。リーク防止の `compute-target-encoding-out-of-fold-with-regularization` も含まれます。コメントにその旨を書いてください。
- 例1では同じ定石が `competitions = 0` と出ます。`outside_evidence` の列も出してください。

### S3. 定石の「避ける手」が `field_did` という列に入る
- `tools/kaggle_kb.py:1493`: 定石の行では `anti_pattern` が `field_did` として出ます。`README.md:133` の「避けるべきこととは限りません」は insight にしか当てはまりません。`anti_pattern` を別の列にして、定石の `field_did` は NULL にしてください。

### S4. 上限の「約 20 MB」が定数の定義と合わない
- `tools/kaggle_kb.py:1601-1606, 1636`、`README.md:110`、`docs/kaggle_kb.md:96`: コメントによると `RESULT_SIZE` の単位は ASCII 文字で、1単位は約4バイトです。上限は約 80 MB（最悪 400 MB）にあたります。「約 10 万行（短い値1列の場合）」のように書き直してください。

### S5. 非常に大きい `--limit` はトレースバックになる
- `tools/kaggle_kb.py:1632, 1710-1713`: `--limit 100000000000000000000` のように `sys.maxsize` を超える値だと、`islice` の `ValueError` がどの `except` にも当たりません。`at_least_one` で `min(number, sys.maxsize)` を返してください。`d7fac20` で直そうとした経路の残りです。

### S6. TODO.md と logs/ に今回の変更の記載が無い
- 前回の D1-20 が未対応のままです。ブランチをまとめるときに書いてください。

## Good

- `heuristic_categories` と `heuristic_domains` は、`taxonomy.json` の全部の値で `search` と同じ id を返すことをテストしています。前回の Critical（2番目以降のカテゴリが抜ける）は直っています。
- `sql` は authorizer の許可リストで読み取り専用にし、実行時間と結果の大きさの両方に上限を置いています。
- `build-db` は置き換える直前に書き出し先を再検査し、一時ファイルから `os.replace` します。残る競合は設計文書に書いてあります。
- 任意項目の `metric` が無いと落ちる件、キューのファイルが無いと0件に見える件、`write_ups` の過大集計は、コード上で直っています。

## 確認した観点

| 結果 | 観点 |
|---|---|
| 指摘あり | リークとルール（W1）、失敗の扱い（S5） |
| 問題なし | 評価器（対象ファイルの変更なし）、提出と外部への書き込み（外へ送る処理は無く、`.sqlite` は ignore 済み）、秘密情報（追加した記録にローカルのパスやメールは無い）、テスト（変えた挙動にはおおむねテストがある） |
| 該当するコードなし | 分割、指標、OOF、学習と推論の一致、テストデータ、スタッキングとアンサンブル、seed |

**確認できなかったこと:** pytest・ruff・CI の結果、Python や SQLite の版による差、Windows での動作、実行時間とメモリーの実測値、レコードの中身が出典と合っているか。

---

## Review by Codex-1 (gpt-6.3-astra)

# コードレビュー結果

対象は `2aa3d75..0f0eb8a` の17コミット、変更8ファイルです。

**Critical 0件、Warning 4件、Suggestion 5件です。**

学習・評価処理への変更はなく、CV を直接汚染する問題は見つかりませんでした。前回のレビューで指摘されたカテゴリ検索の欠落や順位の重複集計も解消しています。ただし、並行更新時に不整合なデータベースを正常なものとして生成する経路が残っています。

## Critical

該当なし。

## Warning

### W1. データの読み込み時点と、欠落・記録済みの判定時点が異なる

**場所** — `tools/kaggle_kb.py:558-560, 1368-1388, 1589, 1656`

`load()` でレコードを読み込んだあと、`queue_rows()` と `left_out_of_the_database()` がファイルシステムを再確認しています。

ファイルの状態変化をモックで再現した結果です。

| 条件 | SQL の結果 |
|---|---|
| 読み込み時にキューが欠損し、その後に復元 | queue 0件、skipped_files 0件、終了コード0 |
| 読み込み後にキューが消失 | queue 729件、skipped_files にキュー欠損 |
| 読み込み後にコンペのレコードが追加 | competitions に存在しないのに `recorded`、欠落報告なし |

このリポジトリでは調査エージェントが並列にレコードを追加します。調査済み件数や未調査コンペの判定を信用できなくなる条件です。

**修正案**

`load()` の時点で、不正なレコードを含むファイル名の集合とキューの欠損状態を `Kb` に保持してください。SQL、stats、書き出し後の終了コードは、その同じ状態から計算します。読み込み後にファイルの状態が変わる回帰テストも必要です。

### W2. 並行する `build-db` が新しいデータベースを古い内容で上書きできる

**場所** — `tools/kaggle_kb.py:1531-1545, 1565-1568, 1573-1589`

置換直前の再検査は改善されていますが、検査しているのは `application_id` とジャーナルの有無です。最初に確認したファイルと同一かは検査していません。

次の順序で問題が起きます。

1. A が古い JSON を読み込む。
2. JSON が更新される。
3. B が新しい JSON から DB を作成して置換する。
4. A が再検査する。B の DB も同じ `application_id` なので通過する。
5. A が古い DB で置換する。

異なる内容のDBをメモリ上で作り、両方が所有確認を通過することを確認しました。

前回の D1-10 に記載された、最終検査と置換の間の競合より広い時間帯で発生します。両方のコマンドが成功しても、古い判定が残り得ます。

**修正案**

出力先ごとのロックを JSON の読み込み前に取得し、置換完了まで保持してください。少なくとも、対象ファイルの識別情報が構築中に変化した場合は置換を中止するテストを追加してください。

### W3. JSON 出力のメモリー上限に列名の長さが含まれない

**場所** — `tools/kaggle_kb.py:1601-1614, 1632-1640, 1684-1689`

`size_in_memory()` はセルの値を数えますが、JSON で各行に繰り返し出力されるキーを数えていません。

上限を小さくして再現しました。

| 条件 | 短い列名 | 長い列名 |
|---|---:|---:|
| 行数 | 1,000 | 1,000 |
| 列名の文字数 | 1 | 2,000 |
| 見積もり | 201,000 | 201,000 |
| JSON 出力文字数 | 20,003 | 2,019,003 |
| 終了コード | 0 | 0 |

`docs/guardrail_audit/findings_status_kb_db.tsv:23` にも、長い列名で約2.1 GB、巨大な単一セルで約2.7 GBという未解消の測定結果があります。D1-22 の状態が `fixed` なのは過大評価です。

**修正案**

- JSON では列名の直列化後の長さも行ごとに加算する。
- JSON 全体を複数回メモリーに展開する処理を見直す。
- 巨大な単一セルには、対応する Python で SQLite の `SQLITE_LIMIT_LENGTH` を設定する。
- 長い列名と巨大な単一セルを回帰テストに追加する。

### W4. `--limit` が `sys.maxsize` を超えるとトレースバックになる

**場所** — `tools/kaggle_kb.py:1632, 1710-1713`、`tests/test_kaggle_kb.py:1973-1974`

コミット `d7fac20` で大きな `--limit` への対応が入りましたが、`islice()` にも上限があります。

```bash
python3 tools/kaggle_kb.py sql "select 1" --limit 9223372036854775808
```

Python 3.9.6 と 3.14.10 の両方で、通常出力・JSON 出力ともに終了コード1と未処理の `ValueError` を確認しました。

既存テストの `10000000000` は64ビット環境でこの境界に達しません。

**修正案**

引数の検証で上限も確認してください。

```python
def at_least_one(value: str) -> int:
    number = int(value)
    if not 1 <= number <= sys.maxsize:
        raise argparse.ArgumentTypeError(f"expected 1 to {sys.maxsize}")
    return number
```

`sys.maxsize` と `sys.maxsize + 1` の境界テストを追加してください。

## Suggestion

### S1. 経験則の検索例で、推測と適用条件を確認できるようにする

**場所** — `.claude/skills/kaggle-kb/SKILL.md:32-34, 45-50`、`survey/kaggle_kb/README.md:87-93`

特性別・ドメイン別の検索例には `contrast_basis` がありません。また、3つの検索例すべてで `applies_when` が省略されています。

実データでは `high_shakeup` の183件中5件が `inferred` で、そのうち2件には `supported` が付いています。

`verdict` だけを見て仮説を採用すると、対比の推測を照合済みと誤認しかねません。

**修正案** — 3例とも `contrast_basis`、`evidence_level`、`applies_when` を表示してください。`high_shakeup` の例は既定の50件で切れるため、全件取得の例には `--json` も適しています。

### S2. `stats` はキュー欠損を正常な0件として返す

**場所** — `tools/kaggle_kb.py:594-604, 1253-1279`

`sql` と `build-db` の欠損処理は改善されましたが、`stats --json` はキュー欠損時も警告なしで以下を返します。

```json
{"indexed": 0, "surveyed": 0, "blocked": 0}
```

終了コードも0でした。実際に空のキューと区別できません。

**修正案** — W1 の読み込み時の欠損情報を `cmd_stats()` でも使い、警告を統一してください。

### S3. キューの順位文字列が長すぎると全SQLが失敗する

**場所** — `tools/kaggle_kb.py:232, 1376`

`solution_ranks` は任意長の文字列を許しますが、DB構築時に `int(rank)` を呼びます。

Python 3.14 で4,301桁の数値文字列を持つ行を模擬したところ、`validate` は成功し、`sql "select count(*) from insights"` は `ValueError` になりました。

**修正案** — 数値順位の正の範囲と桁数を検証し、不正な順位をファイル名・行番号付きの検証エラーとして処理してください。

### S4. README の上位20件の検索例で、同率順位の選択が確定しない

**場所** — `survey/kaggle_kb/README.md:99`

`ORDER BY competitions DESC` だけで20件に制限しています。実データでは4コンペで使われた手法が9件あり、20位の境界で同率になります。

SQLite の実行計画によって表示される手法が変わり得ます。

**修正案**

```sql
ORDER BY competitions DESC, stack ASC
```

### S5. 破損した JSONL の読み込みを検証エラーとして扱う

**場所** — `tools/kaggle_kb.py:611-623`、`docs/kaggle_kb.md:86`

JSON の構文エラーは行単位で処理していますが、ファイル全体の UTF-8 デコードは例外処理の外です。不正なバイトを含むキューを模擬すると `UnicodeDecodeError` で停止しました。

既存の読み込み処理に由来しますが、新しい `skipped_files` の保証にも影響します。

**修正案** — バイナリで行単位に読み込み、デコードと JSON 解析の失敗を行番号付きで `kb.errors` に記録してください。

## Good

| 場所 | 確認結果 |
|---|---|
| `tools/kaggle_kb.py:1472-1502` | カテゴリ・ドメインのビューと既存の `search` が一致。`validation_strategy` は定石14件、insight 46件を取得できる |
| `tools/kaggle_kb.py:1315-1330` | 検証済みの判定を再利用し、全316件の判定が既存処理と一致 |
| `tools/kaggle_kb.py:1376` | 重複順位と非数値を除いた write-up 順位数は実データで4,587件。前回の過大集計は解消 |
| `tools/kaggle_kb.py:1517-1528` | パラメータ化した INSERT と接続の明示的なクローズを実施 |
| `tools/kaggle_kb.py:1626-1668` | 読み取り専用の制御、時間制限、結果上限、複文拒否を実装 |
| `tests/test_kaggle_kb.py:1832-1894` | 検索結果の集合比較や不正レコードの扱いまで検査している |

## レビュールールの確認状況

| 観点 | 判定 |
|---|---|
| リーク・分割・評価指標・OOF | 対象処理に変更なし |
| 学習と推論の一致・テストデータ | 対象処理に変更なし |
| スタッキング・アンサンブル | 対象処理に変更なし |
| 評価器・共有 fold | 変更なし。評価器は未凍結・世代0 |
| 再現性・失敗の扱い | W1〜W4、S2〜S5 に指摘あり |
| 提出・外部送信・秘密情報 | 提出経路の変更、外部送信、秘密情報の埋め込みなし |
| テスト | 主要機能を広くカバー。上記境界条件は追加が必要 |
| 外部データ・事前学習モデルの利用規則 | `competition/competition.toml:37-39` が未設定のため、実コンペへの適用可否は判断できない |

## 実行確認と制約

- **pytest 16件合格**。実データの整合性、検索結果、文書のSQL例などを確認。
- Ruff の lint・format 検査に合格。
- Python 3.9.6・3.14.10 で19テーブル・4ビューのバックアップ前後の内容が一致。
- SQLite の `integrity_check` は `ok`。
- `git diff --check` は前回レビュー原文の末尾空白5件で失敗。原文保存ファイル以外は問題なし。

全321件の pytest 実行は、一時領域への書き込みを伴う権限申請が拒否されました。表示された理由は `approval request failed` のみです。実ファイルの置換・並行書き込みテストは未実行で、並行更新の確認にはモックを使用しました。今回の結果は個別レビューで、4モデルの統合結果ではありません。

**マージ前には、特に W1 と W2 の修正を推奨します。** どちらも処理が正常終了しながら、調査結果や検証情報の鮮度を誤認させる問題です。

---

## Review by Codex-2 (gpt-6.2-sol)

## Critical

該当なし。`2aa3d75..0f0eb8a` の差分に、CV・OOF・評価指標の算出を直接変える処理はありません。

## Warning

1. **SQL の検索例で、推測に基づく比較を見分けられません。** ドメイン検索例は `birdclef-2024/i7` を `primary`・`partial` と表示しますが、比較根拠は `inferred` です。特性検索でも、全183件のうち5件が `inferred` で、そのうち2件は `supported` です。出力だけを読むと、推測を検証設計の根拠に使うおそれがあります。特性・ドメインの検索例には `contrast_basis` を、定石を返すすべての例には適用条件の `applies_when` を追加してください。文書例のテストでも、該当列と値を確認してください。 [README.md:87–93](survey/kaggle_kb/README.md:87) · [SKILL.md:32–34](.claude/skills/kaggle-kb/SKILL.md:32)

2. **読み込み中に欠けていたキューが、正常な0件として保存されます。** `load()` 時に `queue/index.jsonl` が無く、その後にファイルが復元されると、読み込んだキューは空のままです。一方、警告と `skipped_files` はファイルの存在を再確認するため、欠落の記録が消えます。この順序を模擬し、`queue` と `skipped_files` がともに0件で、書き出し時の判定も終了コード0になることを確認しました。読み込み時の有無とエラーを `Kb` に保持し、警告・DB・終了コードで同じ記録を使ってください。 [tools/kaggle_kb.py:558](tools/kaggle_kb.py:558) · [tools/kaggle_kb.py:1382](tools/kaggle_kb.py:1382)

3. **JSON のメモリー見積もりに、行ごとに繰り返す列名が入っていません。** 上限を5,000に縮めた再現では、長い列名を持つ20行のJSONが6,394バイトになっても終了コード0でした。大きな結果では `json.dumps()` が文字列全体を確保するため、結果を制限内と判定した後にメモリー不足で終了し得ます。JSONではエスケープ後の列名を行ごとに見積もりへ加え、直列化の途中でも出力サイズを制限してください。 [tools/kaggle_kb.py:1612](tools/kaggle_kb.py:1612) · [tools/kaggle_kb.py:1684](tools/kaggle_kb.py:1684)

4. **`build-db` の再検査後にも、出力先を上書きする競合が残っています。** 最後の検査と `os.replace()` の間に別プロセスが同名ファイルを作ると、そのファイルが失われます。前回の指摘 D1-10 に記録済みの競合です。新規出力は出力先が存在すれば失敗する原子的な操作で公開し、既存DBの更新はSQLiteのトランザクション内で `application_id` を確認して行ってください。 [tools/kaggle_kb.py:1565](tools/kaggle_kb.py:1565) · [docs/kaggle_kb.md:109](docs/kaggle_kb.md:109)

5. **キューの文字コード異常で、無関係なSQLも停止します。** キューのタイトルにJSONでエスケープした単独サロゲートを入れると、`validate` は終了コード0ですが、SQLiteへの格納で `UnicodeEncodeError` が発生します。ファイル自体に不正なUTF-8がある場合は、行の検査に入る前に `UnicodeDecodeError` が発生します。UTF-8に変換できない文字列を読み込み時に検出し、ファイルや行のエラーを `kb.errors` と `skipped_files` に記録してください。両方を回帰テストに含めてください。 [tools/kaggle_kb.py:35](tools/kaggle_kb.py:35) · [tools/kaggle_kb.py:616](tools/kaggle_kb.py:616) · [tools/kaggle_kb.py:1522](tools/kaggle_kb.py:1522)

## Suggestion

- **`--limit` の上限を引数処理で検査してください。** `--limit 9223372036854775808` は、Python 3.9と3.14の両方で `islice()` の `ValueError` を起こし、トレースバックと終了コード1になります。`1 <= limit <= sys.maxsize` を検査し、範囲外は引数エラーとして終了コード2を返してください。上限とその直上をテストに加えてください。 [tools/kaggle_kb.py:1632](tools/kaggle_kb.py:1632) · [tools/kaggle_kb.py:1710](tools/kaggle_kb.py:1710)
- **上位20件のSQL例に同順位の並べ方を指定してください。** 現行データでは20件目と同じ4コンペで使われた手法が9件あり、そのうち1件だけが表示されます。調査対象を再現できるよう、`ORDER BY competitions DESC, stack ASC` としてください。 [README.md:99](survey/kaggle_kb/README.md:99)

## Good

- 現行データで、カテゴリ・ドメイン別のSQL結果と `search`、集計と `stats` の一致を確認しました。複文・更新・`PRAGMA` の拒否と、JSONでの非有限値の拒否も確認しました。
- リーク、共有fold、指標、OOF、学習と推論の一致、テストデータ、アンサンブル、評価器、seed・実験成果物、提出経路について、該当処理への変更はありません。追加CLIに外部送信、シェル起動、認証情報の取り扱いは見当たりませんでした。
- 読み取り専用で実行できる pytest 5件、`validate`、`index --check`、変更したPythonファイルのRuff検査は通過しました。`git diff --check` は前回レビュー原文の末尾空白5か所を報告しました。

書き出しを含む全テストは、一時ディレクトリへの書き込みの承認要求が失敗したため未実行です。実データに対するCVの妥当性、過去コンペの出典の正確性、現コンペの外部データ・学習済みモデル利用規約への適合性は、この差分からは判断できません。

---

## Review by CodeRabbit

_CodeRabbit skipped: `cr` CLI not installed (`curl -fsSL https://cli.coderabbit.ai/install.sh | sh`)._

---

_Generated by review4 skill_
