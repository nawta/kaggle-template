# SESSION_NOTES: exp000_sample

<!-- 各セッションで行った作業を記録する。セッション間の知識継続に使用。 -->

## セッション 1

- **日付**:
- **目標**:

### 仮説

-

### 試したアプローチと結果

| アプローチ | CV | LB | 備考 |
|-----------|----|----|------|
|           |    |    |      |

### ファイル構成

- `pipeline.py`: 実験の本体（データの読み方・特徴量・モデル。合成データに Ridge 回帰）
- `run.py`: Hydra の入口（設定の読込と wandb の記録）
- `config.yaml`: Hydra 設定
- `exp/000.yaml`: 動作確認用（fold 0 だけ）
- `exp/001.yaml`: 全 fold を回す設定

### 重要な知見

-

### 次のステップ

- [ ]

### 性能変化の記録

| 変更内容 | CV (before) | CV (after) | 差分 |
|---------|------------|-----------|------|
|         |            |           |      |

### コマンド履歴

```bash
make debug EXP=exp000_sample                       # 1 fold だけ・wandb 無効
uv run python -m experiments.exp000_sample.run exp=001
make train EXP=exp000_sample NUM=001               # バックグラウンドで全 fold
make results                                       # 台帳を更新
```
