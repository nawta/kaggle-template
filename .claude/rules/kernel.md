---
paths:
  - "kernel/**"
---

# コード提出型コンペの推論側を触るときの決まり

- **処理・設定・fold を学習と共有する。** `experiments/<exp>/pipeline.py` の `run` を呼び、設定は学習の記録（`results.json` の `config`）、fold は共有 fold 表を使う。推論側に前処理やモデルを書き写さない（学習と推論で処理がずれる）。
- **設定の読み方を緩めない。** 学習の記録が無いときの yaml の読み直しは、Hydra と同じ結果になると言い切れる書き方だけを受け付けている。止まるからといって、近い値で進むように書き換えない（学習と違う設定のまま、落ちずに提出ファイルができてしまう）。
- **パスは引数か `find_input()` で受ける。** `/kaggle/input/...` を決め打ちしない。ローカルでも同じコードが動く状態を保つ。
- **`enable_internet` と `is_private` を勝手に変えない。** インターネット不可のコンペで `true` にすると提出に使えず、公開するとルール違反になりうる。
- **push・アップロード・提出は dry-run まで。** `--execute` を付けた実行（`make` では末尾が `-execute` のターゲット）は人が確認してから行う。
- **実行時間を見積もってから push する。** 隠しテストは公開テストより大きいことが多い。上限は `competition/competition.toml` の `[code_competition]`。
- 変更したら `python kernel/inference.py --exp <exp> --run <番号> --code-dir . --output-dir tmp/kaggle_out` でローカル実行し、`submission.csv` の形式検査が通ることを確かめる。
