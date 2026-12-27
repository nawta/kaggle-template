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

## 始める条件（1つでも欠けていたら始めない）

- 評価器が凍結されている（`make verify` が「凍結中（一致）」）
- 基準になる実験が全 fold で1本あり、台帳に載っている
- `docs/hypotheses.md` に、人が承認した「未着手」の仮説が並んでいる（優先順位つき）
- `competition/experiment.toml` に打ち切り条件と予算（試行数・時間）が書いてある
- 走っているジョブ、失敗したまま放置されたジョブが無い（`make jobs`）

## 1試行の流れ

1. `make verify`。評価器が変わっていたら**その場で止めて人に報告**する（原因を直そうとしない）。
2. 一覧の先頭の仮説を1つ取り、`/kaggle-experiment` の手順で回す。変えるのは1点だけ。
3. 1試行に使う時間の上限を先に決める（基準の実験の所要時間の2倍まで、など）。超えたら止めて crash として記録する。
4. `EXIT=0` を確認し、`make results`。改善したと判断する前に `/kaggle-score-check`。
5. 判定（keep / discard / crash）を台帳に書き、`docs/hypotheses.md` の状態を更新する。
   - keep は、fold のばらつきを超えた改善だけ。差が小さいときは seed を変えて確かめてから決める。
   - discard の実験もフォルダとコミットを残す（消したり `git reset` で巻き戻したりしない。失敗の記録が次の人の役に立つ）。
6. 1試行につき1コミット。

## 止める条件

次のどれかに当たったら止める。**条件を途中で緩めない。**

- 人が指定した上限（試行数、目標 CV、時間）に達した
- 改善なしが連続した（既定は3回）。同じ方向を掘り続けず、止めて報告する
- 評価器の変更を検出した、台帳に書けない、ジョブが原因不明で落ち続ける
- 一覧の仮説を使い切った
- 仕様の解釈が必要になった、比較対象や処理を省略しないと進めなくなった

## ループの中でしないこと

- 提出、Kaggle へのアップロード、`git push`（提出は `/kaggle-submit` で人が判断する）
- 評価器（指標・CV ループ・fold）と `competition/competition.toml` の変更
- 一覧に無い方向への着手、複数の変更の抱き合わせ
- 落ちた実験を「動く形」に作り替えること（バッチサイズや損失の重みを変えるなど）
- うまくいった試行だけを記録すること

## 終わったら

次を1つの報告にまとめる。

- 試した仮説の表（仮説 / 実験 / CV / 基準との差 / 判定 / 一言）
- ベストの更新があれば、`/kaggle-score-check` の結果つきで
- 効かなかった仮説から分かったこと（`docs/anti_patterns.md` に追記した内容）
- ループ中に思いついた新しい仮説（一覧に「未承認」として追記したもの）
- 次に人に決めてほしいこと

## Claude Code の /goal と組み合わせる

1回の指示で複数の試行を続けさせたいときは、条件を `/goal` に書きます。上限を必ず入れます。

```
/goal docs/results.tsv に keep・discard・crash のいずれかが付いた新しい行が 10 件増える、
または CV が 0.85 を超える、または 30 ターン経過したら停止。
make verify が「変更あり」を返したら直ちに停止して報告する。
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
| `[budget] max_trials` | このスキルの上限 |

nstack が無くても、この手順だけで同じ規律で回せます。
