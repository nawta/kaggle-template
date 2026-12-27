# kernel/ — コード提出型コンペの推論側

コード提出型（ノートブックを提出する）コンペで使うフォルダです。通常のファイル提出のコンペでは使いません。
フォルダ名を `kaggle/` にしていないのは、Python の `kaggle` パッケージと名前がぶつかるのを避けるためです。

## 流れ

```
ローカルで学習 ──▶ 重みを Dataset に      python -m tools.upload_model --dir output/experiments/<exp> --title <slug>-<exp> --new
                  コードを Dataset に      python -m tools.push_kaggle code --exp <exp> --new --execute
                  推論スクリプトを push    python -m tools.push_kaggle kernel --execute
                  出力を提出              python -m tools.submit submission.csv -m "..." --kernel <user>/<slug>-inference --kernel-version <N> --execute
```

どのコマンドも、`--execute`（`upload_model` は `--dry-run` なし）を付けるまでは何も送りません。
エージェントは dry-run までを行い、送信は人が確認してから実行します。

## 最初にやること

1. `competition/competition.toml` の `is_code_competition = true` と `[code_competition]` を埋める（インターネットの可否、実行時間の上限）。
2. `kernel-metadata.template.json` を `kernel-metadata.json` にコピーし、`<your-username>` と `<slug>` を置き換える。
3. `inference.py` の `EXP` と `CODE_DATASET` を書き換える。
4. `python kernel/inference.py --exp <exp> --code-dir . --output-dir tmp/kaggle_out` でローカル実行し、`submission.csv` ができることを確かめる。
5. `python -m tools.push_kaggle kernel` で設定の検査結果を見る（インターネット設定、`competition_sources`、雛形の消し忘れ）。

## 決まりごと

- **前処理・特徴量・モデルは `experiments/<exp>/pipeline.py` から import する。** 推論側に書き写すと、学習と推論で処理がずれる。
- **パスは引数で受ける。** ローカルと Kaggle で同じコードを動かす。入力フォルダは `find_input()` で探し、場所を決め打ちしない。
- **インターネット不可のコンペでは `enable_internet` を `"false"` にする。** `true` のままだと提出に使えない。pip が必要なライブラリは wheel を Dataset にして持ち込む。
- **`is_private` は `"true"` のままにする。** コンペ期間中にコードを公開すると、ルール違反（プライベートシェアリング）になることがある。
- **実行時間を測る。** 隠しテストは公開テストより大きいことが多い。ローカルの所要時間から、上限（`[code_competition]` の `*_runtime_hours`）に対して余裕があるかを見積もる。
- **wandb はオフラインにする。** `inference.py` は `WANDB_MODE=offline` を既定にしている。

## 重いモデルの場合

`inference.py` の雛形は、軽いモデルをノートブックの中で学習し直す形です。重いモデルは次の形に書き換えます。

1. ローカルで全 fold を学習し、fold ごとの重みを `output/experiments/<exp>/<run>/` に保存する。
2. `tools.upload_model` で重みを Dataset にする（`kernel-metadata.json` の `dataset_sources` に足す）。
3. `inference.py` では `find_input("<重みの Dataset 名>")` で重みを読み、`pipeline` の前処理を通して予測だけを行う。

## 確認できていないこと

- Dataset にフォルダを送るときは zip にまとめています（`kaggle datasets ... -r zip`）。Kaggle 側で展開されたあとのパスは、初回に `ls /kaggle/input/<dataset>` で確かめてください。
- `kernel-metadata.json` の `machine_shape`（アクセラレータの種類）は空にしてあります。指定する値は `kaggle kernels push --help` と公式ドキュメントで確認してください。
