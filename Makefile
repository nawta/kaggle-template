# kaggle-template の作業コマンド集。`make help` で一覧を表示する。
# 設計ドキュメント: docs/agentic_kaggle.md

# ---- 設定 ---------------------------------------------------------------------
# Kaggle 公式イメージのタグ（https://github.com/Kaggle/docker-python/releases）。ここだけ変えればよい
KAGGLE_IMAGE_TAG ?= v174
export KAGGLE_IMAGE_TAG

CPU_FLAG :=
ifneq ($(CPU),)
    CPU_FLAG := -f compose.cpu.yaml
endif

# Python の起動方法。Docker の中など uv を使わない場所では `make UV= test` のように空にする
UV ?= uv run
PY := $(UV) python

EXP ?=
NUM ?= 001
ARGS ?=

default: build

.PHONY: default help build bash jupyter down image-check uv-setup uv-jupyter lock \
        lint format typecheck test check sample debug train jobs tail wait folds freeze refreeze verify \
        results ensemble submit submit-execute lb push-code push-kernel skills-status hooks-test

help: ## このヘルプを表示
	@grep -hE '^[a-zA-Z_-]+:.*## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*## "} {printf "  %-16s %s\n", $$1, $$2}'

# ---- Docker -------------------------------------------------------------------
build: ## Docker イメージをビルド（CPU=1 で CPU 版）
	docker compose $(CPU_FLAG) build

bash: ## コンテナで bash を開く
	docker compose $(CPU_FLAG) run --rm kaggle bash

jupyter: ## コンテナで JupyterLab を起動（http://localhost:8889）
	docker compose $(CPU_FLAG) up

down: ## コンテナを止める
	docker compose $(CPU_FLAG) down

image-check: ## KAGGLE_IMAGE_TAG のイメージが存在するか確認
	docker manifest inspect gcr.io/kaggle-gpu-images/python:$(KAGGLE_IMAGE_TAG) > /dev/null && echo "GPU 版 $(KAGGLE_IMAGE_TAG): あり"
	docker manifest inspect gcr.io/kaggle-images/python:$(KAGGLE_IMAGE_TAG) > /dev/null && echo "CPU 版 $(KAGGLE_IMAGE_TAG): あり"

# ---- uv 環境 ------------------------------------------------------------------
uv-setup: ## uv で依存を入れる（開発用ツール込み）
	uv sync --group dev

uv-jupyter: ## uv 環境で JupyterLab を起動
	uv run jupyter lab --port=8889

lock: ## uv.lock を作り直す（依存を変えたら実行してコミット）
	uv lock

# ---- 品質 ---------------------------------------------------------------------
lint: ## ruff で検査（import 順・古い書き方・バグになりやすい書き方）
	$(UV) ruff check .
	$(UV) ruff format --check .

format: ## ruff で整形
	$(UV) ruff check --fix .
	$(UV) ruff format .

typecheck: ## ty で型検査（参考。CI では落とさない）
	$(UV) ty check

test: ## テストを実行
	$(PY) -m pytest

check: lint test verify ## コミット前の一括確認（lint + test + 評価器の検証）

hooks-test: ## Claude Code のフックだけをテスト
	$(PY) -m pytest tests/test_hooks.py

# ---- 実験 ---------------------------------------------------------------------
sample: ## サンプル実験2本を全 fold で回し、アンサンブルと台帳更新まで通す（wandb 無効）
	WANDB_MODE=disabled $(PY) -m experiments.exp000_sample.run exp=001
	WANDB_MODE=disabled $(PY) -m experiments.expA00_sample.run exp=001
	$(PY) -m tools.hill_climb output/experiments/exp000_sample/001 output/experiments/expA00_sample/001 --name sample
	$(PY) -m tools.collect_results

debug: ## 1 fold だけ手元で実行: make debug EXP=exp001_x [NUM=001]
	@test -n "$(EXP)" || (echo "EXP=<実験フォルダ名> を指定してください" && exit 2)
	$(PY) -m experiments.$(EXP).run exp=$(NUM) exp.debug=true $(ARGS)

train: ## バックグラウンドで学習: make train EXP=exp001_x [NUM=001] [ARGS="exp.seed=1"]
	@test -n "$(EXP)" || (echo "EXP=<実験フォルダ名> を指定してください" && exit 2)
	tools/run_bg.sh start $(EXP)-$(NUM) -- $(PY) -m experiments.$(EXP).run exp=$(NUM) $(ARGS)

jobs: ## バックグラウンドジョブの一覧（running / done / failed / died）
	tools/run_bg.sh status

tail: ## ジョブのログ末尾: make tail JOB=exp001_x-001
	tools/run_bg.sh tail $(JOB)

wait: ## ジョブの終了を待つ: make wait JOB=exp001_x-001
	tools/run_bg.sh wait $(JOB)

# ---- 評価器（指標・CV・fold） ----------------------------------------------------
folds: ## 共有 fold 表を作る: make folds ARGS="--train input/x/train.csv --id-col id --strategy kfold"
	$(PY) -m tools.make_folds $(ARGS)

freeze: ## 評価器を凍結: make freeze REASON="CV 設計を確定"
	$(PY) -m tools.evaluator_lock freeze --reason "$(REASON)"

refreeze: ## 評価器を直したあとの再凍結（理由必須）: make refreeze REASON="指標のバグ修正"
	$(PY) -m tools.evaluator_lock refreeze --reason "$(REASON)"

verify: ## 評価器が凍結後に書き換えられていないか確認
	$(PY) -m tools.evaluator_lock verify

# ---- 台帳とアンサンブル ----------------------------------------------------------
results: ## results.json を集計して docs/results.tsv と docs/experiments.md を更新
	$(PY) -m tools.collect_results

ensemble: ## OOF で hill climbing: make ensemble NAME=v1 RUNS="output/experiments/a/001 output/experiments/b/001"
	$(PY) -m tools.hill_climb $(RUNS) --name $(NAME) $(ARGS)

# ---- 提出 ---------------------------------------------------------------------
submit: ## 提出の事前検査（何も送らない）: make submit FILE=output/experiments/x/001/submission.csv MSG="..."
	$(PY) -m tools.submit $(FILE) -m "$(MSG)" $(ARGS)

submit-execute: ## 実際に提出する（人が確認してから）: make submit-execute FILE=... MSG="..."
	$(PY) -m tools.submit $(FILE) -m "$(MSG)" --execute $(ARGS)

lb: ## 提出の採点状況を確認し、台帳に LB を書き戻す
	$(PY) -m tools.check_submission $(ARGS)

push-code: ## コードコンペ: ソースを Dataset に（dry-run。送るときは ARGS="--execute"）: make push-code EXP=exp001_x
	$(PY) -m tools.push_kaggle code $(if $(EXP),--exp $(EXP),) $(ARGS)

push-kernel: ## コードコンペ: kernel/ の推論スクリプトを検査（dry-run。送るときは ARGS="--execute"）
	$(PY) -m tools.push_kaggle kernel $(ARGS)

# ---- エージェント ---------------------------------------------------------------
skills-status: ## スキル・MCP・CLI・認証の状況を表示
	tools/setup_agent_skills.sh status
