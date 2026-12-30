---
name: kaggle-autoloop
description: 承認済みの仮説の一覧を、上限つきの自律ループで順に試す。評価器は凍結したまま、1試行1変更、全試行を台帳に残す。時間と試行数の上限を決めて人が明示的に呼んだときだけ使う。
argument-hint: "<上限（例: 10試行 または CV 0.85 到達 または 3連続で改善なし）>"
disable-model-invocation: true
---

# 上限つきの自律実験ループ

上限: $ARGUMENTS

これは「人が出した仮説を、決めた範囲の中で順に確かめる」ための手順です。
何を試すかの方向を決めるのは人で、エージェントは実行・測定・記録を受け持ちます。
ループの中で新しい方向を思いついても、勝手に始めずに一覧に足して終わりに報告します。

## コードが守る上限

`make loop-start` から `make loop-stop` までの間、次の3つは `tools/loop_guard.py` が確かめます。

| 上限 | 決める場所 | 当たるとどうなるか |
|---|---|---|
| 試行数 | `competition/experiment.toml` の `[budget] max_trials` | `make train` が、ジョブを始めずに失敗する |
| 時間 | 同じく `wall_minutes`（ループを始めてからの分） | 同上（走っている学習は止めない） |
| 評価器の凍結 | `make freeze` の記録 | 書き換えても、再凍結しても、`make train` が失敗する |

- 試行数は、`make train` が検査を通った回数。落ちた実行も流し直しも1回に数える。`make debug` の動作確認は数えない。条件を変えた再実行は、必ず新しい番号にする。
- 上限は始めた時点の値で固定される。途中で `experiment.toml` を書き換えても延びない。
- ループの間は、提出・アップロードのツールが `--execute` を断る。

## 始める条件（1つでも欠けていたら始めない）

次は人とエージェントが確かめる。

- 基準になる実験が全 fold で1本あり、台帳に載っている
- `docs/hypotheses.md` に、人が承認した「未着手」の仮説が並んでいる（優先順位つき）
- `competition/experiment.toml` の `[budget]` が、上の「上限」で人が指定した試行数・時間と同じ。違うときは始めずに人に確かめる
- 走っているジョブ、失敗したまま放置されたジョブが無い（`make jobs`）

そのうえで `make loop-start` を実行する。評価器が凍結されていて変わっていないこと、`[budget]` の試行数と時間が正の数であることは、このコマンドが確かめ、欠けていれば始まらない。
「既に動いています」と出たら、表示された開始時刻を添えて人に報告する（前のセッションが落ちて残った記録かもしれない。終えるのは人）。

## 1試行の流れ

1. `make loop-status` で残りを確かめる。
2. 一覧の先頭の仮説を1つ取り、`/kaggle-experiment` の手順で回す。変えるのは1点だけ。学習は必ず `make train` で始める（`python -m experiments...` や `tools/run_bg.sh start` を直接使うと、上限の確認を通らない）。
3. 1試行に使う時間の上限を先に決める（基準の実験の所要時間の2倍まで、など）。超えたら `tools/run_bg.sh stop` で止めて crash として記録する。
4. `EXIT=0` を確認し、`make results`。改善したと判断する前に `/kaggle-score-check`。
5. 判定（keep / discard / crash）を台帳に書き、`docs/hypotheses.md` の状態を更新する。
   - keep は、fold のばらつきを超えた改善だけ。差が小さいときは seed を変えて確かめてから決める。
   - discard の実験もフォルダとコミットを残す（消したり `git reset` で巻き戻したりしない。失敗の記録が次の人の役に立つ）。
   - 始まってすぐ落ちて台帳に行が無い実行も、`--mark <exp>/<run> --status crash` で1行残す（試行数には、始めた時点で入っている）。
6. 1試行につき1コミット。

## 止める条件

`make train` が「自律ループの条件に当たったので」と出して失敗したら、そこで終わり。別の方法で学習を始めない。評価器が理由のときも、原因を直そうとせずに報告する。

次はコードでは判定しないので、エージェントが見て止める。**条件を途中で緩めない。**

- 人が指定した目標 CV に達した
- 改善なしが連続した（既定は3回）。同じ方向を掘り続けず、止めて報告する
- 台帳に書けない、ジョブが原因不明で落ち続ける
- 一覧の仮説を使い切った
- 仕様の解釈が必要になった、比較対象や処理を省略しないと進めなくなった

## ループの中でしないこと

- 提出、Kaggle へのアップロード、`git push`（提出は `/kaggle-submit` で人が判断する）
- `make loop-stop` の実行と、`output/autoloop.json`（ループの記録）の変更・削除。どちらも上限と送信の禁止を外す操作なので、人が行う
- 評価器（指標・CV ループ・fold）と `competition/competition.toml`、`competition/experiment.toml` の `[budget]` の変更
- 一覧に無い方向への着手、複数の変更の抱き合わせ
- 落ちた実験を「動く形」に作り替えること（バッチサイズや損失の重みを変えるなど）
- うまくいった試行だけを記録すること

## 終わったら

次を1つの報告にまとめる。

- `make loop-status` の出力（使った試行数と時間、止まった理由）
- 試した仮説の表（仮説 / 実験 / CV / 基準との差 / 判定 / 一言）
- ベストの更新があれば、`/kaggle-score-check` の結果つきで
- 効かなかった仮説から分かったこと（`docs/anti_patterns.md` に追記した内容）
- ループ中に思いついた新しい仮説（一覧に「未承認」として追記したもの）
- 次に人に決めてほしいこと

最後に、人が報告を読んだら `make loop-stop` を実行するよう伝える。それまでは提出もアップロードもできない。

## Claude Code の /goal と組み合わせる

1回の指示で複数の試行を続けさせたいときは、条件を `/goal` に書きます。試行数と時間の上限は `make train` が守るので、`/goal` にはコードで判定しない条件を書きます。

```
/goal make train が「自律ループの条件に当たったので」と出して失敗する、
または CV が 0.85 を超える、または 3 試行続けて改善しない、または 30 ターン経過したら、
停止して make loop-status の出力を添えて報告する。
```

## nstack を使う場合

`tools/setup_agent_skills.sh nstack` で入れてあれば、`/nstack <依頼>` で research のワークフローとして回せます
（`.nstack/config.toml` は research プロファイル、自動 push / merge / deploy は無効）。
nstack 側の記録と、このリポジトリの台帳の対応は次のとおりです。

| nstack | このリポジトリ |
|---|---|
| `research freeze` / `verify-frozen` | `make freeze` / `make verify`（`competition/experiment.toml` の `[evaluator] files` を共有） |
| `research trial --split dev --metric <CV> --status keep\|discard\|crash` | `docs/results.tsv` の1行 |
| `final_test_set` の承認と `research confirm` | 最終提出の選択（`/kaggle-submit`。人の承認が必須） |
| `[budget] max_trials` / `wall_minutes` | 同じ値を `make loop-start` が読み、`make train` が守る |

nstack が無くても、この手順だけで同じ規律で回せます。
