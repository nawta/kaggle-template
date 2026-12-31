# Code Review Results (5-Reviewer Parallel Review)

**Scope**: last-commit (effective: last-commit)
**Reviewers**: Claude-1=opus, Claude-2=sonnet (effort=max) / Codex-1=gpt-6.3-astra, Codex-2=gpt-6.2-sol (reasoning=xhigh) / CodeRabbit
**Logs**: logs/review4/20261231-163524

---

## Review by Claude-1 (opus)

# レビュー結果: `7b24bca`

**Critical も Warning もなく、変更は正しいと判断しました。** 差分はテストの追加 8 行だけで、道具の本体、評価器、CV、提出のコードには触れていません。

このセッションにはシェルが無いので、テストは実行していません。期待値はコードを読んでたどりました。

## Critical

なし。

## Warning

なし。

## Suggestion

### S1. 消した定石の注は、`seed_patterns` の側がまだテストされていない

- **場所**: `tools/kb_saturation.py:417`、`tests/test_kb_saturation.py:39`
- **問題**: 417 行は、`seed_patterns` と各回の `created_patterns` を合わせて、消えた定石を名指しします。
  - テストの `view()` は `seed_patterns=[]` に固定です。`seed` に値を入れるのは `pattern-listed-twice` だけで、これは注を作る前に止まります。
  - そのため、417 行から `view.waves.seed_patterns` を外しても、全テストが通るはずです。このコミットより前からある抜けです。
- **影響**: `seed_patterns` は、載っている 308 個のうち 59 個です。あとで seed の定石を消したとき、数が減った理由が表に出なくなります。この注は保存済みの表に一度も出ていないので、実データでも気づけません。CV には影響しません。
- **直し方**: `view()` に `seed=()` を足して `seed_patterns=list(seed)` とし、3 つの出どころを 1 つのテストで確かめます。

```python
def test_a_deleted_pattern_is_named_whichever_list_of_waves_json_holds_it():
    data = view(
        [["a"], ["b"]], {}, {}, updates=[([0, 1], ["gone-update"]), ([], ["gone-pass"])], seed=["gone-seed"]
    )
    line = "# listed in waves.json and no longer a pattern, so not counted: gone-pass, gone-seed, gone-update"
    assert line in kb_saturation.notes(data, kb_saturation.indicators(data))
```

402 行の `problems()` にも同じ抜けがあります。こちらは壊れると表を出さずに止まるので、すぐ気づけます。

### S2. 15 通りの壊し方の一覧が残っていない

- **場所**: `logs/Log_2026-12-31.md`（最後の節は 07:20Z まで）
- **問題**: コミットメッセージにある独立した検証と 15 通りの内訳が、リポジトリに見当たりません。
- **影響**: 何を試して何を試していないかを、あとから確かめられません。S1 の形を試したかどうかも分かりません。
- **直し方**: 一覧をログか `docs/guardrail_audit/` に残します。作図スクリプトには `mutation_check_kb_saturation_plot.txt` の前例があります。次のコミットで足す予定なら、対応は不要です。

## Good

- **`tests/test_kb_saturation.py:485-489`**: 重複の検査（`tools/kb_saturation.py:252`）から渡し直しを外すと、ほかの検査はすべて通って表が出ます。そのため、このケースは狙いどおり落ちます。見逃すと、同じ定石が波の `created_rules` と渡し直しの注の両方に数えられます。
- **`tests/test_kb_saturation.py:170-172`**: `deleted-since` は渡し直しにだけ載っているので、渡し直しを外す壊し方で確かに落ちます。行全体の一致で比べているため、残っている `older` を誤って名指ししないことも確かめています。

## 確認したルール

| 結果 | ルール |
|---|---|
| 問題なし | 評価器（凍結の対象ファイルに変更なし）、失敗の扱い、テスト、再現性（乱数なし）、外部への書き込みと秘密情報 |
| 対象のコードが無く、この差分からは判定できない | リーク、分割、指標、OOF、学習と推論の一致、テストデータ、スタッキングとアンサンブル、提出形式、外部データのルール |

## 確認できなかったこと

- pytest と ruff の結果、および 2 つの壊し方で実際にテストが落ちること。
- このコミットでの全体の検査。`docs/guardrail_audit/final_checks.txt` は `98d12b7` の結果（2,357 件通過）で、このコミットを含みません。1 件増えて 2,358 件になるはずなので、CI で確かめてください。

---

## Review by Claude-2 (sonnet)

## レビュー結果: `7b24bca`(テストの追加のみ)

**差分は正しく、Critical と Warning はありません。** 追加された2件は、コミットメッセージが挙げた2つの壊し方を捕まえます。ツール側も両方を正しく扱っています(`tools/kb_saturation.py:252` と `:417`)。テストは実行しておらず、コードを読んで確かめた結果です。

### Critical
なし

### Warning
なし

### Suggestion

**1. `seed_patterns` の側に、同じ種類のテスト漏れが残っています**
- **場所**: `tools/kb_saturation.py:417` と `:402`
- **問題**: `notes()` を呼ぶテストは、どれも `seed_patterns` が空です(`tests/test_kb_saturation.py:39`)。空でない値を使うのは、表を出さずに終わる拒否ケースだけです(`:481`)。そのため、次のように壊しても全テストが通ると読めます。
  - `:417` から `view.waves.seed_patterns +` を外すと、削除された seed の定石が注に出なくなります。
  - `:402` の `listed` から `waves.seed_patterns` を外すと、seed の定石が未記載扱いになり、表が出なくなります。
- **影響**: 実データの `survey/kaggle_kb/waves.json` には `seed_patterns` があります。特に `:417` の壊れ方はエラーが出ないので、気づきにくいです。今のコードは正しく動きます。
- **直し方**: 次の1件で両方を捕まえられます。

```python
def test_command_counts_a_seed_pattern_as_listed_and_names_a_deleted_one(repo, capsys):
    write_json(repo / "waves.json", waves_file(updates=[([0], []), ([1], [])], seed=[RULE, "deleted-seed"]))
    commit(repo, "the rule was written outside any update")
    code, out, _ = run(repo, capsys)
    assert code == 0
    assert "# listed in waves.json and no longer a pattern, so not counted: deleted-seed" in out.splitlines()
```

**2. 壊して確かめた記録がリポジトリに見当たりません**
- **場所**: `logs/Log_2026-12-31.md`
- **問題**: このコミットの時点で、独立した検証者による15通りの確認がログに書かれていません。残り13通りが何だったかは、後から追えません。
- **直し方**: ログに数行追記してください。図のツールの `docs/guardrail_audit/mutation_check_kb_saturation_plot.txt` のように、一覧を残す方法もあります。

### Good
- **重複のケース**(`tests/test_kb_saturation.py:485-489`): この入力で表の出力を止めるのは、重複の検査だけです。検査から渡し直しを外すと終了コード0になってテストが落ちるので、別の理由で通ることはありません。
- **削除された定石の注**(`:170-172`): `deleted-since` を挙げているのは渡し直し(update 3)だけです。`:417` で渡し直しを外すと注の行が消え、完全一致の検査が落ちます。
- **渡し直しのほかの分岐**: 入力の拒否、回の番号、後から更新した波の表示、未記載の定石の検査、図の側の判定にも、対応するテストがあります。

### 確認した観点
- **問題なし**: 評価器(差分は触れていません)、失敗の扱い、提出と外部への書き込み(テストの git 操作は一時ディレクトリの中だけ)、テスト(上の Suggestion 1 を除く)。
- **対象外**: リーク、分割、指標、OOF、学習と推論の一致、テストデータ、スタッキング、再現性、ルール。定石データベースの集計ツールのテストで、学習やスコアの計算は通りません。
- **未確認**: このセッションにはシェルがないため、テスト、`make check`、壊して確かめる手順は実行していません。

---

## Review by Codex-1 (gpt-6.3-astra)

## コードレビュー結果

対象コミット `7b24bca`（`tests/test_kb_saturation.py` の8行追加）

**修正が必要な問題はありません。** 追加されたテストは、意図した2種類の回帰を検出できます。

### Critical

該当なし。

### Warning

該当なし。

### Suggestion

該当なし。

### Good

- **`tests/test_kb_saturation.py:170–172`**  
  渡し直し（second pass）で作成され、その後削除された定石が注記に含まれることを検証しています。集計対象から外れた理由を追跡でき、集計の再現性を守れます。
- **`tests/test_kb_saturation.py:485–489, 561–569`**  
  通常更新と渡し直しに同じ定石が登録されたケースを追加しています。終了コード `1`、標準出力が空であること、具体的な重複エラーを検証しており、不正な集計表の出力を防ぐ回帰テストとして適切です。

### 検証結果

| 検証内容 | 結果 |
|---|---|
| 読み取り専用環境で実行可能な既存テスト | 23件通過・EXIT=0 |
| 削除済み定石の注記から渡し直しを除外する改変 | 172行目で検出 |
| 重複検査から渡し直しを除外する改変 | 568行目で検出 |

改変検証はメモリ上で実施しました。重複検査についてはGitの状態とファイル入出力を模擬しています。

### チェックリストの確認範囲

- **問題なし** — テストの妥当性、異常終了の検証、添字の整合性、再現性、評価器への影響、シェル・秘密情報の取り扱い。
- **差分の対象外** — リーク、fold分割、評価指標、OOF、学習・推論の一致、テストデータ利用、アンサンブル、提出処理、外部データ利用規約。いずれも本コミットによる変更はありません。
- **未確認** — 一時Gitリポジトリを必要とするテストの実環境での実行。読み取り専用制限の解除要求が通らなかったため、ファイル全体のテスト通過は確認できていません。

**判定：Approve。** 本番コードへの変更はなく、既存の検証処理に対するテストの網羅性が向上しています。

---

## Review by Codex-2 (gpt-6.2-sol)

## Critical・Warning・Suggestion

コミット `7b24bca` に修正が必要な指摘はありません。

## Good

- 通常の更新と渡し直しに同じ定石 ID がある場合、終了コード `1`、表の出力なし、重複 ID を含むエラーを検証しています。渡し直しを重複検査から外すと、CLI が表を出力することを再現しました。[tests/test_kb_saturation.py:485](tests/test_kb_saturation.py:485)
- 渡し直しで作った定石が削除された場合、その ID が集計対象外として注記に残ることを検証しています。渡し直しを注記の対象から外すと、追加したアサーションが失敗しました。[tests/test_kb_saturation.py:172](tests/test_kb_saturation.py:172)

## 確認範囲

- 評価器・fold・CV・OOF・提出処理・シェルコマンド・秘密情報の扱いに差分はありません。実データでのリーク、分割の妥当性、学習と推論の一致、外部データ利用の適合性は、このテスト差分からは判断できません。
- 対象ファイルのテストは23件通過しました。一時ディレクトリを使う28件は権限制約で未実行です。重複拒否の回帰確認では、Git 状態とファイルの書き込みを模擬しました。

---

## Review by CodeRabbit

_CodeRabbit skipped: `cr` CLI not installed (`curl -fsSL https://cli.coderabbit.ai/install.sh | sh`)._

---

_Generated by review4 skill_
