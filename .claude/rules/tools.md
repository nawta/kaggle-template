---
paths:
  - "tools/**"
  - "utils/**"
  - "tests/**"
  - ".claude/hooks/**"
---

# 共通コード・ツール・フックを触るときの決まり

- **テストを先に書く。** `tests/` に失敗するテストを足してから実装する。直したバグは再発防止のテストを残す。確認は `make check`（lint + test + 評価器の検証）。
- **外に書き込むツールは dry-run を既定にする。** Kaggle への提出・アップロード・削除は `--execute` を付けたときだけ実行し、付けないときは「何をするか」を表示して終わる。
- **外へ送る経路を足したら、確認の仕組みにも足す。** ツールの入口で `K.refuse_execute_in_dry_run(execute)` を呼ぶ（dry-run 専用の入口からの送信と、自律ループの間の送信を断る）。`Makefile` では送るターゲットの名前を `-execute` で終え、dry-run のターゲットには `$(call no_execute,…)` と `$(DRY)` を入れる。人が書く値は `"$$変数"` の形で渡す。`.claude/hooks/guard_bash.py`（`TOOL`・`TOOL_NAMES`・`_check_tool`）と `.claude/settings.json` の `ask`、`tests/test_hooks.py` の一覧にも足す。`ask` には `make` のターゲットのほかに、ツールを直接呼ぶ形（`python -m tools.<名前>` と `python tools/<名前>.py`。`python3` と `uv run python` も）を `--execute` 付きで並べる。フックが「送るツール」とみなすものと `ask` が一致しているかは、`tests/test_repo_config.py` が確かめる。ツールのファイルは、`.claude/hooks/protect_paths.py` の `ASK_FILES` と `guard_bash.py` の `GUARDED` の両方に足す（確認を外す編集にも、確認が入るようにするため）。
- **Bash のガードを直すときは、一覧から先に足す。** 止めたいコマンドは `tests/test_guard_bash.py` の ASK に、止めたくないコマンドは PASS に、理由を添えて足してから `guard_bash.py` を直す。`tests/data/guard_bash_corpus.jsonl`（ガードの実装を見ずに書いたコマンド集に、あとから守る対象を足したもの）の行は消さない。期待値を変えるときは、`why` に理由を書く。止めすぎは「確認を読まずに承認する」癖につながるので、見逃しと同じ重さで扱う。
- **失敗は握りつぶさない。** 行数の不一致、NaN、存在しないファイル、kaggle CLI の非ゼロ終了は例外か非ゼロの終了コードで知らせる。黙って続行して「成功」に見える状態を作らない。
- **kaggle CLI の終了コード 0 を成功とみなさない。** 送信系は `tools/_kaggle.py` の `push_outcome()` で成功の文言を確かめる。提出は `Submission ref:` の行を読んだ時点で（CLI の終了を待たずに）台帳に記録する。番号（ref）も、受け付けを知らせる行（`Successfully submitted to` で始まる行）も無ければ、終了コードが 0 でも「受け付けられたか不明」として扱い、台帳に書かない。
- **提出台帳は `ledger_lock()` の中で読み書きする。** 読んで直して書く間に別のプロセスが書くと、片方の変更が消える。残り枠の確認から送信・記録までは、`submit_lock()` の中で行う（同時に始めた2つの提出が、同じ残り枠を見て両方とも送るのを防ぐため）。
- **id の列は文字列のまま読み書きする。** id を持つ CSV は `utils/artifacts.py` の `read_id_csv()` で読む（`pd.read_csv` の既定だと `001` が 1 になる）。
- **主要なモジュールの冒頭に、設計ドキュメントへの参照と関連ファイルを書く。** 既存のファイルと同じ形式（「設計ドキュメント:」「関連:」）。
- **フックは標準ライブラリだけで書き、想定外のエラーを自分で受け止める。** 受け止めたあと、`guard_bash.py` は入力に送信のコマンドらしい並びがあれば、`protect_paths.py` は守っている場所の名前があれば確認し、無ければ通す。フックの不具合で無関係な作業まで止まるのを避けるため。起動できない・落ちる・時間切れのときは、`.claude/settings.json` の `onFailure: block` が操作を止める。PreToolUse のフックを足すときは、`timeout`（30 秒以下）と `onFailure: block` を付ける。判定ロジックは関数に分け、`tests/test_hooks.py` で確かめる。
- **Kaggle の SDK のオブジェクト属性に直接頼らない。** 版によって名前が変わる。`tools/_kaggle.py` の `pick()` と `normalize_status()` を通す。
