# Code Review Results (5-Reviewer Parallel Review)

**Scope**: last-commit (effective: last-commit)
**Reviewers**: Claude-1=opus, Claude-2=sonnet (effort=max) / Codex-1=gpt-6.3-astra, Codex-2=gpt-6.2-sol (reasoning=xhigh) / CodeRabbit
**Logs**:

---

## Review by Claude-1 (opus)

# レビュー: `a9551cd` feat(skills): add kaggle-env

学習・検証・推論・提出のコードは変わっておらず、スコアの信頼性に関わる問題はありません。直したほうがよいのは、Python が足りない端末での案内 2 件と、文書の更新漏れ 1 件です。

このレビューでは Bash を使えないため、テストは実行していません。指摘はすべてコードを読んで確かめたものです。

## Critical

なし

## Warning

### 1. `python3` が起動しない端末で、役に立たない `kaggle-env` へ案内する

- **場所**: `tools/setup_agent_skills.sh:181`、`:187`、`:190`、`:267`
- **問題**:
  - `python3` が無いか起動しないと、`status` の確認が失敗し、「kaggle-env で仮想環境を作れます」と表示されます。
  - `kaggle-env` も同じ `python3` で起動部を呼ぶので、`--python` に動く Python を渡しても失敗します。スキルのコマンド自体も `python3 <スクリプト>` なので、環境を作れたとしても動きません。
  - 導入済みのスキルがすべて起動部を持つ場合は `check_python` が呼ばれません。変更前に出ていた「python3 (does not start)」という理由も消えます。
- **影響**: スコアには影響しません。調査スキルが動かない本当の理由が利用者に伝わりません。
- **直し方**: 両方の関数で、先に `python3` が起動するかを確かめます。

  ```bash
  python3_starts() { python3 -c '' >/dev/null 2>&1; }

  # check_python_for_skills の先頭（「python3 (does not start)」の注意が出る）
  if ! python3_starts; then check_python; return; fi

  # cmd_kaggle_env の、起動部を呼ぶループの前
  if ! python3_starts; then
    echo "kaggle-env: python3 が起動しません。スキルのコマンドも python3 を使うので、先に python3 を入れてください" >&2
    return 1
  fi
  ```

  テストには「起動しない `python3`」と「4 つとも起動部あり」の組み合わせを足します。今のテスト（`tests/test_repo_config.py:1138`）は、起動部を置く前に偽の `python3` を消しているので、この場合を通りません。

### 2. `kaggle-env` を済ませても、Python 3.11 を求める注意が残りうる

- **場所**: `tools/setup_agent_skills.sh:154-166`、`:189-190`
- **問題**:
  - 起動部の無いスキルが 1 つでもあると、`check_python` が一律に 3.11 以上を求めます。
  - 203 行目の説明では、3.11 が要るのはモデル一覧と公開モデルの調査だけです。
  - 起動部の無いスキルが Writeup 取得だけの場合（テスト 1057 行目の組み合わせ）、`python3` が 3.9 の端末では `kaggle-env` が成功したあとも「Python 3.11+ (now 3.9)」が足りないと出続けます。
  - 注意にはスキル名が出ません。なお、Writeup 取得に必要な版はリポジトリのどこにも書かれていません。
- **影響**: スコアには影響しません。このコマンドの対象である「python3 が古い端末」で、環境作りが失敗したように見えます。
- **直し方**: 起動部の無いスキルの名前を `check_python` に渡し、注意に表示します。3.11 の条件は `kaggle-model-sync` か `kaggle-model-leak-scan` が含まれるときだけ、3.10 は `kaggle-discussion-sync` が含まれるときだけ見ます。

### 3. 文書・TODO・開発ログが更新されていない

- **場所**: `README.md:190-195`、`docs/agentic_kaggle.md:355-366`、`.claude/skills/kaggle-research/SKILL.md:28`、`TODO.md:7`、`logs/`
- **問題**:
  - `kaggle-env` は、スクリプトとテストにしか出てきません。
  - `TODO.md:7` の (2) は「`python3` の版と `requests` と `yaml` だけを見る」と書いたままで、起動部のある版では事実と違います。
  - `logs/Log_2027-01-02.md` がありません。TODO とログの更新は、AGENTS.md の「最も重要なルール」です。
- **影響**: 環境の作り方が手順書に残らず、`kaggle-skills` の注意を見た人しか `kaggle-env` にたどり着けません。
- **直し方**:
  - README のコマンド一覧と、設計文書の「入れ方」に `kaggle-env` を足します。
  - `/kaggle-research` には、ライブラリを入れる操作なので人に確認してから実行する、と添えます（AGENTS.md:27）。
  - TODO の (2) を直し、当日のログを書きます。後続のコミットで入れる予定なら、それで足ります。

## Suggestion

1. **引数のテストの検査が必ず真になる**（`tests/test_repo_config.py:1086`）
   - 3 つのエラー文はどれも `--python` を含むので、`or "--python" in done.stderr` が常に成り立ちます。スクリプト 232 行目の `$3` を `$1` に間違えても通ります。
   - `assert args[-1] in done.stderr` だけにすれば、3 つの場合すべてで引数名を確かめられます。

2. **起動部の有無が混ざった場合のテストが無い**（`tests/test_repo_config.py:1129-1141`）
   - docstring は「1 つでもあれば出す」ですが、確かめているのは 4 つとも無い場合と 4 つともある場合だけです。「全部無いときだけ出す」実装でも通ります。
   - 3 つだけに起動部を置く場合を足してください。Warning 2 のテストと兼ねられます。

3. **ヘルプの行番号が手書きで、テストが無い**（`tools/setup_agent_skills.sh:345`）
   - 今の `2,19p` は正しい値ですが、ヘッダーに行を足すたびに直す必要があります。`TODO.md:27` には、ヘルプにコードの行が混ざった記録があります（今の版では起きません）。
   - `awk 'NR > 1 { if (!/^#/) exit; sub(/^# ?/, ""); print }' "${BASH_SOURCE[0]}"` にすれば数字が要りません。引数なしの出力に `kaggle-env` があり、`set -euo` が無いことをテストします。

4. **環境の準備状況を、何も変えずに確かめる手段が無い**（`tools/setup_agent_skills.sh:121-149`）
   - 注意が出るのは `kaggle-skills` だけで、これは `git pull` もします。確かめるだけでスキルの版が変わりえます。
   - `cmd_status` からも `check_python_for_skills` を呼んでください。

5. **「対象外」の案内が、更新で直る場合に触れていない**（`tools/setup_agent_skills.sh:261`）
   - 全スキルに起動部が無いとき（249 行目）は更新を勧めますが、一部だけのときは「python3 に直接入れてください」とだけ出ます。`python3` が古ければ、ライブラリを入れても動かないスキルがあります。
   - 「まず `kaggle-skills` で更新し、それでも起動部が無ければ直接入れる」という順に書いてください。

## Good

- 引数の誤りは、何かを実行する前に終了コード 2 で断っています。
- 1 つのスキルが失敗しても残りを続け、失敗した名前と終了コードを出して 1 で終わります。
- 空の配列の展開と全角文字の前の変数は、macOS の bash 3.2 でも問題ない書き方です。
- PyPI から入れる処理を `kaggle-skills` と分け、注意文にもそのことを書いています。

## 確認した観点

**問題が無かったもの**
- **評価器**: 変更は `tools/setup_agent_skills.sh` と `tests/test_repo_config.py` だけで、評価器のファイルにも fold にも触れていません。
- **提出と外部への書き込み**: 送信する経路は増えていません。追加されたコードはトークンを表示しません。
- **失敗の扱い**: `setup` の失敗は終了コードに反映されます。案内の問題は Warning 1 のとおりです。

**該当するコードが無いもの**
- リーク、分割、指標、OOF、学習と推論の一致、テストデータ、スタッキング、実験の再現性、外部データのルール。

**差分だけでは確認できなかったもの**
- **起動部 `skill_env.py` の実物**: 別リポジトリにあり、`~/.claude/skills` は今回の権限では読めませんでした。次の点は、テストの偽の起動部では分かりません。
  - `status` と `setup` の終了コードの意味
  - Python 3.9 で起動するか
  - 途中で止まった `setup` をやり直せるか
  - 環境が既にあるときの `--python` の扱い
- **テストと CI の結果**: 実行も確認もしていません。

指摘にはしませんが、`kaggle-skills` は clone や pull の直後に、各スキルの `skill_env.py status` を実行するようになりました。`KAGGLE_*_SKILL_REPO` で他人の fork を指すと、中身を読む前にそのコードが動きます。

---

## Review by Claude-2 (sonnet)

**CV・LB のスコアに影響する箇所はありません。** 差分は外部スキルの導入スクリプトとそのテストだけで、Critical はありません。直したほうがよいのは、テストの穴、`status` 失敗の扱い、記録の漏れの3点です。テストは実行しておらず、以下はコードを読んで確認した内容です。

## Critical
なし。

## Warning

### W1. 追加したテストが、確かめると言っている内容を確かめていない
場所は `tests/test_repo_config.py` です。

| 行 | 問題 | 直し方 |
|---|---|---|
| 1033、1067-1076 | 偽の起動部が引数を `" ".join` で記録します。引用符が外れて `/opt/some` と `where/python3.12` に分かれても、記録は同じ文字列になり、テストは通ります。 | `json.dumps([...])` で記録し、リストで比べる |
| 1129-1141 | 「起動部の無い版が1つでもあれば注意を出す」と書いていますが、試すのは「全部無い」と「全部ある」だけです。最後のスキルだけで判定する実装でも通ります。 | 起動部を3つにだけ置く場合を足す |
| 1140-1141 | PATH の `python3` に必要なものが揃っていると、`check_python` が誤って呼ばれても通ります。結果が端末に依存します。 | `requests` を読めない `python3` のスタブ（1012 行目のテストと同じ方式）を使う |
| 1086 | 3つのエラー文はどれも `--python` を含むので、`or "--python" in done.stderr` は常に真です。悪い引数を名指ししているかは確かめられていません。 | 期待する文言（`知らない引数です: extra` など）を parametrize で渡す |

影響: 引用符や判定が壊れても、テストで気づけません。

### W2. `status` の失敗理由を捨て、原因を「使える Python が無い」と決めつけている
`tools/setup_agent_skills.sh:181-188`

- **問題**: 出力を `/dev/null` に捨て、非ゼロ終了はすべて同じ扱いです。起動部のバグや、`status` を知らない版でも、同じ注意になります。
- **案内が役に立たない場合**: `python3` 自体が起動しないときも `kaggle-env` を勧めます。`kaggle-env` も `python3` で起動部を呼ぶ（267 行目）ので、`--python` を付けても失敗します。以前の `check_python` は「does not start」と原因を出していました。
- **影響**: 利用者が原因を取り違えます。`.claude/rules/tools.md` の「失敗は握りつぶさない」にも当たります。
- **直し方**: 終了コードと出力を残し、注意の文言は「確かめられなかった」にします。

```bash
code=0
out="$(python3 "$SKILLS_DIR/$name/scripts/skill_env.py" status 2>&1 </dev/null)" || code=$?
if [[ "$code" != "0" ]]; then
  unready+=" $name"
  echo "${name} の skill_env.py status が終了コード ${code} で終わりました:"
  printf '%s\n' "$out" | tail -n 3
fi
```

### W3. 記録と文書が更新されていない
- `logs/Log_2027-01-02.md` がなく、`TODO.md` にもこの作業が載っていません（AGENTS.md の「最も重要なルール」）。
- `TODO.md:7` の「`python3` の版と `requests`、`yaml` を見て注意を出す」は、起動部の無い版だけの話になりました。
- `README.md:191-194` と `docs/agentic_kaggle.md` の「外部スキルとの関係」に、`kaggle-env` がありません。

影響: 別の端末で同じ環境を作る手順が、README や設計ドキュメントから分かりません。`kaggle-skills` の後に `kaggle-env` を実行する手順を足してください。

## Suggestion

**S1. `kaggle-skills` が、取得直後の外部コードを実行するようになりました**（`tools/setup_agent_skills.sh:181, 211`）
これまでは clone と pull だけでした。今は、版を固定していないリポジトリの `skill_env.py` を続けて実行します。後で使うスキルなので危険は小さいですが、冒頭の使い方（9 行目）に「`status` を実行して確かめる」と書いておくとよいです。

**S2. `python3` の注意が、どのスキルの話か分かりません**（同 183、189-190 行目）
起動部のある版と無い版が混在すると、`kaggle-env` が成功した後も注意が出続けえます。`without_launcher` を名前の一覧にして、注意に並べてください。

**S3. `--python` のパスを、起動部を呼ぶ前に確かめる**（同 227-235 行目）
打ち間違えると、スキルの数だけ起動部が呼ばれて失敗します。次の行を足せます。1071 行目のテストは、実在する偽ファイルを使う形に直す必要があります。

```bash
command -v -- "$2" >/dev/null 2>&1 || { echo "kaggle-env: --python の Python が見つかりません: $2" >&2; return 2; }
```

**S4. PyPI からの導入に確認が入りません**
`.claude/settings.json` の `ask` に `kaggle-env` がありません。注意文がコマンドをそのまま示すので、エージェントが続けて実行する可能性があります。AGENTS.md はライブラリ導入の前に利用者に申し出ると決めているので、`ask` に足す案があります。足すかどうかはお任せします。

## Good
- PyPI からの導入を別コマンドに分けています。`kaggle-skills` が `setup` を呼ばないこともテストしています（1126 行目）。
- 不正な引数は何も実行せず、終了コード 2 で終わります。
- `kaggle-env` は1つ失敗しても残りを実行し、失敗を終了コード付きで示して非ゼロで終わります。
- bash 3.2 の空配列の展開と、全角文字の前の `${…}` を正しく扱っています。
- ヘルプの `sed` の範囲（2〜19 行目）は、増えたコメントに合っています。

## ルールの確認結果
- **問題なし**: 評価器（対象ファイルに変更なし）、提出と外部への書き込み（提出・アップロードの経路は増えていない）。
- **対象外**（モデル・データ・実験のコードが差分に無い）: リーク、分割、指標、OOF、学習と推論の一致、テストデータ、スタッキングとアンサンブル、外部データとモデルの利用。
- **該当あり**: 失敗の扱い（W2）、テスト（W1）。
- **確認できていないこと**:
  - 本物の `skill_env.py` は、`~/.claude/skills/` の読み取りが許可されなかったので見ていません。`status` と `setup --python` の受け付け、終了コードの意味、Python 3.9 で動くかは未確認です。テストの偽の起動部は、この仕様を仮定しています。
  - 入るパッケージの版（再現性）も、起動部次第なので分かりません。
  - このセッションにはシェルがないため、テストと `make check` は実行していません。

---

## Review by Codex-1 (gpt-6.3-astra)

## コードレビュー — `a9551cd`

**判定：Warning 2件、Suggestion 3件。**

評価器や学習処理への変更はなく、CV スコアの信頼性を直接損なう問題は見つかりませんでした。ただし、外部スキルとの連携とエラー処理には修正を推奨します。

## Critical

該当なし。

## Warning

### W1. 既定の導入手順では `kaggle-env` を利用できない

**対象：`tools/setup_agent_skills.sh:25-30, 238-250`**

GitHub 上で、既定の clone 元の HEAD を確認しました。

| 外部スキル | 確認したコミット | `scripts/skill_env.py` |
|---|---|---|
| Discussion Sync | [7fe76fa](https://github.com/nawta/Kaggle_Discussion_MCP/tree/7fe76fa114787fb6dfd06a8c037efdd1f73eed80) | なし |
| Writeup Fetch | [ee3f7ae](https://github.com/nawta/Kaggle_WriteUp_SKILL/tree/ee3f7aeabe785705415b254a1551efed6d6c27e8) | なし |
| Model Sync | [89ab447](https://github.com/nawta/Kaggle_Models_SKILL/tree/89ab44728ba3c04e9968524aff73fd59051009c8) | なし |
| Leak Scan | [66cda4c](https://github.com/nawta/Kaggle_LeakScan_SKILL/tree/66cda4c0bd0266a12d19e3b69c9ee1a75504af63) | なし |

全リポジトリで `SKILL.md` は取得できましたが、ランチャーは404でした。

**影響**：現時点で新規利用者が `kaggle-skills` → `kaggle-env` と実行すると、後者は終了コード1になります。案内どおり更新を繰り返しても解決しません。偽ランチャーによるテストでは、この連携不成立を検出できません。

**修正案**：外部スキル側の対応版を先に公開し、実際の既定ブランチから新規導入する結合テストを実施してください。公開前の段階なら、対応予定であることと必要なバージョンを明記してください。

### W2. `status` のすべての失敗を Python 環境不足として扱っている

**対象：`tools/setup_agent_skills.sh:181-187, 267`**

```bash
python3 "$SKILLS_DIR/$name/scripts/skill_env.py" status \
  >/dev/null 2>&1 || unready+=" $name"
```

以下の異なる失敗が同じ警告になります。

- 必要な Python や依存パッケージが見つからない
- ランチャー自体の実行エラー
- `python3` が起動しない、または存在しない
- `status` サブコマンドの非対応

特に `python3` が起動できない場合、案内された `kaggle-env --python /path/to/python` も267行目で同じ `python3` を起動するため、復旧できません。

Bash 3.2 で起動失敗を模擬し、`kaggle-skills` が終了コード0で環境作成を案内し、その後の `kaggle-env` が全件失敗することを確認しました。

**影響**：環境構築の失敗原因が隠れ、別の端末で同じ調査環境を再現できなくなります。

**修正案**：ランチャーの終了コードの契約を明確にし、環境不足と実行エラーを分けてください。例えば、環境不足が終了コード3と定義されている場合は次のようにします。

```bash
code=0
python3 "$launcher" status >/dev/null 2>&1 || code=$?
case "$code" in
  0) ;;
  3) unready+=" $name" ;;
  *) errors+=" $name(exit=$code)" ;;
esac
```

`python3` 自体が起動しないケースには、別の復旧手順を表示してください。終了コード1・2・127の回帰テストも必要です。

## Suggestion

### S1. 空白を含む Python パスの引数境界をテストできていない

**対象：`tests/test_repo_config.py:1033, 1067-1076`**

偽ランチャーが引数を空白で結合して記録しています。

```python
" ".join([here.parent.name, *sys.argv[1:]])
```

これでは、以下の両方が同じ記録になります。

```python
["--python", "/opt/some where/python3.12"]
["--python", "/opt/some", "where/python3.12"]
```

**影響**：将来シェルの引用符が外れても、テストが通る可能性があります。今回の実装自体は Bash 3.2 で正しく単一引数として渡されました。

**修正案**：JSON Lines 形式で引数配列を記録し、リスト同士を比較してください。

### S2. ランチャーの有無が混在するケースをテストしていない

**対象：`tests/test_repo_config.py:1129-1141`**

テスト名と説明では「起動部の無い版が1つでもあれば」としていますが、実際に検証しているのは次の2条件です。

- 全スキルにランチャーがない
- 全スキルにランチャーがある

さらに、後半では起動に失敗する偽 `python3` を削除しているため、比較条件も変わっています。

**影響**：一部の外部スキルだけが更新された環境で、従来の Python 警告が消える回帰を検出できません。

**修正案**：3件にランチャーを配置し、残り1件だけ従来版にしてください。`status` は成功させ、`python3 -c` だけ依存不足を返すスタブを使って警告を検証してください。

### S3. 不正な `--python` の値がランチャーまで渡る

**対象：`tools/setup_agent_skills.sh:227-235`、`tests/test_repo_config.py:1079-1087`**

```bash
tools/setup_agent_skills.sh kaggle-env --python --upgrade
```

この入力では `--upgrade` が Python パスとして受理され、全ランチャーが呼び出されます。Bash 3.2 で再現しました。

**影響**：引数チェックの段階で検出できる誤操作が、各ランチャーの実行結果に依存します。

**修正案**：オプション形式の値を拒否し、空文字列と `--python --upgrade` を異常系テストに追加してください。

## Good

| 対象 | 評価 |
|---|---|
| `tools/setup_agent_skills.sh:218-220` | 環境確認と PyPI からのインストールを別コマンドに分離している。 |
| `tools/setup_agent_skills.sh:255-263` | 未導入とランチャー非対応を区別して報告している。 |
| `tools/setup_agent_skills.sh:265-280` | 一部の失敗後も残りを処理し、個別終了コードを記録したうえで全体を失敗にしている。 |
| `tools/setup_agent_skills.sh:267` | Bash 3.2 の空配列と `set -u` に配慮している。引数なしと空白入りパスの両方を確認できた。 |
| `tests/test_repo_config.py:1054-1126` | 正常系、部分失敗、未導入、旧版、警告の集約をテストしている。 |

## チェックリストの確認結果

| 観点 | 判定 |
|---|---|
| リーク・分割・指標・OOF | 変更なし。今回の差分に問題なし |
| 学習と推論の一致・テストデータ | 変更なし |
| スタッキング・アンサンブル | 変更なし |
| 評価器・凍結対象 | 変更なし |
| 実験の seed・成果物 | 変更なし |
| 再現性 | W1・W2 |
| 失敗の扱い | W2 |
| 提出・アップロード | 提出処理および dry-run の変更なし |
| 秘密情報 | 差分に認証情報の直書きなし。外部ランチャーの出力内容は未確認 |
| 外部データ・モデル利用規則 | 今回の差分にモデル取得・学習処理なし |
| テスト | S1〜S3の改善余地あり |

## 検証範囲と制約

- 対象コミットと実ファイルの一致を確認。
- `bash -n`、`git diff --check` は終了コード0。
- macOS Bash 3.2.57 で、読み取り専用の模擬実行による引数・終了コード・警告の確認を実施。
- pytest は関連46件の収集に成功。実行に必要な一時ディレクトリへの書き込み許可申請が拒否されたため、テスト本体は未実行。
- 実ランチャーによる仮想環境作成、依存バージョンの固定、再実行時の挙動は未確認。

**マージ前には、W1 の外部リポジトリとの連携確認と、W2 の異常終了の識別を優先してください。**

---

## Review by Codex-2 (gpt-6.2-sol)

## `a9551cd` のコードレビュー

### Critical

該当なし。差分は外部スキルの導入スクリプトとそのテストの2ファイルです。検証スコアに影響する変更は見当たりません。

### Warning

- **`kaggle-skills` が取得直後の外部コードを実行します。** clone・pull の後や、手動配置したスキルを更新せずにスキップした後も、`SKILL.md` と `skill_env.py` があれば `status` を実行します。表示したコミットと実行するファイルの一致は検証されず、子プロセスは `KAGGLE_API_TOKEN` などの親環境を継承します。導入時に実行されるコードを利用者が確認できるよう、ランチャーの診断は明示的に指定したときに実行し、その前に取得元と対象バージョンを表示してください。[tools/setup_agent_skills.sh:95](tools/setup_agent_skills.sh) (line 95) · [tools/setup_agent_skills.sh:181](tools/setup_agent_skills.sh) (line 181)
- **`python3` が起動しない端末では、`--python` に有効なパスを渡しても復旧できません。** `status` の起動失敗を「使える Python が見つからない」として `kaggle-env` に案内しますが、`setup` も同じ `python3` で起動します。macOS の Bash 3.2 で `python3` を終了コード127に差し替え、`--python` を指定しても失敗することを確認しました。指定された実行ファイルをランチャーの起動にも使い、起動自体の失敗には専用の診断を出してください。[tools/setup_agent_skills.sh:181](tools/setup_agent_skills.sh) (line 181) · [tools/setup_agent_skills.sh:267](tools/setup_agent_skills.sh) (line 267)

### Suggestion

- **テストで引数の境界を保持してください。** 偽ランチャーが `sys.argv` を空白で連結するため、`/opt/some where/python3.12` が1引数でも2引数に分割されても同じログになります。現行コードが1引数で渡すことは Bash 3.2 で確認済みです。回帰を検出するには、引数をJSON配列で記録して配列のまま比較してください。[tests/test_repo_config.py:1033](tests/test_repo_config.py) (line 1033) · [tests/test_repo_config.py:1067](tests/test_repo_config.py) (line 1067)

### Good

- `kaggle-env` は1件のセットアップが失敗しても残りを処理し、最後に非ゼロで終了します。Bash 3.2 で中央のランチャーだけを失敗させ、後続の呼び出しと全体の終了コード1を確認しました。[tools/setup_agent_skills.sh:267](tools/setup_agent_skills.sh) (line 267)
- リーク、分割、指標、OOF、学習と推論の一致、テストデータ、アンサンブル、評価器、seed・実験成果物、提出・アップロード、外部データ・学習済みモデル利用の各経路への変更はありません。

### 確認できなかったこと

実際の外部ランチャーの対応Python、依存関係の固定、インストール中断後の再実行、認証情報の扱いは差分から確認できません。対象のpytestは46件を収集できましたが、一時ディレクトリへの書き込み制限と権限申請の拒否により実行できませんでした。

---

## Review by CodeRabbit

_CodeRabbit skipped: `cr` CLI not installed (`curl -fsSL https://cli.coderabbit.ai/install.sh | sh`)._

---

_Generated by review4 skill_
