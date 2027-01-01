# Code Review Results (5-Reviewer Parallel Review)

**Scope**: branch (effective: branch)
**Reviewers**: Claude-1=opus, Claude-2=sonnet (effort=max) / Codex-1=gpt-6.3-astra, Codex-2=gpt-6.2-sol (reasoning=xhigh) / CodeRabbit
**Logs**:

---

## Review by Claude-1 (opus)

# レビュー結果: `d1c28fb..124d637`

変更は文書、導入スクリプト、テスト1つです。評価器、fold、指標、OOF、提出のコードは変わっていません。CV を直接壊す変更は見つかりませんでした。ただし、新しい手順には CV を信用できなくする抜けが1つあります（W1）。

## Critical

なし。

## Warning

### W1. 公開モデルが検証 fold の行を学習済みかもしれない、という注意が無い
- **場所**: `.claude/skills/kaggle-research/SKILL.md:57`、`docs/agentic_kaggle.md:370`、`survey/leak_scan/README.md:18-19`、`survey/models/README.md:20`
- **問題**: 公開モデルを使ってよいかの判断材料が、Rules と「テストの正解を使わない」だけです。コンペ向けに調整された公開モデルは、こちらの検証 fold の行も学習していることが多いのに、それが書かれていません。
- **影響**: 予測、埋め込み、初期値、教師のどれに使っても、OOF が楽観的になります。
  - 仕組みでは止まりません。比較不可の理由は debug、一部 fold、評価器の変更、行の絞り込みだけです（`utils/artifacts.py:300-313`）。その run は「比較可能」のまま、台帳のベストとアンサンブルの重みに入ります。
  - `.claude/agents/leak-auditor.md:18-29` の観点にもありません。
  - 同じ失敗は、このリポジトリの定石に記録済みです（`survey/kaggle_kb/patterns/keep-validation-rows-out-of-every-upstream-step.json:11`）。公開モデルが学習データを全部見ていた例で、確かめ直すと改善幅が +0.022 から +0.011 に半減しています。
- **直し方**: `SKILL.md` の「守ること」と2つの README に、次の趣旨を足します。`leak-auditor.md` の観点にも1行足します。
  > 公開モデルが何で学習されたかを確かめる。検証 fold の行を見ている、または確かめられないときは、fold ごとに学習し直すか、その run の CV を比較とアンサンブルの重み探索に使わない。

  いまの `run_experiment` には、実験側から「比較不可」と申告する引数がありません。足す場合は評価器の変更になるので、人の判断が要ります。

### W2. スキル側の公開とマージが済む前にこの変更を入れると、導入が途中で止まり、文書も実物と食い違う
- **場所**: `tools/setup_agent_skills.sh:24-25, 74, 80-81, 85`、`survey/discussion/README.md:22-23, 62-64`
- **問題**: ログ（`logs/Log_2027-01-01.md:48`）の時点で、3つのスキルはどれも push されていません。その後に push した記録もありません。
- **影響**:
  - 新しい2つのリポジトリが無ければ、`kaggle-skills` は3つ目の clone で止まります。
  - Discussion の改良が未マージなら、README が説明する `--sort-by`、`--all`、`comments_missing` は、導入される版にありません。
  - ログの27行目と56行目によれば、旧版は中身の無いコメントや、本文が空のファイルを書きます。README は「空のコメントとしては書かない」と言うので、欠けた Discussion を完全なものとして読んでしまいます。
- **直し方**: スキル側の push とマージを先に済ませます。次に、空の `CLAUDE_SKILLS_DIR` を指定して `tools/setup_agent_skills.sh kaggle-skills` が最後まで通ることを確かめ、それからこの変更を入れます。この順番を `TODO.md:7` と PR の本文に書きます。

### W3. 「Kaggle からの取得は公式の口を使う」という説明が、既存の手順書と食い違う
- **場所**: `docs/agentic_kaggle.md:368`
- **問題**: 規約がページのスクレイピングを禁じていると書き、取得は公式の口だけを使うと説明しています。一方、過去コンペの調査手順は、今も `r.jina.ai` の中継で Kaggle のページを読みます（`docs/kaggle_kb.md:62`、`survey/kaggle_kb/SURVEY_BRIEF.md:20`、`VERIFY_BRIEF.md:11`、`PATTERN_BRIEF.md:51`）。`kaggle-research/SKILL.md:35` は、その形式に従うよう指示しています。
- **影響**: 設計文書が実態と違い、規約に反するおそれのある手順が指示され続けます。ログの23行目はこの点に気づいていますが、`TODO.md` に未決として残っていません。
- **直し方**: 説明の対象を、公式の口を使うと確かめたスキルに絞ります。kaggle_kb は中継のままで、規約との関係は未決だと続けて書き、`TODO.md` に判断待ちの項目を足します。手順を変えるかどうかは人が決めます。

## Suggestion

### S1. `/kaggle-research` の呼び出し例に、必要な指定が足りない
- **指標の向き（`SKILL.md:21`）**: `--lower-is-better` の説明がありません。`survey/models/README.md:15` は、小さいほど良い指標では必要だと書いています。既定の RMSE も該当します（`competition/metric.py:21-22`）。付け忘れると、「公開スコアの上位40件」に悪い側の40件が入るおそれがあります。`GREATER_IS_BETTER = False` なら付ける、と書いてください。
- **題名と開始日（`SKILL.md:22`）**: README の例にある `--title` がありません。`<開始日>` をどこから取るかも不明です（`competition.toml` に開始日の欄はありません）。
- **代用手段（`SKILL.md:29`）**: 新しい2つの代用が書かれていません。
  - モデル一覧は、`kaggle kernels list --competition <slug> --sort-by scoreDescending` と `kaggle kernels pull -m` で代用できます。
  - リーク調査は「未実施」と報告させます。
  - サイトの Models タブは読まない、とも書いてください。
- 表から2つの README へのリンクも足してください。終了コードや数字の注意は README にしかありません。

### S2. `[host]` の印を、見た目だけで信用させない
- **場所**: `survey/discussion/README.md:23`
- **問題**: ログの98行目によれば、保存した Markdown には、投稿者がホストの発言に見える行を作れます。`SKILL.md:33` はホストの発言を「他のどの情報よりも優先する」ので、偽の発言から指標やルールを誤解するおそれがあります。
- **直し方**: 役割は抽出結果（`discussion_index.jsonl`）で確かめ、`competition.toml` に反映する前に元スレッドの URL を人に示す、と書きます。

### S3. 導入スクリプトの部分失敗と、テストの弱さ
- **場所**: `tools/setup_agent_skills.sh:77-88`、`tests/test_repo_config.py:683-691`
- **問題**: 1つの pull か clone が失敗すると、残りの導入も最後の案内も行われません。また、テストはスクリプトの文字列しか見ないので、80行目と81行目のリポジトリ変数を取り違えても通ります。
- **直し方**: 4つを順に試し、失敗した名前を最後にまとめて、非ゼロで終わらせます。テストは `git` の代役を PATH に置いて実際に走らせ、リポジトリと置き場所の組、途中で失敗したときの動きを確かめます。

### S4. 新しい2つの保存先が、一覧や設定から漏れている
- `tests/test_repo_config.py:30-51` の `DOCS` に2つの README が無く、スキル名やパスの検査を受けません。読んで照合した限り、足しても今の文面は通ります。
- `AGENTS.md:109` と `KAGGLE_DIRECTION.md:82-94` に `survey/models/` と `survey/leak_scan/` の説明がありません。Codex は `CLAUDE.md` を読みません。
- `.gitignore:11` は Discussion の JSON だけを除外しています。新しい JSON は「随時コミットする」の規則で入り、第三者のユーザー名やカードの文を含みえます。コミットするかどうかを決めて書いてください。除外すると、作業ツリーごとに前回との比較が途切れます。

### S5. 新しい規則が文書だけで、仕組みの有無が書かれていない
- **場所**: `.claude/skills/kaggle-research/SKILL.md:57`、`docs/agentic_kaggle.md:368`
- **問題**: `AGENTS.md:71` は、規則を足すときに仕組みを検討して表に1行足すよう求めています。重みのダウンロードは、確認なしで通す設計です（`tests/test_repo_config.py:181-200` の `hf download`）。`--source page` にも確認は入りません。
- **直し方**: 「コードでは守っていない」と明記します。`--source page` は `.claude/settings.json` の `ask` に足せます。

## Good

- 外部スキルの一覧を、導入スクリプト、`status`、文書の表とテストで結び付けています。
- README が数字の限界を書いています（数は見た範囲だけ、スコアはノートブックのもの、申告スコアは未検証、終了コードが 0 以外なら不完全）。
- 取得した文はデータとして扱い、使うかどうかは人が決める、と一貫しています。
- 直さないと決めた点や、2回目の直しが4体のレビューを通らないことを、ログに残しています。

## 観点ごとの確認

| 観点 | 結果 |
|---|---|
| 評価器 | 対象ファイルの変更なし |
| 分割、指標、OOF、学習と推論の一致、スタッキング、再現性 | 該当するコードの変更なし |
| リーク | コードの変更なし。手順の抜けは W1 |
| テストデータ | 埋め込みなし |
| 失敗の扱い | S3 のほかに問題なし |
| 提出と外部への書き込み | 送信経路は増えていない。差分に秘密情報なし |
| ルール | W3。`[rules]` は雛形のまま空欄 |
| テスト | 追加テストの正規表現は、今のスクリプトと表に一致する（読んで照合） |

**確認できなかったこと**
- **スキル本体**: 差分に無く、`~/.claude/skills` の読み取りも許可されませんでした。オプション名、終了コード、出力ファイル名、Python の版の記述は未確認です。
- **リポジトリの状態**: 新しい2つのリポジトリがあるか、Discussion の PR がマージ済みかは分かりません。
- **テストの実行**: このセッションではシェルを使えず、`make check` は走らせていません。ログにも、このブランチで `make check` を通した記録はありません。

---

## Review by Claude-2 (sonnet)

# レビュー結果（d1c28fb..124d637）

**Critical はありません。** 差分は文書、導入スクリプト、テスト 1 件だけで、CV を直接壊す変更は見つかりませんでした。マージの前に直すか確かめるべきものが 3 件あります。テストは実行していません（このセッションにはシェルがありません）。

## Critical

なし。

## Warning

### W1. モデル一覧の呼び出しに、指標の向きの指定が無い
- **場所**: `.claude/skills/kaggle-research/SKILL.md:21`
- **問題**: `/kaggle-model-sync --competition <slug>` に `--lower-is-better` がありません。`survey/models/README.md:15` は、小さいほど良い指標では付けるよう書いています。テンプレートの既定の指標は、小さいほど良い rmse です（`competition/metric.py:22`）。
- **影響**: エージェントは手順書のこの行に従います。付けずに流すと「公開スコアの上位」と「最高の公開スコア」が逆になり、成績の悪いモデルを有望な候補にしかねません。落ちないので気づきにくいです。スクリプトが向きを自動判定するかは未確認です。
- **直し方**: この行に「`GREATER_IS_BETTER = False` なら `--lower-is-better` を付け、報告の `Metric` の行で向きを確かめる」を足します。

### W2. 「公式の口を使う」という記述が、リポジトリの手順と食い違う
- **場所**: `docs/agentic_kaggle.md:368`
- **問題**: Kaggle からの取得全般が公式の口だと書いています。しかし次の文書は、Kaggle のページを中継の `r.jina.ai` で読むよう指示しています。
  - `survey/kaggle_kb/SURVEY_BRIEF.md:20,25`
  - `survey/kaggle_kb/VERIFY_BRIEF.md:11`
  - `survey/kaggle_kb/PATTERN_BRIEF.md:51`
  - `docs/kaggle_kb.md:62`
- `/kaggle-research` の手順 3 も `SURVEY_BRIEF.md` に案内します。開発ログは、この食い違いを把握したうえで手を入れていないと書いています。
- **影響**: この一文を読むと、利用規約の第4節に触れる経路は `--source page` だけだと判断してしまいます。
- **直し方**: 対象を限って書きます。例:「Discussion 同期とモデル一覧（`--source page` を除く）は公式の口を使う。`survey/kaggle_kb` の調査は中継でページを読んでいて、第4節との関係は未決」。中継を続けるかは利用者の判断です。

### W3. 前提の外部リポジトリが、記録上はまだ反映されていない
- **場所**: `tools/setup_agent_skills.sh:78-81`、`survey/discussion/README.md:22-23,62-64`
- **問題**: 開発ログには「ローカルにコミットした（push はしていない）」とあり、末尾は 2 回目の直しの途中です。新しい 2 リポジトリの push と、Discussion 側の PR のマージは記録がありません。
- **影響**（未反映のままマージした場合）:
  - 新しいリポジトリが無いと、`set -euo pipefail` のため 3 つ目の clone で止まり、4 つ目は試されません。
  - Discussion は古い版が入り、`--all` や `[host]` が使えません。印が無いのを「ホストの発言は無い」と読むと、指標やルールの訂正を見落とします。
- **直し方**: 3 つを反映してからマージし、`CLAUDE_SKILLS_DIR="$(mktemp -d)" tools/setup_agent_skills.sh kaggle-skills` で確かめます。あわせて、1 つの失敗で残りが止まらないようにします。

```bash
local failed=""
clone_or_pull "$MODEL_REPO" "$SKILLS_DIR/kaggle-model-sync" || failed="$failed kaggle-model-sync"
# ほかの 3 行も同じ形にする
[[ -z "$failed" ]] || { echo "失敗:$failed" >&2; return 1; }
```

## Suggestion

### S1. `--since` の値の出どころが無く、`--title` が文書で食い違う
- **場所**: `SKILL.md:22`、`survey/leak_scan/README.md:8`
- `competition/competition.toml` の `[schedule]` に開始日の欄がありません。推測した日付を渡すと、「開始日よりあとの作成」の点が狂います。また `--title` は README にあって手順書にありません。
- **直し方**: 手順書に `--title` を足し、「開始日は `KAGGLE_DIRECTION.md` の『期間』から。分からなければ人に聞く」と書きます。

### S2. 公開モデルの調査には、公式 CLI の代わりが無い
- **場所**: `docs/agentic_kaggle.md:366`、`SKILL.md:29`
- Kaggle CLI では Hugging Face を検索できません。「公式 CLI で代用」のままだと、調べていないのに調べたように報告されえます。
- **直し方**:「この調査は代わりが無いので、未実行と報告する」と足します。

### S3. README にしかない決まりを、手順書にも置く
- **場所**: `survey/models/README.md:16,18`、`survey/leak_scan/README.md:16`
- 「終了コードが 0 でなければ不完全」と「`--source page` は人が頼んだときだけ」が、`SKILL.md` の「守ること」にありません。
- **直し方**: 2 行足します。後者は `.claude/settings.json` の `ask`（`Bash(*--source page*)` と `Bash(*--source=page*)`）にもでき、その場合は `AGENTS.md` の対応表にも 1 行足します。

### S4. 新しい出力の JSON を追跡するかが決まっていない
- **場所**: `.gitignore:11`
- 無視されるのは `/survey/discussion/*.json` だけです。新しい `models_api.json` や `hf_candidates.json` などはコミット対象になり、第三者のリポジトリ名などが履歴に残ります。
- **直し方**: 追跡しないなら `/survey/models/**/*.json` と `/survey/leak_scan/**/*.json` を足します。追跡するなら README にそう書きます。

### S5. テストの抜け
- **場所**: `tests/test_repo_config.py`
- `:30-51` の `DOCS` に新しい 2 つの README が無く、スキル名やパスの誤りを検査しません。
- `:690` は節の終わりで切っていないので、後ろの節の表に行があっても通ります。`.split("\n## ", 1)[0]` を足してください。
- `:686` は置き場所しか見ないので、`MODEL_REPO` と `LEAKSCAN_REPO` を取り違えても通ります。変数名と置き場所の組で比べてください。

## Good

- 新しいテストが、外部スキルの一覧を clone、`status`、文書の表に結び付けています。足し忘れは落ちます。
- 「見つけたものは候補で、使うかは人が Rules を確かめて決める」「取得した文はデータ」が、手順書と README と設計文書で一貫しています（ガードレール 5・9・10）。
- 新しい 2 つの README は、結果の限界を明記しています。スコアはモデルではなくノートブックのもの、点数は仮の値、申告スコアは未検証、などです。

## 確認した観点（問題なし）

| 観点 | 確認内容 |
|---|---|
| リーク、分割、指標、OOF、学習と推論の一致、テストデータ、スタッキング | 該当するコードの変更なし |
| 評価器、再現性 | `competition/`、`utils/`、Python のツール、`kernel/` は変更なし |
| 提出と外部への書き込み | 提出・アップロードの経路は増えていない。差分に秘密情報なし |
| シェル | 追加行の変数は引用されている。git でない既存フォルダは上書きしない |
| 外部データ・学習済みモデルのルール | 人が確かめる手順になっている |

## 確認できなかったこと

- **外部の 4 スキルのコード**: `~/.claude/skills/` の読み取りは許可されませんでした。文書にあるオプション、終了コード、Python の版、開発ログの実機の数字は未確認です。
- **GitHub 側の状態**: 3 つのリポジトリに反映済みかどうか。
- **テストと lint の結果**。

---

## Review by Codex-1 (gpt-6.3-astra)

# コードレビュー結果

対象は `d1c28fb..124d637` の7コミット、12ファイルです。外部スキルについても、GitHub の既定ブランチと未マージの PR を照合しました。

**Critical 0件、Warning 4件、Suggestion 3件です。** CV・OOF・評価器への直接的な影響はありません。主な問題は、導入されるスキルと説明の不一致、調査結果の解釈、認証情報の扱いです。

## Critical

該当なし。検証スコアを直接壊す変更は確認されませんでした。

## Warning

### W1. Discussion スキルの既定版が新しい説明に対応していない

**該当箇所**
- `tools/setup_agent_skills.sh:74,78,85`
- `survey/discussion/README.md:22-23,61-64`

GitHub で確認したところ、Discussion スキルの `main` は `85beabd` のままで、改良版の [PR #1](https://github.com/nawta/Kaggle_Discussion_MCP/pull/1) は未マージです。

| 項目 | 今回の説明 | 現在導入される版 |
|---|---|---|
| 認証 | なくても動作 | `kaggle.json` 必須 |
| `--all`、`--sort-by` | 利用可能 | 未対応 |
| トピック取得 | コンペ専用一覧 | 全文検索 |
| 既定の保存先 | 作業リポジトリ配下 | スキルのインストール先配下 |

根拠は [引数と保存先の実装](https://github.com/nawta/Kaggle_Discussion_MCP/blob/85beabd4be5b31beee0deabc902d9387a6c5e43b/scripts/sync_kaggle_discussions.py#L27-L82) と [認証の実装](https://github.com/nawta/Kaggle_Discussion_MCP/blob/85beabd4be5b31beee0deabc902d9387a6c5e43b/scripts/kaggle_api_client.py#L26-L34) です。

**影響**　調査対象の取り違えや、古い調査結果の参照につながります。セットアップ直後から説明どおりの再現ができません。

**修正案**　外部 PR のマージを本変更の依存条件にし、既存利用者にも更新を案内してください。導入後に必要な引数の対応状況を検査すると、再発も防げます。

### W2. 添付データセットをモデルの重みと誤認する説明になっている

**該当箇所**
- `.claude/skills/kaggle-research/SKILL.md:21`
- `docs/agentic_kaggle.md:361`
- `survey/models/README.md:3,12-14`

外部スキルの[実装](https://github.com/nawta/Kaggle_Models_SKILL/blob/4a538d6708405432e5534e30a73fefd0274e83f8/scripts/modelsync/report.py#L395-L402)は、添付された**全データセット**を列挙しています。重みを含むかどうかは判別していません。

さらに、[同じ実装の説明](https://github.com/nawta/Kaggle_Models_SKILL/blob/4a538d6708405432e5534e30a73fefd0274e83f8/scripts/modelsync/report.py#L363-L370)では、公開スコアを記録したノートブックの版と、添付モデルを取得した版が異なる可能性も明記されています。

**影響**　通常の特徴量データや補助データを学習済みモデルと誤認し、公開スコアの根拠として不適切な仮説を立てるおそれがあります。

**修正案**　3か所の説明を次のように統一してください。

> 公開ノートブックに添付されたモデルと全データセットを集計する。重みの有無、実際の利用、最高スコアを記録した版との一致は個別に確認する。

### W3. リポジトリ URL に含まれる認証情報が標準出力に残る

**該当箇所**
- `tools/setup_agent_skills.sh:24-25,41,80-81`

新しい2つの環境変数でリポジトリ URL を上書きできますが、既存の `clone_or_pull` は URL 全体を表示します。

```bash
echo "clone: $repo -> $dest"
```

ダミーの認証情報を含む URL と Git の代替コマンドを使い、標準出力に認証情報がそのまま残ることを確認しました。

**影響**　非公開リポジトリの導入時に、トークンが端末ログやエージェントの実行履歴に残り得ます。既定の SSH URL では発生しません。

**修正案**　表示を導入先だけに限定してください。

```bash
echo "clone: $dest"
git clone -- "$repo" "$dest"
```

認証には SSH または Git の credential helper を利用するよう案内するのが適切です。

### W4. 規約上の禁止事項と実行条件が矛盾している

**該当箇所**
- `docs/agentic_kaggle.md:368`
- `survey/models/README.md:18`

両文書ともスクレイピングを禁止事項として説明しながら、人が明示的に依頼すれば `--source page` を使う手順になっています。

**影響**　利用者の承認だけで規約上の問題が解消されると誤解されるおそれがあります。コンペ参加資格や調査手順の継続性にも関わります。

**修正案**　公式 MCP・CLI を標準経路とし、ページ取得については、規約上の許可を確認できる場合に限定すると明記してください。

## Suggestion

### S1. 追加テストが実際の導入失敗を検出できない

**該当箇所**　`tests/test_repo_config.py:683-691`

正規表現でスクリプトの文字列を照合しているため、次の変更をメモリ上で加えてもテストが通りました。

- `$MODEL_REPO` を `$LEAKSCAN_REPO` に置き換える。
- モデル一覧の `clone_or_pull` 呼び出しをコメントアウトする。

**影響**　違うスキルが導入された場合や、導入処理が実行されない場合でも CI が成功します。

**修正案**　`tmp_path` と Git の代替コマンドを使った実行テストを追加し、以下を検査してください。

- 4つのリポジトリと導入先の対応
- `status` の導入前後の表示
- clone 失敗時の終了コード
- 認証情報が出力されないこと

### S2. 外部スキルのバージョンを記録していない

**該当箇所**　`tools/setup_agent_skills.sh:33-44,77-87`

`git clone` と `git pull --ff-only` で取得する版は実行時期に依存します。今回の開発ログにも、スコア抽出規則や比較条件の変更が複数記録されています。

**影響**　同じコンペを同じ引数で調査しても、スキルの変更によって結果が異なる可能性があります。

**修正案**　導入後に各スキルのコミット SHA を表示し、調査記録にも保存してください。必要に応じて検証済みの版を指定できるようにすると、再現性が向上します。

### S3. 新しい README が既存の文書整合性テストの対象外

**該当箇所**　`tests/test_repo_config.py:30-51,674-691`

`DOCS` に新しい2ファイルが含まれていません。

```python
"survey/models/README.md",
"survey/leak_scan/README.md",
```

**影響**　今後スキル名や参照先を変更した際に、この2文書だけ古い手順が残っても検出できません。

**修正案**　上記2ファイルを `DOCS` に追加してください。

## Good

- **`survey/models/README.md:12-16`** — 調査したノートブックの範囲、公開スコアの意味、`--lower-is-better`、不完全な実行の扱いを明記しています。
- **`survey/leak_scan/README.md:13-20`** — 候補の順位付けと自己申告スコアの不確実性を明示しています。
- **`.claude/skills/kaggle-research/SKILL.md:53-57`** — 外部テキストをデータとして扱い、モデルの利用には人間の判断を求める方針は適切です。
- **`tools/setup_agent_skills.sh:18,78-81`** — 引数の引用とエラー伝播は適切です。Git の失敗を模擬したところ、終了コードが伝播し、成功案内も表示されませんでした。

## チェック結果

| レビュー観点 | 判定 |
|---|---|
| リーク・fold・時系列分割 | 関連実装の変更なし |
| 指標・early stopping・OOF | 関連実装の変更なし |
| 学習と推論の一致 | 関連実装の変更なし |
| スタッキング・アンサンブル | 関連実装の変更なし |
| 評価器・凍結対象 | 変更なし |
| テストデータの埋め込み | 今回の差分に該当なし |
| 提出・アップロード | 既存の dry-run 経路に変更なし |
| 再現性・失敗の扱い | W1、S1、S2 |
| 外部データ・モデルの扱い | W2、W4 |
| シェル・秘密情報 | W3 |

### 実施した検証

- `tests/test_repo_config.py` — **116件成功、5件対象外、`EXIT=0`**
- `ruff check` / `ruff format --check` — 成功
- `bash -n tools/setup_agent_skills.sh` — 成功
- `git diff --check` — 成功

読み取り専用環境のため、一時ディレクトリを必要とする5件は実行していません。外部スキルは GitHub 上のソースを照合し、実際の API 取得や全テストの再実行はしていません。また、`competition/competition.toml:37-39` の外部データ・学習済みモデルの規則は空欄で、個別コンペでの利用可否は未確認です。

**総合判定は修正推奨です。** 特に W1 は現在の既定ブランチで確認できる不整合なので、外部 PR の反映と導入後の動作確認を優先してください。

---

## Review by Codex-2 (gpt-6.2-sol)

## Critical

なし。`d1c28fb..124d637` に、CV スコアを直接壊す変更は見つかりませんでした。

## Warning

- **小さいほど良い指標で、公開スコアの順位を逆に読めます。** `/kaggle-research` の実行例は `--lower-is-better` を付けず、定点観測ではスコアの上昇を調査のきっかけにしています。RMSE では上昇は悪化です。毎回、公式指標の向きを確認して必要なフラグを渡し、「スコアが急に改善したとき」を条件にしてください。 [.claude/skills/kaggle-research/SKILL.md:21](.claude/skills/kaggle-research/SKILL.md:21) · [定点観測の手順:41](.claude/skills/kaggle-research/SKILL.md:41) · [survey/models/README.md:15](survey/models/README.md:15)
- **調査対象の入れ替わりが、モデルの新着やスコア変動に見えます。** 詳細を読むのは公開スコア上位40件と投票上位20件です。同じノートブックのスコアが変わらなくても、対象から外れればモデルごとの集計値は変わり得ます。また、初回ログには API の報告総数4,389件に対して取得4,358件とあり、差の理由は未確認です。「全部並べる」という説明を改め、報告に取得数・詳細確認数・対象ノートブックを残し、対象の入れ替わりと同一ノートブックのスコア変動を区別してください。 [survey/models/README.md:12](survey/models/README.md:12) · [logs/Log_2027-01-01.md:53](logs/Log_2027-01-01.md:53)
- **導入できていないスキルがあっても成功を表示します。** 導入先に `SKILL.md` のない普通のディレクトリがあると、処理をスキップして終了コード `0` を返し、4つとも使えると表示します。一方、モデル用リポジトリの clone が失敗すると、後続のリーク調査用スキルまで未試行になります。両方を Git のスタブで再現しました。各スキルを個別に試行し、最後に `SKILL.md` の有無と失敗を報告してください。現行の正規表現テストに加え、この2経路を実行するテストが必要です。 [tools/setup_agent_skills.sh:33](tools/setup_agent_skills.sh:33) · [導入処理:77](tools/setup_agent_skills.sh:77) · [tests/test_repo_config.py:683](tests/test_repo_config.py:683)
- **リポジトリ URL に含まれる認証情報が標準出力に出ます。** 新しい上書き変数に認証情報付きの HTTPS URL を指定すると、clone の前に URL 全体がログに残ります。ダミー値で再現しました。ログにはスキル名と導入先を出し、HTTPS 認証には Git の資格情報ヘルパーを案内してください。 [tools/setup_agent_skills.sh:24](tools/setup_agent_skills.sh:24) · [clone ログ:41](tools/setup_agent_skills.sh:41)
- **`--source page` の実行条件が、文書で引用する規約と整合していません。** Kaggle の規約第4節はスクレイピングを禁止しています。利用者の明示依頼だけで実行できる手順にすると、定点観測を続けるためのアクセスを失うおそれがあります。通常の手順は公式 MCP に限定し、ページ経由を案内する場合は Kaggle 側が許可した範囲を条件にしてください。 [survey/models/README.md:18](survey/models/README.md:18) · [docs/agentic_kaggle.md:368](docs/agentic_kaggle.md:368) · [Kaggle 利用規約](https://www.kaggle.com/terms/en/20250622)

## Suggestion

- **動作確認済みの外部スキルの版を記録してください。** 現状の clone と `pull --ff-only` では、同じテンプレートのコミットから導入しても、時期によって集計や差分判定の実装が変わります。検証済みのタグかコミット SHA を導入手順に記載し、実行した版を調査レポートにも残すと再現できます。 [tools/setup_agent_skills.sh:33](tools/setup_agent_skills.sh:33)

## Good

- 差分を確認した範囲で、前処理のリーク、共有 fold、指標・early stopping、OOF の行と順序、学習と推論の一致、テスト値の埋め込み、アンサンブル、評価器の凍結、seed・成果物の記録、提出・アップロードに関わる変更はありません。調査手順には、外部モデルの使用前に Rules を確認することと、取得した文章をデータとして扱うことが明記されています。 [.claude/skills/kaggle-research/SKILL.md:53](.claude/skills/kaggle-research/SKILL.md:53)
- `test_repo_config.py` は116件通過しました。一時ディレクトリが必要な5件は読み取り専用環境のため対象外としました。シェル構文、`status` の表示、`git diff --check` も確認しました。

### 差分だけでは確認できなかったこと

外部スキルの配布状況と実際に導入される版、API のページ送りや不完全取得時の状態更新、認証情報の送信先、申告スコアの抽出精度、個別コンペでの外部モデル利用可否は未確認です。

---

## Review by CodeRabbit

_CodeRabbit skipped: `cr` CLI not installed (`curl -fsSL https://cli.coderabbit.ai/install.sh | sh`)._

---

_Generated by review4 skill_
