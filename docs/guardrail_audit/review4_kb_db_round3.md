# Code Review Results (5-Reviewer Parallel Review)

**Scope**: branch (effective: branch)
**Reviewers**: Claude-1=opus, Claude-2=sonnet (effort=max) / Codex-1=gpt-6.3-astra, Codex-2=gpt-6.2-sol (reasoning=xhigh) / CodeRabbit

---

## Review by Claude-1 (opus)

# コードレビュー: `0f0eb8a..HEAD`(`c59b1b4`、`feat/kaggle-kb-db`)

**マージを止める問題は見つかりませんでした。** Critical 0 件、Warning 0 件、Suggestion 4 件です。

- **スコアへの影響:** 学習・CV・指標・提出のコードは変わっていないので、既存の CV の値は動きません。
- **2回目のレビューの指摘:** コードと文書を読んだ限り、D2-07 と D2-15 を除いてすべて直っています。D2-07 は既知の制限として文書に書かれ、D2-15(`TODO.md` と `logs/` の未更新)は台帳のとおり未対応です。
- **確認の方法:** シェルが使えないため、ファイルを読んだだけです。テスト、SQL、ruff は実行していません。
- **マージ前のお願い:** CI で確かめてほしいテストが1つあります(「確認できなかったもの」の先頭)。

## Critical

なし

## Warning

なし

## Suggestion

### 1. `search --brief` では、リークを使う規則が普通の規則に見える

- **場所:** `tools/kaggle_kb.py:951-953`(`render_brief`)
- **問題:** 1行表示にカテゴリが出ません。`use-test-set-structure-and-train-test-linkage` は先頭のカテゴリが `leak_exploitation` ですが、id と題名だけが表示されます。この差分の狙いは「1行だけを読む人に、危ない規則だと分かるようにした」(`docs/kaggle_kb.md:96`)で、`show`、通常の `search`、`similar` にはカテゴリが出ます。
- **影響:** `--brief` は、`SKILL.md:26,44` と `README.md:19` が最初の絞り込みに勧めている形です。リークの手を候補に選ぶと、そこから出た CV は信用できません。続けて `show` を読めば気づけるので、影響は限られます。
- **修正案(未実行):**

```python
def render_brief(row: dict) -> str:
    signs = [", ".join(row["categories"])] if "categories" in row else []
    if "category" in row:
        signs += [row["category"], trust_label(row)]
    label = f"[{' · '.join(signs)}]  " if signs else ""
    return f"{row['id']}  {label}{row.get('title') or row.get('team')}"
```

`tests/test_kaggle_kb.py:412` の引数に `("search", "--scope", "patterns", "--brief")` を足し、`README.md:38` の説明にもカテゴリを加えてください。`PATTERN_BRIEF.md:53` は `--brief` の結果から先頭のカテゴリを見分けるよう求めているので、その手順にも役立ちます。

### 2. `leak_exploitation` が無い規則を「安全」と読める

- **場所:** `survey/kaggle_kb/README.md:127`、`.claude/skills/kaggle-kb/SKILL.md:54`
- **問題:** insight のカテゴリは1つだけなので、リークに近い手が別のカテゴリに入っていると印が付きません。特性 `leak_present` を持つ 10 コンペのうち、`leak_exploitation` の insight があるのは 5 つです。印の無い例は次のとおりです。
  - `cmi-detect-behavior-with-sensor-data/i1`(`postprocessing`): 被験者ごとの予測を、収集手順で決まった回数に合わせてまとめて割り当てます。同じ考え方の定石には `leak_exploitation` が付いています。
  - `santander-customer-transaction-prediction/i2`(`data_understanding`): 学習データとテストの実データの行を合わせて、値の出現回数を数えます。
  - `riiid-test-answer-prediction/i8`(`submission_selection_risk`): 公開部分の推論を省きます。本文に、似た手が「gray area」と判断されたとあります。
- **影響:** README の確認項目だけに従うと、テスト行の集まりや id に頼る手が、注意なしで仮説に入ります。`SKILL.md:63` のガードレール 5 の確認と人の承認が残るので、Suggestion としました。
- **修正案:** README と SKILL に「`leak_exploitation` が無いことは、安全の印ではない。`rule` の文と、元のコンペに特性 `leak_present` があるかも見る」と1文足してください。

### 3. ビューの列の意味が変わったのに、`SCHEMA_VERSION` が 1 のまま

- **場所:** `tools/kaggle_kb.py:1530`、`docs/kaggle_kb.md:104`
- **問題:** 文書は「表か列の名前か意味を変えたら、1つ上げます」と決めています。この差分では、定石の `field_did` が空になって内容が `anti_pattern` 列に移り、`categories` や `verdict_when_checked` も増えました。
- **影響:** `0f0eb8a` で作った `.sqlite` と今のファイルを、`user_version` で見分けられません。マージ前で、この値を読むコードも無いので、優先度は低いです。
- **修正案:** 2 に上げるか、「番号は main に入ってから数える」と文書に書いてください。

### 4. `sql` の引数が UTF-8 に直せないと、トレースバックで終わる

- **場所:** `tools/kaggle_kb.py:1695-1704`(`cmd_sql`)
- **問題:** レコード側の同じ問題(D2-12)は直りましたが、コマンドの引数には検査がありません。`execute()` が出す `UnicodeEncodeError` は `sqlite3.Error` ではないので、`cmd_sql` でも `main()` でも捕まりません。コードを読んだ判断で、実行はしていません。
- **影響:** 誤った結果は出ませんが、ほかの引数の誤りと違って終了コードが 2 でなく 1 になります。
- **修正案:** データベースを組み立てる前に `storable()` と同じ検査をして、終了コード 2 で断ってください。`"select '\udcff'"` のテストも足してください。

## Good

- 経験則のビューと `search` が同じ id を返すことを、全カテゴリ・全ドメインについて実データでも確かめています(`tests/test_kaggle_kb.py:1910-1943`)。
- フォルダーの状態を `load()` で1回だけ記録し、6 コマンド × 4 通りの途中変更で答えが変わらないことを確かめています(`2518-2566`)。
- UTF-8 に書けない文字が、ファイルごとの検証エラーになりました。`seal` が照合ファイルを空にしてしまう経路も塞がっています(`2350-2434`)。
- 文書に載せた SQL を実際に動かし、根拠の列が出ることと、並び順が1つに決まることを確かめています(`2711-2741`)。
- 台帳は、言い過ぎだった以前の記録を自分で直しています(D1-03、D1-22)。残っている制限も `docs/kaggle_kb.md:106-115` に書かれています。

## 観点ごとの結果

| 観点 | 結果 |
|---|---|
| 評価器 | 問題なし。対象のファイルは1つも変わっていない |
| 再現性 | 問題なし。`sql` と `build-db` は実行のたびに JSON から組み立てる |
| 提出と外部への書き込み | 問題なし。送信するコードは増えていない。保存したレビュー原文と台帳に、トークン、メール、個人のパスは見つからなかった |
| 失敗の扱い | 指摘 4 のほかは問題なし。読めないファイルと上限超過は、警告か 0 以外の終了コードで分かる |
| テスト | 変えた挙動にはテストがある。`--brief` のカテゴリ表示だけ無い(指摘 1) |
| リーク | 学習コードの変更は無い。指摘 1 と 2 は、リークの手を仮説に採ってしまう経路の話 |
| 分割、指標、OOF、学習と推論の一致、テストデータ、スタッキングとアンサンブル | この差分に該当するコードが無い |
| ルール(`[rules]`) | コンペが未設定なので確認できない |

## 確認できなかったもの

- **CI で確かめてほしいテスト:** `test_sql_refuses_a_huge_value_before_sqlite_builds_it`(`tests/test_kaggle_kb.py:2130-2143`)
  - このテストは、`printf()` の結果が上限を超えると SQLite がエラーを返すことを前提にしています。台帳の実測は Python 3.14 だけです。CI は Ubuntu の Python 3.13 なので、SQLite の版が違う可能性があります。
  - 私の記憶では、古い版の `printf()` はエラーにせず NULL を返します。出典は確かめられていません。その場合、このテストは CI で落ち、`sql` は空の値を終了コード 0 で返します。
  - 落ちたら、テストの値を `zeroblob(900000000)` に替えるのが候補です。そのときは、`docs/kaggle_kb.md:113` の「超える値を SQLite に作らせません」にも、`printf()` の例外を書き足してください。
- pytest、ruff、CI の結果と、SQL の実際の出力
- Windows と Python 3.9 での動作
- 文書に書かれた実行時間とメモリーの測定値
- レコードの内容が出典と合っているか

---

## Review by Claude-2 (sonnet)

# レビュー結果（`0f0eb8a..c59b1b4`）

Critical はありません。学習・評価・提出のコードには触れていないので、CV や OOF は変わりません。Warning は2件で、1件目はコードを読んで確定、2件目は確認が必要です。シェルが無いので、テスト・ruff・SQL は実行していません。

## Critical

なし。

## Warning

### 1. 調査キューを読めないと、`queue` が「0件」を成功として返す
- **場所**: `tools/kaggle_kb.py:631-633`（`read_jsonl`）、`:580-583`（`load`）、`:1157`（`cmd_queue`）
- **問題**:
  - `queue/index.jsonl` の権限が無い、ディレクトリになっている、UTF-16 で保存された、という場合は `kb.errors` に入り、`kb.queue` は空になります。
  - `cmd_queue` は「ファイルが無い」（`kb.missing`）しか見ません。`no results`（`--json` は `[]`）を出し、終了コードは 0 です。標準エラー出力には汎用の警告が出るだけです。
- **影響**: 差分の前は3つともトレースバックで止まりましたが、今は「未調査のコンペは無い」と読める成功になります。`load` のコメント「no command may show that as an empty queue」にも反します。
- **直し方**:
  ```python
  index = kb.root / "queue" / "index.jsonl"
  if warn_of_missing_files(kb):
      return 1
  if not kb.queue and index in kb.invalid_files("queue"):
      print(f"{index} has no readable row. Run: python3 tools/kaggle_kb.py validate", file=sys.stderr)
      return 1
  ```
  - `tests/test_kaggle_kb.py:2415-2423` は `queue` を見ていないので、`assert full_kb("queue", "--json") == (1, "")` を足してください。
  - `blocked.jsonl` が読めないときも、除くはずのコンペが候補に戻ります。同じ形で止めるのがよいです。

### 2.（未確認）巨大な値を断るテストが、CI の SQLite で落ちるかもしれない
- **場所**: `tests/test_kaggle_kb.py:2130-2143`、`tools/kaggle_kb.py:1655-1656`、`.github/workflows/ci.yml:15,24`
- **問題**: テストは、`printf()` が長さの上限を超えるとエラーになる前提です。私の記憶では、エラーにせず NULL を返す版の SQLite があります。ソースを取得する権限が無く、どの版かは確認できていません。CI は `ubuntu-latest` の Python 3.13 で、台帳の測定は Python 3.14 です。
- **影響**: 該当する版なら CI が落ちます。また `sql` は、20 MB を超える `printf` の結果を、空の値として終了コード 0 で出します。
- **確認方法**（CI か Ubuntu で実行）:
  ```bash
  python3 -c "import sqlite3; d=sqlite3.connect(':memory:'); d.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, 1000); print(sqlite3.sqlite_version, d.execute(\"select printf('%09000d', 1)\").fetchone())"
  ```
- **直し方**: `DataError` になれば問題ありません。`(None,)` が出たら、テストの式を `zeroblob(900000000)` と `zeroblob(9000)` に替えます。あわせて `docs/kaggle_kb.md:113` に `printf` の例外を書き足してください。

## Suggestion

### 3. `--brief` の定石には、リーク利用の印が出ない
- **場所**: `tools/kaggle_kb.py:951-953`（`render_brief`）
- **問題**: `search --scope patterns --category postprocessing --brief` は、`use-test-set-structure-and-train-test-linkage` を id と題名だけで出します。この定石の先頭のカテゴリは `leak_exploitation` ですが、題名からは分かりません。
- **影響**: 「1行だけを読む人にも危ない規則だと分かるようにする」という今回の対応が、`sql` にしか効いていません。テストデータを使う手が、印なしで仮説の候補に残ります（`show` で読めば分かります）。
- **直し方**: `row.get("categories") or [row.get("category")]` に `leak_exploitation` があれば、行に印を付けます。

### 4. 例1で、定石の「避けること」が出なくなった
- **場所**: `survey/kaggle_kb/README.md:88`、`.claude/skills/kaggle-kb/SKILL.md:33`
- **問題**: 定石の `field_did` を NULL にしたので、例1で先に並ぶ定石の行は、この列がすべて空です。差分の前は `anti_pattern` が出ていました。
- **直し方**: 例1の select に `h.anti_pattern` を足します。

## Good
- ファイルの有無を `load()` の1回で決めるようにしたので、実行中にレコードやキューが増減しても、答え・警告・終了コードが食い違いません。テストもあります。
- サロゲートを検証エラーにしたことで、`seal` が書き込みの途中で例外を出してファイルを壊す経路が塞がりました。
- `patterns.categories` を文字列にしても、`pattern_categories` は `kb.patterns` のリストから作るので、1文字ずつに分かれません。
- 文書の例が `categories`・`verdict`・`evidence_level`・`contrast_basis` を出すことを、テストで固定しています。

## 確認した観点
- **問題なし**
  - 評価器: 対象ファイルの変更はありません。
  - 提出と外部への書き込み: 外へ送る処理の追加はありません。
  - 秘密情報: 追加した台帳とレビュー原文に、ローカルの絶対パスやメールアドレスは見つかりません。
  - 削除した関数: `recorded_slugs` などの呼び出しは、コードとテストに残っていません。
- **指摘あり**: 失敗の扱い（1、2）、リークの表示（3）、テスト（1、2）
- **該当するコードなし**: 分割、指標、OOF、学習と推論の一致、テストデータ、アンサンブル、seed
- **`SCHEMA_VERSION`**: 列の意味が変わっても 1 のままです。データベース機能がまだ `main` に無ければ問題ありません（`main` 側は読んでいません）。

## 確認できなかったこと
- テスト・ruff・CI の合否
- 設計文書と台帳に書かれた実行時間、メモリー量、手元の実行結果
- 外部データ・学習済みモデルの規則への適合（コンペが未設定です。この差分には関係しません）

---

## Review by Codex-1 (gpt-6.3-astra)

# コードレビュー結果

対象は `0f0eb8a..c59b1b4` の17コミット、変更9ファイルです。

**Critical 0件、Warning 3件、Suggestion 3件です。**

学習・評価処理に変更はなく、CVやOOFを直接汚染する問題は見つかりませんでした。一方、SQLの集計結果が正常終了しながら変わる問題と、調査対象を誤って選ぶ問題があります。マージ前にW1〜W3の修正を推奨します。

## Critical

該当なし。

## Warning

### W1. SQLiteのバージョンによって、サイズ超過がNULLになり集計結果が変わる

**場所**　`tools/kaggle_kb.py:1655-1656, 1673-1677`、`tests/test_kaggle_kb.py:2130-2143`、`docs/kaggle_kb.md:113`

`SQLITE_LIMIT_LENGTH` の追加により、巨大な値を生成するSQLを制限しています。しかし、SQLiteのバージョンによっては、上限を超えた `printf()` が例外を発生させずに `NULL` を返します。

次のSQLを各SQLiteで実行して確認しました。

```sql
SELECT count(printf('%020000001d', 1));
```

| SQLite | 制限なし | 20,000,000バイト制限 |
|---|---:|---|
| 3.51.0 | 1 | **0、正常終了** |
| 3.54.1 | 1 | エラー |
| 3.55.0 | 1 | エラー |

3.51.0はSQLite CLIの `.limit length` で再現しました。3.54.1と3.55.0では本ツールでも終了コード2を確認しています。

**影響**

`COUNT` などの集計から値が黙って除外されます。同じJSONとSQLでも実行環境によって結果が変わり、調査結果の再現性を損ないます。

また、追加テストの実行条件はPythonの `setlimit` の有無だけなので、リンクされたSQLiteの挙動を区別できません。

**修正案**

- 小さい上限を設定した一時的なインメモリ接続で、`printf` の上限超過時の挙動を検査する。
- `NULL` を返す環境では、該当する関数の利用を明示的に拒否するか、対応するSQLiteを要求する。
- `length(printf(...))` に加えて、`count(printf(...))` が誤った数値で正常終了しない回帰テストを追加する。

### W2. 読み込めない調査キューを空として扱い、調査済みの除外対象を再び候補に出す

**場所**　`tools/kaggle_kb.py:579-585, 625-644, 1156-1162`、`tests/test_kaggle_kb.py:2393-2423`

`read_jsonl()` は読み込み時の `OSError` を記録したあと、空リストを返します。`cmd_queue()` が処理を中止するのは `kb.missing` がある場合だけです。

実データの読み込みをモックで変更して再現しました。

| 条件 | `queue --json` の候補数 | 終了コード |
|---|---:|---:|
| 正常 | 683 | 0 |
| `index.jsonl` が読み取り不能 | 0 | 0 |
| `blocked.jsonl` が読み取り不能 | 684 | 0 |
| `blocked.jsonl` の1行に不正なUTF-8 | 684 | 0 |

異常時は標準エラーに警告が出ますが、最後の2条件では実際に除外対象のコンペが候補へ戻りました。

**影響**

終了コードとJSONを使う自動調査で、未調査コンペがなくなったと誤認したり、調査できないと判断済みのコンペを再調査したりします。

**修正案**

ファイル全体の読み込み失敗を、個別の行の検証エラーと区別して保持してください。少なくとも `queue` コマンドでは、一覧全体を読めなかった場合と、除外対象を確定できない場合に非ゼロで終了させることを推奨します。

`sql` と `build-db` が正常な行だけを利用し、`skipped_files` に問題を残す現在の仕様は維持できます。

### W3. DBの列構成と意味が変わったが、スキーマバージョンが据え置かれている

**場所**　`tools/kaggle_kb.py:1439-1441, 1457-1458, 1514-1525, 1530, 1549`、`docs/kaggle_kb.md:104`

今回、以下の変更が入っています。

- `insights.verdict_when_checked` の追加
- `patterns.categories` の追加
- `heuristics.categories` と `anti_pattern` の追加
- 定石における `heuristics.field_did` の意味の変更

設計文書では列名や意味を変更した際に版を上げると明記されていますが、`SCHEMA_VERSION` は1のままです。

同一の実データから変更前後のDBを生成して比較しました。

| 項目 | 変更前 | 変更後 |
|---|---:|---:|
| `PRAGMA user_version` | 1 | 1 |
| 定石の件数 | 59 | 59 |
| 定石の `field_did` が非NULLの件数 | 59 | 0 |

**影響**

保存済みDBを利用する外部プログラムが、バージョンから新旧の意味を判別できません。既存の集計SQLがエラーを出さず、異なる結果を返す場合があります。

**修正案**

```python
SCHEMA_VERSION = 2
```

`build-db` が生成したファイルについて、`PRAGMA user_version` の値と対応する列構成を検査するテストも追加してください。

## Suggestion

### S1. 順位文字列の正規化がUnicode数字に対応していない

**場所**　`tools/kaggle_kb.py:1144-1149, 1397`、`tests/test_kaggle_kb.py:2242-2255`

`isdecimal()` は全角数字なども受理しますが、`lstrip("0")` が除去するのはASCIIのゼロだけです。

| `solution_ranks` | 変更前 | 変更後 | 期待値 |
|---|---:|---:|---:|
| `["1", "01", "１", "０１", "١"]` | 1 | 4 | 1 |
| `["2", "02", "２"]` | 1 | 2 | 1 |

現行729件には非ASCIIの順位がなく、合計4,587件は変更前後で一致しました。

また、5,000桁の順位を今回のテストでは有効としていますが、既存の `priority()` は引き続き `int()` で失敗します。

**修正案**

`unicodedata.decimal()` で各桁をASCIIに正規化する共通関数を作り、`write_ups` と `priority()` で利用してください。巨大な順位の大小比較には、正規化後の桁数と文字列比較が使えます。

### S2. `search --brief` ではリークカテゴリが引き続き表示されない

**場所**　`tools/kaggle_kb.py:920-924, 951-953, 1032-1035`、`tests/test_kaggle_kb.py:409-415`

通常の `search` と `show` は改善されていますが、以下の検索ではカテゴリが表示されません。

```bash
python3 tools/kaggle_kb.py search --scope patterns \
  --category postprocessing --brief
```

実データの `use-test-set-structure-and-train-test-linkage` が、`leak_exploitation` の表示なしで返ることを確認しました。

**影響**

検索結果を簡易表示で選別する段階で、リーク利用を含む定石を通常の後処理として解釈する余地が残ります。後続の `show` では判別できます。

**修正案**

`render_brief()` でも定石のカテゴリを表示し、追加したカテゴリ表示テストに `--brief` を含めてください。

### S3. SQLiteのサイズ制限エラーが、実際の原因と異なる場合がある

**場所**　`tools/kaggle_kb.py:1673-1677`、`docs/kaggle_kb.md:113-114`

`sqlite3.DataError` を一律に「1つの値が上限を超えた」と説明しています。

上限を10,000バイトに縮小し、6,000文字の値を2列含む行をソートすると、個々の値は上限内でも同じエラーになることを確認しました。SQLiteが作る中間レコードの大きさも制限されるためです。

**修正案**

診断文を「値または処理中のレコードがSQLiteの長さ制限を超えた」とし、列数の削減も対処方法に含めてください。

## Good

| 場所 | 確認結果 |
|---|---|
| `tools/kaggle_kb.py:1352-1355, 1465-1468, 1514-1525` | 全カテゴリの表示と検索用の正規化された表が適切に分離されている。定石59件で確認 |
| `tools/kaggle_kb.py:1343-1348` | 現在の判定と照合時の判定を区別できる。316件のinsightで元データとの一致を確認 |
| `tools/kaggle_kb.py:541-542, 579-585` | 読み込み後のファイル再確認によるキュー状態の不整合を解消している |
| `tools/kaggle_kb.py:35-57, 625-653` | 不正なUTF-8と単独サロゲートを検証エラーとして扱い、正常なJSONL行を保持できる |
| `tools/kaggle_kb.py:1659-1664, 1747-1754` | JSONの列名を考慮したサイズ計算と、`sys.maxsize` を含む引数検証が適切 |
| `tests/test_kaggle_kb.py:2711-2741` | 文書のSQLを実行し、判定に必要な列と並び順を検査している |

## レビュールールの確認状況

| 観点 | 判定 |
|---|---|
| リーク | 学習処理への変更なし。検索結果の表示にS2あり |
| 分割・指標・OOF | 対象コードに変更なし |
| 学習と推論の一致・テストデータ | 対象コードに変更なし |
| スタッキング・アンサンブル | 対象コードに変更なし |
| 評価器・共有fold | 保護対象への変更なし |
| 再現性・失敗の扱い | W1〜W3、S1、S3に指摘あり |
| 提出・外部送信・秘密情報 | 新しい送信処理、シェル実行、秘密情報の埋め込みは見当たらない |
| 外部データ・学習済みモデルの規則 | `competition/competition.toml:37-39` が未設定のため判断不可 |
| テスト | 主要変更を広くカバー。上記の境界条件に追加を推奨 |

## 実行確認と制約

- **pytest 18件合格**。全387件のうち、読み取り専用で実行できるテストを選択。
- `validate`、`index --check`、Ruffのlint・format、`git diff --check` は合格。
- Python 3.9.6、3.14.10、3.14.11で、19テーブル・4ビューのインメモリバックアップ前後の一致と `integrity_check` を確認。
- `validate` の既存警告2件は残っています。今回の差分ではレコード自体に変更はありません。

全テストの実行は、一時領域への書き込みを伴う権限申請が自動承認処理で拒否されました。理由の表示は `approval request failed` のみです。実ファイルの置換テスト、CI環境、並行書き込みの実測は未確認です。

`build-db` の並行実行による古いDBへの上書きは、`docs/kaggle_kb.md:115` に記載された既知の制約として残っています。

今回は個別レビューです。4モデルの統合レビュー結果ではありません。

---

## Review by Codex-2 (gpt-6.2-sol)

`0f0eb8a..c59b1b4` のレビュー結果です。**Critical 0 件、Warning 2 件、Suggestion 3 件**です。CV・OOF・評価指標の算出を直接変える差分はありません。

## Critical

該当なし。

## Warning

1. **互換性が変わった SQLite のスキーマに、同じバージョン番号が付きます。** 現行データの定石 59 件について、`heuristics.field_did` に値がある件数は旧版で 59、新版で 0 でした。新版では値が `anti_pattern` に移っていますが、`PRAGMA user_version` は両方とも `1` です。保存済み DB を読む集計が、同じ版として扱いながら異なる結果を返します。設計文書どおり `SCHEMA_VERSION` を `2` に上げ、書き出した DB の `user_version` をテストしてください。 [tools/kaggle_kb.py:1516](tools/kaggle_kb.py:1516) · [tools/kaggle_kb.py:1530](tools/kaggle_kb.py:1530) · [docs/kaggle_kb.md:104](docs/kaggle_kb.md:104)
2. **キューの読み込みに失敗しても、`queue --json` が終了コード `0` を返します。** 読み込みエラーを模擬したところ、`index.jsonl` を読めないと空配列が返り、`blocked.jsonl` を読めないと除外対象が調査候補に戻りました。標準エラー出力には警告が出ますが、終了コードと JSON で動く調査ジョブは、調査完了と誤認したり、除外済みのコンペを再調査したりします。`queue` は必要なファイルの読み込みに失敗した場合、ファイル名を報告して候補を出す前に非ゼロで終了させ、両方のケースをテストしてください。 [tools/kaggle_kb.py:625](tools/kaggle_kb.py:625) · [tools/kaggle_kb.py:1156](tools/kaggle_kb.py:1156) · [survey/kaggle_kb/README.md:170](survey/kaggle_kb/README.md:170)

## Suggestion

1. **`write_ups` が同じ順位を表記違いで重複集計します。** `["1", "01", "１", "٠١"]` は検証を通り、旧版では 1 件、新版では 3 件になりました。現行データには該当行がありませんが、今後の取り込みで集計が変わります。各桁を ASCII の数字に正規化してから先頭ゼロを除き、整数変換を避けたまま重複を除いてください。 [tools/kaggle_kb.py:1397](tools/kaggle_kb.py:1397) · [tests/test_kaggle_kb.py:2242](tests/test_kaggle_kb.py:2242)
2. **SQL のサイズ超過メッセージが、行の超過を単一値の超過と報告します。** 上限を 4,096 バイトにした検証で、2,500 バイトの値を二つ持つ行を実体化すると `SQLITE_TOOBIG` になり、「1 値が 4,096 バイトを超えた」と表示されました。原因の切り分けを誤らせるため、メッセージと設計文書に、SQLite が内部で組み立てる行にも上限がかかる場合を記載してください。 [tools/kaggle_kb.py:1673](tools/kaggle_kb.py:1673) · [docs/kaggle_kb.md:114](docs/kaggle_kb.md:114)
3. **SQLite 化の作業記録が未反映です。** 指摘台帳の D2-15 は未対応で、`TODO.md` と開発ログからはスキーマの変更や確認結果を追えません。統合時に両方へ追記し、台帳から参照できるようにしてください。 [docs/guardrail_audit/findings_status_kb_db.tsv:38](docs/guardrail_audit/findings_status_kb_db.tsv:38) · [TODO.md:83](TODO.md:83)

## Good

- リークに関する分類を確認しました。現行 DB では `leak_exploitation` を持つ定石 3 件と insight 5 件を `categories` から識別でき、文書の SQL 例にもカテゴリ・判定・根拠の強さ・比較根拠が出ます。
- 評価器・共有 fold・提出経路に変更はなく、追加コードに外部送信、シェル起動、秘密情報の取り扱いは見当たりません。前処理の fit、分割、指標、OOF、学習と推論の一致、テストデータ、アンサンブル、実験 seed・成果物は該当する変更がありません。
- 読み取り専用で実行できる pytest 18 件、`validate`、`index --check`、変更 Python ファイルの Ruff 検査、`git diff --check` は通過しました。全テストは一時ディレクトリを作れず、権限昇格も `approval request failed` で拒否されたため、実ファイルへの書き出しテストは未確認です。並行する `build-db` の上書き競合は設計文書に記載済みです。
- 過去コンペの出典と主張の一致、実データでの CV の妥当性、現コンペの外部データ・事前学習モデル利用規則への適合性は、この差分からは判断できません。

---

## Review by CodeRabbit

_CodeRabbit skipped: `cr` CLI not installed (`curl -fsSL https://cli.coderabbit.ai/install.sh | sh`)._

---

_Generated by review4 skill_
