# MLコンペ用実験テンプレート

Claude Code / Codex との協働を前提とした Kaggle コンペティション用テンプレート。
エージェントに実験を任せても、CV の数字を信用できる状態を保つための仕組み（共有 fold、評価器の凍結、実験台帳、提出前の検査、フック）を最初から入れてあります。

## 特徴

- **動く最小パイプライン**: 合成データのサンプル実験が、fold 作成 → CV → OOF・テスト予測 → 提出ファイルの検査まで通る
- **共有 fold と評価器の凍結**: 指標・CV ループ・fold・結果の記録をハッシュで固定し、スコアのために評価側を書き換える事故を防ぐ
- **機械可読の実験台帳**: 実行ごとに `results.json` と OOF を保存し、`docs/experiments.md` の表を自動生成。捨てた実験・落ちた実験も残す。指標・評価器・fold・正解が違う実験は別の系列に分け、比べてよい実験どうしだけでベストを選ぶ
- **提出とアップロードは dry-run が既定**: 形式・提出枠・CV の出どころを検査してから、人が承認して実行
- **Claude Code のガードレール**: `input/` と凍結中の評価器への編集を拒否、提出コマンドの前に確認、セッション開始時に現在の状態を表示
- **手順のスキル化**: コンペの立ち上げ、調査、実験、検証、誤差分析、アンサンブル、提出、振り返り
- **過去の上位解法データベース**: 過去のコンペで上位とそれ以外を分けた要因を、出典と根拠の種類つきで記録（`survey/kaggle_kb/`）。`python3 tools/kaggle_kb.py` で似たコンペ・差・定石を検索
- **Docker** による Kaggle と同じ環境、**Hydra** による設定管理、**wandb** による学習ログ
- **実験の分離管理**: 人間用 (`exp{NNN}_`) と Claude 用 (`exp{A-Z}{NN}_`) の命名規則、`SESSION_NOTES.md` によるセッション間の引き継ぎ

仕組みの説明は [`docs/agentic_kaggle.md`](docs/agentic_kaggle.md)、ルールは [`AGENTS.md`](AGENTS.md) にあります。

## まず動かす

```sh
make uv-setup     # 依存を入れる
make check        # lint・テスト・評価器の検証
make sample       # サンプル実験2本 → アンサンブル → 台帳の更新（wandb は無効）
```

`make sample` のあと、`output/experiments/` に成果物、`docs/experiments.md` に表ができます。`make help` で全コマンドを表示します。

## Quickstart: 新しいコンペを始める

1. このテンプレートからリポジトリを作成
2. Claude Code で `/kaggle-kickoff <コンペの slug>` を実行する

`/kaggle-kickoff` が次を順に進め、段階ごとに確認を取ります。手で進める場合も同じ順です。

1. `competition/competition.toml` にコンペの事実（締切、提出回数、ルール）を転記
2. `competition/metric.py` に指標を実装し、`tests/test_metric.py` で手計算と突き合わせる
3. データを `input/<slug>/` に配置し、EDA を `competition/overview.md` にまとめる
4. 検証の切り方を決め、共有 fold を作る（`make folds`）
5. サンプル実験をコピーしてベースラインを作り、全 fold を回す
6. 評価器を凍結する（`make freeze`）
7. `KAGGLE_DIRECTION.md` に方針を書き、`/kaggle-research` で仮説の一覧を作る

## 日々の流れ

```sh
make debug EXP=exp001_baseline                 # 1 fold だけ通す（出力先は 001_debug。本番の結果を上書きしない）
make train EXP=exp001_baseline NUM=001         # 全 fold をバックグラウンドで実行
make jobs                                      # running / done / failed / died
make results                                   # 台帳と docs/experiments.md を更新
make ensemble NAME=v1 RUNS="output/experiments/exp001_baseline/001 output/experiments/expA00_gbdt/001"
make submit FILE=output/experiments/exp001_baseline/001/submission.csv MSG="baseline"   # 事前検査のみ
make submit-execute FILE=... MSG="..."         # 実際に提出（人が確認してから）
make lb                                        # LB を台帳に書き戻す
```

外へ送るコマンドは、名前の末尾が `-execute` のターゲットだけです（`submit-execute`、`push-code-execute`、`push-kernel-execute`、`upload-model-execute`）。それ以外は、`ARGS` や `FILE` などの変数に `--execute` を入れても何も送りません（Makefile と、呼ばれたツールの両方で止めます）。

Claude Code では、同じ流れをスキルで進めます: `/kaggle-experiment`、`/kaggle-score-check`、`/kaggle-leak-audit`、`/kaggle-error-analysis`、`/kaggle-ensemble`、`/kaggle-submit`、`/kaggle-retro`、`/review4`。一覧は `AGENTS.md` の「作業の手順」。

## Structure

```text
.
├── competition/              # コンペの事実と評価
│   ├── competition.toml      #   締切・提出回数・ルール（機械可読）
│   ├── metric.py             #   指標の唯一の実装
│   ├── experiment.template.toml  # 仮説・打ち切り条件・予算の雛形
│   ├── overview.md           #   EDA結果・データ概要
│   └── related_competitions.md #   類似コンペの知見
│
├── experiments/              # 実験フォルダ（pipeline.py / run.py / exp/*.yaml / SESSION_NOTES.md）
│   ├── exp{NNN}_{名前}/      #   人間用実験（例: exp001_baseline）
│   └── exp{A-Z}{NN}_{名前}/  #   Claude用実験（例: expA00_baseline）
│
├── utils/                    # 共通コード（fold、CV、成果物、提出形式、共通の流れ）
├── tools/                    # コマンドラインツール（台帳、アンサンブル、提出、ジョブ、Kaggle への送信）
├── kernel/                   # コード提出型コンペの推論スクリプト
├── tests/                    # テストコード
│
├── docs/
│   ├── agentic_kaggle.md     # 仕組みの説明（設計ドキュメント）
│   ├── experiments.md        # 実験記録 & 知見集約（表は自動生成）
│   ├── results.tsv           # 実験台帳
│   ├── hypotheses.md         # 仮説の一覧
│   ├── anti_patterns.md      # 効かなかった施策
│   └── review4.md            # レビュースキルの説明
│
├── survey/                   # 調査蓄積（papers / discussion / writeups / models / leak_scan / kaggle_kb）
├── input/                    # 入力データ（Git 管理外・読み取り専用）
├── output/                   # 実験出力（Git 管理外）
├── logs/                     # 開発ログ、ジョブのログ
├── notebooks/                # Jupyter notebooks
│
├── .claude/                  # Claude Code の設定（skills / hooks / rules / agents / settings.json）
├── .nstack/config.toml       # nstack を使う場合のプロジェクト設定
├── AGENTS.md                 # Claude Code と Codex 共通のルール
├── CLAUDE.md                 # Claude Code 固有の設定（AGENTS.md を読み込む）
├── KAGGLE_DIRECTION.md       # このコンペの方針
├── TODO.md                   # タスク管理
├── Makefile
├── pyproject.toml
├── Dockerfile / Dockerfile.cpu
└── compose.yaml / compose.cpu.yaml
```

実験フォルダの命名規則と `SESSION_NOTES.md` の決まりは `AGENTS.md` の「ディレクトリと命名」にあります。

## Hydra による Config 管理

- Config は dataclass で定義（エディタ補完・タイポ防止）
- 共通設定: `utils/env.py` の `EnvConfig`
- 実験固有設定: `experiments/{実験名}/pipeline.py` の `ExpConfig` と、`experiments/{実験名}/exp/{minor}.yaml`
- 実行時に `exp={minor_version}` でオーバーライド
- `{major_exp_name}` と `{minor_exp_name}` の組み合わせで実験を再現（実行時の設定は出力フォルダの `config.yaml` と `results.json` にも残る）

## プロジェクト初期設定

このテンプレートを新しいコンペで使用する際に、以下の項目を変更してください（`/kaggle-kickoff` が案内します）。

- [ ] `pyproject.toml` の `name` をプロジェクト名に変更
- [ ] 各実験の `run.py` の `WANDB_PROJECT_NAME` をプロジェクト名に変更
- [ ] `competition/competition.toml` にコンペの事実を記入
- [ ] `competition/metric.py` を公式の指標に書き換え、`tests/test_metric.py` の期待値を手計算の値に更新
- [ ] `KAGGLE_DIRECTION.md` に方針を記入
- [ ] `.env.example` を `.env` にコピーして認証情報を設定

## 環境構築

環境構築には uv と Docker の2つの方法があります。ローカルで手軽に開発したい場合は uv、Kaggle環境と同一の環境で実行したい場合は Docker を使用してください。

### uv による環境構築

```sh
# セットアップ（Python は .python-version の 3.13 を使う）
make uv-setup

# 依存を固定する（初回と、依存を変えたとき。uv.lock をコミットする）
make lock

# jupyter lab を起動する場合
make uv-jupyter

# スクリプトを実行する場合
uv run python -m experiments.exp000_sample.run exp=001
```

### Docker による環境構築

Kaggle 公式イメージのタグは `Makefile` の `KAGGLE_IMAGE_TAG` で管理しています（既定 `v174`）。

```sh
# タグのイメージが存在するか確認
make image-check

# imageのbuild
make build

# bash に入る場合
make bash

# jupyter lab を起動する場合（http://localhost:8889。このマシンからだけ接続できる）
make jupyter

# CPUで起動する場合はCPU=1やCPU=True などをつける
# コンテナの中では uv を使わないので、make RUNNER= test のように RUNNER を空にする
```

### Kaggle の認証

`kaggle auth login`、環境変数 `KAGGLE_API_TOKEN`、`~/.kaggle/access_token`、`~/.kaggle/kaggle.json` のどれかを用意します（`.env.example` を参照）。

## スクリプトの実行方法

```sh
# python -m experiments.{major_version_name}.run exp={minor_version_name}

python -m experiments.exp000_sample.run exp=001 exp.debug=true   # 1 fold だけ・wandb 無効（出力先は 001_debug）
python -m experiments.exp000_sample.run exp=001                  # 全 fold（出力先は 001）
python -m experiments.exp000_sample.run exp=001 exp.seed=1       # 設定を上書き（出力先は 001_seed=1）
```

※ `python -m` を使用することで、カレントディレクトリがPythonパスに追加され、`utils` モジュールを正しくインポートできます。ツールも同じ形で実行します（`python -m tools.collect_results` など）。

## エージェント用の外部スキル

Discussion 同期・上位解法の取得・モデル一覧・公開モデルの調査のスキル、nstack、pstack はこのリポジトリに入れていません。次で確認・導入します。

```sh
tools/setup_agent_skills.sh status         # スキル・CLI・認証の状況
tools/setup_agent_skills.sh kaggle-skills  # kaggle-discussion-sync / kaggle-writeup-fetch / kaggle-model-sync / kaggle-model-leak-scan
tools/setup_agent_skills.sh kaggle-env --check  # 各スキルを動かせる Python があるかを確かめる（何も入れない）
tools/setup_agent_skills.sh kaggle-env     # 無ければ、スキル用の仮想環境を作る（requests などを PyPI から入れる）
tools/setup_agent_skills.sh nstack         # nstack（/nstack と RStack スキル）
tools/setup_agent_skills.sh pstack         # pstack プラグインの入れ方を表示
```

## 関連ドキュメント

| ファイル | 内容 |
|---------|------|
| `AGENTS.md` | 共通ルール（標準ルール、禁止事項、Kaggle のガードレール、命名規則、レビュー観点） |
| `CLAUDE.md` | Claude Code 固有の設定（Ultrathink、フックとスキルの概要、Codex 連携、調査ツール） |
| `KAGGLE_DIRECTION.md` | このコンペの方針（狙い、分担、進め方） |
| `docs/agentic_kaggle.md` | 仕組みの説明と、確認できていないこと |
| `docs/guardrail_audit.md` | ガードレールが実際に効くかを測った記録（修正前後の実測） |
| `docs/kaggle_kb.md` / `survey/kaggle_kb/README.md` | 過去の上位解法データベースの設計 / 使い方 |
| `docs/experiments.md` | 実験記録 & 知見集約 |
| `docs/hypotheses.md` / `docs/anti_patterns.md` | 仮説の一覧 / 効かなかった施策 |
| `docs/review4.md` | `/review4` の設定と動作 |
| `kernel/README.md` | コード提出型コンペの手順 |
| `competition/overview.md` | EDA・データ概要テンプレート |
| `survey/papers/README.md` | 論文調査ガイド |
| `survey/discussion/README.md` | ディスカッション定点観測ガイド |
| `survey/models/README.md` | コンペで使われているモデルの定点観測 |
| `survey/leak_scan/README.md` | コンペ向けに外で公開されたモデル・データの調査 |
| `survey/writeups/README.md` | 上位解法のまとめ方 |
