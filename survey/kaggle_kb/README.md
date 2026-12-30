# Kaggle 上位解法ナレッジベース（kaggle_kb）

過去の Kaggle コンペについて、上位チームがやったことと、それ以外の参加者がやったことの差を1件ずつ記録したデータベースです。新しいコンペに着手するときと、方針に迷ったときに検索します。

設計の理由は [docs/kaggle_kb.md](../../docs/kaggle_kb.md) に書いてあります。

## 検索する

リポジトリのルートで実行します。`tools/kaggle_kb.py` は標準ライブラリだけで動くので、`python3`（Python 3.9 以降）があれば使えます。

検索語は英語の技術用語で渡します。レコードが英語なので、日本語だけの検索語は引数の誤りとして終了します（「疑似ラベル」ではなく `pseudo label`）。

```bash
# 1. 似たコンペを探す。ドメイン、タスク、特性、評価指標の重なりで順位を付ける。
python3 tools/kaggle_kb.py similar --domain audio --task multilabel_classification --trait train_test_shift --metric "ROC AUC"

# 2. 差（insight）を全文検索する。絞り込みは taxonomy.json の値で指定する。
python3 tools/kaggle_kb.py search "pseudo labeling domain shift" --domain audio
python3 tools/kaggle_kb.py search --category validation_strategy --trait high_shakeup --limit 20 --brief

# 3. コンペをまたぐ定石（pattern）を探す。
python3 tools/kaggle_kb.py search "trust cv" --scope patterns

# 4. 上位解法そのものを探す。モデル名や手法名は stack に入っている。
python3 tools/kaggle_kb.py search "deberta-v3-large awp" --scope solutions --domain text_nlp

# 5. 1件を全部読む。コンペ、解法、insight、pattern のどの id でも指定できる。
#    insight には、根拠の URL と引用、検証エージェントのメモも付く。--json でも出せる。
python3 tools/kaggle_kb.py show birdclef-2024
python3 tools/kaggle_kb.py show birdclef-2024/i1
```

よく使うオプションは次のとおりです。

| オプション | 効果 |
|---|---|
| `--json` | 機械処理用に JSON で出力する |
| `--brief` | 1件1行で出力する。insight には、カテゴリ、根拠の強さ、検証エージェントの判定も付く。pattern には、カテゴリの全部が付く |
| `--limit N` | 表示件数。既定は 8 |
| `--min-evidence primary` | 一次情報（`ranks` に挙げたチーム自身の writeup、コード、論文）を今回読んで書いた insight だけに絞る |
| `--verified` | 検証エージェントの今の判定が `supported` の insight だけに絞る。判定の範囲は「insight の読み方」にある |
| `--year-from 2022` | 指定年以降のコンペに絞る |
| `--slug <slug>` | 1コンペに絞る |

絞り込みに使える値は `taxonomy.json` のキーです。存在しない値を渡すと、使える値の一覧を表示して終了します。レコードの無い `--slug` もエラーになります。大文字と小文字は区別します。

結果はスコアの高い順です。スコアが同じときと検索語が無いときは、新しいコンペ、slug の順、レコードに書かれた順に並びます。pattern は id の順です。

`rg` でも直接探せます。レコードは1フィールド1行の JSON です。

```bash
rg -l '"category": "pseudo_labeling"' survey/kaggle_kb/competitions
rg -n '"what_separated_top"' survey/kaggle_kb/competitions | rg -i "leak"
```

全体像は [INDEX.md](INDEX.md)（全コンペの一覧と、上位を分けた要因の1行要約）と `python3 tools/kaggle_kb.py stats` で確認できます。

## insight の読み方

insight は「差」1件です。次のフィールドを対で読みます。

| フィールド | 内容 |
|---|---|
| `winners_did` | 上位チームがやったこと |
| `field_did` | それ以外の参加者がやったこと |
| `contrast_basis` | `field_did` の根拠。下位チームの writeup、公開ノートブック、上位チームの記述、ablation、調査者の推測（`inferred`）のどれか |
| `why_it_mattered` | そのコンペでスコアが動いた仕組み |
| `impact` | 出典に書かれた数値。書かれていなければ `null` |
| `transfer` | 次のコンペで試す条件と行動 |
| `evidence_level` | `primary`、`secondary`、`memory`（モデルの記憶で、今回は出典を読んでいない）のどれか |

`contrast_basis` が `inferred` の insight と、`evidence_level` が `memory` の insight は、仮説として扱ってください。

検証エージェントが照合した insight には判定が付きます。照合していない insight には `verifier: not checked` と表示します。`search` のほか、`--brief` と `similar` の1行表示でも同じです。

- 判定の範囲は `winners_did`、`impact`、`ranks` です。表示では `verifier: supported on winners_did, impact, ranks` となります。`field_did` を照合したときは、`show` が表示する検証メモに書いてあります。
- `partial` と `unsupported` は、照合したときの記述への判定です。食い違いは、検証エージェントが判定と同時に直しています。
- `stale` は、照合のあとで insight か、`ranks` が指すチームの順位・名前が書き換えられたという印です。照合していない insight と同じ扱いにしてください。
- 判定が付くのは insight だけです。`what_separated_top`、`baseline`、`leaderboard_note`、`solutions` は調査エージェントの要約で、どの判定の対象にもなっていません。判定で訂正された主張が残っていることがあるので、仮説の根拠には insight を使ってください。`similar`、`show`、`INDEX.md` は、この範囲外の印（`no verdict covers …`、JSON では `outside_verdicts`）を付けて表示します。`sql` の結果には、この印が付きません。

## データベースとして使う

`search` は、検索語に合うものを順位付きで数件返します。数を数えるとき、条件をいくつもつなぐとき、全件を並べるときは、SQL で引きます。

```bash
# 1. あるカテゴリの経験則。定石、insight の順に並ぶ。定石は、2つ目以降のカテゴリでも見つかる。
#    competitions が 0 の定石は、insight ではなく外部の出典（outside_evidence 件）に基づく。
python3 tools/kaggle_kb.py sql "select h.level, h.id, h.categories, h.verdict, h.evidence_level, h.contrast_basis, h.competitions, h.outside_evidence, h.rule, h.anti_pattern, h.field_did from heuristics h join heuristic_categories c on c.level = h.level and c.id = h.id where c.category = 'validation_strategy' order by h.level desc, h.competitions desc, h.id" --limit 100

# 2. ある特性を持つコンペで見つかった経験則。seen_in は、根拠のコンペのうち、その特性を持つものの数。
#    根拠の insight が無い定石（competitions が 0）は、どのコンペにも結び付かないので、ここには出ない。
python3 tools/kaggle_kb.py sql "select h.level, h.id, h.categories, h.verdict, h.evidence_level, h.contrast_basis, count(*) as seen_in, h.rule from heuristics h join heuristic_competitions c on c.level = h.level and c.id = h.id join competition_facets f on f.slug = c.slug where f.facet = 'trait' and f.value = 'high_shakeup' group by h.level, h.id order by seen_in desc, h.level desc, h.id"

# 3. あるドメインに当てはまる経験則。全ドメイン向けの定石も出る。
python3 tools/kaggle_kb.py sql "select h.level, h.id, h.categories, h.verdict, h.evidence_level, h.contrast_basis, h.rule from heuristics h join heuristic_domains d on d.level = h.level and d.id = h.id where d.domain = 'audio' order by h.level desc, h.id" --limit 100

# 4. 1件の経験則を、全部の列で読む。定石を使う前に、applies_when（合う条件）と anti_pattern（避けること）を読む。
python3 tools/kaggle_kb.py sql "select * from heuristics where id = 'mirror-the-test-split-in-validation'" --json

# 5. 判定で絞った insight。
python3 tools/kaggle_kb.py sql "select id, impact, winners_did from insights where verdict = 'supported' and category = 'pseudo_labeling' and impact is not null order by id"

# 6. 3位以内の解法が使ったものを、コンペの数が多い順に並べる。
python3 tools/kaggle_kb.py sql "select lower(p.text) as stack, count(distinct s.slug) as competitions from solution_points p join solutions s on s.id = p.solution_id where p.kind = 'stack' and s.rank <= 3 group by lower(p.text) order by competitions desc, stack" --limit 20

# 7. 表とビューの定義。
python3 tools/kaggle_kb.py sql "select name, sql from sqlite_master where sql is not null"

# 8. 同じ内容を SQLite のファイルに書き出す。
python3 tools/kaggle_kb.py build-db
```

- `sql` は、読むだけの文を1つ実行します。書き込み、`ATTACH`、`PRAGMA` は断り、終了コード 2 で終わります。実行のたびに JSON から組み立てるので、結果はいつも今のレコードと一致します。
- 終わらない文は 30 秒で止まり、終了コード 2 で終わります。Ctrl-C でも止まります（終了コード 130）。どちらも、途中までの結果は出しません。
- `sql` の出力はタブ区切りです。50 行を超えると、残りの行数を最後の行に書きます。`--json` は全行を出します。`--limit N` は、どちらの行数も変えます。`--json` で行を切ったときは、残りの行数を標準エラー出力に書きます。どの形式でも、出せるのは、短い値1列なら約 10 万行までです。列が多いか、値が長いほど少なくなります（`--json` では、列名の長さも行ごとに数えます）。それを超えると、何も出さずに終了コード 2 で終わるので、`LIMIT` を付けるか、列を減らすか、`build-db` で書き出してほかの道具で読みます。
- `build-db` は、pandas や DB Browser for SQLite など、ほかの道具で開くときに使います。書き出し先は `survey/kaggle_kb/kaggle_kb.sqlite` で、`--out` で変えられます。置き換えるのは `build-db` が作ったファイルだけです。中身は作った時点の写しなので、レコードを直したら作り直します。
- 不正なファイルがあるときと、`queue/index.jsonl` が無いときは、残りだけでデータベースを作ります。`sql` は標準エラー出力で警告します。`build-db` は、入らなかったファイルを表示し、終了コード 1 で終わります。どのファイルが入らなかったかは、`skipped_files` の表にも残ります。

**保存しているのは JSON だけです。** GitHub で差分を読み、マージするのも JSON です。`.sqlite` は JSON から作り直すファイルで、コミットしません。`.sqlite` に加えた変更は、次の `build-db` で消えます。

### 経験則（heuristic）

経験則は、「どういうときに何をするか」を述べた、次のコンペで試す手の候補です。そのまま当てはめてよい規則ではありません。仮説にする前に、次の点を確かめます。

- 条件が自分のコンペに合うか。条件は、定石では `applies_when` に、insight では `rule` の文の中に書いてあります。定石では、`anti_pattern`（避けること）も読みます。`anti_pattern` を出す一覧は例1だけで、`applies_when` はどの一覧の例も出しません。例4で1件ずつ読みます。
- 根拠を信じてよいか。insight の `verdict` が `not checked`、`stale`、`unverifiable`（出典を読めなかった）、`unsupported`（出典が支持しなかった）のもの、`evidence_level` が `memory` のもの、`contrast_basis` が `inferred` のものは、仮説として扱います。
- `categories` に `leak_exploitation` が入っていないか。入っている規則は、過去に起きたことの記録です。使ってよいという許可ではありません。
- `leak_exploitation` が無いことを、安全の印と読んでいないか。insight のカテゴリは1つだけなので、テストの行に頼る手がほかのカテゴリにも入っています（例: `cmi-detect-behavior-with-sensor-data/i1`、`santander-customer-transaction-prediction/i2`）。`rule` の文と、元のコンペに特性 `leak_present` があるかも確かめます。

`heuristics` ビューが、定石と insight を同じ列に並べます。水準は2つあります。

| `level` | もとのレコード | `rule` | この水準でだけ値が入る列 | 根拠の列 |
|---|---|---|---|---|
| `pattern` | 定石 | `statement` | `applies_when`、`anti_pattern` | `competitions`（根拠のコンペの数）、`outside_evidence`（外部の出典の数） |
| `insight` | 1コンペの insight | `transfer` | `field_did`、`contrast_basis`、`impact`、`slug` | `evidence_level`、`confidence`、`verdict`（`competitions` は 1） |

- `verdict` は、もとの insight の `winners_did`、`impact`、`ranks` への判定です。`rule` は照合していません。`field_did` を照合したときは、`insights` の `verdict_note` に書いてあります。
- 定石を判定する検証エージェントはいないので、定石の `verdict` はいつも `not checked` です。`field_did`、`contrast_basis`、`impact`、`evidence_level`、`confidence` は、定石では空（NULL）です。`evidence_level <> 'memory'` のように書くと、定石は1件も残りません。
- `anti_pattern` は、定石を使うときに避けることです。`field_did` は「それ以外の参加者がやったこと」で、避けるべきこととは限りません。
- `categories` は、その規則のカテゴリの全部を、レコードに書かれた順に `, ` で区切って並べた文字列です。`leak_exploitation` が2つ目以降にあっても、1行で分かります。`primary_category` は先頭のカテゴリです。カテゴリで絞るときは `heuristic_categories` をつなぎます。定石のカテゴリがすべて入っていて、`search --category` と同じものが見つかります。
- ドメインで絞るときは `heuristic_domains` をつなぎます。`domains` が空の定石は全ドメイン向けという意味で、`pattern_domains` には行がありません。`heuristic_domains` には、そういう定石も全ドメイン分の行があります。insight のドメインは、そのコンペのドメインです。

### 表

列の名前は、JSON のフィールド名に合わせてあります。`position` は、JSON のリストの中の順番で、1 から数えます。行の順番は決まっていないので、順番が要るときは `order by` を書きます。

| 表 | 内容 |
|---|---|
| `competitions`、`competition_facets` | コンペと、その属性。`facet` は `domain`、`task_type`、`trait` のどれか |
| `solutions`、`solution_points` | 解法と、その要点。`kind` は `key_point`、`what_didnt_work`、`stack` のどれか |
| `sources` | 出典。`owner_kind` は `competition` か `solution`、`owner_id` はその id |
| `insights`、`insight_ranks`、`insight_tags`、`insight_evidence` | insight と、その順位、タグ、根拠。`verdict` は今の判定で、照合していなければ `not checked`。`verdict_when_checked` は照合したときの判定で、`stale` になる前の判定が分かる（照合していなければ空） |
| `patterns`、`pattern_steps`、`pattern_categories`、`pattern_domains`、`pattern_insights`、`pattern_evidence`、`pattern_tags` | 定石と、その手順、カテゴリ、ドメイン、根拠の insight、外部の出典、タグ |
| `taxonomy` | 列挙値と、その説明 |
| `queue` | 調査キュー。`status` は `recorded`（レコードがある）、`queued`、`blocked` のどれか。`write_ups` は writeup がある順位の数（重複と、`all solutions`、`?` は数えない） |
| `skipped_files` | データベースに入らなかったものがあるファイルと、その最初の問題。1行も無ければ、全部入っている |
| `heuristics`、`heuristic_competitions`、`heuristic_categories`、`heuristic_domains` | 経験則と、その根拠のコンペ、カテゴリ、当てはまるドメイン（ビュー） |

## ディレクトリ構成

```text
survey/kaggle_kb/
├── README.md            このファイル
├── INDEX.md             全コンペの一覧。`kaggle_kb.py index` が生成する
├── taxonomy.json        列挙値の定義。検証と検索の絞り込みがこのファイルを参照する
├── kaggle_kb.sqlite     `kaggle_kb.py build-db` が JSON から作る。コミットしない
├── competitions/        1コンペ1ファイルのレコード（正本）
├── patterns/            複数コンペに共通する定石。根拠の insight id を持つ
├── verification/        検証エージェントの判定。1コンペ1ファイル
├── queue/index.jsonl    コンペの一覧（調査キュー）
├── queue/blocked.jsonl  調査できなかったコンペ、レコードはあるが照合を止めたコンペ、調査の途中で安全フィルターが応答を止めたコンペ。理由つき。保守する人が書く。`queue` はここにあるコンペを出さない
├── waves.json           どのコンペがどの波で入ったかと、受け入れた定石の更新ごとの対象の波と新設した定石。保守する人が書く。`tools/kb_saturation.py` が読む（[docs/kaggle_kb_saturation.md](../../docs/kaggle_kb_saturation.md)）
├── SURVEY_BRIEF.md      調査エージェントへの指示書
├── VERIFY_BRIEF.md      検証エージェントへの指示書
└── PATTERN_BRIEF.md     定石（pattern）を書くエージェントへの指示書
```

## レコードを追加する

1. 未調査のコンペを確認する。`python3 tools/kaggle_kb.py queue --limit 20`。`queue/` のファイルに読めない行か不正な行があると、候補を出さず、ファイル名と最初の問題を表示して終了コード 1 で終わる。直してからもう一度実行する。
2. エージェントに [SURVEY_BRIEF.md](SURVEY_BRIEF.md) を読ませ、コンペの slug を渡す。`BLOCKED` と報告されたら、調査を頼んだ側（保守する人か、その代わりのエージェント）が `queue/blocked.jsonl` に `{"slug": …, "date": …, "reason": …}` を1行足す。調査エージェントは書かない。
3. 別のエージェントに [VERIFY_BRIEF.md](VERIFY_BRIEF.md) を読ませ、同じ slug を渡す。`queue/blocked.jsonl` に載っているコンペは、レコードがあっても照合に回さない（照合を止めたコンペは `python3 tools/kaggle_kb.py sql "select slug, blocked_reason from queue where status = 'recorded' and blocked_reason is not null"` で出る。外すのは利用者が決めたときだけ）。判定を書いたら、そのエージェントが `python3 tools/kaggle_kb.py seal survey/kaggle_kb/verification/<slug>.json` で、判定を照合した文面に結び付ける。 照合者が取得の上限で insight を残したら、もう 1 体に同じ指示書の「Finishing a record whose verifier ran out of calls」の節を読ませ、残った id と足りないページを渡す。照合者が何も返さなかったときと、モデルの安全分類器に止められて終わったとき（一部の判定を書いたあとでも）は、仕上げもやり直しもせずに `queue/blocked.jsonl` に載せ、利用者に知らせる。分類器に 1 回止められたあと、システムが続行させて最後まで終えた照合は、結果を残して、止められたことを利用者に知らせる。照合が済んだら、別のエージェントに同じ指示書の「The summary pass after a check」の節を読ませ、Web を取得せずに、要約と解法の説明を訂正後の insight と突き合わせる。直せずに残った記述は [docs/kaggle_kb_followups.md](../../docs/kaggle_kb_followups.md) に写す。
4. 検証し、一覧を更新する。

   ```bash
   python3 tools/kaggle_kb.py validate
   python3 tools/kaggle_kb.py index
   python3 -m pytest tests/test_kaggle_kb.py tests/test_kb_saturation.py
   ```

5. コミットする前に、足したコンペを `waves.json` の `waves` に書く。同じ波で足した分は 1 つの波にまとめる。足し忘れると、上のテストが落ちる。1 件だけ足すときは、定石の更新がまだの最後の波に入れる。そういう波が無ければ、新しい波を作り、次に足す分もその波に入れる。定石の更新を受け入れたときの書き方は [docs/kaggle_kb_saturation.md](../../docs/kaggle_kb_saturation.md) にある。

`validate` の `warning:` の行は、通るけれども確かめてほしい点です（終了コードは 0 のまま）。直すか、残す理由を報告に書きます。

`index` は、不正なファイルを除いて `INDEX.md` を書いたときに 0 以外で終わります。ほかのレコードを書いている途中で正しいファイルだけをコミットするときは、`index --list-files` で対象の一覧を出します（この場合は 0 で終わります）。

出典には、だれでも開ける http(s) の URL が要ります。自分たちの解法は、writeup かリポジトリを公開してから足します。

列挙値を増やすのは、データベースを保守する人だけです。`taxonomy.json` に追記します。コードの変更は要りません。調査・検証・定石のエージェントは書き換えず、足りない値を報告します。`evidence_levels` に足すときは、強い順の並び `evidence_level_order` にも足します。

## 出典

コンペ一覧（`queue/index.jsonl`）は [faridrashidi/kaggle-solutions](https://github.com/faridrashidi/kaggle-solutions) の `data/competitions.yml` から作りました。作ったスクリプトは残っていないので、このリポジトリからは作り直せません（[docs/kaggle_kb.md](../../docs/kaggle_kb.md) の「情報源と取得の制約」）。各レコードの内容は、`sources` に列挙した Kaggle の writeup、GitHub リポジトリ、論文、ブログの要約です。本文は転載していません。
