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
