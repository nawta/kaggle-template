# 記録の点検（Codex、gpt-6.3-astra）: 第4波、定石の更新、指示書の変更

2026-12-29 に、コミット `1ca51e0` の写しをリポジトリだけ渡して点検させた（会話の記録は渡していない。読み取り専用）。
対象は、判断の記録の `2026-12-28T15:40:00Z` 以降の 18 行、開発ログの第4波以降、3 つの指示書の差分。
下は出力をそのまま載せたもの。対応は `logs/Log_2026-12-29.md` と判断の記録にある。

## Weak or misleading evidence

- **17:58:39Z · kb-survey** — The 16-call verification budget was exceeded by at least one agent. `logs/kaggle_kb_runs_2026-12-29.tsv:30` records 17 proxy calls for CHAMPS and still marks it `PASS`.
- **17:58:39Z · kb-survey** — The reported 41 unresolved statements include a status message describing completed work (`docs/kaggle_kb_followups.md:446`). I count 41 bullets but 40 substantive issues in this wave, across 21 records.
- **17:58:39Z · kb-survey** — The taxonomy log contains 42 reports from 17 competitions, but these are neither distinct values nor necessarily missing concepts. Some rows contain multiple proposals and others describe an unsuitable existing classification.
- **18:06:54Z · kb-survey / guardrail-fix** — The later 18:33:54Z audit correctly revises the insight split to 166 new and 53 older. The `mktemp` correction from five agents to four depends on external transcripts, and commit `7553a2d` retains the original five.
- **18:31:04Z · audit** — The three named supported verdicts genuinely contain unchecked scores, but the search missed other wording. The distinction between a score skipped in this pass and one never independently confirmed matters for G.

## Verification without retained proof

- **15:40:00Z / 17:58:39Z · kb-survey** — The queue selection and resulting 24 records are reproducible. The workflow journal and notification for `wf_50e63095-a37` are external, including the concurrency limit, stop mechanism, elapsed time and token accounting.
- **17:58:39Z · audit / guardrail-fix** — The 72-agent action audit, 397 Bash entries, 38 calls by the flagged verifier, six-point source recheck, Medium refusal sequence and absence of further attempts depend on external transcripts or Claude's own fetches.
- **17:58:39Z · kb-survey** — The claimed 12 successful alternate-address retries and 15-minute cache explanation have no retained per-agent evidence. The taxonomy TSV records a different set of observations.
- **17:58:39Z / 18:28:12Z · kb-survey** — Neither 396-test run has retained output for these commits. `docs/guardrail_audit/final_checks.txt:3–22` covers the earlier `adbd301`.
- **18:06:54Z / 18:28:12Z · kb-survey / audit** — The pattern workflow's fixed assignments, actual sequencing, individual citation reviews and 889-call action audit depend on `wf_3612d926-e0d` and external transcripts. The aggregate TSV reconciles to the net 211 citations, but cannot establish which edits were reviewed.
- **18:06:54Z · guardrail-fix** — The successful scratch-directory trial is an unretained command result.
- **18:33:04Z · kb-survey** — Wave 5's launch, assignments and five record rechecks covering six insights rest on external `wf_660f9cca-49b`. No wave 5 output is present here.

## Risky decisions

- **18:33:04Z · kb-survey — Scope and cost are insufficiently visible.** The earlier 21.75M subtotal plus 7.30M and 3.12M gives **32.17M subagent tokens** before wave 5, excluding reviews and lead turns. The additional 7.5M estimate brings projected spending to 39.67M.
- **18:31:04Z / 18:33:04Z · kb-survey** — Continuing without renewed approval is explicit, but the launch rationale quotes 0.30M per competition while wave 4 including patterns cost approximately 0.434M each. The original approval conversation is unavailable, so its spending boundary cannot be established here.
- **18:31:04Z · kb-survey** — Updating patterns every second wave assumes savings without measuring a combined pass. It also leaves existing patterns exposed to corrections made during the intervening wave.
- **18:28:12Z · kb-survey** — Accepting the pattern pass before resolving known source discrepancies propagated some unchecked details into reusable rules. The Ariel silver scores are a concrete example.
- **18:28:12Z · kb-survey** — The manual `leak_exploitation` tag is defensible for OTTO, but also filters out legitimate historical labels from Data Science Bowl. The two cases have materially different implications for reuse.
- **18:28:12Z · kb-survey** — `calibrate-trust-in-the-public-leaderboard.json:4–5` now covers 65 competitions and has a 7,658-character applicability field. The acknowledged problem of an overly broad rule grew substantially during this pass.

## Gaps

- **`verification/ariel-data-challenge-2024.json:10`** — The silver private scores were never reread in this check. Both `patterns/check-simple-and-classical-methods-before-deep-models.json:5` and `patterns/use-the-domains-forward-model-to-make-data.json:5` repeat 0.626–0.634 without that qualification.
- **`docs/kaggle_kb_followups.md:372,390,412,436,442,457–458`** — The consistency readers explicitly found discrepancies inside insights they were forbidden to edit. Several retained verdicts and pattern citations therefore coexist with documented counterevidence.
- **`logs/kaggle_kb_taxonomy_gaps_2026-12-29.tsv:2,28`** — Ariel uses `robust_validation` for trusting the leaderboard over local validation, reversing the taxonomy definition. NeuroGolf uses `no_hidden_test` despite hidden correctness cases (`taxonomy.json:81,140`).
- **`TODO.md:10`** — The claimed missing-page notes are absent for Tweet i5. Its verification file skips directly from i4 to i6, while the development log identifies rank 42 as the missing page.
- **`tools/kaggle_kb.py:592–615`** — Validation permits unchecked, unverifiable and some stale pattern citations. Today's citation counts pass the stricter rule, but subsequent verification changes can invalidate that assurance silently.

## Claims A to G

| Claim | Finding |
|---|---|
| A | **Holds.** Git reports 0 behind and 60 ahead of `feat/kaggle-kb-brushup`. |
| B | **Counts hold.** 93 competitions, 1,082 solutions, 659 insights, 115 patterns. 655 verdicts comprising 201 supported and 454 partial, 4 unchecked, 0 unsupported or unverifiable. Complete rereading of every covered claim is unproven. |
| C | **Holds.** 597 distinct insights, 936 citations, 93 competitions. 188 supported and 409 partial. Four patterns have zero competitions and seven have one, all with external evidence. |
| D | **Holds.** `a0744ea` added 12 and modified 65 pattern files. Comparing parsed parent and child JSON found zero removed citations, changed IDs or removed evidence entries. |
| E | **Holds.** Five Medium URLs across the three records, four `search_summary` and one `not_accessed`. Zero insight or solution citations. The historical fetch sequence remains external. |
| F | **Holds.** Both commands exited 0. The two existing warnings concern Santander i1's contrast and Santa 2023 i2's verification URL. |
| G | **Partly holds.** Five unread/refetch phrase variants returned 120 notes. My score-focused screening found 25 impact-related candidates, including 20 partial and **five supported**. The exact original query is unavailable. |

- **18:31:04Z · audit** — The stated ICR i4/i5 and Lish-MoA i1 are confirmed. Additionally, `verification/cassava-leaf-disease-classification.json:24` and `verification/eedi-mining-misconceptions-in-mathematics.json:24` explicitly name scores skipped in this pass.
- **`7f7a73a:verification/cassava-leaf-disease-classification.json:24,38` / `b4a86fc:verification/eedi-mining-misconceptions-in-mathematics.json:21`** — Earlier checks provide some corroboration for Cassava and explicit confirmation of EEDI's deck title. Three is plausible under a narrower historical-confirmation criterion.

## Patterns sampled

- **New — `combine-models-in-a-shared-unit-before-the-decision-step.json:4–12`** — HCT i8 and Tweet i6 support combining components or character probabilities before decoding. Feedback Prize 2021 i4 is a genuine counterexample, appropriately identified, and the unread HCT rank 1 detail is qualified.
- **New — `feed-interacting-entities-as-an-unordered-set-in-a-relative-frame.json:4–13`** — NFL Big Data Bowl i1 and CHAMPS i2 directly support the relative representation. CHAMPS i1 supports the attention architecture, with the coordinate and augmentation exceptions correctly preserved.
- **New — `read-each-target-from-a-checkpoint-or-copy-chosen-for-it.json:4–14`** — Lish-MoA i3, Parkinson's i6 and CHAMPS i4 all fit. The pattern correctly distinguishes checkpoints, weighted variants and fine-tuned copies, and acknowledges the selection confound.
- **New — `set-the-direction-for-coding-agents-with-rewrites-and-targets.json:4–14`** — NeuroGolf i1 and i2 support rewrites and explicit targets. BirdCLEF 2026 i8 supports human modeling decisions, with no isolated estimate of their effect.
- **Additional finding — `show-each-row-its-siblings-or-predict-the-group-in-one-pass.json:5`** — Feedback Effectiveness i1, NBME i4 and NFL Contact i6 support grouped prediction. The pattern nevertheless calls rank 6's 0.608 baseline row-wise despite the verifier explicitly disputing that interpretation (`verification/feedback-prize-effectiveness.json:10,74`).
- **Changed — `decompose-the-task-and-try-a-second-framing.json:5`** — Overstates Bengali.AI i1 by attributing explicit routing to rank 1. Its supported verdict says the routing was not spelled out (`verification/bengaliai-cv19.json:10`).
- **Changed — `pseudo-label-the-hidden-test-inside-the-notebook.json:4–5`** — The added Deep Past i7 example stays within the record, including the abandoned same-model attempt and absence of an isolated gain. The pre-existing assertion about what most teams assume remains unsupported.
- **Changed — `select-models-on-a-stable-proxy-of-a-noisy-metric.json:5–9`** — NFL Contact i7 supports the added warning about MCC peaking later than AUC. The retained instruction to use proxy-based early stopping remains too categorical given that example.

## Records sampled

- **`competitions/tweet-sentiment-extraction.json:393–635`** — All six insights describe the field. The lower-ranked comparisons in i1/i5/i6, cross-write-up absence in i2 and winner statement in i4 are reasonable, while i3's public baseline is established indirectly through write-ups.
- **`verification/tweet-sentiment-extraction.json:7–38`** — Neither supported verdict, i1 or i4, names an unread page needed for its covered claims. The unread pages in i1 concern field comparisons, i5 is correctly unchecked, and i6 retains the disputed RoBERTa-base detail.
- **`competitions/neurogolf-2026.json:358–545`** — All eight insights describe contrasts. The lower-rank accounts generally support i1 and i3–i7, but i1's “every task” contradicts its note, and i8's assertion about all eleven other write-ups extends beyond the checked absence.
- **`verification/neurogolf-2026.json:10–17,59`** — The sole supported verdict, i2, has the relevant prompt figures confirmed. Its unread ranks 17 and 36 concern the field, and its ablation establishes an earlier baseline without quantifying the achieved target-based improvement.

## Brief changes

- **`VERIFY_BRIEF.md:17,26–28,69`** — The new instruction to remove an unread number and judge the remainder conflicts with the existing requirements to leave budget-exhausted claims unchecked or mark inaccessible evidence unverifiable. It can improve verdict counts by shrinking claims.
- **`PATTERN_BRIEF.md:78–96`** — Keeping all earlier citations conflicts with removing citations that fail the stricter verdict rule. Restoring rejected citations to preserve an older pattern's two-competition minimum can retain precisely the evidence the reviewer rejected.
- **`PATTERN_BRIEF.md:79–81,91–93`** — Requiring every citation to show the stated rule conflicts with explicitly citing counterexamples. Supporting and contradictory citations need distinguishable treatment.
- **`SURVEY_BRIEF.md:21,27,36,68` / `VERIFY_BRIEF.md:15–19`** — The direct-fetch refusal restriction is useful, but alternate-address retry instructions need an explicit precedence rule for refusals and rate limits. The survey brief also gives competing access labels for blocked pages with available search summaries.
- **`SURVEY_BRIEF.md:33,67`** — Taking a team name from a write-up URL conflicts with leaderboard-based attribution when the slug contains an author, title or outdated identity. `competitions/neurogolf-2026.json:146–149` illustrates why URL-derived metadata needs qualification.
