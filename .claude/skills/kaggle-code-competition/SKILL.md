---
name: kaggle-code-competition
description: コード提出型コンペ（ノートブックを提出する形式）で、ローカルの学習結果を Kaggle のノートブックに載せて提出するまでの手順。「ノートブックで提出する」「コードコンペの提出を作って」「推論ノートブックを push して」と言われたとき、competition.toml の is_code_competition が true のときに使う。
argument-hint: "[使う実験フォルダ名]"
---

# コード提出型コンペの提出

対象: $ARGUMENTS

ローカルで学習し、Kaggle のノートブックでは推論だけを行います。
送るものは3つ（重み・コード・推論スクリプト）で、どれも dry-run で内容を見てから人の承認を得て送ります。
フォルダ構成と決まりごとは `kernel/README.md` にあります。

## 0. 前提を確認する

- `competition/competition.toml`: `is_code_competition = true`、`[code_competition]` のインターネット可否と実行時間の上限
- ルール: 使える外部データ・学習済みモデル、推論時に使えるアクセラレータ
- `kernel/kernel-metadata.json` があるか（無ければ `kernel-metadata.template.json` をコピーして埋める）

## 1. ローカルで推論を通す

```
python kernel/inference.py --exp <実験フォルダ> --run <設定の番号> --code-dir . --output-dir tmp/kaggle_out
```

- `inference.py` の先頭にある `COMPETITION`・`EXP`・`RUN`・`CODE_DATASET` を、提出に使う実験と設定に合わせる。
- 雛形は `experiments/<exp>/pipeline.py` の `run` をそのまま呼ぶ。設定は学習の記録（`output/experiments/<exp>/<run>/results.json`）、fold は共有 fold 表を使う。前処理・特徴量・モデルを推論側に書き写さない。
- 実行すると「設定: …」「fold 表: …」の行が出る。設定が「学習の記録」から、fold 表が「学習と同じ表」から取られていることを確かめる。「読み直しました」「作ります」と出たら、学習と同じとは限らないので、その旨を人に伝える。
- 重いモデルは、学習済みの重みを読んで予測だけ行う形に `inference.py` を書き換える（`kernel/README.md` の「重いモデルの場合」）。
- できた `submission.csv` が形式検査を通ることを確かめる。ローカルの CV と、推論スクリプトが出す予測が一致するか（同じ行で数件）も見る。

## 2. 実行時間とメモリを見積もる

隠しテストは公開テストより大きいのが普通です。

- 公式ページから隠しテストの規模（行数や件数）を読み、公開テストとの比を出す。
- ローカルの所要時間 × その比 が、上限（`*_runtime_hours`）の7割以内に収まるかを見積もる。収まらなければ、提出前に人に相談する。
- テストを複製して隠しテストと同じ規模にしたデータで、一度通しで実行してみる（メモリ不足はここで見つかる）。

## 3. 重みとコードを Dataset にする（dry-run → 承認 → 実行）

```
python -m tools.upload_model --dir output/experiments/<exp> --title <slug>-<exp>
python -m tools.push_kaggle code --exp <exp>
```

どちらも `--execute` を付けなければ何も送らない。表示された「送るファイルの一覧」を人に見せる。承認を得たら:

```
python -m tools.upload_model --dir output/experiments/<exp> --title <slug>-<exp> --new --execute   # 2回目以降は --new なし
python -m tools.push_kaggle code --exp <exp> --new --execute                                        # 2回目以降は --new なし
```

- Dataset は非公開で作られる。公開設定に変えない。
- コードの Dataset には、ソースのほかに `competition/competition.toml`、共有 fold 表（`output/folds/`）、その実験の学習の記録（`results.json`）が入る。「送らない（…）」と表示されたファイルが、本当に不要なものかを確かめる（理由が「中身が認証情報らしい」のソースコードは、鍵をコードから外してから送り直す）。
- ツールが終了コード 3（成功を確認できない）で終わったら、Kaggle の画面で反映されたかを人に確かめてもらう。確かめずに送り直さない。
- pip で入れる必要があるライブラリは、インターネット不可のコンペでは wheel を Dataset にして持ち込む。

## 4. 推論スクリプトを push する

```
python -m tools.push_kaggle kernel            # 設定の検査だけ
python -m tools.push_kaggle kernel --execute  # 承認を得てから
kaggle kernels status <user>/<slug>-inference
kaggle kernels logs <user>/<slug>-inference --follow
```

検査で止まる例: `enable_internet` が true のまま（書いていない場合も true として扱われる）、`competition_sources` にコンペが無い、雛形の `<your-username>` が残っている。

## 5. 出力を提出する

ノートブックの実行が成功したら、`/kaggle-submit` の手順で提出する（事前検査 → 承認 → 実行）。

```
python -m tools.submit submission.csv -m "<何を変えたか>" --kernel <user>/<slug>-inference --kernel-version <N> --run output/experiments/<exp>/<run>
```

`--run` には、そのノートブックが使った重みを学習した run を指定する（必須）。debug や一部 fold の run ではないことの検査と、台帳での CV と LB の対応付けに使う。

## うまくいかないとき

| 症状 | まず見ること |
|---|---|
| ノートブックが例外で落ちる | `kaggle kernels logs`。入力のパスを決め打ちしていないか（`find_input()` を使う） |
| 公開テストでは通るが採点でエラー | 隠しテストにだけある値（未知のカテゴリ、欠損、行数 0 のグループ）。提出ファイルの行数と id |
| 時間切れ | 手順2の見積もり。fold 数や TTA を減らす案を人に示す（勝手に減らさない） |
| ローカルとスコアが違う | 前処理を推論側に書き写していないか。ライブラリの版の違い（`pip list` をログに出す） |

原因が分からないまま再提出を繰り返さない。提出枠が減るだけになる。
