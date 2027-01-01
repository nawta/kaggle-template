# Code Review Results (5-Reviewer Parallel Review)

**Scope**: branch (effective: branch)
**Reviewers**: Claude-1=opus, Claude-2=sonnet (effort=max) / Codex-1=gpt-6.3-astra, Codex-2=gpt-6.2-sol (reasoning=xhigh) / CodeRabbit
**Logs**:

---

## Review by Claude-1 (opus)

# レビュー結果: `feat/kaggle-intel-skills`（`d1c28fb..69ef5d9`）

Critical は 0 件、Warning は 5 件です。評価器・fold・指標・OOF・提出のコードは変わっておらず、既存のスコアを壊す変更はありません。スコアの信用に関わるのは Warning 1 です。

シェルを使えないセッションだったので、テストもスクリプトも実行していません。指摘はコードと文書の読みによるものです。

## Critical

なし。

## Warning

### 1. 公開モデルの汚染ルールが、CV を使う側に届いていない

**場所**: `.claude/skills/kaggle-research/SKILL.md:60`、`docs/agentic_kaggle.md:376`

**何が問題か**: 「検証 fold の行を見た公開モデルを使った実行の CV は、比較とアンサンブルに使わない」という決まりが、調査のスキルと説明文書にしかありません。

- 監査と合成の側に、公開モデルの観点がありません。該当するのは `.claude/agents/leak-auditor.md:20-29`、`AGENTS.md` の Code Review Rules の「リーク」、`.claude/skills/kaggle-ensemble/SKILL.md:16-20` です。
- 比較から外す方法が書かれていません。`run_experiment`（`utils/runner.py:126-145`）には理由を渡す引数が無く、実行は `comparable: true` になります。`save_results` には `not_comparable` があります（`utils/artifacts.py:345`）。
- `--status discard` では足りません。学習し直して CV が変わると外れます（`tools/collect_results.py:443-449`）。`/kaggle-ensemble` は discard も候補に残すとしていて（`SKILL.md:22`）、`tools/hill_climb.py` は `status` を見ません。
- 記録先とされた「備考」の列が、同じスキルの記入例（`SKILL.md:46-48`）にありません。

**なぜ重要か**: 楽観的な OOF が、エラーなしで台帳のベストになり、次の実験の基準になります。アンサンブルでも過大な重みが付きます。

**直し方**:
1. `AGENTS.md` の「リーク」と `/kaggle-ensemble` の候補の条件に、「公開モデルが検証 fold の行を学習していないか。確かめられない OOF を使っていないか」を足す。
2. `SKILL.md:60` に、`python -m tools.collect_results --mark <exp>/<run> --status discard --note "公開モデル X: 検証行を学習（または未確認）"` と、学習し直したら付け直すことを書く。記入例に「備考」の列を足す。
3. `leak-auditor.md` への追記は人に頼む。
4. 確実に外すなら、`run_experiment` に `not_comparable` を足して `save_results` に渡す。評価器の変更で、その実行は提出の事前検査でも止まるようになるため、人が決める。

### 2. 指標の向きによって、調査結果が逆になる

**場所**: `.claude/skills/kaggle-research/SKILL.md:30`、`:21`

**何が問題か**:
- 代用コマンドが `--sort-by scoreDescending` だけです。小さいほど良い指標では、いちばん悪いノートブックから並びます。
- `:21` は `GREATER_IS_BETTER` を見て `--lower-is-better` を決めます。立ち上げ前の `competition/metric.py:20-22` は雛形の `False` なので、大きいほど良いコンペでも付けてしまいます。

**なぜ重要か**: 下位のノートブックが使うモデルを「上位が使うモデル」として仮説にします。エラーは出ません。

**直し方**: 「小さいほど良い指標では `scoreAscending`」と書き足す。`competition.toml` の `slug` が空なら `metric.py` を根拠にせず、Evaluation ページで向きを確かめると書く。`scoreAscending` の仕様は手元の知識で、この場では確かめていません。

### 3. 途中で失敗した clone が、次の実行で成功に見える

**場所**: `tools/setup_agent_skills.sh:50-57`、`:111`

**何が問題か**: `git clone` は、取得できて checkout で失敗すると、作りかけのフォルダを残して非ゼロで終わります。
- その回でも、`SKILL.md` が書けていれば「使えます」と案内します。
- 案内どおりに再実行すると `.git` があるので `git pull` に進み、更新が無ければ終了コード 0 で「あり」と出ます。欠けたファイルは戻りません。

ログの 74 行目に、サンドボックスが `.env.example` の書き込みを断って clone が止まった実例があります。テストの偽 git は失敗時に何も残さないので、この経路を通りません。

**直し方**:

```bash
  elif [[ -e "$dest" || -L "$dest" ]]; then
    ...
  else
    echo "clone: ..."
    if ! { mkdir -p "$(dirname "$dest")" && run_git clone "$repo" "$dest"; }; then
      PROBLEM="git clone に失敗しました"
      rm -rf "$dest"  # この分岐に入った時点で無かったので、消えるのは今回の作りかけだけ
    fi
  fi
```

偽 git に「`.git` と `SKILL.md` を作ってから 128 で終わる」動作を足し、フォルダが残らないことと、2 回目に clone し直すことを確かめてください。

### 4. 文書が前提にする版の `kaggle-discussion-sync` が、まだ入らない

**場所**: `docs/agentic_kaggle.md:378`、`survey/discussion/README.md:23-25`、`.claude/skills/kaggle-research/SKILL.md:62`

**何が問題か**: 文書は、導入スクリプトが `--all` を持つ版を入れる前提です。作業ツリーのログ（差分より新しい版の 110・119 行目）には、非公開リポジトリの PR 1 が未マージで、古い版（`85beabd`）が入るとあります。「古い版なら更新する」に従っても、古い版のまま終了コード 0 になります。

**なぜ重要か**: 古い版に `author_role` が無ければ、ホストの発言かどうかを確かめる手順が実行できません。指標やルールの解釈を誤る原因になります。

**直し方**: 非公開リポジトリの PR 1 を先にマージする。または、マージまでは古い版が入ると 2 つの文書に書く。

### 5. 未決事項の行き先とされた `TODO.md` に、項目が無い

**場所**: `docs/agentic_kaggle.md:370`、`TODO.md:7`

**何が問題か**: 過去コンペの調査（中継で Kaggle のページを読む）と利用規約の第4節の関係を「利用者が決めます（`TODO.md`）」としていますが、`TODO.md` に該当する項目がありません。作業ツリーのログ 125 行目が「`TODO.md` に残した」とする `leak-auditor.md` の件も、見当たりません。

**なぜ重要か**: アカウントの危険に関わる判断が忘れられます。同じスキルが `:61` で `--source page` を規約違反として禁じ、`:37` では中継で読む手順（`SURVEY_BRIEF.md:20-25`）に進ませています。

**直し方**: `TODO.md` に、中継と第4節の関係、`--source page` に確認を出すか、`leak-auditor.md` への追記の 3 項目を足す。`SKILL.md:37` に「規約との関係は未決」と添える。

## Suggestion

- **終了コードの説明**（`SKILL.md:43`、`survey/models/README.md:18`、`survey/leak_scan/README.md:17`）: `SKILL.md` は 0 以外をまとめて「不完全な結果」としています。2 と 3 では今回のファイルが無く、フォルダの報告は前回のものだと書いてください。`kaggle-discussion-sync` の終了コードは、どこにも説明がありません。
- **動かない環境でも「使えます」と出る**（`tools/setup_agent_skills.sh:115`、`:121`）: 作業ツリーのログ 120 行目では、この端末の `python3` は 3.9.6 で `requests` もありません。`python3 -c 'import sys, requests, yaml; sys.exit(sys.version_info < (3, 11))'` を試し、失敗したら注意を出すと確実です。
- **`.gitignore:12-14` にテストが無い**: `tests/test_repo_config.py:330` のテストに、`survey/models/x/models_api.json` と `survey/leak_scan/x/hf_state.json` は無視、`survey/models/x/models_api.md` は追跡、の 3 件を足してください。
- **clone 元の上書きが、導入済みのスキルでは黙って無視される**（`tools/setup_agent_skills.sh:50-52`）: `git remote get-url origin` と比べ、違えば警告してください。
- **`/` を含むパスワードが隠れない**（`tools/setup_agent_skills.sh:38`）: `https://user:pa/ss@host/…` は正規表現に当たらず、git のエラーごと表示されます。`sed -E 's#://[^[:space:]]*:[^[:space:]]*@#://#g; s#://[^/[:space:]]*@#://#g'` なら隠れます。
- **文書の細部**: `docs/agentic_kaggle.md:366` の「無ければ公式 CLI で代用します」は、`SKILL.md:31`（Hugging Face の調査には代わりが無い）と食い違います。`:376` の太字は、閉じの `**` の直後に空白が無く、GitHub では記号のまま表示されます。

## Good

- 導入スクリプトは 1 つ失敗しても残りを試し、最後に理由と版を並べて非ゼロで終わります。
- テストは偽の git で実物のスクリプトを動かします。入ったもの、案内したもの、利用者のフォルダに触らないこと、認証情報が出ないことまで確かめています。
- 数の意味と限界（見た範囲の中の数、モデルのスコアではない、点数は仮の値）が書かれていて、結果の読みすぎを防げます。
- 見つけたモデルを使う判断を人に残し、取得した文をデータとして扱う決まりが一貫しています。

## 観点ごとの確認

| 観点 | 結果 |
|---|---|
| 評価器 | 問題なし。対象ファイルの変更は無い |
| 分割、指標の実装、OOF、学習と推論の一致、再現性 | 該当する変更なし |
| テストデータ | 問題なし。正解にあたるものは使わず報告する決まりがある |
| 提出と外部への書き込み | 新しい送信経路は無い。秘密情報の表示は Suggestion の 1 件 |
| リーク、スタッキングとアンサンブル | Warning 1 |
| 失敗の扱い | Warning 3、終了コードの Suggestion |
| ルール | `[rules]` を確かめる手順はある。規約の扱いは Warning 5 |
| テスト | 導入スクリプトは Warning 3 の経路を除いて十分。`.gitignore` は不足 |

## 確かめられなかったこと

- 外部スキル 4 つのコード（非公開で読めない）。終了コード、出力ファイル名、`Metric` の行、`author_role`、`requirements.txt` の有無は、文書とログの記述だけが根拠です。
- Warning 3 の再現。git の既知の動作とコードの読みからの判断です。
- Kaggle の利用規約の原文。

---

## Review by Claude-2 (sonnet)

# レビュー結果（`d1c28fb..69ef5d9`）

Critical はありません。実行コードの変更は導入スクリプトとテストで、読んだ限り不具合は見つかりませんでした（テストは走らせていません）。直したいのは文書の指示で、公開モデルの汚染の扱いが 2 点、外部スキルの版の前提が 1 点です。

## Critical

なし。

## Warning

### W1. 「fold ごとに学習し直す」が、fine-tune でもよいと読める
- **場所:** `.claude/skills/kaggle-research/SKILL.md:60`、`docs/agentic_kaggle.md:376`、`survey/models/README.md:24`、`survey/leak_scan/README.md:21`
- **問題:** 全学習行を見た公開チェックポイントを初期値にして、fold ごとに fine-tune しても、「学習し直した」と読めます。重みは検証行のラベルを学んだままです。埋め込みや蒸留の教師も、下流のモデルだけを fold で学習し直しても消えません。
- **影響:** 楽観的な OOF が、対処済みの CV として扱われます。
- **直し方:** 次の内容にします。
  - 汚染された重みは、初期値・特徴・教師のどれにも使わない。
  - 作り直すときは、コンペの学習データを見ていない事前学習モデルから始め、検証 fold の行を除いて fold ごとに学習する。
  - できなければ、その CV を比較とアンサンブルの重み探しに使わない。2 つの README には「アンサンブル」が抜けているので足す。

### W2. 汚染された実行が、そのままアンサンブルの候補になる
- **場所（diff の外）:** `.claude/skills/kaggle-ensemble/SKILL.md:16-22`、`tools/collect_results.py:470-477`、`.claude/agents/leak-auditor.md:18-29`
- **問題:** 新しい決まりは調査スキルと文書にしかなく、実験・アンサンブル・監査の手順にはありません。台帳はその実行を比較可能とするので、候補条件を通ります。
- **起こる例:** 汚染された実行が台帳のベストになり、hill climbing が大きい重みを付けます。nested CV は重みの選びすぎを抑えるだけで、メンバー自体のリークは見抜けません。
- **直し方:**
  - `docs/results.tsv` の `note` に汚染の印を付け、`status` を `discard` にする（`note` は再集計で残ります）。
  - アンサンブルの手順に、印のある実行は外すと書く。22 行目の「discard でも混ぜる」の対象外にします。
  - `leak-auditor` の観点に、学習済みの重み・埋め込み・教師の出どころを足す。

### W3. いま導入されるのは古い `kaggle-discussion-sync` で、文書と違う
- **場所:** `docs/agentic_kaggle.md:378`、`survey/discussion/README.md:22-25,63-64`、`tools/setup_agent_skills.sh:102,116`、調査スキルの 62 行目
- **根拠:** 作業ツリーの `logs/Log_2027-01-01.md:119` に、PR 1 がマージされるまで古い版（`85beabd`）が入るとあります（diff より後の追記です）。
- **問題:** `--all`、`--sort-by`、`[host]` の印、`author_role`、認証なしの動作は、ログでは今回の直しで入るものです。「`--all` が無ければ更新する」に従っても、古い版のままです。
- **影響:** 古い版は一覧をコンペ名の全文検索で作ります。別のコンペの投稿が混ざり、手順 1 の「ホストの発言を最優先」に使われるおそれがあります（混ざる点は推測です）。
- **直し方:** スキル側の PR 1 を先にマージします。順序を変えられないなら、いまは古い版が入ると文書に書きます。

## Suggestion

1. **`docs/agentic_kaggle.md:370`:** 規約と中継の判断は `TODO.md` にあると書いていますが、項目がありません。ログが `TODO.md` に残したという `leak-auditor` の件もありません。未決のまま忘れられるので、2 件を足してください。
2. **調査スキル `:43`:** 終了コードが 0 以外なら一律に「不完全な結果」としています。README では 3 は今回のファイルが無い状態なので、前回の報告を今回のものとして読むおそれがあります。「3 と引数エラーの 2 では、残っている報告を使わない」と足してください。
3. **調査スキル `:30`（未確認）:** 代わりの `--sort-by scoreDescending` に、指標の向きの注意がありません。単なる数値の降順なら、RMSE のような指標では悪い順に並びます。「先頭のスコアを見て向きを確かめる」と添えてください。
4. **`.gitignore:12-14`:** テストがありません。`test_gitignore_…`（`tests/test_repo_config.py:330`）に、JSON は除外され、報告の `.md` は残ることを足してください。
5. **`tools/setup_agent_skills.sh:113-121`:** Python の版と `requests` を確かめずに「使えます」と表示します。ログ 120 行目では、この端末の `python3` は 3.9.6 で `requests` が無く、新しい 2 つのスキルは動きません。確認して警告を出してください。

## Good

- 導入スクリプトは、1 つが失敗しても残りを試し、スキルごとの結果と版を出して終了コード 1 にします。アドレスの認証情報も表示しません。
- テストは偽の `git` でスクリプトを実際に動かし、失敗、手で置いたフォルダ、認証情報まで確かめています。
- 引数なしのヘルプに `set -euo pipefail` が混ざる既知の点（`TODO.md:24`）は、今回の行の追加で直っています。TODO の該当部分は消せます。
- 文書は、数が見たノートブックの中のものであることや、仕組みでは止めていないことを明記しています。

## 確認した観点

- **問題なし:** 評価器（diff は評価器と fold 表に触れていない）、提出と外部への書き込み（新しい送信経路は無く、diff に秘密情報は見当たらない）、テストデータ、外部モデルのルール確認。
- **該当なし:** 分割、指標、OOF、学習と推論の一致、スタッキング、再現性は、学習コードの変更がありません。リークは W1 と W2 の指示の問題だけです。

## 確認できなかったこと

- テストと lint の実行（シェルがありません）。
- 外部スキルの中身（`~/.claude/skills` の読み取りが許可されませんでした）。フラグ、終了コード、出力ファイル名、エスケープの説明は未確認です。
- Kaggle CLI の並び順（deepwiki は許可されず、Web の情報でも決まりませんでした）。

Sources:
- [kaggle-cli の kernels の文書](https://github.com/Kaggle/kaggle-cli/blob/main/docs/kernels.md?plain=1)
- [第三者ツールの PR（並び順の扱い）](https://github.com/TranBaDat2607/claude-code-kaggle-grandmaster/pull/35)

---

## Review by Codex-1 (gpt-6.3-astra)

# コードレビュー

対象は `d1c28fb..69ef5d9` の9コミット、14ファイルです。

**Critical 0件、Warning 4件、Suggestion 3件。** 学習・評価器への直接の変更はありません。特に注意したいのは、公開モデルによるリークが台帳のベスト判定に残ることと、代替調査経路での指標の向きです。

## Critical

該当なし。今回の差分から、既存のCVを直接壊す変更は確認されませんでした。

## Warning

### W1. リーク疑いの実験がベストCVに選ばれる

**該当箇所** — `.claude/skills/kaggle-research/SKILL.md:60`、`docs/agentic_kaggle.md:376`、`survey/models/README.md:24`、`survey/leak_scan/README.md:21`

公開モデルが検証行を学習済みの場合、CVを比較や重み探索に使わないよう指示しています。しかし、具体的な処置が仮説の備考への記載にとどまっています。

`tools/collect_results.py:464-486` は備考を参照しません。合成した台帳で `best_row()` を実行し、次の挙動を確認しました。

| 実験 | RMSE | 備考 | ベスト判定 |
|---|---:|---|---|
| baseline | 0.40 | なし | 選外 |
| external | 0.01 | 学習範囲不明・比較禁止 | **選出** |

`external` を `discard` にすると、baseline が選出されました。

さらに `.claude/skills/kaggle-ensemble/SKILL.md:22` は discard の再検討を認めているため、単純な discard だけでも不十分です。

**修正案**

- 学習範囲が確認できない重みは、通常のCV実験に使用しない。
- 既に実行した場合は、次のように台帳にも記録する。

```bash
python -m tools.collect_results \
  --mark expA01_external/001 \
  --status discard \
  --note "検証行の学習歴不明。CV比較・アンサンブル利用禁止"
```

- アンサンブル手順に、リークを理由に discard した実験は再検討対象から除外すると明記する。

凍結済み評価器を変更せずに改善できます。

### W2. CLI代替手順が最小化指標でも降順固定

**該当箇所** — `.claude/skills/kaggle-research/SKILL.md:21,30`

通常経路は `--lower-is-better` に対応していますが、代替経路は `scoreDescending` 固定です。

現在の `competition/metric.py:21-22` は RMSE、`GREATER_IS_BETTER = False` です。この設定では、成績の悪い側からノートブックを調査することになります。

また、公式CLIの `kernels list` の標準表示項目には公開スコアが含まれません。同等のスコア調査ができたと誤認するおそれがあります。[公式CLI仕様](https://github.com/Kaggle/kaggle-cli/blob/main/docs/kernels.md)・[実装の該当箇所](https://github.com/Kaggle/kaggle-cli/blob/main/src/kaggle/api/kaggle_api_extended.py#L6537-L6547)

**修正案**

| `GREATER_IS_BETTER` | `--sort-by` |
|---|---|
| `True` | `scoreDescending` |
| `False` | `scoreAscending` |

代替経路では、取得できなかった公開スコアや調査範囲を明記し、通常経路との同等性を保証しないようにしてください。

### W3. 認証情報の保護が画面表示に限定されている

**該当箇所** — `tools/setup_agent_skills.sh:36-44,56-57,134-141`、`tests/test_repo_config.py:832-842`

`hide_userinfo()` は通常のURLのユーザー情報を適切に隠しています。ただし、クエリ部分の認証情報は残ります。

ダミー値を使った `nstack --dry-run` で、次の表示を確認しました。

```text
clone: https://example.com/org/repo.git?token=dummy -> ...
```

また、認証情報付きURLをそのまま `git clone` に渡しており、Gitの設定に平文で残る可能性があります。テストも840行目でこの引き渡しを要求しています。[Git公式の認証情報に関する説明](https://git-scm.com/docs/git-config#Documentation/git-config.txt-transfercredentialsInUrl)

**修正案**

- SSHまたはGit Credential Helperの利用を推奨する。
- 認証情報を含むURLの取り扱いを明文化する。
- 表示時にはクエリとフラグメントも除去し、ダミー値による回帰テストを追加する。

### W4. clone失敗後に不完全なスキルを利用可能と案内しうる

**該当箇所** — `tools/setup_agent_skills.sh:57-60,109-121`、`tests/test_repo_config.py:694-705`

`clone_or_pull` が失敗しても、`SKILL.md` が存在すれば `usable` に追加されます。

Gitには、clone後のcheckoutに失敗してリポジトリが残る経路があります。[Gitの実装](https://github.com/git/git/blob/master/builtin/clone.c#L402-L412)

この場合、必要なスクリプトが欠けていても「再起動すると使えます」と表示される可能性があります。現在の偽Gitはディレクトリ作成前に失敗するため、このケースを検出できません。

**修正案**

新規cloneの失敗と既存スキルの更新失敗を区別してください。新規cloneに失敗したものは利用可能一覧から除外し、既存版を利用できる場合だけ、その旨を案内します。checkout途中の失敗を模擬するテストも追加してください。

## Suggestion

### S1. Git worktreeを非Gitフォルダと誤判定する

**該当箇所** — `tools/setup_agent_skills.sh:50,71`

`.git` を `-d` で判定しているため、`.git` がファイルになるworktreeでは更新もバージョン取得も行われません。今回の作業ツリーでも誤判定を確認しました。

**修正案** — `.git` の存在と `git rev-parse --show-toplevel` の結果を組み合わせ、対象ディレクトリ自身がリポジトリのルートであることを確認してください。

### S2. 文書間で代替経路の説明が矛盾している

**該当箇所** — `docs/agentic_kaggle.md:366`、`.claude/skills/kaggle-research/SKILL.md:29-31`

前者は4スキルとも公式CLIで代用すると読めますが、後者ではHugging Face調査を未実行として報告します。

**修正案** — スキルごとの代替手段と、代替できない項目を表にしてください。未実行の調査が「該当なし」と解釈されるのを防げます。

### S3. テスト用Gitの引数記録が空白を含むパスに対応していない

**該当箇所** — `tests/test_repo_config.py:695,741-742`

`echo "$*"` と `line.split()` の組み合わせで引数の境界が失われます。空白を含む一時ディレクトリでは、正常な実装でもテストが失敗します。

**修正案** — NUL区切りなどで引数を保存し、空白を含む `CLAUDE_SKILLS_DIR` のテストを追加してください。

## Good

| 該当箇所 | 評価 |
|---|---|
| `tools/setup_agent_skills.sh:105-125` | 一つの導入失敗で残りを中断せず、最終的に非ゼロ終了する設計は適切です。 |
| `tests/test_repo_config.py:784-829` | 個別失敗、全件失敗、更新失敗、手動配置済みフォルダを区別して検査しています。 |
| `survey/models/README.md:12-18` | 調査対象の入れ替わりや、モデルの添付と実際の使用の違いを明示しています。 |
| `survey/leak_scan/README.md:13-22` | 候補の順位付け、自己申告スコア、検証済みの成果を区別しています。 |
| `.claude/skills/kaggle-research/SKILL.md:55-62` | 外部テキストの扱い、人による利用判断、公開モデル由来のリークへの注意が明記されています。 |
| `.gitignore:11-14` | JSONを除外し、Markdownの報告を追跡できることを `git check-ignore` で確認しました。 |

## チェックリストの確認結果

| 観点 | 判定 |
|---|---|
| リーク | ⚠️ W1。公開モデルの学習歴に関する運用上の不足 |
| 指標 | ⚠️ W2。代替調査経路の並び順 |
| スタッキング・アンサンブル | ⚠️ W1。リーク疑いの実験の再利用 |
| 失敗の扱い | ⚠️ W4。部分的な導入失敗 |
| 秘密情報 | ⚠️ W3。URLの取り扱い |
| 分割・OOFの行数と順序・学習と推論の一致 | 変更なし。今回の差分による問題なし |
| 評価器・凍結・seed・成果物保存 | 変更なし。今回の差分による問題なし |
| テストデータの埋め込み | 該当する変更なし |
| 提出・アップロード・dry-run | 既存の提出経路への変更なし |
| 外部データ利用規則 | 人による確認手順あり。実際のコンペでの利用可否は未確認 |
| テスト | 追加あり。W4、S1、S3のケースに不足 |

## 実行した検証と制約

- `tests/test_repo_config.py` の読み取りだけで実行可能な **117件が通過、EXIT=0**。
- `bash -n`、`git diff --check` は通過。
- 書き込みを伴わない模擬実行で、全件導入失敗時の4件の試行継続、終了コード1、通常のURLユーザー情報のマスクを確認。
- 新規導入テスト15件は、一時ディレクトリ作成に必要な権限の承認要求が失敗したため未実行です。
- 別の非公開リポジトリにある取得スキル本体は差分に含まれず、ページネーション、スコア抽出、差分状態の更新、通信時の認証処理は検証できていません。

**結論** — 評価器への変更はなく、導入スクリプトの改善も概ね妥当です。マージ前には、特にW1の比較対象からの確実な除外とW2の指標方向の修正を推奨します。

---

## Review by Codex-2 (gpt-6.2-sol)

対象は提示された `d1c28fb..69ef5d9` の14ファイルです。最優先は、学習来歴が未確認の公開モデルを使った CV が、通常の実験と同じように台帳のベストやアンサンブル候補に入る経路です。

## Critical

- **学習来歴が未確認のモデルを、仮説の備考だけでは比較から外せません。** 調査手順は比較と重み探索から外すよう求めていますが、通常の全 fold 実行は `comparable: true` になり得ます。`make results` は仮説の備考を参照せずにベストを選び、`make ensemble` は `RUNS` に渡された OOF から重みを計算します。検証行を学習済みの重みが混ざると、nested CV も汚染されます。**修正案**は、来歴を確認できるまで標準 CV への投入を保留する手順を明記することです。実行済みなら理由付きで `discard` を記録し、アンサンブルの `RUNS` からも明示的に外します。再学習する場合は、検証行を見ていない初期重みから各 fold の学習側だけでやり直します。 [調査手順](.claude/skills/kaggle-research/SKILL.md:60) · [台帳の抽出条件](tools/collect_results.py:464) · [重み探索](tools/hill_climb.py:494)

## Warning

- **案内どおりに更新しても、Discussion の新機能が入りません。** 導入先の既定ブランチには `--all` と `--sort-by` がなく、修正は未マージの PR にあります。導入は成功しても、文書が前提とする全件取得やホストの役割確認を再現できません。**修正案**は、修正版を既定ブランチで提供してから案内を有効にし、導入後に必要なフラグを `--help` で確認することです。 [導入スクリプト](tools/setup_agent_skills.sh:24) · [更新手順](survey/discussion/README.md:25) · [既定ブランチの実装](https://github.com/nawta/Kaggle_Discussion_MCP/blob/85beabd/scripts/sync_kaggle_discussions.py#L52-L78) · [修正PR](https://github.com/nawta/Kaggle_Discussion_MCP/pull/1)
- **CLI の代替手順は、RMSE などで悪い方からノートブックを選びます。** `scoreDescending` が固定されているためです。また、`kernels list` の通常出力には公開スコアの数値がなく、モデル別の最高値や変化量は再現できません。**修正案**は、最小化指標では `scoreAscending` を指定し、この手順で得られる結果を「候補ノートブックと添付の確認」と明記することです。 [代替手順](.claude/skills/kaggle-research/SKILL.md:30) · [公式CLIの並び順](https://github.com/Kaggle/kaggle-cli/blob/main/docs/kernels.md) · [CLIの出力列](https://github.com/Kaggle/kaggle-cli/blob/main/src/kaggle/api/kaggle_api_extended.py#L6537-L6547)
- **認証付き URL の秘密が端末出力や Git 設定に残ります。** マスク処理は URL のユーザー情報だけを消すため、クエリの `access_token` が `nstack --dry-run` の出力に残ることをダミー値で再現しました。実際の clone では、渡した URL が `remote.origin.url` に保存されます。**修正案**は、認証を SSH または Git の credential helper に任せ、認証情報を含む URL を受け付けないか、保存する URL から除去することです。クエリ付き URL と clone 後の設定を回帰テストに加えてください。 [マスク処理](tools/setup_agent_skills.sh:38) · [dry-run の出力](tools/setup_agent_skills.sh:134) · [Git clone の仕様](https://git-scm.com/docs/git-clone#_description)
- **モデル一覧の終了コード `0` でも、全件取得は保証されません。** 導入される実装では、API が返す総数の97%以上を確認できれば、欠けがあっても成功扱いになり得ます。未取得のノートブックが上位にあれば、添付モデルと最高公開スコアの集計が変わります。**修正案**は、終了コードと取得件数の両方を確認し、総数に届かなかった回の差分には取得範囲の影響が残ると報告するよう、README と定点観測手順に明記することです。 [モデル一覧README](survey/models/README.md:12) · [取得件数の判定](.claude/skills/kaggle-research/SKILL.md:43) · [外部スキルの実装](https://github.com/nawta/Kaggle_Models_SKILL/blob/89ab447/scripts/modelsync/source_api.py#L84-L96)

## Suggestion

- **テストの偽 Git が、空白を含むインストール先を扱えません。** ログを `$*` で連結し、Python 側で `split()` しているため、空白入りの一時パスでは導入スクリプトが正しく動いてもテストが落ちます。**修正案**は、引数を NUL 区切りなどで記録し、空白入りのパスをテストに追加することです。 [偽 Git](tests/test_repo_config.py:694) · [ログの読み取り](tests/test_repo_config.py:741)

## Good

- 評価器と凍結記録、共有 fold、指標、OOF の生成・照合、学習と推論、seed、提出の dry-run と形式検査を確認しました。これらを担う実装に差分はなく、テストデータの埋め込みや提出処理の追加もありません。外部モデルの利用前にコンペの Rules を確認する手順も明記されています。 [外部モデルの利用条件](.claude/skills/kaggle-research/SKILL.md:58)
- `git diff --check`、Bash の構文検査、読み取り専用で実行できる設定テスト117件が通過しました。

**確認できなかったこと**　外部モデルの実際の学習来歴、コンペごとの利用可否、取得 API の実応答と添付が公開スコアを出した版に対応するかは、差分から判断できません。導入テストを含む一時ファイルが必要な20件と、`review4` の並列レビューは、読み取り専用環境で権限申請が失敗したため未実行です。

---

## Review by CodeRabbit

_CodeRabbit skipped: `cr` CLI not installed (`curl -fsSL https://cli.coderabbit.ai/install.sh | sh`)._

---

_Generated by review4 skill_
