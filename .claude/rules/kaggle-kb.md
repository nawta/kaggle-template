---
paths:
  - "survey/kaggle_kb/**"
  - "tools/kaggle_kb.py"
  - "tests/test_kaggle_kb.py"
---

# 上位解法データベース（kaggle_kb）を触るときの決まり

- **レコードは指示書どおりに書く。** コンペのレコードは `survey/kaggle_kb/SURVEY_BRIEF.md`、照合の記録は `VERIFY_BRIEF.md`、定石は `PATTERN_BRIEF.md` に従う。フィールドの意味はそこにある。
- **書いたら検査する。** `python3 tools/kaggle_kb.py validate <ファイル>` が通るまで直す。コミットの前に `python3 tools/kaggle_kb.py index` で `INDEX.md` を作り直す（`tests/test_kaggle_kb.py` が同期を確かめる）。
- **差の両側を書く。** insight には `winners_did` と `field_did` の両方が要る。`field_did` の根拠は `contrast_basis` で区別し、推測は `inferred` と書く。
- **読んでいない出典を一次情報と書かない。** `evidence_level` が `primary` なのは、その場で取得して読んだチーム自身の writeup・コード・論文だけ。記憶から書いたら `memory`。
- **数値は出典のものだけ。** `impact` に出典にない数値を書かない。無ければ `null`。
- **照合は別のエージェントが行う。** 自分で書いたレコードに自分で `verification/` を書かない。
- **照合済みの insight を直したら、照合もやり直す。** 直すと判定は `stale` になる。`content_hash` を消して `seal` し直すだけで済ませない。出典を読み直して判定を書いてから `python3 tools/kaggle_kb.py seal <ファイル>` を実行する。
- **列挙値は `taxonomy.json` に足す。** 合う値が無いときに、コードを変えたり自由記述で済ませたりしない。
- **`INDEX.md` は手で編集しない。** 生成物です。
