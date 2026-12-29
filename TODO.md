# TODO

ブラッシュアップ案（P1〜P14）は GitHub の Issue 1〜14 に対応しています。

## 実装中

- [ ] ブラッシュアップ（2026-12）の仕上げ: 実機での確認（下の「実機で確認すること」）
- [ ] kaggle_kb: 過去コンペの調査を、利用者の指示で 2026-12-29 に再開した（「もう 2 波」）。第7波（24 コンペ、実行 `wf_e1d1d664-2c2`）、第8波（24 コンペ、実行 `wf_5e99c0b7-4f9`）、第9波（24 コンペ、実行 `wf_bb6d4114-bbe`）、第10波（24 コンペ、実行 `wf_d88de880-ff2`）と、第7・8波の定石の更新（実行 `wf_8979e404-9b8`）、第9波の定石の更新（実行 `wf_47d5e34c-11d`）は終わり、第11波（16 コンペ、実行 `wf_5211d495-169`、29 日 21:16Z 開始）と、第10波の分の定石の更新（実行 `wf_c29e67db-7de`、21:18Z 開始）を実行中。対象は、一覧に writeup が 10 以上ある本戦の残り 47 件（下の 49 件から、これまでどおり 2 件を外したもの）。同じ日の 23 時すぎ（JST）に利用者が「朝 9:00 まで続けて」と指示したので、30 日 9:00 JST（0:00Z）まで波を重ねる。第9波と第10波（各 24 件）は、writeup が 5〜9 の本戦 101 件から、writeup、年、チーム数の多い順に選んだ（`stanford-rna-3d-folding-2` と `ai-village-ctf` は、安全分類器に止められた 2 件と同じ題材なので外した。March Mania の 2023 年と 2022 年の 3 件は後ろに回した）。定石の更新は、第7・8波の分を第9波と並行して行った。第9波の分は第10波と並行して行った（実行 `wf_47d5e34c-11d`）。第10波の分は第11波と並行して行っている（19:24Z に予定を変えた。もとは第9・10波の分をまとめて第11波と並行する予定だった）。第11波は、23:15Z（8:15 JST）までに終わる件数として 16 件に絞った（この波のために並べた 24 件の先頭。第10波は 24 件に 120 分かかった）。第11波の insight は、この実行では定石に入らない。費用の見込みは 4 波と定石の更新 2 回で約 4,200 万トークン（最初の見込み 2,100 万の 2 倍）、第11波を入れると約 5,000 万。定石の更新を 2 回に分けた分を入れた見込みは約 5,200 万で、第10波までの実測は 42,088,057。push はしていない。以下は、第6波でいったん止めたときの状態（141 / 729 コンペ。残りは `python3 tools/kaggle_kb.py queue`。`stanford-rna-3d-folding` は、照合を安全分類器に止められた `stanford-ribonanza-rna-folding` と同じ題材なので、第6波で選ばなかった。試してはいない）。残りの 587 件を、一覧に載っている writeup の数で分けると、10 以上が 63 件（うち Featured・Research・Recruitment が 49 件。この 49 件には、私がこれまで選ばずにきた `stanford-rna-3d-folding` と `ai-village-capture-the-flag-defcon31` が入っているので、同じ扱いを続けるなら 47 件で、24 件ずつなら 2 波弱）、5〜9 が 134 件、3〜4 が 105 件、1〜2 が 153 件、0 が 132 件。これまでの 141 件は、136 件が 10 以上、5 件が 5〜9 だった。種類では Featured 227、Playground 166、Research 140、Analytics 24、Recruitment 17、Getting Started 7、Masters 6。**再開するときは、利用者に費用を示して返事をもらってからエージェントを動かす。** 手順は `survey/kaggle_kb/README.md` の「レコードを追加する」にある（調査、照合、仕上げの照合、要約の突き合わせ）。ワークフローのスクリプトはリポジトリに入れていない。第6波（24 コンペと、`open-problems-multimodal` の仕上げ）のサブエージェントのトークンは約 808 万で、1コンペ約 34 万（75 体、133 分）。照合者が未照合で残したのは 162 件のうち 1 件で、同じ実行の中の仕上げの照合が判定を付けた。第5波（24 コンペと、古い insight 6 件の確かめ直し）のサブエージェントのトークンは約 793 万で、1コンペ約 33 万（76 体、124 分）。4 コンペで未照合が 18 件残った。第4波（24 コンペ）のサブエージェントのトークンは約 730 万で、1コンペ約 30 万（72 体、131 分、やり直しなし）。第3波は、最初の実行が約 739 万、中継に拒否された照合のやり直しが約 527 万、未照合の仕上げ（20 コンペ、うち第3波は 14）が約 350 万。照合の予算は、12 回の取得では 24 コンペ中 13 で未照合が残り、16 回に上げた第4波では 1 件（1 コンペ）、第5波では 11 件（3 コンペ）だった。第5波の 2 体は、同じページの読み直しと1つのリポジトリのファイルに 4〜6 回を使っていた。照合の指示書に、取得の前に読むページを並べ、まだ読んでいないページを先にすること、と足した。調査者の取得の呼び出しは、記録で数えると 14〜25 回（中央値 19）で、24 体中 21 体が、指示書の目安の 16 回を超えていた（報告したのは 13 体）。目安を 16〜20 回、上限を 24 回にし、呼び出しの数を報告させることにした。第6波で、ワークフローに「未照合が残ったレコードだけ、仕上げの照合を1体足す」段と、報告の「取得の呼び出しの数」と「直さずに残した点」の欄を足した。第6波の調査者の取得は 19〜23 回（上限 24）、照合者は 14〜17 回（2 体が上限の 16 を 1 回超え、報告した）。報告の数と記録の数は 50 体中 45 体で合った
- [ ] kaggle_kb: 中継（`r.jina.ai`）を使うエージェントを、同時に何体まで動かせるかは測っていない。8 体で動かした第3波は、43 分後から約 40 分のあいだ HTTP 403 で拒否された（第2波は同じ 8 体で起きていない）。4 体までにした 5 回の実行（69 分、34 分、第4波の 131 分、第5波の 124 分、第6波の 133 分）では、拒否の報告は 0 件（第6波の中継の呼び出しは 775 回で、直接の取得を断ったサイトのページを中継に通した呼び出しは 0 回。第4波の中継の呼び出しは 734 回で、403 は 1 回。これは取得先の Medium の拒否。第5波は 763 回で、Kaggle 以外のページを中継に通した呼び出しは 0 回）。ワークフローには、3 体続けて拒否を報告したら残りを止める仕組みを入れた
- [ ] kaggle_kb: 未照合の insight が 10 件ある（3 コンペ。`python3 tools/kaggle_kb.py sql "select id from insights where verdict = 'not checked'"`）。`stanford-ribonanza-rna-folding` の 7 件（次の項）と、前からの 3 件 `orbit-wars/i3`、`orbit-wars/i7`、`biohub-cell-tracking-during-development/i3`（足りないページは照合ファイルの注）。第5波で取得の上限に当たった 11 件（`open-problems-multimodal` 6、`humpback-whale-identification` 4、`image-matching-challenge-2024` 1）は、仕上げの照合を 2 回まわして、すべて判定が付いた。`mitsui-commodity-prediction-challenge/i6` は `unverifiable`（3 位についての記述の出典が読めなかった）
- [ ] kaggle_kb: `stanford-ribonanza-rna-folding` の照合は、照合者（Opus）の応答をモデルの安全分類器が止めたので、行っていない（3 位の writeup を読んだ直後。照合ファイルは無く、insight 7 件はすべて未照合。定石の指示書は未照合の insight の引用を認めていないが、`validate` はそれを止めないので、受け入れの `sql` で確かめる）。別のモデルや別の手段でのやり直しはしていない。利用者が 2026-12-29 に、未照合の印を付けたままレコードを残すと決めた。仕上げの実行に紛れ込まないよう `queue/blocked.jsonl` に載せ、照合の指示書の最初の手順でこの一覧を見るようにした（`queue` の表では `status` が `recorded`、`blocked_reason` に理由）。照合者が直さずに報告した 2 点は `docs/kaggle_kb_followups.md` にある。第6波では `cafa-6-protein-function-prediction` の照合者の応答が 1 回、同じ分類器に止められたが、システムが続行させ、照合は 7 件とも終わった（`docs/kaggle_kb.md` の「既知の限界」）
- [ ] kaggle_kb: 判定が、読んだページより多くを言っている insight がある。照合の注を語で拾うと（注を1件ずつ読んではいない）、655 件のうち 120 件の注に「読み直していない」とあり、大半は判定の対象外の `field_did` の話。読み直していない部分に数値があるのは約 25 件で、うち少なくとも 3 件は `supported`（`icr-identify-age-related-conditions/i4`・`i5`、`lish-moa/i1`。`impact` にある順位表の値や金メダルの境界）。点検者（Codex）は別の言い回しも拾って `supported` を 5 件とした（`cassava-leaf-disease-classification/i3` は rank 28 と README の値を読み直していない。`eedi-mining-misconceptions-in-mathematics/i3` は以前の照合が読んでいる）。`partial` で注に書いてあるものは、指示書の決まりどおりの状態。記録の点検（Codex）が見つけた 2 件（`MABe-mouse-behavior-detection/i7`、`h-and-m-personalized-fashion-recommendations/i4`）と合わせた 5 件は、第5波と一緒に確かめ直した。`icr` の 2 件と `lish-moa/i1` は順位表を読んで数値が合い、`supported` のまま。`MABe/i7` は順位表と 2 位の writeup で数値が合い、`partial` のまま。`h-and-m/i4` は、出典（Zhihu）が取得を断るので 0.0217〜0.0231 の範囲を insight から外し、残りを読み直して `supported` になった。`cassava-leaf-disease-classification/i3` は確かめ直していない。残りの約 20 件（`partial` で、注に書いてあるもの）も確かめ直していない。照合の指示書の決まりは、チームのページに無い数値は載っているページを読む、読まなければ判定は `partial` まで、とした（「`impact` から外す」と書いた版は約 20 分で取り下げた。その版を読んだ第5波の照合者 3 体と確かめ直し 5 体の訂正を調べ、読めないページの数値を外したのは `h-and-m/i4` の 1 件だけだった）
- [ ] kaggle_kb: `open-problems-multimodal/i1` の `supported` は、2 位、6 位、7 位について、判定を残さなかった前の照合者の報告に頼っている（照合ファイルにその 3 チームの引用が無い。記録の点検で分かった）。照合者に読み直させる必要がある。照合の指示書は、照合ファイルに引用が無い読みを数えないように直した
- [ ] kaggle_kb: エージェントへの上限と禁止は、指示だけで、仕組みでは止めていない。第6波では照合者 2 体が取得の上限（16 回）を 1 回超え、5 体が回数を数え違えた。定石の更新では配置役 3 体が、認めていないインラインの Python を実行した（`taxonomy.json` を読むだけ）。調査者 3 体は、一覧の外の writeup を探す手順を飛ばして `PASS` と報告した（`google-universal-image-embedding`、`halite`、`tensorflow2-question-answering`。`docs/kaggle_kb_followups.md` の末尾）。この 3 体は調査者が自分で書いた分で、記録にある取得先の URL から数え直すと、discussion の一覧を一度も取得していない調査者は第6波で 8 体、6 回の調査の実行を合わせて 136 体のうち 66 体だった（同じ文書の追記と、`logs/Log_2026-12-29.md` の表）。第7波から、省いたら `ISSUES` と報告するよう指示書と報告の欄を変えた（コミット `7df6b92`。これも指示で、仕組みでは止めていない）。どれも記録の監査か報告の読み直しで見つけたもので、実行中には止まらない
- [ ] kaggle_kb: `queue/blocked.jsonl` が無いと、止めたコンペが `queue` の候補に戻る（終了コード 0）。ファイルが読めないときと、行が壊れているときは止まる。不正なレコードがあるときの `build-db` は、前のファイルを、一部を欠いたファイルで置き換えてから終了コード 1 を返す（欠けたものは `skipped_files` に入る）
- [ ] kaggle_kb: 判定が `partial` の insight（674 件）は、照合者が文面を直したあと、別のモデルが確かめていない（最初の 22 コンペで測ると、`partial` 101 件のうち 98 件で文面が変わり、3 件は変わっていない）。最初の 306 件の照合は、主張ごとにチームのページを選ぶ規則を入れる前の指示書で行った
- [ ] kaggle_kb: 要約の突き合わせで直せなかった記述の一覧に 258 件が載っている（`docs/kaggle_kb_followups.md`。載せたときの数で、あとで直ったものも消していないので、残っている件数ではない。最初の 45 コンペで 89 件、第3波のやり直しと仕上げで 51 件、第4波で 40 件、第5波で 41 件、その仕上げの照合で 4 件、第6波で 33 件）。第6波の 4 件は、突き合わせ役が触れない欄（`survey.limitations` と `sources` の注）にあり、レコードの中の記述だけで決まるので、保守者が直した（一覧には残してある）。照合者の報告にあった同じ種類の 1 件（`tensorflow2-question-answering` の `survey.limitations`）も、点検者の指摘で直した。第4波までの 180 件のうち 24 件は、insight の文面そのものが照合の注と食い違うという指摘で、突き合わせ役は insight を直せないので残っている（照合者が直して封をし直す必要がある。第5波の分は数えていない）。この状態を作らないよう、照合の指示書に、判定の対象外の欄もページと食い違えば直す、と足した。突き合わせそのものは誰も確かめていない。照合の指示書を直したあとも、照合者が直し残した要約が見つかるので（1 レコードあたり、第3波のやり直しで約 2.2 か所、第4波で約 4.3 か所、第5波で約 3.6 か所、第6波で約 6.7 か所。第6波の数は、言い過ぎを狭めた 102 か所を含む）、突き合わせの段は省けない
- [ ] kaggle_kb: 照合者が直さずに報告した点が、第5波で 28 件（13 コンペ）、その仕上げの照合で 21 件（3 コンペ）、第6波で 117 件（24 コンペ）ある（同じ文書）。第6波で増えたのは、報告に専用の欄を作って全員に書かせたためと見ている（推測）。第6波の 1 件（`nfl-health-and-safety-helmet-assignment` の順位表の値）は、私が順位表を読んで合うことを確かめた。以下は第5波の 28 件について。大半はページを読んだうえでの指摘で、2 件は「確かめていない」という断り、1 件はあとの突き合わせで直った。記録の点検（Codex）が第5波のレコード 2 件を読んで挙げ、出典を読まないと決まらない 4 点も、同じ文書にある。点検者が読んだ 2 件とも、要約が insight より多くを言っている箇所があった（レコードの中で決まる 5 か所は直した）。第5波の残りの 22 件のうち、私が通して読んだのは 1 件だけで、別の系統のモデルは読んでいない
- [ ] kaggle_kb: データベース化（`sql`・`build-db`・`heuristics`）で、直さずに残したもの（`docs/kaggle_kb.md` の「この版に入れていないもの」）。巨大な値1つを作る文と、長い値を1行に並べる文は、SQLite が作り終えてから断る（測定で最大 2.7 GB と 2.9 GB）。`build-db` を同時に2つ動かすと、あとに終わったほうが残る。`queue` は 4,300 桁を超える順位で例外になる（`priority()` の `int()`、元からある）。Windows では動かしていない。Linux は PR の CI で確かめる
- [ ] kaggle_kb: 定石（pattern）142 件の文面は、確認者（Opus）が最後に狭めたものが多い（作り直しでは 97 件中 87 件、第4波のあとの更新では 80 件中 55 件、第5波・第6波のあとの更新では 114 件中 74 件）。第5波・第6波のあとの更新で新設か変更した 106 件は、3人目（Codex）が読んで 57 件の 89 か所を挙げ、私が全部読んで 87 か所を狭めた（`docs/guardrail_audit/third_reader_codex_patterns_waves5_6.json`。9 か所は置き換えの文を書き直し、2 か所は採らなかった）。指摘の割合は前回より下がっていない（前回は 77 件で 34 か所）。今回は読み手への指示も広げたので同じ条件の比較ではないが、更新の前に指示書へ足した「言い過ぎの 6 つの型」が効いたとは言えない。指摘で多かったのは、insight にある条件や測った設定を落とした文だった。第4波のあとの更新で足すか変えた文（77 件）は、3人目（Codex）が insight と照合の注に突き合わせて読み、27 件の 34 か所を狭めた（`docs/guardrail_audit/third_reader_codex_patterns_wave4.json`）。その前の作り直しで書かれた 103 件の本文も同じように読ませ、73 件の 139 か所を狭めた（`docs/guardrail_audit/third_reader_codex_patterns_older_text.json`）。狭めたあとの文面は、3 回とも私が読んだだけで、別の読み手は見ていない。私が通して読んだ定石は 3 件（今回は `set-the-threshold-as-a-share-of-the-test-predictions` を、引用先の insight 10 件と突き合わせた）。ほかに、第4波のあとに変わった `statement` 49 件と新設 12 件、今回変わった 7 件と新設 27 件の `statement` を読んだ。根拠のコンペが 0 の定石が 2 件、1 の定石が 2 件ある（外部の出典に基づく。第4波のあとは 4 件と 7 件だった）。似た定石の組（事前学習の重みの選び方の 2 件、蒸留の 2 件）は、中身を突き合わせていない。`calibrate-trust-in-the-public-leaderboard` は、定石に入っている 140 コンペのうち 90 を引用していて（第4波までは 93 のうち 65）、状況を絞る規則になっていない。条件ごとに分ける必要がある（定石の作り直しになるので、していない）。定石そのものの外部の根拠（年次レポートなど）は照合していない
- [ ] kaggle_kb: どの定石にも引用されていない insight が 91 件ある（2026-12-29 の第6波までの 991 件のうち）。80 件は照合済みで、1 コンペだけが示す規則か、書き手が当てはまる定石を見つけなかったもの、確認者が引用を外したもの。10 件は未照合、1 件は `unverifiable` で、引用できない。定石は 2 波ごとに更新する（第5波と第6波の分は 2026-12-29 に更新した）。カテゴリのグループごとに 1 体が配置するので、別のグループにある 2 つの insight が同じ新しい規則を示していても、出会わない。`python3 tools/kaggle_kb.py sql "select id, title from insights where id not in (select insight_id from pattern_insights)"` で出せる
- [ ] kaggle_kb: 分類（`taxonomy.json`）が合わないという調査エージェントの報告が、第4波で 42 件（17 コンペ）、第5波で 49 件（20 コンペ）、第6波で 45 件（17 コンペ）ある（`logs/kaggle_kb_taxonomy_gaps_2026-12-29.tsv`）。第6波で 2 コンペが挙げたのは、対戦のレーティングで順位が決まり固定のテストが無い（`halite`、`lux-ai-season-3`）、学習データが配られない（`llm-prompt-recovery`、`google-universal-image-embedding`）、Kaggle のデータセットのページを指す `source_kinds` の値が無い（`godaddy-microbusiness-density-forecasting`、`hpa-single-cell-image-classification`）の 3 つ。手順が通らなかったという報告は、第6波で 144 行（24 コンペ。`logs/kaggle_kb_recipe_problems_2026-12-29.tsv`）あり、読んで分類することはしていない。第5波でも、学習に無いクラスを答える問題（open-set）と、学習より長い系列がテストにある場合が挙がった。足りない値の数ではない。1 行に複数の提案があるものや、既存の値の定義が合わないという指摘が混じる（例: `ariel-data-challenge-2024` は「順位表のほうが検証として確かだった」を `robust_validation` に入れた）。2 コンペ以上が挙げたのは、学習データに無いクラスや組み合わせがテストにある（open-set）、テストのラベルが学習と別の手順で作られている、ラベルの作り方の欠陥や外部の出典から逆算できる、分布そのものを予測する回帰、分布外の検出。第1〜3波の報告は、リポジトリに残していない。分類は直していない
- [ ] kaggle_kb: 定石の `supporting_insights` は、規則を支える insight と、規則が効かなかった反例を同じ一覧に入れている。区別は `applies_when` の文面にしか無い。`heuristics` の `competitions`（根拠のコンペの数）は反例も数える。反例の数は数えていない。分けるにはスキーマの変更が要る
- [ ] kaggle_kb: `validate` は、定石が引用する insight の判定が `supported` か `partial` であることと、本文が名指しする insight が `supporting_insights` に入っていることを確かめない。どちらも `sql` で確かめられ、いまは満たしている（検査の文は `PATTERN_BRIEF.md` の受け入れの手順）。後者は 2026-12-29 に 38 組が欠けていて、足した。照合をやり直して判定が変わると黙って崩れる
- [ ] kaggle_kb: 照合の判定は `winners_did`・`impact`・`ranks` だけを扱う。`field_did`（上位以外が何をしたか）と `title` を扱う判定の欄は無い。第5波の `supported` 48 件のうち 20 件は、注に「読んでいないページがある」と書いてあり、題名に掛かるものが 2 件ある（`docs/kaggle_kb.md` の「既知の限界」）。第6波の `supported` 54 件では 13 件で、どれも `field_did` の側の断りだった（題名に掛かるかは確かめていない）
- [ ] kaggle_kb: `stats` は未照合の insight の件数を出さない。「照合したコンペ」は照合ファイルがあるコンペの数（140）で、全 insight を照合し終えたコンペ（138）ではない。未照合は `sql "select slug, count(*) from insights where verdict = 'not checked' group by slug"` で出る。道具は直していない（コードの変更。テストとレビューが要る）
- [ ] kaggle_kb: 照合ファイルの日付（`date`）はファイルに 1 つで、判定ごとには無い。insight を 1 件だけ確かめ直すと合わなくなる。`icr-identify-age-related-conditions` と `lish-moa` は 2026-12-29 になり、確かめ直していない 11 件も 29 日に見える。`MABe-mouse-behavior-detection` は、i7 を 29 日に確かめ直したが 28 日のまま（`corrections` の行に日付がある）。`sql` の `verdict_date` も同じ値になる。直すにはスキーマの変更が要る

## 実装予定

### 実機で確認すること（実装した環境ではネットワークと一部ライブラリが使えなかった）

- [ ] `make uv-setup` → `make lock` で `uv.lock` を作ってコミット（Python 3.13 で解決できなければ `.python-version` を 3.12 に戻す）
- [ ] `make check` と `make sample`（Hydra と wandb を通した実行。`tests/test_sample_experiment.py` の結合テストが skip されずに通ること）
- [ ] `make image-check` → `make build`（イメージ `v174` の存在、`uv pip install --system` が通ること）
- [x] Claude Code を起動し、セッション開始時の状態表示・`input/` への編集の拒否・提出コマンド前の確認が働くこと（macOS・Claude Code 2.1.355 のヘッドレス実行で確認。`docs/guardrail_audit.md` の実験4）
- [ ] 対話画面で、確認のダイアログが出て、承認すると実行されること（ヘッドレスでは「実行しない」になることだけ確認した）
- [ ] `bypassPermissions` のモードで、フックの ask がどう扱われるか（このマシンでは bypass に入れず未測定。`docs/guardrail_audit.md` の実験1）
- [x] `/review4` を1回実行し、`reviewers.env` のモデル名が通ること（macOS で Claude 2 モデルと Codex 2 モデルが結果を返した。CodeRabbit は `cr` が未インストールで未実行）
- [ ] `/doctor prompt-audit` で指示ファイルの矛盾と古い記述を確認
- [ ] `~/.claude/skills/review4` が残っていれば消すか別名にする（personal 側が優先されるため。`tools/setup_agent_skills.sh status`）
- [x] GitHub Actions の CI が通ること（PR 16 の最初の実行で確認。ubuntu、Python 3.13、ruff 0.16.9 で、lint 通過、テスト 2041 件通過・1 件 skip、評価器の検査は正常終了。Actions の実行 52285446144）
- [ ] `.claude/hooks/guard_bash.py` の `_py_text` に残る古い Python 向けの分岐（`getattr(node, "s", None)`）を消す。Python 3.12 と 3.13 で非推奨の警告を出す（上の CI のログは警告 11,970 件で、表示された分はこの行）。3.14 にはこの属性が無く、返す値はどちらも同じ。元のブランチからある行で、今回は触っていない
- [ ] 実コンペで: `kaggle competitions submission-limits`・`submissions --format json`・`submit` の出力を `tools/submit.py` と `tools/check_submission.py` が読めること
- [ ] 実コンペで: `submissions --page-size 100` が通ること（通らなければ既定の件数で取り直す作りにしてある）、Dataset / ノートブック送信時の成功の文言が `tools/_kaggle.py` の `push_outcome()` と合っていること
- [x] macOS で: `tools/run_bg.sh stop` が子プロセスごと止めること、TERM で止まらないジョブが 10 秒後に強制終了されること（macOS の bash 3.2.57 でテストが通る。同名ジョブの拒否が落ちていたのは、全角文字の隣の変数名の読み違いで、修正済み）
- [x] macOS で: 提出台帳のロック（フォルダへの `flock`）が働くこと（macOS でテストが通る）
- [ ] Hydra で学習した run の `config.yaml` と、`kernel/inference.py` が表示する設定が一致すること。学習の記録が無い run の yaml の読み直しは、本物の Hydra と突き合わせていない
- [ ] Claude Code で: Bash のガードが日常のコマンドで止めすぎないこと。止めすぎたコマンドは `tests/test_guard_bash.py` の PASS に足してから直す（コマンド集の「通すべき」コマンドは通る。うち実装を見ずに書いたものは 110 件。実際の作業での確認はまだ）
- [ ] CodeRabbit を含めた `/review4` でのレビュー（Claude 2 モデルと Codex 2 モデルでのレビューは、ガードレールの修正に対して3回、kaggle_kb に対して2回行った。記録は `docs/guardrail_audit/`）

### 見送り・未着手

- [ ] PyTorch の CUDA 系列を `[tool.uv.sources]` と専用 index で固定する（GPU 環境に合わせて決める。P5 の残り）
- [ ] CV と LB の相関図を自動で描くツール（いまは `/kaggle-error-analysis` の手順で都度描く。P9 の残り）
- [ ] リポジトリを wheel にして持ち込む経路（いまは Dataset（zip）だけ。P12 の残り）
- [ ] アンサンブルの負の重み・順位平均・幾何平均
- [ ] Bash のガードで追っていないもの: ファイルに書かれたスクリプトの中身、`git merge` / `pull` / `rebase` / `stash pop`、find の `-maxdepth`（`docs/agentic_kaggle.md` の「シェルコマンドの判定」）
- [ ] Codex 用にスキルを `.agents/skills/` へ同期する仕組み（いまは `AGENTS.md` の表から SKILL.md を読む）
- [ ] 終了済みコンペ1つでの通し検証（データ配置から提出ファイル生成まで）
- [ ] kaggle_kb のデータベース化で入れていないもの: `.sqlite` のコミット、全文検索の索引（`search` が順位付けをしている）、GitHub で読むための Markdown の一覧、CI からのデータベースの配布、別のレコードとして書き起こした経験則（定石と insight の `transfer` をビューにまとめる形にした）
- [ ] P1（個人情報と個人設定を外す）は見送り: 個人で使うテンプレートなので残す
- [ ] `--mark keep` に、監査エージェント（`score-skeptic`）の判定の記録を求める。いまは文章の手順だけ
- [ ] アンサンブルのメンバー選びと名前のやり直しによる過学習（`--min-delta` の既定が 0）
- [ ] `competition.toml` の `[validation]` は凍結の対象外（編集時の確認だけ）。台帳の行は、実行のフォルダが消えても以前の「比較可能」のまま残る
- [ ] 自律ループ: `python -m experiments…` や `run_bg.sh start` を直接呼ぶと上限の検査を通らない。時間切れになっても実行中のジョブは止めない
- [ ] スキーマ 4 より前の成果物（`submission.sha256`・`cv.target_dtype`・`oof.sha256` の無い `results.json`）は比較対象外になり、提出もできない（学習し直す）。スキーマ 5 より前の成果物は、`[validation]` に条件を書くと比較対象外になり、`test_pred.csv` のハッシュが無いのでアンサンブルにも混ぜられない。提出のロックは作業ツリーごと（別の作業ツリーからの同時提出は直列にならない）
- [ ] 正解の指紋は float32 に丸めて比べる（float32 と float64 で保存した同じ正解を1つの系列にするため）。丸めの範囲に収まる違いは、台帳の系列を分けない（`docs/agentic_kaggle.md` に明記）。アンサンブルは、同じ型の正解を厳密に比べるので、この違いを通さない
- [ ] アンサンブルの nested CV は、他の fold の OOF を作ったベースモデルが外側 fold の正解を見ている。合成データで測ると、性質の違う5メンバー・500 行以上では RMSE の 0.13% 以下だが、100 行に 1 近傍を 16 個混ぜると 3.6% 良く出た（`docs/guardrail_audit.md` の実験6）。分類・ほかの指標・グループや時刻の分割・実データでは未測定
- [ ] MCP で Codex を呼ぶ前のフックは、代役の MCP サーバーをつないだ実際のセッションで確かめた（`docs/guardrail_audit.md` の実験4）。本物の Codex の MCP サーバーでは未確認
- [ ] Bash のガードで追っていないもの（追加分）: Python の中で `os.environ` に書く上書き変数、`git -c alias.x='!kaggle …'`、`hf cp` / `hf sync`、`~/.claude/settings.json`、codex がファイルから読む依頼文、大文字小文字の違うコマンド名
- [ ] kaggle_kb: Meta Kaggle（フォーラム全文の公式データ）からの取り込み。引用を原文と機械的に照合できるようになる（この環境では `curl` が禁止で未着手）

### レビューの指摘のうち、直さずに残したもの（1件ごとの状態は `docs/guardrail_audit/findings_status_*.tsv`）

- [ ] ノートブック提出の `--run` が、その版のノートブックで実際に使われた実行かは確かめていない。以前の台帳の行と組み合わせが違うときに警告するだけで、最初の提出では何も出ない（R1-25）
- [ ] `[validation]` に `strategy` だけを書き、`time_column` を空にすると、未来の行で学習した実行も通る（R1-02）
- [ ] 同じ時刻の行が、学習側と検証側に分かれることがある（`utils/folds.py` の意図した挙動）（R1-39）
- [ ] 自律ループの開始と提出は、同じロックを使わない。提出の最後の確認のあとにループが始まると、その提出は送られる（R2-23）
- [ ] `docs/results.tsv` は LB の出所を持たない。台帳の行が採点し直された、コンペ名が空、行が消えた、のどれかだと、別のコンペの LB が残る。別のコンペの LB と偶然同じ値の、手で入れた LB は消える（R2-27、G3-14）
- [ ] CI の凍結の検査は、push のとき直前のコミットと比べる。main に直接 push された改変は、その push の CI だけが落ち、次の push からは通る。main への直接の push はブランチの保護で止める（G3-16）。`.github/workflows/ci.yml` の変更は、実際の GitHub Actions では流していない
- [ ] 3回目のレビューのあとの修正（`04df60b`、`28b6f12`）は、テストと実機セッションの確認だけで、別のモデルのレビューを受けていない。レビューは回を重ねるごとに狭い指摘になったが、毎回新しい指摘が出ている
- [ ] `tools/collect_results.py` は評価器の一部なので、表示だけを変えても系列が変わる（R1-33）
- [ ] review4 の Claude レビュアーは、`Bash`・`Edit`・`Write`・`NotebookEdit` だけを外して起動する。利用者が許可済みの MCP ツールは使える状態のまま（R1-32）
- [ ] `results.json` は封印していない。CV・OOF・提出ファイルは記録と突き合わせるが、記録そのものを手で書き換えた場合は見破れない

## 実装完了

### ガードレールの監査と修正（2026-12-28、記録は `docs/guardrail_audit.md`）

- [x] フック: 落ちたら止める（`onFailure: block`）。ガード自身・提出台帳・上限を実装するツールを Bash と編集の両方から守る。未知の kaggle サブコマンド、引用符なしヒアドキュメント、深い入れ子、壊れた入力、Hugging Face へのアップロード、大文字小文字違いのパスを確認する
- [x] 評価: 凍結後の新しい fold 表を止める。台帳の CV を OOF から計算し直す。`[validation]` で分割方式を強制する。凍結の対象を増やす
- [x] 提出: `--kernel` に `--run` を必須化。提出ファイルを run のハッシュと照合。最後の1枠は `--use-last-slot`。`make lb` が台帳に無い提出を補う
- [x] 自律ループ: 試行回数・経過時間・評価器の凍結を `tools/loop_guard.py` が強制。ループ中は送信を拒否
- [x] macOS: bash 3.2 で落ちる書き方を修正。セッション開始時の実行中ジョブの判定を修正
- [x] CI に評価器の検証（`evaluator_lock verify`）を足した
- [x] 4モデルのレビュー2回の指摘を修正（1回目の分は `5548fcc`〜`37e620b`、2回目の分は `de4eaf3`〜`7f7a73a`）。`--allow-partial` で外せる理由を「debug 実行」と「一部の fold だけ」に限った。成果物のスキーマを 4 に上げ、OOF のハッシュを記録する
- [x] 提出: 壊れた `results.json` は、例外で落ちずに理由を表示して止まる（設計文書の点検で見つけた）

### 過去の上位解法データベース kaggle_kb（2026-12-27〜28）

- [x] スキーマ（`survey/kaggle_kb/taxonomy.json`）、検証・検索 CLI（`tools/kaggle_kb.py`）、テスト、調査・照合・定石の指示書
- [x] コンペの一覧 729 件（調査キュー）、45 コンペのレコード（解法 534、insight 316）、定石 59 件。全 45 コンペの insight を出典と照合（支持 90、細部を訂正 216、未照合 10、出典に無い主張 0）
- [x] スキル `/kaggle-kb` と、`/kaggle-kickoff`・`/kaggle-research`・`/kaggle-retro` からの導線
- [x] 第3波の 24 コンペ（2021〜2026 年から各 4 件）。全体で 69 コンペ、解法 817、insight 492。insight のうち 489 件を出典と照合した（支持 142、細部を訂正 347、未照合 3、出典に無い主張 0）
- [x] 定石の作り直し（`PATTERN_BRIEF.md` のモード B、Fable が書き Opus が確かめた）: 59 件から 103 件。定石が引用する insight は 32 件から 436 件、引用されたコンペは 6 から 69。引用はすべて照合済みの insight
- [x] 第4波の 24 コンペ（2019〜2026 年から各 3 件）。全体で 93 コンペ、解法 1,082、insight 659。insight のうち 655 件を出典と照合した（支持 201、細部を訂正 454、未照合 4、出典に無い主張 0）
- [x] 第5波の 24 コンペ（2019〜2026 年から各 3 件）。全体で 117 コンペ、解法 1,373、insight 829。insight のうち 808 件を出典と照合した（支持 250、細部を訂正 558、未照合 21、出典に無い主張 0）
- [x] 第4波のあとの定石の更新（`PATTERN_BRIEF.md` のモード C、Fable が書き Opus が確かめた）: 103 件から 115 件。定石が引用する insight は 436 件から 597 件（659 件中）、引用されたコンペは 69 から 93（全部）。引用はすべて照合済みの insight（支持 188、細部を訂正 409）。前からあった引用は 1 件も外れていない
- [x] 第5波の未照合 11 件の仕上げの照合（3 コンペ。2 回の実行で、支持 2、細部を訂正 9）
- [x] 第7波の 24 コンペ（一覧に writeup が 10 以上ある本戦から、年ごとに writeup の多い 3 件）。全体で 165 コンペ、解法 1,933、insight 1,153。第7波の insight 162 件はすべて出典と照合した（支持 58、一部支持 104）。調査者 24 体は全員が 3 つの探し方を試した。突き合わせが残した 43 件と、照合者が直さずに報告した 131 件は `docs/kaggle_kb_followups.md`。詳細は `logs/Log_2026-12-30.md`。
- [x] 第8波の 24 コンペ（一覧に writeup が 10 以上ある本戦の残り 23 件と、次の層の先頭 1 件）。全体で 189 コンペ、解法 2,199、insight 1,313。第8波の insight 160 件はすべて出典と照合した（支持 61、一部支持 98、確認不能 1）。調査者 24 体は全員が 3 つの探し方を試した。突き合わせが残した 45 件と、照合者が直さずに報告した 124 件は `docs/kaggle_kb_followups.md`。詳細は `logs/Log_2026-12-30.md`。
- [x] 第7波・第8波のあとの定石の更新（モード C、Fable 11 体が書き Opus 11 体が確かめた）: 142 件から 173 件（新設 31、変更 91）。定石が引用する insight は 900 件から 1,189 件（照合済み 1,301 件中）、引用されたコンペは 189 のうち 188。引用はすべて照合済みの insight（支持 384、一部支持 805）。前からあった引用は 1 件も外れていない。別の系統の読み手（Codex）の指摘 78 か所（62 件）は、すべて反映した（17 か所は保守者が文を書き直した）。詳細は `logs/Log_2026-12-30.md`。
- [x] 第9波の 24 コンペ（一覧に writeup が 5〜9 ある本戦から、writeup、年、チーム数の多い順）。全体で 213 コンペ、解法 2,455、insight 1,475。第9波の insight 162 件はすべて出典と照合した（支持 50、一部支持 111、確認不能 1）。調査者 24 体は全員が 3 つの探し方を試し、3 体は読めた範囲が基準に届かず `ISSUES` と報告した。突き合わせが残した 53 件と、照合者が直さずに報告した 126 件は `docs/kaggle_kb_followups.md`。詳細は `logs/Log_2026-12-30.md`。
- [x] 第9波のあとの定石の更新（モード C、Fable 11 体が書き Opus 11 体が確かめた）: 173 件から 198 件（新設 25、変更 76）。定石が引用する insight は 1,189 件から 1,361 件（照合済み 1,462 件中）、引用されたコンペは 213 のうち 212。引用はすべて照合済みの insight（支持 438、一部支持 923）。前からあった引用は 1 件も外れていない。別の系統の読み手（Codex）の指摘 47 か所（33 件）は、すべて反映した（8 か所は保守者が文を書き直した）。渡した 273 件のうち 101 件は、どの定石にも入っていない。詳細は `logs/Log_2026-12-30.md`。
- [x] 第10波の 24 コンペ（一覧に writeup が 5〜9 ある本戦の続き、実行 `wf_d88de880-ff2`）。全体で 237 コンペ、insight 1,633。第10波の insight 158 件のうち 150 件を出典と照合した（支持 59、一部支持 91、確認不能 0）。`leash-BELKA` の 8 件は未照合で、照合者の応答をモデルの安全フィルタが止めた。やり直さず、`queue/blocked.jsonl` に載せた。調査者 24 体は全員が 3 つの探し方を試し、5 体は下位との対比の解説が基準（2 件）に届かず `ISSUES` と報告した。突き合わせが残した 51 件と、照合者が直さずに報告した 91 件は `docs/kaggle_kb_followups.md` にある。レコードのコミットは `54a36ff`
- [x] 第6波の 24 コンペ（2019〜2026 年から各 3 件。一覧の年で数えた。レコードの年では 2025 年が 2 件、2026 年が 4 件）。全体で 141 コンペ、解法 1,661、insight 991。insight のうち 981 件を出典と照合した（支持 306、細部を訂正 674、`unverifiable`（出典が読めなかった）1、未照合 10、出典に無い主張 0）
- [x] 第5波・第6波のあとの定石の更新（モード C、Fable 11 体が書き Opus 11 体が確かめた）: 115 件から 142 件（新設 27、変更 79）。定石が引用する insight は 598 件から 900 件（991 件中）、引用されたコンペは 141 のうち 140。引用はすべて照合済みの insight（支持 285、細部を訂正 615）。前からあった引用は 1 件も外れていない
- [x] 仕上げの照合と要約の突き合わせの手順を、照合の指示書（`VERIFY_BRIEF.md`）に 2 節として書いた（それまではワークフローのスクリプトの中にしか無かった）
- [x] データベースとして引く: `sql`（JSON から毎回組み立てた SQLite に、読むだけの文を1つ流す）、`build-db`（同じ内容を `.sqlite` に書き出す）、経験則のビュー `heuristics`（定石と、insight の `transfer`）。保存しているのは JSON だけで、`.sqlite` はコミットしない。4モデルのレビューを3回かけた（指摘 48 件。1件ごとの状態は `docs/guardrail_audit/findings_status_kb_db.tsv`）

### ブラッシュアップ（2026-12、Issue 2〜14）

- [x] P2: スキルを同梱（Kaggle 用 12 本 + review4）。review4 は自分のフォルダのスクリプトを起動。`.mcp.json` に deepwiki。Discussion / Writeup スキルと nstack / pstack は `tools/setup_agent_skills.sh` で導入
- [x] P3: レビュアーのモデルと推論の深さを `reviewers.env` の1か所に。標準エラーを `logs/review4/` に保存。Codex は名前が通らなければ既定モデルへ切り替え（スキル名は `review4` のまま）
- [x] P4: `kaggle`・`kagglehub` を依存に追加。`tools/check_submission.py` を CLI の JSON 出力を読む形に書き直し。`compose.cpu.yaml` の `--config` を削除。Jupyter のポートを 127.0.0.1 に束縛
- [x] P5: イメージのタグを `KAGGLE_IMAGE_TAG`（既定 v174）で1か所管理。`.python-version` を 3.13 に
- [x] P6: ruff のルール選択、pytest、GitHub Actions、編集後の整形フック。`uv.lock` を ignore から外した（生成は未実施）
- [x] P7: 共通ルールを `AGENTS.md` に、Claude Code 固有を `CLAUDE.md`（`@AGENTS.md` を読み込む）に分離。命名規則と構成は `AGENTS.md` の1か所に
- [x] P8: サンプル実験を動く最小パイプラインに（seed、共有 fold、指標、OOF、テスト予測、提出ファイルの検査）。共通の流れは `utils/runner.py`
- [x] P9: `results.json` と OOF を実行ごとに保存。`make results` が `docs/results.tsv` と `docs/experiments.md` の表を生成（CV・LB・Gap）
- [x] P10: ML コンペ用のレビュー観点を `AGENTS.md` の「Code Review Rules」に置き、review4 と Codex が共用
- [x] P11: コンペの事実を `competition/competition.toml`、失敗の記録を `docs/anti_patterns.md`、仮説を `docs/hypotheses.md` に分離（提案の `constraints.md` は機械可読の TOML に変更）
- [x] P12: `kernel/`（推論スクリプトと metadata の雛形）、`tools/push_kaggle.py`、`make push-code` / `push-kernel` / `submit`（提案の `kaggle/` は、Python の `kaggle` パッケージと名前がぶつかるため `kernel/` に変更）
- [x] P13: `tools/run_bg.sh`（`EXIT=` の記録）と `make train`。提出・アップロード・再凍結の前に確認が入るフック。書き込み系ツールは dry-run が既定（`git push` は個人設定の許可に従う）
- [x] P14: `/kaggle-autoloop`（上限つき、評価器は凍結、全試行を台帳に）。人とエージェントの分担を `KAGGLE_DIRECTION.md` に明記
- [x] 評価器の凍結（`make freeze` / `verify` / `refreeze`）、hill climbing アンサンブル、読み取り専用の監査エージェント（`leak-auditor`、`score-skeptic`）
- [x] 設計ドキュメント `docs/agentic_kaggle.md`
- [x] レビュー1回目の指摘（Critical 10 件、Warning 22 件）の修正と再発防止テスト。内容は `logs/Log_2026-12-28.md` の「レビュー（1回目）と修正」
- [x] レビュー2回目の指摘（Critical 8 件、Warning 20 件、提案 13 件）の修正と再発防止テスト。Bash のガードは字句解析から書き直した。内容は同じログの「レビュー（2回目）と修正」

### 以前の実装

- [x] survey/ ディレクトリ作成（papers/, discussion/ + README.md）
- [x] competition/ ディレクトリ作成（overview.md, related_competitions.md）
- [x] SESSION_NOTES.md テンプレートを exp000_sample に追加
- [x] Claude用サンプル実験 expA00_sample を作成
- [x] docs/experiments.md を知見集約機能付きに拡張
- [x] KAGGLE_DIRECTION.md を新規作成
- [x] CLAUDE.md に Kaggle ワークフローセクション追加
- [x] README.md に Quickstart・ディレクトリ構造更新
- [x] .gitignore に ML 固有ファイル追加
- [x] 検証（pytest, Hydra 動作確認）
- [x] `/review4` スキル作成（複数モデルの並列コードレビュー）
