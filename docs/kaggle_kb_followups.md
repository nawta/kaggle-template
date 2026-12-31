# kaggle_kb: 突き合わせで直せなかった記述

2026-12-28 に、45 件のレコードの要約と解法の説明を、照合で訂正された insight と突き合わせた（`docs/kaggle_kb.md` の「既知の限界」）。
下は、そのとき「食い違って見えるが、出典を読み直さないと正しい文が分からない」として残された記述の一覧。
突き合わせをしたエージェント（Opus）の報告をそのまま載せている。Web の取得はしていないので、どれも未確認。
次に出典を照合するときに、ここから拾う。

## ai-mathematical-olympiad-progress-prize-2

- solutions[r5].what_didnt_work: 'A custom AWQ calibration on Light-R1 samples beat the stock AWQ on AIME25 but not in submissions'. i1 says rank 5 made its own AWQ quantization, but neither the record nor the notes say whether the final submission used the custom or the stock weights. Left unchanged.
- insights i2 field_did (fenced, not edited): it says ranks 18 and 20 'forced code with prompt prefixes', but the i2 verifier note found no mention of prompt prefixes on the rank 20 page. The rank 20 solution fields do not repeat the claim.

## amex-default-prediction

- Insight i2 (fenced, not edited): its title and ranks [5, 13, 14] credit rank 13 with learning from the unlabeled test rows, but its own text and the verifier note only say rank 13 distilled from LightGBM out-of-fold predictions. The r13 stack lists pseudo-labeling with no detail, so whether rank 13 used test rows needs the source. what_separated_top now states only the out-of-fold distillation for rank 13.

## birdclef-2024

- what_separated_top: 'Ranks 4 and 5 reached gold without pseudo labels' was kept because it matches the title of i6 (verdict: supported), but the i6 check notes that the rank 5 page does not mention pseudo labels at all, so for rank 5 this is inferred from silence
- summary: 'No team found a local validation scheme that tracked the leaderboard' was kept because it matches the current title of i7, but only 10 write-ups were read, so 'no team' is wider than the sources shown

## birdclef-2025

- solutions[r13].key_points: the base model's '0.865 public' may only be 'LB' on the page. The verifier corrected the +0.003 gains from public to LB but says nothing about 0.865.
- solutions[r7].key_points: the parenthetical after 'Two tricks raised public and hurt private' lists BirdNET clip extraction as 'slightly helped private only', which contradicts the sentence. The i7 check counts two such tricks, but neither it nor the insights name the second one.

## cassava-leaf-disease-classification

- what_separated_top: 'teams that chose by CV or by a plain average kept gold-level private scores that public-leaderboard choosers left unselected' merges i2 and i4. Rank 37 left its average unselected in favour of a stacker, and that average also scored higher on public (0.9018 against 0.9014), so it was not a public-leaderboard choice. No check or correction covers this wording, so it was left as is.
- summary: 'almost every reasonable pipeline landed between 0.899 and 0.903 private' is broader than the i1 evidence note, where rank 10 says 'many solutions', and the bronze solutions read scored 0.8967 to 0.8987. No check narrowed it, and i2 (supported) says almost all good pipelines scored within 0.004, so it was left as is.

## child-mind-institute-detect-sleep-states

- what_separated_top, last sentence: 'The field ran one segmentation network of the public code base' reads narrower than i1 field_did, which says one stage with outputs averaged over models (rank 86 averaged six, rank 29 used four). Left as is because no check changed it and the checks for i1, i2, i3, i4, i6 and i7 say field_did was not checked.

## cmi-detect-behavior-with-sensor-data

- r6 key_points: 'the author was unsure about it and put it in only one final submission'. The i4 note confirms only that it went into one of the two final submissions, and that the flat public score is not given as the reason. Neither the record nor the note says whether the author was unsure.
- r2 key_points: 'which explains the late leaderboard jump'. The original text credited this explanation to the author's comments. The i6 note confirms the four-day timing (write-up body) and a rank 3 comment about the jump, but not that the rank 2 author gave this explanation. I kept the clause and moved only the location of the timing statement.

## commonlitreadabilityprize

- solutions[r3].stack still has the tag 'layerwise-lr-decay', although the i6 check says the rank 3 page describes '3 group lr decay', not layer-wise. Not changed because `stack` is not among the fields this task lists.

## data-science-bowl-2019

- what_separated_top: 'among medal teams the remaining margin came from feature work and stability, not from a single trick' is an inference no insight states; i4 and i5 show silver rank 44 also did feature selection and chose its most stable blend. Left unchanged because the notes give no correct replacement.
- r14 key_points: 'a simple optimizer on pure CV' matches insight i2, but the verifier confirmed it only in the Japanese recap, not on rank 14's own page. Left unchanged.
- r7 stack tag 'drop-one-feature-selection' was left: stack is outside the listed fields, and the note says 'not by drop-one alone', so the tag is incomplete, not clearly wrong.
- insight i2 evidence note for rank 20 still says 'three threshold methods on bootstrapped out-of-fold predictions', while the corrected winners_did says plain and resampled. Insights are fenced, so it was not edited.

## equity-post-HCT-survival-predictions

- what_separated_top: 'from rank 1 to at least rank 7' includes rank 7 only on the strength of a comment by the rank 5 author (quoted in i1 evidence). No rank 7 write-up was read, and i1 lists ranks 1-6 and 9. Left as is because no check disputes it.
- Insight i4 title (not editable here) still says 'Top teams measured every change on CV repeated over many split seeds and dropped early stopping', while its own text gives repeated seeds only for ranks 3 and 6, and no early stopping only for ranks 1 and 5.

## feedback-prize-english-language-learning

- what_separated_top: '15 to 27 diverse models' (also in the i3 title, which is fenced). The ranks it cites used 18, 23, 24, 22 and 26 or 27 models, so the lower bound of 15 has no support in the record.
- what_separated_top: ranks 1 and 8 are listed for pseudo labels on the earlier essays 'used in a way that did not leak'. The i2 note says rank 1's averaging gain came from soft labels of the training essays, and neither the insight nor the note says how rank 8 avoided leaks. i2 lists the same ranks, so this was left unchanged.
- what_separated_top: 'With every team on DeBERTa-v3' covers the whole field, but the record only shows it for the write-ups read. No check addressed it.

## google-research-identify-contrails-reduce-global-warming

- solutions[r9].stack still has the tag 'flip-tta', although the i1 check says rank 9 does not state its exact TTA set. `stack` is not one of the fields named in the task, so it was not changed.

## h-and-m-personalized-fashion-recommendations

- what_separated_top: 'many recall sources giving hundreds of candidates per customer' for gold teams matches the i1 title, but the rank 1 text (r1 summary and i1) says about 100 candidates per user
- what_separated_top: 'one or two recall sources' for rank 142 follows i2, but the r142 summary lists three implicit-kNN candidate generators; the record does not say whether these count as one source
- i1 title (insight, not editable): 'silver teams ranked the output of one or two sources' is broader than its own field_did, which covers ranks 30, 44 and 142 only; the r25 summary lists five kinds of candidate source

## hms-harmful-brain-activity-classification

- leaderboard_note: says ranks 5, 30 and 60 all report that their best public submission was also their best private one and that no large shake-up occurred. The record supports the first part only for ranks 5 and 30 and the second only for rank 60; no check covers it.
- r1 summary: says five members each built a different 2D view, but the r1 key points list four distinct input views; the record does not settle which is right.
- r5: the key points say one-stage training with down-weighted low-vote rows, while the r5 stack lists two-stage-training; the notes do not say whether different members did each.
- r4 summary and key_points: the stacker is given as nn.Linear(48, 6), but the i5 check notes the write-up's 360 parameters do not match that layer's 294; the verifier left it unresolved.

## home-credit-default-risk

- solutions[r13].key_points: std, skewness, kurtosis and exponential smoothing are still listed as series statistics; the check confirmed only moving averages on different lags and does not mention these
- solutions[r32].summary: 'CV, public and private scores agree within 0.001' is slightly off for the top-30 average in the same record (0.79924 public against 0.80028 private, a gap of 0.00104); no check covers it, so it was not changed

## icr-identify-age-related-conditions

- insights i1 title (fenced, not edited): 'Gold teams submitted a basic model early and left it alone' is broader than its corrected winners_did, which states early submission only for gold ranks 5 and 7 and says rank 5 later tried more approaches
- insights i6 title (fenced) says folds 'stratified' on sample difficulty, and the r1 stack tag is 'difficulty-stratified-cv'; the verifier notes the rank 1 page says only 'better splits', not 'stratified'. The stack tag was outside the listed fields, so it was left
- u1: the summary calls the first LightGBM (private 0.38) 'almost unprocessed' and i1/i4 call it 'simple', while the u1 summary and key_points call it 'Tuned LightGBM with undersampling 0.7'; the notes do not say how much it was tuned

## ieee-fraud-detection

- solutions[r2].summary: 'Three members already in the top 10 merged with CPMP and Giba in the last 10 days'. The i5 check says the five did not all merge late and quotes a merge 'Back in the middle of the competition', but does not say which merge that was, so the 10-day timing cannot be confirmed or corrected from the notes.
- solutions[r5].key_points: the +0.0004 to +0.0005 gain for the probed rows is attributed to a comment reply. The i3 check could not see it in two fetches; i3 still states it, so it was left as is.
- solutions[r1].key_points: the per-client means of the C and M columns were not re-confirmed by the i1 check; i1 still states them, so they were left as is.

## isic-2024-challenge

- baseline: greysky's notebook is one 'which almost every top write-up names as its feature base', but the sources note lists only ranks 1, 3, 4, 6, 7 and 10; no check covers this, so it was left as is

## jigsaw-toxic-severity-rating

- insights i1 title (fenced, not edited): 'Gold teams ... steered by agreement with the validation pairs' is still broader than its corrected winners_did, which sets rank 2 apart
- what_separated_top: 'Every gold solution read contained models trained on the Jigsaw 2018 Wikipedia labels' matches the wording of i2, but the verifier notes that rank 2 names only 'the last toxic classification competition', without the year; the r2 stack tag 'jigsaw-2018' has the same doubt
- r3 key_points: 'Ruddit for fitting, the validation pairs as the proxy for unseen data' sits uneasily with the r3 summary and i3, which say the features were selected on the validation pairs; the notes do not say which data the fitted models used

## kaggle-llm-science-exam

- what_separated_top: 'fine-tuned 7B or zero-shot 70B LLMs' for ranks 1, 2, 5, 6, 7. Only rank 6's 70B models are stated to be zero-shot; the record does not say whether rank 5's Llama-2-70B was fine-tuned (its stack lists qlora), and ranks 1 and 7 also used 13B models.
- what_separated_top: 'The top teams ... re-parsed Wikipedia themselves'. The insights show only ranks 3 and 5 parsing with their own modified tools, while ranks 1 and 4 used the CirrusSearch dump (rank 1 also recreated a newer dump). No check narrowed this wording, so it was left.

## kaggriculture

- r4 key_points: 'Relabeling on executed trades was the largest gain'. Insight i2 and its check confirm the 3/24, 12/24 and 23/24 figures, but neither says it was the largest gain; the source would have to be re-read.

## learning-agency-lab-automated-essay-scoring-2

- what_separated_top: 'Most of the field trained on the mixed data and tuned thresholds and blends against a public leaderboard'. The insights support this only for the public starter, popular notebooks, the rank 839 author and general accounts of leaderboard overfitting. No check narrowed 'most', so it was left.
- r839 key_points: 'No two-stage schedule and no source information in the model'. The i1 verifier note says the page does not state in words that both sources were trained together, so this rests on absence of evidence.
- survey.limitations (outside the assigned fields): mentions a '+0.005' figure that appears nowhere else in the record.
- i6 evidence note (insight, not editable): still says the 0.824 public submission 'fell to about rank 500', while the corrected i6 field_did says 'rank 500+'.

## linking-writing-processes-to-writing-quality

- leaderboard_note: 'the ranks in several write-up titles are one or two places worse than the final leaderboard' holds for ranks 2, 4 and 36, but the rank 42 write-up title says place 46, four places worse. No insight or check covers this, so it was left unchanged.
- solutions[r1].summary: the chosen mean ensemble 'had the worst public score of the three picks' (also stated in i1), while key_points list the linear-regressor ensemble with a worse public score (0.579468 against 0.578796) as a late submission. This is consistent only if that ensemble was not one of the three picks; the verifier notes that the page does not name the model with the worst public score.

## lish-moa

- solutions r7 summary says repeated folds used 'different seeds for each model'; i3 and the verifier note say 'different folds for each model'. The two may mean the same thing, and the record cannot settle it, so it was left unchanged.

## liverpool-ion-switching

- r23 key_points: 'Single model, single fold, without RFC features: about 0.944 public'. The i4 check says the page does not label the 0.941 and 0.945 LB figures public or private, but it does not mention the 0.944 figure.
- r3 key_points: 'Team member Zidmie documented the leak after the deadline'. This agrees with i1 (verdict supported), but the i1 note says the thread does not say outright that the exploit scores came after the deadline.
- what_separated_top: 'Those leak-free margins are 0.001 macro F1 or less'. The summary gives a span of 0.0011 from rank 3 to rank 49, and i5 puts the public WaveNet kernel at 0.94162 private, about 0.004 below rank 3. No check covers this sentence and it is unclear which margin it means.

## llm-detect-ai-generated-text

- leaderboard_note: calls the shake-up 'large and one-directional', but the same sentence lists falls (LLMLab, ranks 21 and 25) and rises (rank 2, rank 5's DeBERTa models). No check or correction covers the phrase, so it was left.
- r21 key_points: the old public score of 0.982 may be a real score for distilroberta alone. The corrected insight i3 gives only 0.984 / 0.957 for the unselected notebook, so 0.982 was replaced; the write-up would settle whether both exist.

## m5-forecasting-accuracy

- baseline: 'Every LightGBM write-up read from rank 1 to rank 28 credits them [Yakovlev's kernels]' - the record shows this only for ranks 1, 2 and 28; no insight or check confirms or refutes it for ranks 4, 5, 7, 14 and 24
- what_separated_top: 'apart from rank 3 ..., started from the same public LightGBM and Tweedie kernels as the field' - rests on the same unconfirmed baseline claim for ranks 4, 5, 7 and 14; only the rank 3 exception could be made from the record

## map-charting-student-math-misunderstandings

- summary: 'the whole medal zone sat inside 0.002 of the winner' (insight i1 has a similar 'whole medal zone spans about 0.002'). leaderboard_note says the rank 1 row and the silver and bronze cutoffs were not read, so the record cannot confirm the width of the full medal zone. The scores read run from 0.94890 (rank 2) to 0.94691 (rank 49).

## optiver-trading-at-the-close

- solution r9 key_points: the '45, 60 and 90-day splits agreed' detail was dropped in the rewrite because neither i4 nor the verifier note states those split lengths; it may be true and could be restored if the rank 9 page is re-read
- baseline: 'Features measuring a stock's deviation from the cross-sectional mean or median appear at every level read' sits awkwardly with r34, which avoided aggregated features at the time-id level; no check covers it, so it was left
- solution u2 summary: 'found refit and continued training unstable' is looser than i1 and u2's own key point (refit too aggressive, added estimators had almost no effect); no check corrected it, so it was left
- solution u1 summary and key_points, and leaderboard_note: the 1500 to 460, 250, 210, then failed trajectory was not confirmed by the verifier (HTTP 429 on discussion/480062); left as is, matching i5

## orbit-wars

- insights i5, evidence note for rank 1 (fenced, not edited): still says omitting league play is 'listed among the mistakes', while the corrected winners_did says it is under 'Things I would do differently'
- solutions r2 what_didnt_work: the other entries (fraction head, smaller or larger CNNs and transformers) may also be dropped ideas with no result given; the verifier note covers only the longer horizons
- what_separated_top: 'coarse send size' for the gold policies in general follows the i2 title, but the r1 key point describes a continuous fleet size; the notes do not settle this

## otto-recommender-system

- r7 stack tag 'logit-calibration' still reflects the old wording that the i5 check corrected (constants fitted on average probabilities, not logits). I left it because `stack` is not among the fields named in the task.
- Rules-only and single-model scores of rank 3 (0.575, 0.590) are called 'public' in baseline, r3 summary and r3 key_points. The i1 check notes that the page says only 'LB', but the i1 insight itself still says 'public', so I left the fields matching the insight.
- r3 gives Theo's single model as both 0.6028 and 0.6029. The i5 check says the two source pages differ, so neither can be picked without new evidence.

## petfinder-pawpularity-score

- r205 key_points: 'XGBoost on the 12 metadata flags, which every gold write-up read here found useless'. The record reports this only for ranks 1, 5, 6 and 9, and rank 2's stage-two GBDT uses the metadata of both competitions. No check or correction covers the claim, so it was left.
- baseline: 'The 12 metadata flags added nothing'. Same issue: no check covers it, and rank 2 used the current competition's metadata in its stacker.

## pii-detection-removal-from-educational-data

- what_separated_top: 'Almost every medalist used deberta-v3-large and the same shared synthetic essays' covers only the write-ups that were read, and no check or insight confirms how far it holds (the rank 4 and rank 25 entries do not mention the shared sets)

## quora-insincere-questions-classification

- leaderboard_note: 'The same submission scored about 0.004 to 0.009 higher on private than on public' reads as a general rule but rests on the three submissions it cites (two from rank 10, one unranked). The record's own zhihu source note gives a 117th-place solution at 0.703 public and 0.701 private, the opposite direction. No insight or check settles it.

## riiid-test-answer-prediction

- r52 stack tag 'bigquery': the verifier note rejects porting features from BigQuery but does not say whether the team used BigQuery at all, so the tag was left in place

## rogii-wellbore-geology-prediction

- what_separated_top: the old text credited expectation decoding to ranks 1, 2 and 5. I narrowed it to rank 2, the only image model i5 supports. The record does not say how ranks 1 and 5 decode their final path (rank 1 trains a Huber loss on the expected path), so they may belong there too.

## rsna-knee-abnormality-detection

- what_separated_top: 'Every medal-zone team read agreed that labels, not backbones, were the bottleneck'. No check covers this, and the insights do not show ranks 3 and 32 saying it (rank 32's largest single gain was the site and acquisition trap).
- leaderboard_note: 'Every team dropped about 0.010 to 0.015 from public to private'. It matches i6 ('all teams dropped by a near-constant 0.010 to 0.015'), but the record's own scores give a drop of 0.009 at ranks 2, 3 and 4, so the insight and the note would have to change together.

## santa-2023

- what_separated_top, last sentence: 'Silver and lower teams wrapped human-style cube solvers whose move counting did not match the metric, solved orbits one by one and concatenated them, or shortened the sample paths' speaks for all silver and lower teams, but the insights rest on ranks 14, 16, 25, 85 and a 20th-place repository, and only rank 14 states the move-counting mismatch. No check narrowed this wording, so it was left as is.
- Gate note, not a summary statement: validate exits 0 with no stale verdict line, but warns that checks[1].url (the wata-orz README) is not an evidence URL of santa-2023/i2. Fixing it means editing checks or insights, which the fences forbid; this pass did not touch either.

## santander-customer-transaction-prediction

- r10 stack lists 'count-encoding', but i1 and its verifier note say the rank 10 write-up names no counts and only refers to the rank 5 write-up for the (200, 2) input. stack is outside the fields assigned to this pass, so it was not changed.

## shopee-product-matching

- insight i1 field_did (sealed, not edited) says two golds read, ranks 1 and 6, had no second-stage model, but the r4 summary says rank 4 had none either; the notes do not settle whether the count should be three
- insight i1 field_did (sealed, not edited) says silver ranks 26, 44, 48 and 70 took the union of the match lists, but the r26 record says a plain union was rejected and distances were joined instead; the i1 check did not cover rank 26 for this
- r44 summary: 'this rule lifted every open-source notebook it was applied to into the silver zone' rests on one quoted score pair (public 0.744, private 0.732); no check confirms or narrows 'every'

## siim-isic-melanoma-classification

- baseline: says ranks 1, 2, 3, 4 and 11 used the public triple stratified notebook's folds or resized data, but the record's own source note for that notebook names only ranks 1, 2, 6, 11, 21 and 153. No insight or verifier note settles ranks 3 and 4.
- baseline: 'ensembling eight of his own models ... finished 53rd (private 0.942)' pairs the finish with the eight-model score, while the r53 entry gives 0.9429 as the best selected submission (a mix that includes ten public models) and calls submission 1 'nine own models'. The notes do not say how eight and nine relate (possibly eight image models plus the tabular one).

## ventilator-pressure-prediction

- r5 what_didnt_work, 'Auxiliary targets R, C and delta pressure': the i3 note quotes rank 5 as 'We missed out on using delta pressure ... as auxiliary targets', which suggests it was not used rather than tried and failed. Insight i3 field_did still says it did not help, so the record gives no settled wording.
- r20 key_points, delta pressure as 'the largest gain, found early': the i3 note says no statement by rank 20 that this was its largest gain was found. Insight i3 field_did still says rank 20 calls it that.
- r3 summary and key_points, 'R/C masking' and 'R or C zeroed with probability 0.2': the i4 note says the code seems to zero R only. Insight i4 is marked supported and still says R or C.

# 第3波のやり直しと、照合の仕上げで残った記述

2026-12-28 から 29 にかけて、第3波の 24 コンペを照合し直し、そのあと未照合だった insight 35 件（20 コンペ）を照合した。
どちらも、照合のあとで別のエージェント（Opus）が、要約と訂正後の insight を突き合わせた。下は、そのとき直せずに残された記述。
上の一覧と同じく、報告をそのまま載せている。Web の取得はしていないので、どれも未確認。同じコンペが上の一覧にもあるときは、両方を見る。
「やり直し」と付けた記述は、仕上げの照合より前のもの。その insight があとで照合されて、すでに解決しているものが混じっている（例: `birdclef-2026` の i2）。拾う前に `python3 tools/kaggle_kb.py show <insight の id>` で今の判定を見る。

## asl-fingerspelling

- （やり直し）what_separated_top: 'deep encoders (12 to 24 layers ...)' for the top five includes rank 1, but the i3 check says the depth of the rank 1 encoder was not asked about, so the range is unconfirmed for rank 1 (the i3 title makes the same claim)
- （やり直し）what_separated_top: 'The field ran the public CTC notebook with small changes' is broader than the write-ups read: rank 109 built on the public encoder-decoder notebook and rank 17 used its own 6-layer Conformer. No check narrowed it, so it was left as is
- （仕上げ）what_separated_top credits the top five with encoders of 12 to 24 layers. The i3 title says the same, but the i3 verifier note says the depth of the rank 1 encoder was not checked, so the range is unconfirmed for rank 1. Left unchanged.
- （仕上げ）solutions r109 key point 'augmentation +0.033 (the largest gain)' agrees with i2 field_did, but the i2 verifier note says the rank 109 page was not read, so the number is unchecked. Left unchanged.

## asl-signs

- （やり直し）what_separated_top says the silver teams read trained 'with light augmentation', and the i3 title says they found only flips and light time changes useful. The rank 14 key_points list handedness swap, global 2D affine and random frame masking with ratio 0.75, each at p=0.5. i3 does not mention rank 14 and its field_did was checked only for rank 44, so the record does not settle whether rank 14 is an exception.

## biohub-cell-tracking-during-development

- （やり直し）what_separated_top: 'The top teams ... put most of their modelling effort into a learned division model whose scores enter the global solve'. No check covers this (i3, the division insight, has no verdict). i3 supports only that the division model was the largest single gain at ranks 1, 3 and 4 (rank 5 also has division heads); it says nothing about share of effort. i6 says rank 1 decodes greedily instead of using a global ILP solve. Left unchanged because no check corrected it and the record does not show how effort was split.
- （やり直し）survey.limitations (outside the fields assigned to this pass, not edited): 'The rank 1 write-up does not explain how its 515 divisions were mined' contradicts the verifier note on i4, which says rank 1 does explain it: early Soon Net versions mined the divisions and the author visually checked a couple hundred of them. The sentence should be removed or rewritten.
- （仕上げ）r23 key point calls the second-daughter classifier 'the largest single gain' (+0.007 public, +0.010 private). It fits the cumulative numbers listed in the same record, but i3 has no check yet and its verifier note says the rank 23 page was not read for it, so the statement was left unchanged.

## birdclef-2026

- （やり直し）r9 summary and key_points: 'a plain two-model ensemble that was not selected' / 'the unselected raw ensemble'. The i5 note says the reader's summary, without a quote, puts this ensemble after the competition. If so, it was never available to select. Insight i5 uses the same 'unselected' wording, so this needs a re-read of the rank 9 page.
- （やり直し）what_separated_top: 'They also made the students deliberately different' reads as all gold teams, while i2 lists only ranks 1, 2, 3, 4 and 7. i2 has no verdict in the verification file, so there is no corrected claim to align it with.

## coleridgeinitiative-show-us-the-data

- （やり直し）solutions r41 summary ('the team's best runs were never submitted as final') and what_didnt_work ('the author names the unsubmitted runs as the main miss') use the plural, while insight i1 and its check mention one unselected run at about 0.42 private. No check says how many runs there were, so both were left unchanged.

## csiro-biomass

- （やり直し）what_separated_top: 'Almost every medal team fine-tuned DINOv3 on half images' looks too broad. The record itself describes ranks 13, 36 and 76 as using frozen backbones or cached embeddings, and does not describe a half-image split for rank 10. No check or correction addresses this sentence, so it was left unchanged.
- （仕上げ）solutions r36 summary (and 'frozen-feature blends' in what_separated_top): says all five pipelines use frozen embeddings. The i7 note says the rank 36 extraction found 'frozen embeddings' stated for the first pipeline only, but the i7 insight still says 'five frozen-feature pipelines'. The insight and the note disagree, so the record alone does not settle it.
- （仕上げ）solutions r2 key_points: credits the CV and public gain to Mixup and CutMix, while the i5 impact credits it to the 'crop and erasing augmentations'. The i5 note does not say which augmentations the gain belongs to, so this needs the rank 2 page.
- （仕上げ）what_separated_top: lists test-time training as a source of gains at rank 7, while the i1 impact says no private gain is visible there at two decimals (0.76 to 0.77 public, 0.65 private both times). The verifier did not correct this claim, so it was left as is.

## eedi-mining-misconceptions-in-mathematics

- （やり直し）what_separated_top: 'the silver and non-medal teams read kept a retriever plus one 32B reranker trained on the competition data only'. Insight i7 says rank 164 (non-medal) took its reranker from the public zero-shot notebook, so 'trained' may fit only its retriever. No check or correction covers this wording and i2 uses similar wording, so it was left unchanged.

## feedback-prize-2021

- （やり直し）solutions r33 summary and key_points say thresholds used per-type minimum lengths and minimum probabilities, both tuned on out-of-fold predictions. The i1 verifier note says rank 33 tuned either the lengths or the probabilities in one approach, but i1 field_did still says both. The exact correct wording needs the write-up.
- （やり直し）what_separated_top says ranks 9 and 10 'finished at the bottom of the gold zone', while leaderboard_note puts the last gold rows at ranks 13 and 14. No check or correction covers this wording, so it was left as is.

## h-and-m-personalized-fashion-recommendations

- （仕上げ）baseline: the starter notebook named as a second public source of the frame appears in no insight or verifier note, so the record does not show when it was published. The sentence now places it 'during the competition' instead of 'early'.

## happy-whale-and-dolphin

- （やり直し）insight i4 field_did still says rank 36 tuned the dynamic-margin range 'by hand', and its evidence note says 'hand-tuned'; the i4 check note says the write-up reports testing ranges, not doing so by hand. Not edited, because insights are fenced.
- （やり直し）what_separated_top: 'Everyone had ArcFace on detector crops' is broader than the record: solution u1 used triplet loss and Siamese models, and the r72 source gives no model details. No check covers this sentence.
- （やり直し）what_separated_top: 'all on large backbones at 768 to 1024 px' does not fit rank 3's fin model (EfficientNet-B7 at 512 in its key_points), and the record gives no resolution for rank 10. No check covers it.
- （やり直し）what_separated_top: 'The silver and bronze teams read here fell short on at least one of these' names only ranks 14, 28 and 81; ranks 36 and 72 were also read, and the record does not show where they fell short. No check covers it.

## llms-you-cant-please-them-all

- （やり直し）solutions[r39].what_didnt_work: 'the author agrees with a commenter that the result was mostly luck and trial and error'. The notes attribute the wording to the rank 178 commenter and say it is not in the write-up, but do not say whether the author agreed in thread 563137.
- （やり直し）solutions[r5].what_didnt_work: 'Adding random words did not work for the 099 and 909 attacks at first'. The rank 5 quote in the i1 check has no 'at first'; the notes do not show whether it worked later.

## lmsys-chatbot-arena

- （やり直し）leaderboard_note: 'Among the teams read, the old public order held' does not hold strictly inside the record: r2 key_points give 0.868 public for rank 2, r1 key_points give 0.876 (with TTA) for rank 1, so rank 2 was ahead of rank 1 on the old public leaderboard. Insight i8, which has no verdict in the verification file, makes the same claim ('the old public order did carry over'), so the summary was left as it is.
- （仕上げ）leaderboard_note says 'Among the teams read, the old public order held', but the record's own numbers put rank 1 (0.876 public with TTA) behind rank 2 (0.868) on the old public leaderboard. No verdict or correction addresses this, and insight i8 (why_it_mattered) says the same thing, so I left both unchanged. A fix would have to change the insight too.

## MABe-mouse-behavior-detection

- （やり直し）solutions r12 summary: reads as if all five model families, TabM included, sampled from the real-negative and maybe-negative pools. The i3 check note says 'not for TabM', but i3 itself does not state the exception and the note does not say how TabM was handled, so it was left unchanged.

## nvidia-nemotron-model-reasoning-challenge

- （やり直し）what_separated_top: 'ranks 1, 3 and 6 turned cryptarithm into a memorized catalog plus a short search' credits rank 6 with memorization, but i2 winners_did and the r6 fields describe only a DFS with a reversed-mode retry for rank 6. i2 has no verdict and its title and ranks also include rank 6, so the record does not settle it.
- （やり直し）what_separated_top: the cryptarithm range '8% to 24-43% of the category' has a lower end of 24% that no insight or note states (the record gives 42.94% for rank 1, and 240/654 at best and 170/654 in the final submission for rank 6).
- （やり直し）baseline: 'Ranks 3, 4, 6, 18 and 158 all say they started from it' does not fit the r158 summary and i4, where rank 158 first trained on its own solver traces and switched to the public traces later. No check covers this sentence.

## ranzcr-clip-catheter-line-classification

- （やり直し）what_separated_top: 'Every gold team read added supervision or scale on top of the public 3-stage ResNet200D recipe' can be read as every gold team building on that recipe, while `baseline` says only ranks 2, 3 and 7 did. No check or correction covers this wording, so it was left as is.
- （やり直し）verification file, first entry of `corrections` ('summary fields (consistency pass): what_separated_top: ...'): it describes a rewrite of the committed first-pass text (4049353). The uncommitted second-pass record has since replaced that text, so the wording it names (for example 'Rank 6 used no masks') is no longer in what_separated_top. This is a stale log line, not a wrong statement in the record, and it was left as is.

## rogii-wellbore-geology-prediction

- （仕上げ）r20 key_points: 'the best-CV blend (5.398) scored 6.424 and was not selected' sits beside the r20 summary 'the submissions were selected on CV'. i3 says only that an unselected blend had 'better CV and worse public'. The record and notes do not say whether it had the best CV of all four blends, so the statement is unchanged.

## rsna-2024-lumbar-spine-degenerative-classification

- （やり直し）baseline: 'The shared tools that most write-ups build on were hengck23's notebook, a public two-stage demo workflow thread, and brendanartley's dataset'. The insights name hengck23's code at ranks 1, 2 and 27 and the coordinate dataset at ranks 1, 3, 4 and 5, and do not mention the demo thread, so 'most' cannot be confirmed without new evidence. No verifier note covers it.
- （仕上げ）i4 and solutions r2 disagree, and the insight is the older text. i4 winners_did, its evidence note and the i4 check say the readable part of the rank 2 write-up does not give the noise-removal rule. r2 key_points give it (a gap of 0.8 or more to the out-of-fold prediction, CV 0.3687, 1% gain on both leaderboards), and a later entry in corrections says Yuji's section states it. I left r2 unchanged because it follows that later reading, and I may not edit insights. i4 needs an update and a new check by a verifier.

## rsna-breast-cancer-detection

- （やり直し）leaderboard_note: 'rank 6's single multi-view model 0.64 [public] and 0.46 [private]' differs from r6 key_points, which give the plain multi-view model at 1536x768 public 0.59 and private 0.46. It may be a different model (rank 6 also lists 1024x512 ones), but neither the record nor the notes say which, so it was left as is.

## sartorius-cell-instance-segmentation

- （やり直し）Verification file, not a summary field: the first three older `corrections` lines (consistency pass on baseline and what_separated_top) quote wording that is no longer in the record, such as 'was enough for the bronze zone'. The current text does not contradict them, so I left those lines as they are.

## siim-covid19-detection

- （仕上げ）solutions r1 summary says 'four detector families', but i2 winners_did lists YOLOv5x6, EfficientDet-D7 and two Faster R-CNN FPN models, which reads as four detectors in three families. The i2 evidence note also says 'four detector families' and the verifier did not correct it, so it was left.
- （仕上げ）solutions r3 and r6 key points still tag some claims '(search summary)' although the verifier later fetched both write-ups. The notes confirm some of them (r3 100-pixel crop margin, r6 rank 33 to 6) but not all (for example r3 CV opacity AP 0.5623), so these source labels were left.

## tlvmc-parkinsons-freezing-gait-prediction

- （やり直し）insights i1 winners_did (fenced, not edited): still says rank 3 used 'patches of 7 to 13 samples', while the i3 correction removed the unit because the page gives none.
- （やり直し）what_separated_top: 'the public baseline and the silver write-ups ... leaned on a position-in-recording feature' can be read as including the public baseline. Insight i1 credits the feature only to the two silver write-ups, and the baseline code was not read. No check covers this, so it was left.

## um-game-playing-strength-of-mcts-variants

- （やり直し）what_separated_top: 'rank 30 names its trust in CV as the reason it missed gold' is stronger than i5, which says the team probably would have had a chance for gold by choosing on the LB. No check or correction covers this wording, so it was left unchanged.
- （やり直し）what_separated_top: 'Almost every gold team read here' is loose for five of the seven gold write-ups read (ranks 1 to 7). The ranks it lists are correct and no check narrowed the phrase, so it was left unchanged.
- （やり直し）survey.limitations (outside the listed fields): 'the statement that none of them used flip augmentation' refers to the old claim about the public notebooks. The record now says only that no write-up read describes them as using it.
- （やり直し）solutions r1 key_points: the removed clause may have been the author's general remark about CV-tuned weights. The record and notes cannot show whether he made it; it was replaced because it conflicts with the public scores in the i5 note.

## us-patent-phrase-to-phrase-matching

- （やり直し）r7 key_points: 'with n set to 0 or 20' is stricter than the page quote in the i3 verifier note ('set mostly to 0 or 20'). Left as is, because insights i3 (evidence note) and i4 also say 0 or 20 and insights may not be edited.
- （仕上げ）what_separated_top credits rank 1's ensemble gain of private 0.8745 to 0.8779 to the BiLSTM head on a frozen embedding layer, but the r1 key_points give 0.8745 to 0.8775 for that step and 0.8775 to 0.8779 for later tuning (learning rate, RNN output dim). No insight or verifier note covers this, so it was left unchanged.
- （仕上げ）what_separated_top calls rank 31's 155 models a 'stack', while i4, i5 and the r31 entry describe a hill-climbing blend that beat second-stage stacking. No verdict corrects the word (i1 and i4 do not address it), so it was left unchanged.
- （仕上げ）The r8 stack field lists deberta-v3-large, while the verifier notes for i2 and i3 say the write-up does not name the backbone behind the reported scores. The stack field is outside the fields of this pass, and the notes do not say whether the backbone is named elsewhere in the write-up.

## waveform-inversion

- （仕上げ）insights i1 field_did (not editable in this pass) still says rank 45 trained the public code 'for up to 200 epochs'. The corrected i6 and its verifier note give runs of 150 to 258 epochs, and 50 for InternImage. The verifier needs to fix i1 and refresh its verdict hash.

# 第4波で残った記述

2026-12-29 に、第4波の 24 コンペを調査して照合した。照合のあとで別のエージェント（Opus）が、要約と訂正後の insight を突き合わせた。下は、そのとき直せずに残された記述（21 コンペ、40 件）。報告のうち、作業の状況を述べただけの 1 行は除いた。
上の一覧と同じく、報告をそのまま載せている。Web の取得はしていないので、どれも未確認。

## aptos2019-blindness-detection

- r2 summary: says two rounds on the 2019 test set plus pseudo labels on the 2015 test set together gave the 'huge boost'. The quote in i1 places the boost before the second round, but the record does not show whether 'it' includes the 2015 test pseudo labels.
- what_separated_top, last sentence: 'each of these steps was worth a few thousandths' is inferred from the rank 1 to rank 49 margin. i1 gives measured gains for pseudo labels only; i4 has no ablation, and i5 has none for long against short pretraining. No verifier note gives a replacement.

## ariel-data-challenge-2024

- solutions r33 key_points: 'no external data'. Insight i6 says rank 33 states this, but the verifier's i6 note says the statement was not found on its page. The insight and the note conflict and the insight is fenced, so both were left as they are.
- solutions r6 summary: 'One of the authors wrote the public baseline that several silver teams built on'. The insights name only rank 39 as a silver team that built on Sergei Fironov's method, and no check covers 'several' or the authorship.

## bengaliai-cv19

- solutions r2 summary: 'Seven SE-ResNeXt models, most of them predicting the individual grapheme' does not fit the r2 key point, which lists 3 grapheme models, one 3-head model, one R model and two C models (3 of 7). No insight or verifier note states the proportion, so it was left; the source should be checked.
- solutions r14 summary: 'reached gold through a post-processing step' has the same form as the rank 13 claim that the verifier removed, but no check or note covers it for rank 14, so it was left.
- what_separated_top and i1 say that rank 1 sent detected unseen images to a second model; the i1 note says rank 1 gives the seen/unseen rule but does not spell out the routing. The verdict on i1 is supported, so the wording was left.

## blood-vessel-segmentation

- solutions r41: the summary says the submitted ensemble used strong augmentation and a key point names stronger augmentation as the main gain, while what_didnt_work and insight i1 say strong augmentation was dropped from the final submissions because it lowered CV and LB. The write-up has two authors, so both may be true of different submissions; the record and the notes do not settle it.

## champs-scalar-coupling

- what_separated_top says ranks 1, 2, 3 and 6 trained 'for days'. The insights give a training time only for rank 3 (1 to 2 days per model) and rank 6 (about 1.5 days per fold), though the i3 title makes the same general claim. Left unchanged.

## deep-past-initiative-machine-translation

- r2 summary: 'All gains came from the corpus' is broader than i1, which only says that rank 2 calls external PDF mining the single biggest score improvement. No check covers the 'all', so it was left.
- what_separated_top: 'The field kept the model and decoding at the centre' is stated by no insight and no check addresses it, so it was left.
- what_separated_top: 'The gold teams read here ... extracted sentence-level pairs from the scholarly PDFs' covers all eight gold teams, while i1 credits ranks 1, 2, 3, 4, 5 and 12. The r10 and r14 key points describe extraction too (r14 from publications.csv), so it was left.

## feedback-prize-effectiveness

- insights[] i1 field_did still says that rank 6's deberta-base baseline was 'of this kind' (one row per element), while the verifier note on i1 says rank 6 does not state the input of its 0.608 baseline. Insights are fenced, so I did not edit it; the baseline field now follows the note and is narrower than the insight.

## learning-equality-curriculum-recommendations

- leaderboard_note: 'Every team that reports both scores had private about 0.035 to 0.04 above public' was left unchanged because no check covers it. It holds for the ranks 1, 3, 5, 12 and 28 scores in the record, but rank 2's single LaBSE model (0.65069 public, 0.69607 private) and rank 1's efficiency model (0.688, 0.740) show larger gaps. The record does not say whether the sentence was meant to cover only main submissions.

## lux-ai-2021

- solutions r43 key_points: 'filtered by map size and by win-only or win+lose'. The verifier note on i3 says the extract of rank 43's page was unclear on whether replays were filtered by map size, but the insight still states it, so the correct wording cannot be decided from the record. Left unchanged.

## make-data-count-finding-data-references

- r1 what_didnt_work says a metadata-enriched BioSample prompt scored 0.001 lower on private 'than forcing them to Primary', while the i5 note quotes rank 1 as 'Did not force any types for specific accession ids'. The forced variant may have been only an experiment; the record and notes do not settle it, so it was left unchanged.
- baseline says 'Teams that stayed with regex candidates finished in the silver zone' and names ranks 20, 24 and 40. This holds only for the write-ups read: the record's own sources note lists an unread 94th place Regex + SciBERT thread. No check or correction covers this sentence, so it was left unchanged.

## neurips-open-polymer-prediction-2025

- what_separated_top: 'other gold teams reached a similar effect through fold-wise calibration, a 0.85 quantile objective, or shifted external labels' reads stronger than i3 and i4. i3 gives only 0.080 to 0.078 for the calibration, and i4 has no ablation and calls the mechanism the surveyor's reading. No check or correction changed this claim, so it was left as is.
- what_separated_top: 'Most of the field submitted unshifted predictions from comparable or better models' is broader than i1, which names only a few lower-ranked write-ups without an offset (ranks 27, 42, u1) and says some silver teams did move Tg. No check narrowed it, and the notes do not give the correct extent, so it was left as is.

## neurogolf-2026

- insight i1 field_did still says the bronze team 'started every task from the existing uploaded model', but the verifier note on i1 says the bronze page does not state this for every task. Insights are fenced, so it was not changed. The u1 summary only says 'starting from existing uploaded models' and was left as is.
- solutions r34: 7655.34 plus the stated +16.33 net gives 7671.67, not the 7672.16 in the summary. Neither the insights nor the notes explain the difference, so both numbers were left.

## nfl-big-data-bowl-2020

- summary: 'for many teams retrained, on games played after the deadline'. i5 describes retraining or fine-tuning only for a few of the teams read, and says the rerun trained on the 2019 games played so far; the record does not show whether 'many' holds.
- solutions r37 key_points: 'making the kernel robust for the rerun'. i5 says that the author says only that most of his time went into making the code robust; the record does not show whether the page mentions the rerun.
- solutions r22: what_didnt_work says multi-head attention did not work, while the summary lists four transformer encoders in the model; no insight or verifier note settles this.

## nfl-player-contact-detection

- baseline: 'The rank 45 team combined exactly these' follows a list of three public notebooks, but the r45 solution entry names only two (the helmet-track tabular notebook and the 2.5D CNN), and the source notes tie the columbia2131 XGBoost baseline to rank 19. No insight or verifier note covers this, so it was left unchanged.

## rsna-2023-abdominal-trauma-detection

- solutions r10 key_points: 'positives upsampled 10 times and focal loss, which the authors mark as high impact'. The quote in i3 attaches 'high impact' to the upsampling only; the record does not show whether the authors also mark focal loss that way.
- baseline: 'no public notebook went beyond predicting the label means' (attributed to the rank 10 deck) sits next to rank 97's citation of a public notebook that trains an EfficientNet. No insight or check settles which is right.

## rsna-intracranial-aneurysm-detection

- solutions r4: what_didnt_work says the segmentation-based ROI 'stayed below 0.6 Dice', while its key point says 'stalled near 0.6 Dice' and i1 and the verifier note say about 0.6 Dice. No check changed this number, and the record does not show which wording matches the source, so it was left unchanged.

## severstal-steel-defect-detection

- insights i2 field_did still says rank 149 'chose both final submissions by public score', although the verifier note for i2 says this is implied, not stated. Insights are fenced, so it was not edited.
- r1 summary says two rounds of pseudo labels 'gave the last 0.002 on private'. The r1 key point lists submissions at 0.916 and 0.91985 public as the starting points of the two rounds, so the measured step from 0.91985 to 0.92124 public (0.90663 to 0.90883 private) may belong to the second round only. The record and notes do not settle this.
- r31 key point says two pseudo-label rounds gave 'a large improvement' validated on out-of-fold predictions, while i3 calls it a large public gain. The verifier did not read the rank 31 page, so it was left as is.

## tweet-sentiment-extraction

- r48 stack lists 'roberta-base', but the i6 check notes that rank 48's page does not state the base size. Insight i6 itself still says 'one RoBERTa-base architecture', and neither insights nor stack were in scope, so both are unchanged.

## UBC-OCEAN

- what_separated_top, last sentence: 'the silver teams read had no Other examples and relied on confidence thresholds' is looser than i3 field_did. i3 says they trained no Other class, that rank 13 also used a Faiss nearest-neighbor distance rule, and that rank 38 tried the bevacizumab slides as Other without benefit. The verifier did not flag or change this point.
- what_separated_top, first sentence: 'The gold teams worked on ... TMAs at another magnification and the Other class' is broader than the insights. i1 says rank 6 cut patches from both image types in the same way, and i3 says rank 2 saw no significant gain from an Other class. No check narrowed this sentence.
- solutions r14 summary: 'One ImageNet DenseNet201 backbone'. The i2 verifier note says the rank 14 page names DenseNet201 but not ImageNet weights, and marks this as not judged. The i2 insight text still says 'ImageNet DenseNet201', so changing only the summary would make the two disagree. Settling it needs the source page or an edit to the insight.

## uw-madison-gi-tract-image-segmentation

- leaderboard_note and solutions r43 (summary, key_points): the gain of 77 places is attributed to the team and agrees with i6, so it was left as is; the verifier note on i6 says the leaderboard page shows an arrow of 73 for the team, and the record does not explain the difference

## vinbigdata-chest-xray-abnormalities-detection

- i5 field_did still says rank 21 'reran the same two public notebooks', but the verifier note on i5 says the page does not state this. Insights are fenced, so it was not edited.
- i4 field_did still says rank 2 trained its detectors on one fused label set, but the verifier note on i4 quotes the rank 2 teammate as not applying WBF to the boxes of the MMDetection models. Insights are fenced, so it was not edited.
- r5 stack still has the tag 'box-enlargement', although the corrected i1 says the x_min edit moves the left edge inward. The stack field was outside the brief, so it was left.
- r2 what_didnt_work says local validation 'could not rank late changes'. Neither the insights nor the verifier notes confirm or refute this inference, so it was left.

# 第5波で残った記述

2026-12-29 に、第5波の 24 コンペを調査して照合した。照合のあとで別のエージェント（Opus）が、要約と訂正後の insight を突き合わせた。下は、そのとき直せずに残された記述（20 コンペ、41 件）。報告のうち、作業の状況を述べただけの 1 行は除いた。
上の一覧と同じく、報告をそのまま載せている。Web の取得はしていないので、どれも未確認。
`stanford-ribonanza-rna-folding` は照合が止まったので、突き合わせをしていない（下の「第5波の照合者が、直さずに報告した点」を参照）。

## arc-prize-2026-arc-agi-2

- solutions r2 summary says answers are 'chosen by first-place and second-place votes', while corrected i5 says grids were ranked by how many passes returned them. The two may describe the same rule; the record and notes do not settle it.
- what_separated_top says the gold teams quantized 'to 3 or 4 bits', but the r13 summary gives 2.54 bits on average for DeepSeek V4.1 Flash. No check or correction covers this, so it was not changed.
  - （2026-12-29、保守者）`what_separated_top` に 13 位の 2.54 bit を添えた。ページは読んでいない。
- what_separated_top says 'silver teams either' post-trained a 27B model (rank 30) or ran the large model 'at half the throughput' (rank 46). This leaves out silver rank 162 (NVARC plus an LLM stage), and 445 tokens/s is about 36% to 62% of the 713 to 1,240 range. No check or correction covers this, so it was not changed.
  - （2026-12-29、保守者）`what_separated_top` を、読んだ銀の 3 チーム（30 位、46 位、162 位）を挙げ、46 位は約 445 tokens/s と書く文に直した。ページは読んでいない。

## ariel-data-challenge-2025

- solutions r1 what_didnt_work: 'so the author concludes this year's prior misses something in the synthetic data'. No insight or verifier note states that the author draws this conclusion. The notes only confirm the 0.000 ablation in 2024 and the 'extremely worrying' remark, so I left it unchanged.

## bengaliai-speech

- solutions r10 key_points: 'Cleaned data is called the most important step' sits beside the rank 10 quote in i4, which calls handling long audio and long sentences 'the most important thing'. The record and notes do not show whether the write-up says both.
- solutions r24 key_points: 'Filtering the large external sets helped: 0.475 against 0.421' does not say which score belongs to the filtered run. WER is lower-is-better, so the order reads as if filtering hurt. No insight or verifier note covers these numbers.

## chaii-hindi-and-tamil-question-answering

- solutions r4: the summary says each of the four backbones was fine-tuned on SQuAD 2.0 for 1 to 3 epochs, while key_points names only InfoXLM, RemBERT and XLM-RoBERTa as gaining from it. The record and the notes do not say whether MuRIL-large had that stage, so both were left unchanged.

## czii-cryo-et-object-identification

- summary: 'most top teams report that they [external and simulated data] did not help'. No insight or check covers this. In the record, ranks 1 and 3 say so for external data and ranks 1 and 2 for simulated data, rank 8 reports about +0.01 LB from synthetic pretraining, and ranks 4, 5 and 11 state nothing, so 'most' may be too strong.
- r2 summary: 'thresholded at 0.15 for every class to favour recall'. The i3 note says the rank 2 page does not say how the threshold was chosen, and the record does not show whether the page gives recall as the reason.
- r11 key_points: the stated miss is given as not tuning the classifier's decision boundary on the public leaderboard, while the i3 note quotes a broader miss, 'to properly optimize our model on the public test dataset'. The notes do not show whether the page also names the classifier.

## foursquare-location-matching

- solutions r2, GBDT folds key point: 'the author says this leakage improved CV and public LB'. The verifier changed rank 2's other 'public' scores to plain LB because the page does not say public or private, but no note covers this sentence, so the record alone does not show whether 'public' is the author's word
- what_separated_top: 'Ranks 3, 6 and 7 ... trained on all data with long schedules'. For rank 7, i2 says only one of five fold models was replaced by an all-data model. The verifier edited this passage and kept the wording, so it was left as it is

## g2net-detecting-continuous-gravitational-waves

- solutions r13 summary: 'The author published the large-kernel inference notebook about a week before the deadline' reads as if rank 13 wrote the public notebook 'G2NET large kernel inference' (laeyoung) that ranks 10 and 22 link. The record and the notes do not say whether it is the same notebook, so the sentence was left unchanged.

## google-quest-challenge

- survey.limitations (outside the fields assigned, not changed): 'the one account of a submission without post-processing is a blog post' still carries the old i1 claim. The i1 check says the blog confirms the missed trick but does not say that raw outputs were submitted.
  - （2026-12-29、保守者）`survey.limitations` を、i1 の照合の注に合わせて直した（ブログは「65 位あたり」と書き、後処理なしで提出したとは書いていない）。ページは読んでいない。
- solutions r45 stack (outside the fields assigned, not changed): the tag 'simple-average' still carries the old 'plain average' claim. The verifier narrowed it to an average by the title only, because the page body does not say how the four models were combined (i7).

## human-protein-atlas-image-classification

- Insight i6 field_did still says that ranks 5 and 12 'found' that 1024 or 2048 forced batches too small to help, while the verifier note on i6 says rank 12 only guesses this. Insights are fenced, so it was not edited, and the r12 field now follows the note instead of the insight text.
- Top-level summary: 'several top teams report that they could not build a stable CV'. The record states this outright only for rank 3, and rank 8 reports a stable gap. No check covers the claim, so it was left as is.
- baseline: 'Nearly every team fine-tuned an ImageNet backbone on 512x512 images ... and added the public HPAv18 images'. The survey counts quoted beside it (44 and 34 of 56 teams) cover the backbone and the loss, not the image size or HPAv18 use. No check covers the claim, so it was left as is.

## humpback-whale-identification

- solutions r4 summary: 'keypoint matching supplies the top-1 prediction' has no qualifier, while i8 says it did so wherever enough matches survived, for over 80% of the final top-1 predictions. The r4 key_points give the 80% figure and no check covers i8, so I left it.
- solutions u1 summary: credits 0.954 to pseudo labels alone, as i6 does, while the u1 key_points credit pseudo labels plus a loss that suppresses new_whale responses. The record and notes do not settle which is right.

## indoor-location-navigation

- r9 sources: the note on the final submission notebook says 'Only the title was seen', while the corrected i5 says only its address names pseudo labeling. Source notes are outside the fields this pass covers, so it was not changed.

## instant-gratification

- r7 key point: 'the best of 2,000 gains 0.00077'. The i5 check note says its reading of the thread returned 0.0077 and calls the point not settled. The record and insight i5 both keep 0.00077, which fits the SD of 0.00025, so it was left unchanged.
  - （2026-12-29、保守者）スレッド 97047 を中継で読んだ。ページの文は「If we make 2000 randomized submissions, we expect an increase of LB 0.00077.」で、レコードの値が正しい。insight と判定は変えていない。

## jigsaw-multilingual-toxic-comment-classification

- baseline and solutions r59 summary: both say rank 59's models were built on the public notebooks. The i5 note says this was not clear from the extract the verifier read, but insight i5 still states it, so the correct wording cannot be decided from the record.
- solutions r6, what_didnt_work: 'the per-language post-processing that the other top write-ups describe' is broader than i2, where rank 6 says 'nearly all the top solutions' and only ranks 4, 5, 8 and 16 are cited. No check corrected i2, so it was left unchanged.
- what_separated_top: 'Most of the field blended variants of one XLM-R large recipe' is broader than i1 and i5, which rest only on the silver write-ups that were read (ranks 21, 34, 43 and 59). No check narrowed this wording, so it was left unchanged.

## llm-20-questions

- what_separated_top: 'Among the alpha agents, the order was set by' vocabulary coverage and search speed is stronger than i4 and i6, which put rank 1's 1259.9 against 1228.2 inside the rating noise and say no source read describes how alpha agents below the gold zone ordered splits and guesses. No check or correction addresses this sentence, so it was not changed.
- r21 summary says 'no keyword list', as i1 and i3 still do. The i1 verifier note says the rank 21 page mentions no keyword list either way. The insights were not corrected on this, so the summary was left in agreement with them.
- r1 stack still has the tag 'alphabetical-bisection', although the i1 check found that rank 1's page does not mention alphabetical order; r45 stack has 'llm-agent', although its post does not describe the agent. The stack field was outside the fields this pass covers.

## open-problems-multimodal

- what_separated_top, not changed because i1 has no verdict: it gives the fall of the public 4th team to 29th as an example of the field following donor-grouped CV, but i1 and the r29 entry say that team split its data by batch.
- what_separated_top, not changed because i1, i3 and i5 have no verdict: it says the teams that held or gained places used day-based or test-like validation, raw-count or single-cell inputs, and stacking. The record has exceptions: rank 88 gained 580 places with CatBoost alone, no ensemble and no raw-data features; rank 5 only used a weighted blend; rank 8 skipped the raw data.

## physionet-ecg-image-digitization

- leaderboard_note: 'Local validation ran 3 to 5 dB above the leaderboard for every team that reports both' conflicts with the record's own solution entries: rank 97 has CV 19.415 against 18.47 public (about 0.9 dB), and rank 24 has single-model validation of about 19.5 to 20 dB against about 19.1 to 19.5 public. No check or correction covers this claim, and the insights give the CV-to-leaderboard gap only for rank 4 (about 3.7 to 4.3 dB), so it was left unchanged. It needs a decision on narrowing it.

## rfcx-species-audio-detection

- insight i3 field_did still says rank 13 reached '0.943 public', although its own check note says the write-up does not name the board; insights are fenced, so not edited
- what_separated_top says ranks 1, 4 and 9 'rescaled the species columns to the test label distribution'; i1 says rank 4 only multiplied classes 3 and 18. i1 was judged supported, so no correction covers this and it was left
- what_separated_top says the silver teams used 'a one-class version of that rescaling or none'; i1 opens with the same wording but then reports that rank 38 scaled two classes (s3 and s7). The looseness is in the insight itself, so it was left
- solutions r1 what_didnt_work lists hand-labeling species the detector had missed as 'diminishing returns' without the species 18 exception that i4 and the r1 key point give; the record does not settle whether the source words it that way

## santa-2024

- r3 summary ('The team says the start mattered most') and r3 key_points (the start was 'the most important one' for sample 5): the quote in i1 reads 'Gave best-starting points for Sample 3 and 4 and the most important sample 5', which seems to call the sample, not the start, most important. The record and notes do not settle it; the rank 3 page would have to be re-read.
- r3 key_points: one says the three-category sorted start was the best for samples 3, 4 and 5, another says random parallel starts gave the best result for sample 3. This may be a difference between the team's two approaches; no insight or note resolves it.

## stanford-covid-vaccine

- what_separated_top opens with 'Almost everyone started from the same public AE-pretrained GNN notebook'. The baseline field names only ranks 1, 2, 3, 4, 6, 9 and 33 (7 of the 11 solutions listed), and rank 7 describes a custom architecture. No check or correction covers this sentence, so I left it unchanged.

## uspto-explainable-ai

- baseline: 'The silver write-ups read (ranks 28, 42, 47) ... scored about 0.41 to 0.50'. The leaderboard rows for these ranks were missing and the limitations field says their scores were not read; the rows seen only bound them between 0.64443 (rank 19) and 0.41049 (rank 49). The record does not show where 0.50 comes from.
- solutions r28 key_points: 'no query is run against an index to count false positives'. The verifier note makes the 'page does not say that none was made' point for rank 42 only, so it is unclear whether rank 28's page supports the flat statement.
- Insights i5 ('Rank 42 ran no search at all') and i7 ('never ran a query') still state flatly what the verifier note on i7 says the rank 42 page does not say. Insights are outside this pass, so they were not edited.

# 第5波の照合者が、直さずに報告した点

第5波の照合者（Opus）は、直さなかった点を作業の報告に書いた（13 コンペ、28 件）。上の一覧と違い、大半は照合者がページを読んだうえでの指摘である。2 件は「確かめていない」「読んでいない」という断りで、ページとの食い違いを見たものではない（`image-matching-challenge-2024` の 2 件目、`vesuvius-challenge-surface-detection` の 4 件目）。1 件は、報告のあとの突き合わせで直っている（`humpback-whale-identification` の 4 件目）。残りは、指摘の先の記述を直しておらず、別の読み手も確かめていない。
報告の該当する部分をそのまま載せている。上の「第5波で残った記述」と同じ記述を指しているものがある（`chaii`、`jigsaw`、`rfcx`）。

第5波が終わった時点で、次の 4 コンペは照合が終わっていなかった（未照合の insight は計 18 件）。今も残っているのは 1 コンペ、7 件。

- `stanford-ribonanza-rna-folding`（7 件すべて未照合）: 照合者の応答を、モデルの安全分類器が途中で止めた。照合ファイルは無い。別のモデルや別の手段でのやり直しはしていない。利用者が 2026-12-29 に、レコードを未照合の印を付けたまま残すと決めた。照合に回さないよう、`survey/kaggle_kb/queue/blocked.jsonl` に載せてある。
- `open-problems-multimodal`（6 件）、`humpback-whale-identification`（4 件）、`image-matching-challenge-2024`（1 件）: 取得の上限（16 回）で止まった。前の 2 件は上限を超えてから気づいて止めている（17 回と 18 回）。この 11 件は、2026-12-29 の仕上げの照合ですべて判定が付いた（下の「第5波の仕上げの照合で残った記述」）。

## arc-prize-2026-arc-agi-2

- （照合者）Left unchanged and not covered by a verdict: The r2 key point says the drafter was tuned on ARC3 traces; the page says ARC2 and ARC3.
- （照合者）Left unchanged and not covered by a verdict: The rank 46 page gives both 7 and 9 lost tasks for the 3bpw checkpoint.

## ariel-data-challenge-2025

- （照合者）Left unchanged, outside the correction rules: The rank 14 write-up does not say its 5.77 score came after the deadline, but solutions r14 and survey.limitations say so.
- （照合者）Left unchanged, outside the correction rules: In i1 field_did, rank 37's page says Optuna explored its hyperparameters, not that they scale the output.
- （照合者）Left unchanged, outside the correction rules: Rank 45's page also lists an undefined blend weight of 0.55 next to the 0.3 cap.

## chaii-hindi-and-tamil-question-answering

- （照合者）Two points outside the insights, left unchanged in the record: The r4 summary says all four backbones were first fine-tuned on SQuAD 2.0. The fetched answer names InfoXLM, RemBERT and XLM-RoBERTa for that stage, not MuRIL.
- （照合者）Two points outside the insights, left unchanged in the record: r21 key_points applies the CV 0.68 threshold to folds. The fetched answer says it applied to whole five-fold models.

## foursquare-location-matching

- （照合者）Left unchanged and worth a look: solution r2 names a member 'ria', while the pages read show 'rii' / no9more9ria10 as the 2nd place member and 'Ria~' (emiria) at 10th.

## google-quest-challenge

- （照合者）Left unchanged because no insight states it: the rank 22 solution summary and key point say each column was binned with pd.cut, but the page's code bins only the columns in its best_bin_dict.

## humpback-whale-identification

- （照合者）Problems I saw in unchecked insights and left unedited, for the next verifier: i1 impact says "Single classifiers at ranks 1 to 3". The rank 3 post does not say its 0.965-0.968 is a single model, and the pudae repository builds its submission from several similarity files.
- （照合者）Problems I saw in unchecked insights and left unedited, for the next verifier: i5 says rank 2 trained every backbone at 512x512. Its README table has no score for seresnext101 at that size. It also gives no opinion on size, so "found the wide input better" is only a reading of the table.
- （照合者）Problems I saw in unchecked insights and left unedited, for the next verifier: i4 says rank 9 set the threshold to about 30% new_whale. The post calls this "another way" to determine the threshold and does not clearly say it was the one used.
- （照合者）Problems I saw in unchecked insights and left unedited, for the next verifier: what_separated_top says ranks 1 to 3 fed 2:1 crops. The rank 3 post gives no input shape, and its README lists image size 320.
  - （2026-12-29）このあとの突き合わせで、`what_separated_top` は 1 位と 2 位だけを挙げる文に直っている。

## image-matching-challenge-2024

- （照合者）One error in i5 is known and left in place: rank 8's page says one image was rotated every 90 degrees and matched again after correction, but not that the rotation with the most matches is kept.
- （照合者）Not checked: the claim in i7's title and field_did that Doppelgangers failed for ranks 1, 3, 4 and 5. The arXiv paper (rank 160), the rank 28 README and the public notebooks were also not read, so field_did claims resting on them are unchecked.

## jigsaw-multilingual-toxic-comment-classification

- （照合者）Left unchanged: baseline, the r59 summary and i5 field_did say rank 59's models were built on public notebooks. The page extract only says the notebooks were cited as sources of ideas.

## open-problems-multimodal

- （照合者）Likely corrections for the second run (record left unchanged, since there is no verdict yet): i6 impact says rank 88's rise is 'credited mainly to the integer day'. The author only writes 'I guess that was an important reason'. winners_did and the r88 summary and key point ('a key reason') may need the same softening.
- （照合者）Likely corrections for the second run (record left unchanged, since there is no verdict yet): baseline says a public notebook put the winner at about 200th. His blog says he recalls not even making the top 200 at first.

## rfcx-species-audio-detection

- （照合者）Left unchanged because they do not follow from a correction: what_separated_top says rank 4 rescaled the species columns to the test distribution, but its write-up describes only multipliers on classes 3 and 18.
- （照合者）Left unchanged because they do not follow from a correction: what_separated_top and i1 field_did call the silver version 'one-class', but rank 38 scaled two classes.
- （照合者）Left unchanged because they do not follow from a correction: i3 field_did and solution r13 call rank 13's 0.943 public, but the write-up does not name the board.

## stanford-ribonanza-rna-folding

- （照合者）Two wording problems found but not corrected in the record: i3 and the rank 1 key point: the rank 1 page describes the SN weight as a sampling weight for drawing batch elements, not a loss weight, and says loss weighting by SN gave no improvement.
- （照合者）Two wording problems found but not corrected in the record: The baseline field and the rank 3 key point say rank 3 took its folds from the public notebook, but the page only says the data was split in 4 folds similar to that notebook.

## uspto-explainable-ai

- （照合者）Left unchanged: the i6 title says the silver zone stayed on title words and CPC codes, while its own field_did names rank 12 as an exception and says rank 28 used abstract and claims keywords.

## vesuvius-challenge-surface-detection

- （照合者）Left unchanged and not confirmed: `baseline` credits the rank 18 deck with MedialSurfaceRecall loss and hysteresis, closing and dust-removal post-processing for the host baseline. Two reads of the deck found only 1200 epochs, Skeleton Recall loss, strong augmentation and unspecified post-processing.
- （照合者）Left unchanged and not confirmed: The r1 summary and i4 field_did say the public leaderboard misled rank 1. The quotes I read say it 'trusted (overfitted) on probability fusion' and do not name the public leaderboard as the cause.
- （照合者）Left unchanged and not confirmed: The rank 35 page gives 0.604 public and 0.587 private, which conflicts with the leaderboard's 0.60453. The record already notes this in its limitations.
- （照合者）Left unchanged and not confirmed: The rank 113 page was not read. i1 cites it only as a search summary, in why_it_mattered.

# 第5波のレコード 2 件を、別の系統のモデル（Codex）が読んで挙げた点

2026-12-29 の記録の点検で、点検者（Codex、gpt-6.3-astra）が `arc-prize-2026-arc-agi-2` と `google-quest-challenge` のレコードと照合ファイルを読んだ（Web の取得なし）。2 件とも、要約が insight より多くを言っている箇所があった。レコードの中の記述で決まる 5 か所は保守者が直した（各レコードの照合ファイルの `corrections` に `summary fields (maintainer, …)` で始まる行がある）。下は、出典を読まないと決まらないので残した 4 点。点検の出力は `docs/guardrail_audit/trail_review_codex_kb_wave5.md`。

## arc-prize-2026-arc-agi-2

- （点検者）i3 chooses seven lost tasks where the i3 check note reports both seven and nine for the 3bpw checkpoint on the rank 46 page.
- （点検者）i5 dismisses same-context disagreement too strongly given its own 20% rescue rate.

## google-quest-challenge

- （点検者）baseline says that the rank 45 team's '13 or more' vanilla models scored about 0.385 to 0.387; the count is absent from the r45 solution entry.
- （点検者）i4 (supported): its claim that the other teams used no external data was checked on the pages of five of the eight other teams; the check note says it was not asked of the pages of ranks 2, 6 and 9.

# 第5波の仕上げの照合で残った記述

2026-12-29 に、第5波で取得の上限に当たった 3 コンペ（`open-problems-multimodal`、`humpback-whale-identification`、`image-matching-challenge-2024`）の未照合 11 件を、仕上げの照合者（Opus）が照合した。1 回目（実行 `wf_c3e3e7b3-fa9`）で 9 件に判定が付き、`open-problems-multimodal` の残り 2 件は 2 回目（第6波の実行 `wf_58bb4aab-32a` の先頭）で付いた。下は、そのとき直せずに残った記述。
「突き合わせ」は、照合のあとで別のエージェント（Opus）が、Web を取得せずに要約と insight を突き合わせて残したもの（1 回目 3 件、2 回目 1 件）。どれも未確認。
「照合者」は、仕上げの照合者が、直さずに報告したもの（1 回目 14 件、2 回目 7 件）。ページを読んだうえでの指摘と、「このページは読んでいない」という断りが混じっている。別の読み手は確かめていない。
1 回目の `open-problems-multimodal` の突き合わせの 1 件目（what_separated_top の 2 文目）は、2 回目の突き合わせが直した。同じく照合者の 3 件目（shu65 のリポジトリを 1 位のコードとして扱っている点）は、2 回目の照合者が 1 位の著者のブログを読み、ブログがリポジトリも順位も名指ししていないことを確かめたうえで、照合の注に書いた。

## humpback-whale-identification

- （照合者 1 回目）solutions r68 summary: says the six weighted submissions gave 0.92248 public and 0.92761 private; the README lists these two scores but, as extracted, does not say that they belong to the final ensemble.
- （照合者 1 回目）solutions r31 summary: says a DenseNet121 Siamese model reached 0.937 to 0.938 public; the page labels only 0.938 as public, and 0.937 has no label.
- （照合者 1 回目）solutions r68 key_points and i4 field_did: call the thresholds 0.99 and 0.94 fixed; the README says only 'Threshold: 0.99 and 0.94 with bootstrapping'.
- （照合者 1 回目）i1 field_did and why_it_mattered: the statements on ranks 4, 5 and 10 (Siamese networks inside larger systems), rank 25 (CosFace, and the comment on planar flukes), u1 (softmax about 0.86) and u2 (about 0.65) were not checked in this run.
- （照合者 1 回目）i4 field_did: the statements on rank 17 (no validation set, untuned threshold) and rank 25 (30% rule) were not checked in this run.
- （照合者 1 回目）i5 field_did: the statements on rank 17 (448x448 to 768x256, 0.786 to 0.879) and rank 25 (448x448 comparable with 256x748) were not checked in this run.
- （照合者 1 回目）i8 field_did: the statements on rank 7 (Hessian-AffNet and HardNet) and on ranks 17 and 25 (no local feature matching) were not checked in this run.

## image-matching-challenge-2024

- （突き合わせ 1 回目）solutions r13 `stack` still has the tag 'rotation-invariant-features', while corrected i5 calls that part a 'rotation-resistant model'. `stack` is not among the fields this pass covers, and the notes do not say whether the tag is wrong, so it was left unchanged.
- （照合者 1 回目）solutions r6 summary: says SuperPoint+SuperGlue is used for rotation and overlap detection; the rank 6 page, as read through the fetch tool, says only that a 'lightweight' sparse feature detection and matching method determines the image rotation, and refers to the team's IMC 2023 write-up for details, without naming the models for that step.
- （照合者 1 回目）i5 field_did: says the rank 28 README describes no rotation step; the README was not read in this check, so this was not checked.

## open-problems-multimodal

- （突き合わせ 1 回目）what_separated_top, second sentence: 'The teams that held or gained places on private had ..., rebuilt the inputs ..., and stacked model families' reads as if every such team did all three. The insights credit each practice only to some ranks (i5: 2, 4, 6, 8, 13; rank 88 rose 580 places with no ensemble). No check or correction narrowed this wording, and the record does not say which teams held or gained places for each practice, so it was left unchanged.
- （突き合わせ 1 回目）solutions r4 key point: 'the SVD of the NeurIPS 2021 'Novel' method' names the same competition that the i4 check could not find on rank 5's page. No verdict covers rank 4's use of the name, so it was left unchanged.
- （照合者 1 回目）solutions r5 summary: says the method comes from the NeurIPS 2021 competition; the page says only 'the top method of last year' and 'made some adjustments', and does not name NeurIPS 2021.
- （照合者 1 回目）solutions r13 stack: lists 'raw-counts'; the page lists the raw counts under 'Extra Data' and does not say which model uses them.
- （照合者 1 回目）solutions r1, and the rank 1 parts of i3, i4, i6 and i7: treat the shu65 repository as the rank 1 team's code; neither code file read states a rank or a submission, and no page tying the two was read. Not checked.
- （照合者 1 回目）i3, i4, i5 and i6 field_did: the statements on rank 826 (all four), rank 41 (i4, i5, i6), rank 88's SVD components (i4) and rank 21 (i4) were not checked, because those pages were not read in this pass.
- （照合者 1 回目）what_separated_top, baseline and leaderboard_note: the statements on ranks 29, 41 and 826 were not checked. No full pass over the summary fields was made; only the claim repeated from i5 was corrected.
- （照合者 2 回目）survey.limitations: says rank 1 is described from 'three files and the README'; a fourth file, multi_encoder_decoder_module.py, has now been read and added to the r1 sources.
- （照合者 2 回目）leaderboard_note and solutions r826 (team, summary): call the 826th-place author a solo entrant; the blog confirms public 47th and private 826th but, as the fetch reported it, does not say the author competed solo.
- （照合者 2 回目）solutions r826 what_didnt_work and insight i3 field_did: i3 says rank 826 added one overfit raw-data model to its blend; the blog says somewhat overfit models trained on raw data were effective in the ensemble, without giving the number as one. i3 already has a sealed check, so it was not edited.
- （照合者 2 回目）solutions r1 summary: says the author's best local-CV 'model' was also his best private model; the blog says only that the one with the best local CV had the best private score, without saying whether it was a single model or an ensemble.
- （照合者 2 回目）solutions r29 source note: says the linked notebook's name gives private 39th; the page has 29th in its title and 39th in that link, which agrees with the note. No change needed.
- （照合者 2 回目）i1 field_did: the statements on ranks 4 and 41 were not checked.
- （照合者 2 回目）i7 field_did: the statements that ranks 4 and 7 reduced the Multiome targets and that rank 6 mixed correlation and MSE were not checked; rank 8's page lists PCA-reduced targets as an option without saying for which task.
- （突き合わせ 2 回目）solutions r4 summary says the three-layer stack contains 'kernel ridge', while its key point and insight i5 list 'ridge' in the stack and give kernel ridge only as a single-model CV score. The record and notes do not settle which is right, so it was left unchanged.

# 第6波で残った記述

2026-12-29 に、第6波の 24 コンペを調査して照合した。照合のあとで別のエージェント（Opus）が、要約と訂正後の insight を突き合わせた。この波から、突き合わせは、レコードが示す以上のことを言っている文（「上位のチームは」「すべて」「ほとんど」）も狭める。下は、そのとき直せずに残された記述（19 コンペ、33 件）。
上の一覧と同じく、報告をそのまま載せている。Web の取得はしていないので、どれも未確認。
4 件は、突き合わせの担当が触れない欄（`survey.limitations` と `sources` の注）にあり、レコードの中の記述だけで決まる（`llm-prompt-recovery` の 1 件目、`mitsui-commodity-prediction-challenge` の 1 件目と 2 件目、`santa-2025` の 1 件目）。この 4 件は、2026-12-29 に保守者がレコードの記述に合わせて直した（各レコードの照合ファイルの `corrections` に `summary fields (maintainer, …)` で始まる行がある）。下の一覧には、報告のまま残してある。

## arc-prize-2026-arc-agi-3

- baseline: 'Unchanged copies drew about 26 on the public board' fits rank 31's mean of 25.77 and rank 20's 26.11, but BeaconTwins' three draws (31.90, 29.79, 26.58) average higher. Both figures are in the sentence, and the record does not say which is more typical, so it was left as is.

## benetech-making-graphs-accessible

- solutions r5 summary says 'CACHED tick detection', while insight i1 says rank 5 took label positions from CACHED; the notes do not settle whether it was ticks, labels or both
- solutions r2 summary says phase 1 used about 700k self-generated plots, while insight i4 and the r2 key point give the full phase 1 mix as about 900k including host and public charts; incomplete rather than contradicted by a check, so not changed
- baseline says ranks 1, 3 and 40 start from the nbroad notebook or its output format, and that nbroad later shared matcha-base checkpoints; the insights do not state either directly, and no check covers them, so not changed

## birdclef-2022

- Insight i1 winners_did still says rank 1 blended BirdNET with 'SED models from four members', while its check note says only 'models' and the survey limitations say the other members' models were not read. Insights are fenced, so it was not edited.

## birdsong-recognition

- solutions r5 key_points: 'SED models trained on 10 to 30 second clips' was left as is. The i7 check changed the title range from 10-30 to 12-30 seconds and gives 12 and 15 seconds for rank 5's final PANNs models, but the notes do not say whether 10 to 30 seconds is the write-up's wording for its experiments.

## bms-molecular-translation

- leaderboard_note: 'rank 6 reports very little shake-up' appears nowhere else in the record (the rank 6 entry and i8 do not state it for rank 6, and i8 says only that shake-up was small). Left unchanged because it cannot be confirmed or refuted without the source.

## byu-locating-bacterial-flagellar-motors-2025

- solutions r2 summary says the nnU-Net was trained 'from scratch'. The i3 check found no quote for this, but the insight still states it, so it was left unchanged.
- solutions r20 key_points give YOLO11L with CV 0.968 in one line and kNN + Delaunay with the same public and private scores (0.856 / 0.843) but CV 0.966 in another. The record does not show whether these are the same run.

## cafa-6-protein-function-prediction

- leaderboard_note: 'The hosts rescored the leaderboard once during the competition after fixes to the GO graph processing and the IA file' - no insight, solution entry or source note in the record states this, so it could not be checked and was left unchanged. The removal of teams is only partly backed, by the source note 'leaderboard cleaned'.

## child-mind-institute-problematic-internet-use

- baseline: 'Near the deadline they turned into large blends' has no support elsewhere in the record or in the verifier notes, and nothing there contradicts it; left unchanged

## godaddy-microbusiness-density-forecasting

- solutions r1 what_didnt_work: 'in hindsight the author would have trusted his elimination process more'. The i3 check did not find that rank 1 prefers CV to fitting the leaderboard, but the record and notes do not show whether 'elimination process' means the same thing, so the text is unchanged.

## google-universal-image-embedding

- LAION-2B weights at rank 5: the i1 check says its fetch returned no LAION-2B statement for rank 5, but insight i1 and the r5 summary and stack still state LAION-2B. what_separated_top follows the insight and lists rank 5 among the LAION-2B teams. The record and notes do not settle it, and insights are fenced.

## hpa-single-cell-image-classification

- leaderboard_note: 'Rank 5 says it was above the eventual winner on the public leaderboard for a time' appears in no insight, solution entry or verifier note, so it could not be cross-checked; left unchanged

## llm-prompt-recovery

- survey.limitations still says 'Rank 3's use of 'lucrarea' is known only from a member's comment under the 1st place write-up'. The i1 correction contradicts this: rank 3's published mean prompt contains the word. I did not edit it because the field is outside the list in the task; it should be fixed.
- baseline: 'Gemma starter notebooks scored 0.38 to 0.49 according to a search summary' has no matching source. The only search-summary source is the Zhihu recap, whose note says that nothing in the record rests on it.
- solutions r5 key point and what_didnt_work say that the appended '</s>' tokens gave nothing on the leaderboard, while insight i1 says 'no such gain'. The record and the notes do not settle which is exact.
- solutions r1 summary says 'lucrarea' has 'nearly the same effect' on the embedding as '</s>', while its key point calls it 'a weaker substitute'. The notes do not settle which wording the write-up supports.

## mitsui-commodity-prediction-challenge

- Top-level sources[] note for takeshimorimura's mlp-baseline-cv notebook still says rank 5 credits it 'for its loss and training set-up'. The i2 check narrowed this to the loss only. Not changed, because source notes are not among the fields this pass covers; the correct wording is 'for its loss'.
- survey.limitations still says 'several authors attribute part of the result to luck', while the solution entries record this only for rank 26. Not changed, because the field is not among those this pass covers.
- leaderboard_note says the public-to-private movement of the teams read is not known. This holds for ranks, but rank 15's public score (0.134) and private scores are in the record. Not changed, because it does not overstate and the intended meaning (rank or score) is not stated.

## nfl-health-and-safety-helmet-assignment

- leaderboard_note: 'Rank 4 weighs private and public 0.77 to 0.23 when it combines them into one test score' appears in no insight, solution entry or verifier note, so it could not be confirmed from the record; left unchanged
- solutions r9 key_points: 'The YOLO detector was the main gain' is not worded that way in i4 or the verifier note, which give only the 0.057 and about 0.1 gains; left unchanged

## predict-ai-model-runtime

- solutions r97 and baseline: they say the layout model is the public TF-GNN starter and the solution joins two public notebooks. i1 says 'trained the TF-GNN starter', while i5 says 'a TF-GNN model inspired by the starter notebook'. The insights differ, so the wording was left.
- solutions r97 what_didnt_work: 'GPUs gave little or no speed-up for TF-GNN training' is not covered by any check, and the i1 note quotes TPUs for the layout training. Left as it is.
- solutions r97 key point: '4-core CPUs' was removed from the checkpointing statement. The record does not settle whether that hardware applied to tile inference.

## predict-energy-behavior-of-prosumers

- baseline: rank 39 starting from vitalykudelya's notebook and rank 5 using rafiko1's XGBoost starter appear only in the baseline field; no insight, solution entry or verifier note confirms or contradicts them, so they were left as they are
- i1 field_did says rank 39 fell back to raw and ratio-to-lag targets for business consumption, while the r39 key_points also list a (raw + diff + deic)/3 blend, which includes the per-EIC target. The record does not settle which is complete, and insights may not be edited, so both were left

## santa-2025

- survey.limitations still says 'No public notebook was read: the public baseline rests on search summaries of the code page', but the verifier changed the code page and santa-inside-box to fetched (metadata and scores only, no code). The field is outside the list in the brief, so it was not edited.
- The verifier did not check the rank 31 claims, so the r31 summary was aligned with the text of i1 and not with a confirmed source reading.

## tensorflow2-question-answering

- solutions r2 summary says the author 'names this as the main difference from other solutions'. The i1 check note says the author only guesses that sampling made the difference to most other solutions. Insight i1 carries the same wording as the summary and its verdict is supported, so I left the summary unchanged.

## understanding_cloud_organization

- Insight i2 field_did still says that rank 22's per-mask-type model 'was not submitted', while i3 and the r22 entry give it a public and a private score and call it unselected. Insights are fenced, so it was not changed.
- baseline: the first sentence describes a typical pipeline (encoders, input sizes, BCE + Dice) without naming its source. The field already says that the public notebooks were not read, and the record does not show which source gives the 320 x 480 lower size for the public baseline, so it was left as is.

# 第6波の照合者が、直さずに報告した点

第6波の照合者（Opus）は、直さなかった点を作業の報告に書いた（24 コンペ、117 件）。上の「第6波で残った記述」と違い、照合者がページを読んだうえでの指摘と、「このページは読んでいない」という断りである。照合者は指摘の先の記述を直していないが、そのあとの突き合わせか保守者が直したものが混じっている（例: `birdsong-recognition` の what_separated_top、`siim-acr-pneumothorax-segmentation` の what_separated_top の 3 件、`llm-prompt-recovery`・`mitsui-commodity-prediction-challenge`・`santa-2025`・`tensorflow2-question-answering` の `survey.limitations` と `sources` の注）。どれが直ったかは数えていない。拾う前に、レコードの今の記述を見る。別の読み手は確かめていない。報告の該当する部分をそのまま載せている。
保守者が確かめたのは 1 件。`nfl-health-and-safety-helmet-assignment` の 5 件目は「順位表を読んでいない」という断りで、2026-12-29 に保守者が順位表を読み、22 位 0.793、25 位 0.762、金の下限（11 位）0.858 がレコードと合うことを見た。同じ文の「銀のチームはフレームごとに 1 つの変換を当てて 1 回だけ投票した」は確かめていない。

第6波の 162 件に、未照合の insight は無い。1 件は `unverifiable`（出典が読めなかった、という判定）になった。

- `mitsui-commodity-prediction-challenge` の i6 は `unverifiable`。3 位についての記述を載せたページが読めなかった（解説記事は直接の取得を HTTP 403 で断り、3 位の投稿は中継から 404 と CAPTCHA の通知が返った）。断られたページを中継に通すことはしていない。7 位についての部分は、7 位のページで確かめてある。
- `nfl-health-and-safety-helmet-assignment` の i5 は、照合者が取得の上限（16 回）で残し、同じ実行の中の仕上げの照合者が判定を付けた（`partial`）。
- `cafa-6-protein-function-prediction` の照合者は、応答を 1 回、モデルの安全分類器に止められた。システムが「同じ内容を出し直さない」と伝えて続行させ、照合者は 7 件すべてに判定を付けて終えた。止められた中身は読んでおらず、やり直しもしていない。`stanford-ribonanza-rna-folding` のときは照合者がそこで終わったので、扱いが違う。

## arc-prize-2026-arc-agi-3

- i5 why_it_mattered: says there was one submission per day and that the public board covered half of the 110 hidden games. Not checked: the overview page was not read again. Thread 765116 mentions only 'the two halves of the hidden game set'.
- i2 winners_did and solutions r5: say that rank 5 used an int4 KV cache. Not confirmed: the question to the rank 5 page included it, but the answer did not address it.

## benetech-making-graphs-accessible

- solutions r3 key_points (scatter): says private 0.28 and 'CACHED for ticks and labels'; the page gives 0.28 in its table but 0.29 in its text, and says only that CACHED takes care of 'the other useful elements'.
- solutions r3 key_points (validation): says Matcha and the classifiers were refit 'on all extracted data'; the page says 'fullfit on all the data'.
- i3 field_did and solutions r20: about 25% of rank 20's predictions score zero because of a wrong count, and it had no correction step. Not checked: the rank 20 page was not read again (budget).
- i2, i6 and i8 field_did: statements about ranks 13 and 20 (no synthetic data beyond the host's, no validation scheme, external data untried, ICPR data for OCR). Not checked: neither page was read again (budget).
- i1 field_did and baseline: the public Donut and Matcha notebooks used the end-to-end model for every chart type, with 0.44 and 0.65 public. Not checked: the notebooks and thread 398234 were not read.
- i7 winners_did, solutions r4 key_points and survey.limitations: attribute the 60% private scatter share to another participant's probing. The deck sentence quoted back is hearsay ('だったらしい') and does not itself name who probed.

## birdclef-2022

- i1 field_did and why_it_mattered: say the host had not expected BirdNET to score well, that BirdNET uses vastly more training data, and that non-BirdNET submissions are on par. Not checked: the host thread (discussion/326994) was not read again.
- i2, i4, i6 and i7 field_did: the statements about ranks 50 and 65 (thresholds, pseudo labels, noise augmentation, CV) were not checked; neither write-up was read again.
- i2 and i4 field_did, and the new rank 23 clause in what_separated_top: the statements about rank 23 (quantile thresholds for four species groups, PaSST distillation) were not checked; the write-up was not read again. The what_separated_top clause repeats the record's own i2 text.
- i3 field_did: says rank 43 copied files without listening to or cutting them. Not checked: the fetch did not ask about it.
- solutions r2 stack: lists 'sed'. The fetch reported that the rank 2 page never calls its own pipeline SED, only a mixture of two pipelines.
- leaderboard_note: calls the listed scores private. The fetched leaderboard page does not label them private or public; the values themselves match.

## birdsong-recognition

- baseline: says ttahara's ResNeSt50-fast notebook trained with BCEWithLogitsLoss on random 5-second log-mel crops. Not checked: the notebook page came back through the proxy without its code.
- what_separated_top: says 'No team had a trustworthy CV'. The rank 18 write-up reports 'a relatively good CV LB relationship', and its two best CV submissions were its two best on public and private.
- i3 field_did: says a nocall class did not help ranks 2 and 5 and that rank 8's nocall classifier failed. Not checked: the calls to those pages did not ask about it.
- i3 and i7 field_did: statements about the 114th place team (speakerdeck slides, sqrt4kaido blog) rest on search summaries. Not checked.
- i7 field_did: says the gold teams at ranks 2, 3, 4 and 8 used plain 5-second classifiers. The rank 2 page gives 5 seconds for its main models and 2.5 seconds for one; rank 8 crops 5 seconds. Not checked for ranks 3 and 4.

## bms-molecular-translation

- solutions r3 key_points (best single model): says the LB 0.74 model used pseudo labeling. The page lists pseudo labeling among the key components but does not say whether the 0.74 model used it, and no row of its table has LB 0.74.
- solutions r10 key_points (image perturbation): says 'up to 5 times'. The page says 'we do 5 iterations of image perturbation'.
- i7 gap_type: says 'novel_idea'. The rank 5 page calls noise injection 'a very old regularization technique'.
- i6 field_did: says that rank 3 tried atom and bond detection and dropped it. Not checked: the calls to the rank 3 page did not ask about it. The rank 8 half of the sentence is confirmed.
- i1 field_did: says that gold rank 10 also used a first-valid chain. Not checked: the call to part one of the rank 10 write-up did not ask how the replacement order works. The rank 6 half is confirmed.
- i4 field_did: rank 50 was taken out of the list of write-ups that describe no training on long strings. Not checked: the call to the rank 50 page did not ask about long strings.

## byu-locating-bacterial-flagellar-motors-2025

- solutions r2 key_points: says '5-fold CV only pruned early design choices'; the rank 2 page says CV weeded out bad design choices, and it also used the 5-fold models for label correction and CV for threshold sweeps.
- what_separated_top: says ranks 1 to 4 used a 'hand-corrected' set; ranks 1, 2 and 3 state label corrections, and I did not check whether the rank 4 page states any.
- i5 field_did: says rank 17 found 'stride-4 P2 features' really important; the page says P2 features were important but gives no stride for P2, and it puts the head at P3 (stride 8).
- i4 and i5 field_did: the rank 44 details (confidence threshold 0.7, tuned box-based 3D NMS) were not checked, because the rank 44 page was not read again.
- solutions r2 summary and i3 winners_did: say the nnU-Net was trained 'from scratch'; the reader answered yes for the whole claim but returned no quote for these words, so this detail is not confirmed separately.

## cafa-6-protein-function-prediction

- solutions r3 key_points: says unknown negatives are set to NaN and masked from the loss, without a limit. The page says only the conditional models keep NaN in training; the raw models fill NaN with 0.
- i1 why_it_mattered: says the non-experimental annotations were the strongest single signal. Not checked: no page was asked this. Rank 41 only says GOA gave the largest boost among its external sources.
- i1 transfer: advises feeding reliability metadata into the stacker. The rank 11 page reports a variant without the evidence-code features, and with richer BLAST pair-level features, that scored higher (0.42522 against 0.42114). The two changes are not separated. The impact field now states this.

## child-mind-institute-problematic-internet-use

- i4, i5 and i6 field_did, and solutions r19: what rank 19 did (columns with over 30% missing dropped, 21 features left, IterativeImputer, rows without a target removed) and its rise of more than 2,000 places. Not checked: the rank 19 write-up was not fetched.
- i5 why_it_mattered: missingness follows which instruments a child was given (host thread, discussion 538235), and many columns have more than 30% missing values. Not checked: neither the host thread nor the data page was fetched.
- i6 field_did: the write-ups of ranks 1, 2, 3, 4 and 6 do not mention pseudo-labeling. Not checked: those pages were read, but not asked about this.
- i1 field_did: rank 6 reached gold without repeated CV. The page gives StratifiedKFold with n_splits=5 and says nothing either way about repeats or several seeds.
- i6 title: validation stayed on the original labels. The rank 5 page states this. Not checked for rank 7.

## godaddy-microbusiness-density-forecasting

- baseline, i2 field_did, i2 impact, i2 evidence notes, survey.limitations and the record's sources: they say the private scores 4.3792 and 5.8904 come from search summaries (access: search_summary). Both notebook pages could be read through the proxy and show these private scores. The 4.3792 page also shows a 'Best Score' of 4.3599 (V2), which the record does not mention.
- solutions r1 key point 1: gives the three models as 4, 3 and 2 months ahead. The page labels them that way too, but its introduction speaks of 3, 4 and 5 months.
- solutions r35 what_didnt_work: says capital markets indicators 'did not drive registrations'. The page wording returned by the fetch is that they 'also had little effect'.
- field_did of i1, i2, i3, i5 and i6 on ranks 10, 11, 44 and 48 (no use of the public leaderboard, no validation scheme described, single pipeline, no lag described, blend chosen by public score): not checked, because those four write-ups were not fetched again.
- baseline and sources: the private score 6.4025 of the VAR notebook was not checked; the page was not fetched.

## google-universal-image-embedding

- what_separated_top: says almost every team read used a CLIP encoder with an ArcFace-trained 64-dimension projection; the papers of ranks 4 and 6 describe 512 and 256-dimension heads reduced by PCA, and rank 13 distilled a 256-dimension embedding into 64.
- solutions r2 key point: gives 0.662 for the frozen backbone, 0.666 with flip at inference, 0.670 with the dynamic margin; Table 2 of the paper gives 0.662 public / 0.666 private without flip and lists flip only in the last step (0.707 to 0.713 public). The write-up's wording on 0.666 was not checked.
- i2 transfer: advises a backbone rate 100 to 1000 times below the head's; rank 1 used an initial rate only 10 times lower.
- i6 transfer: advises interpolated position embeddings; the rank 1 write-up does not mention interpolation.
- i2, i6 and i7 field_did: the statements about silver ranks 28 and 37 were not checked, because those pages were not read again.
- i1 winners_did: LAION-2B for rank 5 was not confirmed; the fetch of the rank 5 page returned only 'OpenCLIP ViT-H/14 224x224'.

## halite

- i1 field_did and baseline: say the public Optimus Mine Agent notebook shows 891.9. Not checked, because the notebook page was not fetched.
- what_separated_top: says gold and silver teams alike built on the same public mining formula. Not checked, because no call asked about it.
- solutions r1 (summary and key_points): do not mention that rank 1 hunts himself. His page says zero-halite ships move towards the nearest non-zero-halite ship when they have a chance to reach it, and that he boxes in opponents with a tactic very similar to Kha Vo's team. This is an omission, not a contradiction.

## hpa-single-cell-image-classification

- what_separated_top: says the silver-zone write-ups read stopped at one image-level model whose CAM or prediction is read out per cell; the rank 12 (silver) page describes cell-level classifiers multiplied with an image-level classifier.
- solutions r4 summary and key point: say a cell's confidence is 0.7 x cell confidence + 0.3 x mean of the other cells of its image, for all cells; one reading of the page was that this weighting applies only to extreme outliers. I did not check this further.
- baseline: says unmodified Puzzle-CAM entries finished 21st to 31st; the rank 31 entry is described in this record as CAM with DRS and dropout, and the rank 24 page says 'without much modification'. The rank 31 write-up was not read, so this was not checked.
- i1, i2, i4, i5, i7 field_did: statements about rank 31 (no cell labels, CAM only, DRS and dropout, no border-cell treatment, one-fold validation) were not checked, because its write-up was not read. Its score of 0.46968 was confirmed on the leaderboard.
- baseline, i1 and i3 field_did: the public cell-wise notebook (0.354, tiles that inherit the image label) rests on search summaries and was not checked.

## llm-prompt-recovery

- i1 title and what_separated_top: they tie 'lucrarea' to ranks 1 to 5. The rank 10 write-up prints a 0.67 private mean prompt that also contains 'lucrarea' many times, without explaining it. The word also shows up inside its method notes, so part of this may be a page artifact.
- survey.limitations: says rank 3's use of 'lucrarea' is known only from a member's comment under the 1st place write-up. The rank 3 write-up itself prints a mean prompt with the word in it.
- what_separated_top: says the silver teams appended the public 0.63 mean prompt 'unchanged'. This fits rank 19. The rank 42 page fills its predictions into a template built on that prompt.
- i5 field_did: says that neither silver team gated a prediction or compared output kinds with the mean prompt. The rank 42 page describes neither. Not checked for rank 19.

## lux-ai-season-3

- solutions r10 summary and insight i4 field_did: they tie about 80k steps per second to the 1.8M-parameter submission; the page gives 80,000 steps/sec as a general benchmark, not one specific to submission #1.
- baseline and insight i1 field_did: Relicbound 'Private Score 1369.7' (and 'Best Score 1525.3' in baseline); not checked, the notebook page was not fetched again.
- insight i7 field_did: 'No other write-up read describes a mixed submission or any step to limit what its replays reveal'; not checked, the other pages were not asked about it.
- summary and insight i1 why_it_mattered: eleven rule parameters are drawn at random per game; not checked, the overview page was not fetched again.

## mitsui-commodity-prediction-challenge

- sources[] note for takeshimorimura/mlp-baseline-cv: says the rank 5 write-up credits it for its loss and training set-up; the rank 5 page credits only the loss.
- sources[] note for the dev.to diary: says it 'States that the test data contains training data'; the page says 'It appears that the test data contains training data'.
- solutions r3 (summary, key_points): one model per target, limited feature set, public leaderboard not chased; not checked, because the study note answered 403 and the rank 3 write-up returned 404 with a CAPTCHA notice.
- i4 field_did, survey.limitations: the index lists 1,711 teams; not checked, the index file was not read again (the leaderboard pagination does read 1,126).
- solutions r8 key_points: 981 features by the write-up's count; the page does say 981, but the parts the fetch reported (587 raw + 424 lagged) add up to 1,011.

## nfl-health-and-safety-helmet-assignment

- sources[] note of github.com/qAp/nfl_helmet_assignment_kaggle: says 'Local validation table'; the README heads the table 'Evaluation on selected train samples'.
- i1, i3, i4, i6 and i7 field_did: statements about the write-ups of ranks 22 and 25 (and rank 39 in i1 and i4), including the scores 0.793 and 0.762 in i4, were not checked; those pages were not read.
- i2 field_did: statements about ranks 22, 25 and 39 were not checked; those pages were not read.
- i2 why_it_mattered: that rank 4 names player height as a problem was not checked; the page was read but not asked about it.
- what_separated_top: the scores of ranks 22 and 25 (0.793, 0.762), the gold cutoff 0.858 and the statement that the silver teams fitted one transform per frame and voted once were not checked; the leaderboard was not read.

## predict-ai-model-runtime

- solutions r7 summary: says 'Tile came from public code'; the page says the tile approach was 'quite similar to the official code'.
- solutions r97 summary and key points: say the work went into running both models on limited CPU hardware, with checkpointing on 4-core CPUs; the fetched answer quotes 'I trained the layout model on TPUs'. The CPU statements themselves were not checked.
- baseline (rank 97 'assembled from the two public notebooks'), solutions r97 summary and i1 field_did ('trained the TF-GNN starter'): the page says the solution was 'inspired by' the starter notebook.
- solutions r33 summary and key point: say 'no ensembling'; the page as read does not mention ensembling either way.
- i1 field_did: says rank 33 spent the competition on GST's training-loss behaviour; not checked.
- i6 why_it_mattered: says train and validation graphs come from different model families; not checked.

## predict-energy-behavior-of-prosumers

- solutions r5 summary: says both ensembles were retrained 'from scratch' every 9 days; the page confirms every 9 days, about 10 trainings, but the reader found no statement that they were from scratch.
- what_separated_top: says ranks 1, 6 and 7 say their features were the public-notebook features; rank 7 says 'the same as many public notebooks', rank 6 says only 'most of my features are the same or slightly transformed versions'; the rank 1 part was not checked.
- solutions r6 key_points: says features are the same as, or transformed versions of, public-notebook features; the page says 'most of my features'.
- solutions r37 key_points: says refitting every 31 days gave about 1% for the LightGBM-only submission; the page describes the 31-day refit for the LGBM model but gives '1% boost overall with a refit' without naming the model.

## rsna-2022-cervical-spine-fracture-detection

- i8 why_it_mattered: says 'ranks moved less than scores did'. Not checked: no page I read gives public ranks for the field.
- i8 transfer: says comparing models by their order 'held here'. Not checked across teams: only rank 8 writes that its private scores consistently followed public, and only for its submissions below .26 public.

## rsna-intracranial-hemorrhage-detection

- i1 field_did and baseline: say that a meetup slide deck (slides.com/d/L7bdqOM) reports a bronze medal for running the almost public code. Not checked, the deck was not fetched.
- i1 field_did, i2 field_did and baseline: say that the public baseline classified single slices. Thread 112819 does not say 'single slice' in words. Its code snippet stacks three windowed images into one array, which fits the statement. Appian's GitHub code was not read, so this was not checked further.

## santa-2025

- survey.limitations: says no public notebook was read and that the public baseline rests on search summaries of the code page. The code page and the 'Santa inside box!' page were read in this check and gave the scores (70.25 to 70.92). The notebook code is still unread.
- solutions r9 rank (also in ranks of i2 and i5): says rank 9. The write-up states no rank and the leaderboard extract has no row 9. It rests on the solutions index, which I did not read again, so not checked.
- field_did of i1, i3, i4, i5 and i6: statements about rank 31 (East Team write-up). Not checked, no call left in the budget.
- i6 field_did: says rank 66 worked per puzzle and describes no transfer between n. Not checked, the rank 66 page was not asked about it.
- i5 title: says the lookup tables let the inner loop run 'orders of magnitude more evaluations'. I did not ask any page about a speed-up factor, so not checked.
- baseline and i7 field_did: say that public notebooks ran bbox3 and merged the best public CSV per n. The notebook page I read showed metadata only, no code, so not checked.

## siim-acr-pneumothorax-segmentation

- what_separated_top: says the gold teams read trained or fine-tuned at 768 to 1280 px. The rank 4 page says training on 512x512 crops with inference at 768x768, the rank 3 page gives lung crops at 576 and 704 px, and the rank 2 page gives no image size.
- what_separated_top: says the gold teams read gave the empty-image decision its own score and threshold. The rank 3 page says no classification model and a fixed 0.5 threshold (i1 names this exception).
- what_separated_top: says the gold teams read did not choose final submissions by the best leaderboard model. Only the rank 1 page states this outright. The rank 3 page says only that the author tried to avoid overfitting to the public LB.
- solutions r19 key_points: says the best single model scored 0.8536 private. The page says a single model can score 0.8536 on the private LB and does not call it the best.
- solutions r5 and i4: attribute the comment replies to the write-up's author. The page cites the author as earhian, while a replying user marked '5th in this Competition' appears as qiaojian. Whether they are the same person was not checked.
- i3 why_it_mattered: says ending the schedule near the true rate fixes image-level calibration. The only reason the rank 4 page gives is that the schedule helped to converge faster, and the calibration reason was not found on a page read.
- i1 and i2 field_did, and baseline: describe the public Hypercolumns and SE-ResNeXt50 kernels from search summaries. Not checked, those pages were not fetched.

## tensorflow2-question-answering

- what_separated_top: says the gold teams selected models and thresholds on the full NQ dev set. Only the rank 7 page says the whole dev set (7,830 examples). Ranks 1 and 3 say 'the dev set' without a size, and the record itself gives rank 2 a fixed holdout.
- solutions r9 key_points: says thresholds were 1 and 1 locally and '2 and 2 for the submission'. The extract of the page only compares the two settings on the leaderboard and does not say which one was submitted.
- solutions r4 team: says 'Tony Xu, handle tonyxu'. The page shows the profile link tonyxu and the display name 'toxu', and the full name does not appear.
- survey.limitations: says the rank 1 evidence entries carry notes only, without quotes. This check added quotes from the rank 1 write-up to i2, i3 and i5, so the sentence is out of date.
- i1, i2 and i6 field_did, rank 66 (include_unknowns=0.02, flags and two thresholds, one 1080Ti): not checked, the write-up was not read (budget).
- i1, i2 and i6 field_did, rank 91 (no fine-tuning, fork of the public kernel): not checked, the write-up was not read (budget).
- i2 field_did and baseline, TensorFlow baseline at 0.57 to 0.58 public: not checked, the ceshine/kaggle-tf2qa README was not read (budget).
- i4 field_did, rank 3 fit three models by test stride 224 and fp16: not checked, the rank 3 page was read but this was not asked.

## understanding_cloud_organization

- i5 transfer: says to keep the first-stage learning rate at the fine-tuning level because 5e-05 did not work; the rank 6 page does not name the stage, and its wording suggests the second (fine-tuning) stage.
- survey.limitations: says rank 7's 0.67254 is not labeled public or private; still true, but the page gives that submission's public LB separately as 0.67360, so 0.67254 reads as private.
- what_separated_top: says the public-notebook pipelines were single models with one pixel threshold and a minimum size; no public notebook was read, by the record's own baseline field, and I did not check it.
- solutions r4 what_didnt_work: says classifier CV moved by 0.003 to 0.010 'between runs'; the page says '+/- 0.003 ~ 0.010 in local cross validations of 10 folds'.
- solutions r3 key_points: says the 0.6792 ensemble was a majority vote; the page confirms the four models and the score, but my fetch did not confirm the voting method. Not checked further.
- i1 why_it_mattered and solutions r48 key_points: cite a comment by Chris Deotte on the 1st place thread that segmentation models predicted empty masks more accurately than a label-only classifier. Not checked.
- i6 field_did: says none of the write-ups of ranks 2 to 7, 22, 48 and 240 describes an at-least-one-class rule. Not checked page by page; rank 7 restores masks for empty classes when the classifier probability exceeds 0.55, which is a related step.

# 第6波のレコードを、別の系統のモデル（Codex）が読んで挙げた点

2026-12-29 の記録の点検で、点検者（Codex、gpt-6.3-astra）が `mitsui-commodity-prediction-challenge` と `llm-prompt-recovery` のレコードと照合ファイルを全文読み、`open-problems-multimodal` の照合ファイルも見た（Web の取得なし）。下は、出典を読まないと決まらないので残した点。点検の出力は `docs/guardrail_audit/trail_review_codex_kb_wave6.md`。
同じ点検が定石 5 件について挙げた点は、定石の本文を直して済ませた（`docs/guardrail_audit/third_reader_codex_patterns_waves5_6.json` の末尾）。`tensorflow2-question-answering` の `survey.limitations` の 1 件も直した。

## llm-prompt-recovery

- （点検者）The Gemma baseline range lacks a matching source. （上の「第6波で残った記述」の 2 件目と同じ）
- （点検者）Rank 6 estimated a target embedding, which does not establish that it fitted a local validation set.
- （点検者）i3 and i5 turn missing descriptions into claims about what silver teams could not or did not do.

## mitsui-commodity-prediction-challenge

- （点検者）The Prophet baseline has no listed source.
- （点検者）The diary's tentative overlap becomes categorical in its source note.
- （点検者）The explanations generalize luck, random model selection and variance reduction beyond the evidence.
- （点検者）i3 is marked `inferred` despite direct comparisons, and i4 relies on rank 15's account of other teams' failures.

## open-problems-multimodal

- （点検者）The newly supported i1 relies on an earlier verifier for ranks 2, 6 and 7. The retained earlier checks do not document affirmative confirmation of all those i1 claims. （保守者の補足: 前の照合者は 2 位、6 位、7 位の writeup を読んだと報告したが、判定を残していない。照合ファイルには、その 3 チームについての引用が無い。照合者に読み直させる必要がある。指示書は、照合ファイルに引用が無い読みを数えないように直した）

## 調査の手順を飛ばしたレコード

第6波の調査者 3 体は、一覧の外の writeup を探す手順（discussion の一覧の取得。1 体は銀・銅の検索も）を飛ばし、そのうえで `PASS` と報告した（`logs/kaggle_kb_recipe_problems_2026-12-29.tsv` の該当行。点検者の指摘）。下位の writeup の探し漏れがありうる。

- `google-universal-image-embedding`: discussion の一覧と、銀・銅の検索を実行していない。
- `halite`: 一覧が 12 件の writeup を挙げていたので、discussion の一覧を取得していない。
- `tensorflow2-question-answering`: 一覧と「Medal Solutions」のスレッドがリンクを挙げていたので、discussion の一覧を取得していない。

2026-12-29 の追記。調査者の記録にある取得先の URL から数え直すと、第6波で discussion の一覧を一度も取得していない調査者は 8 体だった。上の 3 件のほかに `godaddy-microbusiness-density-forecasting`、`bms-molecular-translation`、`nfl-health-and-safety-helmet-assignment`、`hpa-single-cell-image-classification`、`siim-acr-pneumothorax-segmentation`。8 体とも `PASS` と報告した。

第5波では 24 体のうち 14 体が取得していない: `czii-cryo-et-object-identification`、`llm-20-questions`、`image-matching-challenge-2024`、`g2net-detecting-continuous-gravitational-waves`、`bengaliai-speech`、`stanford-ribonanza-rna-folding`、`AI4Code`、`indoor-location-navigation`、`open-problems-multimodal`、`chaii-hindi-and-tamil-question-answering`、`jigsaw-multilingual-toxic-comment-classification`、`rfcx-species-audio-detection`、`human-protein-atlas-image-classification`、`humpback-whale-identification`。

この会話で走らせた 6 回の調査の実行を合わせると、調査者 136 体のうち 66 体（表は `logs/Log_2026-12-29.md` の「調査者は discussion の一覧を取得していたか」）。取得した調査者のレコードは、一覧（kaggle-solutions）に無い順位の解法を 1 件あたり 1.79 件持ち、取得していない調査者のレコードは 1.42 件だった。調査者が自分で省くかどうかを決めているので、省いたことの効果とは言い切れない。調べ直しはしていない。第7波から、省いたら `ISSUES` と報告するよう指示書を変えた。

# 第7波で残った記述

2026-12-29 から 30 日にかけて、第7波の 24 コンペを調査して照合した（実行 `wf_e1d1d664-2c2`）。照合のあとで別のエージェント（Opus）が、要約と訂正後の insight を突き合わせた。下は、そのとき直せずに残された記述（22 コンペ、43 件）。
上の一覧と同じく、報告をそのまま載せている。Web の取得はしていないので、どれも未確認。
4 件は、突き合わせの担当が触れない欄（解法の `stack`）にあり、照合の訂正だけで決まる（`favorita-grocery-sales-forecasting` の 3 件目、`jigsaw-agile-community-rules` の 2 件目、`lyft-motion-prediction-autonomous-vehicles` の 3 件目と 4 件目）。この 4 件は、2026-12-30 に保守者が `stack` から該当する語を外した（各レコードの照合ファイルの `corrections` に `summary fields (maintainer, 2026-12-30)` で始まる行がある）。下の一覧には、報告のまま残してある。第8波からは、突き合わせの担当が `stack` も読む（`VERIFY_BRIEF.md` の手順 2 と 3）。

## favorita-grocery-sales-forecasting

- leaderboard_note: 'ranks 1 and 3 both speak of a shake-up'. No solution entry, insight or check note repeats this for either rank, so the record cannot confirm it.
- baseline: 2017-07-26 to 2017-08-10 as the holdout of the public kernels. The verifier's note on i3 says that this origin of the window was not checked.
- solutions r2 stack: still lists 'dilated-cnn' and 'seq2seq', although the verifier found that the rank 2 write-up names only WaveNet. Left unchanged because stack is not among the fields of this pass.
- solutions r16 key_points: 'Ensembling added about 0.002 on CV, public and private alike', while the same entry gives private 0.517 for the single LightGBM and 0.516 for the blend. Rounding or a different comparison may explain it, and the record does not say which.

## google-smartphone-decimeter-challenge

- leaderboard_note: 'Kaggle's rule for 810 teams gives silver to the top 5% (rank 40) and bronze to the top 10% (rank 81), so the labels of ranks 41 to 49 are doubtful'. From recall, not from a source in the record: the percentage rule applies from 1000 teams, and a competition with 250 to 999 teams gives silver to the top 50 and bronze to the top 100. That would make the extract's silver labels for ranks 12 to 49 correct. The record and the notes do not show the rule, so the statement is unchanged; check it against Kaggle's progression page

## hubmap-organ-segmentation

- summary: names tissue thickness as part of the gap between HPA and HuBMAP; no insight, solution entry or verifier note mentions it, so the record alone neither confirms nor contradicts it
- solutions r11 what_didnt_work: 'CV on HPA labels did not predict the private score' reads as a measured result, while the quoted write-up only says such CV 'is not reliable for the private LB score improvement' and the author ran no k-fold CV; no check corrected it and step 4 does not cover solution entries

## icecube-neutrinos-in-deep-ice

- summary: 'many events are close to non-reconstructable, so scores sit near 1 radian' is supported by no insight, solution entry or verifier note; left as it is because the record does not show what the correct statement would be
- baseline: the early-sharing DynEdge notebook '(1.046 in its title)' appears nowhere else in the record and has no source entry; left as it is, not checked

## image-matching-challenge-2025

- baseline: rank 15 is called 'a tuned ALIKED+LightGlue pipeline of that shape' (the DINOv2-shortlist host pipeline). The record says only that rank 15 built on a top public IMC 2024 notebook and does not say which descriptor made its shortlist, so the likeness to the host pipeline is not shown. Left unchanged.
- solutions r1 summary: the pipeline is called 'training-free'. No insight, key point or verifier note states that rank 1 trained nothing. Left unchanged.

## jigsaw-agile-community-rules

- solutions r15 what_didnt_work: 'Synthetic data for test-time training: no effect for Qwen3-4B few-shot or the classification models'. Insight i7 says no effect on the 'other classifiers', because DeBERTa-v3-base gained 0.003 public from synthetic pretraining. The record does not show whether the line covers DeBERTa when the synthetic rows are used in test-time training itself.
- solutions r2 stack: the tag 'test-time-training' may repeat the claim that i1 corrected, because the rank 2 page names only the official training data and not the test examples. The stack is not a field of this pass, so the tag was not changed.

## jigsaw-unintended-bias-in-toxicity-classification

- solutions r4 summary: says 33 models but lists 12 LSTM-based, 17 BERT-base and 2 GPT-2, which add up to 31; the record and the notes do not show which count is right or what the other two models are
- insights i4 title (this pass may not edit insights): 'Length-sorted inference with per-batch truncation put 8 to 33 models inside the 7,200-second kernel' still credits the technique with fitting rank 4's 33 models, which the verifier's correction removed from winners_did

## lyft-motion-prediction-autonomous-vehicles

- insights i1 why_it_mattered: says test agents have 'often little history', while rank 25's key point says about 5% of test agents have fewer than 10 history frames. This pass may not edit insights.
- solutions r3 summary (and insight i4 winners_did): says the Set Transformer takes all first-level trajectories, while an r3 key point says the 16-mode model's predictions entered the ensemble loss but not the transformer input. The record does not settle which wording is right.
- solutions r10 stack: the tag 'vectorized-map' still implies that the vectors hold map elements, which the verifier removed from i7 and the r10 summary. The stack field is outside the fields of this pass.
- solutions r20 stack: the tag 'imagenet-pretraining' still attributes pretraining to rank 20's own model, while the corrected i8 says the README states it of the baseline approach only. The stack field is outside the fields of this pass.

## nfl-impact-detection

- solutions r14 what_didnt_work says that the author's own solution lacked stacked frames and ensembles, but the r14 summary says that he ensembled two classifiers that read ±2 and ±4 boxes. The record does not show whether the deck means a lack in his solution or only a list of what the top solutions used.
- insights i1 title (not editable in this pass) gives 0.2 to 0.27 to 'the single-frame 2-class detector of the public notebook', but the 0.2117 end is rank 56, a one-stage EfficientDet-D6 that the record does not tie to that notebook or describe as 2-class.
- insights i2 title (not editable in this pass) says 'teams that let a 2-class detector propose the impacts capped their second stage', but the measured recall of 0.6 is rank 13's, whose detectors the record does not describe as 2-class, and rank 3 used a 2-class detector and finished third.

## noaa-fisheries-steller-sea-lion-population-count

- baseline: names threeplusone's shared coordinate file as a public starting point. survey.limitations attributes the baseline description to the write-ups of ranks 4, 67 and 163 together, but no solution entry or insight shows which of them names this file.
- solutions r1, sources[0].note: says both fetches of the rank 1 notebook returned neither the body nor the comments. The verifier's note on i4 says the comments page of that notebook did load, still without the body, and does not mention the count correction. The note was left as the surveyor's account of its own fetches.

## PLAsTiCC-2018

- baseline: 'with class weights that imitate the metric' is said of Olivier's public kernel. No insight or solution entry supports it (the record describes such weights only for rank 5), and the public kernels were not opened.
- r21 summary: 'The gains came from tuning the model around the features' sits badly with the r21 key point that calls color features 'a really big boost'. No verifier correction covers it and step 4 excludes solution entries, so it was not changed.
- r8 key_points: the LB sequence 0.95 to 0.80 does not say whether it scores the RNN alone or the stack with it. The verifier found that the page does not say, and insight i4 carries the same wording.

## porto-seguro-safe-driver-prediction

- baseline: it lists one-hot encoding, LightGBM and a single 5-fold CV as part of the default that public kernels set. The record credits public kernels directly only with the calc removal, target encoding, some model families and the 5-fold CV that rank 18 followed, and no kernel was read. The sentence is now marked as the write-ups' description, but its parts were not confirmed one by one.
- summary: '57 anonymized features in four groups (ind, reg, car, calc)' has no source in the record for the number 57, and survey.limitations says that the data description did not come back.

## prostate-cancer-grade-assessment

- baseline: 'Rank 11 reports about 0.90 public and 0.91 private for the public-kernel setup with a kappa loss'. No insight, solution entry or check states these two numbers, so the record cannot confirm them or show whether they are averages over submissions. The numbers were left in place.

## quora-question-pairs

- baseline: says rank 1 used the public feature sets of Abhishek and the1owl as inputs; the rank 1 solution entry, the insights and the verifier's notes do not mention it (rank 7 is supported by its entry)
- baseline: says the two magic features were disclosed 'late in the competition'; the record gives no date for thread 33287

## recursion-cellular-image-classification

- solutions r1 what_didnt_work lists 'EfficientNets and ResNeXts' as not working, while i5 field_did and its correction say that rank 1 also used a ResNeXt (ResNeXt50). The record does not show whether that model was only tried or was part of an ensemble, so the statement was left as it is.

## rsna-miccai-brain-tumor-radiogenomic-classification

- what_separated_top: 'The gold and silver entries whose public score is known had 0.54 to 0.68' is the wording of the i2 title, but rank 1 (gold) reports validation and public scores of around 0.5 to 0.6, so the lower bound may be below 0.54. The record gives no exact public score for rank 1, so the sentence was left as it is.

## smartphone-decimeter-2022

- summary: 'The test set contains regions that are absent from the training set' is not backed by any insight, solution entry or verifier note, so it could not be confirmed from the record.
- solutions r39 key_points[0]: 'Most of the improvement came from position-shift techniques' (i7 field_did says the same), but the quote stored in i7 reads 'A lot of my improvement came from position shift style techniques'. The verifier did not read rank 39's page, and this pass may not edit i7.

## stable-diffusion-image-to-prompts

- insights i1 title (not editable in this pass): it says silver teams 'stopped at 2.5M or reused public sets', while the rank 16 solution entry has about 2M generated SD2 images plus about 1M DiffusionDB originals, about 3M in all. The title holds only if it counts self-generated images alone, and it does not say so.

## talkingdata-adtracking-fraud-detection

- solutions r34 key point 'train-only and test-only variants were dropped': i7 field_did says the same, but the verifier's note on i7 says the author tried features 'only on test hours or only on train and the regular test set'. The record does not show which variants were tried, so the wording was left as it is.

## trends-assessment-prediction

- r11 summary: 'moved him from below rank 20 to 11' sits beside the r11 key point 'Rank 14 with pure SVR; stacking ... gave rank 11'. The record does not show whether these are different leaderboards or different points in time.
- r9 summary: the fMRI features are called 'mainly two-way interactions between the 53 maps', while the insights support only that the best fMRI features compared two maps. The record does not show whether 'mainly' is right.

## vesuvius-challenge-ink-detection

- baseline: 'Ranks 1, 3 and 6 name the first as their starting point and ranks 2 and 3 the second'. For ranks 2 and 3, no insight, solution entry or check confirms or contradicts this, so the claim was kept as it stood.

## walmart-recruiting-store-sales-forecasting

- leaderboard_note: 'Every pair of scores reported in the write-ups is 70 to 145 points worse on private than on public'. The public/private pairs stated in the record differ by about 72 to 106 points. The record holds no pair near 145, so the upper bound cannot be confirmed without the source (possibly the single simple models in discussion 8033, whose public scores are not recorded).
- solutions r1 summary: 'Four of the six run on a rank-12 SVD approximation'. The key point that lists the components names SVD for three of them (stlf/ets, stlf/arima, seasonal arima) and gives none for the Fourier arima. The record does not show which count is right.

# 第7波の照合者が、直さずに報告した点

第7波の照合者（Opus）は、直さなかった点を作業の報告に書いた（24 コンペ、131 件。`quora-question-pairs` には仕上げの照合者の 1 件を含む）。照合者がページを読んだうえでの指摘と、「このページは読んでいない」という断りである。照合者は指摘の先の記述を直していないが、そのあとの突き合わせが直したものが混じっている。どれが直ったかは数えていない。拾う前に、レコードの今の記述を見る。別の読み手は確かめていない。報告の該当する部分をそのまま載せている。

第7波の 162 件に、未照合の insight は無い。`quora-question-pairs` の i5 は、照合者が取得の上限（16 回）で残し、仕上げの照合者が 9 回の取得で `partial` と判定した。`unsupported` と `unverifiable` は 0 件。

調査者 2 体は、自分から `ISSUES` と報告した。`vesuvius-challenge-ink-detection` は、下位の側の writeup が 13 位の 1 件と順位の分からない README だけで、指示書の求める量に足りない。`noaa-fisheries-steller-sea-lion-population-count` は、1 位の解法を本人の投稿で読めず、2 位、4 位、5 位の記述から書いた（1 位の解法の出典は `not_accessed`、関連する insight は `secondary` の印）。どちらのレコードも `validate` を通る。

## favorita-grocery-sales-forecasting

- solutions r2 stack: lists dilated-cnn and seq2seq; the rank 2 write-up names only WaveNet and says it will not introduce the architecture. The arXiv paper of the team was not read.
- i1 title and why_it_mattered: say that the neural nets read the raw sales sequences; not checked for the per-day nets of rank 1 and the feedforward net of rank 8, whose solution entries list lag and window features.
- i2 field_did: the 'bad bet' of the rank 20 team rests on a search summary; not checked, because the page refused a direct fetch with HTTP 403 according to the record.
- i3 field_did and baseline: say that the window 2017-07-26 to 2017-08-10 came from the public kernel; not checked, because no kernel page was read.
- i3 field_did: says that the silver teams had a 16-day holdout too; the record itself gives rank 34 a 15-day validation period, and the length was not checked.
- i4 field_did: says that rank 16 averaged two neural nets; not checked in this pass.

## freesound-audio-tagging-2019

- solutions r4 key_points: says the snapshot ensemble over cycles 1 to 4 took CV from 0.824 to 0.853 and public from 0.690 to 0.715. The write-up's score history shows that the same step also changed the backbone from ResNet18 to ResNet34, so the gain is not from the snapshot ensemble alone.
- solutions r13 summary: says a CNN trained on curated data only produced the pseudo labels. The write-up says the pseudo labels came from an RNN fed with the predictions of that CNN.
- i3 field_did: says rank 4 trained with BCE. Not checked: no call asked the rank 4 write-up for its loss on curated data.

## google-smartphone-decimeter-challenge

- solutions r8 key_points: says the CNN uses 'velocities between consecutive timestamps, IMU data and the baseline'; the page adds that these velocities were computed from ADR, pseudoranges, satellite positions and the reproduced baseline.
- baseline: lists snap to grid among the public notebooks that the write-ups cite; rank 18's write-up links no notebook for its snap to grid step. Whether another write-up cites one was not checked.
- solutions r1 score: quotes 'The best public score in all my submissions was 1.4 m'; not checked, because the two extracts of the page did not return that sentence.

## hubmap-organ-segmentation

- baseline: says 'Silver teams ran this at about 768 px with flips, rotations and HSV shifts'. The rank 25 (silver) page lists sizes 768, 1024 and 1536 after its model names, and rank 27 has one model at 1152.
- baseline: says ranks 4, 25, 26, 27 and 48 all credit hengck23. The rank 4 page confirms it for rank 4. Not checked for ranks 25, 26, 27 and 48.
- baseline and i6 field_did: private scores 0.406 and 0.426 of two public fastai notebooks on 256x256 crops. Not checked; the record has them from search summaries only.
- solutions r25: does not mention pseudo labels. The page names a model 'Coat-small-pl' without explaining the suffix, which may mean pseudo labels.
- solutions r7 key_points and i1 evidence quote: credit 'The keys of this competition were color shift and pixel size' to the author. One extract of the page agreed and a second one placed the sentence in a comment. Not settled.
- leaderboard_note: leaderboard scores of ranks 1, 2, 4, 12 and 49. The leaderboard page was not read in this check.

## icecube-neutrinos-in-deep-ice

- solutions r5 what_didnt_work: says 'Simple averaging of the two models' predictions' did not work; the write-up only says that earlier ensembling was 'not promising' and gives a simple-averaging result (0.002) for two transformers, not for the transformer and the GraphNet.
- solutions r35 summary, baseline, and field_did of i1 and i5: say that rank 35 trained no base model and stacked public pretrained models; the extract of its thread mentions 4 models but did not confirm that they were public or pretrained. The record takes the post title from a search summary. Not checked further.
- insight i1 field_did: says that most public notebooks started from the host baseline trained on 7.8% of the data; the paper confirms the 7.8% baseline, but the 'most public notebooks' part was not checked.
- insight i5 why_it_mattered: says that model families fail on different events (tracks against cascades, few pulses against many); not checked.

## image-matching-challenge-2022

- solutions r3 summary: says match NMS keeps, among nearby keypoints, the one with the higher matching score; the page says only 'Match NMS filters proximity keypoints based on matching score'.
- solutions r6 summary: says ten pretrained matchers were benchmarked, as does i3; the fetch reported ten table rows and eleven model names, because ASLFeat+AdaLam is one row. Not a clear contradiction.
- solutions r10 summary and key_points: say both images are cropped to the DKM box; the page says 'Cropping image from bounding box region' and, by the extract, does not say both.
- solutions r37 key_points: say 51% of the test data; the page says '51% of the data' (leaderboard_note and i6 field_did repeat the wording of the record).
- baseline: says each public notebook ran one matcher followed by MAGSAC, as does i3 field_did; the notebooks were not opened, not checked.
- baseline: says ranks 4, 9 and 11 name the public notebooks as starting points; confirmed for ranks 4 and 9, not checked for rank 11.
- leaderboard_note, i4 field_did (rank 13 at 0.84141), i2 field_did (0.82059, 0.82734) and i5 why_it_mattered (rank 49 at 0.81131): leaderboard scores, the leaderboard page was not read again, not checked.
- leaderboard_note: rank 9's statement that the winner jumped from 0.836 to 0.863 a few days before the end, and the recap's 'final 48 hours', not checked.
- i6 field_did: says the write-ups of ranks 1, 2, 3, 4 and 11 report leaderboard scores only, not checked.

## image-matching-challenge-2025

- solutions r2 (summary, key_points, stack) and i1 field_did: say ALIKED; the rank 2 write-up spells the detector 'Alike' in every step. ALIKE is also the name of an older detector, but the Kaggle recap speaks of ALIKED and LightGlue among the top four teams, so this is probably a spelling variant.
- solutions r15 summary: says the pipeline is 'based on a top public IMC 2024 notebook'; the write-up says only that the TTA implementation was based on that notebook.
- solutions r12 summary and i3 field_did: say that all pairs were matched and filtered by match count; the write-up says no image retrieval was used and pairs were filtered gradually by match count, and mentions 'matching all images' only as the base approach it compared against.
- i1 field_did: says none of the write-ups read below rank 5 reports an attempt with MASt3R; confirmed for ranks 12, 14 and 15, not checked for ranks 6 and 10.
- i5 why_it_mattered: says the reconstruction is random; the rank 6 write-up does not mention randomness, and the other pages were not asked. Not checked.

## jigsaw-agile-community-rules

- solutions r15 what_didnt_work: says synthetic data for test-time training had no effect for Qwen3-4B few-shot 'or the classification models'; the page says 'No effect for other classification models', and DeBERTa-v3-base did improve from 0.906 to 0.909 public.
- solutions r1 summary: says 'There was no local validation: every decision was checked on the public leaderboard'; the passages read say only that the author considers the public leaderboard the better choice for validation. Not checked further.
- i6 field_did: says every other write-up read trained its ensemble members independently and none mentions mutual learning. Not checked.
- i1 field_did and baseline: the public notebook with Qwen2.5-0.5B (LB 0.878) and the other public notebooks and their scores. Not checked; the record itself marks the 0.5B notebook as not accessed.
- leaderboard_note and solution scores: the leaderboard cutoffs (ranks 14, 15, 49) and the scores and team names taken from the leaderboard. Not checked, because no insight rests on them and the leaderboard was not fetched.
- solutions r5 key_points: the two 8B single-model scores (0.92084 / 0.91971 and 0.92618 / 0.92314), whose columns the record says may be swapped. Not checked.

## jigsaw-unintended-bias-in-toxicity-classification

- solutions r3 score: says 0.94705 public (from the write-up); the compilation thread (97435) gives 0.94713 public for the same entry. The write-up does say 0.94705.
- solutions r4 key_points (sample weights): says +1 for 'toxic with no identity'; the README code is (target >= 0.5) & (iden < 0.5).any(1), which is toxic with at least one identity not mentioned.
- solutions r4 summary: says 33 models made of 12 LSTM, 17 BERT-base and 2 GPT-2; the README gives the same figures, but they add up to 31.
- solutions r2 key_points: says 'eight models in 6,294 s of the 7,200 s limit'; the page gives the total of 6,294 s, and the 7,200 s limit appears only in a reader's comment.
- solutions r187 summary: says BERT-base and GPT-2 were fine-tuned for the competition entry; the blog, as read, ties that pair to the corrected ensemble of about rank 70 and does not state the models of the entry at rank 187.
- i7 title: says outside text was used to break the link between identity words and toxicity; this is confirmed for rank 4. I did not check whether rank 3 gives that purpose for its fine-tune on the old toxic data.

## lyft-motion-prediction-autonomous-vehicles

- solutions r1 key_points: says the sample selection was 'later extended to min_frame_future=5 with wider agent thresholds'. The page gives min_frame_future=5.0 and those thresholds as the setting of the best single model and does not call it a later change.
- baseline and i1 field_did: call the 104.195 configuration (filter 10/1) the 'host baseline'. Rank 20's README labels the row 'baseline' and links its baseline approach to a Kaggle notebook, without saying that it came from the host. Whether it is the l5kit default was not checked.
- what_separated_top: says the gold teams selected training samples the way the test set was chopped. The pages of ranks 1, 4, 9 and 11 state this. Rank 3's page does not mention min_frame_history or min_frame_future and says only that every N-th frame was saved.
- solutions r20 stack: still has the tag 'imagenet-pretraining'. The README says this of the baseline approach and does not say outright that its seresnext26 was pretrained.

## nfl-impact-detection

- i2 title and what_separated_top: say or imply that rank 13 let a 2-class detector choose the candidates. The page says that its stage 1 detects impact candidate boxes (precision 0.2, recall 0.6). The number of classes of that detector was not checked.
- solutions r14 what_didnt_work: says that the author's own solution lacked stacked frames. The slide deck says that its two classifiers read ±2 and ±4 boxes. Whether the deck itself lists stacked frames as missing was not checked.
- leaderboard_note and solutions r1 score: rank 1 at 0.7527 comes from a search summary. The row was missing from the leaderboard extract again, so the score, and the lead of 0.045 over rank 2 in i3 field_did, were not checked.

## noaa-fisheries-steller-sea-lion-population-count

- what_separated_top: says ranks 2 and 4 chose one global scale factor by eye. The rank 2 page says so; the rank 4 page gives 0.4 to 0.5x and does not say how it was chosen.
- what_separated_top: says 'The gold teams saw' the test scale and rescaled the images. The rank 3 page says it found no way to get the scale factor per image and ensembled predictions at several factors, and the rank 7 page describes resizing train and test alike to a shortest side of 3000 pixels.
- what_separated_top: says 'The lower-ranked write-ups read do not mention scale'. True of ranks 25, 67 and 163, but the rank 19 page says all test images were rescaled to 0.6x.
- what_separated_top: says the lower-ranked write-ups 'report that their models detected background as sea lions'. Of the pages read, only rank 163 reports this. Ranks 19 and 67 do not mention it, and rank 25 only says it trained a classifier to filter empty tiles.
- what_separated_top: says the gold teams counted by summing dense outputs with deliberate sampling. The rank 6 and rank 7 pages describe box detectors, and the sampling is described by ranks 2 and 3.
- solutions r4 summary ('following outrunner's approach') and r1 summary ('follows outrunner's approach'): the rank 4 page says 'In similar spirit as the approach of @outrunner'.
- solutions r1 sources note: says the notebook came back without its body or its comments. The /comments address of the notebook returned the comment thread through the proxy, still without the notebook body, and it says nothing on the method or the count correction.

## PLAsTiCC-2018

- solutions r4 key_points: says class 99 probing gave about +0.03 'with constants 0.02, 0.02 and 0.018'. The page gives those three constants as the baseline that probing was compared with ('Compared to giving constant (...), class99 probing improved my score around 0.03'), not as the probed values.
- what_separated_top: says the top four (ranks 1 to 4) described each light curve with a physical or parametric model. The paper's Table 2 has no light curve fit for rank 2, and insight i2 names ranks 1, 3 and 4 only.
- baseline: says the rank 8 team reports CV 0.58 and LB 1.05 for Olivier's public kernel. The page gives those scores for the author's own LightGBM of about 80 features, most of them generated with that kernel. The r8 key point calls it 'Baseline LightGBM with about 80 features from Olivier's kernel'.
- solutions r8 key_points and i4: give the stacking score 0.95 as LB. The page calls it '0.95 private LB' where it reports the stacking result.
- i1 winners_did, i4 and i6 why_it_mattered, summary: the count of about 7,800 training objects was not confirmed. The rank 1 page does not give it, and the paper says 8000 in Section 2.1 and 7486 in Section 5.
- i3 transfer: says the organisers warn that the probed class 99 result does not survive a change of the simulation. The paper says this of leaderboard probing in general ('does not yield algorithms robust to changes in data simulation').

## porto-seguro-safe-driver-prediction

- solutions r17 what_didnt_work: says 'Feature engineering' did not work; the page lists it so, but also says some of its models used 'some base FE (iteractions, counters, ...)'.
- solutions r1 key_points: gives 0.2965 as the private score of the six-model average; the page calls it 'the final .2965 solution' and, as read, does not label it private.
- i7 why_it_mattered: says resampling gave less correlated predictions than another encoding or hyperparameter set did; not checked, no fetch asked the rank 18 page about it.
- solutions r21 summary: says the author writes that the overfit cost the team the gold medal; not checked, no fetch asked for that wording (the page does give about 11th for the unselected rank average).
- solutions r21 key_points: says weighted rank averages scored higher on public than plain rank averages; not checked.

## prostate-cancer-grade-assessment

- solutions r3 summary and key_points: say the author stopped improving 'a month before the deadline' / 'a month before the end'. The page says 'I stopped improving my solution 1 month ago', counted from the write-up's posting, and names no deadline.
- solutions r2 summary: says four tile models 'from five members'. The page lists five authors, but credits the four models to four people (DrHB, R Guo, xiejialun, Eek The Cat).
- baseline: says rank 11 reports about 0.90 public and 0.91 private for the public-kernel setup with a kappa loss. Not checked.
- insights i5 why_it_mattered: gives the leaderboard scores 0.93768 (rank 2) and 0.92612 (rank 25). Not checked, the leaderboard was not fetched.
- solutions r19 and r22 rank: the record uses final ranks 19 and 22, the write-up titles say 20th and 24th. Not checked against the leaderboard.

## quora-question-pairs

- i5 why_it_mattered: says stemming merges words whose difference decides the label, that stop words carry the question type, and that keeping all versions lets the tree model pick the right one per case. No page was found to say this, but the pages were not asked about these reasons, so it was not checked. Its two sourced statements were confirmed: rank 7 on stop words, rank 2 on the interaction of NLP and graph features.
- leaderboard_note: says ranks 1, 2, 4, 6 and 8 were missing from the leaderboard extract and gives rank 4 from a search summary; slide 4 of the rank 1 deck shows a leaderboard image with rank 1 DL guys 0.11580, rank 2 Depp Learning 0.11670, rank 4 YesOfCourse 0.11768, rank 6 LAMAA power 0.11887, rank 8 NLPFakers 0.12239.
- leaderboard_note: gives rank 3 as 0.11755; the image on slide 4 of the rank 1 deck reads 0.11756.
- leaderboard_note: says no write-up read reports a shake-up; the same slide image shows the change from the public ranking for ranks 1 to 10: 7 up 2, 9 down 2, 10 up 1, the others unchanged.
- solutions r1, r2, r4 and r8 team: say the row is missing from the leaderboard extract; the slide image gives the names DL guys, Depp Learning, YesOfCourse and NLPFakers (team names were not edited).
- summary: says the test set was estimated at about 16.5% duplicates; slide 7 of the rank 1 deck says 17.4% in test and 36.9% in train.
- survey.limitations: says the scores of ranks 1 and 2 are not recorded and that computer-generated test pairs rest on a comment and the rank 1 search summary; the deck, now read, gives both scores and says about 80% of the test set is fake question pairs.
- solutions r12 key_points: gives the 0.01 stacking gain as over the best single model; the page says 'about 0.01 LB improvement overall'.
- insight i2 winners_did: does not credit rank 1; its write-up and slide 15 say it also recomputed graph features on a graph weighted by its models' predictions.
- insight i1 impact: gold cutoff 0.12607 private. Not checked, the leaderboard page was not read.
- insight i4 field_did: rank 37 put the predictions of four neural networks into one LightGBM. Not checked, the README was not read.

## recursion-cellular-image-classification

- solutions r4, source note 'The write-up is a short list with no scores': the old address (discussion 110337) returned that short list. The /writeups/ address, fetched first, returned a different text (channel ensembles, label smoothing, 'Using control images boosts us 2%', pretraining on the 31 control classes). Who wrote that second text was not established, and the r4 entry does not mention it.
- solutions r1, what_didnt_work 'EfficientNets and ResNeXts': the write-up lists 3x ResNeXt50 in the 13-model ensemble without pseudo labels (0.99540 private), so ResNeXt was used there, though not in the final 11 models.
- baseline, 'some handling per cell type, which ranks 5, 7, 14, 28, 41 and 83 all report': not checked for every rank.
- baseline, private 0.01323 and 0.24110 of the two public notebooks (search summaries): not checked.
- leaderboard_note, scores and medal cutoffs from the leaderboard page: not checked, the leaderboard was not fetched.
- sources, note of the host thread (LB 0.661 to 0.769, 3 of the 24 group-to-plate assignments): not checked; only 0.113 to 0.207 and the credit to Double Strand were confirmed.

## rsna-miccai-brain-tumor-radiogenomic-classification

- summary: says 'several top teams say they probably fitted noise'. Of the pages read, only rank 4 says this ('we probably trained on noise'). Rank 9 says random predictions could reach the same score, and rank 6 credits luck.
- solutions r662 team: names the author as returnofsputnik. The fetch extract credits the write-up to CoreyJamesLevinson and Anil Thomas. Whether returnofsputnik is the handle of one of them was not checked.
- solutions r9 key_points: says 'Final submission is the ensemble of the five 384 trainings'. The page also describes a second submission made of the two best validation solutions, gives no score for it, and does not say which one gave rank 9.
- solutions r6 key_points: says the team 'expected a large shake-up'. The extract gives only 'you might see an extreme shakeup', a hedged general warning.
- solutions r30 key_points: says XGBoost and random forest were both fed the 58 features. The page says the features train an XGBoost model and names RF only among tree models used for the submission.
- solutions r3: not checked, because no insight rests on the rank 3 write-up and it was not read again.

## smartphone-decimeter-2022

- leaderboard_note and solutions r1 score: say rank 1 scored 1.229 private and 1.382 public according to a search summary; not checked, because the leaderboard extract has no row for rank 1 and ion.org refused the fetch with 403. The same numbers were taken out of i5.
- baseline: says every silver write-up read started from one or both public notebooks; rank 27's page describes his own WLS solver and Kalman smoother as solution #1, with RTKLIB output merged in afterwards.
- i3 title: says most of the field ran the public RTKLIB notebook close to as published; no page read states this for the field, only the silver write-ups show how those teams used it. Not checked beyond them.
- i3, i4, i5 and i7 field_did, statements about rank 39 (elevation mask, position shift, base-station coordinates from the public notebook, LightGBM velocity model): not checked, the rank 39 write-up was not read within the sixteen calls.
- solutions r5 key_points: says the time-delta parameter fixes the XiaomiMi8 discrepancy; the page adds in brackets that the workaround 'is applied to data other than XiaomiMi8', which the record does not mention and whose meaning is unclear.

## stable-diffusion-image-to-prompts

- what_separated_top: says the silver teams trained on 2.5M images or fewer. The record's own rank 16 entry gives about 1M DiffusionDB originals plus about 2M SD2 images, so about 3M. The rank 16 deck confirms that SD2 generation stopped at 2M; the 1M originals were not checked.
- solutions r12 key_points: gives per-source counts (Conceptual Captions about 2M, and so on) as images. The page gives them as prompt counts, and they sum to about 4.5M against a stated total of roughly 4.4M images.
- solutions r12 summary: says the final submission keeps only the EVA models. The page calls the EVA-only blend its best scoring submission and also describes a five-model linear blend with the two ViTs.
- solutions r2 key_points: names the BLIP-2 vision model as EVA01-g. The page writes it with a question mark ('EVA01-g?').
- solutions r14 key_points: says the ensemble gain of over 2% came mostly from the encoders and that the kNN branch alone is estimated at 0.59 LB. The page gives '2%+' for the whole ensemble; the other two statements were not checked.
- solutions r16 key_points: gives 3.1 s per image on a Kaggle TPU VM. The deck writes 'Kaggle VM: 3.1s/img' and, as read here, does not tie that figure to the TPU.
- i7 field_did: says none of the write-ups read below rank 2 reports reduced steps or a changed scheduler. Not checked across all of them.
- i1, i3, i5 and i6 field_did, and solutions u1: statements about the GitHub repository at about rank 107 were not checked, because the README was not fetched.

## talkingdata-adtracking-fraud-detection

- survey.limitations: says the rank 263 README describes an ablation 'made after the competition'; the README does not date the ablation.
- solutions r4 key_points: says the sort 'made other time deltas worse'; the page says it 'doesn't work with other time deltas' because the sort is not valid for them and leaks wrong information, and does not report a lower score.
- i4 title and why_it_mattered: call the time to next click the strongest feature or feature family. Not checked: no page was asked about it. The record's own rank 4 key point says app as a categorical was by far the most important feature.
- i3 field_did: the rank 197 field-aware factorization machine rests on a search summary. Not checked: the repository was not read.

## trends-assessment-prediction

- solutions r4 key_points: says 'Up to 10 atlases per model'; the write-up says 'we used up to 10 different' atlases and does not say that the limit is per model.
- solutions r4 key_points: calls CV 0.15539 / public 0.15626 / private 0.15689 the 'Selected submission'; the write-up lists these as the variant without LOFO and does not call it selected. The private score equals the leaderboard row.
- baseline, i1 field_did, i5 field_did: say that the public notebooks (RAPIDS SVM, RAPIDS Ensemble, Multi-Layer Model) use only the loading and FNC tables; not checked, because the notebooks were not read and the rank 47 and 54 write-ups do not say which inputs they use.
- i3 and i4 why_it_mattered: call the share of site-2 rows in the test set unknown; an update in the rank 47 write-up says two experiments suggest 510 site-2 scans in private and 1,020 in public. That estimate is not in the record.

## vesuvius-challenge-ink-detection

- solutions r13 what_didnt_work: lists full 3D, 2.5D and custom 2D-to-3D models as failed. The page's failed list, as the reader reported it, also names '2D with aggregation', which is close to the team's own final model. The record does not mention this.
- solutions r1 key_points: says the team 'played defensively against the small public leaderboard'. The wording quoted from the page is 'play it very defensively to ensure that we weren't doing anything to over-optimize'. i5 now uses the page's wording, this key point does not.
- i1 and i2 field_did: say that the public 2.5D baseline fed a fixed block of middle slices as channels. Not checked, the notebook itself was not opened.
- i4 why_it_mattered: says that the labels are hand-drawn from aligned infrared photographs and imprecise at the edges. The insight marks the reason as not stated in the sources. Not checked.

## walmart-recruiting-store-sales-forecasting

- solutions r1 key_points (SVD): says the step gave about 40 points per component model. Thaler's comment says it improved 'most of the component models by about 40 points, although the average improved less'.
- solutions r1 key_points (scores): says the full average scored 2301. The first place write-up says the released script gets '2303 (not 2301)'. 2301.49 is the winning submission.
- solutions r1 summary: says four of the six components run on a rank-12 SVD approximation. Not checked. The record's own component list names SVD for three, and Thaler says 'usually 12'.
- solutions r30 what_didnt_work: says markdown data probably hurt. dkay writes that he left it in his full model and 'it might have hurt the results'.
- what_separated_top: says lower-ranked teams left the holiday alignment undone. Rank 31 made hand-coded Easter and Christmas corrections (discussion 8028), and rank 13 made pooled Christmas adjustments (rank 2 thread).

# 第8波で残った記述

2026-12-30（UTC では 12-29 の 14:58 から 17:04）に、第8波の 24 コンペを調査して照合した（実行 `wf_5e99c0b7-4f9`）。照合のあとで別のエージェント（Opus）が、要約と訂正後の insight を突き合わせた。下は、そのとき直せずに残された記述（23 コンペ、45 件）。
上の一覧と同じく、報告をそのまま載せている。Web の取得はしていないので、どれも未確認。
5 件は、解法の `stack` の語についての報告である（`avito-demand-prediction` の `attention`、`birdclef-2023` の `rank-average`、`leap-atmospheric-physics-ai-climsim` の `huber-loss`、`plant-pathology-2020-fgvc7` の `tensorflow`、`trackml-particle-identification` の `lstm` と `pointnet`）。`birdclef-2023` の語は、チームが比べただけで提出しなかった手法を指していたので、2026-12-30 に保守者が外した（照合ファイルの `corrections` に `summary fields (maintainer, 2026-12-30)` で始まる行がある）。同じ日に、`stack` には提出した解法の語だけを載せると `SURVEY_BRIEF.md` と `VERIFY_BRIEF.md` に書いた。残りの 4 件は、レコードからは正しい答えが分からないので、そのままにしてある。下の一覧には、5 件とも報告のまま残してある。

## abstraction-and-reasoning-challenge

- baseline: 'The 8th place write-up says nearly all public kernels solved one hidden task (0.99), and it thanks a public notebook for the first submission below 1.00'. No insight, solution entry or verifier note repeats or confirms this, so it was not changed.
- baseline: 'a forum comment names a notebook for one modulo-pattern task that gave many teams one point'. The record does not say which thread holds the comment, and no check covers it.
- solutions r8, note of source discussion/154384: 'Not fetched.' The verifier's i4 note says that the page loaded without its text. The note was left because it describes the survey's own reading.

## alaska2-image-steganalysis

- insights i2 field_did: says a DCT network scored 'below 0.90 at rank 8', while the verifier's note says that this is Giba's own attempt and that his membership of the rank 8 team was not confirmed. This pass may not edit insights.
- solutions r4 what_didnt_work: 'Trained one fold only and selected on the public leaderboard'. The same entry says one fold was trained and then refined on all data, and neither the insights nor the verifier's notes show that rank 4 selected on the public leaderboard. The quote about overfitting to the public LB is confirmed in i4.

## avito-demand-prediction

- solutions r2 summary: says both the network and the LightGBM used unsupervised user representations; the key points and i6 state user2vec only for the network, and neither the record nor the notes settle the LightGBM part
- solutions r1 stack: token 'attention' stands while what_didnt_work lists attention text models as a failure in the lead's network; the record does not show whether another member used attention

## birdclef-2023

- solutions r2 stack token 'rank-average': the corrected i4 says that rank 2 chose the raw-logit weighted average for the final submission and only compared the rank average (public 0.83, private 0.75). No check removed the method from rank 2, so the token stays. The maintainer should decide whether stack covers methods that were tried but not submitted.
- solutions r2 key_points: the sentence on extra Xeno-Canto recordings can be read as if all of them got the self-mixup. The i6 check says that it was used for records with a 2023 species only in the background. The record also gives both 'under 60 seconds' and 'a 60-second waveform' for these recordings and does not show how they fit together.

## deepfake-detection-challenge

- solutions r37 source note: says that 39th in the title is 'the rank before the host's external data ruling'. The record names only one removed team, which does not explain a move from 39th to 37th, and it does not show the correct reason
- survey.limitations: says 'The proxy returned no comment sections', while the source note for discussion/157925 and insights i2 and i7 cite participant replies in that host thread. The record does not show whether the sentence was meant for the write-up pages only
- baseline: says that rank 44 credits one of the two public face extractors. The rank 44 solution entry names no face extractor, so the record neither confirms nor contradicts it

## gendered-pronoun-resolution

- survey.limitations says that the abstract of the rank 9 paper was read on the proceedings listing. The note of that listing in sources does not name rank 9, and the r9 source entry says only 'Not opened'. The record does not show which is right.
- solutions r7 key_points says that outputs were clipped at 0.005 or 0.006 'because clean-label models are very confident'. The verifier's note on i7 confirms only 'a tuned threshold', without saying on which labels, and neither confirms nor contradicts this reason.

## generative-dog-images

- leaderboard_note: says the host reviewed the kernels 'by hand' and lists the prohibited methods (memorization GANs, one-hot-to-image mappings, VAE reconstruction, blends of training images). The source note for discussion 106206 gives only 'More than 700 kernels reviewed' and 'prohibited methods', and the verifier did not read that thread again, so neither detail could be confirmed from the record.

## hubmap-hacking-the-human-vasculature

- solutions r2 key_points: says that train and validation never share a WSI, but also that stage 1 trains on 3 of the 4 dataset 1 folds (folds are by WSI and side) and that tiles of the validation WSI are recolored with p=1.0 in training. These do not fit together, and the record does not show which holds.
- baseline: says that rank 7's first submission scored about 0.1 higher on public with dilation. The insights and the check give the 0.1 public gap but do not say that it was the first submission.

## hubmap-kidney-segmentation

- baseline: 'Rank 23 reports that his models without pseudo or hand labels scored 0.919 to 0.920 on public'. The r23 entry gives only 0.920, for the ensemble without public labels; the 0.919 appears nowhere else in the record.
- baseline: 'a public 5-fold submission by Awsaf without post-processing was among the best on private', attributed to rank 23. No insight, solution entry or verifier note states it, and the last baseline sentence says that the private results of the public notebooks were not read.
- solutions r1 key_points: '512 was the compromise with run time'. The i2 check quotes the 4x inference time and the better scores of smaller centres, and says the page does not mention the run-time limit; the record does not show whether the author calls 512 a compromise.

## image-matching-challenge-2023

- insights i5, evidence note of rank 2: says '1600 listed as not working', while the corrected winners_did and the verifier's note say it is listed among ideas that did not work out or were not fully tested. Not changed, because this pass may not edit insights.
- insights i4, field_did: 'The other teams read tried detector-free matchers and gave them up' is wider than the record, which says rank 30 used detector-based methods only and reports no such trial for rank 42 or the silver repository (u1). Not changed, because this pass may not edit insights.
- insights i6, title: 'the silver teams read ran one method per scene' conflicts with its own field_did, which says silver rank 30 did ensemble keypoints and matches. Not changed, because this pass may not edit insights.
- insights i3, title: says the same code varied 'by 0.04', while its field_did and the verifier's note say 'up to 0.04'. Not changed, because this pass may not edit insights.

## jigsaw-toxic-comment-classification-challenge

- sources note of https://github.com/neptune-ml/open-solution-toxic-comments: says ranks 5, 15 and 34 used its models or out-of-fold predictions. The solution entries confirm this for ranks 5 and 34, but the rank 15 entry does not mention Neptune, and neither the record nor the check notes settle it.

## kore-2022

- insights i6 title (not editable in this pass): says rank 4 compared versions in head-to-head matches, while the verifier's note says the README lists 'validations' ratios and does not explain the method.
- insights i1 why_it_mattered (not editable in this pass): says the public bot 'gave every entrant the same starting point'; the record shows it for the six gold write-ups read and rank 2's 'many others', and says rank 20's write-up does not state it.
- survey.limitations: 'numbers are ladder ratings as the authors state them' does not cover the version-against-version ratios of rank 4's README (26:13). No check corrected this sentence, so it was left as it is.

## leap-atmospheric-physics-ai-climsim

- baseline: says the rule ptend_q0002 = -state_q0002 / 1200 appears in the write-ups of ranks 1, 2, 3, 4, 7, 14 and 27. No insight, solution entry or verifier note confirms that list; the source note for discussion 502484 names only ranks 1 and 7 as citing the thread.
- sources note of discussion/521750: calls that page the source of the team count, while survey.limitations says the team count comes from the overview page. The record does not show which is right.
- solutions r10 stack: the token 'huber-loss' has no support elsewhere in the record, which gives rank 10 a confidence-aware MSE loss. No check contradicts the token, so it was kept.

## m5-forecasting-uncertainty

- solutions r6 summary says 'The author selected by local validation', and the i3 title says 'choosing by four-window local validation'. i3 winners_did and the verifier's note say only that rank 6 focused on local CV and did not optimise for the public leaderboard, not how the final submission was picked. The record does not settle it, and insights may not be edited in this pass.

## mercari-price-suggestion-challenge

- solutions r32 what_didnt_work: says an RNN, 2-gram CNN input and a changed Adam learning rate 'are listed without a gain'. The verifier found that the README does not explain its (v) mark, and the record does not show whether the README reports no gain for these items or only leaves the mark off.
- solutions r3 key_points: says the FM half is the public Wordbatch kernel, 'so the margin over the field came from the CNN'. Another key point of the same entry says text normalization also improved the FTRL-FM model, and the record does not show whether the write-up itself attributes the margin to the CNN.

## mlb-player-digital-engagement-forecasting

- baseline: says that rank 1 also built on the host's getting-started notebook (Ryan Holbrook). Neither the rank 1 solution entry, the insights nor the verifier's notes mention this, so it could not be confirmed or corrected from the record.

## plant-pathology-2020-fgvc7

- solutions r4 stack: token 'tensorflow' kept. The record says only that rank 4 built on a public B7 TPU kernel and TPU tutorials, and neither the record nor the notes state its framework.
- sources note of the hamonk blog: the record does not show whether the 0.97286 score used pseudo-labeling or duplicate removal, so the note now says only that the blog covers them.
- survey.limitations: says the label of the first result row in the rank 1 README was ambiguous. The verifier's i1 note names that row submission.csv, so the ambiguity may be resolved, but no correction says so.

## predict-student-performance-from-game-play

- solution r1 key point on inference: it calls the efficiency submission 'an NN of about 400,000 weights'. The verifier's note on i5 says that the page gives this figure for the end-to-end model, while the corrected i5 still gives it for the efficiency submission. The record does not show whether the two are the same model, so the key point was left as it is.

## rsna-str-pulmonary-embolism-detection

- solutions r7 key_points: says that rank 5 credits rank 7 with the tip to write the submission only when the consistency check passes. The verifier found that rank 7's own page does not state it, and the text now says so. No check or evidence quote confirms that rank 5's page contains the tip.

## santa-2020

- solutions r409 summary: 'finished 1.3% below the midpoint of the leaderboard' does not match rank 409 of 788 teams, which is about 1.9% below the midpoint. The record does not show whether the write-up used another team count, so the statement was left as it is.

## seti-breakthrough-listen

- solutions r4 score: 'best single model 0.80095 PB and 0.79766 LB' does not say which of the two is public and which is private, and neither the record nor the verifier's notes settle it. Rank 4 is therefore not in the list of public and private pairs in leaderboard_note.

## tgs-salt-identification-challenge

- baseline: says the write-ups of ranks 4, 5, 9, 11 and 30 credit hengck23's posts and starter code. Outside this field the record shows such a credit only for rank 4 (and rank 53, which the sentence does not list); no check covers ranks 5, 9, 11 and 30.
- baseline: says ranks 4 and 5 credit Peter's cosine-annealing snapshot schedule. Their solution entries show cosine snapshot cycles but no credit to Peter; only the rank 53 entry names him, and no check covers it.

## trackml-particle-identification

- solutions r12 stack: the tokens 'lstm' and 'pointnet' name models that the repository calls experimental. The verifier's note says the source does not state that they were excluded, so the record does not show whether they belong to the final solution. Tokens left in place.


# 第8波の照合者が、直さずに報告した点

第8波の照合者（Opus）は、直さなかった点を作業の報告に書いた（24 コンペ、124 件）。照合者がページを読んだうえでの指摘と、「このページは読んでいない」という断りである。照合者は指摘の先の記述を直していないが、そのあとの突き合わせが直したものが混じっている。どれが直ったかは数えていない。拾う前に、レコードの今の記述を見る。別の読み手は確かめていない。報告の該当する部分をそのまま載せている。

第8波の 160 件に、未照合の insight は無い。仕上げの照合は 1 件も要らなかった。`m5-forecasting-uncertainty` の i2 は `unverifiable` と判定された。数の出典である主催者の論文が直接の取得を拒み（HTTP 403）、1 位の投稿は削除されていたためである。定石はこの insight を引用できない。`unsupported` は 0 件。`hubmap-kidney-segmentation` の照合者は、取得を 17 回使った（指示書の上限は 16 回）。

調査者 24 体は、全員が `PASS` と報告した。

## abstraction-and-reasoning-challenge

- what_separated_top: says the rank 20 CNN reproduced the demonstrations and failed on the test input; the rank 20 page says only that it 'didn't work as we have so few training data'.
- baseline: says the 8th place write-up gives one hidden task (0.99) for nearly all public kernels; the page says 'the one nearly all public kernels solve' and gives no score.
- solutions r8 key_points: says part 1 solves 4 hidden tasks in its published form; the page says '4 tasks in its current form' and '6 tasks in public LB', without calling the 4 hidden.
- solutions r22 key_points: says the solver made 65 guesses on the hidden test and scored about 1 of 104; the page's test row shows 3.4 correct of 65 guesses, and it gives 1/104 separately as the public leaderboard result of 'this approach'.
- sources note for discussion/154323: says symmetry-repair tasks were solved locally; the comment says 'could solve most of those in test set' and does not define that set.
- solutions r3 source note for discussion/154305: says the comments describe a DSL of move/crop/paint operations; that wording is a commenter's general definition of a DSL, not a description of the team's.
- solutions r3 source notes and sources note for the PMC paper: per-task decision trees that output a crop box, about 7% of the hidden test. Not checked: the paper refuses the direct fetch, and the notebook page (golubev/7-solved-tasks-via-trees) loaded with only its title and the 0.931 score.

## alaska2-image-steganalysis

- i2 field_did and solutions r8 what_didnt_work: they credit rank 8 with the abandoned DCT model below 0.90. The rank 1 page has this as Giba's own attempt in a comment, the rank 8 page mentions no DCT model, and the leaderboard extract lists no members of Bandabi. Giba's membership of the rank 8 team was not checked.
- i1 field_did: says the silver and bronze teams read (ranks 13, 18, 31, 32, 34, 74) changed the backbone of the public EfficientNet kernel. The pages confirm the public kernel for ranks 18, 31 and 34. The use of the public kernel at ranks 13, 32 and 74 was not checked.
- i1 field_did: says rank 4 kept stock B6 and B7 stems. The extract of the rank 4 page says nothing about the stem.
- solutions r12 summary and key point, and i5 field_did: say rank 12 took a simple average of four models. The page says 'simple ensemble', without the word average.
- i7 field_did, baseline and sources: the 209th place with 0.907 for a single B2 comes from a search summary and was not checked.

## avito-demand-prediction

- what_separated_top: says a stack of gradient boosting and neural networks was needed to reach the medal zone at all; the rank 39 write-up (silver in the record) reports a weighted average of 4 neural networks and no gradient boosting model.
- i5 why_it_mattered: says ranks 2 to 13 lay within 0.0013 on private (0.21754 to 0.21887); not checked, the leaderboard was not read again.
- i1, i2, i3 and i4 field_did: statements about the public LightGBM-with-ridge kernel (files read, log price, 270 leaves, 0.016, 1550 rounds, no holdout); not checked, the kernel was not read again.
- i1, i2, i5, i6 and i7 field_did: statements about rank 83, and in i1 and i5 about rank 131; not checked, those write-ups were not read again.
- i6 field_did and baseline: say the public RNN kernel carries 0.2246 in its title; the rank 7 page shows the number only in the link address, and the kernel was not read.

## birdclef-2023

- insights i2 field_did: says rank 7 distilled only its own models and rank 2 reports that BirdNet did not work. Not checked: both pages were read, but neither was asked about this.
- solutions r2 key_points: says the background-only Xeno-Canto recordings are under 60 seconds. Not checked: the page was only seen to split a 60-second waveform into six 10-second pieces.
- solutions r2 sources: lists the GitHub repository as access search_summary. This check fetched its README directly. It names no stage for the Xeno-Canto data and says pseudo labels do not improve the score. The access value was left as it was.
- insights i5 field_did: says pretraining on earlier years was the public default through the notebook 'Pretraining is All you Need'. Not checked: the notebook was not opened.

## deepfake-detection-challenge

- solutions r47 key_points: says ridge regression took public 0.32 to 0.29. The write-up says each single model got around LB 0.32 and ridge regression on the ensemble got LB 0.29, so ensembling is part of that step.
- solutions r4 sources note and survey.limitations: say the link between the RobustForensics repository and the rank 4 team is the surveyor's recall. According to the fetch answer, the DFDC paper's reference list links github.com/Siyu-C/RobustForensics for Eighteen Years Old.
- solutions r5 summary (also i6 impact and why_it_mattered): says about 20th on public by the deadline. The write-up title says 'from 20th' and its body says 'have dropped to 22nd'.
- solutions r12 summary: says 'a solo first computer vision competition'. The page's first-person wording fits this, but the page does not state that the work was solo.
- i3, i5 and i6 field_did, rank 44 (EfficientNet-B1 on one GTX 1080 Ti, median over 20 frames, LRCNN weight 0.15): not checked, the rank 44 write-up was not read.
- i7 why_it_mattered: the external data rule (freely and publicly available, under 1 GB) was not checked, the overview page was not read.

## gendered-pronoun-resolution

- i7.transfer: advises tuning clipping and blend weights on corrected labels. The rank 7 write-up says this of the weights only and does not say on which labels the clipping threshold was tuned.
- i5.transfer: advises averaging the placeholder variants at inference. The rank 7 write-up only says that TTA was done the same way as in training and does not say how the predictions are combined.
- solutions r4.summary and i2.field_did: say that rank 4 used frozen BERT without fine-tuning. Its own write-up says the solution does not involve BERT fine-tuning, but Table 3 of the organizers' paper (W19-3801) lists rank 4 as 'ensemble' in the Fine-tuning column.
- i2.field_did: says that rank 22 went back to frozen embeddings, as its write-up indicates. Table 3 of the organizers' paper lists rank 22 as 'ensemble' in the Fine-tuning column, for a paper written jointly with rank 5.
- solutions r1.key_points: label smoothing, averaging of models trained on sanitized and unsanitized labels, and the gain of about 1% from extra 'Neither' examples come from the Kaggle write-up of rank 1. Not checked, that page was not fetched again.
- baseline: the .62 and .53 BERT baselines credited to rank 1, the 0.475 kernel title and the 0.71 fastai notebook were not checked.

## generative-dog-images

- solution r6 stack: has the token 'conditional-gan'. The rank 6 write-up and repository README show 'conditional' only in the kernel name and do not say how labels are used. The notebook under the master branch returned 404, so this was not settled.
- i6 title and what_separated_top: call rank 4's 12.4 the best public score. The rank 4 page confirms 12.4 public, but the public leaderboard was not read, so not checked that no team scored better.
- i4 impact and solution r5 key_points: INTER_AREA about 1 MiFID point worse (10.x against 9.x). The rank 5 page words it loosely as '1 point less than for other methods (like 10.x vs 9.x)'. The record's reading fits the figures and the author's switch to other methods, so it was kept.
- i1 and i5 field_did: ranks 24 (SAGAN) and 33 (SN-GAN, batch size 64 to 128, public 45.6). Those pages were not read again, not checked.
- i2 and i3 field_did: statements about the rank 310 team (Qiita post). Not read again, not checked.
- i3 why_it_mattered: the host's description of the private images (discussion 106206). Not read again, not checked.
- i7 field_did: threshold 0.5 at public 38.9 and the 19th-place commenter's gain of 5 to 6 points rest on search summaries only. Not checked.

## google-football

- i5 field_did and title, solutions r18: the record says rank 18 trained on episodes scored above 1400, then 1500, then 1600, with no selection by agent. Not checked: the rank 18 write-up (discussion 201153) was not read because the calls ran out.
- i4 field_did, solutions r31: the record says rank 31 had no local evaluation and tuned through many ladder submissions. Not checked: the rank 31 write-up was not read.
- i4 field_did and why_it_mattered: the record says a submission plays about 8 games a day and that 5 submissions a day were allowed. Not checked: the overview page was not read.
- i2 field_did: the record says rank 25 lists comparably rated, more diverse opponents as what he would add. The rank 25 thread (201161) does not say it; the blog was not asked about it.
- i6 field_did: the record says rank 25 lists keeping the KL term as what he would change. The thread does not say it; the blog was not asked about it.
- solutions r25 what_didnt_work: the record says self-play without the KL term gave large reward swings and a stalled rating. The thread mentions only instability in self-play; the blog was not asked about it. The stalled rating was taken out of i6 field_did.
- i3 why_it_mattered: the record says rank 2 agrees with rank 3 that shaping rewards are not directly related to scoring. Rank 2's page says it; rank 3's page was not asked about it.
- solutions r6 key point on the 1-D convolution and i7 transfer: the record compares encoders by number of steps to a 90% win rate. The rank 6 page says 'how fast each agent achieves 90% of win rate' and, as extracted, gives no step count.

## hubmap-hacking-the-human-vasculature

- solutions r295 what_didnt_work: says 'Dilation on the private set' did not work; the page credits the private gain to voting in place of addition and does not say whether the 0.575 version kept dilation.
- solutions r3 key_points: says the CV/LB gap arose because 'the stage 1 models learned on WSI 3 and 4'; the page says 'models were now learning on WSI 3 & 4' about the multi-stage approach and names no stage.
- solutions r5 key_points: gives htc-db-b '0.570 on the leaderboard'; the page writes 'lb (score 0.570)' and does not say whether it is public or private.
- solutions r46 key_points and stack: name YOLOX (512) in the 0.561 ensemble; the page writes 'yolox(512) + yolom(1024)', which may mean YOLOv8x. Not settled.
- solutions r46 key_points and i1, i2: say the 0.561 submission was not selected; the page says only that dilation was kept, so this is an inference.
- i3 why_it_mattered: says a validation set that mixes dataset 2 labels measured the public condition; no page read states it, and rank 1 trusted a holdout from dataset 2.
- i5 field_did: says ranks 1 and 4 do not use pseudo labels; not checked, their pages were not asked about it.
- i8 field_did: says rank 4 used no color augmentation; not checked.
- i1 field_did and baseline: the forum thread with public 0.239 to 0.345 from dilation; not checked, it rests on a search summary.

## hubmap-kidney-segmentation

- i2 transfer: advises 'a cheap empty-tile classifier to pay for the extra passes'. Rank 1's write-up says only that using the classification head's prediction helped to save inference time, and does not mention empty tiles.
- i3 why_it_mattered: says how the second class was used at inference is in rank 4's methodology notebook. The write-up says only 'at the end model decides whether a particular instance is healthy enough'. The notebook was not read, so this was not checked.
- solutions r12 key_points: says the author judged a wrong label more harmful than a missing one. The write-up's words are 'TN is more fatal than FN', which is related but does not state that.
- leaderboard_note: says the 105th-place commenter did not select the older kernel that would have placed 5th. The thread says 'Our best results (5th place on private) is an old kernel submitted 2 months ago' and does not say whether it was selected; a 105th-place finish implies that it was not.
- baseline: says rank 23's models without pseudo or hand labels scored 0.919 to 0.920 on public, and that a public 5-fold submission by Awsaf was among the best on private. Not checked.

## image-matching-challenge-2023

- insights i2, i4, i6, i7 field_did (rank 30): not checked, the rank 30 write-up was not read in this check
- insights i3, i6, i7 field_did (rank 42): not checked, the rank 42 write-up was not read in this check
- insights i3 field_did: the 0.005 gap between rank 12 and the gold cutoff was not checked, the leaderboard was not read again
- insights i8 why_it_mattered: '$50,000 over five places' was not checked, the competition overview was not read again
- insights i6 title: says the silver teams read ran one method per scene, while its own field_did says rank 30 (silver) ensembled detector-based methods; not changed, because the rank 30 page was not read
- solutions r7 key_points: calls the unselected 0.562 run DISK+SuperPoint, as the ablation table does; the text of the same write-up calls the best scoring run an ensemble of 'DISK, SIFT with SP'
- solutions u1 score and key_points: give the first run 0.407 public / 0.467 private; the README gives 0.467 in a code comment but 0.476 in its local validation block

## jigsaw-toxic-comment-classification-challenge

- survey.limitations: says it is not certain whether rank 1's translations were translated back to English or kept in the other language. The rank 1 write-up says 'French, German, and Spanish translations translated back to English'.
- solutions r12 key_points: says the author reports similar CV, public and private scores throughout, in an entry about one member's single models. The page says this of the team's result and gives no CV number that matches the leaderboard scores of a single model.
- i1 why_it_mattered ('the gold zone and rank 49 were 0.001 apart') and i5 why_it_mattered ('ranks 19 to 49 inside 0.0003'): not checked, because the leaderboard page was not read again.
- i1 field_did and i3 field_did, statements on the 'top 3%' repository (no mention of translations, single models near 0.986): not checked, because the repository was not read again.
- i1 field_did: says the translation thread was posted while the metric was still log loss. The thread shows 0.061 to 0.059 and does not name the metric, so this is an inference and was not checked on another page.

## kore-2022

- i3 field_did and solutions r1 what_didnt_work: say that rank 1 did not apply the fix for the expansion exploit; the page says only 'The fix would have been straightforward', which implies it without stating it.
- i2 field_did: says rank 10's capture estimates assumed the worst case and were too conservative; the page introduces this with 'Probably because', so it is the team's guess.
- i1, i2 and i6 field_did: statements about rank 20 (rule-based, full-size 'zombie' fleets, discount rate chosen by eye, hyperparameter test never run) were not checked, because the rank 20 write-up was not fetched within the sixteen calls. Its rank and score (1408.2) were confirmed on the leaderboard.

## leap-atmospheric-physics-ai-climsim

- solutions r27 key_points and what_didnt_work: say the per-column ensemble weights had a higher CV; the page extract confirms only that their private score 'was not as good' and reported no higher CV on the page.
- solutions r7 key_points: says the full Hugging Face data was used only in the final week; the page's summary gives this as a team lesson and sqrt4kaido says it of himself, but Ryota and Rheinmetall list all low-res data without a date.
- solutions r3 key_points: says Camaro's four models alone scored 0.79025 public, 0.78694 private; the page's tables list five Camaro experiments. The ensemble scores were not checked.
- i1 why_it_mattered: says several teams report that stronger architectures only showed their advantage on the full data; not checked.
- i3 field_did: the Kaggle staff quote on disqualified teams (discussion/521750) was not read again; the rank 3 member's deck confirms the rest of the leak account.
- i7 field_did: that the rank 27 write-up describes no confidence head and no vertical-difference loss, and that its lat/lon and grid id auxiliary loss did not work, was not checked.

## m5-forecasting-uncertainty

- solutions r2 summary: says the point forecast is the median at level 12; the write-up blends the level 12 median as 0.8 x coefficient tuning + 0.2 x sales quantiles.
- solutions r1 (summary, key_points, stack) and what_separated_top: LightGBM quantile models per quantile and level, 126 models, randomized search and fold blending rest on a search summary of the organisers' paper; not checked, because the paper returned HTTP 403 and the rank 1 thread does not state them.
- solutions r1 key_points: 'without being the best team at any single aggregation level' comes from the same search summary; not checked.
- leaderboard_note: GoodsForecast as runner-up at about 0.159 comes from the same search summary; not checked. The leaderboard shows Ouranos at rank 2 with 0.15892.

## mercari-price-suggestion-challenge

- solutions r1 key_points: says 'The second preprocessing scheme alone gave about +0.01'. The write-up credits the 0.01 to using 2 different preprocessing schemes (2 datasets) in the ensemble, at the point where the two authors unified their solutions, so 'alone' is stronger than the page.
- solutions r9 key_points: says every part started from a public kernel, among them anttip's FM+FTRL. The page as read links discussion 47295 for FM+FTRL without naming its author and thanks anttip's work in general. The origin of the conv1d and FastText parts was not checked.
- solutions r16 summary and key_points (also i1 field_did and an i6 evidence note): say that two of the three parts are forks of public kernels. The extract of the write-up did not show a public kernel as the source of part 3. The /writeups/ address dropped links and a section on the rank 14 page, so this may be a loss in the extract. Not checked under the old address.
- solutions r22 summary: says Ridge and LinearSVR were fitted on the 2^24 hashed matrix. The extract of the write-up did not say which features the two models read. Not checked further.

## mlb-player-digital-engagement-forecasting

- summary: says the live data was scored through August 31; the sqrt4kaido blog (rank 6 member) says the evaluation phase runs 8/1 to 9/15. No host page was read to settle it.
- solutions r6 summary: says three members each built models with and without target lags; the rank 6 write-up says 'LGBM only no lag' for sqrt4kaido, so only tea and Makabe trained both kinds.
- solutions r6 key point on the first and last ranking of LightGBM with and without lags: calls them 'the team's models'; the write-up gives this ranking in Makabe's section, for his three models only.
- baseline: says rank 1 built on the host's getting-started notebook; not checked.

## plant-pathology-2020-fgvc7

- sources[] note of hamonk.github.io: says the author re-built the winner's recipe with soft labels and pseudo-labeling and reached 0.97286 private. The page lists soft labels under 'Other things I tried' and does not say whether the best score used them.
- i4 transfer: says entries below the B6/B7 at 800 px scale fall out of the medals. The rank 1 page gives SE-ResNeXt50 at 320x512 and the rank 42 page gives EfficientNet-B2 to B5 at 600x600, and both are in the medal zone.
- solutions r4 stack: lists 'tpu'. The rank 4 page only mentions TPU troubleshooting posts and does not say outright that its models ran on TPU.
- solutions r5 stack: lists 'tpu'. On the rank 5 page TPU appears only in the name of the linked notebook 'efficientnetb7-tpu-tta'.

## predict-student-performance-from-game-play

- i6 transfer: says to expect large Transformers to overfit with only tens of thousands of sequences; only rank 4 reports overfitting, while rank 1 names computing cost and speed as its reasons for dropping Transformers.
- i2 and i6 field_did: the statements about the rank 973 post, and in i2 the rank 10 author's blog, rest on search summaries; not checked.
- i5 why_it_mattered: says the three efficiency prizes equalled the top three of the main leaderboard; the overview page was not read again, so not checked.
- i1 why_it_mattered: says the host linked the raw logs and allowed them as supplemental data; the host thread (discussion/396202) was not read again, so not checked.

## rsna-str-pulmonary-embolism-detection

- solutions r7 key_points: says the author's tip, quoted by rank 5, was to write the submission only when the consistency check passes. Rank 7's page does not state it. Whether rank 5's page quotes it was not checked.
- solutions r7 score: says 0.157 private, from a search summary of the code repository title. Rank 7's page says only 'LB 0.157' and its leaderboard row is missing. The repository was not read.
- solutions r10: gives no input size. One extract of the rank 10 discussion page returned 'My models were trained on 224X224 so is faster', probably from a comment whose author was not established. If it is rank 10's own statement, a gold team trained below 256, which bears on i1.
- i2 why_it_mattered: says half of the metric is the per-image label. Not checked, no page that states the metric weights was read.
- i7 why_it_mattered: says a submission that violated the rule could be removed after the deadline. Not checked, no rules page was read.
- what_separated_top: says the silver teams read trained on 256x256 images, joined late, or improved the baseline. Rank 12's page says it moved to full-resolution images, and rank 23's page gives 320x320 crops from 512x512.

## santa-2020

- baseline and solutions r409 key_points: both say another competitor's ensemble of the pull-vegas and decision-tree notebooks finished 335th. The rank 409 page says 'Your ensemble model scored 859.7 - 793.0 over 14 submissions, earning me 335th place!', so 335th is the write-up author's own placing with that ensemble, not the other competitor's.

## seti-breakthrough-listen

- sources note of the notebook aristarhbfg/similar-images-in-train-and-test: says the rank 198 recap states that it underlies the background removal of rank 1. The recap links 'common background patterns as discussed' and describes the subtraction, but by the extract it does not explicitly tie the two together.
- solutions r15 key_points: says a teammate isolated the new signals. By the extract, the page credits the team ('finally isolated the new signals') and not one teammate.
- i2 field_did: says rank 86 suspected new patterns in the test data during the competition. Not checked.
- i5 why_it_mattered: says the public part was a random 20% of the test set. The rank 5 page confirms that the host called the split random. The 20% comes from the record's leaderboard note (about 80% private), and I did not check it.

## tgs-salt-identification-challenge

- what_separated_top: calls pseudo labels 'the one addition that ranks 1 and 4 report as carrying over to private'; the rank 4 write-up also gives +0.001 private for voting across all snapshot cycles and +0.001 private for its jigsaw rules, though a team comment says data distillation may be the only trick that worked.
- i1 field_did: says a 33rd place silver solution used pseudo labels, known only from a search summary; not checked.
- i3 why_it_mattered and summary: about 39% of training masks are empty, attributed to rank 5 in the summary; not checked.
- i5 field_did: says no gold write-up read reports removing the odd masks; not checked, except that the rank 11 write-up does not mention it.
- solutions r11 key_points: the post-processing rules are listed as three kinds; the write-up lists five rules, adding the cap rule for predicted caps and a downward extension below almost-vertical predicted tiles.

## trackml-particle-identification

- what_separated_top: says that ranks 1, 3 and 5 scored tracks 'with statistics learned from the truth data'. The rank 3 write-up says only that candidates are sorted 'in some simple way', and the organisers' paper says rank 3 keeps the candidate with the most hits and the least deviation from the local helix fits. The statement holds for ranks 1 and 5.
- solutions r7 and r12: no score is recorded. Figure 11 of the organisers' paper (escholarship.org PDF) gives 0.80414 for rank 7 (Yuval & Trian) and 0.74827 for rank 12 (Finnies).
- solution r2, what_didnt_work: cites a search summary that calls the method slow. The organisers' paper, now read, calls the approach 'prohibitively expensive' for making track candidates.
- i2 why_it_mattered: says that simple pair geometry (distance of the line from the origin, angle to the cell direction) already separates most true pairs. Not checked.
- i6 field_did: says that none of the lower-ranked write-ups reports how many true tracks were still recoverable at an intermediate point. Checked for rank 17 only, not for ranks 54, 12, 11 and 9.


# 第9波で残った記述

2026-12-30（UTC では 12-29 の 17:05 から 19:15）に、第9波の 24 コンペを調査して照合した（実行 `wf_bb6d4114-bbe`）。照合のあとで別のエージェント（Opus）が、要約と訂正後の insight を突き合わせた。下は、そのとき直せずに残された記述（23 コンペ、53 件）。`march-machine-learning-mania-2024` には残された記述が無い。
上の一覧と同じく、報告をそのまま載せている。Web の取得はしていないので、どれも未確認。
53 件のうち 21 件は、解法の `stack` の語についての報告である（第8波は 45 件のうち 5 件）。`stack` には提出した解法の語だけを載せると 2 つの指示書に書いたのは、第8波のあと（12-29 の 17:09 UTC）で、第9波の突き合わせは 24 体ともそのあとに始まった。21 件の内訳は、提出したかどうかがレコードから分からない語が 14 件、レコードのほかの場所に出てこない語が 5 件、出典が弱いか照合者のメモと食い違う語が 2 件である。チームが提出しなかったとレコードが書いている語は無かった。保守者は 1 件も外していない。第9波の最初の調査者 4 体（`open-problems-single-cell-perturbations`、`mayo-clinic-strip-ai`、`osic-pulmonary-fibrosis-progression`、`landmark-recognition-2020`）は、書き換える前の `SURVEY_BRIEF.md` を読んでいる。

## allstate-claims-severity

- solutions r2 summary says about 70 first-level models come from 'eleven model families', but its key point and stack name ten. The record does not show which count is right.
- solutions r47 summary says 'Several top write-ups thank him' for shared scripts. No other entry or verifier note in the record names a write-up that does.
- insights i3 title (may not be edited in this pass) still says the public scripts fixed log(loss + 200) with fair constant 2. The verifier's correction says rank 46 states only that most forum scripts used the fair objective, not that whole setting.

## amp-parkinsons-disease-progression-prediction

- baseline: 'Public notebooks fitted one trend per target as a function of the month' describes three notebooks whose code was not read. The field says so itself, and the record does not show whether 'one trend per target' holds for each of them

## ashrae-energy-prediction

- baseline: 'Blends of their outputs with the leaked labels written into the submission reached about 0.94 to 0.96 public'. The record supports 0.939 (rank 46), but no insight, solution entry or note gives the 0.96 or its source.
- solutions r13 summary and what_didnt_work: own models 'of every other family did worse' and CatBoost, XGBoost, neural nets and others 'all scored worse than the LightGBM kernels'. The verifier found that the page lists the per-building models without scores (i4), and the record does not show whether the page gives scores for these families.

## dstl-satellite-imagery-feature-detection

- solutions r2 stack: the tokens 'sliding-window-inference' and 'center-crop-inference' name ideas that rank 2 tested on validation. Its write-up says that not all of its ideas were in the final submission and does not say which, so the record does not show whether these two were submitted. Both tokens were kept.

## facebook-v-predicting-check-ins

- solutions r39 stack: the token bayesian-optimization is not explained by any text in the record or the verifier's notes. No check contradicts it, so it was left in place.
- solutions r13 key_points: 'top 6 candidates per row, which beat 3 or fewer' reads as a measured comparison. The only quote in the record is the advice 'Select more than 3 candidates from each model for each sample. I chose 6.', so the record does not show whether he measured it.

## global-wheat-detection

- insights i3 field_did says that rank 34 kept the public baseline's augmentations 'which include CutMix'. The verifier's note says the rank 34 page lists random CutMix but does not say it came from the baseline. This pass may not edit insights, so only the r34 key point was changed.
- solutions r3 stack tokens 'yolov3' and 'darknet53': the verifier dropped 'YOLOv3' from the i1 title, and the tokens rest on a weights file name and a search summary of the organizers' table, because the notebook code was not read. i2 still calls it a YOLOv3 kernel, so the tokens were kept.
- solutions r9 summary and stack give UniverseNet with Res2Net101, while the verifier's note on i5 says the page labels the 0.7494 to 0.7627 row UniverseNet Res2Net50. The record does not show which backbone was in the final submission.

## instacart-market-basket-analysis

- solution r9 stack: the token 'arboretum' was kept. The record says only that rank 9 compared arboretum with XGBoost and found it slightly more accurate (i5). It does not show whether arboretum was part of the submitted ensemble, which the r9 summary lists as LightGBM, H2O algorithms and Keras networks.

## landmark-recognition-2020

- solutions r31 stack, 'tensorflow': the record does not show whether it belongs to the submitted pretrained DELG model or only to the unsubmitted EfficientNet trained on Colab TPU, so the token was kept

## march-machine-learning-mania-2025

- solutions r8 key_points and survey.limitations say it is not established which team rank 8 picked by hand (the extract names Drake but describes a Duke player); the verifier's i1 note says 'picked Drake' without addressing the inconsistency.
- survey.limitations: 'Most of the final order is attributed to luck or gambling by the participants themselves' may say more than the record supports, which shows such remarks from a few authors only (for example ranks 3, 8, 90 and 550); no check corrected it and step 4 does not cover this field.
- solutions r5 key_points: the note that most of the tournament was not 'crazy', 'which suited the approach', is credited to the author; the i1 correction marks the few-upsets reading as the surveyor's, and the record does not show whether the author himself drew the link to his approach.

## mayo-clinic-strip-ai

- solutions r25 stack token 'stacking': the key points mark only the blend as '(selected)' and give the linear stack a worse private score (0.68666). The record does not say whether the stack was the second of the two final selections, so the token was kept.
- baseline: 'rank 25 started from a public multi-instance learning sample by analokamus' appears nowhere else in the record (not in the rank 25 solution entry, an insight or a check), so it could not be confirmed and was left unchanged.

## neurips-2023-machine-unlearning

- summary: 'The write-ups read describe no local version of the metric on the competition data' covers every write-up read, but only the rank 1 solution entry says so explicitly and no verifier note confirms it for the other teams. Left as it is.

## nfl-big-data-bowl-2026-prediction

- solutions r97 score: 'public 0.543 by the README, final score not read' reads as the score of the submission. The README's table gives 0.543 as the best LB of several variants and does not say which one was submitted. The score field is outside the fields this pass covers, so it was left as it is.

## open-problems-single-cell-perturbations

- solutions r18 stack: the tokens ridge-recommender, knn-recommender, extratrees, noisy-target-encoding and mixture-augmentation name model families that rank 18 compared with Py-boost. Py-boost's private score (0.748) equals the team's leaderboard score, which suggests that the scored submission was Py-boost alone, but the record does not state what was submitted, so the tokens were kept.

## osic-pulmonary-fibrosis-progression

- baseline: 'rank 1's simple logistic-regression notebook landed in the bronze zone' is stated nowhere else in the record. The r1 entry says only that logistic regression did not work, and no verifier note covers it
- solutions r36 stack: 'tabular-nn' rests on a commenter's description of the unselected notebook. The record does not say what the selected silver submission was, so the token was left
- solutions r9 summary: 'Validation used the last 3 visits as the metric does' is given in its key_points for the tabular validation only. No check corrected it and step 4 does not cover solution entries
- solutions r67 key_points: the shake-up thread's ElasticNet (22nd place) is called 'another team', but the sources note says the extract named neither the author nor the team

## petfinder-adoption-prediction

- solutions r5 key_points: says the image extractor net 'greatly increased' the score. The verifier's note on i7 quotes 'This greatly increased my score (almost 0.01 on the public LB)' for the RescuerID count. The record does not show whether the write-up uses the words for both.
- solutions r5 key_points: says the author calls the +0.007 from the GDP bug noise 'that would not have held on private'. The verifier's note quotes only 'must have been just noise', and i3 says no private comparison is given. The record does not show whether the author said the rest.
- solutions r5 stack: token 'svd'. what_didnt_work says SVD with 256 components lowered the LB, and no key point names SVD in the submitted models. The record does not show whether another SVD size was submitted, so the token was kept.

## pokemon-tcg-ai-battle-challenge-strategy

- survey.limitations says 'write-up pages do not show the team', but the record's source notes give write-up titles that name the team for rank 2 ('Unown Gradiant') and rank 7 ('Yaruki Genki Miwa Haruki'). No check corrected this, and step 4 does not cover the field.
- solutions u4 stack holds 'behavioural-cloning' and 'ppo-residual'. The summary lists both as part of the agent, while what_didnt_work reports the cloning model 8.30 points behind a comparison agent and the residual's gain falling to about +0.8 on another seed. The record does not say whether either was in the final submission.

## quickdraw-doodle-recognition

- baseline: says a public bidirectional LSTM kernel gives LB 0.825 in its title; no source entry, insight or solution in the record gives that kernel or score
- baseline: says the rank 258 write-up credits hengck23's posts; the rank 258 solution entry and the verifier's notes do not mention this (the rank 14 entry does confirm it for rank 14)
- solutions r5 key_points: 'after convergence at 128' for the aggregated batches is kept; neither the insights nor the verifier's notes confirm that timing

## santa-workshop-tour-2019

- solutions r48 stack 'greedy-heuristic': the greedy search was one of eight attempts, and the record does not say whether it fed the final Gurobi run (seeded with a 77,251.19 solution) or was dropped
- solutions r51 stack 'simulated-annealing', 'local-search', 'hungarian-method': the record does not say whether these 69xxx solutions seeded the 4-day MIP run during the competition; it states 69xxx starts only for the runs after the deadline

## santander-value-prediction-challenge

- summary: 'Two months in, participants showed ...' - no insight, solution entry or note gives the date of the disclosure
- summary and leaderboard_note: the public/private split of about 9% / 91% - the verifier's i6 note says that it was not shown on the leaderboard address read and was not checked again
- solutions r1 summary: 'The team that first exploited the row and column time-series structure' - the record supports that the team disclosed the first ordered group, not that it was the first to exploit the structure
- solutions r1 stack: 'target-encoding' and 'histogram-features' - no key point, insight or note mentions them, so the record cannot confirm or refute them
- solutions r3 stack: 'feature-selection-by-importance' - no key point, insight or note for rank 3 mentions feature selection
- solutions r16 stack: 'pca' and 'k-means' - no key point, insight or note for rank 16 mentions them

## two-sigma-connect-rental-listing-inquiries

- baseline: lists a public LightGBM starter kernel among those the write-ups credit, but no solution entry or insight names a write-up that credits it
- baseline: says the rank 2 author calls KazAnova's StackNet example script a new baseline; no solution entry, insight or verifier note repeats or confirms this
- solutions r32 stack: token 'ordinal-classification' names the hand-built ordinal formula that the author found stacking handles; the record does not say whether it was in the submitted solution, so the token was kept

## web-traffic-time-series-forecasting

- summary: 'Most series are low-traffic and noisy (ranks 5 and 8 say so)'. The rank 5 entry supports low volume for most pages, but nothing in the rank 8 entry or in the notes shows that rank 8 says it.
- solution r2 stack 'huber-regressor': the record gives the Huber regressor only as a stage-1 comparison (43.9), and describes the submission as a feedforward network plus XGBoost. It also says the exact final combination was not established, so it does not show that the Huber model was left out.
- solution r14 stack 'per-cluster-models': the author calls training a model per cluster his best trick, but the record does not say whether the submitted average used it or only the best model that he could not submit.
- solution r120 stack 'theta', 'auto-arima' and 'tbats': these were candidates in the per-series selection, while the final blend is given as about half median and half exponential smoothing. The record does not say whether they were in the submission.
- solution r8 summary says the fallback is 'the median of medians of the best public kernel' and the source note says rank 8 reuses that kernel, while a key point says 'nearly identical to the best public kernel'. The record does not show which wording is right.

## wsdm-cup-multilingual-chatbot-arena

- solutions r31 key_points: the distillation loss is described 'with three teachers weighted 1/3 each', while the key point before it lists four soft-label models (Qwen 7B, Gemma 9B, Gemma 27B, Phi 14B). The record and the verifier's notes do not show whether the 1/3 weights belong to teachers or to the three loss terms.
- solutions r3 stack: the tokens 'fasttext' and 'deepspeed' appear nowhere else in the rank 3 entry, the insights or the verifier's notes. Nothing contradicts them, so they were left in place.

## youtube8m-2019

- leaderboard_note: 'The private leaderboard uses about 80% of the test data' is not backed by any source note, insight or check in the record. Nothing contradicts it, so it was left as it is.


# 第9波の照合者が、直さずに報告した点

第9波の照合者（Opus）は、直さなかった点を作業の報告に書いた（24 コンペ、126 件。`pokemon-tcg-ai-battle-challenge-strategy` には仕上げの照合者の 5 件を含み、見出しを分けてある）。照合者がページを読んだうえでの指摘と、「このページは読んでいない」という断りである。照合者は指摘の先の記述を直していないが、そのあとの突き合わせが直したものが混じっている。どれが直ったかは数えていない。拾う前に、レコードの今の記述を見る。別の読み手は確かめていない。報告の該当する部分をそのまま載せている。

第9波の 162 件に、未照合の insight は無い。`pokemon-tcg-ai-battle-challenge-strategy` の i3 は、照合者が取得の上限（16 回）で残し、仕上げの照合者が 11 回の取得で `partial` と判定した。`dstl-satellite-imagery-feature-detection` の i6 は `unverifiable` と判定された。1 位の解説（Medium に移ったインタビュー）が直接の取得を拒み（HTTP 403）、1 位についての半分を確かめられなかったためである。2 位についての半分は、照合者がクラスごとのスコアまで確かめている。定石はこの insight を引用できない。`unsupported` は 0 件。

指示書から外れた点が 2 つある。`march-machine-learning-mania-2025` の照合者は、取得 16 回のほかに Web 検索を 1 回使った。`VERIFY_BRIEF.md` の上限は取得 16 回で、検索を数えるかどうかは書いていない。`web-traffic-time-series-forecasting` の照合者は、プロキシへの取得 2 件を 1 つのメッセージで送った（指示書は 1 メッセージに 1 件）。2 件とも本文が返った。

調査者 24 体のうち 21 体が `PASS`、3 体が `ISSUES` と報告した。3 体とも 3 通りのリンク探しを試していて、レコードは `validate` を通る。`ISSUES` の理由は、読めた範囲が指示書の基準に届かなかったことである。

- `dstl-satellite-imagery-feature-detection`: 1 位の解説を直接読めなかった（HTTP 403。プロキシには送っていない）。1 位の記述は検索の要約に基づく。
- `march-machine-learning-mania-2024`: 下位との対比に使える解説を 1 件しか読めなかった（基準は 2 件）。494 位の振り返りのスレッドは、アドレスが見つからなかった。
- `neurips-2023-machine-unlearning`: 最終順位が明らかに下の解説を 1 件も読めなかった。下位のスレッドはアドレスが取れなかった。そのため i2 と i3 の `contrast_basis` は `inferred` になっている。

`web-traffic-time-series-forecasting` の調査者は解法を 17 件と報告したが、ファイルには 18 件ある。報告の本文が挙げる順位も 18 個なので、報告の数え違いである。

## allstate-claims-severity

- insights i4 transfer: says to expect 'a few tenths of a percent' from a range-specific correction; the pages give 0.2 to 0.4 points on a score of about 1,110, which is a few hundredths of a percent.
- insights i4 why_it_mattered: cites a search summary of rank 2's Kaggle blog interview (stackers predict too high for small losses and too low for large ones); not checked, the interview was not opened.
- solutions r2 what_didnt_work: 'Hand-crafted features never paid off for him' comes from the same interview summary; not checked.
- solutions r2 key_points and insights i2 winners_did: say that quantile regression minimizes MAE or absolute error; true of the method, but the write-ups of ranks 2 and 8 do not state it.
- solutions r28 sources note: says the extract did not show the opening post of thread 26410; this fetch showed the 28th-place text by sadz2201 as the first post, so whether it is a comment or the opening post is unclear.
- insights i6 field_did: says no other write-up read describes a check of out-of-fold against test predictions; asked only of rank 24's page, which has none. Not checked for the other write-ups.

## amp-parkinsons-disease-progression-prediction

- solutions r5 summary: says the control group has 'no updrs_4 tests'. The page says in one place that updrs_4 'has rarely been measured for them' and in another that the experimenters may have decided to skip the test.
- solutions r12 key_points: says the trend by the NPX of protein P05060 'contributed most to the public score'. The page says that it 'greatly contributed to improving the Public LB score', not that it contributed most.
- what_separated_top: says 'The top 18 teams found that the visit schedule tells real patients from the control group'. The only source is rank 4, who writes 'I believe the top 18 teams used signal from patient visit dates'.
- solutions r43 stack: holds the token 'public-notebook-base'. The page says that only the linear model (updrs_4 and the fallback) comes from the public notebook. The main models are the author's own CatBoost models.

## ashrae-energy-prediction

- i7 field_did: says no other write-up read mentions a target per floor area. Not checked: the other pages were not asked about it.
- i6 field_did: says none of the teams with many features (public rank 40, ranks 25 and 20) reports a harm from them, while solutions r25 what_didnt_work lists 'More features for the neural nets'. The two parts of the record disagree. Not checked on the rank 25 page.
- solutions r5 stack: the token 'leak-weighted-blend' stays. The page lists the leaked data beside a weighted average per meter and year and does not say that the weights were fitted on the leak.
- ranks of i1, i2, i3, i5, i6 and solutions r13 rank: say 13. The author's page states gold and no final rank, and the leaderboard extract drops row 13. The index that gives 13 was not read again.
- i5 field_did: cites the title of discussion 125843. Not checked: the thread was not opened.

## dstl-satellite-imagery-feature-detection

- solutions r1 (summary, key_points, what_didnt_work, stack): describes more than 40 networks, NDWI and CCCI masks, unions and a 0.50434 private score, all from search summaries. Not checked: the interview page answered the direct fetch with HTTP 403.
- i4 and i6 field_did, and solutions r12 (summary, key_points): say that rank 12 averaged up to 15 seeds for the vehicle classes. The page says that the average was over 'up to 15 different models' and that different models used different random seeds.
- solutions r2 stack: holds the token center-crop-inference. The rank 2 write-up tested the centre crop on validation and says that not all of its ideas were in the final submission, without saying which.
- solutions r2 what_didnt_work and i5 why_it_mattered: say that training was very unstable according to the other rank 2 member. Not checked: no call asked the write-up about it.

## facebook-v-predicting-check-ins

- sources[] note of github.com/alexander-rakhlin/Facebook-V-Predicting-Check-Ins: says rank 38 (0.60002). The private leaderboard shows rakhlin at rank 37 with 0.60002, and YijunMa at rank 38 with 0.59993.
- solutions r26 summary: says 'an ensemble of 8 per-cell models'. The write-up describes only the XGBoost models as run per cell, and does not say so for the random forest and the three KNN models.
- solutions r26 key point 4: gives the grid search over cell size, border extension and rare-place threshold without a limit. The write-up says it covered the first 5 of the 8 models.
- solutions r5 summary: says '13 per-cell models'. The README gives cell counts as parameters, but the fetched extract could not confirm that the naive Bayes and KDE models are fitted per cell.
- insight i4 field_did: says that ranks 28 and 130 trained on rows from beyond the cell border. Not checked again. It rests on the solution entries of the record.

## global-wheat-detection

- sources note for discussion/179055 (solutions r3): says the extract does not say who wrote each comment; the page names the commenters (OrKatz, See--, JT-karl, HEEEEE).
- survey.limitations: says rank 3 rests on 'unattributed comments' and that 'the run-to-run spread in insight i1 rests on one commenter's re-run'; the comments are attributed, and that commenter suspects a Kaggle bug (submission not re-run), not run-to-run spread.
- solutions r9 summary and stack (res2net101): the write-up's models section says UniverseNet + GFL uses Res2Net101, but its score table labels the same model UniverseNet Res2Net50.
- solutions r42 key_points: says Faster R-CNN was chosen over D5 for retraining by trial and error; the page's trial-and-error remark answers a comment that asks about the pseudo-label predictor, so it is not clearly about the retraining model.
- solutions r34 summary and key_points, and i3 field_did: say the augmentations, CutMix included, were kept from the public baseline; the page lists random CutMix and says the baseline was not changed much, but does not say CutMix came from it.
- i1 transfer: its advice to re-run the submission and measure the spread rests on the run-to-run reading, which no source settles; the field is outside the verdict and was not changed.
- solutions r42 key_points: says the pseudo labels were fused by WBF with the provided ground truth; not checked.

## instacart-market-basket-analysis

- what_separated_top: says almost everyone who medaled used GBDT on hand-built features plus Faron's kernel. Not checked: the pages read cover six medal teams, rank 54 does not say how the basket was chosen, and rank 4 calls Faron's script sub-optimal.
- i4 field_did: says every other solution read (ranks 2, 4, 6, 9, 18, 54) is GBDT on hand-built aggregates. Not checked for rank 54: no question was asked about the model type.
- i4 transfer and solutions r3 and r4 score: 0.4081 for rank 3 (0.0001 behind rank 2) and 0.4074 for rank 4 come from the third-party recap. Not checked: the recap was not read, and the leaderboard extract again lacked ranks 3 and 4.
- i1 field_did: says the public kernel arrived late in the competition. Not checked: no publication date was read.
- survey.limitations: says the rank 2 interview 'is recorded from a search summary'. The only figure taken from it (None model, 0.400 to 0.407) is now removed, and the interview still returns HTTP 403 on a direct fetch.
- leaderboard_note: calls the scores private. The scores for ranks 1, 2, 15, 18 and 49 match, but the page extract does not label the table as private.

## landmark-recognition-2020

- what_separated_top: says the gold teams lowered the confidence of every prediction by its similarity to known non-landmark images. The write-ups of ranks 3 and 7 describe no such step; only ranks 1, 2 and 6 do.
- what_separated_top: says the silver teams read used GLDv2 clean only. Rank 21 trained on GLDv1 plus GLDv2 clean, rank 35 names no dataset, and rank 31 submitted the pretrained DELG model.
- solutions r2 what_didnt_work: says the index used GLDv2 clean only. The page says so explicitly only for the local validation index; for the submission it is implied by the author's regret at not using all 3.2M images.
- solutions r31 summary and key_points: attribute 0.4924 public / 0.4721 private to the author's own EfficientNet. The page gives these scores in its EfficientNet section but, as the fetch answer reads it, does not tie them clearly to that model.
- leaderboard_note, n_teams and the scores of ranks 1, 21, 22 and 31: not checked, the leaderboard and overview pages were not fetched.
- i1 why_it_mattered: says most test images show no landmark. Not checked for the 2020 test set; the third-party page gives 98% for the previous year's test set only.

## march-machine-learning-mania-2024

- i2 transfer: says that rank 3's input was paid. Rank 3's page does not say so; only a commenter shown as 21st says that Silver Bulletin 'is not a freely available data source'.
- solutions r4 key point: says '10,000 brackets per entry'. The page says 'the full 10k brackets for granularity' and does not say that this holds for each entry. The r4 summary ('Two entries of 10,000 simulated brackets each') has the same point.
- i2 field_did and baseline: the public goto_conversion notebook's private score of 0.06035 and its bronze-zone placement. Not checked; the notebook page was not fetched.
- leaderboard_note and solutions r1 and r2: scores 0.05313 and 0.05437. Not checked; the leaderboard extract starts at rank 9 and the scores were not asked for on the two write-up pages.

## march-machine-learning-mania-2025

- solutions r8 key_points: says which team was picked by hand is not established (Drake, but described with a Duke player). The write-up as read in this check says 'I chose Drake, as this year seemed to be their best chance.'
- survey.limitations: says the rank 8 extract names the picked team inconsistently. This check read only Drake.
- leaderboard_note, score of solutions r1, r2 and r3, and impact of i1 and i6: the scores 0.10411, 0.10427 and 0.10564 were not read on any page. The leaderboard extract starts at rank 9 and clist.by rounds to two decimals. A new search summary repeats all three.
- survey.limitations: says the scores of ranks 4, 6, 7 and 8 are unknown. A search summary in this check gives 0.10598, 0.10753, 0.10764 and 0.10764. Not checked on a page.

## mayo-clinic-strip-ai

- i7 field_did: says ranks 2 and 3 averaged independent tile predictions without a MIL head. Not checked: my questions on those two write-ups did not cover it.
- solutions r7 key_points and what_didnt_work: say that capping or limiting the tiles taken from large slides reduced overfitting. The page says some images dominated the tile numbers and caused overfitting, and that the fix was to adjust the top percentage of tiles selected from larger images. The 25-tile limit is a separate step for the classifier.
- solutions r13 summary and key_points: say the baseline was set aside and not developed further. The page says the author put together a solid initial baseline early on and 'got busy with other things', and does not say outright that it was not developed further.
- leaderboard_note: says the rank 637 submission would have placed 31st on private. The thread says '31st place' without naming the private leaderboard.

## neurips-2023-machine-unlearning

- what_separated_top (second sentence): says the published methods that ranks 5 and 6 tested start from the intact model and nudge it. The rank 6 page lists a final-layer reset among the baselines it tested, which is itself a reset.
- solutions r8 key_points: says Gaussian noise with std 0.1 is added to the retain images. The rank 8 page gives 0.1 for an experiment, and for the final solution says the noise has zero mean 'with 0.01 sigma'.
- solutions r3 key_points: says best 0.0968 and average 0.092 on the first half of the test data. The rank 3 page describes 0.092 as 'the average of all scores of this same algorithm', and the fetched answer did not tie it to the first half.
- summary: says the write-ups read describe no local version of the metric on the competition data. Discussion 458648 mentions an 'excellent result achieved with the local dataset and the public leaderboard' without saying what that dataset or its metric was.
- survey.limitations and leaderboard_note: present ranks 1, 4 and 8 as derived, and rank 8 as possibly rank 7. The organizers' paper says the methods it analyses 'ranked 1-8 on the leaderboard, excluding 5th place'. If its listing order (Fanchuan, Kookmin, Seif, Sebastian, Amnesiacs, Sun, Forget) is the rank order, which it does not state, that gives ranks 1, 4 and 8.
- sources and i2 evidence, github.com/google-deepmind/unlearning_evaluation: recorded as search_summary. A direct fetch now works and confirms 512 runs of the algorithm and of the oracle, and that this is the competition's scoring code.
- baseline: says the Finetune baseline uses learning rate 0.001 and weight decay 5e-4. Not checked: only one epoch of SGD with momentum 0.9 and the 93.6% and 85.6% accuracies were confirmed.
- i3 field_did: says a thread titled 'From top 50 to 800th place' exists. Not checked.

## nfl-big-data-bowl-2026-prediction

- survey.limitations: says the ablation numbers 'come from a commenter's rerun of the winner's released code'. The rank 1 page shows gezi's own 10-fold runs and does not say that the released code was run. The insights and the r1 entry are corrected, but this field is outside the ones step 6 lets the verifier edit.
- summary: gives 14,108 plays for the training season, after cleaning by the rank 24 write-up, and the rank 24 page confirms that number. The winner's slide 5, as read by the fetch model, gives '272試合' and '4317プレイ' for the same 18 weeks. This may be a misread of the slide and was not settled.
- i3 field_did: says ranks 1 and 4 reached gold on the competition data alone. The rank 4 page confirms this for rank 4. I did not check it for rank 1.
- what_separated_top: 'rank 5 pseudo-labeled the players without labels, which the silver rank 19 author names as his miss' can be read as the pseudo-labeling being the miss. The rank 19 page names only the data of earlier Big Data Bowls as the miss.

## open-problems-single-cell-perturbations

- i5 field_did: says a search summary of one competitor's CV describes a top 10 percent entry built on SCENIC+ network priors. No evidence URL is given for it, and I did not check it.
- solutions u1 summary and key_points: say that training rows of CD8 T cells were left out and that excluding them 'did help improve the model'. The fetch answer quoted only 'including CD8 T cells gave a worse score' and found no explicit statement that rows were excluded.
- solutions u1 key_points: say the four-fold cross-validation was taken from a public notebook. The page says 'I included the cross-validation strategy that makes four folds' and credits the notebook 'scp-quickstart-another-cv-strategy' for the Ridge model, not explicitly for the folds.
- leaderboard_note: calls the leaderboard scores private. The fetched leaderboard labels the column only 'Score'; the values for ranks 4 and 18 match the private scores in those teams' write-ups.
- leaderboard_note, solutions r8 key_points and i1 impact: call rank 8's 0.547 a public score (r8 key_points also 0.549 and 0.551). The write-up says only 'LB score', and speaks of the private result as still unknown.

## osic-pulmonary-fibrosis-progression

- solutions r34 summary and i4 field_did: say the ResNet50 was trained end to end on CT slices (the r34 summary adds the metadata features). By the fetch answer, the rank 34 page confirms ResNet50 and the metadata from Ulrich's kernel, but does not say 'end to end' and lists a simple concatenated metadata head as not working.
- i2 field_did: says neither write-up (ranks 1 and 9) names the public notebooks, while the baseline field says rank 1 names khoongweihao's EfficientNet + quantile regression notebook. Not checked which is right.
- leaderboard_note and i7 why_it_mattered: the rank 1 score -6.8305, and the 0.0107 gap to rank 14 that rests on it, come from a search summary. The leaderboard page again showed only ranks 2 to 49. Not checked.
- i1 title and why_it_mattered: the 15% public share and the test set of about 200 patients come from rank 1's README and a search summary of discussion 185077. Neither page was read in this check.
- i6 title and ranks: rank 10's page only links ttahara's kernel for the augmentation and does not describe it. The kernel was not read, so it is not checked that rank 10 also treated every measurement as a baseline.

## petfinder-adoption-prediction

- solutions r1 key_points (last entry): gives the neural net of the solution as CV 0.455. The tyu post says the 0.455 net was dropped for diversity ('But I dropped it because of diversity') and gives CV 0.435 for the NN it describes.
- solutions r1 key_points: adversarial validation for g_features dropped about 15% of train, with no effect stated. The slide deck has the line 'worked well on Public but not on Private' on the slide after the one about removing train data unlike test. The text layer is garbled, so the link to adversarial validation is inferred from the slide order.
- solutions r5 key_points: the image extractor net 'greatly increased' the score. Not checked. The page's words 'This greatly increased my score (almost 0.01 on the public LB)' were returned for the RescuerID count, and the extractor passage was not asked about.
- what_separated_top: 'The silver teams started from the same public kernels'. Not checked for rank 29. The parts of its README that were read were not asked about public kernels.

## pokemon-tcg-ai-battle-challenge-strategy（仕上げの照合者の報告）

- Left unchanged: i4 impact (sealed): says a public deck list alone moved the Simulation rank 1,160 author from 409.4-677.5 to 993.8. The Fusic article, as read through the fetch tool, says an adjusted Alakazam version reached 861.2 before the 993.8, so 'alone' and the starting range may be too strong.
- Left unchanged: solutions r5 what_didnt_work: says behavioural cloning from ladder replays was dropped. The page adds that the very first network was cloned from rule-based Dragapult and Mega Lucario agents as a warm start, which the r5 entry does not mention.
- Left unchanged: solutions r8 key_points: says '500k games per deck, 200k per opponent'. The fetch tool's reading of the page gave 500k steps for single-deck fine-tuning and 200k for opponent fine-tuning. The unit was not checked with a second call.
- Left unchanged: solutions r8 score and leaderboard_note: neither gives a Simulation rank for Strategy rank 8. The slides of the rank 3 team list Petit Canard 5th there, with about 5.58M parameters.
- Left unchanged: i3 field_did, the sentence on rank 15 (hand-coded goal generator and commander rules): not checked, because that write-up was not fetched in this run.

## pokemon-tcg-ai-battle-challenge-strategy

- solutions r2 summary, stack token 'transformer', and i3 winners_did: say that the rank 2 policy is a Transformer. Per the fetch answer, the write-up says 'memoryless 4.4M parameter model' and 'four-layer attention network' with pointer attention, and never uses the word Transformer.
- i4 impact and solutions u4: the Simulation rank 1,160 author's scores 409.4-677.5 and 993.8. Not checked: the Zenn article was not read because the calls ran out. The i4 note says so.
- i7 winners_did and solutions r4 key point: quote the rank 4 write-up, 'won only about 20% when our policy played it'. I read 'it' as Slowking being piloted by the policy. The surrounding sentence was not read a second time, so that reading is not confirmed.

## quickdraw-doodle-recognition

- baseline: says 'the silver write-ups of ranks 14 and 258 credit his posts'; the rank 258 author won no medal (the record's own r258 entry says so), and that page credits hengck23 only in its acknowledgments
- solutions r21 what_didnt_work: says the team 'did not exploit balancing of the test distribution'; the page says 'We didn't noticed that the test is balanced'
- i1 field_did: says the write-ups of ranks 8 and 24 mention no balancing; not checked (the rank 8 page was read but not asked this, the rank 24 page was not read)
- i4 field_did: says the write-ups of ranks 1, 8 and 24 mention no pseudo labels; not checked (ranks 1 and 8 were read but not asked this, rank 24 was not read)
- i2 why_it_mattered and i3, i5, i6 field_did: statements about rank 24 (not trained to saturation, timing channels, hand-chosen encoding, correlation-weighted mean); not checked, the rank 24 write-up was not read
- i2 field_did and baseline: public fastai starter with resnet34 on 2 million drawings at slightly above 0.9; not checked, it rests on a search summary

## santa-workshop-tour-2019

- survey.limitations: says the rank 29 repository was seen as a search summary only. Its README was fetched in this check and its source entry now says fetched; the PDF with the model was not read.
- solutions r1 and r42, rank: the record takes both ranks from the index. Neither write-up states a rank and both leaderboard rows are missing. The index was not read again, so these two ranks were not checked.
- solutions r1 summary: says 'A Gurobi-only solution'. The page names Gurobi and does not say it was the only solver.
- solutions r31 key_points: says 'Gurobi with default behaviour'. The forum post says 'without any custom optimizations or cuts'; neither page read uses the words default behaviour. The blog's '3% after 5 hours' and the 12 GB of memory were not checked.
- baseline and solutions u1: say golubev's MIP optimizes only the preference cost. The bronze post calls it 'MIP preference optimization' and does not say only.
- i3 winners_did and solutions r39 key_points: say the bands of 60 and 80 are centred on the LP solution's daily occupancy. The centre was not checked.
- what_separated_top and i6: say that tied teams are ordered by who reached the optimum first. Rank 29's repository says others were faster and rank 13 ties its gold to speed, but no page read states the tie rule.
- solutions r48: the README reading found no list of reasons for missing the optimum, which contradicts the first survey's reading. The claim was removed on that one reading and not read a second time.

## santander-value-prediction-challenge

- solutions r1 summary: says the team 'first exploited the row and column time-series structure and then disclosed it'; post 65272 credits Simo Korkolainen as 'the first one to spot the leak'.
- solutions r1 stack: has the token 'client-aggregates'; post 65272 only says that aggregations over a client's rows 'can be used to improve the features', not which submitted model used them.
- solutions r40 stack: has the token 't-sne'; the write-up only says that clustering with t-SNE 'might help' and does not say how the author found his 72 groups.
- what_separated_top: says that every medal team overwrote predictions with leaked targets; no page read states this for all medal teams, and it was not checked.
- i6 title and why_it_mattered, and leaderboard_note: the 9% public / 91% private split was not shown on the leaderboard address that was read, and it was not checked again.
- i1 field_did (kownse, 16 series), i2 field_did (rank 243 README) and i3 and i5 field_did (rank 108 README): those READMEs were not read again, so these statements were not checked.
- solutions r5 sources: the vlarine GitHub folder is marked not_accessed; a direct fetch returned only a file listing without a README, so the entry was left as it is.

## two-sigma-connect-rental-listing-inquiries

- insights i1 and i6 field_did, and solutions u1/u2 (u2 = Mamy Ratsimbazafy): they say the unranked author extracted 800MB of image metadata without looking at the folder times and submitted a single model. Not checked: his write-up (discussion/32132) was not read.
- solutions r1 what_didnt_work: says a description feature that classifies the listing source improved the public score and hurt the private score. solution.txt mentions the feature and gives no such effect. The GitHub README was not read, so this was not checked there.
- solutions r1 sources note: says solution.txt has the same content as the README. Not checked: only solution.txt was read.

## web-traffic-time-series-forecasting

- solutions r5 summary: says four parts, day-of-week medians included, are mixed with smooth weights. The rank 5 write-up says the weekly pattern was added to the prediction after the mixing.
- solutions r120 summary and key points, and the i1 evidence note on discussion 39887: call the final model of miguel perez a blend of about half median and half exponential smoothing. The extract of his comment in 39887 describes exponential smoothing alone. The half-and-half share was not checked in thread 39367.
- solutions r1 key point 1: says lagged pageviews 'surpassed' the attention variants. The write-up says 'even slightly surpassing attention in prediction quality'.
- i3 impact, i6 field_did and baseline: public median kernels at 44.5 and 44.9 on the stage-1 leaderboard. Not checked, because no kernel page was read.
- i2 field_did: says the network of rank 14 describes no year-ago input. Not checked. The record also gives rank 14 medians over 1 to 89 weeks, which reach back more than a year.

## wsdm-cup-multilingual-chatbot-arena

- what_separated_top: says the silver teams at ranks 31 and 34 used soft labels from 9B to 27B judges; the rank 31 README also lists a Qwen 7B model among the soft-label models, and i1 says 7B to 27B.
- solutions r12 summary: says the team trained with hard labels; not checked. The rank 12 page was only found to mention no pseudo-labeling and no distillation.
- solutions r35 score: gives 0.701 public; the extract of the Zenn article says it does not report the team's own private or public score. 0.705067 private is confirmed by the leaderboard. Whether 0.701, a value in the article's ensemble table, is the final submission was not checked.
- i2 why_it_mattered and what_separated_top: say the competition gave about 48k labeled battles; not checked.

## youtube8m-2019

- solutions r1 summary: says the final submission is a plain average of 14 segment models. The write-up's score table averages 'the above models' (14 rows), but its overview says 'an average blend of all v3 models' and never defines v3.
- solutions r7 summary: calls it 'a solo PyTorch solution'. The write-up is written in the first person and never says solo.
- i3 field_did: says rank 13 found a larger MoE classifier no better. Rank 13's write-up does not mention it, and its paper (arXiv 1911.06866) was read but not asked about this, so the claim was not checked.
- i2 field_did, the baseline field and solution u1: say the author of 'first silver medal' ran the host DBoF baseline with little tuning. That page was not fetched again, so this was not checked.

# 第10波で残った記述

2026-12-30（UTC では 12-29 の 19:15 から 21:15）に、第10波の 24 コンペを調査して照合した（実行 `wf_d88de880-ff2`）。照合のあとで別のエージェント（Opus）が、要約と訂正後の insight を突き合わせた。下は、そのとき直せずに残された記述（23 コンペ、51 件）。`leash-BELKA` は照合が止まったので、突き合わせをしていない（次の節に書いた）。
上の一覧と同じく、報告をそのまま載せている。Web の取得はしていないので、どれも未確認。
51 件のうち 23 件は、解法の `stack` の語についての報告である（第9波は 53 件のうち 21 件）。第10波は、調査者も照合者も突き合わせも、`stack` には提出した解法の語だけを載せると 2 つの指示書に書いたあと（12-29 の 17:09 UTC）に始まった最初の波である。23 件の内訳は、提出したかどうかがレコードから分からない語が 15 件、レコードのほかの場所に出てこない語が 4 件、出典が弱いか語の言い方が合わないかもしれないものが 4 件である。この分類は保守者が報告の文から付けた。チームが提出しなかったとレコードが書いている語は無かった。保守者は 1 件も外していない。
15 件のうち 2 件は、先に見る値打ちがある。`covid19-global-forecasting-week-5` の 2 位の語は、メンバーが第1週から第4週について書いた解説に基づく。第5週のモデルは分からないとレコード自身が書いている。語で検索するエージェントが、確かめられていない手法を 2 位の第5週の解法として読むおそれがある。`sp-society-camera-model-identification` の 10 位の `inceptionresnetv2` は、最終のスタッキングの 9 モデルに入っていない。もう 1 つの最終提出（重み付き平均）の中身はレコードに無いので、保守者は外さなかった。

## ai-mathematical-olympiad-prize

- baseline says that a third-party report has all four top teams 'acknowledging' the public notebook, while the sources note for mlcontests.com says that all four 'built on' it. The record does not show which wording the report uses, and no insight says that rank 1 built on the notebook.
- solutions r3 key_points[0] says 'The gain over the public notebook came from throughput and from the vote rule'. The record gives 21 for rank 3 against 20 for the notebook, which is inside the seed noise that rank 4 describes, and no measured effect for either cause. Step 4 does not cover solution entries, so it was not changed.

## airbus-ship-detection

- solutions r14 stack: the tokens 'resnet18' and 'se-resnext50' name models of an ensemble that gave 0.001 to 0.002. The record says the best ensemble was not selected, but not whether the submitted solution used these models, so the tokens were kept.

## arc-prize-2024

- solutions r3: the summary says the solution 'builds on icecuber's 2020 solver code', and stack lists icecuber-solver and dsl-search. The notebook text was not read. The record supports this only through the notebook's input dataset 'ARC solution source files by icecuber' and the technical report's 'program search', so it does not show whether the statement and the two tokens are right.

## cafa-5-protein-function-prediction

- solutions r4 stack token 'ridge': key_points say only that Ridge sometimes beat the neural network for some ontologies, and the summary describes one Keras network per ontology plus a public ensemble. The record does not say whether Ridge was part of the submission, so the token was kept.

## covid19-global-forecasting-week-5

- solution r2 stack: growth-rate-decay-model, lightgbm, manual-postprocessing-rules and public-solution-blend come from the members' write-ups of weeks 1 to 4, and the record says the team's week 5 model is unknown. No check removed them from rank 2, so they stay, but a token search can send an agent to rank 2 for a week 5 method that nobody established.
- solution r5 what_didnt_work: 'Other kinds of rolling-window functions lowered the validation score' is ambiguous, because lower is better in this metric. The record does not show whether the score got worse or the number got smaller.
- survey.limitations calls the deleted rank 3 page a write-up, while the note of that source says the index lists it as the rank 3 code link. The record does not show which it was.

## data-science-bowl-2018

- solutions r3 stack token `dilation`: the record says a binary dilation gave a very similar private score to the 15-variant TTA, but not whether the final submission used it. The token was kept.
- solutions r7 summary and last key_point: the 0.608 submission is compared with rank 6's final score of 0.59407. The verifier found that the README does not name the leaderboard for 0.591, and the record does not say which leaderboard 0.608 refers to.

## detecting-insults-in-social-commentary

- solutions r4 stack: the token 'elastic-net'. The check of i3 found that the competition runs use both elastic-net and L2 penalties, and the record says the sources do not show which run was submitted, so it is not clear whether the token belongs.
- solutions r8 stack: the token 'l1-regularization'. The record mentions only L2 maximum entropy (as the starting point, from a search summary) and nothing on L1. No check covered it, and the blog returned HTTP 404.

## dfl-bundesliga-data-shootout

- solutions r4 stack: token grayscale-frame-stacking. The input is 11 channels of absolute differences between grayscale frames, and the verifier removed 'raw frames' for this rank; the record does not settle whether the token should cover stacked differences
- solutions r6 stack: token mixup. Mixup raised Val AP and lowered the public LB, and the record does not say whether the final three full-fit models used it
- solutions r34 stack: the model tokens (swin-transformer-3d, slowfast, netvlad++) name models that the team tried; the write-up does not say which model produced the final 0.519

## fide-google-efficiency-chess-ai-challenge

- insights i1 title: says 'the field kept the hand-crafted one', but its field_did names only ranks 49, 9 and 4 and rank 3's remark on Ethereal versions. The verifier narrowed the same kind of wording in the title of i7. This pass may not edit insights.
- solutions r3 stack: the token 'weight-transposition' is not backed by any insight, key point or verifier note for rank 3 (i4 credits transposing the weights to rank 1). Nothing in the record contradicts it either, so it was kept.
- solutions r4 summary: credits 'memory work, pondering and time management alone' with reaching the gold range on average, while the key point names time management, pondering and no needless table initialisation. The record does not show which is right.
- survey.limitations: says the ladder level of the public baseline is known only through rank 49, while baseline also gives a private score of 461.7 for a public notebook, taken from a search summary. Left as it is, because the record does not show which entry stands for the public baseline.

## g-research-crypto-forecasting

- baseline: 'a neural-network notebook by lucasmorin that rank 13 adapted'. Neither the r13 entry, the insights nor the verifier's notes mention this notebook, so the record neither confirms nor contradicts it.
- insight i1 title (not editable in this pass): it still opens with 'Decisions came from long walk-forward folds', although the check narrowed the same claim in winners_did to testing ideas, with feature work guided by feature importance.

## google-code-golf-2025

- solutions r1 summary: 'The only automation that mattered was zlib compression with exec' conflicts with the entry's own key point and with i5, which say that pysearch was used extensively. No check corrected it, and step 4 does not cover solution entries.
- solutions r5 summary: recovering the generator seeds 'paid off on one task only'. i7 and the key point say only that it was used on task096, which still ended 48 bytes above the best known size, so 'was used on' would be safer.
- sources, leaderboard note: '42 of the top 50 rows came back' implies eight missing rows, but the note lists seven (ranks 2, 4, 7, 8, 10, 15 and 25). The record does not show which figure is right.
- solutions r6 stack token 'qubo': the key point says a QUBO solver was used early on, before Optuna. The record does not say whether any of its results were submitted.
- solutions r9 stack token 'pysearch': nothing in the rank 9 entry or in i5 says that rank 9 used pysearch, and no check removed it.

## imaterialist-fashion-2019-FGVC6

- leaderboard_note: 'Eight of the ten gold teams carry the ods.ai tag in their team name.' The record names only the gold teams at ranks 1 to 3, so the count cannot be checked without the leaderboard page. Left as it is.

## intel-mobileodt-cervical-cancer-screening

- solutions r1 summary and last key point: the hand-drawn bounding boxes and the four-model final solution rest only on a search summary of the Kaggle interview (HTTP 403). Both are labelled as such, so they were left. The stack token 'ensemble' has the same basis and no check addressed it.
- solutions r3 score and leaderboard_note: 0.80829 comes from a search summary, and the verifier found it on no page read. The leaderboard_note and the r3 source note say so, but the r3 score field carries no label.
- solutions r15 last key point: says the README does not state whether the additional images were cleaned, which may suggest that they were used. The verifier's correction says the README does not describe its use of the folder at all. The wording is true as it stands and was left.
- survey.limitations: calls thread 35111 'a 25th or 26th place solution', while its source note says that the index and the rank 153 README both list it as 26th. The thread was not read, so the record does not settle the rank.

## konwinski-prize

- solutions r15 stack token 'llm-self-verification': the improved verifying prompt was left out of the final submission, and the record does not say whether the original Yes/No verifier of the public notebook stayed in it. Token kept.

## landmark-retrieval-2019

- solutions r1 summary: 'Retrieval is plain Euclidean search on the concatenated 3072-d descriptor, followed by a re-ranking' leaves out DBA and QE, but the re-ranking gain in the key points and in i2 starts from the row with DBA and QE (31.41 / 32.81). The record does not say outright whether the final submission kept DBA and QE, so the sentence was left as it is.

## landmark-retrieval-2020

- insights i7 field_did (insights may not be edited in this pass): says every team that reports both scores lost 'a similar 0.035 to 0.044' from public to private, but rank 1's scores in the record differ by 0.0465. leaderboard_note now says 0.035 to 0.047, so the two disagree until i7 is corrected and checked again
- solution r3 what_didnt_work: one line says Inception-v4 scored below ResNet152, the next says training of Inception v4 was not completed in time. The record does not show whether an Inception v4 score exists or on which training set

## landmark-retrieval-2021

- summary: says the notebooks ran 'on one GPU'; the note on the overview page lists only the 12-hour limit and no internet, so the record does not show where the one-GPU limit comes from
- baseline: says the public EfficientNet-B7 kernel was 'derived from Hidehisa Arai's baseline kernel'; no insight, check or source note repeats this, and survey.limitations says the kernel's method beyond the backbone is not described

## lux-ai-season-2

- leaderboard_note: 'There is no public/private split' is stated as fact, but survey.limitations says the final-evaluation procedure was not read from the host. The record does not show what the correct statement is.
- solutions r9 stack: the token 'reservation-table' may overstate rank 9, which stores its own units' positions up to 30 turns ahead as path costs and does not describe a hard reservation. The i1 title groups it under reserving future cells and no check removed it, so the token stays.

## optiver-realized-volatility-prediction

- insights i1 title (not editable in this pass): it credits the whole move from 0.22492 (#1358) to 0.19734 (#1) to the nearest time_ids, but the impact of i1 gives 0.19948 (#5) for time_id neighbors alone and 0.19734 only with stock_id neighbors added

## pku-autonomous-driving

- baseline and what_separated_top: that rank 1 names the hocop1 kernel as base or reference, and so shares its lineage, is stated only in these fields; neither the r1 solution entry nor any check note confirms it
- solutions r7 stack token 'multi-scale-test': the entry says a 3-scale ensemble was probably no better than 5 folds, and the record does not say whether multi-scale testing was in the submission
- solutions r9 stack token 'feature-map-averaging': the entry says 'it seems to not work' follows the line on integrating k-fold models at feature-map level, and the record does not make clear what the remark refers to or whether the method was submitted

## recruit-restaurant-visitor-forecasting

- solutions r1 summary: says 'An ensemble of the members' gradient boosting models', while survey.limitations says the weights and members of the rank 1 ensemble are not described anywhere read. No check covers it.
- solutions r7 stack: lightgbm, xgboost, rolling-average-features and reservation-std-features are described for the time-validated pipeline that did not fare well. The record does not say which model type or features the submitted public-leaderboard model used, so the tokens were kept.
- solutions r8 summary: states 'One LightGBM for all restaurants on rolling ... statistics' as fact, but the one global model and the rolling statistics come only from a search summary of a notebook that was not fetched. The verifier did not read the rank 8 write-up either.
- solutions r22 stack: holiday-weekday-relabeling is kept, although i1 says the post does not state whether the rank 22 submission used the relabeling.
- solutions r22 key point 4: gives rank 23's gain of about 0.008 as 'on his best CV score for the same period of 2016', while i1 and the r23 key point tie about 0.008 on local CV to weekend and holiday flags in the WaveNet. The record does not show whether these are the same measurement.

## sp-society-camera-model-identification

- solutions r10 stack token 'inceptionresnetv2': the r10 key point lists the nine models of the final stacker without InceptionResNetV2, and the record does not say whether the team trained it and left it out
- solutions r17 stack token 'distillation': no key point, insight or check of the record mentions distillation at rank 17, so the record does not show whether the team used it in its final solution

## ubiquant-market-prediction

- solutions r20 stack token 'custom-objective': the key point says the objective mse_minus_cov_objective is defined but not called in the public inference notebook, and the training code is not public, so the record does not show whether the submitted models used it

# 第10波の照合者が、直さずに報告した点

第10波の照合者（Opus）は、直さなかった点を作業の報告に書いた（23 コンペ、91 件）。照合者がページを読んだうえでの指摘と、「このページは読んでいない」という断りである。照合者は指摘の先の記述を直していないが、そのあとの突き合わせが直したものが混じっている。どれが直ったかは数えていない。拾う前に、レコードの今の記述を見る。別の読み手は確かめていない。報告の該当する部分をそのまま載せている。

第10波の insight 158 件のうち 150 件に判定が付いた（`supported` 59 件、`partial` 91 件。`unverifiable` と `unsupported` は 0 件）。残る 8 件は `leash-BELKA` の i1 から i8 で、未照合である。照合者が 1 回目の取得（11 位の解説。プロキシ経由で本文が返った）を終えたところで、モデルの安全フィルタが応答を止めた（12-29 の 19:53 UTC）。判定は 1 つも記録されず、照合のファイルは無い。レコードは直されていない。仕上げの照合も突き合わせも、このコンペには走っていない。保守者はやり直していないし、別のモデルや手作業で同じ照合をすることもしていない。`queue/blocked.jsonl` に理由を書いた。このレコードを照合者や仕上げに渡すかどうかは、運用者が決める。定石はこの 8 件を引用できない。照合者が読むつもりだったページは、1、5、8、11、13、14、27 位の解説、discussion/523779、主催者の Substack の記事、公開の出発点のノートブック、リーダーボードである（照合者の報告による）。

指示書から外れた点が 1 つある。`sp-society-camera-model-identification` の照合者は取得を 17 回使った（`VERIFY_BRIEF.md` の上限は 16 回）。報告にも 17 回と書いている。

調査者 24 体のうち 19 体が `PASS`、5 体が `ISSUES` と報告した。5 体とも 3 通りのリンク探しを試していて、レコードは `validate` を通る。`ISSUES` の理由は 5 件とも、下位との対比に使う解説を 2 件読むという指示書の基準に届かなかったことである。

- `landmark-retrieval-2020`: 金メダル圏より下の解説は 1 件（33 位）しか読めなかった。91 位は GitHub のノートブックで、読めなかった。i6 は `inferred` で確信度が低い。
- `ubiquant-market-prediction`: 対比の解説は 1 件（17 位）。20 位は推論のノートブックだけで、順位は本人の申告である。i5 は `inferred`、i5 と i6 は確信度が低い。
- `cafa-5-protein-function-prediction`: 下位の解説は 1 件（最終 331 位）。13 位はまだ金メダルである。i5 は確信度が低い。
- `covid19-global-forecasting-week-5`: 9 位より下の解説を読めなかった。3 位の解説は削除されていた。2 位の第5週のモデルは分からない。
- `g-research-crypto-forecasting`: 金メダル圏より下で読めた解説は 1 件（14 位の短い投稿）。1 位の解説は無く、1 位についての出典は主催者のまとめだけである。

`PASS` と報告した調査者のうち 2 体も、同じ基準に届いていない（記録の点検をした Codex が、調査の手順の問題の一覧から見つけた）。`fide-google-efficiency-chess-ai-challenge` は金メダル圏より下の解説が 1 件（49 位）だけ、`konwinski-prize` も 1 件（15 位）だけである。どちらも、自分の報告の「手順の問題」にそう書いたうえで `PASS` としている。指示書は、3 通りのリンク探しを 1 つでも省いたら `ISSUES` と決めているが、対比の解説が 2 件に届かないときにどちらを報告するかは決めていない。第7波から第9波の `PASS` の報告に同じものがあるかは、語で拾っただけで（`vesuvius-challenge-ink-detection` が当たり、これは `ISSUES` と報告している）、1 件ずつは読んでいない。

## ai-mathematical-olympiad-prize

- solutions r3 key_points: says the gain over the public notebook came from throughput and from the vote rule, and contrasts it with repeated single generations in the public notebook. The rank 3 write-up only calls its solution an adaptation of that notebook and lists no differences from it.
- solutions r4 stack: carries the token 'zero-shot'. The rank 4 write-up names deepseek-math-7b-rl and does not say whether the model was fine-tuned.

## airbus-ship-detection

- solutions r14 summary and key_points: say the 50k images were split into 5 stratified folds; the page says 'striped into 5 folds'
- solutions r14 key_points: says 'Single-fold local score 0.849'; the page says 'single folds of 0.849 were achieved' and does not say in that sentence that the score is local
- solutions r9 what_didnt_work: says merging ships between models was dropped as too complicated; the page lists it under 'Other things tried' as 'slightly improved but too complicated' and does not say it was dropped
- solutions r10 stack: has no U-Net token; the page describes the pipeline as 'Unet101 with 384*384 + MaskRCNN'
- i2 field_did: says the classifier gate was a public kernel design; not checked, the public kernels were not read
- i3 field_did: says the speed prize winner dropped borders and watershed for run time; not checked, that write-up was not read
- i7 field_did: says the write-ups of ranks 4, 9 and 11 do not mention pseudo labels; not checked, the calls to those pages did not ask

## arc-prize-2024

- solutions r34 key_points: says token limits and a temperature were tuned over several iterations. The fetched page describes only the temperature as tuned.
- solutions r5 key_points: says post-processing filters remove typical errors. The post notes these errors and then writes 'you can implement as many postprocessing filters as you can', without saying which filters the team built.
- insights i4 why_it_mattered: says the team that could afford the largest model inside the limit gained at each stage. Table 7 of the rank 1 paper shows that the same team's first two leaderboard entries (7.0 and 20.0) used a larger 12B Mistral-Nemo, before the switch to 3B and then 8B. The sentence is the record's inference, not a direct contradiction.
- insights i7 why_it_mattered: says three submissions a day are too few to tune every part. The rank 2 blog says that three submissions a day gave it far more compute than its own hardware. The sentence is the record's judgement.

## cafa-5-protein-function-prediction

- solutions r1 key_points: says 'The authors say that one textual or structural component added to NetGO 3.0 reaches about 90% of the final performance'; the page gives this as a belief ('we believe that ... can achieve 90% of the final performance') and the text has no measurement for it.
- leaderboard_note: says the prize evaluation of December 2023 used 499 proteins with 10,304 annotations; the reading of the organizers' paper confirms both numbers but calls it the 'preliminary evaluation'. I did not check whether that is the prize evaluation or its date.
- sources, note on https://www.kaggle.com/code/adaluodao/merge-datasets: says a commenter reports that the link no longer works; the page itself now returns 404 through the proxy.

## covid19-global-forecasting-week-5

- i2 field_did: says rank 9 describes no correction per location and does not mention making a parent total agree with its parts. Not checked: the calls on rank 9's page did not ask about this. The pages of ranks 4 and 5 were asked and mention neither.
- solutions r2 summary (and i2, i4, i6, which now attribute it): says the index lists the KazAnova and PDD write-ups for rank 2. Not checked: the index was not read again. Neither write-up names the team DiDoKaKaKaPs or a week 5 rank.
- i7 title and why_it_mattered: say the unvalidated second half carried the loss. The author only expected drift in the last 15 days. The statement is computed from 0.2301 after about 15 days and the final 0.29320.
- baseline: says a public RandomForestRegressor notebook scored 0.62053 private. Not checked: the record has it from a search summary only, and the notebook was not opened.

## data-science-bowl-2018

- solutions r7 sources and survey.limitations: say the rank 7 Kaggle write-up was not fetched (access search_summary). This check fetched it: the title reads '10th place Code+Datasets (LB: 0.591) Mask R-CNN single model' and a note says 'currently 7th place while leaderboard is being updated'.
- i1 field_did and baseline: say the public U-Net kernels predicted one binary mask, which fuses touching nuclei, and scored under 0.3 on stage 1. Not checked; the record marks both as search summaries.
- i6 why_it_mattered: says stained tissue was rare in the training set. The part of the hosts' paper that was read gives no count for stained tissue; it only blames poor results on big fluorescent and grayscale tissue on the limited number of training examples.

## detecting-insults-in-social-commentary

- i3 transfer: says to tune one linear model 'on the full feature space'. The rank 6 recap shows that he used a chi-squared selection of 16 to 18 percent of the features.
- solutions r4 stack: the token 'elastic-net' stays. insults.py lists competition runs with both elastic-net and L2 penalties, and the pages read do not say which run was submitted.
- i6 field_did and solutions r8 summary and key_points: the weights 0.33 and 0.17, the number of models and the 0.91423 score of rank 8 come from a search summary of a blog that returned 404. Not checked.
- solutions r6 what_didnt_work: LibSVM with Platt scaling, PCA and k-means features, RFE and L1-based selection were not checked.

## dfl-bundesliga-data-shootout

- baseline: says ranks 41 to 44 share identical private scores; the Kaggle leaderboard gives rank 41 0.508506 and ranks 42 to 44 0.508505.
- summary: the timestamp tolerances (0.15 to 0.35 s and 0.30 to 0.70 s) were not checked, because the overview page was not read again. The 0.15 to 0.35 s range also appears in i1 why_it_mattered.

## fide-google-efficiency-chess-ai-challenge

- solutions r4 summary: says the MLP was trained on positions from about 70,000 'local games'; the rank 4 page says the games were run with kaggle-environments and, as the fetch tool reported it, entirely within Kaggle Notebooks.
- survey.limitations: says only a search summary reads the clock as 10 seconds per move; the rank 2 page also gives its local test setting as '10s per move'. Rank 1 and rank 9 describe a 10-second sudden-death or 10-second time control.
- sources note on thread 548061: says rank 3 used this wrapper for its early Ethereal entry; I did not check this.
- solutions r9 source note.com/ymg_aq and what_separated_top 'the top three were chess-engine developers': rests partly on that blog post, which I did not read; not checked.

## g-research-crypto-forecasting

- what_separated_top: says the write-ups among ranks 2 to 13 keep LightGBM near its defaults and put the work into features; the rank 7 page says 'My approach is 99% on modeling and the only feature I added is the time of day' and describes a deep learning model.
- solutions r7 summary (and i4 why_it_mattered, 'raw windows'): says the input is windows of 90 raw data points; the page says '90 data points for each feature' and, by the reader's answer, does not call the data raw.
- solutions r14 medal: says silver; the write-up page shows rank 14 but no medal, and the leaderboard row of rank 14 is missing. The record's limitations already say that the medal is derived from the rule.
- i1 why_it_mattered: says the average CV score decides where limited time and compute go; the rank 2 page gives lower variance as the advantage of many folds and says 'my labor and computational resources are finite', but the link between the two was not confirmed word for word.

## google-code-golf-2025

- solutions r9 summary: says the members had 'very little code-golf experience'. The page says 'none of us had prior experience with code golf'.
- solutions r9 key point: says LLMs were used for learning and the code was written manually. The page says 'Most of our code was written and refined manually' and, as extracted, does not limit LLMs to learning.
- i7 impact and why_it_mattered: say an incorrect program scores 0.001. Not checked: the overview page was not read within the 16 calls. The i7 verdict is partial and its note names this number.
- i7 field_did: says the organizers deployed security constraints on August 19. Not checked, same overview page.
- i6 field_did: says the per-task best sizes were public in a shared spreadsheet. Not checked: that thread (discussion/596679) was not opened. The rank 6 page mentions 'the spreadsheet' without describing it.

## imaterialist-fashion-2019-FGVC6

- what_separated_top: says the top three dropped every prediction for the attribute categories and cut masks with thresholds tuned on a holdout. The rank 2 page mentions neither attributes nor thresholds, and rank 3 gives no score threshold, so this is shown for ranks 1 and 3 only in part.
- what_separated_top: says silver teams left the thresholds near their defaults. Rank 16 says it deleted low-confidence and small masks 'with fine-tuned threshold' and left only the NMS threshold untuned. Rank 18 looked for the optimal threshold for discarding Mask R-CNN predictions.
- n_teams: says 242 (from the index). The public leaderboard page folds the rows after rank 49 as '50 - 241', which points to 241 teams.
- survey.limitations: says discussion 94811 'made the class-dropping trick public two days before the end'. The rank 1 write-up says only that its author read the discussion two days before the end. The same wording was corrected in i1.
- sources[] note of discussion 91536: says commenters at 169th and 173rd describe Mask-RCNN baselines (Matterport Keras). Only the 169th-placed commenter names Matterport.
- solutions r2 sources note: gives the thread title 'My solution (2nd public | 2nd Private)'. Neither address form of the page returned that title. The two leaderboards confirm second place on both boards.

## intel-mobileodt-cervical-cancer-screening

- solutions r3 score, r3 sources note and leaderboard_note: give team GRXJ and score 0.80829 for rank 3, two of them labelled as coming from a search summary. The leaderboard extract has no rank 3 row under either address and the member's comment gives no score or team name. Not confirmed.
- solutions r1 summary, key_points, sources note and stack token bounding-box-annotation: hand-drawn bounding boxes for every photo and four final models, labelled in the text as a search summary of the Kaggle blog interview. The direct fetch returned HTTP 403 again and the rank 1 write-up mentions no boxes. Not checked.
- solutions r94 key_points: says the author's rough notes give 0.89xx and 0.83xx 'without the stage'. The page labels these scores 'PL', without explaining the abbreviation.

## konwinski-prize

- survey.limitations: says the authors at ranks 1, 3 and 8 name luck. The rank 8 write-up has 'lucky' only in its address (the team name also has it), and rank 1's remark was written before the private results.
- solutions r1 summary: says an issue is skipped when no patch fixes a reproduced test or when existing tests get worse. The page states a skip only when no test reproduces the issue; for the other two cases it gives only the condition for submitting ('similar or better than the reference').
- baseline: says the starter notebook's V113 had 3 correct and 0 wrong according to the rank 15 write-up. Not checked.

## landmark-retrieval-2019

- solutions r2 key_points: calls ResNet200 arcmargin (0.2670 / 0.3042) the best single model; the paper's table shows that this holds on private only, InceptionV4 is higher on public (0.2685).
- i7 transfer: advises building the neighbour graph from geometrically verified local matches; the rank 3 page does not say that verified matches are the graph edges, only that global and local models form the graph.
- i1 and i3 why_it_mattered: say that stage 2 replaced the test and index sets one week before the deadline and that its images came from the same web collection as the new train set; not checked, the overview page was not read.
- leaderboard_note: ranks 3, 11 and 15 match the leaderboard; the scores of ranks 10, 28, 29 and 49 and the 144-team count were not checked.

## landmark-retrieval-2020

- what_separated_top: says the top three raised the input size step by step to 512-736. Rank 3's paper says it trained at 448x448 throughout and only tested at 512.
- what_separated_top: says by the account of a silver team much of the field 'resubmitted or lightly fine-tuned' the host baseline. The part of the rank 33 page I saw says 'the majority of teams just resubmitted a public model'; I did not check whether it also mentions light fine-tuning.
- solutions r5 key_points[0]: labels the 10-epoch row (0.28434 private) 'cross entropy'. The page's table labels that row only 'gem' and the text says focal loss and label smoothing were better than cross entropy.
- solutions r4 key_points[2]: gives the order ImageNet pretraining, softmax pretraining, then the ArcFace stage. The page says only 'ImageNet pretrained and Softmax pretrained helps convergence' and describes no sequence.
- solutions r33 score and rank: 0.25368 private and rank 33 come from a search summary. Neither leaderboard address shows rank 33 or the team qiubit, and the write-up gives no rank; I could not confirm them.
- solutions r1 summary: calls the entry solo. The write-up is in the first person and the paper has one author, but neither page says so outright.

## landmark-retrieval-2021

- solutions r1 summary: says all eight models are trained in steps from 224 px on GLDv2 clean to 448 to 896 px on the 3.2M images. Table 1 of the paper gives 384 px (stride 1) for EfficientNet-B6-Swin-Base-384, and 512 px on full GLDv2 for the pure EfficientNet-B6.
- solutions r5 key_points: says the larger models were trained in the last days with Google TPU Research Program compute. The training write-up names only an 8-core TPU v3 on GCP and does not mention the program. The post-processing post was not asked about this, so it is not checked there.
- insight i5 field_did and solutions u1 team: rank of about 77 for the repository author. The README says only 'both in top-100'. The rank comes from a search summary and was not checked.

## lux-ai-season-2

- solutions r15 key_points: says conflict-based joint planning could not find collision-free plans in time 'once there were 100+ units'. The page says no collision-free joint plans were found in time as unit counts rose and gives no threshold; '100+ units' appears there only as the general scale of the bot.
- solutions r9 key_points: says the board is trimmed 'so more rule trials fit in the time'. The page gives lower calculation cost and avoiding large detours as the reasons. Whether it also mentions more rule trials was not checked.
- what_separated_top: says ranks 1, 2, 3, 6 and 9 all planned every unit many turns ahead and ran a real economy of ore, robots and power. The record's own r2 entry says no full forward simulation, and its r9 entry says the economy is not described. Not checked against the pages.
- solutions r4 stack: the token 'distilled-tiny-net' names distillation. The page calls it transfer learning with a (Q)Dagger-inspired approach.
- insights i5 tags: 'distillation' stays as a search tag, while the page speaks of transfer learning.
- leaderboard_note and solutions r1 and r2 score: 2407.2 and 2384.2 come from a search summary. The leaderboard page read again still lacks ranks 1, 2, 4, 7, 8 and 10, so these scores were not checked.

## optiver-realized-volatility-prediction

- solutions r1 key_points[0]: says the real-price neighbors use Manhattan distance on min-max scaled prices. The write-up's code does use p=1, but the ablation post (302626) lists Canberra and Mahalanobis for time_id neighbors by real price, and Manhattan only for stock_id neighbors and for time_id neighbors by volatility.
- solutions r7 stack: has the token 'tick-size-price-recovery'. The page says only that the approach 'does require price denormalisation' and is similar to nyanpn's post; it does not mention the tick size.
- solutions r25 key_points: says LightGBM is used for feature selection only. The page confirms that its predictions were left out of the ensemble, but the author also says he was using LightGBM and saw some improvement while developing the clustering features.
- solutions u1 key_points: calls the scores of the GNN variants public scores. The body of the post does not label them; only the final blend 0.18345 matches the LB score in the title.

## pku-autonomous-driving

- solutions[r5].key_points: says 'best single Q-Net 0.116 private (0.124 public)'; the page (discussion/127145) says 'Our best model attains 0.124 on public LB and 0.116 on private LB' and that Q-Net predictions were averaged over 10 folds, so 'single' is not stated.
- solutions[r32].key_points: says 'Model selection on validation mAP computed after every epoch, not on validation loss'; as read, the README states that validation mAP is computed at the end of every epoch and drives the learning-rate decay. Whether it also states model selection was not checked.
- solutions[r37].summary and key_points: give the depth target as 'log z'; the reading of the write-up returned the targets as '(u-diff, v-diff, z)'. Whether the page says log z was not checked.

## recruit-restaurant-visitor-forecasting

- n_teams: the record says 2,148 (overview page); the rank 20 write-up says '20th/2158', which matches the 2,158 of the index row. The overview page was not read again.
- i3 field_did, what_separated_top and solution r8: say that rank 8 found plain K-fold CV better than time-based folds. The rank 8 write-up was not read, so this was not checked.
- solution r7 key point on competitor counts 'and a golden_week flag': the write-up says that the flag was also set to 1 during Christmas week, which the record does not mention.

## sp-society-camera-model-identification

- baseline and the first key point of r15: they say the rank 15 author writes that most participants used Andres Torrubia's starter code. The fetch of the rank 15 blog found only that the code 'was really helpful for participants' and no statement that most used it.
- r17 key point 1: it says the validation set was built from the least confident training predictions. The README says 'from least confident predictions on a new dataset'.
- survey.limitations: it says rank 1's counts of 20,000 training and 50,000 hold-out photos were not checked against the page. This check read both on the page through the fetch tool ('used only 20,000 photos for training', 'The rest 50,000 was used for blending').
- r10 key point 6: it says every model improved after the retraining on shared pseudo labels. I did not check that half of the sentence; only 'retrained our best models with the same pseudolabels' was read.
- i2 field_did and r2 what_didnt_work: they say rank 2 tried features from the difference to a demosaiced image without success. I did not check this against the rank 2 write-up.
- r4 team and wording ('he', single author): the write-up page also lists Hanzhou Wu as an author, while the leaderboard row reads Guanshuo Xu.

## ubiquant-market-prediction

- Left unchanged: insights i3 field_did, the statement that the rank 20 code standardizes and ranks features within the time_id: not checked, the notebook was not read again.
- Left unchanged: solutions r8 key point on the CV gain by scaling factor (+0.0035 at 1.4, +0.001 at 1.1, +0.003 at 1.5): not checked, the page has such a list but the fetch did not return its values.

# 第10波の保守者の抜き取りで見つけた点

保守者が `pku-autonomous-driving` の 32 位の解法の欄を、出典の GitHub の README と 17 項目で見比べた（2026-12-30、UTC では 12-29 の 21:20 ごろ）。15 項目は合った。下の 1 件は、レコードがページより多くを言っている。直していない。README の文は取得の道具の小さいモデルが抜き出したもので、保守者が全文を読んだのではない。

## pku-autonomous-driving

- solutions r32 summary: 回転のヘッドを 'the rotation head of the hocop1 kernel' と書く。README は 'The implementation of Rotation head came from a great public kernel in this competition.' と書くだけで、hocop1 の名前は参考文献のリンクのアドレスにしか出てこない。参考文献に並ぶカーネルのうちどれのことかを、README は言っていない。
- solutions r32 key_points: 'Model selection on validation mAP computed after every epoch, not on validation loss' と書く。README は mAP を 'the monitering metric of training' にして検証の損失は見なかったと書いていて、モデルの選定とは言っていない。言い方の違いである。

# 記録の点検（Codex、2026-12-30 の途中の回）がレコードについて挙げた点

実行の途中で、別の系統のモデル（Codex）に判断の記録を読ませた（UTC では 12-29 の 21:27 から 21:32、コミット `3c43bd4`）。挙げられた点のうち、レコードの中身についての 2 件を下に載せる。どちらも保守者は直していない。

## noaa-fisheries-steller-sea-lion-population-count

- i4 の判定は `supported` だが、照合者の注は「insight 自身が言うとおり、また聞きの報告として支持した」と書いている。1 位の後処理（幼獣を 50% 足す、など）を、5 位、2 位、4 位のチームの記述と数値で確かめたもので、1 位自身のページでは確かめられていない（1 位のノートブックは本文が読めなかった）。照合の指示書は、主張ごとにそのチームのページを選ぶよう求めている。判定を変えるかどうかは、照合者の読み直しで決める。

## pokemon-tcg-ai-battle-challenge-strategy

- i3 の `winners_did` は「1〜8 位はすべて小さい Transformer の方策を学習した」と書く。照合者は、2 位の解説が「four-layer attention network」と書くだけで Transformer という語を使っていないと報告し、直さずに残した（上の第9波の節にある）。定石 `pick-planning-imitation-or-rl-by-game-dynamics` はこの文をそのまま引いていた。定石の側は、第10波の分の更新のあとで「小さい方策ネットワーク」に狭める。insight の側は、照合者の読み直しが要る。

# 第11波で残った記述

2026-12-30（UTC では 12-29 の 21:16 から 22:36）に、第11波の 16 コンペを調査して照合した（実行 `wf_5211d495-169`）。照合のあとで別のエージェント（Opus）が、要約と訂正後の insight を突き合わせた。下は、そのとき直せずに残された記述（14 コンペ、32 件）。`landmark-recognition-2019` と `avito-duplicate-ads-detection` には残された記述が無い。
上の一覧と同じく、報告をそのまま載せている。Web の取得はしていないので、どれも未確認。
32 件のうち 11 件は、解法の `stack` の語についての報告である（第10波は 51 件のうち 23 件）。内訳は、提出したかどうかがレコードから分からない語が 5 件、レコードのほかの場所に支えが無い語が 2 件、出典が弱いか語の言い方が合わないかもしれないものが 4 件である。この分類は保守者が報告の文から付けた。チームが提出しなかったとレコードが書いている語は無かった。保守者は 1 件も外していない。

## 3d-object-detection-for-autonomous-vehicles

- r22 stack token 'rotated-box-detector': the r22 summary says the boxes are only 'presumably' predicted as rotated boxes, inferred from two cited papers, and the sources read do not describe the model. No check covers it, so the record does not show whether the token is right.

## bosch-production-line-performance

- solutions r44 stack token 'seed-averaging': the verifier replaced '10 seeds' with averaging of repeated XGBoost runs without a count. The record does not say whether those runs differed by seed, so the token was kept.
- solutions r8 summary '12 first-level predictions': the verifier notes that the model and feature-set pairs the page lists add up to 9, but kept 12 in i5. The record does not settle which is right, so 12 stands here and in what_separated_top.

## carvana-image-masking-challenge

- solutions u1 summary: 'which shows how much of the baseline's score came from resolution alone'. The record does not show whether only the input size changed between those runs, and u1 is a modification of the starter and not the starter itself. No check covers it and step 4 does not cover solution entries.

## data-science-bowl-2017

- r2 stack token 'unet': the record names U-Nets only among what did not work (2D/3D nodule U-Nets, emphysema detection), but it does not say which architecture the strange-tissue detector used, whose output is one of the seven final features. The token was kept.
- r9 stack token 'log-mean-exp': the record calls it one of the team's two most successful aggregations and says that the submitted one is not stated. The token was kept.
- survey.limitations: 'confirmed by three team documents that say of 1972 teams'. The record shows this figure for only two team documents (the papers of ranks 16 and 41), and the third is not named.

## draper-satellite-image-chronology

- solutions r31 stack: the token 'image-registration' rests only on a search summary of an interview that was not read. The verifier's notes neither confirm nor remove it, so it stays.
- solutions r1 key_points, step 2: says overlaps were the most reliable cue. The quote in i4 says 'Overlaps and shadows were most important features in this step'. The record does not show whether the post also ranks overlaps above shadows, so the statement stays.

## google-ai-open-images-object-detection-track

- solutions r3 key_points: 'moved the rest of the 100k validation images into training', while the r15 key point calls 41K images the full validation set. The record does not show whether these are two different splits or an error in one of them.
- solutions r26 stack: the token 'tensorflow'. The record names TensorFlow at rank 26 only for the Faster R-CNN that the author tried and dropped, and does not say whether the submitted keras-yolo3 model ran on it.

## herbarium-2020-fgvc7

- insights i1 impact and i2 field_did/impact (not editable in this pass): they call rank 5's 0.74 and its 0.55 at epoch 5 public, while the verifier's notes say the page does not label either figure as public
- insight i2 title (not editable in this pass): 'The top three trained 100 to 180 epochs' covers rank 2, whose page gives the schedule for its best single model only, as the insight's own winners_did says
- solutions r2 summary: 'Two post-processing steps moved low-confidence samples' describes P1 only. The key point and i1 say P2 fills a missing class with the sample that predicts it most strongly. No check corrected this and step 4 does not cover solution summaries, so it was left as it is

## imet-2019-fgvc6

- baseline: 'rank 1 reused its binarization code' (lopuhin's public kernel). No insight, solution entry or verifier note supports or contradicts it.
- solutions u1 summary: public 0.657 is called 'level with the public scores of the gold zone'. The record gives a public score for one gold team only (rank 10, 0.658) and an LB score for rank 9 (0.664), so the wider comparison is not shown.
- solutions r22 score: '0.650 public', while its key points and the write-up title say LB 0.650. The score field is outside the fields this pass covers, so it was not changed.

## mercedes-benz-greener-manufacturing

- r20 stack: the token 'xgboost' has no support in the entry, whose summary says the README does not name the six first-layer models. No check or insight settles whether it belongs there, so it was kept.
- i2 field_did calls rank 13 a fork of the public kernel, while the r13 entry only shows the same kind of components and a stack and says the scripts were not read. Insights may not be edited in this pass; what_separated_top now says only that rank 13 used decomposition components.

## microsoft-malware-prediction

- solutions r6 stack: 'deepfm' and 'libfm-in-keras' stay. what_didnt_work says that libFM, FFM and SVC models added nothing to the blend, but a source note calls LibFM_in_Keras the base of the Keras model that was used. No entry of the record describes a DeepFM for this team, and no check removed one.
- solutions r6 key point on feature drift: after the verifier's edit, 'Giba dropped the raw version columns (...), and count and rank features normalized by fold size' can be read as if the count and rank features were dropped too. The record does not state clearly which is meant.
- solutions r14 key point: the author describes the 0.7/0.3 early/late mix as 'an easy way to climb the LB', while the verifier's i5 correction says that rank 14's write-up does not say it chose features or blends on public feedback. The two may be compatible, but the record does not settle it.
- solutions r20 stack: 'two-stage-stacking' and 'timestamp-median-offset-features' describe the author's own model, which was submitted but was not among the final two. The record does not say whether the selected public-kernel blends contained that model, so the tokens stay.

## santas-stolen-sleigh

- summary: 'about 1.4 million kg of gifts and therefore at least 1,400 trips' appears nowhere else in the record and no check covers it. It is consistent with the 1,457 to 1,478 trips reported by ranks 1 and 2, so it was left unchanged.

## sberbank-russian-housing-market

- baseline: 'Late in the competition public kernels multiplied ...'. The record dates only rank 21's magic-number submission to the last week, not the public kernels, so the timing has no support elsewhere in the record.
- solutions r21 key_points: 'Tax-dodge prices ... were kept' sits next to a key point that says one CV regime dropped 'dodgy target values'. Insight i2 also says that rank 21 kept the rows and names only down-sampling. The record does not show which wording is right.

## the-nature-conservancy-fisheries-monitoring

- solutions r30 summary ('crop classifiers') and stack token 'crop-classification': the verifier removed the claim that ranks 30 and 150 both cropped, but the notes do not say whether rank 30 did
- solutions r7 stack token 'faster-rcnn': the comment says only 'resnet101 based RCNNs'; the verifier edited this stack and kept the token, and the record does not show which R-CNN variant was used
- leaderboard_note: that the stage 1 leader uploaded a different model for stage 2, and that a staff thread reports the removal of multiple-account holders, appear in no insight, solution entry or source note, so the record cannot confirm them
- baseline: ZFTurbo's Keras script as the public starter rests on a search summary that is not listed in sources

## vsb-power-line-fault-detection

- solutions r9 `score` still reads '0.68837 private, 0.72213 public (from the author's replies)'. The i3 note says 0.68837 stands in a commenter's question that the author answers, and only 0.72213 comes from the author. Step 2 does not list the `score` field, so it was not edited.
- solutions r5 summary says the Lasso on past submissions 'guided the ensemble'. The key points and i5 only say that it mapped submissions to public scores and lowered the weights of test examples. The record does not show whether it also guided the choice of ensemble members.

# 第11波の照合者が、直さずに報告した点

第11波の照合者（Opus）は、直さなかった点を作業の報告に書いた（16 コンペ、87 件）。照合者がページを読んだうえでの指摘と、「このページは読んでいない」という断りである。照合者は指摘の先の記述を直していないが、そのあとの突き合わせが直したものが混じっている。どれが直ったかは数えていない。拾う前に、レコードの今の記述を見る。別の読み手は確かめていない。報告の該当する部分をそのまま載せている。

第11波の insight 108 件には、すべて判定が付いた（`supported` 41 件、`partial` 67 件。`unverifiable`、`unsupported`、未照合は 0 件）。取得の上限（16 回）を超えた照合者はいない。仕上げの照合は走っていない。

調査者 16 体のうち 15 体が `PASS`、1 体が `ISSUES` と報告した。16 体とも 3 通りのリンク探しを試していて、レコードは `validate` を通る。

- `avito-duplicate-ads-detection`: 1 位と 3 位の解説は Medium にある。1 位の解説は直接の取得を拒まれた（HTTP 403。プロキシには送っていない）。3 位の解説は、調査者が試していない。1 位は検索の要約 2 件、3 位は検索の要約 1 件とフォーラムのコメント 2 件に基づく。どの insight も 1 位と 3 位を `ranks` に入れていない。`what_separated_top` は、1 位の 0.005 の差の原因は分からないと書いている。

`herbarium-2020-fgvc7` はメダルの無いコンペ（Knowledge）で、10 位より下の解説は 1 件も見つからなかった。調査者は、指示書の「あれば」という条件を理由に `PASS` と報告している。第10波の節に書いた、下位の解説が基準に届かないときに `PASS` と `ISSUES` のどちらを報告するかが決まっていない、という点の 3 件目である。

`santas-stolen-sleigh` の 3 位のチーム名は、メールアドレスの形をしている（リーダーボードに出ているチーム名）。コミットの前の検査がこれを拾ったが、検査は表示するだけで止めないので、コミット `c1cb811` に入った。push はしていない。チーム名は判定のハッシュに入っているので、書き換えると 3 位を `ranks` に持つ insight（6 件）の判定が「古い」になり、`seal` のやり直しが要る。あとのコミットで伏せても、`c1cb811` の履歴には残る。伏せるかどうか、履歴からも外すかどうかは、push の前に利用者が決める。

## 3d-object-detection-for-autonomous-vehicles

- what_separated_top: says rank 40 stayed on a bird's-eye-view image model; the rank 40 blog says only 'baseline model' and does not name it.
- baseline (and the note of the Fkaneko source): gives 0.032 to 0.057 test mAP for the Fkaneko re-implementation; the README's prose says 0.032 and 0.057, but its table also has a 0.030.
- baseline and r19 summary: say the rank 19 code was shared during the competition; the thread links the code but, as read, gives no date relative to the deadline.
- r22 summary and key points: state as fact that the input is an RGB bird's-eye-view image with height encoded as color; in the thread as read, that wording is in a commenter's question, and the author's own words are 'I just counted number of points in each grid for quantization'.
- r26 summary: says a single GTX 1080; the write-up's table lists 'GTX1080' and does not state the number of GPUs.

## avito-duplicate-ads-detection

- i3 transfer: says two members of gold teams felt the ID signal made the model useless to Avito. In the solution-sharing thread anokas (rank 2) says so and AV (rank 4) only doubts that the pattern carries over to production, while Peter Borrmann (rank 2) argues that time features can add value to Avito.
- i4 transfer: says the gain of rank 14's 110 text features was in the fourth decimal. The rank 14 document gives no number for them, only that the total improvement 'is not big enough'; its +0.00029 belongs to the categoryID dummy features.
- solutions r1 summary and key_points: say, from a search summary, that one XGBoost alone was good enough for the top three. Not checked: the Medium interview answers HTTP 403. The same statement was taken out of i4.

## bosch-production-line-performance

- what_separated_top: says the silver teams read (ranks 41, 44, 57) ran XGBoost with the leak features in their global form. The record's own rank 57 entry says its features were not established, and the rank 57 repository was not read in this check.
- i5 field_did and solutions r57: say the rank 57 repository shows 02_xgboost and 03_averaging.r. Not checked, because the calls ran out. Only toshi_k's comment that ensembling is important was confirmed.
- solutions r8 summary and i5 winners_did: say 12 first-level predictions. The page says 12 too, but the model and feature-set pairs that it lists add up to 9.
- solutions r44 key point: says Faron's features gave the larger leaderboard gain although CPMP's own ranked higher in importance. Not checked.

## carvana-image-masking-challenge

- solutions r1 key_points (1024x1024 U-Nets): says one has 'a wide pretrained VGG-11 encoder'. Not checked. The translation was seen to say only that VGG-11 can be pretrained on ImageNet.
- solutions r5 stack: holds the token 'imagenet-pretrained'. The rank 5 page says 'pretrained' and does not name ImageNet.
- solutions r1 summary: says the worst images were repaired by 'hand-chosen models'. The translation says the best-performing model was used on them.
- solutions r3 sources note: says the address /discussion/40199 was not fetched in that form. It was fetched in this check and returned the write-up with its comments.
- what_separated_top: says the gold teams 'kept augmentation mild'. The pages show this for ranks 3 and 5, and the translation gives a mixed picture for rank 1.
- what_separated_top: says 'the lower teams read used heavy augmentation at low resolution or one architecture with small variations'. The rank 15 page gives horizontal flips only and a full-resolution coarse U-Net plus a separate refinement network.
- i2 title and field_did, baseline: say the public Keras starter was trained from scratch. Not checked, it rests on a search summary.
- i4 field_did: says the public Keras starter added HSV augmentation in August 2017. Not checked, it rests on a search summary.
- i6 field_did: says the rank 5 write-up does not mention test images as training data. Not checked, the page was not asked this.
- i1 field_did: gives 0.99675 for rank 49. Not checked on the leaderboard. The write-up says private 99.67.

## data-science-bowl-2017

- survey.limitations: says the test loss in the rank 1 paper's tables is not tied to the leaderboard. The paper says the training schemes were submitted to the evaluation server after the competition and evaluated on the 506-case test set, and Table I lists the top four teams' scores in the same table (grt123 0.3998, de Wit & Hammack 0.4012).
- leaderboard_note: says the leaderboard page states that the private leaderboard uses approximately 99% of the test data. The fetch of that page in this check returned no such sentence, so the statement is not confirmed.
- i1 field_did: says rank 16 trained a feature model on the LIDC nodule attributes. Not checked; the rank 16 page was not fetched in this check.
- i3, i4 and i5 field_did, and baseline: statements about the host tutorial, and in i4 and baseline about public repositories known from search summaries. Not checked; those pages were not fetched in this check.
- solutions r2 sources: the note on Hammack's Medium post says the final answer is a simple average of two independently built systems, from a search summary. The post returned HTTP 403, so the note was not checked; the Kaggle write-up confirms only that the models were averaged.

## draper-satellite-image-chronology

- solutions r8 key_points: says he warns that a set is not guaranteed to have a Sunday as day four; the rank 8 comment in thread 21822 also says 'I think Saturday was the third day in all sets'. Whether the warning is his was not checked.
- solutions r8 key_points: says he listed the sets with construction or puddle clues 'and ordered the others from them'; the comment lists the clue sets but, as read, does not explain how other sets were ordered from them.
- solutions r31 summary and stack: 'general image features' and registration of the sets rest on a search summary of the interview, which returned HTTP 403; the README says only 'feature engineering via ImageJ' and XGBoost with data augmentation. Not checked further.
- solutions r36 key_points: the hint that the cloudy image is always number 3 (also in baseline) was not checked; the comment read says the image with the most rotation is ordered No3 and the two smallest are No1 and No2 in random order.

## google-ai-open-images-object-detection-track

- what_separated_top: says the top three teams, rank 1 included, trained SENet-154 FPN Faster R-CNN detectors with 48 to 512 GPUs and built an answer to each data quirk. The pages read show this for ranks 2 and 3 only, and the record's own limitations say the rank 1 method is not in the record. The rank 1 document was not read in this check.
- baseline: says the silver-zone write-ups (ranks 15 to 26) trained on one to four GPUs. The rank 15 page names no GPU. Ranks 19 (four P100) and 26 (one GTX 1080 Ti) are confirmed; the GPU count of rank 17 was not checked.
- baseline: gives the rank 15 figures of about 0.13 and 0.25 (the 0.25 also in i4 and i8 field_did) as public scores. The page says only 'LB'.
- solutions r8 key_points and what_didnt_work: the single-model public scores (0.298, 0.38, 0.42), the pseudo-label gain, the +1% for per-class selection and the list of failed attempts were not checked.
- summary and metric: the dataset statistics and metric description taken from the host's challenge page were not checked, except the 1.7M images, 12M boxes, 807k Person images and 13 Pressure Cooker images, which the rank 2 paper states.

## herbarium-2020-fgvc7

- solutions r10 summary: says the focal loss runs over 'the species, genus and family levels'; the rank 10 page speaks of superclasses and does not name the levels.
- solutions r10 summary and first key point: say both BBN models trained for 20 epochs; the page says 'I only train my model in 20 epochs' in the BBN part and does not confirm it for each backbone.
- i2 field_did, why_it_mattered and impact: call rank 5's 0.55 at epoch 5 a public score; the page labels only the 0.64+ as public and describes no validation set.
- solutions r2 key point on the ensemble: says +0.8% on public, as the page does; the page's own scores (0.85604 to 0.86310) differ by about 0.7 points.
- i3 why_it_mattered and survey.limitations: say five or fewer training images for 60% of species, from a search summary of a review; not checked.

## imet-2019-fgvc6

- what_separated_top: says rank 22 and rank 74 trained the same SE-ResNeXt101, SENet154 and PNASNet models as the gold teams. The rank 74 README names only SeResNext; the three models are those of rank 22.
- solutions r74 summary and baseline: say SE-ResNeXt101. The README text says 'SeResNext'; the 101 appears only in a notebook filename.
- leaderboard_note: says the public 0.657 solution ended with an error in the private rerun. The post says only 'I made a mistake and lost my place in leaderboard'. The word 'Error' comes from the title in the discussion list, which I did not read.
- solutions r9 summary: says the four teachers were 2x se_resnext101 and 2x se_resnext50. The page says 'I trained 4 models' and gives results for the two architectures; I did not check the 2x split.
- solutions r9 key_points: give 'public 0.652' and 'public 0.641' for the teacher models. I did not check these two numbers; for its other scores the page says 'lb', not public.
- survey.limitations: calls rank 9's student score of 0.662 its 'public score'. The page says 'lb 0.662'.
- i4 title and what_separated_top: say rank 9 distilled into students that fit the kernel limit. The quote read says only that distillation compresses the ensemble into student models; I did not check whether the page names the kernel limit.

## landmark-recognition-2019

- solutions r1 score and leaderboard_note: the record says 0.37606 private, as the rank 1 paper does (abstract and Table 2). The extract of the team's Kaggle post reads 0.37601/0.32101. The leaderboard extract has no rank 1 row, so this was not settled.
- survey.limitations: says the rank 8 extract labels its scores as stage-2 public. The page heading read this time is 'Leaderboard progression (stage 2)', without public or private.
- survey.limitations: says the size of rank 8's training subset (about 80K images of 15K classes) looks inconsistent and is not recorded. Two calls on the page gave the same figure: 'around 80k images of 15k classes'.
- solutions r27 key_points: says test images flagged as indoor numbered 'tens of thousands'. Not checked.

## mercedes-benz-greener-manufacturing

- solutions r252 score and key_points[0], and leaderboard_note: they give 0.55202 (CV about 0.572, public 0.55982) as the score of happycube's chosen submission at rank 252. Thread 36103 ties these numbers to his best unsubmitted model, which would have ranked in the low 300s.
- solutions r329 key_points[0]: says the blend weights were 0.75 and 0.25. The write-up extract gives '0.75-0.35' as the first weights and 0.65-0.35 in the recipe for third place.
- i6 field_did: says the participants had 'dozens to more than a hundred entries'. Not checked; their entry counts were not read.
- i2 field_did: says a fork with the decomposition components finished 13th. Not checked; the rank 13 repository was not read again.
- i4 field_did: says rank 329 describes no separate models per cluster, and that rank 26 kept one model. Not checked; those pages were not asked about clusters.

## microsoft-malware-prediction

- what_separated_top: says ranks 2, 4 and 7 'say themselves that luck was involved'. The pages of ranks 2, 4 and 10 say so. Whether rank 7's page says it was not checked, and i5 names only ranks 2, 4 and 10.
- what_separated_top: says rank 20 'never submitted' the model that scored 0.68308 private. Rank 20's page gives public and private scores for it, so it was submitted but not among the final selection.
- leaderboard_note: says the 1,209 places that rank 1 climbed were not read on a page. The leaderboard page shows 'arrow_drop_up 1209' for rank 1, without explaining the arrow.
- leaderboard_note and solutions r2 (summary, key point 1): give public rank 1084 for rank 2, as its write-up does. The leaderboard shows 'arrow_drop_up 1064' for that team, which would be public rank 1066.
- survey.limitations: says the score of APTX4869 is not recorded. The slide 'All 0 is Winner' in its deck says '元のPrivateは 0.62157' (the original private is 0.62157), probably its own private score.
- insights i5 title and what_separated_top: say ranks 2, 4 and 7 came from 'far down the public leaderboard'. Not checked for ranks 4 and 7: their pages give public scores (0.68406 and 0.68563) but their public ranks were not read.
- insights i5 winners_did: says rank 2 cleaned the categorical strings and fit one LightGBM. Not confirmed: the reading of the page returned no wording for either, and the verdict is partial for that reason.
- insights i5 field_did: public top near 0.71 comes from a search summary. Not checked on a page.
- insights i6 field_did: says every team read scored all test rows with the same model whatever their date. Not checked; the contrast is inferred.

## santas-stolen-sleigh

- solutions r3 and r7, score: both entries have no score field; the leaderboard gives 12390867311.81030 (rank 3) and 12403006459.19070 (rank 7). They are now in leaderboard_note only.
- solutions r9, score: says '12404781212 (from the address of the write-up)'; the leaderboard gives 12404781212.40200.
- insights i7, evidence quote for thread 18303 'The github repo in question is intended to be public.': not confirmed. The two reads returned ge0ffrey's 'this was not a mistake, it was intentional', which has the same meaning; the exact wording was not searched for.
- solutions r2 (early multithreaded build at 12.389 billion in about 30 hours) and r3 (parallel tempering gave nothing): both rest on search summaries of the Kaggle interviews. Not checked.

## sberbank-russian-housing-market

- what_separated_top: says the public kernels centred on 'one probed magic number'; the rank 980 thread describes one coefficient per quarter.
- what_separated_top: says the rank 1 team trusted its CV on clean segments over the public score; the write-up says the CV-favoured version went into an alternative second final submission.
- leaderboard_note: says rank 1's public score was enough only for 3rd place; the write-up also says that later work raised the team to 2nd on public.
- i1 why_it_mattered: says OwnerOccupier sales are direct developer sales and Investment sales the secondary market, by Evgeny's account; not checked.
- solutions r1 score and leaderboard_note: 0.30087 for rank 1 comes from a search summary; the leaderboard page again came back without the rank 1 row, so not checked.

## the-nature-conservancy-fisheries-monitoring

- solutions r12 summary: lists py-faster-rcnn among the detectors tried; the comment, as fetched, writes 'py-rcnn'.
- solutions r7 stack: has the token faster-rcnn; the comment says only 'some resnet101 based RCNNs'.
- solutions r30 summary, what_didnt_work and the i5 title: say the team did not select the boat-held-out model; the comment only implies it ('if we selected a model trained like this, it would have resulted in a top 10 position') and does not say which model was submitted.
- solutions r9 summary and key_points: say all eight detectors are Faster R-CNN (VGG); the comment says 'Mine uses Faster R-CNN with VGG for detection' and 'a cascade of eight detectors', without giving the model of each one.
- i3 why_it_mattered: says stage 2 has another class mix; not checked, no page was asked about it.
- solutions r4 key_points: say the extra ImageNet fish images helped on the second stage; not checked.

## vsb-power-line-fault-detection

- solutions r9 score: says '0.68837 private, 0.72213 public (from the author's replies)' (survey.limitations also credits the rank 9 score to the replies). The page has 0.72213 in the author's reply, but 0.68837 only in a commenter's question; the author's body gives 0.688.
- what_separated_top: says the gold teams at ranks 2, 5 and 9 chose filtering to shrink the train/test gap and chose conservative submissions. The pages read state both for rank 9 only; the rank 2 page gives model stability as the reason for DWT.
- what_separated_top: says 'Lower teams tuned kernel-derived LSTMs against the public leaderboard'. Only the rank 346 blog supports this, and there the use of the public leaderboard to judge each change is implied, not stated.
- baseline: says ranks 2 and 5 and the rank 346 author started from one of the three named notebooks. The rank 2 page names 'Stacked Attention Capsule BiLSTM' as an ensemble member, which is not one of the three; the answer for the rank 346 blog showed only 'Public Kernel'. The rank 5 part was not checked.
- solutions r2 key_points: lists peak_prominences among the functions used for the peak features. The page's code imports it and never uses it.
- leaderboard_note: gives rank 42's move as public 107th to private 42nd. The write-up says 107th to 44th, and the leaderboard row shows rank 42 with a rise of 58 places.

# 記録の点検（Codex、2026-12-30 の最後の回）がレコードと定石について挙げた点

実行の終わりに、別の系統のモデル（Codex）に判断の記録をもう一度読ませた（UTC では 12-29 の 22:43 から 22:48、コミット `258b8dd`）。挙げられた点のうち、レコードと定石の中身についてのものを下に載せる。保守者が確かめたのは 1 件目の数と最後の 1 件で、レコードは直していない。

## 第10波と第11波の `supported` の insight

- 点検は、`supported` の insight 4 件で、本文に名前の出るチーム 6 つの出典の URL が `evidence` に入っていないと挙げた。照合の指示書は、主張ごとにそのチームのページを選ぶよう求めている。保守者がスクリプトで数え直して、同じ 4 件と 6 チームを得た（insight の `ranks` にある順位ごとに、その順位の解法の `sources` の URL が insight の `evidence` に 1 つも無いものを数えた）。`santas-stolen-sleigh/i6`（1、2、7 位）、`ubiquant-market-prediction/i4`（7 位）、`imaterialist-fashion-2019-FGVC6/i2`（3 位）、`imet-2019-fgvc6/i5`（3 位）である。照合者がそのチームのページを読んだかどうかは、`evidence` の一覧からは分からない（注に書いてあることがある）。確かめたのは一覧の欠けだけで、判定は直していない。

## rerank-retrieval-by-labels-assigned-from-train-neighbours（定石）

- 「2019 年の 9 位（金）も記述子の空間にとどまった」という記述が 3 か所にある（`statement`、`applies_when`、`anti_pattern`）。引用先の `landmark-retrieval-2019/i2` の `field_did` にある文だが、照合者の注が読んだと書くページ（11、15、26、41 位）に 9 位は入っていない。判定は `field_did` を扱わないので、この 3 か所は照合されていない記述に立っている。保守者が手順 7 の通読で気づいた点である。

## vsb-power-line-fault-detection

- solutions r13 key_points: 位相をそろえた信号が 'start at 0 and rise' と書く。保守者の抜き取りの取得では、README の「信号が 0 を横切る 2 点を探す」という文しか返らず、「上がる」は確かめられなかった（`docs/guardrail_audit/spot_check_wave11_vsb_r13.md`）。
- solutions r13 sources の注: 'README of the repository titled 13th place solution' と書く。この言葉はリポジトリの説明で、README の題ではない。言い方の違いである。

## memorize-known-test-cases-only-where-the-table-is-cheaper-than-the-rule（定石）

- 別の系統の読み手の置き換え（指摘 34）は、「誤ったプログラムは 0.001 点」という数に立っていた。照合者の注は、この数を読んでいないと書いている。保守者が点検のあとで、insight の `transfer` の言い方（スコアにはすべてのテストの合格が要る）に直した。`google-code-golf-2025/i7` の `impact` と `why_it_mattered` には 0.001 が残っている。

## keep-each-imitated-agent-apart-when-cloning-from-replays（定石）

- 第9波の分の更新で保守者が書いた置き換えの文が、18 位のネットワークの種類（dense network）を名指ししていた。`google-football/i5` の照合者の注は、18 位の解説を読んでいないと書いている。点検のあとで、3 回の更新の置き換え 163 か所を「照合者が読んでいないと書いたページ」と突き合わせるスクリプトを走らせて見つけた。文に「レコードによれば」と「照合者は読んでいない」を足した。insight の `field_did` は直していない。

# 第12波で残った記述

2026-12-30（UTC の 00:00 から 02:19）に、第12波の 24 コンペを調査して照合した（実行 `wf_235b6435-d0e`）。照合のあとで別のエージェント（Opus）が、要約と訂正後の insight を突き合わせた。下は、そのとき直せずに残された記述（22 コンペ、53 件）。`iwildcam-2020-fgvc7` と `second-annual-data-science-bowl` には残された記述が無い。
`novozymes-enzyme-stability-prediction` の 10 件は、初めは載せていなかった。レコードをリポジトリの外に置いていたためである。利用者が 2026-12-30 に入れると決めたので、レコードと一緒に足した（経緯は次の節）。
上の一覧と同じく、報告をそのまま載せている。Web の取得はしていないので、どれも未確認。
初めに載せた 43 件のうち 13 件は、解法の `stack` の語についての報告である（第11波は 32 件のうち 11 件）。内訳は、提出したかどうかがレコードから分からない語が 6 件、レコードの中で出典どうしが食い違うか、調査者の読みにとどまるものが 4 件、レコードのほかの場所に支えが無い語が 1 件、検索の要約だけに基づくものが 2 件である。この分類は保守者が報告の文から付けた。チームが提出しなかったとレコードが書いている語は無かった。保守者は 1 件も外していない。
あとから足した `novozymes-enzyme-stability-prediction` の 10 件のうち 2 件も、`stack` の語の報告である。どちらも、最後に選んだ提出には入っていないとレコードが書いている語である（最終の提出に選ばなかったランダムフォレストと、枝刈りする前の 3D ResNet）。突き合わせ役は理由を書いて残した。保守者も外していない。

## arc-prize-2025

- r1 key_points: says the 3,255,481 samples come from 104,539 puzzles, but the parts the record lists (103,253 + 609 + 400 + 160 + 147) add up to 104,569. The record does not show which number is wrong.
- r3 key_points: says 'Pretraining ran on Google TPUs, some runs for more than 2 years in total', while i1 now says the model was trained 'for many months' and the verifier replaced 'pretrained' with 'trained' there. The record does not show how the two durations relate.

## career-con-2019

- solutions r29 stack token 'label-copy': the verifier removed label copy from the r29 summary and key_points, but the impact of insight i1 still says 'Ranks 17 and 29 with label copy: 0.76 private'. The record does not settle whether rank 29 copied train surfaces onto the 104 sets with train data, so the token was kept.
- solutions u1 summary and key_points: 0.77 on private is called the score of 15th place, as in insight i4 and the post's title, but leaderboard_note gives rank 15 as 0.7910 and rank 16 as 0.7697. The record does not explain the difference, so the text was not changed.

## cdiscount-image-classification-challenge

- solutions r2 what_didnt_work, key_points and stack token 'dpn': the model zoo thread says DPN was tried for 0.1 epoch and found very slow, while the host's paper lists Dual Path Networks among the team's final models. The record states both and does not settle which holds, so the token was kept.
- solutions r2 stack token 'keras': no other text in the record says which part of the rank 2 solution used Keras, so the token could not be confirmed or refuted without the source.

## chess

- solutions r2 stack, token 'trueskill': the record names plain TrueSkill as the starting point (0.696) and as a member of an ensemble that gave no gain, and the final system as TrueSkill Through Time. It does not say whether plain TrueSkill was submitted, so the token was kept.
- insight i7, field_did (an insight, so not editable in this pass): it says that ranks 1, 3 and 7 mention no use of the test pairings and does not mention rank 2. The verifier's note on i7 says that rank 2 used the count of a player's matches in the test set as a predictor (0.658 to 0.654). The insight lists only rank 6, and the r2 solution entry omits the step. The maintainer should decide whether to add it.

## coupon-purchase-prediction

- solutions r5 key_points and summary: they credit the move from 0.008776 to 0.008905 private to averaging the network with XGBoost. The source note calls the released code a 'simple version' of the 5th place solution, so other differences are possible, and the record does not settle it.

## google-ai-open-images-visual-relationship-track

- solutions r2 summary: reads as if one InceptionResNetV2 classifies both the attribute of one box and the relation of a pair, while the r2 key points and i3 say the 'is' attributes have a separate model. No check corrected this wording, so it was left as it is.

## grupo-bimbo-inventory-demand

- solutions r2 (summary, key_points, stack tokens xgboost, ftrl, ffm, pseudo-labeling): the verifier took rank 2's tools and the 95% figure out of i2 and i3 because they rest on a search summary of a page that answered HTTP 403. The entry says it rests on search summaries only, and nothing in the record contradicts it, so it was left as it is.
- solutions r4 stack token 'linear-model': the page lists LR models as trained and does not say whether they are among the 7 averaged models, so the record does not show whether the token is right.

## iwildcam2021-fgvc8

- insights i2 title (this pass may not edit it): says that the top four filtered or thresholded the detections they reported, while its winners_did names no filter for rank 2, only a counting that the team calls really conservative

## jane-street-market-prediction

- leaderboard_note: 'Shake-up was large' rests on individual reports (rank 1 author, one commenter, ranks 23 and 241). The record holds no measurement across teams, so the size of the shake-up for the field is not established.
- insights i1 title (not editable in this pass): 'leaderboard-fitted public models with public scores above 10000' joins two things. The verifier's note quotes the rank 1 author only on 'overfitting models' that scored 10000+, not on public notebooks or on how they were fitted.

## landmark-recognition-2021

- what_separated_top and baseline, rank 3: the verifier's correction names ranks 1 to 4 and 8 as building on the 2020 recipes, but no insight, solution entry or check note says this of rank 3. The summaries now leave rank 3 out; its write-up or paper would settle whether it belongs there.
- survey.limitations: 'the rank 2 paper describes two validation setups without reconciling them'. i6 describes one setup, and the note on i2 says that the GLDv2x index sentence is about the validation set. The record does not show what the second setup is, so the statement was left as it is.

## landmark-recognition-challenge

- leaderboard_note: 'The leaderboard page says that the private score uses about 67% of the test data.' The verifier's note on i4 says that neither leaderboard address returned the share of the test data behind the public leaderboard, so the figure was not confirmed. Insight i4 still states 'about a third' for the public part, and the record does not show whether the figure is right.

## landmark-retrieval-challenge

- baseline: 'The public notebooks were mostly image downloaders and exploratory analyses' - the record names only some of the 17 titles, so 'mostly' cannot be confirmed from it
- solutions r2 stack: 'egt', 'explore-exploit-graph-traversal' and 'knn-graph' - the record ties EGT to the 2018 challenge only through a search summary of the CVPR 2019 paper; no text of the 2018 submission was read
- solutions r14 key_points and what_didnt_work: 0.309 and 0.269 public, HesAffNet and HardNet - the verifier took the two scores out of the insights because no readable page gives them; here they stay, labelled as coming from a search summary

## melbourne-university-seizure-prediction

- solutions r1 summary: says each of the three pipelines computes spectral, statistical, fractal and Riemannian features, while i3 says the pipelines differ in features. The record does not show which pipeline used which family, and no check corrected this.
- solutions r25 what_didnt_work: 'Relying on the public leaderboard: a fall from 6th to 25th'. The record only shows that he names not paying much attention to the public leaderboard as a lesson and that his README blames the pooled AUC; it does not state that he relied on the public leaderboard.

## mens-machine-learning-competition-2019

- solutions r38 stack: lists logistic-regression, xgboost, svm and random-forest from a grid search over six classifier families; the record does not say which model was submitted, so the tokens stay
- solutions r5 what_didnt_work: says raw statistics without opponent adjustment 'were of little use', while the corrected i4 says rank 5 blended in a model on all box-score statistics; neither the record nor the notes settle the wording

## novozymes-enzyme-stability-prediction

- baseline: private 0.357 (RaSP) and 0.429 (DeepDDG) appear nowhere else in the record, and no check or correction mentions them. Only the wording around them was narrowed.
- solutions r8: the score field says 0.612 public, while key_points give the submitted blend as public 0.616. The record does not show which is right.
- solutions r21: the score field says private 0.52568, while key_points give the final ensemble at private 0.52441, both with public 0.59749. The record does not explain the difference.
- solutions r1 what_didnt_work: 'The GNN did not beat the public physics notebooks on its own'. The record gives no scores for those notebooks as rank 1 used them, and its best GNN variant (private 0.49) is above the 0.357 and 0.429 in baseline.
- solutions r3 key_points: 'Three targets across models' names only two targets, Tm rank and ddG.
- solutions r3 what_didnt_work: XGB_v1 is called 'among the weaker ones on private' at 0.466, but the record also gives 0.433 for the ddG model and 0.432 for spatial features alone.
- solutions r11 summary: 'The most data-curation-heavy of the gold solutions' is a ranking that no insight states. Step 4 does not cover solution entries, so it was left.
- solutions r967 what_didnt_work: 'The label probing produced noise for the private rows' may rest on the private 0.266 that the verifier removed because the author withdrew it. The notes do not say.
- solutions r967 stack: 'random-forest' names a model that was scored but not chosen as a final submission. It was kept because the record calls it unselected, not unsubmitted.
- solutions r8 stack: '3d-resnet' names the network that was pruned to AVGP3; the submitted blend holds only the pruned form. It was kept because AVGP3 derives from it.

## passenger-screening-algorithm-challenge

- solutions r22 stack: 'densenet121' and 'lightgbm' belong to the first attempt (about 0.19 on the public leaderboard), not to the 38 multi-view networks that the summary describes. That attempt did get a public score, and the record does not say whether the final networks reuse either one, so the tokens were left.
- solutions r38 key_points: says the gender labels were 'generated with PCA', while the verifier's correction of i6 says rank 38 labeled gender by hand. The record and the notes do not show which is right, or whether both are.

## predicting-red-hat-business-value

- solutions r2 stack: token leaderboard-probing. The check narrowed probing to rank 1, and rank 2's post has only the line 'The last part is the leaderboard feedback.' The verifier's evidence also cites Medrr's post that the top 3 fully admitted to probing, so the record does not settle whether the token is wrong.
- solutions u1 summary (and i1 field_did): the summary has the 3 gbtree models of the ensemble on one-hot encoded features, while what_didnt_work says gbtree performed better without one-hot encoding. The record does not show which input the ensemble's gbtree models used.

## rossmann-store-sales

- solutions r10 what_didnt_work: says the best public blend lost ground on private by the author's account. The verifier's note and the insights give only the hedged 'apparently looks like a massive leaderboard overfit' and the 28 places gained, so the lost ground is not confirmed.
- solutions r72 stack: 'google-trends' and 'weather-data' belong to a model that would have reached 7th by the author's account. The record does not say whether the two selected submissions used that data, so the tokens were kept.
- baseline: the per-store median and geometric-mean benchmarks and the shared store-to-state mapping, state weather and Google Trends data are credited to the forum, but no source note or insight in the record names the threads.

## santander-customer-satisfaction

- baseline: 'Public XGBoost scripts in R and Python on the raw columns' and the rule that forces the prediction to zero for var15 < 23. The record names a public script with rules and 'age<23' features, but no insight or solution entry gives the languages, the raw columns or the exact form of the rule.
- survey.limitations says the medals of ranks 93, 122, 351 and 470 are derived from the rank and 5,115 teams, while the source note of rank 122 says its medal is from the label in the thread. The record does not show which is right.
- solutions r4 summary: 'chose models by their cross-validation score'. The README quote in the key points says only that models were trained 'keeping a close eye on the cross-validation score'. No check corrected this, and step 4 does not cover solution entries.
- solutions r1 key point: 'most of them adding about 0.00005 or less', said of the 60 or more models of the best public ensemble. i1 and the verifier's note say that most models with such tiny gains were removed, and do not say what share of the 60 had them.

## statoil-iceberg-classifier-challenge

- baseline: 'the leak was discussed on the forum before the deadline'. No insight, solution entry, source note or verifier note states when the forum discussion took place, so the record neither supports nor contradicts it.

## womens-machine-learning-competition-2019

- baseline: 'raddar himself is shown as 63rd'. The note on i3 says this rank was not checked, and i3 field_did repeats it.
- solutions r4 stack: token two-entry-hedge. The post does not say how the two brackets were submitted; i2 keeps the two-entry reading as the surveyor's own, so the token was not removed.
- solutions r15 stack: token catboost. The key points say XGBoost, LightGBM and CatBoost were tested separately, and the record does not say which one was submitted.
- solutions r10 key_points: the author 'expected teams that gamble on one side of the final to pass him', while i2 field_did says he wrote that some teams may do so. No check corrected this, and step 4 does not cover solution entries.

## youtube8m-2018

- summary: says the 1 GB limit 'ruled out the ensembles of 21 to 74 models that the top ten of the 2017 challenge had used'. No insight, solution entry or source note states these numbers or that they hold for the whole top ten, so the record does not show what the correct statement is.
- insights i2 field_did: says 'rank 4 placed without it' (distillation), while the i2 check note says only that the rank 4 paper does not mention it and the rank 4 entry says the repository holds distillation code. This pass may not edit insights, so it stays.

# 第12波の照合者が、直さずに報告した点

第12波の照合者（Opus）は、直さなかった点を作業の報告に書いた（24 コンペ、116 件。うち `novozymes-enzyme-stability-prediction` の 4 件は、レコードと一緒にあとから足した）。照合者がページを読んだうえでの指摘と、「このページは読んでいない」という断りである。照合者は指摘の先の記述を直していないが、そのあとの突き合わせが直したものが混じっている。どれが直ったかは数えていない。拾う前に、レコードの今の記述を見る。別の読み手は確かめていない。報告の該当する部分をそのまま載せている。

24 コンペの insight 152 件には、すべて判定が付いた（`supported` 56 件、`partial` 95 件、`unverifiable` 1 件。`unsupported` と未照合は 0 件。初めに入れた 23 コンペでは 145 件で、`partial` は 88 件）。`unverifiable` は `rossmann-store-sales` の i3 で、2 位のインタビュー（Medium）が直接の取得を拒んだ（HTTP 403）。取得の上限（16 回）を超えた照合者はいない。仕上げの照合は走っていない。

**`novozymes-enzyme-stability-prediction` のレコードは、初めはリポジトリに入れず、利用者の判断のあとで入れた。** 調査者（Fable）が出典を読み終えたあとの応答 1 つを、モデルの安全フィルターが止めた（分類は bio。00:29:35Z。止められた応答に見える出力は無い）。実行の仕組みが同じ調査者に続きをさせ、調査者はレコードを書いた（解法 9、insight 7）。その応答は止められていない。照合者と突き合わせは、ふつうに終わった（7 件とも `partial`）。止められた中身は保守者に見えないので、書かれたレコードがそれを含むかどうかは分からない。レコードと照合のファイルは、ローカルだけのブランチ `hold/novozymes-wave12` に置いた。コンペは `queue/blocked.jsonl` に載せた。利用者が 2026-12-30（04:50Z ごろ）に入れると決めたので、2 つのファイルをそのまま入れた（コミット `776e26b`）。入れる前に、保守者がレコードの全文を読んだ。書いてあるのは、公開の解説にある予測の手法、検証、ブレンドのことである。調査や照合に回さないよう、`queue/blocked.jsonl` には載せたままにしてある。insight 7 件は、定石の更新に渡していない。（追記、2026-12-31: そのあと、第14波の分と一緒に 1 回渡した。受け入れのコミットは `6cb8b0f`。）同じコンペの照合者には、自動の検査が答えを返さなかった取得が 2 回あった（一時的な失敗で、やり直してよいと書かれている。照合者は同じアドレスを取得し直した）。

調査者 24 体のうち 22 体が `PASS`、2 体が `ISSUES` と報告した。24 体とも 3 通りのリンク探しを試していて、レコードは `validate` を通る。

- `chess`: 2 位の解説は CAPTCHA の断りが 2 回返り、2 位は検索の要約に基づく。金の圏より下の解説は 1 件（17 位）だけで、手法の説明が無い。4 位、5 位、9 位の解説（blog.kaggle.com）は無くなっている。`lower_rank_writeup` を対比の根拠にした insight は無い。
- `statoil-iceberg-classifier-challenge`: 銅と、メダルの無い順位の解説は見つからなかった。61 位（銀）の解説は、コメントだけが返って本文が返らなかった。ほかの対比の出典 2 件は、最終順位が分からない GitHub のリポジトリである。

`rossmann-store-sales` の調査者は `PASS` と報告したが、2 位の解説はインタビュー（Medium）だけで、直接の取得を拒まれている。2 位の欄は検索の要約に基づく。調査者は、これを範囲の決まりに届かないと見るなら `ISSUES` になる、と報告に書いている。上位の解説が検索の要約だけのときに `PASS` と `ISSUES` のどちらを報告するかも、指示書は決めていない（下位の解説についての同じ点は、第10波と第11波の節に書いた）。

## arc-prize-2025

- survey.limitations: says that which set rank 3's 15.42 refers to was not established. The rank 3 write-up labels it 'Private Leaderboard Score: 15.42%'. The organizers' table gives 12.64 as the private eval score, so the two still disagree. leaderboard_note and the r3 score give both numbers without that label.
- i1, i3, i4, i5, i6 field_did and solution r250: give the 0.5B-model write-up the 250th place. Its page shows no rank and the leaderboard page stops at rank 49. The number was taken out of i2 only, where it was part of the checked claim.
- i8 field_did and solution r1427: give the evolutionary write-up the 1427th place and an author name. Its page shows neither, and the leaderboard page stops at rank 49.
- leaderboard_note and solution r4 key point: say that rank 4 writes of 8 teams above 10% on public. The write-up says '8 teams achieved >10% score (>12 tasks solved)'. Whether it means the public leaderboard was not checked.
- i5 transfer: says that the sampler 'decided the result here'. The report calls recursive latent sampling its most impactful addition, gives no ablation, and also ties its biggest jumps of the last weeks to more training resources.
- solution r3 key points: the 45k test-time training figure is given in the write-up as both '~45k steps' and '~45k examples'. The record uses examples (r3 summary and i7).

## career-con-2019

- leaderboard_note and solutions r17 key_points: say rank 17 moved up 5 places on private, as the author writes. The leaderboard page shows a rise of 7 places.
- solutions r1 stack: holds the token 'group-validation'. The thread only warns against sharing a group between training and validation and never describes his split.
- solutions r29 stack: holds the token 'label-copy'. The write-up does not say how the 104 sets with train data got their surface, only that they were 'somewhat easy to predict'.
- survey.limitations and the r29 source note: read 'pubt' and 'prit' as public and private scores. The page defines them as 'public train accuracy' and 'private train accuracy'.
- solutions r1 key_points and what_didnt_work: the four reasons for ignoring orientation, the probability kernel with Bayes' rule, the direction of recording and the hard-tiles estimate were not checked.
- solutions r108 key_points: the balanced dataset and the remark on class imbalance were not checked.

## cdiscount-image-classification-challenge

- solutions r1 summary: says the heads of all listed CNNs were rebuilt for 5,270 classes and all layers fine-tuned; the page describes a rebuilt head for ResNet34 and for the one-image-product models only.
- solutions r2 summary: credits the two-stage feature training to Heng CherKeng; his write-up credits the method to teammate Miha Skalic, according to the fetch answer.
- solutions r9 summary: ties the five-step schedule to ResNeXt-101; the page calls it a standard scheme and does not tie it to one network.
- solutions r43 key_points: gives the 44-model ensemble as about 0.725 public; the page says 'around 0.725 on LB (haven't checked it)' and does not say which leaderboard the 0.68 single-model figure refers to.
- summary: its wording credits the host's paper with byte-identical images across train and test; the paper reports duplicates in the whole dataset, and the train/test overlap comes from the rank 12 write-up.
- i6 why_it_mattered: says that the first image is usually the product itself and that upload habits differ by product type; this is the surveyor's inference. The host's paper says only that resellers may insert 1 to 4 images and that count and order were not random.
- leaderboard_note: the leaderboard page was not read, so the scores of rank 4 and below and the medal zones were not checked. The host's paper confirms the scores of ranks 1 to 3.

## chess

- chess/i7 (title, ranks, impact): presents the use of the hidden-month schedule as rank 6 only, with impact null. The rank 2 write-up says it used 'the count of a player's matches in the test set as a predictor', with its score going from 0.658 to 0.654. The insight is not false, so it was not widened; rank 2 could be added, and the insight would then need a new check.
- solutions chess/r2 key_points and stack: stop at 0.663. The write-up goes on to 0.660 (opponent average), 0.659 (standard deviation from Black's skill), 0.658 (first 40 months removed), 0.654 (test-set match count), 0.653 (standard deviation constant +5%), and a final submission at 0.654. It does not name the data behind these scores.
- solutions chess/r5 key_points: says he objects to scoring the best entry and calls the result a guessing competition. In thread 179 he says he has no interest in a guessing competition, but also defends his daily entries as a 'solid strategy' that a five-entry nomination rule should not nullify. The page was read through an extraction, so his exact position on the best-entry rule was not settled.
- solutions chess/r3 key_points: gives one white advantage of 27.5. The extraction of the write-up reads the formula as adding it for White and subtracting it for Black, which would be a difference of 55. Not settled.
- baseline: says the organizer described the benchmark entries in the forum. Only the Elo Benchmark thread (discussion 85) was read; the descriptions of the other benchmarks were not checked.
- n_teams 252: not checked, because the index file and the overview page were not fetched again.

## coupon-purchase-prediction

- leaderboard_note: says the private leaderboard is computed on about 70% of the test data; the leaderboard extract I read gives no percentage. Not checked on another page.
- leaderboard_note: says rank 1 guessed before the reveal that the public top two would stay and that public places 3 to 11 could take third. Not checked.
- solutions r27 summary: says the two forests predict how many users buy a coupon; Gert's comment says the target counts the number of times each coupon is purchased.
- solutions r3 sources note: README runtime of about 2 hours on an AWS r3.2xlarge; threecourse's comment in discussion/16736 gives about 5-6 hours on the same instance type. The README was not read again.
- i4 field_did and the LinkedIn source: the similarity model that ignores the visit history is known from a search summary only; the direct fetch answered HTTP 452, so it was not checked.

## google-ai-open-images-visual-relationship-track

- solutions r1 stack: lists 'faster-rcnn'. The extract of arXiv:1811.00662 names no detector architecture, only 'an off-the-shelf object detector', a 'Fast-RCNN based model' for the 'is' relations and Detectron default settings.
- leaderboard_note and i6 why_it_mattered: say that private uses about 70% (public 30%) of the test data. Not confirmed: the leaderboard page, arXiv:1811.09543 and arXiv:1809.09828 give no share. The other pages were not asked.
- solutions r5 summary: says the detections come from the author's YOLOv3 'of the detection track'. The write-up confirms a YOLOv3 trained by the author; whether it was the detection-track model was not checked separately. The same wording was removed from i4 for rank 5.
- n_teams: says 230 (index row). The rank 45 write-up says '45/234'. survey.limitations already names the difference.

## grupo-bimbo-inventory-demand

- solutions r2 (summary, key_points, stack): 95% of time on feature engineering, FTRL and FFM tools, pseudo-labeling. Not checked: the Medium interview answered the direct fetch with HTTP 403, and the entry rests on search summaries, as it says itself.
- solutions r4 stack: lists 'libfm' and 'linear-model'. The page lists both as trained but does not say they are among the 7 averaged models, and titericz (4th) comments that he did not submit his libFM.
- solutions r321 key_points: says that in hindsight the author would train 6-7 to 9, 7-8 to 10 and 8-9 to 11 without lag 1. In thread 23235 he puts this as a question ('Right?').
- solutions r16 summary and key_points: 'a single XGBoost' and 'no ensemble'. The page describes training with XGBoost on 12 features and never says that it was a single model.
- i2, i3 and i5 field_did, rank 58 page (about 60 features, one XGBoost): not checked, the page was not read within the budget.

## iwildcam-2020-fgvc7

- solutions r4 key_points: says the split has 211 classes from 275 locations in train and 114 classes from 49 locations in validation; not checked against the write-up
- solutions r24 and the field_did sentences of i1, i3, i4 and i7 about the rank 24 article (65.7%, stacked metadata model): not checked, because the article refused the surveyor's direct fetch with HTTP 403 and I did not try it again
- i1 why_it_mattered: says ranks 1 and 10 kept the full image at weight 0.3 because the detector misses or returns partial boxes; I did not check whether either write-up gives that reason

## iwildcam2021-fgvc8

- solutions r2 key_points and what_didnt_work: they do not mention that, by the rank 2 write-up, treating all high-confidence boxes as one species and one count would have raised its public and private scores considerably, and that the team declined for lack of a justification. The page says so (read as the fetch tool's paraphrase, not as a verbatim quote).
- sources, note of the ar5iv dataset paper, and baseline: the record describes the max-boxes and sum-boxes baselines only. The paper's table also has 'one per predicted species' at 0.04061 (A) and 0.03593 (B); the latter is better than max boxes B (0.03720) on the whole test set. The leaderboard has no row for it.
- baseline: says a public kernel with the max-count logic existed and that rank 7 started from it. The kernel itself was not read, so this was not checked beyond the rank 7 write-up's remark that it modified that logic.

## jane-street-market-prediction

- solutions r1 team: the record says 'Cats Trading'; the write-up page lists the team as 'VECTOR' and 'Cats Trading' appears only in the address. The leaderboard page again came back without row 1.
- solutions r1 score, leaderboard_note and i1 field_did: 6476.594 for rank 1 comes from a search summary; not checked, because row 1 is missing from the leaderboard extract.
- solutions r1 what_didnt_work: says the author agreed that his starter 'leaked time information'; the quotes read say only that the critic of the vanilla group CV split 'was right on this'. The leak reason was not checked.
- solutions r10 key point: says models of different folds 'were ensembled'; the page says 'we tried ensembling models from different folds to boost performance'.
- solutions r23 key point: says 'many random seeds averaged'; the page mentions 'ensembling many random seeds together' only when it describes how hard models were to evaluate.
- solutions r119 team: the record says 'Arun, handle oldwine'; the fetch gave the author's name as 'Arn'.
- baseline: the XGBoost notebook score 5557.170, the treelite notebook and the ResNet starter reuse were not checked.

## landmark-recognition-2021

- survey.limitations: says that for rank 3's Swin-L single-model score 'the paper's value is used'. After the correction, i3 and the r3 key point give both the paper's 0.383 and the write-up's 0.4 public.
- solutions r3 key_points: says the 203,094-class head was trained with backbone and neck frozen. The paper states this; the team's write-up says only that models were finetuned 'back on full 200k landmark ids training set' and mentions no freezing.
- i1 field_did: the rank 26 competitor's question about classes outside the 81,313 comes from a search summary. The rank 5 page showed no comments in two reads, so it was not checked.
- solutions r66 rank and medal (rank 66, bronze), also used in field_did of i1 to i7: the README says only top 100 and the leaderboard extract ends at rank 49, so the rank was not checked.
- baseline and i4 field_did: the public TPU training notebook (EfficientNetV2, 384 px, ArcMargin) rests on a search summary. The page was not fetched, so it was not checked.

## landmark-recognition-challenge

- leaderboard_note: says the leaderboard page gives about 67% of the test data for the private score. Neither leaderboard address returned such a sentence in this check, so it is not confirmed.
- i4 why_it_mattered: says the public leaderboard holds about a third of the test data. Not confirmed, for the same reason.
- what_separated_top and solutions r1 key_points: say the 2018 winning solution combined retrieval with CNN classification. The 2019 paper says only that 'a non-trieval part of our winning solution was based on CNN classification models', which implies the retrieval part without stating it.
- solutions r39 key_points: gives Dawnbreaker's re-scored code as 0.109 public. The write-up says 'After re-score, it showed 0.109' and names no leaderboard.
- i5 why_it_mattered: says the networks ran at 224 to 256 px. Not checked for ranks 10 and 19.

## landmark-retrieval-challenge

- solutions r14 key_points and what_didnt_work, and survey.limitations: they give 0.309 public (fine-tuned ResNet50-GeM), 0.269 public (off-the-shelf ResNet101-GeM), HesAffNet and HardNet, labelled as coming from a search summary of the Medium post. Not checked: the post answered HTTP 403 again. The two numbers were taken out of i1 and i4.
- solutions r14 key_points and stack, and i2 field_did: they say geometric verification with LO-RANSAC. The Kaggle post says RANSAC in its text and names LO-RANSAC only in the address of a linked paper.
- solutions r2 (source note on the CVPR 2019 paper) and summary: 1,093,647 index images, 116,025 queries and the result just behind the winner come from a search summary. Not checked.
- survey.limitations: it says the extract of the winner's single-descriptor scores was not fully consistent in its labels. In this check the labels were consistent: ResNeXt+REMAP 42.8%, +RMAC 34.7%, +MAC 32.9%, +SPoC 31.7%, ResNet+REMAP 35.8%, ResNet+MAC 30.4%.

## melbourne-university-seizure-prediction

- solutions r4 key_points and stack: say the classifier is a scikit-learn GradientBoostingClassifier. The rank 4 write-up says only 'Gradient Boosting, not XGB' and never names scikit-learn, although its parameter names fit that library.
- solutions r5 key_points and stack: say the seven models are combined with a weighted average, as the write-up states (weights 3, 1, 1, 3, 3, 1, 1 of 13). The hosts' table gives 'Voting classifier' as the ensemble method of this team. The record does not mention the difference.
- solutions r3 key_points: says the hosts' paper offers per-patient or combined training as a possible reason for the held-out drop of two teams. The fetch summary said 'some teams'. The exact wording was not checked.
- solutions r3 key_points: says a correctly seeded rerun should score about 0.8059, per the README. Not checked.
- baseline: says the hosts' paper names spectral power and correlation features with tree ensembles as the common pattern among the top teams. That sentence of the paper was not checked.

## mens-machine-learning-competition-2019

- solutions r3 what_didnt_work: says models on box-score features 'were not competitive'. The passages read from the write-up say only that 'our simple logistic regression was the best predictor' and that such features 'would provide misleading information'.
- solutions r3 key_points: says the team put the chance of the split paying off at about 30% 'before the tournament'. The write-up gives the 30% on the condition that the games are truly unpredictable; the passages read do not say when it was estimated.
- solutions r2 score and leaderboard_note: rank 2 score 0.42012 and rank 1 score 0.41477 come from a search summary of arXiv 2008.04216. Not checked: the leaderboard extract lacks ranks 1, 2 and 4, and the rank 2 write-up gives no score.
- solutions r79 (all fields): rests on a search summary of a Medium article that returned HTTP 403 to the surveyor. Not checked.

## novozymes-enzyme-stability-prediction

- solutions r8 key_points: says the submitted blend scored public 0.616, while the entry's own score field says 0.612; the write-up itself gives 0.612 in its summary line and 0.616 in the step-by-step text.
- solutions r3 key_points: gives XGB_v1 public 0.52132 and the ddG-target model private 0.43294; the write-up's text gives these, but its table gives 0.524 and 0.304.
- solutions r967 rank and leaderboard_note: say 967th; the write-up title says 967th, but the page header and the author's replies say 968th. The leaderboard page shows only ranks 1-49, so neither was confirmed.
- baseline: standalone public notebook scores, private 0.357 (RaSP) to 0.429 (DeepDDG); not checked.

## passenger-screening-algorithm-challenge

- solutions r5 summary: says 'The author gives no pipeline'. That holds for his thread comments, but the DHS press release says fifth place 'fused 2D and 3D data sources with automated image augmentation'.
- solutions r38 key point: says the gender labels were 'generated with PCA'. The comment says 'which I manually labeled on the training data using PCA'.
- solutions r10 summary: takes the input format from the README (aps). The thread comment says 'I got better results by using a3d files and maintaining the original resolution', and the README says the full 3D scans are not used. The two sources conflict and this was not resolved.
- solutions r4 key point: says 'hand-drawn bounding boxes on the aps images' without a limit. The comment says only 'a subset of the training images' was annotated.
- survey.limitations: says a search summary of the DHS press release gives one line on ranks 2 and 3, and that third place used 'its own annotations'. The page was now fetched in full, and it does not say who made the annotations.

## predicting-red-hat-business-value

- solutions u1 stack: has the token group-date-lookup; the README gives scores with and without the leak but does not say how the leak was applied
- i3 field_did: says the scripts derived from Loiso's kernel filled dates without a match forward and backward within the group; this rests on a search summary of a repository that was not read, so it was not checked
- baseline: the forward and backward fill and the public kernel that chained the two scripts also come from search summaries; not checked

## rossmann-store-sales

- solutions r1 summary, and what_separated_top: 'more than 20 XGBoost models'. Thread 17896 gives no number of ensemble members. Not found on the pages read; the winner's interview and the PDF were not read.
- solutions r1 summary and key point: the ensemble mixes 'sales models and customer models'. In thread 17896 rank 1 names no model that predicts customers, and the documentation page was read only for features calculated on customers. Not checked further.
- solutions r10 what_didnt_work: 'the best public blend lost ground on the private leaderboard by the author's account'. Thread 17896 has the author saying the team moved up 28 positions on private. Whether the best public blend itself scored worse was not checked.
- insights i5 field_did: 'The others trained on all months and applied one feature snapshot to all test days'. Not checked for each write-up.
- insights i7 field_did: the write-up of rank 1143 trains on log(Sales) and describes no correction. Not checked for rank 1143; confirmed for rank 72.
- what_separated_top: 'Much of the field ran the public XGBoost script, validated on random splits or on the public leaderboard, picked final submissions by public score'. The pages read show each of these for single ranks only (72, 10, 23). Not checked as a claim about the field.

## santander-customer-satisfaction

- solutions r122 key_points: says AUC makes the public leaderboard problem worse than log loss would. The thread (19904) says only that with log-loss 'there would not be this problem', in a passage about noisy data, and does not name AUC.
- solutions r3 summary: says 'the members' describe the work as mostly about avoiding overfitting. README.pdf has that remark in section 5.3 only, by Marios Michailidis.
- solutions r1 what_didnt_work and what_separated_top: say that models which added about 0.00005 or less were removed. The post says that most of them were removed.
- survey.limitations: says that 'gained 470 positions' may be the extract confusing the rank with the gain. The blog states both: ranked 470/5123, and 'I trusted my CV and gained 470 positions'.
- what_separated_top: says silver and bronze write-ups describe 'final submissions chosen by public score'. Not checked: no page was asked about it for a silver or bronze author.

## second-annual-data-science-bowl

- leaderboard_note (and survey.limitations): says the winner found the stage 1 and final boards consistent; the page (discussion 19459) says only 'we believe we had a consistent and stable public and private LB', about his own team, and he argued that the new public board looked noisy.
- solutions r9 stack: token 'hand-labeling'; the README says only 'annotated training set' and does not say who annotated or how.
- solutions r3 key_points: windows of 30 to 60 cases for the error spread; the rank 3 Kaggle summary gives no window size, and I did not ask the blog about it, so this is not checked.
- i1 evidence quote 'The CNNs can detect the contour amazingly well for high-quality images.' (rank 1 write-up): not checked.

## statoil-iceberg-classifier-challenge

- solutions r6 key_points (stage 2): says the model without angle information scored 0.0940 public and 0.0910 private. The page gives these scores to the average of that model with the first one, applied where the first model predicts between 0.1 and 0.9.
- solutions r6 key_points (0.0873): says the write-up reports 0.0873 private for the average of the two models and that the selected file is not settled. The page gives 0.0873 private and 0.0984 public to the variant that averages only near 0.5, and says the author submitted the previous blend (0.0910 private), which fits the leaderboard's 0.09102.
- survey.limitations: says the rank 6 write-up reports 0.0873 private for a blend while the leaderboard shows 0.09102. The page resolves this: 0.0873 belongs to the variant that was not selected.
- solutions r1 summary: says the maximum deviation for moving predictions was tuned by CV. The page describes the maximum deviation and says thresholds per clustering method were chosen by CV, but the answer I got did not find how the deviation itself was tuned.
- solutions r7 sources note: names Jun Xie as author of the post. The page's citation names Jun Xie and You Jia, and the '7th in this Competition' badge was seen only next to a commenter (kylinorange).
- i1 field_did and baseline: the 0.11374 of rank 16 comes from the leaderboard page, which I did not read again. Not checked.

## womens-machine-learning-competition-2019

- what_separated_top: says rank 10 is 'the one entry read that reached gold' without a bet on a team; rank 3's write-up describes no bet on a particular team either, only a Bayesian simulation and forced high/low seed games.
- insights i3 field_did and baseline: say raddar himself is shown as 63rd; not checked, none of the pages as returned to me showed raddar's rank.
- solutions r4 stack: token 'two-entry-hedge'; the post describes two opposite brackets but does not say how they were submitted.
- solutions r15 summary and key_points: call the scores 0.34766 and 0.36626 an 'entry with override' and an 'entry without override'; the write-up lists both scores and does not call them submissions.
- solutions r10 summary: says he puts 0 or 1 in the first round and makes no bet on a team; this is confirmed only by his comment under the 4th place write-up, not by his own thread.

## youtube8m-2018

- i1 field_did and solutions r36 what_didnt_work: say a model with several embeddings was ineffective. The conclusion of the rank 36 paper says so, but its Section 5.6 says the DBoF + NetVLAD architectures 'achieve top performance but at the cost of a large number of weights'.
- i1 why_it_mattered: says that fewer bytes per weight bought more submodels 'at almost no loss'. I did not check this; the record itself says rank 1 did not measure the quantized model against the unquantized one.
- solutions r3 key_points: places the single NeXtVLAD score of 0.87846 between ranks 12 and 13 of the final leaderboard. I did not check this; I read no leaderboard rows for ranks 12 and 13.

# 第12波の定石の読み手（Codex）の指摘から分かった、レコードの側の点

- `iwildcam-2020-fgvc7` の i1（判定は `supported`）は、2 位が「every animal crop above 0.3」を分類したと書いている。同じレコードの i2 の照合者の注は、0.3 を超えた切り抜きのうち、小さすぎるものと確信度がずっと低いものを 2 位が捨てたことを確かめている。定石（`crop-to-the-region-with-a-purpose-built-localizer-and-keep-a-wider-view`）の文からは「every」を外したが、i1 は直していない。直すと i1 の判定が「古い」になり、`seal` のやり直しが要る。未確認（出典は読み直していない）。

# 第14波で残った記述

2026-12-30（UTC の 07:11 から 09:06）に、第14波の 24 コンペを調査して照合した（実行 `wf_9fe584e3-32f`）。調査を止めたあとで利用者の指示により足した波である（`docs/kaggle_kb_saturation.md` の実験3）。照合のあとで別のエージェント（Opus）が、要約と訂正後の insight を突き合わせた。下は、そのとき直せずに残された記述（22 コンペ、46 件）。`flavours-of-physics` と `nips-2017-non-targeted-adversarial-attack` には残された記述が無い。
上の一覧と同じく、報告をそのまま載せている。Web の取得はしていないので、どれも未確認。
46 件のうち 18 件は、解法の `stack` の語についての報告である（第12波は初めに載せた 43 件のうち 13 件）。内訳は、最後の提出で使ったかどうかがレコードから分からない語が 9 件、レコードのほかの場所に支えが無い語が 4 件、調査者の読みか名前の付け方にとどまる語が 4 件、途中の手順については正しいが最終のモデルと読まれかねない語が 1 件である。この分類は保守者が報告の文から付けた。`santa-2021` の 30 位の `mtz-constraints` は、同じ解法の欄の `what_didnt_work` にも出てくる。縮めたあとのモデルがそれを残したかどうかを、レコードは書いていない。保守者は 1 件も外していない。

## avito-context-ad-clicks

- solutions r56 summary: 'loaded with pandas because the data did not fit in memory' gives an odd reason. i3 and the key points say that online FTRL was chosen because the data did not fit in RAM. The record does not show what the README says about pandas, so the sentence was left as it is.

## bnp-paribas-cardif-claims-management

- solutions r2 score: the field holds 0.42079 as the score, while the check of i4 says the README gives it as a minimum log loss without a public or private label. The field is not among those this pass may rewrite.
- solutions r9 summary: says he finished in gold 'with XGBoost on combinations of factors'. The record knows this only from his public script, whose code was not read, and from a comment that his XGBoost was fast. It does not show whether his final submission used it.
- solutions r5 stack: 'gradient-boosting' and 'extratrees' appear in the entry only as a comparison and in an opinion of Gert. The record does not show whether the final solution of the team used them.
- solutions r111 stack: 'conditional-inference-forest' and 'extratrees' are not explained by any key point. A source note mentions only a comment that compares ExtraTrees and XGBoost, so the record does not show whether the 0.44493 model used them.

## covid19-global-forecasting-week-4

- survey.limitations says the team names of ranks 4 and 11 are unknown, while the solution entry of rank 11 names the team as PDD. The record does not show whether PDD is the leaderboard name, and this pass may not edit the team field.

## diabetic-retinopathy-detection

- solutions r20 summary, 'the eyes were treated independently': the verifier's note on i1 says that the post does not state in so many words that each image was predicted on its own. The insight i1, checked as supported, still says it, so the statement was left as it is.

## ga-customer-revenue-prediction

- r23 summary and key point (also i4 winners_did): they say the features of the validation frame run from February to August 2018. The page quote in the i4 check gives only 'For validation - just period from 2018/02/01 to 2018/08/01', and that six-month span does not match the five-month feature windows of the same solution. The record does not show whether the period is the feature window or the whole frame.

## galaxy-zoo-the-galaxy-challenge

- solutions r75 summary and first key point: they say the 48 features come from the central 210x210 greyscale region, while the last key point lists the colour difference G-B among the most important features. The record and the notes do not show which wording is right

## imaterialist-challenge-fashion-2018

- insights i3 impact (not editable in this pass): says rank 7 used 'per-label thresholds on one model', while i3 field_did, the check note and solution r7 say only that he optimized thresholds for F1. The record does not show whether they were per label.

## inclusive-images-challenge

- survey.limitations: calls the rank 19 README 'the only entry read from a confirmed lower medal tier', and says in the same sentence that its link to the rank 19 team was not confirmed. The record does not show whether the README belongs to that team, so the sentence was left as it is.
- leaderboard_note: 'Rank 3 says its selected model was around 10th on the Stage 1 leaderboard' and 'rank 2 says the rank 9 author made a big jump from the Stage 1 leaderboard' appear in no insight, solution entry or verifier note. They could not be checked without the pages and were left as they are.

## jpx-tokyo-stock-exchange-prediction

- sources note of https://github.com/J-Quants/JPXTokyoStockExchangePrediction: says the repository holds the models and explanatory materials of ranks 1 to 10, while the note of the review deck says rank 9 handed in no materials. The rank 9 folder was not opened, so the record does not show which is right.
- survey.limitations: says the discussion list returned half of its titles in both address forms, while the sources note says 10 of 20 entries lacked a title in one form and 12 of 20 in the other. No check covers this, so it was left as it is.

## kkbox-music-recommendation-challenge

- leaderboard_note: calls the leaderboard scores private. The verifier's note on i1 says that the page text does not label the table private or public, but insights i1 and i5 still say private, so the record does not settle it.
- leaderboard_note: the 0.00094 gap between rank 2 and the winner, and the rank 1 score near 0.7479 derived from it, come from a search summary of the rank 2 paper, which cannot be read. The text says that the score was not read on the leaderboard. No check covers the number, and the verifier removed other numbers from the same summary.

## march-machine-learning-mania-2023

- solutions r6 key_points: 'adds the most predictive one at each step'. The i6 check says the page's step process is 'not one at a time' and quotes only the review and removal of variables, so the record does not show whether the adding part is right.
- solutions r6 stack: token 'logistic-regression'. The record says only 'stepwise regression' and never names the regression type; no check removed the token.
- solutions r9 stack: token 'massey-ratings'. The record names Sagarin, Pomeroy, Moore, 538 and 'other rating systems' for rank 9, not Massey; no check removed the token.
- solutions r2 stack: token 'elastic-net'. The i6 check says the write-up does not state that the final four models are elastic nets, only that they did very well in AutoML; it does not say they were not submitted.

## mens-march-mania-2022

- solutions r593 summary: states as raddar's own words that the 2018 seeding was the most accurate long-term ranking of the teams, while key_points of the same entry gives it 'as the thread's author reports it'; no insight or check settles whether raddar's own comment says it

## otto-group-product-classification-challenge

- solutions r6: key_points says the neural-network ensembler gained even from models that score about 0.58 alone, while what_didnt_work says linear SGD models (local CV about 0.58) were not useful in the ensemble. The check confirms only the first, and the record does not show how the two fit together.
- sources note of github.com/apex51/kaggle-otto-group: it gives only a two-level stacked ensemble at 0.4192 private, while i3 field_did says that two lower-ranked repositories known from a search summary report little payoff from feature engineering. Only the cavaunpeu note says that. Neither repository was read, and this pass may not edit insights.
- survey.limitations: it lists ranks 7, 9 to 11 and 13 to 15 as not read and does not mention rank 17, which is inside the gold zone (gold cutoff at rank 17) and has no solution entry. The record does not say whether it was looked for.

## outbrain-click-prediction

- solutions r19 summary and stack token 'ranklib': the summary says RankLib was among the first-level models blended by the XGBoost, while key_points say the blender took the top 6 model predictions and list seven scores above RankLib's 0.65 to 0.66. The record does not show whether RankLib was in the blend.

## plant-pathology-2021-fgvc8

- insights i2 title: says 'the same number of 2021 images' while its winners_did says 'a similar number' and the verifier quotes 'in the same ballpark'. This pass may not edit insights.
- summary: '18,632 training images' is given 'by two participants' READMEs', while a correction to i2 says that the rank 292 README also gives other totals. The record does not state those totals, so the sentence was left as it is.

## santa-2021

- solutions r2 stack 'constructive-generator': the verifier notes that the post gives no method and the notebook body was not read, so the record neither supports nor contradicts 'constructive'.
- solutions r21 stack 'gurobi' and 'atsp': nothing else in the record says how rank 21 used them.
- solutions r21 stack 'minmax-ctsp' and 'wildcard-dp': both stalled (2441 to 2442, and 2439), and the final 2428 came from a teammate's 2440_2440_2440 solution and another teammate's wildcard placement. The record does not say whether either method was part of that submission.
- solutions r30 stack 'mtz-constraints': listed under what_didnt_work, but the record does not say whether the reduced model that reached 2440 still used MTZ ranks.
- baseline and solutions r43: the baseline text and rank 21 say the public 2500 notebook split the 5906 superpermutation, while r43, by the same author and described as keeping that notebook, starts from the 5913 one. The length did not come back from the notebook page, so the record does not settle it.

## santa-2022

- solutions r4 what_didnt_work, 'Converting the solution of the pure TSP directly into configurations': the record gives the reason why this cannot work, but neither the record nor the verifier's notes show whether rank 4 reports it as a trial that failed or only as an explanation

## seizure-prediction

- baseline: 'There were no public notebooks in 2014.' No source note, insight or solution entry in the record supports or contradicts it.
- solutions r3 stack: the token 'percentile-alignment' stands for what the source calls a 'percentage projection'. The record does not show whether percentiles were used, and this pass may not rename a token.
- solutions r10 summary and first key point: features come from one-minute windows, while the second key point says the 11 CNNs differ in window size. The record does not show how the two fit together. Insights i5 and i6 carry the same two statements.

## tensorflow-speech-recognition-challenge

- solutions r1 what_didnt_work, 'Pseudo labeling without the acceptance check': the record gives Heng's warning about overfitting but does not show that he tried it without the check, so it may not belong in this list. Only his remark that the test can be relaxed was added.
- solutions r4 stack, 'tta': no key point, insight or verifier note mentions test-time augmentation for rank 4, but no check removed it either.
- solutions r4 stack, 'silence-heuristic': the key point says a semi-supervised silence model later replaced the heuristic; the record does not say whether a final submission still used it.
- solutions r10 summary: says the networks were trained with SGD and ReduceLROnPlateau for 70 epochs, while the key point says 'most networks'. No check covers it, and step 4 does not cover solution entries.
- solutions r479 summary: 'about the level top teams report for the tuned tutorial baseline' rests on rank 1 only (See 82 to 83%, Heng 0.82), and 80.8% is slightly below it. No check covers it, and step 4 does not cover solution entries.

## traveling-santa-2018-prime-paths

- solutions r1 stack 'lkh-3': the record infers it only from the archive names PM-LKH-3a.tgz and PM-LKH-3b.tgz, which were not opened, and says that no source read documents the method. No check removed it, so the token stays.
- solutions r16 stack 'pyconcorde': the key point says the post does not name the solver; the token is inferred from the TSPSolver.from_data call. No check removed it, so the token stays.

## walmart-recruiting-trip-type-classification

- solutions r17 stack token 'visit-order-day-features': the check of i6 found that rank 17 only describes how these features could be derived and does not say outright that he used them. The note says his next sentence suggests that he did, so the record does not settle whether the token belongs there.
- solutions r24 stack token 'lasagne': the key point says he started with Lasagne and moved to Keras. The record does not say whether any of the nets in the submitted ensemble were still built with Lasagne.

## womens-march-mania-2022

- solutions r4 stack, token 'xgboost': the verifier's note says rank 4 does not name the final model and mentions XGBoost only for SHAP feature selection. The token is true for that step, but a search for it may suggest that the final model was XGBoost. Kept, because the record still states the XGBoost use.

# 第14波の照合者が、直さずに報告した点

第14波の照合者（Opus）は、直さなかった点を作業の報告に書いた（24 コンペ、107 件）。照合者がページを読んだうえでの指摘と、「このページは読んでいない」という断りである（「読んでいない」「確かめていない」にあたる語を含むものは 45 件。語で数えた）。照合者は指摘の先の記述を直していないが、そのあとの突き合わせが直したものが混じっている。どれが直ったかは数えていない。拾う前に、レコードの今の記述を見る。別の読み手は確かめていない。報告の該当する部分をそのまま載せている。

24 コンペの insight 151 件には、すべて判定が付いた（`supported` 62 件、`partial` 89 件。`unsupported`、`unverifiable`、未照合は 0 件）。取得の上限（16 回）を超えた照合者はいない。仕上げの照合は走っていない。安全フィルターが止めた応答は無い。

調査者 4 人は、出典の網羅が足りないとして `ISSUES` を返した（`mens-march-mania-2022`、`jpx-tokyo-stock-exchange-prediction`、`inclusive-images-challenge`、`kkbox-music-recommendation-challenge`）。どれもレコードは書かれていて、足りない点はレコードの `limitations` にある。

**PDF の読み方が、調査の手順書に無い。** 出典が PDF のとき、取得の道具は中身を返さず、ファイルをセッションの作業フォルダ（リポジトリの外）に保存する。14 のエージェントが、その保存されたファイルを Read で 50 回読んだ。読んだのは自分の取得が保存したファイルだけで、ほかの場所のファイルは読んでいない（保守者がエージェントの記録から数えた。ワークツリーの外への書き込みは 0 件）。手順書はこの場合を書いていないので、調査者は「手順の問題」として報告している（`logs/kaggle_kb_recipe_problems_2026-12-30.tsv` の 11 行）。手順書は直していない。

## avito-context-ad-clicks

- solutions r56 what_didnt_work: says the author names the missing validation scheme and the slow pipeline as the main regrets. The README names code organization skill and slow iteration as the biggest issues, and mentions the missing validation without calling it a regret.
- solutions r56 summary: says the data were loaded with pandas because they did not fit in memory. The README gives a different reason for pandas (its Python was not built with sqlite3). The memory limit is its reason for online learning.
- i5 why_it_mattered: says the task statement describes the host's own model as ignoring individual user behavior. Not checked, the competition page was not fetched.
- i5 transfer: advises looking at auxiliary behavior tables only after the log's own history. Rank 1 says VisitStream gave many useful features and rank 3 used both tables, so the order is the surveyor's advice and not a source's finding.

## bnp-paribas-cardif-claims-management

- solutions r2 summary: says XGBoost was the main model of the three-layer ensemble. Neither the write-up text nor the README names a main model; the README only lists Xgboost first.
- what_separated_top: says ranks 2 and 3 did not find the panel structure. KazAnova confirms this for rank 3 only. The rank 2 write-up says no more than that the team did not invest much time in EDA.
- i1 field_did and solutions r1 what_didnt_work: say raddar posted the denominators during the competition. The thread shows only 'Posted 11 years ago', so the date was not confirmed.
- i3 field_did and solutions r9: say rank 9 published his script during the competition. The publication date was not checked.
- i2 field_did: says a student repository discarded v22 for its number of levels. This comes from a search summary and was not checked.
- summary and i3 why_it_mattered: say v22 has more than 10,000 levels. This comes from a search summary; no page read here states it.
- leaderboard_note: says the private leaderboard uses about 67% of the test data. The leaderboard page read here carries no such label, and the other form of the address was not fetched.
- solutions r1 key points: the detailed list of stack models (RGF, count:poisson, t-SNE, kNN) and the half hour on a 12-thread CPU were not checked.

## covid19-global-forecasting-week-4

- solutions r2 summary and sources note: say the Lockdown post is signed by / by Russ Wolfinger and Funda Gunes. The page extract shows no signature in the body and an empty Authors section; the two names come from the page's citation line.
- baseline and solutions r2 key_points: quote the Lockdown post calling OsciiArt's notebook 'a great benchmark for all four weeks'. Not confirmed: when asked for the sentence on the notebook, the page extract gave 'OsciiArt in particular put together a very nice notebook showing how to use lightgbm effectively', and the 'great benchmark' wording was not asked for separately.

## diabetic-retinopathy-detection

- i1 field_did: says rank 20 predicted each image on its own. The rank 20 post does not say so in so many words. It only lists sharing parameters between left and right images as something he would have liked to try.
- baseline and leaderboard_note: the scores of ranks 4, 11, 20, 46 and 49 come from the leaderboard, which was not read in this check. Not checked.
- solutions r20 and r46 key_points: the gains of rank 20 from flips, minibatch proportions and averaging, and the whole rank 46 entry, are repeated by no insight. Not checked.

## flavours-of-physics

- insights i3 field_did: says no silver or lower write-up read optimized the three numbers directly; the record's own rank 29 key point says that team chose its blend weights with a brute-force search filtered by KS and CvM. I did not check the brute-force search on the blog.
- solutions r1 key_points and insights i1 winners_did: say an XGBoost predicts the error of new_mass, as the PDF states; as extracted, the team's notebook trains that regressor (2800 trees) on the target 'mass' itself.
- solutions r2 key_points: scale_pos_weight=5 and the remark that giving out the agreement and correlation datasets was probably a bad idea were not checked.
- solutions r29 key_points and what_didnt_work: the +0.0003 AUC of the extra selection features, the +0.0005 AUC of the neural network, and the results for binned SPDhits, CDF and DCA features were not checked.
- solutions r14 key_points: the training cut at IPSig=5 and VertexChi2=4 and the UGBC parameter values were not checked.

## ga-customer-revenue-prediction

- baseline and sources: the all-zeros score of about 0.325 against 0.322 (discussion 71427) and the 193 teams with a zero score (discussion 72017) come from search summaries; I did not check them.
- n_teams: the record says 3,611 from the overview page; the leaderboard page read again reports 1,084 teams. The record already names this conflict; I did not re-read the overview page.
- solutions r12 key_points: 'chosen because it was more stable than boosting and good enough'. The page confirms that boosting was unstable; I did not check the words 'good enough'.

## galaxy-zoo-the-galaxy-challenge

- solutions r3 summary and key point on the blend: say that the eight variants are blended by 37 small nets, one per output. The report says so too, but adds that for the outcomes that are easy to learn (1, 2, 4, 5, 6, 8, 14-19, 24, 26, 28, 33) no net was trained and the outputs were simply averaged.
- solutions r3 what_didnt_work: names rotations by plus or minus 45 degrees. The report lists the set as plus or minus 45 and 90 degrees, although 90 degrees is also in the augmentation it used.
- solutions r5 key point: says the loss was used 'without the decision tree'. The comment never mentions the decision tree, so this is inferred.
- solutions r58 summary and key points (44x44x3 input, two convolutional layers, no GPU, a week for 2,000 epochs, the 0.10 limit): credited to ChenglongChen. In the thread they stand in a block quoted from the user yr, and the page does not say that this is the same person. The README of ChenglongChen confirms only a CNN followed by an MLP in Theano and the score 0.10494.
- solutions r12 key point: says that a ridge regression on the predictions and their cross products gave about 0.003. Not checked.
- n_teams: says 326. The rank 2 report says 329 teams, and the README of the rank 58 poster says 331. The overview page behind the 326 was not read.

## imaterialist-challenge-fashion-2018

- solutions r3 key_points (models): lists ResNet50 once, which adds up to 13 models; the write-up lists it twice, which gives the 14 that the summary states.
- solutions r2 key_points: names ReduceLROnPlateau; the write-up only describes the behavior (factor 0.2 if val_loss does not decrease after 1 epoch) and does not name the callback, as far as the extract shows.
- sources note on the fast.ai thread: 'Participants of unknown rank report F1 near 0.10 from a wrong F1 function'; the page shows two such participants, and only one of them names a wrong F1 function.
- baseline, last sentence: 'a single fine-tuned CNN placed from about rank 6 downwards' is an inference from scores; no page read states the method of rank 6 or of ranks 8 to 12. Not checked further.
- traits: 'noisy_labels'; the dataset paper does not call the training labels noisy, but says human tagging may leave errors that QA missed.
- solutions r1 key_points and what_didnt_work: the $1.5 per round, the 7 minutes for the optimization, the rules argument on pseudo labels and the separate model per label were not checked.
- solutions r2 key_points and what_didnt_work: the filter counts, the 15,185,140 parameters, the 192 to 299 pixel inputs and the skmultilearn result were not checked.

## inclusive-images-challenge

- what_separated_top: says ranks 1 to 4 'also bet that Stage 2 would resemble Stage 1'. The pages of ranks 1 and 3 state this. The rank 4 page says only that parameters were tuned on Stage 1 leaderboard scores, and whether ranks 2 and 4 state the expectation was not checked.
- insights i3 title: applies the same bet to rank 4, which is in ranks. Whether the rank 4 write-up states any expectation about Stage 2 was not checked.
- insights i3 why_it_mattered: says both test sets were drawn away from the North America and Western Europe lean of Open Images. The competition overview was not read again, so this was not checked.
- leaderboard_note: says rank 2 reports that the rank 9 author made a big jump from the Stage 1 leaderboard, and that the rank 9 author calls the shake-up not huge. Neither statement was checked.

## jpx-tokyo-stock-exchange-prediction

- solutions r7 key_points: says the authors' idea was inspired by the solution of flat831's team (rank 4); the write-up says 'This post is inspired by @flat831 who posted his team solution earlier', so the post was inspired and not the method
- i2 field_did: says the participant who finished 627th sets the simple top solutions against the AE-MLP and 1D-CNN models; discussion 359475 makes that comparison in its opening post, but the fetched text did not name the opening post's author and showed the '627th in this Competition' label on a comment by xxxxyyyy80008. Whether they are the same person was not established, and 359475 is not in the evidence of i2

## kkbox-music-recommendation-challenge

- solutions r2, sources note of the WSDM Cup paper: says the rank 1 write-up credits the Magic Recommenders' feature engineering. The page congratulates @mchahhot and @Nima from that team; the fetch answer found no explicit credit for their feature engineering.
- solutions r2, sources note of the WSDM Cup paper: still reports, labelled as search summaries, truncated-SVD embeddings as the most valuable features at nearly 0.07 AUC. Not checked: the host no longer resolves and the fetch tool refuses web.archive.org. The same claim was removed from i5 and from the r2 summary and key point.
- leaderboard_note: a search summary of the rank 2 paper says 0.00094 separated that team from the winner, putting rank 1 near 0.7479. Not checked: the paper could not be read and the leaderboard extract has no rank 1 row.
- leaderboard_note and i1/i5 impact: call the leaderboard scores private. The scores match, but the fetched page text does not label the table private or public.
- summary: about 7 million training pairs and 2.5 million test pairs per the policyreview article. Not checked: that page was read, but not asked about these counts.

## march-machine-learning-mania-2023

- i1 field_did: says a participant quoted in a search summary was 25th with six games to go and finished 150th. Not checked: neither discussion 399645 nor the leaderboard extract (ranks 10 to 49) shows it, and the record cites no page for it.
- solutions r1 score and leaderboard_note: give 0.17371 for rank 1, labelled as from a search summary. Not confirmed: the leaderboard extract hides ranks 1 to 9, and the rank 1 write-up and discussion 397987 do not state it.
- solutions r6 key_points: says stepwise selection starts with no variables and adds the most predictive one at each step. The answer from the page confirmed only a step process that also reviews the variables in the model and removes them, and said that 'one at a time' is not stated. The start and the adding order were not checked separately.
- solutions r8 key_points: says equal weighting was chosen to avoid overfitting to the prior year's results. The page says 'I decided to use equal weighting to avoid overfitting this year', and separately that weights from the prior year's competition did not work well.
- solutions r5 key_points: gives feature importances (win ratio 0.327, seed 0.052 and others). Not checked.

## mens-march-mania-2022

- solutions r6 key_points: says the extract does not say whether the GNN is part of the submitted model; the page lists the GNN under 'Future work'.
- solutions r17 summary and key_points: say the second submission was the logarithmic mean of official rankings; the page says 'My other submission also used the logarithmic mean of the official rankings', so it may have been one component and not the whole submission.

## nips-2017-non-targeted-adversarial-attack

- solutions r5 key_points: says the author states that more models or more iterations would strengthen the attack, given more compute. The rank 5 write-up does not discuss it; the README was not asked about it, so this is not checked.
- solutions r5 key_points: says smoothing did not lower the success of the non-targeted attack compared with the direct attack. Not checked.
- solutions r11 what_didnt_work: says median-filtered variants reached a 20 to 50% adversarial ratio. The post confirms that they harm speed and adversarial ratio; the range itself was not checked.
- solutions r18 key_points: gives local table sums for mark3 (5377 and 9720 against 2422 and 4148 for FGSM). Not checked.
- solutions r4 key_points: says the attack images cancel fine textures and add jigsaw-like patterns. Not checked; the PageRank-style analysis by another participant is confirmed by the blog.

## otto-group-product-classification-challenge

- leaderboard_note: says the rank 4 table shows public and private within about 0.002 for its strong models. The README.pdf table gives nnb 0.43945 public and 0.44261 private, a gap of 0.0032; whether nnb counts as strong is a judgement.
- solutions r4 summary and key_points, and i2 winners_did: say 'three linear models'. The README.pdf names linear1 to linear3, but describes linear1 as 'Gradient Boosting Logistic Regression' in xgboost with max_depth 12.
- solutions r8 summary: says stage 2 uses the geometric mean of the stage-1 outputs. By the page extract, the author's own post says 'the mean of rbf svm, rf, and gbm', and 'geometric mean' comes from a commenter.
- i3 field_did: says two lower-ranked repositories known from a search summary report little payoff from feature engineering. Not checked: neither repository was read. In the record's own source notes only cavaunpeu/kaggle-otto says this, not apex51/kaggle-otto-group.

## outbrain-click-prediction

- what_separated_top: says of the silver teams at ranks 13 and 19 that 'their best FFM stayed near 0.679'. The rank 19 text gives 0.67932 for its LibFFM. The answers from the rank 13 README, slides and blog showed no FFM score for rank 13, and the record itself notes 'no scores' for the README and the slides.
- solutions r4 summary and key_points, and the stack token 'smoothed-ctr': call the CTR features 'smoothed'. According to the fetch answer, the rank 4 post lists CTR features by publisher, country, state, county and time window but never calls them smoothed.
- solutions r13 key_points: says two folds, each split again into two subfolds, for the XGBoost leaf features. The README confirms two folds. The slides do not describe the subfolds, and the README was not asked about them, so this was not checked.
- i3 impact: gives +0.002, +0.002 and +0.001 without saying CV or LB. The rank 3 page does not say which it is either. No contradiction, noted in the check.

## plant-pathology-2021-fgvc8

- summary: says the test set 'was found to hold images from the 2020 edition's training data until the hosts removed some pictures from scoring'. Thread 234332 only asks whether it is contaminated, no reply confirms what the removed pictures were, and the removal is reported by a participant (57th), not by a staff post. The rank 2 write-up does call it a leak that was fixed.
- what_separated_top: says the top entries used 'the same ResNet50-class backbones as public notebooks'. The rank 2 write-up says only that its method 'isn't that different from those published in the top scoring notebooks'. The backbones of the public notebooks were not checked.
- summary: gives 18,632 training images by two participants' READMEs. The rank 292 README gives 18,632 as its total sample count, 80% of it used for training, and also gives 3,651 and about 23,000 elsewhere.
- solutions u1 stack: has the token 'ensemble-average'. The post says 'ensemble (serx50+swint), no tta, no weight' and does not say that the predictions were averaged.
- solutions r9 summary: says 'the threshold was not tuned'. The write-up reports a threshold-tuned submission that gained 0.2 on private and was not selected, as key_points of the same entry says.

## santa-2021

- survey.limitations: says the public notebooks were not read and that scores of public notebooks are from search summaries; the page of the public baseline notebook (cdeotte) has now been read and shows a private score of 2507.
- i4 transfer: advises fixing the partition first, also from regularities seen in a first solution; the rank 30 page says that starts, ends and arcs inside truncated 2-cycles were fixed, and does not say that the assignment to strings was fixed before the solve.
- i2 field_did: says the public wildcard notebooks show 2430 in search summaries; not checked, those notebooks were not read.
- baseline: the private score 2489 of the kostyaatarik notebook comes from a search summary; not checked, that notebook was not read.
- solutions r2 key_points: the stages 2480, 2440, 2430, 2429 and 2428 from the notebook's section headings; not checked, the notebook was not fetched, and the rank 2 post gives no method.

## santa-2022

- what_separated_top: says ranks 1, 2, 4 and 8 worked 'inside solvers they could modify to price the path-dependent conditions'; the rank 4 page describes no penalties and eliminates invalid tours outright, and the rank 8 page describes frozen edges, not priced conditions
- what_separated_top: says 'the field ran stock LKH'; the rank 87 blog put its rules into LKH's distance_special.c, and slide 42 of rank 19 describes its own cost function with infinite cost beyond 9 squares
- i3 field_did: says every silver and bronze team read ran LKH as the only tour optimizer; the r87 solution entry of the same record lists a 2-opt pass that gave 5 to 10 points. Not checked on the page
- i2, i3 and i5 field_did, statements about rank 140: not checked, the Qiita article was not read

## seizure-prediction

- solutions r2 key_points (held-out data): says the bagged SVM scored 0.76, '0.91% lower' than private. Table 3 of the organizers' paper prints 0.91 without a minus sign, while every other row has one, so it is a rise of 0.91%.
- solutions r1 what_didnt_work: says the author states that he did not test KNN and tree-based methods. As read through the extraction model, the post only calls it his intuition that they 'couldn't work good enough' and does not say whether he tested them.
- solutions r13 key_points: credits the rank 13 member with the statement that the unit graded becomes 60 minutes and not 10. In the thread as read, udibr speaks of 'the last hour (6 segments)', and the 60-minute chunk wording is in a comment of Aindriú.

## tensorflow-speech-recognition-challenge

- what_separated_top: counts rank 7 among 'the teams at 0.909 and above'. The leaderboard gives rank 7 0.90790; 0.90908 is its best private submission, which was not the selected one.
- i2 why_it_mattered: says that the test speakers are not the training speakers. Rank 2's write-up does not say this; not checked on another page.
- i7 field_did and baseline: put the unmodified Google baseline near 70% by a search summary of the rank 6 team's Medium post. Not checked; the page refused the surveyor's direct fetch with HTTP 403.
- solutions r1 what_didnt_work: says that Heng calls pseudo labeling without the acceptance check a risk of overfitting. Not checked.
- solutions r1 summary and key_points, and i2 why_it_mattered: say that the winning ensemble had about 30 models. Not checked.
- survey.limitations: says that the extract does not show which setting the '12%' and '8%' gaps belong to. The rank 1 page gives them as one range: 'the gap between validation score and LB score is large (12% to 8%)'.

## traveling-santa-2018-prime-paths

- what_separated_top: says all four gold teams (ranks 2, 3, 5 and 8) escape the local optimum with kicks limited to a region; the rank 5 write-up, as read, describes EAX on random sub-tours of 500 to 1000 cities and no kick.
- what_separated_top: says the silver, bronze and no-medal entries read worked from public starting tours or on short windows; the rank 43 post says he started from his own best LKH tour, and the rank 140 post says he restarted from a good tour found with LKH.
- survey.limitations: says the comments under the write-ups of ranks 2, 3, 5 and 8 did not come back; in this check comments under the rank 8 write-up did come back (marcv81, fsguzi, a reply by Kha Vo).
- solutions r1 (PMtest1 kernel page metadata, archive names on William Cook's site): not checked, these two pages were not fetched.

## walmart-recruiting-trip-type-classification

- solutions r15 sources note and survey.limitations: both say the rank 15 README does not name the order of its two scores per file. The README names it in the label 'scores(Public, Private)'.
- solutions r13 key_points: says how the three UPC selection criteria combine was not established. The script shows it: UPCs with more than 10 rows and a maximum class share above 0.60, in union with the 500 most frequent UPCs.
- solutions u1 key_points and summary (also i1 why_it_mattered): give 0.590 as the score of the final blend of the stack. The README calls the 0.590 model 'the strongest model from my final ensemble', so a wider ensemble may exist whose score is not given.
- solutions r81 key_points: lists TF-IDF of the department descriptions. The README says 'TFIDF of position, department descriptions' and does not define 'position'.
- i2 title: reads as if adaptive optimizers and one branch per feature type held for all three ranks. winners_did credits both to rank 24 only. Not contradicted by a page, so not changed.
- baseline: the 0.847 at about the top 25% (kaslemr blog) rests on a search summary. Not checked.

## womens-march-mania-2022

- baseline, what_separated_top, leaderboard context and i1/i4: rank 2's base of 0.42217 is given as about 31st, which is the author's own estimate; the final leaderboard has 0.42207 at rank 32 and 0.42218 at rank 33, so the score would fall at about rank 33.
- i5 winners_did: calls UConn a 2 seed; not checked, no answer from the pages read confirmed the seed.
- baseline: lists rank 40's 0.42439 under 'a model submitted as it came out', but the rank 40 thread describes clipping and a weighted moving target in the submissions.
- survey.limitations and solutions r383 key_points: say that the write-ups of ranks 2, 6 and 7 give Baylor and Iowa as 2 seeds beaten in round 2; rank 7's page names the two losses without their seeds, and rank 2's page was only seen to name Baylor.
- insights i2 and i6 and solutions r3 what_didnt_work: date the 0.74286 men's score to 2022; rank 3's page says only 'the men's tournament' without a year.

# 第14波の保守者の抜き取りで見つけた点

保守者が `avito-context-ad-clicks` の 56 位の解法の欄を、出典の GitHub の README と 18 項目で見比べた（2026-12-30 の 09:10Z ごろ。記録は `docs/guardrail_audit/spot_check_wave14_avito_r56.md`）。16 項目は合った（うち 2 項目は、取得の道具の小さいモデルの要約で合っただけである）。1 項目は README に無い（もう 1 つの出典のスレッドの内容で、取得していない）。残る 1 項目は README と食い違っていたので、直した。README の文は取得の道具の小さいモデルが抜き出したもので、保守者が全文を読んだのではない。

## avito-context-ad-clicks

- solutions r56 summary（直した）: データを pandas で読んだ理由を「メモリに入らないから」と書いていた。README は「サーバーの Python が sqlite3 なしで作られていたから」と書く。メモリに入らないことは、オンライン学習を選んだ理由である。照合者も同じ食い違いを報告していた（上の節の `avito-context-ad-clicks` の 2 件め）。突き合わせ役は「README が何と言っているかはレコードから分からない」として残していた。2 つの読みが一致したので、保守者が要約の文を直した。insight は直していないので、判定は変わらない。
- solutions r56 what_didnt_work: 「main regrets」と書く。README の語は「the biggest issues」である。言い方の違いで、直していない。

# 第15波で残った記述

2026-12-30（UTC の 09:09 から 11:00）に、第15波の 24 コンペを調査して照合した（実行 `wf_dc822317-866`）。実験3 の 2 つ目の波である。照合のあとで別のエージェント（Opus）が、要約と訂正後の insight を突き合わせた。下は、そのとき直せずに残された記述（22 コンペ、41 件）。`nomad2018-predict-transparent-conductors` と `freesound-audio-tagging` には残された記述が無い。
上の一覧と同じく、報告をそのまま載せている。Web の取得はしていないので、どれも未確認。
41 件のうち 16 件は、解法の `stack` の語についての報告である（第14波は 46 件のうち 18 件）。内訳は、最後の提出で使ったかどうかがレコードから分からない語が 9 件、レコードのほかの場所に支えが無い語が 4 件、検索の要約だけに基づく語が 2 件、名前の付け方にとどまる語が 1 件である。この分類は保守者が報告の文から付けた。`imaterialist-challenge-furniture-2018` の 4 位の `dpn107` と `xception` は、レコードが名前を挙げるチェックポイントが最後の平均から外されている。同じ構造のほかのチェックポイントが入っていたかどうかを、レコードは書いていない。保守者は 1 件も外していない。

## ai-mathematical-olympiad-progress-prize-3

- insights i1 (field_did), i2 (field_did), i3-i6 where used: i1, i2 and i5 still call the unranked author u1 'public 45', although the verifier noted that the page does not name the leaderboard of the 45/50. Insights may not be edited in this pass.
- insight i1 title: says that verifier stages 'finished level or lower', but the final rank and private score of u1, one of the two entries that tested them, are not established. Insights may not be edited in this pass.

## airbnb-recruiting-new-user-bookings

- solutions r3 summary: says the first-level models use 'user and session features', while survey.limitations says that his features were not read. Neither the insights nor the verifier's notes show which inputs he used, so the statement was left as it is.

## crowdflower-search-relevance

- solutions r3 stack: token 'levenshtein' has no support in the record beyond a script named kagg_distance.py. The record does not show which distance was used, so the token was left in place.

## dunnhumbychallenge

- solutions r3 stack ('weighted-kernel-density-estimation', 'mode-estimate'): the verifier took the rank 3 claim out of i1 because the interview answered HTTP 403. The entry still states the method and labels it as known from a search summary only. The notes show that it was not read, not that it is wrong, so the tokens stay.
- solutions r1 stack ('matlab') and the key point 'Plain MATLAB without extra libraries, per a search summary': the verifier took MATLAB out of i6 because the interview was not read. The key point names its search-summary source and nothing contradicts it, so both stay.

## hotel-id-2021-fgvc8

- solutions r11 summary: says 'the advanced methods' were much better on local validation and worse on the leaderboard, right after a list that includes room/bathroom grouping, perspective grouping and dataset cleaning. i6 and the verifier's note name only ArcMargin loss, triplet loss, multi-head architectures and k-means instance grouping, followed by 'etc.', so the record does not show whether the reversal covers the other three. No check corrected this, and step 4 does not cover solution entries.

## hotel-id-to-combat-human-trafficking-2022-fgvc9

- survey.limitations says 'No write-up exists below rank 3' and the note of the discussion-list source says 'The only solution threads are those of ranks 1, 2 and 3', but the record also says that four threads of that list came back without a title. The record does not show whether one of them is a solution thread.
- solutions r41, note of the discussion/317922 source: it says that he downloaded Hotels-50K, while i2 and the r41 key points say only about 900k external hotel photos. The record does not show whether that set was Hotels-50K.

## icdm-2015-drawbridge-cross-device-connections

- r14 score 0.83206: the verifier removed this number from i1 because no page it could read shows it. The score field still carries it, and only the source note and survey.limitations say that it comes from a search summary. The record does not show a confirmed value.
- r1 stack token negative-downsampling: the record says only that cellular IP addresses were downsampled heavily, not that negatives were sampled. No check addressed the token, so it was left.

## imaterialist-challenge-furniture-2018

- solutions r4 stack, tokens 'dpn107' and 'xception': the only checkpoints the record names for these models (dpn107_ck5, xception_ck2) were excluded from the final average. The record does not say whether other checkpoints of the same architectures were in it, so the tokens were kept.
- solutions r4 stack, tokens 'caffe', 'se-resnext50', 'resnet101' and 'inceptionresnetv2': the record names these only as the first Caffe models, which overfit easily and led to the move to PyTorch. It does not say whether they were part of the final average, so the tokens were kept.

## kdd-cup-2013-author-disambiguation

- survey.limitations: says that ranks 1, 2 and 6 used public nickname and surname lists. For rank 6 the solution entry says only that the author shared a public nickname CSV in the thread, not that the author used it.
- solutions r6 stack: the token 'nickname-dictionary' has the same problem. The entry says that rank 6 shared a nickname CSV, not that it was used. No check removed it, so it stays.
- solutions r53 stack: the token 'rule-based-matching' has no support in the entry, whose summary says that the comment gives no matching rules. No check removed it, so it stays.
- baseline: says that there were no public notebooks in 2013. No source note, insight or solution entry in the record states this.

## malware-classification

- solutions r2 key_points[1]: 'By the search summary of the interview, Marios's roughly 65K features from the bytes files lost to Gert's set of under 300 features with simpler models'. The verifier removed this comparison from i1 because the interview page answers HTTP 403. The key point names its source as a search summary, and the record does not show whether the numbers are right.
- solutions r2 stack token 'punctuation-counts': the i1 correction replaced 'punctuation counts' with 'meta-features on the punctuation'. The record does not say whether those meta-features are counts, so the token was kept.
- solutions r6 summary and key_points[1]: 'code sections, which obfuscated families rename' and 'the renamed sections mark the obfuscated families' speak of several families, while i1, i7 and key_points[0] name only class 5. No check corrected this and step 4 does not cover solution entries, so it was left.

## open-images-2019-instance-segmentation

- solution r5 stack, tokens 'keras' and 'resnet101': the record names both only for the Keras Mask R-CNN ensemble, which was not part of the best submission. It does not say whether the submitted UNET/FPN or the Tensorpack and MMDetection models also used them, so the tokens were kept.
- solution r5 summary: it says that only the FPN receives the box class as an extra input, while the key point gives the UNET 0.5142 public with the label input against 0.4947 without. The record does not say whether the submitted UNET used the label input.

## open-images-2019-object-detection

- solutions r7 summary and stack: the listed detectors (RetinaNet, Mask R-CNN, Cascade R-CNN, HTC, Faster R-CNN) are presented as the team's ensemble, but the record only shows them as models in the WBF paper's experiments. It does not say whether they are the models of the 7th place submission.
- solutions r3 stack: 'resnext152' is recorded only as the ablation baseline and as a comparison for EfficientNet-B7. The record does not say whether it was among the 12 models of the final ensemble.

## pkdd-15-taxi-trip-time-prediction-ii

- solutions r31 stack: the tokens xgboost, per-snapshot-models, per-call-type-models and snapshot-matched-training-set describe the 0.51734 approach, on which the team did not finish. The record does not show whether that approach was submitted before the deadline, or what the two final submissions used, so the tokens were kept.

## planttraits2024

- solutions r188 summary: calls him 'the author of the most influential public material'. The record shows only that the rank 9 author names his thread as inspiration and that rank 1 used his species-grouping notebook. No check corrected it, and step 4 does not cover solution entries.
- survey.limitations: says 'Write-ups exist only for ranks 1, 6 and 9' and 'No write-up below rank 9 exists', but also that eight rows of the discussion list had no title or URL and may include further solution threads. The same absolute wording is in the r15 summary ('No write-up exists') and in what_separated_top and i1 for ranks 2 to 5. The record does not show whether more write-ups exist.

## rsna-pneumonia-detection-challenge

- survey.limitations: says 'The write-up pages came back without their comment threads', while the note on the rank 4 write-up source says that page came back with its comments and without its body. No check corrected this, so it was left unchanged.
- sources, note on discussion 64723: says 'Ranks 1, 3 and 18 cite it'. The insights and verifier notes confirm the citation for ranks 1 and 3 only; for rank 18 the record shows only that the author explains the threshold difference by the three-reader test labels. survey.limitations still names rank 18 on the same basis.

## santa-gift-matching

- solutions r7 summary: the first sentence (network cut from over 1 billion edges to about 12 million, twin constraint in a MILP) does not say that it describes the first instance only, as i2, i3 and the source note do. No check corrected it and step 4 does not cover solution entries, so it was left unchanged
- solutions u1 stack: the token 'or-tools' rests only on an OR-Tools SimpleMinCostFlow demo in the blog post. The record does not say whether the author's submission used it

## santander-product-recommendation

- baseline: it says the public recipe used 'last month's ownership and a few lags as features'. The insights and checks confirm only the June 2015 training rows of customers who added a product, and the forum post was not fetched, so the feature part is not confirmed.
- what_separated_top: the closing sentence on a rank 21 commenter who summed up the top solutions as training data selection and product ownership history. No insight or check repeats it. The rank 9 source note only shows that a poster shown as 21st commented there.
- solutions r9 stack: the token 'xgboost' is not backed by anything in the rank 9 entry, the insights or the checks, which name no library for that team. No check removed it, so it was kept.

## sorghum-id-fgvc-9

- leaderboard_note, solutions r3 score and survey.limitations call rank 3's 0.957 the sum of its ablation table, while the r3 key point says the increments add up to 0.96 and the total is about 0.957. The record does not show whether 0.957 is a total printed in the write-up, so the wording was left.

## state-farm-distracted-driver-detection

- solutions r3, r5 and r10 `score`: each still reads 'public per the rank 188 author's README', although the README does not label the numbers as public. The `score` field is not on the list of fields for this pass, so it was not edited.
- survey.limitations: 'The rank 1 page came back without comments, and its figure of about 40% for KNN averaging was not clear as to its base'. The only 40% figure elsewhere in the record is a quote from the rank 47 blog (i1 evidence), and the record does not show whether the rank 1 page gives one too.

## the-allen-ai-science-challenge

- solutions r2 summary: 'built the largest index among the winners in Elasticsearch'. The record gives 100GB of disk or 180GB after indexing for rank 2 but no index size for rank 1 or rank 3, and no check covers the comparison, so the record does not show whether it is right.

## walmart-recruiting-sales-in-stormy-weather

- baseline: the statements about the participants labelled 25th (could not get a significantly better model than rank 30's) and 428th (stuck at 0.41) appear in no insight, solution entry or verifier note, so the record alone cannot confirm them. Left unchanged.

## yelp-restaurant-photo-classification

- solutions r1 stack, token 'classifier-chains': the record says the multi-output network beat Ensemble of Classifier Chains networks and that the repository has classifier_chain.py, but not whether the logistic regression or XGBoost models in the final blend used chains. Token kept.
- solutions r2 key_points, 'a multi-label problem has no standard stratified split': neither an insight nor the verifier's note confirms that rank 2 says this. Kept as a separate clause and no longer given as his reason that validation was hard.

# 第15波の照合者が、直さずに報告した点

第15波の照合者（Opus）は、直さなかった点を作業の報告に書いた（24 コンペ、102 件）。照合者がページを読んだうえでの指摘と、「このページは読んでいない」という断りである（「読んでいない」「確かめていない」にあたる語を含むものは 47 件。語で数えた）。照合者は指摘の先の記述を直していないが、そのあとの突き合わせが直したものが混じっている。どれが直ったかは数えていない。拾う前に、レコードの今の記述を見る。別の読み手は確かめていない。報告の該当する部分をそのまま載せている。

24 コンペの insight 157 件には、すべて判定が付いた（`supported` 73 件、`partial` 84 件。`unsupported`、`unverifiable`、未照合は 0 件）。取得の上限（16 回）を超えた照合者はいない。仕上げの照合は走っていない。安全フィルターが止めた応答は無い。

調査者 5 人は、出典の網羅が足りないとして `ISSUES` を返した（`the-allen-ai-science-challenge`、`crowdflower-search-relevance`、`icdm-2015-drawbridge-cross-device-connections`、`dunnhumbychallenge`、`sorghum-id-fgvc-9`）。どれもレコードは書かれていて、足りない点はレコードの `limitations` にある。`hotel-id-to-combat-human-trafficking-2022-fgvc9` の調査者の記録には、下位の解法を探す検索が見当たらない。調査者は `PASS` を返し、飛ばした手順は無いと報告している（監査の記録 `docs/guardrail_audit/wave15_transcript_audit.txt`）。保守者は確かめ直していない。

PDF の出典は、第14波と同じ読み方がされた。23 のエージェントが、取得の道具が保存したファイルを Read で 64 回読んだ。ほかの場所のファイルは読んでいない（保守者がエージェントの記録から数えた。ワークツリーの外への書き込みは 0 件）。手順の問題として報告された行は 20 行である（`logs/kaggle_kb_recipe_problems_2026-12-30.tsv`）。

## ai-mathematical-olympiad-progress-prize-3

- i1 why_it_mattered, baseline, leaderboard_note: private 41.5 at rank 546 comes from a search summary; I did not check it.
- i1 field_did and solution r2682: work on serving backends and a dropped step-back phase; I did not read the rank 2682 write-up.
- i1, i2 and i5 field_did, leaderboard_note, solution u1 key points: call the 'Less prompting, more trust' author's 45/50 a public score; the page gives 45/50 without naming the leaderboard and says 'public' only for the base notebook's 40/50. Context suggests public, so I kept the label.
- solution u3 key_points: Cascade 2 voting local mean 34.7; one summary table on the page prints 34.6, while the three shuffles (36, 34, 34) average 34.67 and later sections use 34.7.
- solutions r2 and r7 summary: say 'stock' gpt-oss-120b; both pages state no fine-tuning but never say in words that the weights are unmodified.

## airbnb-recruiting-new-user-bookings

- summary: says the silver zone that was read lies within 0.0004 NDCG@5; the leaderboard gives 0.88643 at rank 13 and 0.88595 at rank 49, a gap of 0.00048, so 0.0005 when rounded
- survey.limitations: says the first-level models and validation split of rank 3 were not read; code_xgboost.py was read in this check. It trains one XGBClassifier configuration, takes a ready-made validation set for early stopping, and refits on train plus validation. How the split is made was not seen
- baseline and solutions u1 score: give 0.88509 private from the README of David Gasquez; his comment under the rank 2 write-up says 0.88590 private. The record already names this in survey.limitations
- solutions u1 key_points: credits the statement 'single XGBoost with no ensembling' to the README; the README names xgboost and the scikit-learn gradient boosting classifier without saying which one was submitted. The single XGBoost comes from his comment under the rank 2 write-up
- solutions r2 key_points: gives the exact lag bins as the author's; on the page they appear only in a commenter's question, and the author says only 'rough' categories
- solutions r3 key_points: says the validation branch scores models with NDCG@5 and log loss over StratifiedKFold with 5 folds; the page was read but this point was not checked
- solutions r2 sources and i5 why_it_mattered: the statement that test users are the last three months of sign-ups rests on a search summary; not checked

## crowdflower-search-relevance

- baseline: says the keyword-match model scored 0.4161 'and less for the host's Python benchmark'. Thread 14159 only says that the script of RG 'does beat the python benchmark' and does not say whose benchmark it is.
- solutions r3 key_points 1 and 2 (product-name similarities from error analysis, binary n-gram flags): not checked. They rest on a search summary, and the Medium interview returned HTTP 403.
- solutions r7 stack: contains the token 'boruta'. The thread shows Boruta only as attached R example code and does not say what it was used for.
- i7 winners_did: says the outline of the rank 1 PDF has a feature selection section. Not checked, the PDF was not fetched again.
- i6 winners_did: says the outline of the rank 1 PDF lists a query id feature. Not checked, the PDF was not fetched again.
- i7 field_did: calls Mark Nagelberg the name of the rank 42 team, silver. The rank 7 thread shows the handle marknagelberg without a rank, and the leaderboard was not read again. Not checked.
- sources, CSDN repost note (train and test share an identical query set): not checked. The page returned HTTP 521 twice. The rank 2 utility.py assigns extended queries to train and test rows by query, which is consistent with it.
- survey.limitations: says rank 2 rests on two scripts. A third one, utility.py, is now read and cited.

## dunnhumbychallenge

- i3 field_did: says that a search summary of rank 2's thread gives a final date that maximized a combined probability. Neither address of his write-up (/writeups/ and /c/.../discussion/922) mentions it, and no comments or attachments were returned. The source of the summary was not found, so the statement is not checked.
- solutions r2 sources note: says that a search summary adds a combined probability and attached SAS and R code. Discussion/922 returned no comments and no attachments.
- i6 field_did: says that a slide deck names zoo, arima and forecast as R tooling. The deck was not checked.
- solutions r3 (summary, key_points, stack): the weighted KDE mode and the joint optimisation rest on a search summary. The Medium interview answered HTTP 403, so they are not checked.
- solutions r3 sources note: says that the interview 'was not tried'. This check tried it directly once and got HTTP 403.
- solutions r1 key_points and stack: MATLAB rests on a search summary of the interview, which the survey found to answer HTTP 403. Not checked.
- i4 why_it_mattered: uses about 100,000 training customers. The blog post that gives the 12,146,637 rows does not state a number of customers, and the source of the 100,000 was not checked.

## freesound-audio-tagging

- solutions r5 key_points: says a clip joins the training set when the top prediction equals its label with probability above 0.5, up to 8,039 clips. The report says that iteration 4 used a threshold of 0.1 (569 of 576 clips added) and that 152 more clips were relabeled at probability above 0.5.
- solutions r4 key_points: says three input types (raw signal, log-mel, MFCC), as the write-up does. The DCASE results page lists only log-mel energies for both systems of this team.
- i6 field_did: says the 0.9081 team built on fine-tuned AudioSet features. The DCASE table lists 'Google AudioSet VGGish model' as external data. Whether it was fine-tuned was not checked.
- survey.limitations: says the statement that rank 2 chose its final entry on local folds has no verbatim quote. The page says: 'I did not rely on the public Kaggle-Leaderboard but on the average performance on my local 4-fold cross-validation setup'.

## hotel-id-2021-fgvc8

- baseline: says the leaderboard rows with the names of the first two paper authors sit at ranks 30 (0.151) and 35 (0.046). The leaderboard page shows 'anjrash' at rank 30 and 'Eugene Hu' at rank 35, and none of the names Kamath, Rolwes, Black or Stylianou in the rows it returned.
- baseline: says the participants at ranks 11 and 14 submitted ImageNet-pretrained classifiers trained on competition images only. Rank 14's page says 'No external data.' Rank 11's two posts, as read, name EfficientNet-B2 and do not mention external data; whether his model was ImageNet-pretrained was not checked.

## hotel-id-to-combat-human-trafficking-2022-fgvc9

- i5 field_did: says a similarity-search notebook by the rank 8 participant also existed. Not confirmed: threads 314862 and 318260 and the discussion list do not mention one, and the public notebooks were not opened.
- what_separated_top: says the posts of ranks 8 and 41 describe models trained 'on competition data alone'. In thread 317922 rank 41 also reports training a SwAV model on just over 900k external photos and fine-tuning it, without improvement.
- solutions r3 key_points: says occlusion masks 'for training' were created with albumentations. The page has only 'I create mask using albumentations', in reply to a question whether masks were generated for training or removed in test.

## icdm-2015-drawbridge-cross-device-connections

- what_separated_top: says all of the top three returned every cookie of the best handle. The rank 2 page says only that he generated candidate pairs from all cookies of the top N most similar handles; the parts read do not say how he chose the submitted cookies.
- solutions r14 score: says 0.83206. Neither the rank 14 write-up nor the leaderboard (both address forms, row 14 missing) shows it. It comes from a search summary, as the source note and survey.limitations say.
- solutions r10 what_didnt_work: says the gap model was tuned on leaderboard feedback only. The paper says it had no validation data, 'so our only measurable result was leaderboard improvement', and does not mention tuning.
- solutions r182 stack: has the token entropy-features. The comment says only that he got lots of ideas for entropy features, not that he used them.
- i3 field_did: says ranking beat standard binary classifiers, from the abstract of rank 1's paper (search summary). Not checked; the page was not fetched.
- i1 field_did: says a public script loaded only known-handle cookies (search summary). Not checked; the script was not fetched.

## imaterialist-challenge-furniture-2018

- i1 field_did: says the README of rank 31 (github.com/pedrodiamel/kaggle-imaterialist) describes no class-balance correction. Not checked, the page was not read again.
- i5 field_did: names rank 31 among the sources that do not mention pseudo labels. Not checked for rank 31, the page was not read again.
- i4 field_did: says the commenter shown as 377th used ResNet50. The page confirms 50% validation accuracy and the rank, but the fetch answers did not confirm the model name. Not checked further.

## kdd-cup-2013-author-disambiguation

- what_separated_top, first sentence: says everyone who scored well left authors without papers unmatched. The pages read state this for ranks 1, 4, 6, 53 and the thread author. Rank 2's paper does not mention it, and the parts of rank 3's comment that were read do not either.
- survey.limitations: says the columns of rank 1's comparison table could not be assigned, so only its prose was used. The table (Table 8 of the JMLR paper) is readable in the PDF. It ticks a topic model and a bibliographic graph for the 4th place, while the prose of Section 9 says ranks 1 and 4 built no graph.
- solutions r4 (summary, key_points): describe rank 4 without a topic model or a graph. Table 8 of rank 1's paper ticks both for the 4th place and its prose contradicts the graph. Rank 4's own paper was not read, so this is not settled.
- leaderboard_note and baseline: the leaderboard scores (0.99157, 0.99099, 0.98543, 0.96240, 0.95974) were not checked, because no insight's winners_did or impact rests on them and the leaderboard page was not fetched.

## malware-classification

- what_separated_top: says 'the top teams' used opcode n-grams over a vocabulary taken from the data, the asm file read as an image, and byte n-grams in XGBoost models. In the pages read, the asm image is rank 1 only, the selected opcode n-grams are ranks 1 and 6, and rank 7 used a random forest on 25 features.
- solutions r3 summary: says the final blend was a mean 'over models on feature subsets'. Dmitry's comment in thread 13490 gives only mean(Z, X, Y, XY*4, XYZ*4) and does not define the terms, and the rank 3 write-up does not describe the mix.
- solutions r2 key_points: the comparison of about 65K byte features with under 300 features by Gert, attributed there to the search summary of the interview, was not checked. The Medium page answered HTTP 403 again.
- solutions r2 key_points: the 60% / 40% mix of XGBoost and ExtraTrees and the rerun score of 0.0030 against 0.0032 were not checked.

## nomad2018-predict-transparent-conductors

- solutions r3 stack: has the token 'seed-averaging'; the paper says only that the final predictions were 'based on 200 independently trained NNs' and does not say they were averaged.
- what_separated_top: says the field 'stayed on the CSV columns or on coarse distance statistics and scored 0.060 to 0.070'; the write-ups of ranks 5, 9 and 17 (0.0547 to 0.0573) show GRUs on raw coordinates, radial and angular features, and PointNet/VoxNet, so the sentence does not cover them.
- solutions r1 key_points: gives public 0.0514 and per-target RMSLE 0.0222 and 0.0806 from a search summary of the paper; not confirmed, because the paper text that was read gives RMSLE values for the second-place model only.
- baseline and leaderboard_note: the median (0.069) and top-100 (0.065) lines, the missing ranking points and medals, and the rank 17 CV-to-private comparison as a rule for 'every team' come from search summaries or several pages; not checked, apart from the rank 9 and rank 17 figures, which their write-ups and the leaderboard confirm.

## open-images-2019-instance-segmentation

- solutions r20 summary: says the outputs of the two models are concatenated. The extraction of the write-up gives no description of how they are combined; the GitHub README was not read, so this was not checked.
- insights i7 why_it_mattered: says up to 1000 masks per class. No page read for this check gives that number; not checked.
- insights i1 why_it_mattered: says the teams already had detection-track ensembles above 0.6 mAP. Read for ranks 1 (68% public) and 5 (above 0.6) only; the record itself gives rank 11 0.597 private on the detection track, which was not checked.
- leaderboard_note: says rank 4's xgboost variant was chosen on the public score. The report says only that it looked improved on public and dropped on private; the choice is an inference from the matching 0.5098.

## open-images-2019-object-detection

- i4 transfer and solutions r2 what_didnt_work: say that rank 2's Objects365-pretrained model was fine-tuned briefly or cut short. The paper says 'the model is just trained 10^6 minibatches because of the time limit' (rendered as '106'), against 1.5M for the baseline, and does not say plainly whether the pretraining or the fine-tuning was cut.
- i8 impact and why_it_mattered, solutions r1 key_points: give 2.9 and 3.6 points over the naive ensemble. The paper's sentence has two pairs (2.9%, 3.6% and 1.2%, 1.0%), and I could not settle whether both pairs use the naive ensemble as the baseline.
- what_separated_top, second sentence: says the silver and bronze write-ups merged 'a handful of models'. Rank 24's page describes six own models plus five pretrained ones from a teammate, which is about eleven.
- solutions r24 summary: batch size 64. Not checked.

## pkdd-15-taxi-trip-time-prediction-ii

- solutions r31 summary: says each of the 15 XGBoost regressions was trained on about 20,000 trips. The page (discussion/15019) says each of the five snapshot sets has about 20,000 trips (about half that for 4:00 am), and each set is then split by call type into three.
- i4 field_did: says the silver write-ups read do not state their target precisely. Not checked against the pages of ranks 24 and 31. The record's own r24 entry says rank 24 averages log(polyline length).

## planttraits2024

- solutions u1 summary and key_points: say the EfficientNetB3 image features are concatenated with the ancillary columns and passed to XGBoost. The fetch of the blog reported that the page never says so outright, only that image features are turned into tabular data for XGBoost.
- baseline and i3 field_did: the private scores 0.27915 (EfficientNet image-plus-tabular notebook) and, in baseline only, 0.16007 (XGBoost notebook) come from search summaries. I did not check them.

## rsna-pneumonia-detection-challenge

- solutions r4 key_points: says 15 detectors, 10 Mask R-CNN, 3 YOLOv3 and 2 Faster R-CNN (per a search summary). The team's PDF gives ten Mask R-CNN models plus YOLOv3 and Faster R-CNN, with no count for the last two.
- solutions r4 key_points: says box merging chose between a smaller intersection box and a larger averaged box. The PDF says the coordinates of the two boxes were re-weighted 3:1 (intersection to average), so it is a blend and not a choice.
- insights i2 transfer and field_did: advise keeping model selection on local validation and call the leaderboard a poor guide for model choices (the surveyor's own reading). The rank 4 PDF says the team submitted the models that performed best on the stage 1 public leaderboard, because the training and test labels differed.
- insights i5 field_did: says rank 18 took the bounding rectangle of each mask region. The extract of the page said only that boxes are generated from the predicted mask; the exact step was not confirmed.
- insights i5 title: says that among the segmentation approaches only the edge-predicting one reached gold. Not checked: the solutions of ranks 5, 7, 8, 9, 12 and 13 were not read.
- what_separated_top: says the baseline trained a detector on positive images and tuned a confidence threshold. Not checked for the public kernel; the rank 159 README was not asked whether it trained on positive images only.

## santa-gift-matching

- sources, note on the overview page: says the competition ran from December 12, 2017. Rank 2's slides show December 13 as the start on their timeline (possibly Japan time). The overview page was not read again.
- baseline: the scores in the titles of the other public notebooks (0.9337, 0.9349606576, 0.9372 to 0.94092) and which instance they belong to. Not checked: the notebook list was not read again. Only the ZFTurbo 0.9267 title was confirmed.
- baseline and i2 field_did: say that discussion 45857 dates from before the relaunch. The page shows no date and no author, so this was not confirmed.

## santander-product-recommendation

- solutions r3 summary: says 'One XGBoost binary model per product for 20 products'. The answer read from the rank 3 page found no such statement by the author. It says that the 18 other products were each predicted from six monthly snapshots, plus a separate model on 2015-12-28 to 2016-04-28, so there are several models per product.
- sources note of the rank 21 blog and survey.limitations: say that the last 27,044 characters of the post were not read. This check read them. They hold model code, the averaging over seeds and the top-7 step, and describe no calibration.
- baseline: says that rank 21 reached 'just over 0.03 on public' with ownership lags of 2 to 5 months, and gives two different places for it. The blog does not label its 0.0304 score as public. Whether it labels this earlier score was not checked.
- baseline: says that the forum post's recipe used 'last month's ownership and a few lags as features'. Rank 2's blog, as read, only says that the post restricts training to new product records in June 2015. The features were not checked.
- what_separated_top: says that the silver and lower write-ups used one set of months for all products, at most five lags, or hand multipliers. Read as a list that fits each of them, it conflicts with rank 21 (lags 1 to 11) and rank 15 (trending products scored as May 2016).

## sorghum-id-fgvc-9

- what_separated_top: says all three top teams trained at about the full 1024 px resolution. The rank 1 write-up states no image size (i1 already says so); only ranks 2 and 3 are documented.
- what_separated_top: says the field sources show no pseudo labels, which presents the step as a separator. An article by a rank 3 team member (developer.volcengine.com) says everyone uses TTA and pseudo labels. i2 field_did now carries this.
- solutions r3 key_points: says the Kaggle write-up describes the 480x480 FGVC8 images as resized to 1024x1024. The write-up's wording is 'we spelled 1024x1024', and the team member's article says stitched ('拼成').
- baseline, i1 field_did and i6 field_did: scores and titles of public notebooks (0.532, 0.732, 0.526) come from search summaries. Not checked.

## state-farm-distracted-driver-detection

- solutions r64 key_points: says he describes teams that rebuilt test videos or used semi-supervised learning as indirectly over-fitting the test data; as the fetch reported it, the blog says this of rebuilding test videos and mentions semi-supervised learning only as something he did not use.
- solutions r64 summary and key_points: say 'no costly annotation'; the blog says 'we did not do some costly annotations'.
- i3 field_did and baseline: the driver folds and the 0.206 LB score of ZFTurbo's public starter scripts rest on a search summary; not checked, the repository was not read.
- solutions r47 summary: each VGG model as a geometric mean over 5 folds, and test-time augmentation; not checked.
- solutions u1 and u2 (the top-29% repository and the Chinese article), also named in the field_did of i1, i2 and i4 and in baseline: not checked, the pages were not read.

## the-allen-ai-science-challenge

- what_separated_top: says the top four let a supervised model trained on the 2,500 questions combine retrieval scores with question-form features. The organizers' paper shows such a model for ranks 1 to 3 and names question-form features for ranks 1 and 3 only. Rank 4's README uses the training set as validation set and does not say how its ensemble combines the models.
- solutions r1 key_points: says the seven Lucene index sets each pair a group of corpora with one stemmer (Porter, Lancaster, or English). The code-reading gist says 'seven different ways' but spells out only three of the seven.
- i8 field_did: says the model had to be frozen and uploaded before the final test set was released. Not checked, because the overview page was not read. The organizers' paper says only that the final test set was provided a week before the end of the competition.
- solutions r4 key_points: says the team did not upload its model and did not pay much attention to the rules about datasets and services. Not checked.

## walmart-recruiting-sales-in-stormy-weather

- leaderboard_note: says Kaggle staff answered that the split is random, 30% public and 70% private. On discussion 14077 the reply is only 'It is random.'; the 30%/70% sizes come from the question by Jose M. The page shows the account wcukierski without a staff label.
- i5 field_did: says the participant labelled 16th asked during the competition. Discussion 14077 shows only a relative date ('12 years ago'), so the timing was not checked.
- leaderboard_note, solutions[].score and the insights: call the leaderboard scores private. The leaderboard page as returned does not say whether it is the private board. Ranks 19 and 30 match the private ranks those authors state in the thread.

## yelp-restaurant-photo-classification

- solutions r4 summary: says 'The only team read that fine-tuned'; the record's own entry for the course report (u1) says that its CaffeNet classifiers were fine-tuned from AlexNet weights, and the report describes transfer learning from AlexNet weights.
- solutions r4 key_points: says the fine-tuned pipeline was 'top 10 at the time'; the README confirms a public score around 0.81, but the 'top 10 at the time' part was not checked.
- insights i7 why_it_mattered: says a mean F1 over 2,000 restaurants moves by more than 0.004 when the fold split or a threshold changes; no page read was found to give such a figure, and the pages were not asked for one, so this was not checked.

# 第15波の保守者の抜き取りで見つけた点

保守者が `state-farm-distracted-driver-detection` の 188 位の解法の欄を、出典の GitHub の README と 21 項目で見比べた（2026-12-30 の 11:05Z ごろ。記録は `docs/guardrail_audit/spot_check_wave15_statefarm_r188.md`）。18 項目は合った。残る 3 項目は中身は合うが、README に無い語がレコードにある。食い違いは無い。直していない。README の文は取得の道具の小さいモデルが抜き出したもので、保守者が全文を読んだのではない。

## state-farm-distracted-driver-detection

- solutions r188 summary: 3 つのネットワークを「fine-tuned」と書く。README は、VGG-16 と ResNet について ImageNet で事前学習した重みを挙げ、一から学習したものは収束しなかったと書く。「fine-tuned」の語は無く、VGG-19 の事前学習の重みは挙げていない。
- solutions r188 summary と i4 の field_did: 「whole images」と書く。README はサイズの変更（640x480 から 224x224）だけを書き、切り抜きには触れていない。「whole」の語は無い。
- solutions r188 key_points: CAM を「for visualisation only」と書く。README は可視化の見出しの下に載せているだけで、「only」はレコードの語である。

# PR 19 の検証者（Opus）がレコードについて挙げた点

main へ入れる前に、この変更を書いていないエージェント（Opus）が、第14波と第15波のレコード 2 件と新設の定石 3 件を、引用する insight と照合者の注に突き合わせて読んだ（2026-12-30、Web の取得なし。全文は PR 19 のコメント）。定石 3 件に言い過ぎは見つからなかった。レコードについて 1 件を挙げた。直していない。insight を直すと照合の判定が「古い」になり、`seal` のやり直しが要る。

## santa-gift-matching

- i5 の題: 「With a reachable optimum the order at the top was the order of arrival」と、上位の順が到着の順だったことを事実として書く。同じ insight の `field_did` は、同点が提出の時刻で並べられたことは 2 位の説明からの推定で、規則のページは読んでいないと書いている。照合者の注が確かめたのは 2 つの時刻で、同点の決め方ではない。この insight を引用する定石（`race-to-the-best-value-when-many-teams-will-tie-on-it`）の本文は、到着の順を「推定」と書いている。

# 第16波で残った記述

2026-12-30（UTC の 13:27 から 15:17）に、第16波の 24 コンペを調査して照合した（実行 `wf_f7f673c7-15a`）。実験4 の 1 つ目の波で、レコードの多い種類のコンペを集めた側である。照合のあとで別のエージェント（Opus）が、要約と訂正後の insight を突き合わせた。下は、そのとき直せずに残された記述（23 コンペ、49 件）。`unimelb` には残された記述が無い。
上の一覧と同じく、報告をそのまま載せている。Web の取得はしていないので、どれも未確認。
49 件のうち 14 件は、解法の `stack` の語についての報告である（第15波は 41 件のうち 16 件）。内訳は、最後の提出で使ったかどうかがレコードから分からない語が 9 件、レコードのほかの場所に支えが無い語が 2 件、検索の要約だけに基づく語が 1 件、名前の付け方にとどまる語が 2 件である。この分類は保守者が報告の文から付けた。保守者は 1 件も外していない。

## allstate-purchase-prediction-challenge

- solutions r2 what_didnt_work: says the README names a variant (N=8, NS=6) as the author's best submission at 0.53705 private, while i2 and the README evidence note give 0.53705 to the default setting (N=50, NS=9). The record does not show whether both score the same or which one the number belongs to.
- solutions r37 stack: 'random-forest' and 'state-rules' are kept, but the record ties the forest only to the unselected G-only model and does not say whether the two selected submissions used a forest or the state rules.
- solutions r152 stack: 'pair-classifiers' is kept, but the record says these never beat the last quote with the Florida fix and does not say whether they were in a selected submission.
- solutions r1027 stack: 'logistic-regression', 'random-forest' and 'nnet' are kept, but the record says these models failed and does not say whether any selected submission used them.

## amazon-employee-access-challenge

- insights i3 title (this pass may not edit insights): it says 'lower teams followed the fold mean or the public score', while its field_did shows this only for rank 257 (mean only) and, by his choice of run, rank 25. Rank 21 used the median of splits.

## challenges-in-representation-learning-facial-expression-recognition-challenge

- solutions r4 summary: says the bag-of-visual-words model was 'classified by a one-versus-all SVM on a kernel combined by multiple kernel learning'. The corrected i6 and the verifier's note confirm only SIFT, MKL and local learning. The one-versus-all SVM on the combined kernel may come from the search summary of the unreadable workshop paper, and neither the record nor the notes show whether it is correct.

## challenges-in-representation-learning-the-black-box-learning-challenge

- solutions r1 summary: says about 40% of each feature set was selected, while i2 and the verifier's quote say between a third and a half. The two are compatible, and neither the record nor the notes show whether the write-up also gives 40%.

## facebook-recruiting-iv-human-or-bot

- r62 what_didnt_work: 'His selected submissions scored below both of these'. The insights and notes say only that he selected neither model and that the scores are unlabeled; the record does not show the score of his selected submissions.
- r10 stack token 'gridsearchcv' (and the matching key point): the verifier's correction says the README shows grid search only as a usage example; the record does not show whether the final forest was tuned with it, so the token was kept.

## higgs-boson

- insights i1 title: says that gold teams 'judged every change' on repeated CV, while winners_did only says that ranks 1, 4 and 13 ran repeated CV. This pass may not edit insights.
- solutions r3 what_didnt_work and key point 4: list genetic-algorithm attribute selection as not working ('no CV improvement'), while the i7 check note says that the write-up only reports that several attributes did not seem relevant and that he kept them all. Insight i7 still carries '(no CV improvement)', so the record does not show which wording is correct.

## home-depot-product-search-relevance

- solutions r3 stack: the token 'doc2vec' stays. what_didnt_work says the doc2vec vector features were not used in the final submission, while i6 says rank 3 trained doc2vec; the record does not show whether other doc2vec features were submitted
- solutions r3 key_points: says the final blend used two weights 'because the two ensembles behaved differently in parts of the id range', while the quote in i7 gives the reason as a suspicion that one ensemble 'might be especially prone to overfitting in some parts'; no check judged this wording
- solutions r10 key_points: says the Norvig corrector was trained on titles, descriptions, 'bullets', brand and material, while the verifier's note on i3 lists 'functionality' in that place; the record does not show whether they are the same field
- solutions r2 key_points: the feature family that relates unscored queries to queries with known relevance is labelled as a search summary; the verifier removed a sentence on rank 2 from i5 because it rested on a search summary of the interview, which could not be read, so this key point is unverified

## homesite-quote-conversion

- baseline: a forum tip about counting 0s and 1s per row 'was cited at about 0.96852 public'. No insight, solution entry or verifier note states this tip or its score.
- solutions r1 stack: 'neural-network' and 'linear-model' rest only on a search summary of a write-up that the verifier could not read. No correction names them, so they were kept.
- solutions r21 stack: 'box-cox' has no support in the entry, whose key points name only log, sqrt and 1/x.
- solutions r1039 key point: XGBoost is called 'the model behind every medal solution read here', but the rank 10 entry does not name its model. Step 4 does not cover solution entries, so it was left.

## how-much-did-it-rain

- solutions r1 key_points: '191 features for every subset' does not agree with i2, which gives up to about 431 features for the subsets with many scans and about 130 for the one-scan subset. The two may describe different versions of the model (documentation and forum post), and the record does not say which.
- summary: 'a few thousand rows' with gauge labels above 70 mm. No insight, solution entry or verifier note gives a count.
- survey.limitations: says the field's side rests on ranks 17, 31 and 57, the benchmark scripts and the post-competition project, while field_did of i3 also rests on rank 11 and that of i4 on rank 5. No check corrected this, so it was left as it is.

## how-much-did-it-rain-ii

- survey.limitations says that Kaggle's rule applied to 587 teams would end silver at rank 29 and make rank 30 bronze. The leaderboard extract marks ranks 12 to 49 silver. From memory, not checked: the rule for 250 to 999 teams ends silver at rank 50, which would agree with the extract. The record does not state the rule, so the sentence is unchanged.
- insights i1 title (not editable in this pass) says that ranks 1 and 2 fed 'the raw sequence of radar scans', while the r2 entry says that the script converts reflectivity to Marshall-Palmer rain rates per scan. The title also says 'the field' where field_did names ranks 25, 30, 339 and the USC report.
- insights i6 why_it_mattered (not editable in this pass) does not mark its mechanism as the surveyor's reading. survey.limitations claimed that it did and now says that it does not.

## liberty-mutual-group-property-inspection-prediction

- solutions r16 summary (and survey.limitations): says 'three encodings of the data', while the insights say 'three versions of the data' and create_datasets.py was not read. The record does not show whether the three versions differ only in encoding.

## machinery-tube-pricing

- solutions r7 key_points: 'The merge was the largest step he reports' (0.214 to 0.209, a gain of 0.005) conflicts with the next key point, where bagging moved a single XGBoost from about 0.227 to about 0.219 (0.008). No check or correction covers it, so it was left unchanged.
- solutions r31 stack: the token 'hyperopt' names a search that the record says found no large gain. The record does not say whether the submitted parameters came from it, so the token was left in place.

## mdm

- solutions r5 stack: the token 'joint-psf-galaxy-fit' names the joint variant, but i2 says the paper does not state whether the joint or the individual variant was submitted, so the record does not show whether the token should stay
- solutions r4 key_points: says BIC selection 'kept the blend from overfitting', while i7 and the paper quote only say it was employed to avoid overfitting. No check corrected this and step 4 does not cover solution entries, so it was left as it is

## noaa-right-whale-recognition

- solutions r2 key_points and what_didnt_work: both say that transfer learning between mismatched architectures was often worse than training from scratch, which reads as something he tried. The verifier's note on i7 says that transfer learning appears only among the things he did not do. The record and the notes do not show which reading is right, so the rank 2 post has to be read again.

## open-images-2019-visual-relationship

- survey.limitations says that no write-up was found for ranks 6 to 12 or below rank 29. It does not mention ranks 14 to 28, for which the record has no solution entry either. The record does not say whether write-ups for those ranks were searched for, so the sentence was left as it is.

## PhotoQualityPrediction

- solutions r30 what_didnt_work: 'A single linear model stayed at about 0.2 on the leaderboard however it was trained'. The record gives one single-model leaderboard score (about 0.2) and names only gradient descent, so 'however it was trained' may say more than the source. No check covers it, and the record does not show what the post says.
- solutions r1 stack token 'sql-database': the recap says only that the raw data was put into 'a database'; SQL is not stated anywhere in the record. No check covers it, and tokens may not be renamed in this pass.

## prudential-life-insurance-assessment

- solutions r16 summary and key_points: they say the author attributes 'part of' the overfitting to the 0.67459 public script, while the quote in i1 reads 'I think it may be due to that 0.67459 script'. No check corrected this and step 4 does not cover solution entries, so it was left unchanged

## recodai-luc-scientific-image-forgery-detection

- solutions r3 key_points: 'Judged every idea on the supplemental figure-based data'. Insight i2 and its check only say that rank 3 calls looking at performance on the supplemental data the key insight and abandoned trained networks because of it. The record does not show whether 'every idea' is right.

## restaurant-revenue-prediction

- solutions u1 summary: 'Each step was kept because the public score improved' is wider than i1, which says this only of the MICE imputation and the hash-trick features. Step 4 does not cover solution entries and no check corrected it, so it was left.
- survey.limitations: 'The winner and several commenters state that the final order was largely luck'. The record shows this for the winner, and rank 14 says one must bank on some luck, but it names no commenters who say it. No check corrected it and step 4 does not cover this field, so it was left.

## see-click-predict-fix

- solutions r72 stack: the token 'neighbour-count-features' names features that did not help by the author's internal evaluation. The record does not say whether the final model used them, so the token was left.
- solutions r1 summary: 'The features that carry the blend' are the leave-one-out averages. i4 supports only that the by-city GBM using them got the largest weight (0.497), while the basic GBM per response got 0.243 and the big-column GBM with LOO features only got -0.187. No check corrected this, and step 4 does not cover solution entries.
- insights i2 field_did (not editable in this pass): it says rank 2 used the leaderboard 'only to adjust the scalars of its large segments', while i3 and i6 say rank 2 shared a feature between the two members' models only when both CV and the leaderboard improved.

## talkingdata-mobile-user-demographics

- survey.limitations: says high_shakeup was left out 'because the reordering came from the leak ... and not from the public/private split', and in the same sentence that the movement between public and private ranks is not established. leaderboard_note now marks the cause as an inference; the reason for the trait was left as it is
- solutions r3 key point 'Added features for the Keras model: TF-IDF of brand and model (no events) ... frequency of brand and model names': i6 and its check give the TF-IDF and frequency features for devices without events to the logistic regression. The record does not show whether a Keras model used them too
- solutions r3 stack token 'pca': no other field of the record and no check mentions PCA for this team, and no check removed it
- solutions r53 stack token 'seed-averaging': the entry and the check of i5 say only 'averaged over several passes', and the record does not show whether the passes differ by seed

## telstra-recruiting-network

- solutions r81 stack 'blending': the entry calls the blend of several submissions optional, and the record does not say whether the 0.46755 submission used it
- solutions r92: the source note calls 0.48175 'my best private LB submission', while a key point and i6 say he did not select the single model with his best private score; the record does not show how the two fit together
- solutions u1 key point 'From 0.49 to 0.43 before the deadline': survey.limitations says the thread shows no dates, so the timing of the post is not established by the record

## text-normalization-challenge-russian-language

- sources, note of the hosts' Kaggle blog post (search summary only, page not read): it says hand-built grammar work set the leading English entries apart from the Russian ones, while i3 and the rank 3 entry describe a hand-built rule system at rank 3 of the Russian track. The record does not show what the post itself says, so the note was left as it is.

# 第16波の照合者が、直さずに報告した点

第16波の照合者（Opus）は、直さなかった点を作業の報告に書いた（24 コンペ、101 件）。照合者がページを読んだうえでの指摘と、「このページは読んでいない」という断りである（`not read`、`not checked`、`not fetched`、`not asked`、`could not be read`、`not verified`、`not confirmed` などの語を含むものは 51 件。語で数えた。第15波までの数え方とは語の一覧が同じとは限らない）。照合者は指摘の先の記述を直していないが、そのあとの突き合わせが直したものが混じっている。どれが直ったかは数えていない。拾う前に、レコードの今の記述を見る。別の読み手は確かめていない。報告の該当する部分をそのまま載せている。

24 コンペの insight 150 件には、すべて判定が付いた（`supported` 68 件、`partial` 80 件、`unverifiable` 2 件。`unsupported` と未照合は 0 件）。`unverifiable` の 2 件は `unimelb` の `i2` と `i4` である。照合者の報告では、取得の上限（16 回）を超えた照合者はいない。エージェントの記録で数えると、`homesite-quote-conversion` の照合者はページの取得 16 回のほかに検索を 2 回している。仕上げの照合は走っていない。安全フィルターが止めた応答は無い。

調査者 6 人は、出典の網羅が足りないとして `ISSUES` を返した（`homesite-quote-conversion`、`telstra-recruiting-network`、`liberty-mutual-group-property-inspection-prediction`、`challenges-in-representation-learning-facial-expression-recognition-challenge`、`unimelb`、`PhotoQualityPrediction`）。どれもレコードは書かれていて、足りない点はレコードの `limitations` にある。`challenges-in-representation-learning-the-black-box-learning-challenge` の調査者の記録には、下位の解法を探す検索が見当たらない。調査者は `PASS` を返し、飛ばした手順は無いと報告している（監査の記録 `docs/guardrail_audit/wave16_transcript_audit.txt`）。保守者は確かめ直していない。`talkingdata-mobile-user-demographics` の調査者は解法を 9 件と報告したが、ファイルには 10 件ある。

`talkingdata-mobile-user-demographics` の調査者は、待ち行列の行（`queue/index.jsonl`）の 1 位と 4 位のリンクが別のコンペ（`talkingdata-adtracking-fraud-detection`）のスレッドを指していると報告した。調査者はそのリンクを読まず、1 位と 4 位の解法は見つからなかったと書いている。待ち行列の行は直していない。

PDF の出典は、第15波と同じ読み方がされた。16 のエージェントが、取得の道具が保存したファイルを Read で 70 回読んだ。ワークツリーの外で読まれたほかのファイルは、作業の決まりを書いたファイル（`worker.md` など）だけである（保守者がエージェントの記録から数えた。監査のフラグは 0 件）。手順の問題として報告された行は 161 行、タクソノミーに無い値の報告は 30 行である（`logs/kaggle_kb_recipe_problems_2026-12-31.tsv`、`logs/kaggle_kb_taxonomy_gaps_2026-12-31.tsv`）。

## allstate-purchase-prediction-challenge

- solutions r2 summary and what_separated_top: say that rank 2 added two state rules, for Georgia and Florida. The function stateFix in the team's utils.py also sets G to 2 in Ohio (when G=1), North Dakota and South Dakota.
- solutions r2 what_didnt_work: names only the README variant N=8, NS=6 at 0.53705. The README also gives N=10, NS=7 at 0.53710, which is higher than the default setting.
- survey.limitations: says the public rank of the rank 2 team was not established. The leaderboard page shows an unlabeled arrow 'up 2' on that row, which suggests public rank 4.
- solutions r1027 summary: says public rank 263rd. The postscript of the paper says 263rd, but its Results section says 'currently ranked 253rd'.
- solutions key points that no insight repeats (for example the 0.2 threshold of r10, the level 1 models of r17, the 8 of 13 committee of r21, the 99 rows of the New York rule of r37): not checked.

## amazon-employee-access-challenge

- what_separated_top: says ranks 1, 2 and 3 all re-encoded the IDs as level counts and target averages and trained GBM, extra trees and random forests. The pages read describe target averages for ranks 2 and 3 only (Ben of rank 1 lists counts, percentages and unique counts), and Dmitry's list of 11 models for rank 3 has no extra trees.

## challenges-in-representation-learning-facial-expression-recognition-challenge

- what_separated_top: lists mirroring, rotation, scaling and shifts for all of the top three teams. The organizers' report says only 'image transformations' for them, and the specific kinds are documented for rank 1 only.
- solutions r1 key_points: says Tang called Milakov's reading of his code 'close'. In the thread, as the extraction model quotes it, Tang says his structure is 'exactly as you have described'.
- solutions r4 summary: says the 2013 entry used a one-versus-all SVM on a kernel combined by multiple kernel learning. The organizers' report says only 'SIFT and MKL', and the one-versus-all scheme is described in the 2018 paper for the 2018 system. The 2013 workshop paper could not be read, so this was not checked.
- survey.limitations: says rank 4 rests partly on a search summary of the abstract. The claims that rested on that summary have been removed from i6 and from the r4 solution.
- solutions r1 what_didnt_work: says other submissions among his five did not use dropout and scored about 0.71. Not checked.
- leaderboard_note: 20.006% for rank 56, from the paper of the rank 11 team. Not checked.

## challenges-in-representation-learning-the-black-box-learning-challenge

- leaderboard_note, and the summary and last key point of solution r3: they say rank 3 was third on both leaderboards. The rank 3 paper says so too ('ranking third in both cases'), but the Kaggle leaderboard shows leif erickson moving up 2 places, which would mean 5th on the public board, and it shows Bing Xu moving down 4, which fits 3rd public.
- survey.limitations: it says the write-up of rank 2 does not say on which leaderboard his step scores were measured. The write-up labels every step score as private.
- solutions r2 key_points: it says sigmoid output units with a cross-entropy cost instead of softmax. The rank 2 write-up says 'softmax output unit', while Dong-Hyun Lee's comment in the thread 'models' says sigmoid output.
- i4 why_it_mattered: it says the public leaderboard gives feedback twice a day. The daily submission limit was not checked, because no page that was read gives it.

## facebook-recruiting-iv-human-or-bot

- survey.limitations: says the interview search summaries are 'the only basis for the 0.89 two-feature figure'. That figure is now removed from i4 and from the rank 2 key points, and remains only in the note of the rank 2 Medium source.
- solutions r2 key_points (entropy): says entropy 'is the log of the multinomial coefficient'. The blog post defines entropy as N!/(N_1!...N_n!) and says it is smarter to calculate its log. The note of the i4 evidence entry for that page has the same wording.
- solutions u1 key_points: says 'Random 5-fold CV'. The article shows k = 5; the page answer found no statement of a single random split, and whether the folds are random was not checked.
- i1 field_did: says the commenter shown as 54th 'lost heart for feature work' (r54 key_points: 'discouraged further feature work'). Not checked.
- i5 field_did: says rank 2 'kept' a fraction of IPs shared with bot users. The pages list the feature; whether it stayed in the final model was not checked.
- i6 field_did: says rank 7 averaged 8 similar models. Not checked in this pass.

## higgs-boson

- sources[] note on the ATLAS article: says it gives the methods of the three winners in one sentence each; the extraction of the page found a method for ranks 1 and 2 only and none for Pierre Courtiol (rank 3).
- solutions r4 stack: holds the token 'stacking'; the only stacked models that the record names for this team are the boosted trees on network activations, which rank 4 says were not in the winning submission.
- solutions r2 summary: says R2 was estimated with 'a second set of models'; the README describes a classifier on the training data stacked twice and names no separate set of models.
- insights i7 why_it_mattered: the count of 13 derived quantities and the remark on the absolute azimuth are marked as the surveyor's recall; not checked.
- summary, baseline and leaderboard_note: the figures from search summaries of the organizers' paper (benchmark ranks 902 and 991, public scores 3.851 and 3.786, the 18% public share) and the winner's 'way too small' remark; not checked.

## home-depot-product-search-relevance

- solutions r2 key_points: one feature family relates queries without a score to queries whose relevance is known, plus the split of work and the credit to feature variety (search summary). Not checked: the Medium interview answered the direct fetch with HTTP 403. The same claim about rank 2 was taken out of i5.
- solutions r3 summary: says each side generated a few thousand features and stacked a few hundred first-level models with ridge. The PDF states both numbers for Chenglong's side only; Igor and Kostia combined models with linear or ridge regression and give no library size.
- solutions r3 summary: lists an own spell checker on product titles under each side. The PDF credits that checker to Igor and Kostia; Chenglong's own checker was not used in the final submission.
- solutions r3 what_didnt_work: a blend with an older model would have scored 0.43188 private but could not be reproduced. Igor's comment gives 0.43188 for 'our top leaderboard model'; the words on a blend and on reproduction were not in the passages read, so they are not checked.
- i6 transfer: advises training embeddings on the provided text before reaching for pretrained vectors. Rank 1 used pretrained word2vec and GloVe of both kinds, so the order of the advice rests on rank 3's correlation comparison.

## homesite-quote-conversion

- solutions r24 key_points: says the post leaves open whether 0.9664 to 0.9668 is CV or public. The post in thread 18831 reads 'on CV, from 0.9664 to 0.9668 (on public LB)', which labels the scores as public.
- leaderboard_note: says a silver team reports that a CV gain of 0.0004 was worth about 80 places. The post in thread 18831 labels the two scores as public LB, although the sentence also mentions CV.
- leaderboard_note: says no larger shake-up than public 17th to private 21st is reported. The leaderboard page shows larger moves, for example rank 25 up 20 places and rank 17 up 15.
- solutions r1 summary and key_points: three meta layers, brute-force pairwise search, XGBoost-derived features for the neural nets and linear models, and the credit to reliable cross-validation are labelled as search summary only. Not checked: the feed copy came back empty and the blog address redirects to the Medium front page.
- solutions r2 summary and key_points: about 600 base models, PCA components, golden features, categorical encodings and column-group learners are labelled as search summary only. Not checked: the feed copy came back empty and the blog address redirects to the Medium front page.
- insight i1 field_did and baseline: the 'golden features' of a public Keras script are known from a search summary only. Not checked.

## how-much-did-it-rain

- i1 why_it_mattered: says a search summary of the winner's interview has him suspecting particular gauges. Not checked: the interview address redirects to the front page of the Kaggle blog on Medium.
- i2 evidence note on the winner's interview: says search summaries credit the win to partitioning the rows by scan count. Not checked at the source, for the same reason. The verdict on i2 rests on the documentation and the thread.
- i1 why_it_mattered, solutions r1 key point and summary: say the rows above 70 mm account for a CRPS of about 0.004, about half of the leaderboard score. The winner's post gives that figure for about 5000 rows, and also says that in the test set about 4500 rows account for 0.0048 of the final score.
- baseline: the benchmark scores 0.01177621 and 0.00973457 and the place 70 of 188 come from thread 13069, which was not read in this check.

## how-much-did-it-rain-ii

- solutions r7 key_points[2]: says his tree model could not ignore the outliers without the filter. The quoted comment only says 'if NN can learn to ignore the outliers, only that is an great result' and that removing outliers and duplicates improved a lot.
- solutions r1 what_didnt_work: says LSTM units were no better than vanilla RNN units and slower to train. The page confirms 'just as effective'; I did not check 'slower to train'.
- baseline: the 23.78 to 23.82 xgboost scores of the public repository, and the host's sample script as the source of the Marshall-Palmer benchmark, were not checked.

## liberty-mutual-group-property-inspection-prediction

- survey.limitations: says the thread 16193 extract leaves open whether rank 6's 'failed target transformations and encodings' concern the binary models only. The comment names the transformations and encodings as what the XGBoost ensemble combined; only other, unnamed approaches were of no use. The r6 key points and what_didnt_work are corrected, this field is not.
- solutions r17 stack: token 'target-encoding'. The README says only 'out-of-fold mean, median, and standard deviation of the categorical variables' and does not name the target.
- survey.limitations and the r17 source note: say Submission.py was not read. This check read it: 10 xgb.train models, hard-coded weights [1,1,1,1,1,3,3,3,4,2], log and sqrt targets, linear and Poisson objectives. It is not added to the record.
- survey.limitations and the r16 source note: say xgbex.py was not read and the handling of the log target is unknown. This check read it: the class subclasses xgb.XGBRegressor, take_log trains on np.log(y), and predict applies np.exp. It is not added to the record.
- solutions u1 key_points: random forest 0.373147. The table of the post gives that number, but its running text gives 0.36 on the public leaderboard.
- i2 why_it_mattered: says the top 49 teams were 'on the same library'. The leaderboard shows scores only. Not checked, and no page read supports it for all 49 teams.
- i5 why_it_mattered: says 'only a selection on out-of-fold predictions was stable'. This is the surveyor's inference. No page read states it, and it was not checked.
- i5 field_did and leaderboard_note: the winner's 232 submissions and 0.394970 public score come from a search summary. Not checked.

## machinery-tube-pricing

- solutions r4 key_points: says 'Reducing factor levels as one of the benchmark scripts did also helped' for rank 4; in thread 16264 that sentence is in the post by wallyCH46 (rank 27)
- solutions r4 key_points: says train and test must be stacked before categorical encoding because their factor levels differ; wallyCH46 (rank 27) writes this in thread 16264, and whether benrolls (rank 4) also says it was not checked

## mdm

- solutions r2 key_points: says 'Only the PCA eigenfunctions that correlate most with the ellipticities were kept as inputs'. Appendix A.4 of arXiv:1204.4096 says the method finds the eigenfunctions that maximally correlate with the ellipticities, but not that only those were kept, and discussion 799 does not mention a selection.
- solutions r17 summary: says 'The author made two submissions'. The second reading of discussion 628 found no number of submissions in the post by cepstr.
- baseline: says forum posts put UWQM with noise filtering and a linear calibration at about 0.024 to 0.03. Discussion 628 gives 0.025 to 0.03 for UWQM with a median filter and without deconvolution, and gives no number for the linear calibration. The 0.02422 of rank 2 with a modified quadrupole method was not checked.
- solutions r1 key_points: says the author argues that no separate denoising step is needed. Discussion 799 confirms the '(nearly?) optimal' argument. Whether davidk himself says that denoising is not needed was not checked.

## noaa-right-whale-recognition

- leaderboard_note, solutions r1.score and r2.score, and survey.limitations: give 0.59600 and 1.07585 for ranks 1 and 2, labeled as a third-party table seen as a search summary. Not confirmed: both leaderboard address forms start at rank 3 and the paper's page returned 403.
- i7 title: says the top two built 'deeper classifiers' than the public release. Not checked: the README of the public code does not describe the network depth, and the code files were not read.
- i2 field_did: lists mask-based regression among forum localizers 'without deep learning or labels'. The rank 2 post lists it among localizers without deep learning; whether it needed labels was not checked.

## open-images-2019-visual-relationship

- what_separated_top: says ranks 1 to 4 used ResNeXt-101 or HRNet Cascade R-CNN ensembles on the full data with weights transferred from COCO, Objects365 or their own instance segmentation models. The reports do not support this for all four: rank 2 describes one Cascade R-CNN X-101 and no external dataset, rank 3 does not describe the detector behind its Object Detection track boxes, rank 1 sampled subsets capped at 10k instances per class, and rank 4 filtered out poorly annotated images.
- survey.limitations: says the arXiv text reports a detector baseline of 0.44 validation and 0.058 leaderboard against 0.43 and 0.048 in the table. In the arXiv version the 0.44 and 0.058 are the Cascade R-CNN on the original class distribution, compared with class-balanced sampling (0.53 and 0.065). They are not a second value for the baseline without partial weight transfer.
- survey.limitations: says golubev's comment in the scores thread (0.35533 non-is, 0.08598 is) was not attributed to a team. The rank 3 report lists Vladislav Golubev among its authors, so the comment probably belongs to rank 3; no page read confirms that the account is his.
- solutions r1 key_points (detector ensemble): says the weighted NMS sums the confidences, weighted by leaderboard score, as the workshop report does. The arXiv version describes a weighted average of the boxes with weights chosen on the validation set.
- solutions r13 key_points: says the 287 triplets were merged so that rare triplets learn from frequent ones. Not checked: the calls did not ask the write-up for its reason for merging.

## PhotoQualityPrediction

- solutions r47 key_points: says that merging his leaderboard submissions 'reached about 0.1900 and no lower'; thread 1048 gives this as an estimate, not a result: 'Merging a bunch of my leaderboard submissions would probably get me to ~0.1900, but not below, so I don't really see the point.'
- i4 why_it_mattered and the arXiv 1502.04585 entry of sources: say the test set had 12,000 rows, 3,600 of them public (the entry also gives 1,830 submissions), from a search summary. Not checked: the direct fetch returned an unreadable PDF.
- survey.limitations: says 'Rank 2 never named his model'; in thread 1028 he gives a name (TOOTB) in a post that reads as a joke.

## prudential-life-insurance-assessment

- insights i2 field_did: says the rank 48 README optimizes 7 cut-off points and that the 203rd-place repository is one script named xgb_with_offsets.py. Not checked: neither repository was read again. The rank 48 author's comment in thread 18991 does not describe cut points.
- insights i5 field_did: says every other solution read reduced the prediction to one continuous score and cut it with thresholds or offsets. Not checked for rank 23, whose final step was not looked up in his comment in thread 18991.
- leaderboard_note: says BreakfastPirate (35th) computed a shake-up of 0.045 overall and 0.070 in the top 10%. Not checked, apart from his rank 35 and silver medal on the leaderboard page.
- solutions r4 key_points: says a public script scored about 0.004 better on the public leaderboard and about 0.004 worse in 5-fold CV. The write-up makes that comparison with the author's best reg:linear XGBoost model, which the key point does not say.

## recodai-luc-scientific-image-forgery-detection

- solutions r1 key_points: says ALIKED + LightGlue '(retrained with Glue Factory)' replaced SuperPoint (0.370 to 0.375). As the fetch tool reported the page, ALIKED replaced SIFT for western blots, the table row for 0.370 to 0.375 reads 'pretrained SIFT and ALIKED', and 'retrained ALIKED' belongs to the later 0.456-0.458 row.
- what_separated_top: says the five matching teams chose the approach after looking at the supplemental multi-panel images or other real figures. The page of rank 6 gives another reason, an expected robustness to distribution shift. For ranks 1, 2 and 4 I did not check the reason.
- i3 why_it_mattered and summary: a mask on an authentic image scores zero and extra mask instances are penalised. Not checked: the overview page as fetched says only that the metric is a variant of the F1 score.
- summary: the final test set was collected in a forecasting phase after the submission deadline. The overview gives the deadline (January 15, 2026), the end (April 22, 2026) and 'periodic updates' after the deadline, but does not say when the data was collected. The host thread says only that it came from real-world forgery cases.
- solutions r1 score and leaderboard_note: 0.450 public for rank 1 comes from the notebook title. The write-up gives 0.55 private and names a '0.450 submission', but states no single final public score. The notebook page was not read.
- baseline: public DINOv2 notebooks at about 0.32 and the organizers' solution at about 0.35, both cited from rank 1. Not checked.

## restaurant-revenue-prediction

- solutions r1962 key_points[2]: says Boris affirms that the public score uses 30% of the test set; my reading of thread 13950 found only another commenter (Kegl) saying 'you know at least 30% of the test labels', and no such statement by Boris was quoted.
- solutions r13 what_didnt_work: says SVM, KNN and random forest 'all did a bit worse' (confirmed in thread 14060); the rank 13 notebook adds that Ridge was preferred because it gave the strongest leaderboard results, which the solution entry does not mention.
- insight i3 transfer: still recommends filtering many seeds and averaging the survivors; the write-up supports this only as a post-deadline test, whose private scores (about 1718 to 1735 thousand) lie on both sides of the single winning model (about 1727). No verdict covers transfer, so it was not edited.
- solutions r13 key_points on the notebook: characters 200000 to 214457 of train.ipynb were not read, so the predicted maximum of about 8.87M was not checked.

## see-click-predict-fix

- solutions r1 key_points (learning rates): says 0.002 to 0.0005 in the thread and 0.001 to 0.002 in the table. The table matches. models.R, as extracted, uses 0.005 for the by-city GBM in Oakland (and by carry-over in Richmond), so the largest-weight model did not use only small rates. The thread range was not checked.
- solutions r2 key_points (blend weights): says 0.5/0.5, 0.3/0.7 and 0.65/0.35 without saying whose weight comes first. The thread gives the order as Bryan Gregory's model / Miroslaw Horbal's model.
- solutions r18 (David Thaler) and the 0.31499 group-mean sentence in baseline: not checked, the write-up was not fetched because no insight rests on it.

## talkingdata-mobile-user-demographics

- what_separated_top: says the silver teams read here only added the normalized row index as a feature. Only the rank 37 write-up states that; the rank 25 write-up says only that its author 'didn't spend much time on the leakage'.
- survey.limitations: says other participants call Michael Jahrer's approach the best before the leak. In discussion/23391 only Mike Kim (31st) says he probably would have won; happycube says only that the late discovery cost him a gold medal.
- insights i5 field_did: says the content of the public kernels, including dune_dweller's linear model on apps and labels, is known from the rank 3 write-up and from titles. The write-up says only that the author used 'her feature engineering' and describes neither the model nor the features. The kernels were not read, so not checked.
- leaderboard_note and solutions r10: the pre-leak scores from discussion/23430 (2.22547, 2.22729, 2.22735 and the nine private/public pairs) were not checked; no insight rests on that page and it was not read.

## telstra-recruiting-network

- sources (Medium post by sherryqixuan) and survey.limitations: say, from a search summary, that the winning entry was a three-layer ensemble of 15 models. Not checked: the page answered the direct fetch with HTTP 403. The claim was removed from i4 only.
- solutions r9 (note of source discussion/19239) and survey.limitations: present the private score 0.40585 in the rank 9 comment as differing from his 0.40267. The page says 'Here's my best model (scores 0.40585 on private LB)' and that he ensembled a few XGBoosts to finish 9th, so 0.40585 appears to be the score of one model and not a conflicting final score.

## text-normalization-challenge-russian-language

- solutions r2 key_points: says 'No post-processing, no ensemble'; the write-up states no post-processing but does not mention an ensemble either way.
- solutions r3 summary and i3 title: say 'solo participant' / 'solo rule system'; the write-up uses the first person but does not say he worked alone, and the leaderboard extract shows no member count.
- solutions r1 key_points: says the translation model is trained on 'the original ru_train.csv only'; train/README names ru_train.csv as the training input and mentions no external data, but does not say 'only'.
- solutions r20 sources note: attributes 'Top 20 ... (silver medal winner)' to the README; the fetch found it in the repository's About text, and the README gives no rank or medal.
- i1 why_it_mattered: says the competition data was sampled from the same public corpus (rwsproat/text-normalization-data); no page read in this check was asked about it, so it was not checked.

## unimelb

- baseline: says the author of the 2016 reproduction compares AUC 0.914 to rank 78 of the public leaderboard. The page says 'rank 78 on the Kaggle Competition leaderboard' and does not say public.
- what_separated_top: lists the track record of each person among the things rank 1 found in the pivot tables. The passages of his write-up that I read name null values, New Year's Day and Sunday as findings. I did not check whether it also names the track record.
- solutions r2 summary and key_points, and the rank 2 sentence in what_separated_top: not checked. The Medium post answered HTTP 403 and the slides failed with a connection reset.

# 第16波の保守者の抜き取りで見つけた点

保守者が `restaurant-revenue-prediction` の 54 位の解法の欄を、出典の GitHub の README と 18 項目で見比べた（2026-12-30 の 15:22Z ごろ。記録は `docs/guardrail_audit/spot_check_wave16_restaurant_r54.md`）。16 項目は合った。食い違いは無い。直していない。README の文は取得の道具の小さいモデルが抜き出したもので、保守者が全文を読んだのではない。

## restaurant-revenue-prediction

- solutions r54 medal: `silver` と書く。README は「top 10%」のバッジを得たとだけ書き、メダルの名前は無い。レコードの `silver` がどこから来たかは確かめていない。
- solutions r54 what_didnt_work: 「README はほかの試みの名前を挙げていない」と書く。README は、このモデルがほかの試みよりはっきり良かったと書く。名前を挙げているかどうかは、取得のときに尋ねていない。

# 第17波で残った記述

2026-12-30（UTC の 15:20 から 17:10）に、第17波の 24 コンペを調査して照合した（実行 `wf_57f1e7bf-381`）。実験4 の 2 つ目の波で、レコードの少ない種類のコンペを集めた側である。照合のあとで別のエージェント（Opus）が、要約と訂正後の insight を突き合わせた。下は、そのとき直せずに残された記述（24 コンペ、46 件）。残された記述が無いコンペは無い。
上の一覧と同じく、報告をそのまま載せている。Web の取得はしていないので、どれも未確認。
46 件のうち 14 件は、解法の `stack` の語についての報告である（第16波は 49 件のうち 14 件）。内訳は、最後の提出で使ったかどうかがレコードから分からない語が 7 件、レコードのほかの場所に支えが無いか推定にとどまる語が 3 件、検索の要約だけに基づく語が 2 件、名前の付け方にとどまる語が 2 件である。この分類は保守者が報告の文から付けた。保守者は 1 件も外していない。

## acm-sf-chapter-hackathon-big

- insights i2 title (insights may not be edited in this pass): says both gold entries pushed already clicked items out of the top of the list. Its own winners_did and the r1 key points show only that rank 1 treats 'users almost never click the same item twice' as a rule, not how it is applied
- insights i3 title (insights may not be edited in this pass): ties naive Bayes and kNN to 'queries without enough exact matches', while its winners_did says rank 2 never looks a whole query up and describes the rank 6 kNN without such a condition
- solutions r1 summary: says the no-repeat-click rule 'also feeds the result', while the key points say the summaries do not show how the rule is applied. No check corrected it, and step 4 does not cover solution entries
- survey.limitations: 'No write-up exists for ranks 3, 4 and 5' is stated as fact, although the same text says about a dozen threads came back without titles, so the record supports only that none was found. No check corrected it, and step 4 does not cover this field

## ams-2014-solar-energy-prediction-contest

- solutions r35 stack: the token 'prediction-clipping' names a step that the record gives as about 10K on CV and not checked on the leaderboard. The record does not say whether the final submission used it, so the token was kept.

## avazu-ctr-prediction

- solutions r1 summary: 'Models differ by data subset, feature set and FFM settings' suggests that every rank 1 model is an FFM and that they vary in settings. The verifier found no page that says all 20 are FFM, and the record does not show what the models differ in beyond data subsets and the base and bag stages, so the correct wording is not known.

## criteo-display-ad-challenge

- leaderboard_note: 'silver runs to rank 50'. The leaderboard source note says the extract shows medals only to rank 49, and nothing else in the record supports rank 50.
- solutions r4 stack: 'rare-category-tag'. The verifier found that all three codes of rank 4 are stated for unseen test values, but one of them is 'TooFew', so the record does not show clearly whether the token is wrong. Kept.

## cvpr-2018-autonomous-driving

- survey.limitations: says that by Kaggle's usual rule for 145 teams rank 21 would be in the bronze zone and rank 44 outside the medals. From general knowledge of the rule for 100 to 249 teams (silver to the top 20%, bronze to the top 40%), rank 21 would be silver and rank 44 bronze. The record does not state the rule, so the text was not changed.
- survey.limitations: 'Only one write-up below the top 4 exists (rank 21)' may say more than the survey can know, since the discussion list returned about 20 entries without a visible title. 'Was found' would be safer. Not changed, because step 4 does not cover this field and no check corrected it.
- solutions r1 stack: the token 'video-holdout-validation' rests only on a search summary of a report that was not read. The slides that were read do not say how the local validation set was split. Kept, because no check contradicts it.

## expedia-hotel-recommendations

- solutions r1 score: says 0.60218 (from a search summary). The verifier found that number on no page read, and the ar5iv paper gives 0.60219, which i1 now uses. The score field is not among the fields of this pass, and leaderboard_note states both values.
- solutions r6 score: says 0.51880 (from a search summary). The verifier found it on no page read, and i5 now gives only the bounds 0.51866 (rank 7) and 0.52585 (rank 5). The score field is not among the fields of this pass, and leaderboard_note names the search summary as its origin.

## FacebookRecruiting

- summary: 'Everyone competed alone' has no support elsewhere in the record. The overview note lists only the metric, dates, counts and the data rule, and rank 3 is given as 'team QT&C'. The record does not show the correct statement.
- solutions r1 stack: tokens 'gbm' and 'r' name the R gbm model (0.72627) that he compared with MatrixNet. His leaderboard score 0.72985 is the MatrixNet one, and the record does not say whether the gbm result was submitted, so the tokens were kept.

## geolifeclef-2022-lifeclef-2022-fgvc9

- solutions r5 summary: says satellite pretraining, the tabular branch and multi-task learning all failed to beat the extended baseline, while its what_didnt_work says the multi-task run trained too slowly to be finished; the record does not show whether it gave any score to compare
- solutions r4 key_points: says the coordinates-only CNN 'matches' the K-nearest-neighbour predictor, while the record gives 80.6% against 79.9% validation error; the record does not show whether 'matches' is the paper's own wording

## helping-santas-helpers

- solutions r20 stack: 'python' was kept. It is the language of the post author's own runs; the record does not say in which language the teammate's submitted code was written.
- insights i2 winners_did (not editable in this pass): it says that all four integer linear programs were solved on the discretized rating states, but its own description of the fourth, the Euler tour, uses offsets 0 to 599. The rank 1 key point on the four programs has the same wording and was left as it is, to match the insight.

## home-credit-credit-risk-model-stability

- baseline: 'Public notebooks aggregated the history tables per case_id (max, mean, last and similar) and blended LightGBM and CatBoost'. The record supports only that the one notebook 'This is the way' took public LightGBM and CatBoost models as inputs. No source note, insight or solution entry supports the per-case aggregation or the plural 'notebooks', and the record does not show what the correct statement is.

## iwildcam2022-fgvc9

- solutions r9 key_points: the fusion stage (0.275 public / 0.265 private) is said to be placed by the author above the 'iWildCam 2021 winner' benchmark, while that benchmark has 0.264 on private, which is better. The author may mean the public score, but the record gives no public score for the benchmark.
- solutions r9 stack: 'custom-tracker', 'autoencoder' and 'deepmac' belong to the inter-frame counting that gave no benefit on the whole dataset. The record does not say whether that part was in the final submission, so the tokens stay.
- survey.limitations: 'Only two write-ups exist' and the methods of ranks 2, 4 to 8 and 10 to 24 'are not published' are stated as facts, while the same field says that several discussion threads came back without a title. The record supports only that no other write-up was found.

## kdd-cup-2013-author-paper-identification-challenge

- leaderboard_note says 'The bronze cutoff near rank 55 was not in the extract', and the leaderboard source note and survey.limitations say the extract's silver labels for ranks 12 to 49 do not match Kaggle's rule for 552 teams. From memory, not checked against a source, Kaggle's rule for 250 to 999 teams is silver to rank 50 and bronze to rank 100. The silver labels would then match the rule and the bronze cutoff would be near rank 100. The record does not state the rule, so all three statements were left unchanged.

## mlsp-2013-birds

- insights i4 field_did and impact: field_did says the model rank 8's CV favoured 'would have scored 0.94042', while the correction of i3 says it was a scored submission. Insights may not be edited in this pass
- solutions r8 key_points: the segments-only model 'would have scored 0.93960'. The check notes do not say whether it was also a scored submission
- sources, leaderboard note: '48 team rows down to rank 48' and 'rank 9 was missing from the extract' do not add up unless the host benchmark row is counted. The record does not settle it
- survey.limitations: 'rank 5 (wweight) and rank 9 (doubleshot) published no method' is stronger than 'none was found'. No check covers it and step 4 does not include this field

## MusicHackathon

- solutions r14 summary: says the 50 per-artist gbm models were 'blended'. The insight (i4) and the verifier's note say only 50 gbm models, one per artist, so the record does not show whether any blending took place

## pkdd-15-predict-taxi-service-trajectory-i

- solutions r1 stack token 'equirectangular-loss': the paper names this loss, but a forum comment by the team names the mean-square error, and the record does not settle which loss the winning submission used. The token was kept.

## planet-understanding-the-amazon-from-space

- baseline, first sentence: it describes the public baseline recipe in detail (flips and 90-degree rotations, sigmoid per label, logloss, F2 thresholds searched on validation data), but the baseline threads were not read and no insight or solution entry says which of these parts the shared code contained. The field itself says that the threads were not read.

## R

- baseline: 'a GitHub repository that winners had to fork' is attributed to the overview page, but neither the overview source note, an insight nor a check mentions a fork requirement. Not contradicted, so left as is.
- solutions R/r1 and R/r3, notes on the Medium posts: 'this post was not tried' describes the surveyor's session. The verifier's notes on i6 and i7 say that both posts were tried later and answered HTTP 403. Left as is because it is a statement about the survey session, not a claim that a check corrected.

## socialNetwork

- baseline: rank 4's 0.87 for a simple logistic regression is called 'about the score of ranks 18 to 20 on the final board'; the record gives no scores for ranks 18 to 20 (nearest given: rank 10 at 0.92137, rank 23 at 0.86387), so this could not be confirmed from the record

## the-icml-2013-whale-challenge-right-whale-redux

- r2 stack: the tokens glmnet, logistic-regression and r describe the leak-only model that scored 0.9973 on the withdrawn first release, not the final solution. The model was submitted and no check removed it, so the tokens stay.
- r2 stack: the tokens template-matching and gradient-boosting are inferred from the first winner's released code. survey.limitations says so, and the classifier of the final solution is not stated. No check removed them, so they stay.
- survey.limitations: gives training file-name examples from 2009-03-28 to 2009-03-30, while the verifier and the note on discussion 4722 name only one training example, dated 2009-03-28. The record does not show where 2009-03-30 comes from.
- survey.limitations: says rank 1 gives the public share of the test set as 30%, while the record elsewhere only shows rank 1 speaking of a 70% holdout. The 30% may be an inference from that.

## the-winton-stock-market-challenge

- solutions r23 stack: the token 'mae-objective' says the rank 23 model was fitted for MAE. The record says only that the author argues against squared error and does not say what loss the 8-parameter model used, so the token is neither confirmed nor contradicted.

## traveling-santa-problem

- solutions r14 stack: the only token, 'own-local-search', names a kind of method, while the source note and i6 say that the comments do not describe what the code does. No check removed it and the record does not show the correct token, so it was left.

## two-sigma-financial-modeling

- solutions r7 what_didnt_work: says cross-feature interaction terms were 'tested and excluded'. The note of i4 says a comment on the page gives the expanded feature space as the reason, while the write-up itself lists 'some interaction terms'. The record does not show which holds for the final model.

## whale-detection-challenge

- baseline: '0.721 AUC' for Cornell's detector before the challenge is credited to a search summary of a later paper, but no source note, insight or check in the record gives that number, so it could not be confirmed or corrected
- solutions r7 stack: the token 'file-order-features' was kept because i2 still lists rank 7, but the corrected i2 says the code writes the clip position only when feature selection is on and that its use in the final submission is not known

## zillow-prize-1

- solutions r5 stack: token 'ensemble'. The verifier removed the ensembling of rank 5 from i4 because it rests on search summaries of a page that refuses the fetch, not because it is wrong. The r5 summary and key points still state it, labelled as second hand, so the token was kept.
- solutions r1 stack: token 'ensemble'. The r1 entry says that models and features were not established and never mentions an ensemble. No check removed the method from rank 1, so the token was kept.
- survey.limitations: says that the slide deck attached to the rank 17 post 'holds most of that solution', although the deck was not read. The record does not show how much of the solution it holds, and no check touched the statement.

# 第17波の照合者が、直さずに報告した点

第17波の照合者（Opus）は、直さなかった点を作業の報告に書いた（24 コンペ、112 件）。照合者がページを読んだうえでの指摘と、「このページは読んでいない」という断りである（第16波と同じ語の一覧で数えると、`not read`、`not checked`、`not confirmed` などの語を含むものは 57 件）。照合者は指摘の先の記述を直していないが、そのあとの突き合わせが直したものが混じっている。どれが直ったかは数えていない。拾う前に、レコードの今の記述を見る。別の読み手は確かめていない。報告の該当する部分をそのまま載せている。

24 コンペの insight 147 件には、すべて判定が付いた（`supported` 56 件、`partial` 80 件、`unverifiable` 11 件。`unsupported` と未照合は 0 件）。`unverifiable` は `acm-sf-chapter-hackathon-big` が 6 件中 5 件、`socialNetwork` が 6 件中 3 件、`R` が 7 件中 2 件、`criteo-display-ad-challenge` が 7 件中 1 件である。第16波（150 件中 2 件）より多い。11 件とも、照合者が出典のページを読めなかったものである（取得が断られた、コメントが返らなかった、ページが無い。照合者の注による）。照合者の報告では、取得の上限（16 回）を超えた照合者はいない。エージェントの記録で数えると、`socialNetwork` の照合者はページの取得 16 回のほかに検索を 2 回している。仕上げの照合は走っていない。安全フィルターが止めた応答は無い。

調査者 7 人は、出典の網羅が足りないとして `ISSUES` を返した（`cvpr-2018-autonomous-driving`、`kdd-cup-2013-author-paper-identification-challenge`、`R`、`zillow-prize-1`、`the-winton-stock-market-challenge`、`acm-sf-chapter-hackathon-big`、`socialNetwork`）。どれもレコードは書かれていて、足りない点はレコードの `limitations` にある。`traveling-santa-problem` と `ams-2014-solar-energy-prediction-contest` の調査者の記録には、下位の解法を探す検索が見当たらない。どちらの調査者も `PASS` を返し、飛ばした手順は無いと報告している（監査の記録 `docs/guardrail_audit/wave17_transcript_audit.txt`）。保守者は確かめ直していない。`MusicHackathon` の調査者は解法を 15 件と報告したが、ファイルには 16 件ある。

`cvpr-2018-autonomous-driving` では、1 位の報告の PDF が取得の道具の上限（10 MB）を超えて読めなかった。1 位のスライドの PDF は、調査者は開けず、照合者が開いて読んだ（どちらも本人の報告による）。

PDF の出典は、第16波と同じ読み方がされた。20 のエージェントが、取得の道具が保存したファイルを Read で 72 回読んだ。ワークツリーの外で読まれたほかのファイルは、作業の決まりを書いたファイル（`worker.md` など）だけである（保守者がエージェントの記録から数えた。監査のフラグは 0 件）。手順の問題として報告された行は 162 行、タクソノミーに無い値の報告は 35 行である（`logs/kaggle_kb_recipe_problems_2026-12-31.tsv`、`logs/kaggle_kb_taxonomy_gaps_2026-12-31.tsv`）。

## acm-sf-chapter-hackathon-big

- i5 field_did: says the 20 MB track had 96 teams. Not checked, the small contest's leaderboard and overview were not read.
- i5 field_did: says the contest page itself calls the task a cloud computing sized problem. The overview page was not read. The FastML post says the contest 'is positioned as' that, and the discussion list does not contain the phrase.
- i1 field_did: says four teams submitted the benchmark unchanged. The leaderboard shows only that ranks 17 to 20 have the benchmark's score of 0.30406 (rank 20 made 4 entries).
- i1 field_did: says the benchmark counts popularity per category over all of train. The FastML post confirms 'in a given category'. The 'over all of train' part was not checked, because the data page and popular_skus.py were not read.
- solutions r2 key_points: says word correction was used only in the small version. The post says 'we also did some words correction in small version of this competition' and never says 'only'.

## ams-2014-solar-energy-prediction-contest

- sources[] note of the FastML post: says the per-station plan 'did not beat' the ridge starter variant and names two changes. The page says the plan 'didn't work out that well', does not label 2258k and 2263k as validation or leaderboard, and lists stronger regularization as a third change.
- solutions r1 stack: has the token scikit-learn. The page says only 'pythons GradientBoostedRegressor'; the parameter names match scikit-learn's, but the library is not named.
- sources[] note of the academia.edu paper: gives 2.61, 2.28, 2.17 and 2.11 MJ/m^2 from a search summary. The page answered HTTP 403 again, so I did not check these numbers.
- baseline: puts the organizers' benchmark near 2.6M MAE from search summaries. I did not check this; none of the pages I read was found to give the benchmark's score.

## avazu-ctr-prediction

- what_separated_top: says the top three all used FFM as the core learner; rank 3's slides show two FTRL and two FFM models with near-equal scores (0.38150 to 0.38166 private), so FFM was one of two learners there.
- what_separated_top: says the top three all shifted predictions to the click rate of the test day; the pages read show this for ranks 2 and 3 only, and rank 1's thread does not mention calibration.
- baseline: says forum posts put tree models at 0.395 to 0.400 on the public leaderboard; in thread 12480 only Giba's 0.395 is public, while gdemin's 0.398 and lewis's 0.400 are private.
- survey.limitations: says the site and app split and the count feature list of rank 1 rest on a search summary; its released code (gen_data.py, common.py, run.py) now confirms both, except for the hourly impression count.
- solutions r1 score and leaderboard_note: give 0.37913 for rank 1 from a search summary; not confirmed, because the leaderboard extract starts at rank 2 under both addresses.
- solutions r93 rank: gives 93 for lewis; not confirmed, because this reading of thread 12480 showed no rank for him and the leaderboard extract ends at rank 49.
- solutions r5: not checked, because no insight uses it.

## criteo-display-ad-challenge

- leaderboard_note: says silver runs to rank 50. The leaderboard page read shows rows only up to rank 49, so rank 50 was not confirmed.
- i3 why_it_mattered: says conjunctions need a smaller learning rate and a hash space sized for them, and that this is where the attempts on the public script failed. Thread 10322 reports one overfit over 3 epochs (rbroberg) and the script author's advice to try a small learning rate such as 0.001. In the readings made, it gives no cause for the failure and no hash-size advice for conjunctions.
- solutions r3 key_points: says hierarchical features follow page 11 of TISTRespPredAds.pdf. The README of rank 3 does not mention hierarchical features, and the write-up thread was not asked about them. Not checked.
- solutions r1 key_points: the slide details (score table for the second version, final calibration step) could not be checked, because the slides returned HTTP 502 twice.
- solutions r1 key_points and what_didnt_work: eta 0.1 chosen from 0.5 to 0.01, the binning floor(log(v)^2), and the eta 0.5 and 0.01 results were not checked. The paper's rerun uses eta = 0.2.

## cvpr-2018-autonomous-driving

- leaderboard_note and survey.limitations: say the public leaderboard of about 10 images is only suggested and not confirmed. The host thread 54804 states it outright: 'the 10 public leaderboard images' and '10 images was too few to have signal in the public leaderboard'.
- insights i1 (impact null, ranks 2 and 4): the rank 1 slides, read in this check, also show a crop to a 'Valid Training Region' and give an ablation on local validation: training scale [1500, 1800] 16.9 mAP, [1800, 2400] 18.3, VTR 18.9. The insight neither names rank 1 nor gives these numbers.
- solutions r1 key point 4: attributes ResNet-PSPNet-152 and the three models to a search summary. Slide 12 states them directly: two ResNet-PSPNet-152 plus one SENet-152 with TIS + MS reach 33.9 test mAP, against 26.7 for a ResNet-50 Mask R-CNN. The entry does not mention SENet-152 or these scores.
- solutions r1: the two consecutive 3x3 convs in the style of PSPNet come from a search summary. The slides do not state them in words, and the report could not be read. Not checked.
- leaderboard_note: gives third place 25.02 (host paper) and 0.25019 (leaderboard). Slide 12 of the rank 1 deck lists 'Third in leaderboard' at 26.7.
- leaderboard_note: rank-change arrows and the NVIDIA claim of 3rd place were not checked.

## expedia-hotel-recommendations

- what_separated_top: says ranks 1, 2 and 9 took their counts from a period before the training rows. Rank 2's outline in thread 21583 does not say when its frequencies were counted. Only ranks 1 and 9 state it.
- solutions r6 score and leaderboard_note: give 0.51880 for rank 6. The leaderboard page has no row for rank 6 under either address, and the write-up gives no final score. Not confirmed; leaderboard_note says it comes from a search summary.
- solutions r1 score: gives 0.60218. No page read gives that value. The leaderboard page has no row for rank 1, and the ar5iv paper gives 0.60219.

## FacebookRecruiting

- solutions r1 key_points: says rank 3 (Owen) answered that MatrixNet is not available outside Yandex. The thread has Owen saying he does not work for Yandex so cannot try it, and asking whether it is public; the answer that it is not available as a package came from tuzzeg (rank 128), 'as far as I know'.
- solutions r122 key_points: says he expected the gain from a better ordering of the candidates, 'not from machine learning'. The page says better sorting will be the key, and that machine learning 'can do well, but so far are only getting close to these brute-force approaches'; it does not rule machine learning out.
- solutions r92 key_points: calls the shared code 'the shared 0.7113 propagation code'. The page as read calls it the 'naive 7130-aproach' (sic). The exact figure was not checked further.
- i5 why_it_mattered: says most of the gap between the shared code and the gold zone was in how the path types were weighted, not in the learner. No page read states this; it is the surveyor's inference, and the insight's own impact says the difference is not an ablation.
- solutions r4 stack: the tokens 'two-hop-candidates' and 'motif-counts' rest on the reading that this check narrowed (the page calls the two-hop nodes training data and the nine counts links 'between nodes'). Tokens not edited.

## geolifeclef-2022-lifeclef-2022-fgvc9

- solutions r2 summary: says each model has two ImageNet-pretrained feature extractors; paper-167 section 3.2 says model #2 receives RGB only and has a single feature extractor.
- solutions r2 what_didnt_work: says that predicting occurrence histograms per grid cell gave too weak a signal, and that sine-cosine encodings of the covariates were tried; paper-167 does not state either in the text read, and I did not check them against the Kaggle post.

## helping-santas-helpers

- what_separated_top: says the silver entries 'that tried local search on whole elf schedules found it too slow'. On the rank 20 page, smiler (rank 13, silver) reports random swaps and moves within and between elf schedules that took the score from 1.3 to 1.28 billion.
- solutions r8 key_points: says weezy adds that a good initial solution and well-designed moves could make local search work. The extraction of thread 11080 found no such statement by weezy and attributes 'I genuinely believe LS should work' to a different poster.
- solutions r20 summary and key_points: say the team submitted a teammate's slower solution. The page says only that the author abandoned his solution 'in favor of my teammate's implementation', which 'gave a better solution'; it never says 'submitted'.
- i1 winners_did, leaderboard_note and solutions r1 sources (Kaggle blog interview): the statements taken from search summaries (direct optimization impractical, all three prizes) were not checked. The Medium page returned HTTP 403 on a direct fetch.

## home-credit-credit-risk-model-stability

- solutions r9 summary: says the README gives no reason for the adjustment; the README calls the column 376 step 'the stability adjustment on the blended score', without further explanation.
- baseline and i2 field_did: say that according to the rank 13 member nearly every team took over the public notebook's method; the Qiita article says every team did ('どのチームも'). The record's wording is the more cautious one.
- solutions r81 key_points: says the scores of test rows at or below 0.97 were made worse; the team's blog speaks of data with a score at or below 0.97 and does not say that these are test rows. It also describes data closer to train as the more recent data.
- baseline, i1 field_did: three threads at ranks 68 to 70 are titled as solutions without the metric hack; not checked, neither the discussion list nor those threads were read.

## iwildcam2022-fgvc9

- solutions r9 key_points: says the 9-class YOLOv5 detector flags herd sequences of eight species. The write-up does not name the nine classes; its table lists eight herd or pack species the author focused on.
- solutions r1 stack: has the token megadetector-v4. The rank 1 write-up names no MegaDetector version; V4 comes only from the search summary of the group's IEEE paper, which I did not check.
- i2 field_did and solutions r3: say rank 3 is from the same group as rank 1 and put two deep learning models on top of the MegaDetector output. Not checked: the IEEE page 10098055 came back empty on a direct fetch and was not sent through the proxy. The leaderboard confirms only Yizhen, rank 3, 0.247.
- i1 and i4 impact, solutions r1 score: say rank 1 scored at most 0.245 on private. The leaderboard page has no row for rank 1, so this follows from rank 2 at 0.245 and was not read.

## kdd-cup-2013-author-paper-identification-challenge

- what_separated_top, first sentence: says 'the top teams' found the repeated pair to be the strongest signal and used it both as features and as a rule on the final ranking. The pages show both uses for rank 1 and, through a third-party summary, rank 5. Rank 2 has the count features, but its prediction.R only sorts by the model output. The features of rank 4 are not known.
- solutions r125 rank and medal, and the i1, i3, i4 and i5 texts that call this entry rank 125: the blog home page gives 125/557 in a post dated June 12, 2013, which may predate the final standing. survey.limitations already says so. The final rank was not checked.
- survey.limitations: says rank 2 comes from the README and model description and rank 4 from a README. This check also read prediction.R and feature_engineering.R of rank 2 and train.R of rank 4, and added them to the sources.
- solutions r4 sources note 'README only': still true of the README entry, but train.R (one gbm fit, distribution adaboost, interaction depth 4, shrinkage 0.1) is now listed beside it and its parameters are not in the key points.

## mlsp-2013-birds

- what_separated_top: says ranks 1 and 6 matched against 'thousands of call patterns'; the thread gives about 6000 for rank 1, and the organizers' paper, the only source for rank 6, gives no template count.
- solutions r2 key_points: says the second bag-of-words encoding uses 'distances to the codewords'; the organizers' paper says 'the distance to the nearest codeword'. The thread's wording on this was not checked.
- solutions r4 key_points: says dropout on the inputs of the last two conv layers; the organizers' paper says dropout was 'applied to the last convolutional layer'. The thread's wording on this was not checked.

## MusicHackathon

- what_separated_top: says the field below the top four used either a tree model on the joined table or matrix factorization on the ratings alone, and did not combine the two kinds of information. Thread 2242 shows rank 11 running libFM with users.csv and words.csv and averaging three such models, and rank 7 using per-artist lasso models.
- leaderboard_note and solutions r7 key point: say the rank 7 poster was 3rd overnight and fell back during the last hours / by the end. His post says he went to bed in third and had dropped to eighth by the time he woke up.
- leaderboard_note: says the leaderboard page states that the private leaderboard uses about 75% of the test data. The extract of https://www.kaggle.com/c/MusicHackathon/leaderboard states no split. The other address, which the sources note names for this sentence, was not checked.
- solutions r18 summary: says 'One R gbm'. The opening post of thread 2242 says R gbm with parameters tuned by hand and does not say whether it is one model on all rows.

## pkdd-15-predict-taxi-service-trajectory-i

- survey.limitations: says 'Public ranks are known only for ranks 1 and 5'. The leaderboard page has a rank change column for every row from 1 to 49, which gives public ranks for all of them (for example rank 3 14th, rank 4 1st, rank 7 5th).
- survey.limitations: says that 'the fetch summary' of the winner's first comment names an MSE loss. The comment itself says 'We minimize the the mean-square error with SGD and momentum and adadelta', so this is the author's own wording. The paper names the mean equirectangular distance.
- solutions r7 what_didnt_work: says that improvements on 'local CV' did not carry over to the test set. The comment by lamthuy says 'what we see on the local training set is not there on the test set'.
- solutions r4 summary: says that the short-trip expert models cover 1 to 3 known positions. Section 2 of the paper says 1, 2 or 3, but section 2.2 says 'trip length is 1,2,3 or 4'.
- solutions r1 key point on training: 'GeForce GTX 680' was not checked. The paper says only 'half a day on GPU', and the GitHub README was not read.
- solutions r17 key points: the exponent 7, the need for feature interactions and the run time under 10 minutes were not checked.

## planet-understanding-the-amazon-from-space

- survey.limitations: says the rank 58 write-up gives its scores in pairs without clear labels. The page labels two of the three pairs itself ('public: 0.92905, private: 0.93071' and 'public: 0.93015, private: 0.93217'); only the third pair (0.93023: 0.93168) is unlabelled. The title's 0.93017 and rank 58 still suggest that the lower numbers are the private scores.
- solutions r58 key_points: says it is not certain which number of each pair is public and which is private. The page labels the first two pairs as public then private, as above.
- solutions r58 stack: holds the token 'global-threshold'. The page says only 'default on scale is better' and does not spell out one threshold for all labels.
- solutions r1 sources, note on the Medium interview (11 CNNs, a ridge regression per network, a second ridge level, 0.93398 public), and leaderboard_note (0.93398 public for rank 1): not checked, because the direct fetch returned HTTP 403 again. Both fields already mark these as coming from a search summary.

## R

- survey.limitations: says the scripts that build the two post-processing filters were not read; depends.py was read in this check, seen_pairs.py and the split script were not.
- survey.limitations: still rests part of the field statements on a search summary that puts the organizers' baseline at roughly 0.94 AUC; that number was taken out of i3, baseline and the rank 2 key points because the post answers HTTP 403.
- solutions R/r2 sources (Medium post note): still records that the search summary gave roughly 0.94 AUC for the organizers' baseline; kept as a record of what the search returned, not checked.
- solutions R/r1 and R/r3 sources (Medium post notes): say the posts were not tried; both were tried directly in this check and answered HTTP 403.
- insights i6 winners_did and solutions R/r2 summary and key_points: say each base model trains on the first subset and the combiner is fitted on a 10% part; not checked, because the split script was not read. ensemble.R confirms com_train and dev_test, and its comment gives 10% only for the test set.
- solutions R/r1 summary and key_points (43 features, own algorithm, hand-set prior weights): not checked, the post answers HTTP 403.
- solutions R/r3 summary, key_points and what_didnt_work (dates, places at the time, tree bagger, L1-SVM comparison): not checked, the post answers HTTP 403; only rank 3, 0.98124 and 15 entries were confirmed on the leaderboard.

## socialNetwork

- leaderboard_note and survey.limitations: say the share of the test pairs behind the public board is not known; rank 1's paper (arXiv 1102.4374v1, section II-A) says a random 20% of the test set, with final results on the entire test set.
- n_teams, summary sources: 117 teams (overview page and index); rank 1's paper says 119 teams.
- baseline and solutions r4 key_points: give 0.87 AUC for a logistic regression over degrees, common neighbours, a reverse-edge flag and kNN predictors (key point: 'of this kind'); the thread, as extracted, ties 0.87 to a simple logistic regression on 'really basic predictors like # outbound and # inbound nodes'.
- solutions r1 key_points and what_didnt_work: only about 1/10 of the top Flickr nodes by out-degree were in the contest data; the paper says about 1/15.
- solutions r2 summary and key_points: say rank 2's 94 features, random forests and 0.9695 are known only from search summaries and a recap; rank 1's paper now confirms random forests over 94 features at 0.969, and arXiv 1610.07525 confirms that the random forest was the best of the methods tried.
- solutions r8 summary: says the match to the leaderboard row 'BGU' rests on the name and the score; the leaderboard row also lists the members liorrokach, faramir, michaelfire and ofrit3634, which fit the paper's authors.
- i6 title, winners_did, field_did and impact, solutions r2 and r8 key_points: about 10 and 0.64 seconds per edge; not checked, because the rank 8 paper answered HTTP 404 and no other page read gives the timings.
- solutions r2 key_points: three feature groups (similarity, influence of friends, mutual acquaintances); not checked, because no page of rank 2 could be read.

## the-icml-2013-whale-challenge-right-whale-redux

- i4 why_it_mattered and trait temporal_split: they rest on test clips falling on later days than training clips. Discussion 4722 shows only one training example (2009-03-28) and six test examples (2009-04-04), and nobody there says it holds for the whole data set. Rank 2 does say that surrounding training labels weren't available.
- i1 field_did and i3 field_did: they say rank 13 mentions neither template matching nor the released code nor the previous competition's data. Not checked for rank 13; confirmed on the thread for ranks 16 and 17 as regards template matching and the previous data.
- survey.limitations: gives training dates 2009-03-28 to 2009-03-30. Discussion 4722 shows only 2009-03-28; the source of the later date was not checked.
- leaderboard_note: says the final score is on about 70% of the test set. Rank 1's comment speaks of the 70% holdout, the leaderboard page states no share, and discussion 4866 was not read, so the 80% alternative was not checked.
- solutions r1 what_didnt_work: says the high-frequency metrics were removed. The removal of the 'oops' metrics was confirmed; the high-frequency metrics were not checked.
- solutions r2 key_points: the comb-like file sizes (multiples of 148 bytes plus a constant) were not checked.
- solutions r16 key_points: the one-hour GPU run, CUDAMat and gnumpy, and the 4 entries were not checked.

## the-winton-stock-market-challenge

- sources[] note for discussion/18645: says the weights were meant to approximate trading costs. The page says they were, 'among other things', meant to give some appreciation of trading costs in a very simple way.
- survey.limitations: says the /competitions/ form of the thread 18584 address returned a page shell. It loaded with its full text in this check.
- solutions r3 (all fields except score, public rank and entry count): content from a search summary of the interview. Not checked.
- solutions r609 (mutual information, discretized rules, slightly below the zero benchmark on both leaderboards): not checked.
- sources[] note for github.com/ceshine/kaggle-winton-2016 (Stan model, rank 15, scores): not checked.

## traveling-santa-problem

- solutions r2 summary: says moveEnds is one of the annealed moves; the write-up links simulated annealing only to methods 2, 3 and 5 (moveSegments, breakAndReconnect, fixRegion).
- solutions r2 summary and what_didnt_work: say 'no solver library' and that the author calls writing everything himself, without libraries, usually suboptimal; two readings of the write-up found no mention of libraries, only 'simple code written by me'. The 'suboptimal' remark was not asked about separately.
- leaderboard_note and solutions r2, r3: the scores 6536585.19389 and 6536987.76982 were not confirmed on a page; the leaderboard loads without rows 2 and 3 in both address forms. A web search summary repeated them, but the query contained the numbers.
- survey.limitations: calls mathieubouchard's authorship of the rank 3 post likely and not confirmed; a web search summary says that Rudolph's profile points to Mathieu Bouchard. No page read confirms it.

## two-sigma-financial-modeling

- solutions r50 key_points: says happycube encoded volatility as features 'instead of splitting the data by regime'. His comment says only 'I encoded the volatility as features' and does not mention splitting by regime.
- solutions r5 summary and key_points: say, from a search summary, that the team credits stable modelling over chasing the public leaderboard. Not checked: Medium refused the interview with HTTP 403, and the Japanese recap does not mention it. The same claim was removed from i1.
- solutions r2 key_points: the search-summary statements on why ExtraTrees and Ridge were chosen and on engineered features that could not be trusted. Not checked: the interview address redirects to the front page of the Kaggle blog on Medium.
- i1 why_it_mattered and what_separated_top: say that chance decided part of the order, and i1 credits this to 'several authors'. Not checked against the pages.
- i2 why_it_mattered: credits rank 12's Ridge models with target filtering chosen for robustness to outliers. Not checked against the page.
- solutions r15 summary and key_points: say only timestamps with a rolling deviation below 0.009 are kept. The code also has fillna(0), so the first timestamps, which have no rolling value, are kept too.

## whale-detection-challenge

- summary (and the trait noisy_labels): says the host confirmed that some labels were wrong. Discussion 4472 reports participants' concerns that some clips tagged as up-calls 'did not sound like an up-call, and vice versa' and says a tagged clip 'might actually be' another sound; it does not state outright that labels were wrong.
- i1, i2 and i5 field_did, statements about the rank 55 author (spectrogram into a random forest, one script, no use of clip order): not checked. His post is not in the extract of discussion 4254, and his repository was not fetched.
- solutions r113 key_points and summary (fitensemble with 150 to 600 learners, mean-spectrum benchmark features at 0.78): not checked. The questions put to discussion 3824 confirmed only random forests on a processed spectrum, the holdout scores and 'hardly 80' on upload.

## zillow-prize-1

- what_separated_top, solutions r1 and r5: the statements from the host's review (top four solutions could be simplified, the winner's heavy compute bought a slim edge, rank 5's ensembling was dispensable, target-based encodings only overfit) are marked as search summaries. Not checked: the Zillow page refused the direct fetch with HTTP 403. The same statements were removed from i4 and i6.
- solutions r17 summary and key_points: they say the author describes 'Constrained Similarity Fitting'. On the page the full name appears in a commenter's question; the author writes only 'CSF'.

# 第17波の保守者の抜き取りで見つけた点

保守者が `traveling-santa-problem` の 27 位の解法の欄と、27 位に触れる insight 3 件の文を、出典の GitHub の README と 20 項目で見比べた（2026-12-30 の 17:14Z ごろ。記録は `docs/guardrail_audit/spot_check_wave17_traveling_santa_r27.md`）。16 項目は合った。食い違いは無い。直していない。README の文は取得の道具の小さいモデルが抜き出したもので、保守者が全文を読んだのではない。

## traveling-santa-problem

- solutions r27 rank と medal: `27` と `silver` と書く。README には順位もメダルも無い。レコードの値がどこから来たかは確かめていない。
- solutions r27 summary: 「two TSPs」と書く。README は、経路ごとの 2 つの手順を書いている。「two TSPs」はレコードの語である。
- solutions r27 sources の note: 「2 commits without dates」と書く。取得のときに尋ねていない。

# 第18波で残った記述

2026-12-31（UTC の 03:53 から 05:42）に、第18波の 22 コンペを調査して照合した（実行 `wf_689b8260-11c`）。実験5 の波で、賞のあるコンペのうち、載っている解法が 2 件か 3 件で、まだ調べていなかったものである。照合のあとで別のエージェント（Opus）が、要約と訂正後の insight を突き合わせた。下は、そのとき直せずに残された記述（21 コンペ、46 件）。`mlsp-2014-mri` には残された記述が無い。
上の一覧と同じく、報告をそのまま載せている。Web の取得はしていないので、どれも未確認。
46 件のうち 23 件は、解法の `stack` の語についての報告である（第17波は 46 件のうち 14 件）。内訳は、最後の提出で使ったかどうかがレコードから分からない語が 12 件（うち 1 件は、採点された提出ではないとレコードが書く手順の語）、レコードのほかの場所に支えが無いか推定にとどまる語が 9 件、検索の要約だけに基づく語が 1 件、名前の付け方にとどまる語が 1 件である。この分類は保守者が報告の文から付けた。保守者は 1 件も外していない。

## 15-071x-the-analytics-edge-competition-spring-2015

- solutions r14 key_points: says that rules, headline regexes and recurring column titles filled most of the 2,408 rows without NewsDesk and that 948 stayed empty. i2 says TF-IDF clustering also filled part of them. The record does not give the split between rules and clustering, so 'most' by rules alone cannot be confirmed.

## afsis-soil-properties

- solutions r339 key_points: gives private 0.48667 for the tuned low-C SVR submission. That score would sit near rank 15 (0.48666), while the summary says the tuned SVR finals finished 339th and rank 49 already scored 0.49400. The record does not show which submission 0.48667 belongs to.
- solutions r705 key_points: says the CV RMSE (0.3 to 0.4 on most targets, 0.841 on P) was 'far below any leaderboard score'. The mean over five targets from those numbers is roughly 0.41 to 0.49, which is not far below the public 0.43621. The record does not show what the author compared.
- solutions r7 key_points: says the public script 'became the field's starting point'. The record names only the authors at ranks 339 and 705 as starting from it. Step 4 does not cover solution entries, so it was left.
- solutions r1 summary: says each model sees a 'different compressed view' of the spectrum, while key_points put the SVMs on the unscaled original or smoothed spectra. No check corrected this and step 4 does not cover it, so it was left.
- solutions r1 summary: says the blend weights were set 'by hand'. The insights and verifier notes say only that they were based on single-model quality in repeated CV and are not optimal.
- solutions r1 stack: the token continuum-removal is not mentioned anywhere else in the record, and no check removed it.

## AlgorithmicTradingChallenge

- solutions r3 key_points: 'Random forests beat his linear models at the horizons 55, 65, 75, 85 and 95'. The verifier changed the matching sentence in i1 from 'compared models' to 'checked the predictability' at these horizons, but neither the record nor the notes show whether the random forest result holds at them.
- solutions r6 stack: all four tokens describe the recipe posted after the deadline, which the record says is not the team's scored entry. The entry documents only that recipe and says so in its summary, so the tokens were kept.
- solutions r23 stack: public-leaderboard-selection names a practice that i2 calls the surveyor's reading, since the team's method and validation are not described. No check removed it, so it was kept.

## avito-prohibited-content

- solutions r4 stack ('label-subset-models', 'averaging'): the average of mixed and proved models is his best private score and not the submission that counted. The README calls the final a bagging submission, and the record does not say whether it contained the proved models, so the tokens stay.

## dato-native

- solutions r1 stack: the tokens 'xgbfi' and 'geometric-mean' appear in no other field of the record or in the verifier's notes, so the record does not show whether rank 1 used them. No check removed them, so they were left in place.

## decoding-the-human-brain

- solutions r59 stack token 'sensor-selection': the entry says that selecting a subset of sensors lowered the score, but it also says the final submission is not described, so the record does not show whether the token is wrong
- what_separated_top says rank 5 pretrains 'one autoencoder per subject', as insight i1 does, while the r5 summary and the sae_pretrain.lua source note say one pair per subject (gradiometer and magnetometer); left as is so that it agrees with the insight, which this pass may not edit

## emc-data-science

- solutions r6 stack token 'svd': the record says SVD improved the SVM on TF features (1.08 to 0.79), but not whether the 0.41 SVM or the final blend used it.
- solutions r6 stack token 'r': nothing in the solution entry, the insights or the verifier's notes says that rank 6 worked in R.
- solutions r19 stack tokens 'svd' and 'irlba': the record says he worked on SVD with irlba and called it a nightmare, but not whether a submitted model used it.

## GiveMeSomeCredit

- insights i2 title (this pass may not edit insights): says 'silver-zone authors stopped at random forest plus GBM near 0.868', while its field_did gives that ceiling for rank 33 only, a balanced random forest alone for rank 42, and simple averages of several models for rank 28
- solutions r8 stack: token ensemble-of-forests. The record says the forest ensemble (0.869023) was not selected, and it does not say what the entry behind the final 0.86898 was, so the token was kept
- solutions u1 key_points: 'He doubted that sampling or SMOTE would add much'. The check of i5 quotes only 'I didn't. Sampling or SMOTE was going to be my next approach.', so the doubt is not confirmed by the notes

## grasp-and-lift-eeg-detection

- leaderboard_note: says the three candidate submissions of rank 1 moved by at most 0.0002 between public and private. The record gives both scores only for YOLO (0.98128 / 0.98109). The verifier's note gives ranges for the three, which do not settle the movement of Safe1.
- solutions r3 summary: calls the team 'the authors of the two public scripts that most of the field started from'. The record names only some teams that used the scripts. Step 4 does not cover solution entries, so it was left.
- solutions r47 stack: 'lstm' and 'public-script' describe LSTM experiments that scored about 0.85. The record does not say which model produced the final 0.94152, so it does not show whether the tokens belong to that submission.
- solutions u1 stack: 'csp' and 'logistic-regression' name methods the team tried (0.53 and 0.7), while its final model was the public net on raw channels. The record does not say whether they were submitted, so the tokens were left.

## inria-bci-challenge

- solutions r58 stack: the token 'dropout' is not mentioned in the summary, key points or insights for rank 58, and neither the record nor the checks show whether the submitted model used it; left in place

## loan-default-prediction

- insights i1 impact (not editable in this pass): 'Teams beating the benchmark by a considerable margin ... about 10 before the thread, 45 three days later' applies the margin to both counts, while the verifier's note on i1 gives it for the 10 only
- solutions r6 stack: token 'two-stage', although the summary says the comments describe no pipeline and survey.limitations says rank 6 gives no model; no check removed it, so it was kept
- solutions r54 stack: token 'two-stage', although a key point says the post does not describe his loss model; no check removed it, so it was kept

## lshtc

- baseline: 'The winners' paper describes other participants as using a self-written kNN on tf-idf or BM25 vectors with an inverted index, labels chosen per document, hierarchy unused' was kept as the paper's statement, but no insight, quote or check in the record confirms it
- survey.limitations: 'Two later papers and the winner's thesis are known from search summaries only', but sources lists one later paper (arXiv 1502.02710) and the thesis as search_summary, and the organizers' 2015 paper as fetched (abstract only); the record does not show whether a second paper is missing from sources
- insights i2 field_did (not editable in this pass): 'No other entry read has a trained second stage', but solution u1 (Amélie, rank unknown) trained a structured-output regression on the 100 nearest neighbours of each test document

## predict-closed-questions-on-stack-overflow

- solutions r5 stack token 'vowpal-wabbit': he tried Vowpal Wabbit late, and the record says that his comment does not state what he submitted, so it is not known whether the token describes his entry
- solutions r40 stack token 'submission-averaging': he suggested averaging submission files and attached a script, but the record does not say whether his final entry was an average

## seizure-detection

- solutions r9 key_points and what_didnt_work: they say that VAR orders above 2 did not improve the classification and list VAR order 4 as not working, while another r9 key point and i1 give the best reproduced stack as VAR(2)+VAR(4)+PLV+SE at 0.924. The record does not show whether the first statement covers only VAR features used alone, so it was left unchanged.

## stayalert

- solutions r1 stack: token 'rocr' has no support in the record, which shows only a line of R by rank 1. No check addressed it, so it was kept.
- solutions r3 stack: token 'moving-average'. The slide says 'Average 7 data points', and the verifier removed 'consecutive'. The record does not show whether the average was moving or by block (an 86% cut in processing would fit blocks of 7).
- solutions r115: what_didnt_work says larger training samples (15k to 120k rows) showed a downward trend in training AUC, while key_points says that reducing the sample down to 1k rows did not change the training AUC. The record does not show how the two fit together.
- solutions r2 what_didnt_work: logistic regression, linear regression and association rules 'dismissed as a poor fit' rests on a search summary only (marked as such). The verifier could not read the post (HTTP 403), and no check covers the statement.

## stumbleupon

- solutions r81 stack token 'bagging': the record says bagging raised his private scores but not whether the selected submission (WordNet lemmatizer plus SelectKBest) used it, so the token was left in place

## text-normalization-challenge-english-language

- solutions r59 summary: says the author 'traced the gap' (0.990 against 0.996) to about 3,000 two-token words, but the record puts those words at about .003 of the data, which is only about half of the 0.006 gap. No check corrected it, step 4 does not cover solution entries, and the record does not show whether the author claimed the whole gap.

## tourism2

- Solution r2 stack token 'forecast-combination' (and the r2 half of the first sentence of what_separated_top): insight i1 says that no source read shows whether the weighted combination was used on the seasonal series, and an r2 key point says that a search summary of the team's paper places that blend in the yearly part. No check removed the method from rank 2 (i1 is supported), so the token and the already hedged sentence were kept. The team's own paper would settle it.

## ultrasound-nerve-segmentation

- sources note of github.com/jocicmarko/ultrasound-nerve-segmentation: 'The public Keras tutorial that most entries started from'. The record names only ranks 31, 57, 76 and 156 as starting from it, but the sealed insight i2 (field_did) says 'most entries' too and no check narrowed it, so the note was left in step with i2. Both need the same decision.

## wikichallenge

- solutions r9 stack: token 'bias-correction'. The record says only that he expected a correction to help and asked how the bias may be estimated; it does not show that he applied one.
- solutions r13 stack: token 'octave'. Nothing else in the record says that rank 13 used Octave, and the notes neither confirm nor remove it.

## youtube8m

- survey.limitations: says that the Kaggle posts for ranks 1, 2, 3 and 5 are short pointers to papers, but the same field says that the body of the rank 5 post was not returned and the rank 2 post was seen only as a search summary. The record does not show what the rank 5 post contains.
- solutions r5 summary: says 'each video also used as two halves' without a limit, while i8 and the r5 key point describe the half-video copies for the video-level features only. The record does not say whether the LSTM and GRU models used them too.

# 第18波の照合者が、直さずに報告した点

第18波の照合者（Opus）は、直さなかった点を作業の報告に書いた（22 コンペ、105 件）。照合者がページを読んだうえでの指摘と、「このページは読んでいない」という断りである（`not read`、`not checked`、`not fetched`、`not asked`、`could not be read`、`not verified`、`not confirmed` の 7 つの語のどれかを含むものは 50 件。語で数えた。第17波までの数え方と語の一覧が同じとは限らない）。照合者は指摘の先の記述を直していないが、そのあとの突き合わせが直したものが混じっている。どれが直ったかは数えていない。拾う前に、レコードの今の記述を見る。別の読み手は確かめていない。報告の該当する部分をそのまま載せている。

22 コンペの insight 131 件には、すべて判定が付いた（`supported` 43 件、`partial` 88 件。`unverifiable`、`unsupported`、未照合は 0 件）。照合者の報告では、取得の上限（16 回）を超えた照合者はいない。エージェントの記録で数えると、`dato-native` の照合者はページの取得 16 回のほかに検索を 1 回している。仕上げの照合は走っていない。安全フィルターが止めた応答は無い。

調査者 7 人は、出典の網羅が足りないとして `ISSUES` を返した（`AlgorithmicTradingChallenge`、`decoding-the-human-brain`、`emc-data-science`、`mlsp-2014-mri`、`stayalert`、`tourism2`、`wikichallenge`）。どれもレコードは書かれていて、足りない点はレコードの `limitations` にある。足りなさが大きいのは次の 3 件である（調査者の報告による）。`tourism2` は、チーム自身の解法の文書を 1 件も読めず、insight 4 件はどれも第三者の記事に基づく。`emc-data-science` は、1 位から 5 位の手法が読めず、insight 6 件はどれも 6 位と 7 位に基づく。`stayalert` は、上位 3 チームの文書を直接は読めず、第三者のスライドと検索の要約に基づく。3 つの探し方のどれかが記録に無い調査者はいない。報告とファイルの件数は 22 コンペとも合っている（監査の記録 `docs/guardrail_audit/wave18_transcript_audit.txt`）。保守者は確かめ直していない。

`youtube8m` の調査者は、1 位のスレッドの取得で、取得の道具の小さいモデルが抜き出しの指示を「ページに埋め込まれた指示」と受け取り、短い要約だけを返したと報告した。調査者は、問いの書き出しを変えて取得し直している。

PDF の出典は、第17波と同じ読み方がされた。21 のエージェントが、取得の道具が保存したファイルを Read で 82 回読んだ。ワークツリーの外で読まれたほかのファイルは、作業の決まりを書いたファイル（`worker.md`、132 回）と、この環境の注意を書いたメモのファイル（2 回）だけである（保守者がエージェントの記録から数えた。監査のフラグは 0 件）。手順の問題として報告された行は 147 行、タクソノミーに無い値の報告は 26 行である（`logs/kaggle_kb_recipe_problems_2026-12-31.tsv`、`logs/kaggle_kb_taxonomy_gaps_2026-12-31.tsv`）。

## 15-071x-the-analytics-edge-competition-spring-2015

- solutions r2 key_points: lists log(WordCount), hour, weekday, weekend flag, month and day of month as features; the final rf and nnet formulas in nnet2.R use only hour, WType and WordCount of these (weekday and month appear in an rf call whose output is not used).
- solutions r852 summary: says the author built 20 models in two nights; the README says Models.R holds a series of 20 models, not all submitted, and that the author worked 2 nights on creating models for submission.
- solutions r14 key_points: says 4 of the 6 Ward clusters were mapped, with TF-IDF settings min_df 0.005 and 1-2 grams; not checked.
- solutions r14 score: calls 0.93613 the Kaggle score of the final blend; the notebook does not say whether it is public or private.
- summary: 6,532 training and 1,870 test articles (also used in why_it_mattered of i1 and i4); not checked.

## afsis-soil-properties

- solutions u1 (yag_ays), sources note, summary and last key_point: say the private rank was in the 600s. The blog gives this only in its title, which the author calls bait ('タイトルは釣りです'); the body gives no final rank.
- baseline: says a large part of the field submitted the public script or a tuned variant. Not checked, no page I read was asked for it.
- solutions r1 summary and key_points: say SVM cost 1,000 to 10,000, PLS with 100 to 200 components, and per-depth models with spatial covariates. Not checked against main.r.
- solutions r5 key_points and what_didnt_work: KazAnova's model list (ridge on log(y+7.5), linear SVR on every 20th column, Encog networks) and the stacked models that failed on the public leaderboard. Not checked.

## AlgorithmicTradingChallenge

- solutions r5 what_didnt_work: says 'Reweighting the training rows to match the time distribution of the test set'. The page (thread 1236) says only that the testing set was biased towards observations from the beginning of the day and that 'Attempting to correct for these variations did not aid my model'; it does not name reweighting.
- solutions r5 stack: has the token 'data-cleaning'. The page describes a 3 standard deviation outlier filter that found very few observations outside the threshold, and no cleaning pipeline.
- solutions r4 key_points: the shares with log errors (3%, 11%, 35%) and the statement that linear regression ran out of predictive power around event 45 were not checked.
- insight i4 why_it_mattered: '102 securities' was not checked against a page.
- baseline: the reading of the organizers' baseline as an RMSE near 0.86 from a comment in pence was not checked.

## avito-prohibited-content

- solutions r43 sources, note of the fastml post: says the post recaps the forum posts of ranks 1, 2, 5 and 24. The fetch of that page found ranks 1 and 2 and an unattributed kNN with cosine similarity, and no mention of ranks 5 or 24.
- solutions r8 summary: calls the team 'A team of three on Vowpal Wabbit'. In thread 10178 Triskelion names VW for one model and '(quantile) regression' for the other, and does not say that all models are VW. The wider claim rests on a search summary and was not checked.
- i3 field_did, baseline, and solutions r4 and r8: statements taken from search summaries of the rank 8 recap (single VW model near 0.98, two averaged VW models enough for the top 10%, no VW entry above rank 4, --nn 10, peak at 9th on public). Not checked: mlwave.com does not resolve.
- solutions r1 sources, note of the Medium interview: search-summary statements, not checked. The survey got HTTP 403 there and the page was not requested again.

## dato-native

- Not checked: i1, i4, i5 and solutions r1 (summary, key_points, what_didnt_work, sources note) keep clauses labelled as search summaries of the rank 1 interview: XGBoost alone worth a top-10 place, about four weeks on about 55 cores, n-grams picking up dates and URLs, weighted rank average of meta-models. The interview could not be read.
- Not checked: i3 and solutions r2 (summary, key_points) keep clauses labelled as search summaries of the rank 2 interview: hashed pairs of nearby words, suffix array, 6:1 weighting, 0.99017. The interview could not be read.
- Not checked: i3 why_it_mattered and transfer, and solutions r2 key_points, say without a label that the substrings are selected by document frequency. The answers I got from the thread confirm 30,000 substrings but quote nothing on how they were chosen.
- Not checked: i3 field_did and solutions r7 on HashingVectorizer, Naive Bayes feature selection and validation AUC near 0.984. The README of github.com/sjuvekar/Kaggle-Dato was not fetched.
- Not settled: i2 field_did credits 'barely make 0.93' to a participant using a Random Forest on the benchmark code. The thread has 'We could barely make 0.93 with multiple attempts', and the page reader attributed it to Little Boat (rank 4) without a clear author or model.
- solutions r14 sources note says the post carries a 14th-place badge. The page reader found no badge and no author name on that post, only the text 'I ended up at 14th'.
- what_separated_top says rank 2's two models used 'features nobody else built'. The record itself says that rank 1's interview lists skipgrams among what worked, according to a search summary.

## decoding-the-human-brain

- survey.limitations: says the rank 5 README does not say whether its autoencoders were also trained on test subjects. The rank 5 file sae_pretrain.lua answers this: its subject list runs from 1 to 23, one autoencoder pair per subject, so test subjects 17 to 23 are included.
- survey.limitations: says '24 fetch calls were made' and that the public/private split by subject rests on the rank 5 README alone. The public leaderboard page says it covers about 43% of the test data, which fits 3 of 7 subjects.
- leaderboard_note: gives rank 5 as 0.7080 public to 0.6900 private. These are the SAE scores in the README; the public leaderboard shows 0.71201 for nagadomi (6th on public).
- i5 field_did and baseline: say the public script keeps the benchmark's first 0.5 s. The page of thread 7805 only says 'we repeat a similar process' and does not state the window. The linked script code was not read, so this was not checked.
- solutions r59: the rank 59/267 and the repository contents were not checked, because github.com/kevin-keraudren/kaggle-MEG was not fetched.
- leaderboard_note and solutions r3: the claim that rank 3 climbed 21 places was not checked. The public leaderboard extract did not show Nathan Hammes, and no page read had a rank-change column.

## emc-data-science

- survey.limitations: says rank 7's comment on the 130 empty documents was read through the summarizing model and not verbatim, and the i5 evidence note says no verbatim quote was kept. The thread extract now gives the sentence as 'After that I removed 130 empty documents from the training set and got 0.38181.' It was still read through WebFetch's model.
- solutions r7 what_didnt_work: says chi-square selection was tried and that removing features was too slow to compute. The page extract confirms that he tried it and gives no result; the 'too slow to compute' part was not checked.
- i5 field_did: thread 2347 'Test dataset - Files without terms' was confirmed by title only and not opened, so what other participants did with empty rows was not checked.

## GiveMeSomeCredit

- solutions r5 key_points: says the author states that low trust in the public board 'cost a top-3 finish'. The page (discussion/1166) says the leaderboard 'did steer us away from our best ensembling approach' and 'finishing just out of the money is quite annoying', and names no placement that was lost.
- solutions r1 summary and key_points: the statements marked 'by a search summary of the interview' (cross-validation decided which methods stayed, late merge, roles of the three members, Eu Jin Lok's features) were not checked, because the Medium interview refuses the direct fetch with HTTP 403.
- baseline: the 'benchmark' score 0.864249 and its rank of about 386th were not checked.
- n_teams 924: not checked. The leaderboard page shows 49 rows and no team total.
- solutions r7 key_points: the preference for a submission limit of around 50 and a single final pick was not checked.
- solutions r28 key_points: the feature ideas and 'regression was more useful than classification' were not checked.

## grasp-and-lift-eeg-detection

- leaderboard_note: says the single models that ranks 1 to 3 report moved by at most 0.002 between public and private. The rank 1 README has FBLCA_LDA at 0.92700 public / 0.93165 private (0.0047) and CNN_1D_FB30 at 0.93845 / 0.94120 (0.0028).
- what_separated_top: says ranks 2 and 3 trained on multi-second raw windows. Tim Hochberg of rank 3 reports light filtering of very low and very high frequencies (discussion 16098), and the pages read give no window length for rank 3. Discussion 16288 was not read, so the window length is not checked.
- i2 title and why_it_mattered: the multi-second window (4 to 7 s) is confirmed for ranks 2 and 31 only. For rank 3 it is not checked, because discussion 16288 was not read.
- solutions r3 key_points: gives the best single net as 0.97117 public / 0.97088 private, as in discussion 16098. The rank 3 write-up gives 0.97147 private for its best single net.
- solutions r5 summary: says Bag of EEG stacked twice per subject. Jiwei Liu's post ties 'for each subject' to the linear models and the first XGBoost only, and does not say it of the second XGBoost.
- solutions u1 key_points: says the public net script scored 0.89 on raw channels. The NYC post credits Tim Hochberg's script in the section on the final 0.91 model and does not tie it to the 0.89 run.
- i2 field_did and baseline: say the two public scripts trained one model per subject. Not checked, because the scripts were not read.

## inria-bci-challenge

- solutions r18 summary and key_points: say the entry lost 2 places from public to private, as inversion's comment states; the leaderboard page shows rank 18 up 6 places.
- leaderboard_note and solutions r5: rank 5 rose from public rank 63, as his comment states; the leaderboard page shows it up 53 places, which would be public rank 58.
- leaderboard_note and solutions r17: public place 154 and private place 25 come from Rob's comment; the leaderboard page shows rank 17 up 127 places, which would be public rank 144.
- solutions r128 summary and leaderboard_note (also i2, i3, i4, i7): say the entry fell 111 places; the page says 'a drop of 111 in my leader board score', which I read as places.
- what_separated_top: says that public leaderboard or leave-one-subject-out scores sank the teams at ranks 58, 113 and 128; rank 113 names 10-fold CV (0.78) and a public score that was close to it.

## loan-default-prediction

- what_separated_top: says ranks 2 to 4 'blended several loss regressors'; rank 3's PDF says his winning model is 'a single model without ensembling', as solutions r3 also says.
- solutions r131 summary and key point: say PCA and ICA on 10 to 20 columns recovered f527 - f528; his comment in thread 7398 says those small sets already included the golden features.
- solutions r4 key point on the regressors: lists linear, random forest and gradient boosting on cloglog-transformed losses plus two models on inverse-transformed losses; the extract of his comment in thread 7398 describes a linear model and gradient boosting on complementary log-log transformed losses. The README wording on this point was not checked.

## lshtc

- leaderboard_note: says bronze is shown from rank 24 down to at least rank 48 (0.16567); the leaderboard page shows bronze down to rank 47 and no medal for rank 48.
- what_separated_top: says the rest of the field read here ran similarity search only; in the thread Amélie (rank unknown) trained a structured-output regression on top of the 100 nearest neighbours.
- insights i3, evidence note for the discussion thread: says anttip's 'a little bigger and more diverse' compares with the team's LSHTC3 system; the page extract gives the sentence without an explicit comparison to LSHTC3. The surrounding text was not checked further.
- solutions r7 (and the rank 7 statements in field_did of i2 and i5): rest on a search summary; the comment of Dmitriy Anisimov was not on the thread page under the /competitions/ address, so this was not checked. Only his score 0.27966 and 9 entries were confirmed, on the leaderboard.

## mlsp-2014-mri

- sources[leaderboard].note: says the entries column was read from an unlabeled number in each row; the page's table header reads 'Team Members Score Entries Last Solution', so the column is labelled.
- survey.limitations: says the entry counts per team come from an unlabeled column of the leaderboard extract; the page's table header names the column 'Entries'.
- solutions r2 what_didnt_work: the first item says boosted trees did not beat the SVM (the README says so), and the second says the write-up names boosting as left out; the write-up says 'I did not even try more advanced techniques like boosting', so rank 2's two pages contradict each other.
- solutions r2 what_didnt_work: says the write-up names hierarchical models as an option left out; the text read from the write-up names boosting, SCAD-SVM, Elastic Net and recursive feature elimination, and hierarchical models are named in the GitHub README instead.
- i3 transfer: calls DWD a linear method; the rank 3 write-up does not say whether DWD is linear. Not checked against another source.

## predict-closed-questions-on-stack-overflow

- insights i4 title: says carrying the frozen pipeline through the second stage 'was worth more than modelling'. The FastML post does not say why its author's 2012 entry scored 0.61918, so the pages neither confirm nor contradict this reading. Not checked further.
- insights i2 field_did and solutions u1: the policecar repository (random forest, linear discriminant analysis and gradient boosting on 35 features, 'top 25%') was not read again. Not checked.
- baseline and leaderboard_note: say the shared recipe scored about 0.18 on the public leaderboard. The FastML post gives 'around 0.18' without naming the leaderboard. Thread 2818, which the record cites for it, was not read again. Not checked.
- baseline and the r40 source note: date the FastML post 5 October 2012 'by a search summary'. The page itself shows 2012-10-05, so the date is confirmed.
- leaderboard_note and solutions r10 score: 0.32885 for rank 10 comes from a search summary. The leaderboard extract again had no row for rank 10; ranks 9 and 11 put it between 0.32849 and 0.33401. Not checked.

## seizure-detection

- solutions r2 summary and key point: say the networks are 'averaged'; section 4 of the team's report says blending started with uniform weights and then raised or lowered the weight of individual models.
- solutions r112 summary, key points and what_didnt_work, and i5 field_did: say the submissions scored about 79%; the author's comment in the rank 8 thread calls it 'around 79% accuracy', so it may not be the competition AUC.
- solutions r4 and r6 score: 0.95599 and 0.95238 private; Table 3 of the hosts' paper gives 0.95600 and 0.95239. The leaderboard page was not read again.
- leaderboard_note: scores at ranks 40 and 49, the medal boundaries and the entry counts come from the leaderboard page, which this check did not read; not checked.
- solutions r17 team name (Joseph Munaretto) and private score 0.94454: rest on the leaderboard row, which this check did not read; not checked.

## stayalert

- i6 field_did: says a forum participant (dchudz) used lagged values. No such name on discussion/305 or on the write-up page (discussion/328), and the insight cites no page for it. Not checked elsewhere.
- solutions r2 what_didnt_work: says logistic regression, linear regression and association rules were dismissed as a poor fit (search summary). Not checked, rank 2's Medium post returned HTTP 403.
- solutions r3 what_didnt_work: says removing momentary near-zero values made AUC slightly worse. Slides 53 and 54 do not mention it, and rank 3's Medium post returned HTTP 403, so not checked there.
- what_separated_top: says the leaderboard returned scores 0.1 to 0.2 lower. In discussion/305 the gap of rank 77 starts at about 0.07 (0.831 against less than 0.765).
- solutions r115 stack: has the token 'trial-level-holdout'. The post advises splitting along trial lines but does not say how his own 20% was drawn.
- survey.limitations: says the Medium posts of ranks 2 and 3 were not requested (the source notes of r2 and r3 say the same). This check requested both directly and got HTTP 403 for each.
- survey.limitations: says three of the six insights are secondary. The record marks four as secondary (i2, i3, i4, i5).

## stumbleupon

- i2 field_did: says that, by a search summary of the rank 81 author's blog (mlwave.com), submission selection cost him a top 10% place. Not checked: the page was not fetched.
- solutions r2 summary: gives '5 * h1 + title' as an example of a weighted tag set. Not confirmed: the extract of the 'What did you use?' thread says the post does not contain it, and the README was not asked about this exact formula.

## text-normalization-challenge-english-language

- survey.limitations: says that rank 7 is known 'from a repository front page and a university news post without method details'. The README of the translation subproject was read in this check and gives OpenNMT, the dictionary, and the post-processing, for the Russian track.
- solutions r7 stack: the token 'postprocessing' is documented for the Russian-track code only. No page read says that the English entry used it.
- solutions r21 key_points and the note of its source 43889: 'where the rule of normalization can be defined, write it' and 'rules first'. The comment only implies this. It asks 'why do you need to use machine learning?' and says that machine learning helps on hard-defined or ambiguous cases.
- sources, medium.com recap: the note on hand-written grammar work, the accuracy gap to Google's baseline, and the per-class marks of ranks 1 to 3 was not checked. The page answered HTTP 403.
- baseline: the title 'bigdata trick or treat LB 0.9954' of the public kernel was not checked. The rank 21 write-up links the kernel, but its text does not show that title.

## tourism2

- leaderboard_note and survey.limitations: say that no source read shows whether a public and a private part existed. The organizers' paper (robjhyndman.com/papers/kaggle.pdf, section 2) says the public leaderboard used a sample of 20% of the series for each frequency. The shake-up is still not given.
- n_teams, summary and baseline: say 42 teams. The leaderboard page also shows 42, but the organizers' paper says 44 teams competed in stage two and that 11 of them improved on the benchmarks, while the leaderboard puts the benchmark entry itself at rank 11.
- solutions r1 key point 3: says quarterly MASE 1.364 was first on that subset, from a search summary. The text of the organizers' paper calls Sali Mali the winning team for quarterly data at 1.364, but its Table 1 gives Stratometrics 1.360. The paper has now been read, so the words 'search summary' are out of date.
- solutions r1 key point 4: says that at horizon 1 this was the only entry to beat the benchmarks on both MASE and MAPE. The organizers' paper says this of the monthly data only. On quarterly data it says all top five teams did so at horizon 1, except Lee C Baker (both measures) and Stratometrics (MAPE).
- solutions r2 summary and key points 4 and 5: statements taken from a search summary of the Baker and Howard paper (one algorithm without tuning by hand, the blend belonging to the yearly part, the ranks per part). Not checked, because ScienceDirect answered HTTP 403. The organizers' paper does confirm first place on the yearly data.
- sources, note of https://www.monash.edu/.../wp3-11.pdf: says the content is from a search summary only. The same paper was read in full at robjhyndman.com. The Monash address was not tried again.

## ultrasound-nerve-segmentation

- survey.limitations: says rank 6 (bobutis) wrote that its solution is two models with different tasks; the comment says 'a single model (well two models each doing a different thing)'.
- solutions r10 summary and key_points: call 0.67 to 0.68 the U-Net baseline; the comment gives that score with flip and rotation augmentation already added.
- i4 why_it_mattered: says a mask predicted at 80 to 128 pixels is enlarged about four to seven times; from 128x128 to 420x580 the factor is about 3.3 to 4.5, so the lower end should be about three. This is arithmetic, not a page contradiction.
- leaderboard_note: the scores of ranks 1, 2, 3, 11, 12 and 49 were not checked, because no insight uses them and the leaderboard was not fetched.

## wikichallenge

- solutions r13 stack: the token 'uniform-user-sample' stays. Thread 719 describes a list of users whose edits were fetched in random order, limited to users with at least one edit in 2001 to 2010, and does not call it a uniform sample.
- solutions r2 key_points: the ratio 'about 100:1 for low' total edits was not checked. The extracts of his page confirmed the factor of 3 to 4 and the 25:1 ratio for high totals, but did not quote the 100:1 figure.

## youtube8m

- solutions r5 summary: says 'each video also used as two halves' as if for all three model families; the paper (Section 2.2) says the halves yielded extra sets of video-level data, so they fed the video-level MoNN models.
- solutions r5 key_points and i8 impact: give the LSTM family 0.83482 private, as Table 4 of the paper does; Table 2 of the same paper gives 0.83489 private and 0.83482 public, so the paper contradicts itself.
- solutions r2 key_points: 'No data augmentation', as Section 1 of the paper says; Appendix A lists model 11 as an 'LSTM model with data augmentation by random sampling 50% of the frames'.
- solutions r2 summary: 'everything was merged by an attention weighted stacking network'; the final submission (Appendix A, model 80) averages two such stackers, one on 57 models and one on 74.
- leaderboard_note: scores of ranks 6, 11 (gold cutoff) and 49 come from the leaderboard page, which I did not fetch; not checked. No insight uses them.

# 第18波の保守者の抜き取りで見つけた点

保守者が `dato-native` の 71 位の解法の欄と、71 位に触れる insight 5 件の文を、出典の GitHub のリポジトリと 17 項目で見比べた（2026-12-31 の 05:47Z ごろ。README と、スクリプト 1 本を取得した。記録は `docs/guardrail_audit/spot_check_wave18_dato_native_r71.md`）。14 項目は合った。食い違いは無い。直していない。ページの文は取得の道具の小さいモデルが抜き出したもので、保守者が全文を読んだのではない。

## dato-native

- solutions r71 summary: 単語は「訓練ファイルの単語の数の表から選んだ」と書く。README には選び方が無い。スクリプト `FeatureSelection_Words.py` は、よく出る 100 語から Random Forest の重要度で 45 語を選んでいて、中身は合う。ただし欄の出典の注は「README とファイルの一覧」としか書いていないので、この記述がスクリプトから来たことはレコードから分からない。
- solutions r71 team と medal: GitHub の名前と `unknown` と書く。リポジトリにはチーム名もメダルも無い。リーダーボードは見ていない。

# PR 21 の検証者が、第18波のレコードで見つけた点

作者ではない検証者（Opus）が、PR 21 の検証で、第18波のレコード 2 件（`stayalert` と `ultrasound-nerve-segmentation`）を、照合者の注と読み比べました（2026-12-31）。`stayalert` には食い違いが無いと報告しています。下は `ultrasound-nerve-segmentation` の 1 点です。保守者はレコードの該当する箇所を読んで、指摘のとおりであることを確かめました。出典のページは読み直していません。レコードは直していません。`i1` の題と `i2` の文は照合の対象で、変えると照合のやり直しが要ります。`what_separated_top` は照合の対象の外なので、そこだけを狭めることはできますが、insight と食い違わないよう、まとめて直すときまで触れていません。

## ultrasound-nerve-segmentation

- `what_separated_top`、insight `i1` の題、insight `i2` の `field_did`: 5 位と下位の差を「規則の調整」に置いている（「the tuning of the rule ... marks the step above that」）。5 位の +0.03（0.69342 から 0.72499）は、探索した値の規則と、規則なしを比べた数で、探索と固定の値を比べた数ではない。同じ insight は、固定の値で探索していない 31 位の規則に +4.5% を記している。`i1` の題は、5 位を 57 位の +0.004（調整なし）とだけ比べている。定石 `tune-decision-thresholds-on-oof-predictions` は、この限界を書いている（「the pair compares the rule with its searched parameters against no rule, not a search against fixed values」）。レコードには、その断りが無い。
