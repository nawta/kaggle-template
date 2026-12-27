---
name: review4
description: |
  Claude 2モデル + Codex 2モデル + CodeRabbit を並列実行し、ML コンペ向けの観点（リーク・CV・指標・OOF・提出形式）で
  コードレビューを統合する。Deepwiki MCP で外部リポジトリの仕様も裏取りできる。

  TRIGGER when: ユーザーがコードレビューを依頼したとき。例: "レビューして", "review", "コードレビューお願い",
  "この変更チェックして", "PRをレビュー", "diff見て指摘して", "/review4"。
  staged / unstaged / all / last-commit / branch のスコープが明示された場合も含む。
argument-hint: "[staged|unstaged|all|last-commit|branch]"
allowed-tools: Bash(bash "${CLAUDE_SKILL_DIR}/scripts/review4.sh" *) Read mcp__deepwiki__read_wiki_structure mcp__deepwiki__read_wiki_contents mcp__deepwiki__ask_question
---

# /review4 - 5レビュアー並列コードレビュー

使うモデルと推論の深さは `reviewers.env`（このスキルのフォルダ内）だけで管理しています。ここには書きません。
レビュー観点は `AGENTS.md` の「## Code Review Rules」から読み込みます。観点を直すときはそちらを直します。

## 実行手順

1. 次のコマンドで5レビュアー（Claude×2 / Codex×2 / CodeRabbit）の結果を取得する。数分〜数十分かかる。
   Bash ツールの既定の制限時間（2分）では足りないので、バックグラウンド実行（`run_in_background`）にして完了を待つ。
   途中で切れた出力を、レビュー全体の結果として扱わない。

```
bash "${CLAUDE_SKILL_DIR}/scripts/review4.sh" $ARGUMENTS
```

引数:
- 引数なし or `staged` → staged changes（デフォルト）。空なら自動で `last-commit` にフォールバック
- `unstaged` → unstaged changes と、未追跡の新規ファイル
- `all` → staged + unstaged + 未追跡。すべて空なら `last-commit` にフォールバック
- `last-commit` → 直近コミット（HEAD）
- `branch` → ベースブランチ（既定 `main`、環境変数 `REVIEW_BASE`）から分岐して以降の全変更

2. **（任意）Deepwiki MCP で外部リポジトリの仕様を確かめる**: 変更が著名な OSS（PyTorch, transformers, lightning, scikit-learn, LightGBM など）の API を呼んでいる場合、`mcp__deepwiki__ask_question` に `repoName` を指定して正しい使い方を確認する。レビュアーの指摘が API の仕様と合っているかを裏取りできる。

3. 出力（5レビュアーの結果）を受け取ったら、下の指示で統合レビューを作る。

## 統合レビューの作成指示

### 出力形式

```
## 統合コードレビュー

対象: <スコープ> / レビュアー: <結果の冒頭にあるモデル名をそのまま書く>

### Critical（スコアが信用できなくなる問題、または複数レビュアーが指摘した重大な問題）
- ...

### Warning（注意すべき点）
- ...

### Suggestion（改善提案）
- ...

### Good（良い点）
- ...

### レビュアー間の見解の相違
- ...（ある場合のみ）

### 確認できなかったこと
- 動かなかったレビュアー、差分だけでは判断できなかった観点
```

### 統合ルール

- **複数レビュアーが同じ問題を指摘** → 信頼度が高い。Critical への格上げを検討する
- **1レビュアーのみの指摘** → 該当コードを自分で読んで確かめ、妥当なら残す。確かめられなければ「未確認」と添える
- **Critical に載せる指摘は、必ず該当箇所（ファイルと行）を読んでから載せる。** リークや添字のずれは、可能なら小さな再現（数行の Python）で確かめる
- **レビュアー間で矛盾する指摘** → 両方の見解を「見解の相違」に書く
- **具体的な修正案がある場合** → コードブロックで示す
- 各指摘には指摘したレビュアーを `[Claude-1]` `[Claude-2]` `[Codex-1]` `[Codex-2]` `[CodeRabbit]` のタグで示す
- **Deepwiki で API 仕様を裏取りした場合** → `[Deepwiki: <repo>]` のタグを付ける
- **出力が無い・失敗したレビュアーがある場合** → 動いたレビュアーだけで統合し、誰が動かなかったかと理由（結果に含まれるエラーの抜粋）を「確認できなかったこと」に書く。Codex が既定モデルに切り替わって実行された場合も、その旨を書く
- **差分が途中で切られた場合**（結果の冒頭に表示される）→ 切られた範囲はレビューされていない。スコープを分けて再実行するよう伝える

### このリポジトリでの運用

作業の区切りごとにこのスキルで2回レビューする（1回目の指摘を直したあと、もう1回）。2回目で Critical が残っていれば、直してから次に進む。
