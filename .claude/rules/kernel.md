---
paths:
  - "kernel/**"
---

# コード提出型コンペの推論側を触るときの決まり

- **前処理・特徴量・モデルは `experiments/<exp>/pipeline.py` から import する。** 推論側に書き写さない（学習と推論で処理がずれる）。
- **パスは引数か `find_input()` で受ける。** `/kaggle/input/...` を決め打ちしない。ローカルでも同じコードが動く状態を保つ。
- **`enable_internet` と `is_private` を勝手に変えない。** インターネット不可のコンペで `true` にすると提出に使えず、公開するとルール違反になりうる。
- **push と提出は dry-run まで。** `python -m tools.push_kaggle ... --execute` と `tools.submit --execute` は人が確認してから実行する。
- **実行時間を見積もってから push する。** 隠しテストは公開テストより大きいことが多い。上限は `competition/competition.toml` の `[code_competition]`。
- 変更したら `python kernel/inference.py --exp <exp> --code-dir . --output-dir tmp/kaggle_out` でローカル実行し、`submission.csv` の形式検査が通ることを確かめる。
