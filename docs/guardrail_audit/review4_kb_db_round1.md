# Code Review Results (5-Reviewer Parallel Review)

**Scope**: branch (effective: branch)
**Reviewers**: Claude-1=opus, Claude-2=sonnet (effort=max) / Codex-1=gpt-6.3-astra, Codex-2=gpt-6.2-sol (reasoning=xhigh) / CodeRabbit

---

## Review by Claude-1 (opus)

# レビュー結果: kaggle_kb の `sql` / `build-db`（2aa3d75..f1a9901）

Critical はありません。評価器・fold・実験コードには触れておらず、CV を直接変える変更ではありません。

Warning は4件です。1〜3 は、検証設計や仮説出しの材料が黙って抜けたり、未照合やリークの印が消えたりする問題です。列名を変える修正を含むので、マージ前に直すことを勧めます。

この環境ではシェルが使えず、テストも SQL も実行していません。件数は JSON を検索して数え、挙動はコードから読み取りました。

## Critical

なし。

## Warning

### 1. 定石をカテゴリやドメインで絞ると、`search` なら出る定石が SQL では黙って抜ける

- **場所**: `tools/kaggle_kb.py:1437`、`:1406`、`survey/kaggle_kb/README.md:87`、`.claude/skills/kaggle-kb/SKILL.md:32`
- **問題（カテゴリ）**: `heuristics.category` は、定石の先頭のカテゴリだけです。
  - 例1の `category = 'validation_strategy'` で出る定石は3件です。`search --scope patterns --category validation_strategy` は、2つ目以降のカテゴリも見るので 14 件が対象です（`tools/kaggle_kb.py:766`）。
  - 例1の結果は insight 46 件と合わせて 49 行です。既定の 50 行に収まるので「N more rows」も出ず、全件に見えます。
  - README:122 に注意書きはありますが、SKILL.md には無く、「全件から SQL で引く」と書いてあります。
- **問題（ドメイン）**: `domains` が空の定石は、全ドメイン向けという意味です（`PATTERN_BRIEF.md:38`）。DB では `pattern_domains` に行が無いだけなので、`tabular` で絞ると6件しか出ません。`search` なら 44 件です。この違いは README にもありません。
- **影響**: 抜ける 11 件には、次のような CV の信頼性に関わる定石が含まれます。検証設計の段階で例1を使うと、リークを防ぐ定石が候補に出ません。
  - `compute-target-encoding-out-of-fold-with-regularization`
  - `adversarial-validation-for-test-like-rows`
  - `soft-pseudo-labels-per-fold-in-several-rounds`
- **修正**:
  - 次のビューを足し、例1をこれとの join に変えます。修正後は 60 行になるので、`--limit 100` も付けます。

    ```sql
    -- heuristic_categories
    SELECT DISTINCT 'pattern' AS level, pattern_id AS id, category FROM pattern_categories
    UNION ALL
    SELECT 'insight', id, category FROM insights
    ```

  - `heuristics.category` は `primary_category` に改名します。古い書き方は、黙って抜けずにエラーになります。
  - README に「`pattern_domains` に行が無い定石は全ドメイン向け」と書きます。
  - 全カテゴリ・全ドメインで、`search --scope patterns` と SQL の id の集合が一致するテストを足します。今の文書のテスト（`tests/test_kaggle_kb.py:2035`）は、1行以上出ることしか見ていません。

### 2. 2つ目の例が判定とカテゴリを出さず、リークの利用や未照合の規則が普通の規則に見える

- **場所**: `survey/kaggle_kb/README.md:90`、`:113`、`.claude/skills/kaggle-kb/SKILL.md:33`
- **問題**: この例が出すのは `level`・`id`・`seen_in`・`rule` だけです。`high_shakeup` で引くと次のものが混ざりますが、出力では見分けられません。
  - `leak_exploitation` の insight: `LANL-Earthquake-Prediction/i1`、`petfinder-pawpularity-score/i3`
  - 先頭のカテゴリが `leak_exploitation` の定石: `use-test-set-structure-and-train-test-linkage`
  - 未照合の insight: `llm-detect-ai-generated-text/i3` と `i8`
- **影響**: SKILL.md は、`leak_exploitation` を仮説にしないこと（57行）と、未照合の insight の扱い（45行）を決めています。この出力からは、どちらも守れません。README:113 が経験則を「そのまま試せる規則」と定義している点も、これと矛盾します。
- **修正**:
  - 例に `h.category` と `h.verdict` を足します。
  - README:113 は「条件と判定を確かめてから仮説にする規則。`leak_exploitation` は記録として読む」という趣旨に直します。
  - 該当する insight だけで 159 件あり、既定の 50 行で切れます。`--limit` かカテゴリの条件も付けてください。

### 3. 照合の範囲と「推測」の印が、SQL の出力では消える

- **場所**: `tools/kaggle_kb.py:1445`、`:1360-1362`、`:1376-1378`（守れていない決まりは `:438-441` のコメント）
- **問題**:
  - コメントは、判定を出す所すべてに範囲を出し、照合の範囲外のフィールドには必ず印を付けると決めています。`insights.verdict` には範囲が無く、`what_separated_top`・`baseline`・`leaderboard_note`・`solutions` には印がありません。
  - `heuristics` に `contrast_basis` がありません。`inferred`（9件）の `field_did` が、根拠のあるものと同じに見えます（例: `llm-detect-ai-generated-text/i6`）。
  - `field_did` は「ほかの参加者がしたこと」で、避けるべきこととは限りませんが、列名は `avoid` です。`birdclef-2024/i2` では、`rule` がファイル平均を混ぜるよう勧め、`avoid` には 31 位が同じことをした記述が入ります。
- **影響**: 範囲の表示は、訂正前の主張が要約に残っていた実例を受けて入れた対策です（`docs/kaggle_kb.md:50`）。`.sqlite` を pandas や DB Browser で開く人には、README の注意も届きません。
- **修正**:
  - `avoid` を `others_did` のような中立の名前にし、`contrast_basis` の列を足します。
  - 列の定義に `verdict TEXT /* covers winners_did, impact, ranks only */` のようなコメントを書きます。SQLite は定義文を `sqlite_master.sql` に残すので、README の例5でも見えます。

### 4. `metric` の無い調査キューの行が1行あると、`sql` と `build-db` がどの文でも落ちる

- **場所**: `tools/kaggle_kb.py:1349`、`:234`、`:1465`、`:1518`、`:1539`
- **問題**: `QUEUE_ROW` の `metric` は省略できますが、`queue_rows()` は既定値を入れていません。`leaderboard_note`、`score`、`note`、`quote` には入れてあります。
  - `metric` が無い行があると、`row["metric"]` が `KeyError` になります。
  - `cmd_sql` は `build_database()` を `try` の外で呼び、`cmd_build_db` は `OSError` と `sqlite3.Error` しか受けません。どちらもトレースバックで終わります。
- **影響**: いまの 729 行にはすべて `metric` があるので、まだ起きていません。ただし `docs/kaggle_kb.md:65` は行を手で足す運用を書いており、`validate` はその行を通します。
- **修正**: `yield {"metric": None, **row, ...}` にします。省略できる項目をすべて外したデータで `build-db` が通るテストも足します（今のテストは `metric=None` だけです）。

## Suggestion

5. **`write_ups` が「順位の数」になっていない**（`tools/kaggle_kb.py:1351`、README:136）
   - 重複と、`all solutions`・`?`（93 行にある）も数えています。`indoor-location-navigation` は 29 になりますが、順位は 21 通りです。
   - `len({r for r in row["solution_ranks"] if r.isdigit()})` にすると、`priority()` の数え方とも揃います。
6. **調査できなかったコンペをあとで記録すると、CI が分かりにくい形で落ちる**（`tools/kaggle_kb.py:1251` と `:1352`、`tests/test_kaggle_kb.py:1595`）
   - `blocked.jsonl` の行が残っていると、`stats` は blocked、DB は recorded と数えます。`validate` は通るのに、一致を確かめるテストが落ちます。
   - `stats` の blocked から記録済みを除くか、`validate` で警告してください。
7. **`sql --json` が、明示した `--limit` を黙って無視する**（`tools/kaggle_kb.py:1556-1567`）
   - `search`・`similar`・`queue` は JSON にも `--limit` を効かせます。併用を引数の誤りにするか、効かせるほうが安全です。
8. **`recorded_slugs()` と同じ規則を書き直している**（`tools/kaggle_kb.py:1346`）
   - `queue` コマンドと同じ `recorded_slugs(kb.root)`（`:1119`）を使えば、判定がずれません。
9. **実装と合わない文言が3か所ある**
   - `:1458-1459` の docstring は、重複が1行になると書いています。`position` を持つ表（`pattern_categories` など）では2行になります。
   - `:1209` の `skipped an invalid file` は、一部だけ壊れた照合ファイルにも出ます。その中の正しい判定は DB に入ります。
   - `docs/kaggle_kb.md:84` の「`show` と食い違うことはない」は、`sql` だけに当てはまります。`build-db` のファイルは、作った時点の写しです。
10. **作業の記録が無い**
    - `TODO.md` と `logs/` に、この変更の記載がありません（`AGENTS.md` の標準ルール）。

## Good

- `sql` の読み取り専用は、文字列の検査ではなく SQLite の authorizer の許可リストで実現しています。複文、`ATTACH`、`VACUUM INTO`、`RETURNING` 付きの削除までテストがあります。
- `build-db` は `application_id` で自分のファイルだけを見分け、一意な一時ファイルから置き換えます。書き込みに失敗しても元のファイルが残ることを、テストで確かめています。
- DB を `load()` の結果から組み立て、`stats`・`show` と突き合わせるテストがあります。文書に載せた SQL もテストで実行しています。

## 確認した観点

| 結果 | 観点 |
|---|---|
| 問題なし | 評価器（対象ファイルに変更なし）、提出と外部への書き込み（外へ送る処理も秘密情報の出力もない） |
| 指摘あり | リークとルール（1、2）、失敗の扱い（4）、テスト（1、4） |
| 該当するコードなし | 分割、指標、OOF、学習と推論の一致、テストデータ、スタッキングとアンサンブル、再現性（seed と成果物） |
| 確認できなかった | テストの合否、SQL の実際の出力、Python 3.9・Linux の CI・Windows での動作、「約 0.2 秒」の実測 |

---

## Review by Claude-2 (sonnet)

# レビュー結果(`2aa3d75..HEAD`)

学習・推論・評価のコードには触れていないので、CV や OOF を直接壊す変更はありません。ただし、SQL で経験則を引くと結果が黙って欠けることがあります。Critical と Warning はマージ前に直すことを勧めます。

このセッションにはシェルが無いため、テストも SQL も実行していません。件数はデータファイルを grep して数えた値です。

## Critical

### C1. 1番目の例のクエリが、該当する定石の大半を落とす

**場所:** `tools/kaggle_kb.py:1437`、`survey/kaggle_kb/README.md:87`、`.claude/skills/kaggle-kb/SKILL.md:32`

- **問題:** `heuristics.category` は、定石の先頭カテゴリだけです。`validation_strategy` を持つ定石は14件ありますが、例のクエリが返すのは3件です。`search --category` は何番目のカテゴリにも一致するので、2つの経路で答えが違います。
- **影響:** 落ちる11件には、`compute-target-encoding-out-of-fold-with-regularization`(リーク防止)や `adversarial-validation-for-test-like-rows` が入っています。今の結果は49行(insight 46 + 定石 3)で、打ち切りの表示も出ません。SKILL は「全件から SQL で引く」と案内しているので、エージェントは全件だと受け取ります。
- **直し方:** ビューを1つ足し、例ではそれと結合します。

```sql
-- VIEWS に heuristic_categories を追加
SELECT DISTINCT 'pattern' AS level, pattern_id AS id, category FROM pattern_categories
UNION ALL SELECT 'insight', id, category FROM insights

-- 例のクエリ
select h.level, h.id, h.competitions, h.verdict, h.rule, h.avoid from heuristics h
join heuristic_categories c on c.level = h.level and c.id = h.id
where c.category = 'validation_strategy' order by h.level desc, h.competitions desc
```

直すと60行になるので、例には `--limit 100` も必要です。今のテスト(`tests/test_kaggle_kb.py:2035`)は1行でも返れば通ります。2番目のカテゴリで定石が返ることを確かめるテストを足してください。

## Warning

### W1. `metric` の無いキュー行が1つあると、`sql` と `build-db` がすべて落ちる

**場所:** `tools/kaggle_kb.py:1349-1354`、`:1465`、`:234`

- **問題:** `metric` は任意項目なので `validate` は通ります。しかし `row[key]` が `KeyError` になり、キュー以外の問い合わせもトレースバックで失敗します。
- **発生条件:** 今の729行はすべて `metric` を持つので、まだ起きません。行を手で足す運用(`docs/kaggle_kb.md:65`)で起こり得ます。
- **直し方:** `yield {"metric": None, **row, ...}` にし、`metric` の無い行のテストを足します。

### W2. ドメインで絞ると、全ドメイン共通の定石が落ちる

**場所:** `tools/kaggle_kb.py:1405-1408`、`README.md:134`

- **問題:** `domains: []` は「どのドメインにも当てはまる」という意味で、`search`(`:766`)もそう扱います。`pattern_domains` には行が無いので、結合して `domain = 'audio'` で絞ると、59件中38件の共通定石が消えます。README にこの説明はありません。
- **直し方:** README に意味を書き、次の形の例を載せます。

```sql
select id, statement from patterns p
where not exists (select 1 from pattern_domains d where d.pattern_id = p.id)
   or exists (select 1 from pattern_domains d where d.pattern_id = p.id and d.domain = 'audio')
```

### W3. `heuristics` では、裏の取れていない内容を見分けられない

**場所:** `tools/kaggle_kb.py:1436-1447`、`README.md:90,118`、`SKILL.md:33`

- **`contrast_basis` の列が無い:** SKILL は `inferred` を仮説扱いにするよう指示していますが、該当する9件を区別できません。
- **2番目の例に信頼度が無い:** `verdict` も `evidence_level` も選んでいません。`search` や `similar` は信頼度を必ず表示します。
- **`avoid` の意味がずれる:** insight では `field_did`(他の参加者がしたこと)が入ります。判定の対象外で、避けるべきこととは限りません。`birdclef-2024/i2` は規則が「ファイル平均を混ぜる」なのに、`avoid` に「rank 31 blended 75% file mean …」が出ます。
- **直し方:** insight の `avoid` は NULL にし、`field_did` と `contrast_basis` を別の列にします。2番目の例には `h.verdict, h.evidence_level` を足します。
- **関連1:** 定石の `verdict` は NULL なので、`where verdict <> 'unsupported'` と書くと定石が全部消えます。NULL ではなく文字列を入れると防げます。
- **関連2:** `sql` で引く `what_separated_top` や `solutions` には「判定の対象外」の印が付きません。`SKILL.md:48` の注意に `sql` も加えてください。

### W4. `queue.write_ups` が README の説明と違う

**場所:** `tools/kaggle_kb.py:1351`、`README.md:136`

- **問題:** README は「writeup がある順位の数」としていますが、実際は重複、`"all solutions"`、`"?"` も数えます。`inaturalist-2019-fgvc6` は `["?"]` だけで1になります。`uw-madison-gi-tract-image-segmentation` は21ですが、順位は17種類です。
- **影響:** この列で調査対象を並べたり絞ったりすると、選び方を誤ります。
- **直し方:** `len({r for r in row["solution_ranks"] if r.isdigit()})` にします。

## Suggestion

- **`stats` と `sql` の数が食い違う経路があります(`:1251`)。** blocked の slug にあとでレコードを足すと、`stats` は blocked、`queue` 表は `recorded` と数えます。`validate` は通るのに、実データの一致テストだけが落ちます。同じ domain を2回書いたレコードでも同様です。
- **`.sqlite` に作成元の記録がありません。** 古いファイルや、不正なレコードを除いて作ったファイルを、後から見分けられません。作成日時と除いたファイルを持つ `build_info` 表があると防げます。
- **`README.md:113` の「そのまま試せる規則」は言い過ぎです。** `leak_exploitation` の項目も入るので、`SKILL.md:57` と同じ注意を足してください。
- **開発ログと TODO.md に、`sql` / `build-db` の記録がありません**(AGENTS.md の標準ルール)。
- **docstring の不正確さ(`:1458`)。** 「2回書いた値は1行になる」は、`position` を持つ表では成り立ちません。

## Good

- 正本は JSON のままで、`sql` は毎回メモリ上に組み立てます。判定は `load()` の結果を使うので、`stale` の扱いが `show` とずれません。
- `sql` は authorizer で読み取りだけを許し、書き込み系の文でファイルが増えないこともテストしています。
- `build-db` は自分のファイルかをヘッダーで確かめ、一時ファイルから置き換えます。失敗時に古いファイルが残ることもテストがあります。

## ルールの確認状況

| 区分 | 項目 |
|---|---|
| 問題なし | 評価器(対象ファイルの変更なし)、提出と外部への書き込み(ローカルのみ)、秘密情報、再現性 |
| 一部不足 | テスト(上の C1、W1、W4 の経路が未検証) |
| 対象外 | リーク、分割、指標、OOF、学習と推論の一致、テストデータ、スタッキング、`[rules]` |
| 未確認 | テストと ruff の実行結果、Python や SQLite の版による差、Windows での動作 |

---

## Review by Codex-1 (gpt-6.3-astra)

# コードレビュー

対象は `2aa3d75..f1a9901` の3コミット、変更6ファイルです。

**Critical なし、Warning 5件、Suggestion 5件です。**

評価器や学習処理への変更はありません。ただし、追加されたデータベースには、実際の調査件数を過大集計する問題と、データ欠損を正常な空結果として扱う問題があります。マージ前の修正を推奨します。

## Critical

該当なし。

今回の変更から、CV スコアを直接汚染するリーク、fold の不整合、評価指標の変更は見つかりませんでした。

## Warning

### W1. `write_ups` が実際の順位数を過大集計する

**`tools/kaggle_kb.py:1351`、`survey/kaggle_kb/README.md:136`**

```python
"write_ups": len(row["solution_ranks"]),
```

README では「writeup がある順位の数」と定義していますが、重複順位や順位を表さない文字列も数えています。

実データで確認しました。

| コンペ | `solution_ranks` | 現在値 | 異なる数値順位の数 |
|---|---|---:|---:|
| kaggle-survey-2022 | `["1", "1", "1"]` | 3 | 1 |
| nfl-playing-surface-analytics | `["all solutions"]` | 1 | 0 |
| g-research-crypto-forecasting | `["1", "2", "3", "7", "9", "13", "all solutions"]` | 7 | 6 |

全729コンペのうち**158件で不一致**があり、合計は4,874件に対して4,587順位でした。

上位・下位解法の比較材料が豊富なコンペを選ぶ際に、調査対象の優先順位を誤ります。

**修正案**

```python
"write_ups": len({
    int(rank)
    for rank in row["solution_ranks"]
    if rank.isdecimal() and int(rank) > 0
}),
```

重複、`"?"`、`"all solutions"` を含む回帰テストも追加してください。

### W2. キューファイルの欠損が正常な0件として返る

**`tools/kaggle_kb.py:556-559, 1344-1354, 1511-1528, 1538-1544`**

既存の `queue` コマンドは `queue/index.jsonl` が存在しなければ終了コード1を返します。一方、追加されたコマンドでは欠損の警告が利用者に伝わりません。

ファイル欠損を模擬して再現しました。

| 操作 | 終了コード | 結果 |
|---|---:|---|
| `queue --json` | 1 | 欠損を報告 |
| `sql "select count(*) from queue"` | 0 | 0件、警告なし |
| `build-db` | 0 | 空の queue を持つDBの書き出し処理へ進む |

`docs/kaggle_kb.md:65` にあるとおり、この一覧はリポジトリ内の処理から再生成できません。調査対象が存在しないと誤認する原因になります。

**修正案**  
`sql` と `build-db` でもキュー欠損を明示的に報告してください。特に `build-db` は、不完全なDBで既存ファイルを置き換える前に停止することを推奨します。空ファイルと欠損ファイルを区別するテストも必要です。

### W3. 検証を通ったキューでも `KeyError` が発生する

**`tools/kaggle_kb.py:222-238, 1344-1354, 1422-1425, 1465`**

`QUEUE_ROW` では `metric` が省略可能ですが、SQLite への変換時には必須キーとして参照しています。

実データのキュー1行から `metric` を省略すると、次の結果になりました。

- `validate` は終了コード0
- `sql` と `build-db` は `KeyError: 'metric'`

`competitions` だけを検索するSQLまで実行できなくなります。

**修正案**

```python
yield {
    "metric": None,
    **row,
    "write_ups": ...,
    ...
}
```

`tests/test_kaggle_kb.py:1561` は `metric=None` を検査していますが、キー自体がない場合も追加してください。

### W4. `build-db` の確認後に出力先が変わると上書きする

**`tools/kaggle_kb.py:1484-1508, 1511-1518`**

出力先の所有確認と `-wal`・`-journal` の確認を、DB構築前に一度だけ実施しています。その後、無条件で `os.replace()` を呼びます。

別プロセスが構築中に同名ファイルを作成したり、既存DBへの書き込みを開始したりすると、事前確認の結果が古くなります。

「自分が作ったファイルだけを置き換える」という仕様を並行実行時に保証できません。

**修正案**

- 出力先単位で書き出しを排他制御する。
- 一時DBの完成後、置換直前にも所有情報・ファイルの同一性・関連ファイルを再確認する。
- 新規作成時は既存ファイルを上書きしない操作を使用する。
- 構築中に出力先の状態が変化する回帰テストを追加する。

この指摘はコード上の競合条件から判断しました。実ファイルを使った並行実行は未確認です。

### W5. `--json` が不正なJSONを成功扱いで出力する

**`tools/kaggle_kb.py:1565-1567`**

次のSQLで再現しました。

```bash
python3 tools/kaggle_kb.py sql "select 1e999 as n" --json
```

```text
[
  {
    "n": Infinity
  }
]
```

終了コードは0です。Python 3.9と3.14の両方で確認しました。

`Infinity` は標準JSONの数値として扱えないため、後続処理のパーサーによって結果が変わります。数値集計の異常も見逃されます。

**修正案**

```python
try:
    output = json.dumps(
        objects, indent=2, ensure_ascii=False,
        default=str, allow_nan=False,
    )
except ValueError as exc:
    print(f"statement: {exc}", file=sys.stderr)
    return 2
print(output)
```

## Suggestion

### S1. 経験則の検索例に根拠の種類と判定を表示する

**`.claude/skills/kaggle-kb/SKILL.md:31-40`、`survey/kaggle_kb/README.md:89-90`、`tools/kaggle_kb.py:1436-1447`**

`high_shakeup` の検索例では `category`、`verdict`、`evidence_level` が表示されません。

実際に検索すると183件あり、`leak_exploitation` の経験則や未照合の insight も含まれます。また、全316件の insight のうち9件は `contrast_basis = 'inferred'` で、そのうち2件には `supported` が付いています。

`field_did` を `avoid` として読む際に、推測と確認済みの事実を区別しにくくなります。

**修正案**  
`heuristics` に `contrast_basis` を追加し、検索例にも `category`、`verdict`、`evidence_level` を含めてください。特にリーク関連の経験則を現在のコンペで利用できるか判断する際に役立ちます。

### S2. `stats` とSQLの集計規則を統一する

**`tools/kaggle_kb.py:1238, 1251, 1352, 1465`、`tests/test_kaggle_kb.py:1581-1597`**

検証を通る入力でも次の不一致を再現しました。

| 条件 | `stats` | SQL |
|---|---:|---:|
| 同一コンペの `domains` に同じ値を追加 | 8 | 7 |
| 記録済みコンペを `blocked` にも追加 | 2 | 1 |

前者はSQL側の重複排除、後者は `recorded` の優先によるものです。現在の実データでは一致しています。

**修正案**  
`stats.by_domain` はコンペ内で重複排除し、`blocked` はSQLの `blocked_reason IS NOT NULL` と対応させるなど、同じ定義で比較してください。

### S3. `ORDER BY` がない結果の順序に依存しない

**`tools/kaggle_kb.py:1455-1459`、`tests/test_kaggle_kb.py:1613-1692, 1708-1709`**

挿入前のソートだけでは、SQLの返却順序を保証できません。SQLiteの `reverse_unordered_selects` を有効にすると、同じDBでも先頭の経験則が変わることを確認しました。

**修正案**  
順序を検査するテストには明示的な `ORDER BY` を追加してください。順序が仕様に含まれない場合は集合などで比較し、docstring の順序保証も修正してください。

### S4. `--limit` 指定時も全行をメモリに保持している

**`tools/kaggle_kb.py:1544, 1568-1570`**

`fetchall()` の後に表示件数を制限しています。大きなJOINでは、数行しか表示しなくても全結果分のメモリが必要です。

**修正案**  
通常出力では先頭N行だけを保持し、残りはカーソルを逐次走査して件数だけ数えてください。現在の残件数表示も維持できます。

### S5. インメモリDBの接続を明示的に閉じる

**`tools/kaggle_kb.py:1461, 1516, 1539`**

`cmd_sql()` と `cmd_build_db()` が取得した接続を閉じていません。Python 3.14で `ResourceWarning: unclosed database` を確認しました。

CLIを繰り返し呼ぶテストや、将来のライブラリ利用で不要なメモリが残る原因になります。

**修正案**

```python
with closing(build_database(kb)) as database:
    ...
```

DB構築中に例外が発生した場合も接続を閉じるようにしてください。

## Good

| 該当箇所 | 評価 |
|---|---|
| `tools/kaggle_kb.py:1293-1304` | 既存の検証済み判定を再利用し、`stale` の判定規則を一元管理している。全316件で既存処理との一致を確認した。 |
| `tools/kaggle_kb.py:1431-1447` | `DISTINCT` により同一コンペの複数 insight を重複集計しない。全59件の定石で根拠コンペ数が一致した。 |
| `tools/kaggle_kb.py:1463-1466` | レコード値をパラメータとして渡しており、調査テキストをSQL構文に直接埋め込んでいない。 |
| `tools/kaggle_kb.py:1531-1555` | SQLiteの authorizer を採用し、通常の書き込み・DDL・PRAGMA・複数文の拒否を確認できた。 |
| `tools/kaggle_kb.py:1499-1508` | 一時DBを完成させてから置換するため、通常の書き出し失敗で既存DBを壊しにくい。 |
| `tests/test_kaggle_kb.py:1722-1797, 1905-2013` | 判定の陳腐化、重複集計、既存ファイル保護、書き込み失敗を対象とするテストが充実している。 |

## レビュールールの確認結果

| 観点 | 判定 |
|---|---|
| リーク・分割・指標・OOF | 今回の変更による直接的な問題なし。学習・評価処理の変更なし |
| 学習と推論の一致・テストデータ | 対象処理への変更なし |
| スタッキング・アンサンブル | 対象処理への変更なし |
| 評価器・凍結対象 | 変更なし |
| 再現性・失敗の扱い | W1〜W5、S2〜S5に指摘あり |
| 提出・アップロード・シェル・秘密情報 | 提出経路の変更、外部送信処理、秘密情報の埋め込みなし |
| テスト | 主要機能をカバー。上記の境界条件には追加が必要 |

## 実行確認と制約

- `git diff --check` は正常終了。
- 実データを使った読み取り専用テストは **5件合格**。
- 45コンペ、534解法、316 insight、59定石、375経験則を確認。
- インメモリDBの整合性検査とバックアップ後の18テーブル・2ビューの一致を確認。
- Python 3.9.6、3.14.10で主要なSQL動作を確認。

ファイル書き込みを伴うテスト全276件の実行は、読み取り専用環境での権限申請が拒否されたため完走確認できていません。実際の学習データに対するリーク、CVの妥当性、個々の過去コンペの出典の正確性、現コンペの外部データ利用規約への適合性も、この差分だけでは判断できません。

**結論として、設計の基本方針は妥当です。特に実データで発生している W1 と、欠損を正常扱いする W2 を優先して修正してください。**

---

## Review by Codex-2 (gpt-6.2-sol)

## Critical

該当なし。`2aa3d75..HEAD` に、CV や OOF の算出に影響する変更は見つかりませんでした。

## Warning

1. **検証方針の検索例が、該当する定石14件のうち11件を落とします。** README とスキルの例は `heuristics.category` を絞りますが、定石では先頭カテゴリしか入っていません。現行データでは、たとえば OOF で target encoding を計算する定石が表示されず、検証設計の調査に漏れが出ます。定石は `pattern_categories` を `EXISTS` で検索し、insight は従来どおり `category` で絞ってください。SQL の例を検査するテストには、2番目以降のカテゴリだけが一致する定石を含めてください。 [README.md:87](survey/kaggle_kb/README.md:87) · [SKILL.md:32](.claude/skills/kaggle-kb/SKILL.md:32)

2. **`build-db` は、出力先の確認後に別プロセスが作ったファイルを上書きできます。** 所有者とジャーナルの検査を済ませてから一時 DB を作り、最後に無条件で `os.replace()` します。その間に別のファイルや SQLite のジャーナルが作られると、既存データを失うか、書き出した DB が壊れる可能性があります。初回は出力先が存在すれば失敗する方法で公開し、既存 DB の再生成は SQLite のトランザクション内で `application_id` を確認して更新してください。 [tools/kaggle_kb.py:1506](tools/kaggle_kb.py:1506) · [tools/kaggle_kb.py:1514](tools/kaggle_kb.py:1514)

3. **任意項目の `metric` を省いたキュー行があると、SQL と DB 書き出しが両方失敗します。** スキーマ検証を通る行で `KeyError: 'metric'` を再現しました。全テーブルを先に組み立てるため、キューを参照しない SQL も使えなくなります。`queue_rows()` で省略時の `metric` を `None` に補い、`null` とキーの省略を両方テストしてください。 [tools/kaggle_kb.py:234](tools/kaggle_kb.py:234) · [tools/kaggle_kb.py:1465](tools/kaggle_kb.py:1465) · [tests/test_kaggle_kb.py:1561](tests/test_kaggle_kb.py:1561)

4. **`queue.write_ups` を順位数として使うと過大集計になります。** README は「writeup がある順位の数」と説明していますが、実装はリストの長さを返します。現行データでは `kaggle-survey-2022` の `["1", "1", "1"]` が3件になり、`g-research-crypto-forecasting` では `"all solutions"` も1順位分に数えます。順位数を出すなら数値順位を正規化して重複を除き、掲載項目数を出すなら列名と説明をその定義に揃えてください。 [tools/kaggle_kb.py:1351](tools/kaggle_kb.py:1351) · [README.md:136](survey/kaggle_kb/README.md:136)

5. **キューの索引がなくても、SQL は警告なしで0件を返します。** `queue/index.jsonl` が欠けると `load()` は警告を保持しますが、`sql` と `build-db` はそれを表示しません。`queue` コマンドが終了コード1を返す条件で、SQL の件数は0、終了コードは0になることを確認しました。索引の欠落を両コマンドで明示し、有効な空キューと区別できるようにしてください。 [tools/kaggle_kb.py:556](tools/kaggle_kb.py:556) · [tools/kaggle_kb.py:1714](tools/kaggle_kb.py:1714)

## Suggestion

- **ドメイン別の件数は `stats` と SQL で数え方を揃えてください。** 同じドメインを1レコードに重複して書いても検証を通ります。重複を1件加えると、`stats` は3件、SQL は2件になりました。`stats` でもコンペごとにドメインを重複排除し、両者の一致をテストしてください。 [tools/kaggle_kb.py:1238](tools/kaggle_kb.py:1238) · [tools/kaggle_kb.py:1465](tools/kaggle_kb.py:1465)
- **`--json` では非有限値を明示的に扱ってください。** `SELECT 1e999 AS result` が終了コード0で `Infinity` を出力し、厳密な JSON パーサーでは読めません。`allow_nan=False` を指定し、直列化できない値は理由を示して終了コード2にしてください。 [tools/kaggle_kb.py:1566](tools/kaggle_kb.py:1566)
- **タブ区切り出力は表示する行だけ保持してください。** `--limit` を指定しても `fetchall()` が全行をメモリに置くため、大きな結合では少数行の表示でも処理が失敗し得ます。カーソルを順次読み、表示分だけ保持して残りを数えれば、現在の件数表示も維持できます。 [tools/kaggle_kb.py:1544](tools/kaggle_kb.py:1544)

## Good

- 評価器、指標、共有 fold、リーク、OOF、学習と推論の一致、テストデータ、アンサンブル、実験の再現性、提出経路を差分で確認し、影響する変更は見つかりませんでした。追加 CLI にシェル起動、認証情報の扱い、外部送信はありません。
- 現行データで `validate` と `index --check` が成功しました。実データと文書例を使う pytest 5件、SQL の追加確認7件、変更した Python ファイルの Ruff 検査が通りました。SQL の書き込み、`ATTACH`、複数文も拒否されることを確認しました。

## 確認できなかったこと

実コンペでの学習・推論・提出や、参照先の根拠とコンペごとの外部データ利用規則への適合は、この差分からは確認できません。ファイル書き出しを含む pytest 全体は、一時ディレクトリへの書き込み制限と権限昇格リクエストの失敗により実行できませんでした。Python 3.9 での動作も未確認です。

---

## Review by CodeRabbit

_CodeRabbit skipped: `cr` CLI not installed (`curl -fsSL https://cli.coderabbit.ai/install.sh | sh`)._

---

_Generated by review4 skill_
