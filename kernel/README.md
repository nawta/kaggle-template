# kernel/ — コード提出型コンペの推論側

コード提出型（ノートブックを提出する）コンペで使うフォルダです。通常のファイル提出のコンペでは使いません。
フォルダ名を `kaggle/` にしていないのは、Python の `kaggle` パッケージと名前がぶつかるのを避けるためです。

## 流れ

```
ローカルで学習 ──▶ 重みを Dataset に      python -m tools.upload_model --dir output/experiments/<exp> --title <slug>-<exp> --new --execute
                  コードを Dataset に      python -m tools.push_kaggle code --exp <exp> --new --execute
                  推論スクリプトを push    python -m tools.push_kaggle kernel --execute
                  出力を提出              python -m tools.submit submission.csv -m "..." --kernel <user>/<slug>-inference --kernel-version <N> --run output/experiments/<exp>/<run> --execute
```

どのコマンドも、`--execute` を付けるまでは何も送らず、送る内容を表示します。
エージェントは dry-run までを行い、送信は人が確認してから実行します。
`make` を使う場合、送るのは `make upload-model-execute`・`make push-code-execute`・`make push-kernel-execute`・`make submit-execute` だけです。

コードの Dataset には、`utils/`・`competition/`・指定した実験フォルダのソースに加えて、`competition/competition.toml`、共有 fold 表（`output/folds/`）、その実験の学習の記録（`output/experiments/<exp>/*/results.json`）が入ります。推論側が、学習と同じ設定・同じ fold で動くようにするためです。認証情報らしいファイル（名前や中身で判断）は入りません。何を送り、何を送らないかは、dry-run の表示で理由つきで確認できます。

## 最初にやること

1. `competition/competition.toml` の `is_code_competition = true` と `[code_competition]` を埋める（インターネットの可否、実行時間の上限）。
2. `kernel-metadata.template.json` を `kernel-metadata.json` にコピーし、`<your-username>` と `<slug>` を置き換える。
3. `inference.py` の `COMPETITION`・`EXP`・`RUN`・`CODE_DATASET` を書き換える。`RUN` は提出に使う実行の名前で、学習の出力フォルダ（`output/experiments/<exp>/<RUN>/`）の名前と同じにする（`001`、`001_seed=1` など）。
4. `python kernel/inference.py --exp <exp> --run <番号> --code-dir . --output-dir tmp/kaggle_out` でローカル実行し、`submission.csv` ができることを確かめる。
5. `python -m tools.push_kaggle kernel` で設定の検査結果を見る（インターネット設定、`competition_sources`、雛形の消し忘れ）。

## 決まりごと

- **処理・設定・fold を学習と共有する。** 雛形は `experiments/<exp>/pipeline.py` の `run` をそのまま呼ぶ。設定は、学習の記録（`results.json` の `config`。学習で実際に使われた値）を使い、記録が無いときだけ `exp/<番号>.yaml` を読み直す。fold はコードの Dataset に入っている共有 fold 表を使う。どれを使ったかは実行時に「設定: …」「fold 表: …」と表示される。推論側に前処理やモデルを書き写すと、学習と推論で処理がずれる。
- **yaml の読み直しで止まったら、学習の記録を送る。** 記録が無いときの読み直しは、Hydra と同じ結果になると言い切れる書き方（`defaults` は `default@_here_` だけ、`${…}` の補間なし、宣言された型に合う値）だけを受け付ける。止まったときは、その run をローカルで学習してから `tools.push_kaggle code --exp <exp>` で送り直す。
- **パスは引数で受ける。** ローカルと Kaggle で同じコードを動かす。入力フォルダは `find_input()` で探し、場所を決め打ちしない。
- **インターネット不可のコンペでは `enable_internet` を `"false"` と明示する。** 書かないと kaggle CLI は true として送るので、検査で止まる。pip が必要なライブラリは wheel を Dataset にして持ち込む。
- **`is_private` は `"true"` のままにする。** コンペ期間中にコードを公開すると、ルール違反（プライベートシェアリング）になることがある。
- **実行時間を測る。** 隠しテストは公開テストより大きいことが多い。ローカルの所要時間から、上限（`[code_competition]` の `*_runtime_hours`）に対して余裕があるかを見積もる。
- **wandb はオフラインにする。** `inference.py` は `WANDB_MODE=offline` を既定にしている。

## 重いモデルの場合

`inference.py` の雛形は、軽いモデルをノートブックの中で学習し直す形です。重いモデルは次の形に書き換えます。

1. ローカルで全 fold を学習し、fold ごとの重みを `output/experiments/<exp>/<run>/` に保存する。
2. `tools.upload_model` で重みを Dataset にする（`kernel-metadata.json` の `dataset_sources` に足す）。
3. `inference.py` では `find_input("<重みの Dataset 名>")` で重みを読み、`pipeline` の前処理を通して予測だけを行う。

## 確認できていないこと

- Dataset にフォルダを送るときは、コードは zip、モデルは tar にまとめています（`kaggle datasets ... -r zip` / `-r tar`）。Kaggle 側で展開されたあとのパスは、初回に `ls /kaggle/input/<dataset>` で確かめてください。
- kaggle CLI は送信に失敗しても終了コード 0 で終わることがあります。ツールは出力の文言で成否を判定し、成功を確認できなければ終了コード 3 で終わります。そのときは Kaggle の画面で反映されたかを確かめてください。
- `kernel-metadata.json` の `machine_shape`（アクセラレータの種類）は空にしてあります。kaggle CLI のドキュメントには `NvidiaTeslaT4`（T4 ×2）や `NvidiaL4` が例として載っていますが、コンペで使える種類は公式ページで確認してください。GPU を使うときは `enable_gpu` も `"true"` にします。
