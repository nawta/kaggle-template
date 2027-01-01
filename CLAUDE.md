# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

プロジェクト共通のルール（最も重要なルール、標準ルール、禁止事項、Kaggle のガードレール、命名規則、実験ドキュメントの書き方、レビュー観点）は AGENTS.md にあります。Codex も同じファイルを読みます。

@AGENTS.md

以下は Claude Code だけに関わる内容です。

## タスク実行ガイドライン - Ultrathink Mode

### 目的
与えられたタスクに対して、ultrathink （拡張思考）を用いて徹底的な調査と分析を行い、高品質な提案と実装を提供する。

`ultrathink` は、プロンプトに書いたそのターンにだけ深い推論を求めるキーワードです。セッション全体の推論の深さは、起動時の `--effort` か環境変数 `CLAUDE_CODE_EFFORT_LEVEL` で指定します。

### 実行プロセス

1. **初期分析**（Ultrathink Phase）
   - タスクの要件を完全に理解
   - 関連する全ての側面を検討
   - 必要な情報と調査範囲を特定
   - **重要**：不明な点は推測せず、確認を優先

2. **情報収集**（Research Phase）
   - コードベースの関連部分を徹底的に確認
   - 周辺コードとの依存関係を把握
   - 必要に応じてドキュメントやWeb情報を参照
   - 既存の実装パターンを理解

3. **解決策の検討**（Solution Design Phase）
   - 複数のアプローチを比較検討
   - 各案の実現可能性とトレードオフを評価
   - プロジェクトのベストプラクティスとの整合性を確認
   - 将来の拡張性を考慮

4. **実装計画**（Implementation Planning Phase）
   - 推奨する解決策を根拠と共に説明
   - 実装の具体的な手順を段階的に提示
   - 影響を受けるファイルと変更内容を明確化
   - テスト方針を含める

5. **リスク評価**（Risk Assessment Phase）
   - 潜在的な問題点を特定
   - 副作用や破壊的変更の可能性を評価
   - 必要な確認事項を列挙

品質保証基準と禁止事項は AGENTS.md の「標準ルール」にあります。

## Claude Code の仕組み（このリポジトリで有効なもの）

- **フック**（`.claude/settings.json`）: セッション開始時に現在の状態（ベスト CV、評価器の凍結状態、ジョブ）を表示する。`input/` と凍結中の評価器への編集は拒否される。提出・アップロード・再凍結のコマンドは実行前に確認が入る。Python ファイルは編集後に ruff で整形される。フックに止められたら、回避せずに理由を読んで人に相談する。
- **パス別ルール**（`.claude/rules/`）: `experiments/`、`competition/`、`kernel/`、`tools/` を触ると、その場所の決まりが読み込まれる。
- **スキル**（`.claude/skills/`）: 手順の一覧は AGENTS.md の「作業の手順」。`/kaggle-submit` と `/kaggle-autoloop` は人が呼んだときだけ動く。同名のスキルが `~/.claude/skills/` にあると、そちらが優先される。
- **サブエージェント**（`.claude/agents/`）: `leak-auditor` と `score-skeptic` は読み取り専用。`/kaggle-leak-audit` と `/kaggle-score-check` から、実装の文脈を引き継がない別の目として起動される。
- **個人設定**: `.claude/settings.local.json` は個人の許可リスト。共有したい設定は `.claude/settings.json` に書く。

## Codex CLI 連携ガイド
ユーザーが **「Codexと相談しながら進めて」** （または同義語）と指示した場合、Claude は以降のタスクを **Codex**（`.mcp.json` の `codex` サーバー。モデルは Codex 側の既定、または `.claude/skills/review4/reviewers.env` の `CODEX_MODEL_1`）と協調しながら進める。
この際，実装でエラーが解消できなくて困ったらCodexに聞いてみるとネット検索結果をうまくまとめて返してくれることが多い．

## 調査ツールの使い分け
- **論文・サーベイ調査時**: `paper-search-mcp` を使用する（arXiv, Semantic Scholar, OpenAlex など横断検索）
- **外部リポジトリの内部調査時**: `deepwiki` MCP または `gh` (GitHub CLI) を活用する
- **Kaggle の Discussion・上位解法**: `/kaggle-discussion-sync` と `/kaggle-writeup-fetch`（入っていなければ `tools/setup_agent_skills.sh kaggle-skills`）。使い方は `/kaggle-research`
- **コンペで使われているモデルと、外に公開されたモデル**: `/kaggle-model-sync` と `/kaggle-model-leak-scan`（入れ方は同じ）。見つけたものを使うかどうかは人が決める

## コンペ固有の設定

コンペごとの詳細な方針・ワークフローは `KAGGLE_DIRECTION.md` に記載する。
新しいコンペを開始する際は、まず `/kaggle-kickoff` の手順で `competition/competition.toml` と `KAGGLE_DIRECTION.md` を確認・更新すること。


上記のガイドラインに従ってください！
