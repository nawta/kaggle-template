# kaggle_kb の設計

`survey/kaggle_kb/` は、過去の Kaggle コンペで上位チームとそれ以外を分けた要因を記録するデータベースです。この文書は、なぜこの形にしたかを説明します。使い方は [survey/kaggle_kb/README.md](../survey/kaggle_kb/README.md) にあります。

## 目的

読み手はエージェントです。エージェントは新しいコンペの着手時と行き詰まったときに、次の2つを知りたくなります。

- このコンペに似た過去のコンペで、上位は何をして勝ったか。
- その手は、どういう条件のときに自分のコンペにも効くか。

上位解法の手法一覧だけでは、どれが差を生んだのかが分かりません。そこで記録の単位を「上位がやったこと」と「それ以外がやったこと」の対にしました。

## 記録の単位

| 単位 | 置き場所 | 内容 |
|---|---|---|
| competition | `competitions/<slug>.json` | コンペの属性（ドメイン、タスク、特性、指標）、ベースライン、上位を分けた要因の要約 |
| solution | competition の `solutions[]` | 1チームの解法。上位だけでなく、対比のために読んだ下位チームも入れる |
| insight | competition の `insights[]` | 差1件。`winners_did`、`field_did`、根拠、効果、転用条件を持つ |
| pattern | `patterns/<id>.json` | 複数コンペに共通する定石。根拠として insight の id を列挙する |
| verification | `verification/<slug>.json` | 別のモデルが出典を読み直して付けた判定 |

フィールドの定義は [SURVEY_BRIEF.md](../survey/kaggle_kb/SURVEY_BRIEF.md) の表が正本です。型と必須項目は `tools/kaggle_kb.py` の `COMPETITION`、`PATTERN`、`VERIFICATION` が検査します。

## この形にした理由

**1コンペ1ファイルの JSON にした。** 調査エージェントは並列に動きます。各エージェントが自分のファイルだけを書けば、書き込みは衝突しません。リモートの変更を取り込むときも、既存ファイルとぶつかりません。

**データベースエンジンを使わなかった。** 数百ファイルの読み込みは数十ミリ秒で終わるので、検索のたびに全件を読みます。索引ファイルがないので、索引が古くなることもありません。`rg` でそのまま探せて、差分は `git diff` で読めます。

**列挙値を `taxonomy.json` に集めた。** 検証、検索の絞り込み、エージェントへの指示書の3つが同じファイルを参照します。値を増やすときにコードを変える必要はありません。未知の値とキーの綴り間違いは `validate` が拒否します。

**`field_did` に根拠の種類を付けた。** 「他の参加者は何をしていたか」は、上位の writeup からは分からないことが多い項目です。`contrast_basis` で、下位チームの writeup に基づくのか、公開ノートブックに基づくのか、調査者の推測なのかを区別します。推測を事実として読ませないためです。

**出典の読み方を `evidence_level` で区別した。** 調査エージェントはコンペの知識を学習済みなので、出典を読まずに書けてしまいます。今回読んだ一次情報（`primary`）、第三者の要約（`secondary`）、モデルの記憶（`memory`）を分け、`primary` は取得済みの出典を1つ以上引用していないと `validate` が通らないようにしました。

**検証結果を別ファイルにした。** 調査と検証は別のモデルが行います。検証エージェントは `verification/<slug>.json` に判定を書き、検索時に insight と結合します。調査レコードに自己申告の「検証済み」欄を持たせないためです。

**pattern の支持数を保存しなかった。** pattern は根拠の insight id だけを持ち、支持するコンペの数は読み出し時に数えます。レコードが増減しても数がずれません。

## 情報源と取得の制約

この環境では次の経路で出典を読みます。試した結果に基づいています。

- Kaggle のページは JavaScript で描画されるので、`WebFetch` で直接読むと題名しか返りません。`https://r.jina.ai/<Kaggle の URL>` を `WebFetch` で読むと、writeup の本文とリーダーボード（順位、スコア、writeup へのリンク、メダル）が読めます。
- `WebFetch` は取得したページを小さいモデルに要約させて返します。原文の引用は1件あたり約125文字までです。このため「引用が原文に含まれるか」を機械的に照合する仕組みは作っていません。代わりに検証エージェントが出典を読み直します。
- コンペの一覧は [faridrashidi/kaggle-solutions](https://github.com/faridrashidi/kaggle-solutions) の `data/competitions.yml` から作りました。順位ごとの writeup へのリンクがあり、下位チームの writeup も含みます。
- `curl` と `wget` はこの環境の権限設定で禁止されています。Meta Kaggle（フォーラム全文の公式データセット）は取得していません。取得できれば、全 writeup の本文を手元に置き、引用の照合と順位の付与を機械的に行えます。

## 検索の仕組み

`search` は insight、solution、pattern のいずれかを文書として BM25 で順位付けします。題名とタグに重み3、カテゴリと `winners_did` に重み2、残りの本文に重み1を付けます。語形の違い（`labels`、`labeling`、`labeled`）は接尾辞を落として吸収します。絞り込みは文書ごとの属性との照合です。

`similar` は新しいコンペの属性を受け取り、ドメインの一致に3点、タスクの一致に2点、特性の一致に1点、指標名の語の重なりに最大2点を付けて過去のコンペを並べます。

## 品質を保つ仕組み

| 仕組み | 防ぐもの |
|---|---|
| `kaggle_kb.py validate` | 型の誤り、未知の列挙値、キーの綴り間違い、id の重複、レコードの `sources` にない URL の引用、取得済み出典のない `primary` |
| [VERIFY_BRIEF.md](../survey/kaggle_kb/VERIFY_BRIEF.md) による検証 | 出典に書かれていない主張と数値。判定は `supported`、`partial`、`unsupported`、`unverifiable` |
| `kaggle_kb.py index --check` | `INDEX.md` の更新漏れ |
| `tests/test_kaggle_kb.py` | 上の検査と検索の挙動の退行。リポジトリ内の全レコードが `validate` を通ることも検査する |

## 既知の限界

- 検証は1コンペあたり最大4件の insight の抜き取りです。`--verified` で絞れるのは、その4件のうち `supported` だったものだけです。
- 第1波（16 コンペ）では、照合した 64 件のうち `supported` が 21 件、`partial` が 43 件、`unsupported` が 0 件でした。出典に無い主張は見つかりませんでしたが、3分の2で数値・順位・言い回しの細部がずれていました（検証エージェントが 106 か所を訂正）。照合していない insight にも同じ割合で細部のずれが残っていると考え、数値を根拠にするときは `sources` の URL を読んでください。
- `field_did` の根拠が `inferred` の insight は、検証の対象にしていません。
- 公開 writeup のないコンペ、古いコンペは `secondary` と `memory` の割合が高くなります。`stats` の `by_evidence_level` で確認できます。
- レコードは英語です。出典が英語で、検索語も英語の技術用語になるためです。
