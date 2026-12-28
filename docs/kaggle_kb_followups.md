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

次の 4 コンペは、照合が終わっていない（未照合の insight は計 18 件）。

- `stanford-ribonanza-rna-folding`（7 件すべて未照合）: 照合者の応答を、モデルの安全分類器が途中で止めた。照合ファイルは無い。別のモデルや別の手段でのやり直しはしていない。やり直すか、レコードを外すかは、利用者が決める。それまで照合に回さないよう、`survey/kaggle_kb/queue/blocked.jsonl` に載せてある。
- `open-problems-multimodal`（6 件）、`humpback-whale-identification`（4 件）、`image-matching-challenge-2024`（1 件）: 取得の上限（16 回）で止まった。前の 2 件は上限を超えてから気づいて止めている（17 回と 18 回）。まだ読んでいないページは、開発ログ（`logs/Log_2026-12-29.md` の第5波の節）に並べてある。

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
