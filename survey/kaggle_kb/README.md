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
| `--brief` | 1件1行で出力する。insight には、根拠の強さと検証エージェントの判定も付く |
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
- 判定が付くのは insight だけです。`what_separated_top`、`baseline`、`leaderboard_note`、`solutions` は調査エージェントの要約で、どの判定の対象にもなっていません。判定で訂正された主張が残っていることがあるので、仮説の根拠には insight を使ってください。`similar`、`show`、`INDEX.md` は、この範囲外の印（`no verdict covers …`、JSON では `outside_verdicts`）を付けて表示します。

## ディレクトリ構成

```text
survey/kaggle_kb/
├── README.md            このファイル
├── INDEX.md             全コンペの一覧。`kaggle_kb.py index` が生成する
├── taxonomy.json        列挙値の定義。検証と検索の絞り込みがこのファイルを参照する
├── competitions/        1コンペ1ファイルのレコード（正本）
├── patterns/            複数コンペに共通する定石。根拠の insight id を持つ
├── verification/        検証エージェントの判定。1コンペ1ファイル
├── queue/index.jsonl    コンペの一覧（調査キュー）
├── queue/blocked.jsonl  調査できなかったコンペと理由。保守する人が書く。`queue` はここにあるコンペを出さない
├── SURVEY_BRIEF.md      調査エージェントへの指示書
├── VERIFY_BRIEF.md      検証エージェントへの指示書
└── PATTERN_BRIEF.md     定石（pattern）を書くエージェントへの指示書
```

## レコードを追加する

1. 未調査のコンペを確認する。`python3 tools/kaggle_kb.py queue --limit 20`
2. エージェントに [SURVEY_BRIEF.md](SURVEY_BRIEF.md) を読ませ、コンペの slug を渡す。`BLOCKED` と報告されたら、調査を頼んだ側（保守する人か、その代わりのエージェント）が `queue/blocked.jsonl` に `{"slug": …, "date": …, "reason": …}` を1行足す。調査エージェントは書かない。
3. 別のエージェントに [VERIFY_BRIEF.md](VERIFY_BRIEF.md) を読ませ、同じ slug を渡す。判定を書いたら、そのエージェントが `python3 tools/kaggle_kb.py seal survey/kaggle_kb/verification/<slug>.json` で、判定を照合した文面に結び付ける。
4. 検証し、一覧を更新する。

   ```bash
   python3 tools/kaggle_kb.py validate
   python3 tools/kaggle_kb.py index
   python3 -m pytest tests/test_kaggle_kb.py
   ```

`validate` の `warning:` の行は、通るけれども確かめてほしい点です（終了コードは 0 のまま）。直すか、残す理由を報告に書きます。

`index` は、不正なファイルを除いて `INDEX.md` を書いたときに 0 以外で終わります。ほかのレコードを書いている途中で正しいファイルだけをコミットするときは、`index --list-files` で対象の一覧を出します（この場合は 0 で終わります）。

出典には、だれでも開ける http(s) の URL が要ります。自分たちの解法は、writeup かリポジトリを公開してから足します。

列挙値を増やすのは、データベースを保守する人だけです。`taxonomy.json` に追記します。コードの変更は要りません。調査・検証・定石のエージェントは書き換えず、足りない値を報告します。`evidence_levels` に足すときは、強い順の並び `evidence_level_order` にも足します。

## 出典

コンペ一覧（`queue/index.jsonl`）は [faridrashidi/kaggle-solutions](https://github.com/faridrashidi/kaggle-solutions) の `data/competitions.yml` から作りました。作ったスクリプトは残っていないので、このリポジトリからは作り直せません（[docs/kaggle_kb.md](../../docs/kaggle_kb.md) の「情報源と取得の制約」）。各レコードの内容は、`sources` に列挙した Kaggle の writeup、GitHub リポジトリ、論文、ブログの要約です。本文は転載していません。
