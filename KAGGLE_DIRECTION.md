# KAGGLE_DIRECTION: このコンペの方針

<!-- 新しいコンペ開始時にこのファイルを記入する（/kaggle-kickoff の手順 8）。 -->

このファイルに書くのは「このコンペでどう戦うか」です。同じことを2か所に書かないよう、置き場所を分けています。

| 何を | どこに |
|---|---|
| コンペの事実（slug、締切、提出回数、ルール） | `competition/competition.toml` |
| 指標の定義と実装 | `competition/metric.py` |
| データの理解（EDA） | `competition/overview.md` |
| 全コンペ共通のルール・命名規則・ガードレール・ディレクトリ構成 | `AGENTS.md` |
| 試す仮説の一覧 | `docs/hypotheses.md` |
| 効かなかった施策 | `docs/anti_patterns.md` |
| 仕組みの説明（fold、台帳、凍結、フック） | `docs/agentic_kaggle.md` |

## 対象コンペ情報

- **コンペ名**: （ここに記入）
- **URL**: （ここに記入）
- **期間**: （ここに記入。ツールが読む締切は `competition/competition.toml` の `[schedule]`）
- **評価指標**: （ここに記入。実装は `competition/metric.py`）

## 狙いと作戦

- **目標**: （順位・メダル）
- **勝負どころ**: （データ・特徴・モデル・アンサンブル・後処理のどこで差がつくと見ているか）
- **検証の切り方と根拠**: （テストがどう切られているか。EDA のどの事実から決めたか）
- **CV と LB のどちらを信じるか**: （Public LB の件数、最初の提出で見た CV と LB の対応）
- **計算資源と時間の配分**: （GPU、1実験の所要時間の上限、締切までの使い方）

## 人とエージェントの分担

上位の事例では、スコアを伸ばした判断は人から出ています。エージェントは実行・測定・記録を速く正確に回す役です。

| 人が決める | エージェントが行う |
|---|---|
| 何を試すか（仮説の採否と優先順位） | 仮説の候補を根拠つきで提案する |
| 検証の切り方、評価器の変更と再凍結 | 分割の案と根拠を出す。評価器のバグは編集せずに報告する |
| 提出するか、何を最終提出にするか | 事前検査（dry-run）と判断材料の整理 |
| ワースト例を見て原因を考える | 誤差分析の表と図を、人が見やすい形に整える |
| 仕様の変更、比較対象や処理の省略 | 手詰まりの状況を報告して指示を待つ |
| ルールの解釈（外部データ、公開の可否） | 公式ページの該当箇所を示す |

## コンペ進行方法

各段階の詳しい手順はスキルにあります（一覧は `AGENTS.md` の「作業の手順」）。

### 1. 立ち上げ（`/kaggle-kickoff`）
1. `competition/competition.toml` に事実を転記し、`competition/metric.py` を実装して手計算と突き合わせる
2. データを `input/` に配置し、EDA の結果を `competition/overview.md` にまとめる
3. 検証の切り方を決めて共有 fold を作り、ベースラインを通す
4. 評価器を凍結し（`make freeze`）、最初の提出で CV と LB の対応を確かめる

### 2. 調査（`/kaggle-research`）
1. 類似コンペの上位解法を調査 → `competition/related_competitions.md`、`survey/writeups/`
2. 関連論文を調査 → `survey/papers/`
3. Kaggle Discussion を定期的に確認 → `survey/discussion/`。`/kaggle-discussion-sync` スキルを利用（使い方は `survey/discussion/README.md`）
   - 公開ノートブックが使うモデルは `/kaggle-model-sync` で `survey/models/`、コンペ向けに外で公開されたモデルやデータは `/kaggle-model-leak-scan` で `survey/leak_scan/` に出す。使うかどうかは、Rules を確かめて人が決める
4. 調べたことを仮説に変換 → `docs/hypotheses.md`

### 3. 改善サイクル（`/kaggle-experiment`）
1. 仮説を1つ選び、実行前に主張と棄却の条件を `SESSION_NOTES.md` に書く
2. 1点だけ変えて実験し、`make results` で台帳を更新する
3. 改善は `/kaggle-score-check` で確かめ、判定（keep / discard / crash）を台帳に残す
4. 知見を `docs/experiments.md` に、効かなかった施策を `docs/anti_patterns.md` に集約する
5. 頭打ちになったら `/kaggle-error-analysis` で外している行を見て、次の仮説を作る

### 4. 仕上げ
1. `/kaggle-ensemble` で OOF からアンサンブルを作る
2. `/kaggle-submit` で提出する（コード提出型は `/kaggle-code-competition`）
3. 最終提出を選び、終了後に `/kaggle-retro` で振り返る

## 学習コードの要件

- **学習ログ**: wandb で損失値、評価指標、学習率を記録
- **途中再開**: チェックポイントからの再開をサポート（長時間学習の場合）
- **AMP (Automatic Mixed Precision)**: GPU メモリ効率化のため推奨
- **シード固定**: 再現性のため `seed` を設定で管理（fold の分割は `fold_seed` で別に管理する）
- **成果物**: 全実験が `results.json`・`oof.csv`・`test_pred.csv` を同じ形で保存する（`utils/runner.py` が行う）

## survey/ の運用ガイド

### 論文調査 (`survey/papers/`)
- 詳細は `survey/papers/README.md` を参照
- ファイル命名: `{YYYY}_{著者名}_{短縮タイトル}.md`

### ディスカッション定点観測 (`survey/discussion/`)
- 詳細は `survey/discussion/README.md` を参照
- JSON スクレイピングデータは gitignore 対象

### 使われているモデルの定点観測 (`survey/models/`)
- 詳細は `survey/models/README.md` を参照
- 数は、見た公開ノートブックの中での数。JSON は gitignore 対象（報告の `.md` は残る）

### 外で公開されたモデル・データの調査 (`survey/leak_scan/`)
- 詳細は `survey/leak_scan/README.md` を参照
- 見つけたものを使うかどうかは、Rules を確かめて人が決める。JSON は gitignore 対象

### 上位解法 (`survey/writeups/`)
- 詳細は `survey/writeups/README.md` を参照
- 1コンペ1ファイルで、このコンペに持ち込めそうな部品までまとめる

## competition/ の運用ガイド

- `competition/competition.toml`: コンペの事実（機械可読）。公式ページから転記する。コンペ開始時に記入。
- `competition/metric.py`: 指標の唯一の実装。凍結後は書き換えない。
- `competition/overview.md`: EDA 結果のまとめ。コンペ開始時に記入。
- `competition/related_competitions.md`: 類似コンペの調査結果。ベースライン構築前に記入。
- `competition/experiment.toml`: 問い・仮説・打ち切り条件・予算（`experiment.template.toml` から作る。nstack と共用）。

## Codex MCP サーバーの活用

Codex MCP サーバー（`mcp__codex__codex`）を以下の場面で積極的に活用する。

### サーベイ時の活用
- 論文調査（`survey/papers/`）や類似コンペ調査（`competition/related_competitions.md`）を行う際、Codex を使って情報収集・要約を行う
- Kaggle Discussion の調査時にも Codex を活用し、効率的に知見を収集する
- 調査フェーズ全般で Codex のネット検索・分析能力を活かす

### コードレビュー時の活用
- 実験コードの実装後、Codex を使ってコードレビューを実施する
- レビュー観点は `AGENTS.md` の「Code Review Rules」（リーク、分割、指標、OOF、学習と推論の一致、提出形式など）
- 重要な変更（モデルアーキテクチャ変更、学習パイプライン変更など）は特に Codex レビューを推奨
