# /review4 - 5レビュアー並列コードレビュー

## 概要

`/review4` は、5つのレビュアー（Claude 2モデル + Codex 2モデル + CodeRabbit CLI）を並列実行してコードレビューを行い、結果を統合するスキルです。さらに Deepwiki MCP を任意で参照し、外部 OSS の API 仕様を裏取りします。

レビュー観点は ML コンペ向けです。コンペのコードのバグは落ちずに「信用できない CV」を黙って作るので、リーク、分割、指標、OOF の行数と並び、学習と推論の一致、提出形式を名指しで確認します。観点の本文は `AGENTS.md` の「## Code Review Rules」に1か所だけ置いてあり、スクリプトが実行時に読み込みます（Codex の PR レビューも同じ節を参照します）。

## 使い方

Claude Code のチャットで以下のように入力します:

```
/review4              # staged changes をレビュー（デフォルト, 空なら last-commit にフォールバック）
/review4 staged       # staged changes をレビュー（空なら last-commit にフォールバック）
/review4 unstaged     # unstaged changes と未追跡の新規ファイルをレビュー
/review4 all          # staged + unstaged + 未追跡をレビュー（すべて空なら last-commit にフォールバック）
/review4 last-commit  # 直近コミット（HEAD）をレビュー
/review4 branch       # ベースブランチ（既定 main）から分岐して以降の全変更をレビュー
```

`git diff` には未追跡のファイルが出ないので、新しい実験フォルダを作った直後は `unstaged` か `all` を使います。

## フォールバック動作

`staged`（デフォルト）または `all` スコープで対応する差分が空の場合、自動的に直近コミット（HEAD）のレビューに切り替わります。コミット後すぐに `/review4` を実行しても空振りしないようになっています。

`last-commit` は HEAD のコミットそのものを見ます（`git show HEAD`）。マージコミットは第1親との差分を見ます。HEAD が `uv.lock` のような除外対象だけを変えたコミットなら、「変更なし」で終わります。

スクリプトはリポジトリのルートに移動してから差分を集めるので、サブディレクトリで実行しても全体が対象になります。

## レビュアーの設定（1か所で管理）

モデル名と推論の深さは `.claude/skills/review4/reviewers.env` だけに書きます。CLAUDE.md・SKILL.md・このドキュメントはモデル名を持ちません。モデルが入れ替わったら、このファイルを直すだけです。

| ラベル | 設定キー | 渡し方 |
|--------|----------|--------|
| Claude-1 | `CLAUDE_MODEL_1` | `claude -p --model` |
| Claude-2 | `CLAUDE_MODEL_2` | `claude -p --model` |
| Claude の推論の深さ | `CLAUDE_EFFORT` | 環境変数 `CLAUDE_CODE_EFFORT_LEVEL` |
| Codex-1 | `CODEX_MODEL_1` | `codex exec -m` |
| Codex-2 | `CODEX_MODEL_2` | `codex exec -m` |
| Codex の推論の深さ | `CODEX_REASONING` | `codex exec -c model_reasoning_effort=...` |
| Codex の profile | `CODEX_PROFILE` | `codex exec --profile`（指定するとモデルと深さは profile 側に任せる） |
| CodeRabbit | — | `cr --plain` |

優先順位は「環境変数 > `reviewers.env` > スクリプト内の既定値」です。一時的に変えるときは環境変数を使います:

```bash
CLAUDE_MODEL_2=fable CLAUDE_EFFORT=high bash .claude/skills/review4/scripts/review4.sh all
```

Claude 側はエイリアス（`opus`・`sonnet`・`fable`）を既定にしてあるので、新しい版が出ると自動で追従します。特定の版に固定したいときは `claude-opus-4-7` のような ID を書きます。

### Codex のモデル名が通らなくなったとき

Codex のモデルは入れ替わりが速いので、3段階で試します。

1. 指定したモデルと推論の深さ（`CODEX_PROFILE` があれば profile）
2. 指定したモデルだけ
3. モデル指定なし（アカウントの既定モデル）

2 か 3 で実行された場合は、そのレビュアーの出力の末尾に注記が付きます。注記が出たら `reviewers.env` を見直してください。

## 動作フロー

1. `git status` と `git diff`（スコープによっては未追跡ファイルも）でコード変更を収集
2. `AGENTS.md` の「## Code Review Rules」を読み、レビュー用プロンプトを構築
3. 5レビュアー（Claude×2 / Codex×2 / CodeRabbit）をバックグラウンドで並列実行
4. 全レビュアーの完了を待機
5. 各レビュアーの出力をまとめて返却
6. （任意）Claude が Deepwiki MCP で外部 OSS の API 仕様を裏取り
7. Claude が5者のレビューを分析し、統合レビューを作成

## 統合レビューの形式

最終出力は以下のセクションで構成されます:

- **Critical** - スコアが信用できなくなる問題、または複数レビュアーが指摘した重大な問題
- **Warning** - 注意すべき点
- **Suggestion** - 改善提案
- **Good** - 良い点
- **レビュアー間の見解の相違** - 矛盾がある場合
- **確認できなかったこと** - 動かなかったレビュアー、差分だけでは判断できなかった観点

各指摘には `[Claude-1]` `[Claude-2]` `[Codex-1]` `[Codex-2]` `[CodeRabbit]` のタグが付き、Deepwiki で裏取りした内容には `[Deepwiki: <repo>]` のタグが付きます。どのモデルが動いたかは、結果の冒頭の Reviewers 行に出ます。

## ログ

各レビュアーの標準エラーは `logs/review4/<日時>/` に残ります（Git には入りません）。レビュアーが失敗した場合は、出力欄に失敗の理由とログの末尾15行が入ります。以前は標準エラーを捨てていたため、認証切れやモデル名の誤りに気づけませんでした。

## タイムアウトと上限

| 設定 | デフォルト | 環境変数 |
|------|-----------|----------|
| Claude のタイムアウト | 3600秒 | `CLAUDE_TIMEOUT` |
| Codex のタイムアウト（1回あたり） | 3600秒 | `CODEX_TIMEOUT` |
| Codex の最大試行回数 | 3回 | `CODEX_MAX_RETRIES` |
| 時間切れのあと強制終了するまでの猶予 | 10秒 | `REVIEW4_KILL_GRACE` |
| CodeRabbit のタイムアウト | 1800秒 | `CODERABBIT_TIMEOUT` |
| 差分の上限 | 600000 bytes | `REVIEW_MAX_BYTES` |
| 未追跡ファイル1つの上限 | 200000 bytes | `UNTRACKED_MAX_BYTES` |
| `branch` スコープの基準 | `main` | `REVIEW_BASE` |

- 差分が上限を超えると途中で切り（行の途中では切りません）、結果の冒頭にその旨を表示します。切られた範囲はレビューされないので、スコープを分けて再実行します。
- 時間切れになったレビュアーは、子プロセスごと止めます（終了の合図を無視する場合は猶予のあと強制終了）。時間切れのあとは、Codex でも試し直しません。
- 全体で数十分かかることがあります。Claude Code から呼ぶときはバックグラウンドで実行し、途中で切れた出力を結果として扱わないでください。
- `uv.lock` は差分から除外します。
- `cr` が未インストールならスキップします（4レビュアーで継続）。

## 前提条件

- `claude` CLI がインストール済みであること
- `codex` CLI がインストール済みであること
- （任意）`cr`（CodeRabbit CLI）がインストール済みかつ `cr auth login` 済みであること
- （任意）`deepwiki` MCP が使えること（このリポジトリの `.mcp.json` に登録済み）

スキルは自分のフォルダ（`${CLAUDE_SKILL_DIR}`）からスクリプトを起動するので、`~/.claude/skills/` に同じスキルが無くても動きます。逆に、`~/.claude/skills/review4` が残っていると同名スキルは personal 側が優先され、このリポジトリの版は使われません。`tools/setup_agent_skills.sh status` で確認できます。

## テスト

`tests/test_review4.py` が、偽の `claude`・`codex` コマンドを PATH に置いてスクリプトを動かします（本物のモデルは呼びません）。設定の読み込み（引用符つきの値を含む）、スコープの切り替え、サブディレクトリからの実行、未追跡ファイルの取り込み（日本語のファイル名を含む）、マージコミット、Codex のフォールバック、失敗時の報告、タイムアウトと強制終了を確かめています。

## ファイル構成

```
.claude/skills/review4/
├── SKILL.md                    # スキル定義（統合の手順）
├── reviewers.env               # モデルと推論の深さ（ここだけで管理）
└── scripts/
    └── review4.sh              # メインスクリプト
```
