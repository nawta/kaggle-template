## Weak or misleading evidence

- **2026-12-29T22:40:13Z kb-survey** — Only Avito’s rank-1 interview returned HTTP 403. The surveyor explicitly says rank 3 was never attempted (`logs/kaggle_kb_recipe_problems_2026-12-30.tsv:635`, `competitions/avito-duplicate-ads-detection.json:150`). The decision, `logs/Log_2026-12-30.md:269` and `docs/kaggle_kb_followups.md:2449` incorrectly report two refusals.
- **2026-12-29T21:23:50Z launch** — The final accounting mixes verdicts with citation eligibility. There are 1,723 verdicts, including three `unverifiable`, so 243 checked insights are uncited and 240 are eligible but uncited (`logs/Log_2026-12-30.md:291`). Likewise, the launch had 254 checked uncited insights, of which 251 were eligible.
- **2026-12-29T21:38:30Z audit** — The corrected history of the 81 older insights is contradicted again at `logs/Log_2026-12-30.md:317`, which says they were never offered again during this run. Lines 117, 125 and 194 establish that all 81 were offered in both A and B.
- **TODO.md** — Line 8 reports 37 remaining eligible-tier competitions. The queue contains 36 with five to nine write-ups across Featured, Research and Recruitment, comprising 25, 9 and 2 respectively. The subtraction overlooks LEAP, already surveyed in wave 8 (`logs/kaggle_kb_runs_2026-12-30.tsv:88`).
- **TODO.md** — Line 25 reports two patterns citing exactly one competition. Recomputing distinct competition slugs gives zero such patterns, two citing none and 211 citing at least two.
- **2026-12-29T21:50:07Z verify** — The decision counts 16 numbers for the retrieval spot check. `logs/Log_2026-12-30.md:249` enumerates 20 score values, including the two endpoints for rank 5 and the additional values for ranks 11 and 28.
- **2026-12-29T21:38:30Z review-fix** — Three corrections dated 21:40Z in `logs/Log_2026-12-30.md:19–20,183` were already committed in `c9d9a69` at 21:38:38Z.

## Verification without retained proof

- **2026-12-29T21:38:30Z review-fix** — Interim answer 12 promises committed final-check output (`logs/Log_2026-12-30.md:208`). `docs/guardrail_audit/final_checks.txt:3–5,84` still covers `13e3d99` and 141 competitions. The current 253-record validation and index checks pass, but the promised final test evidence is absent.
- **2026-12-29T21:58:49Z review-fix** — The retained 396-test result is for the pattern pass before the 39 edits (`pattern_pass_wave10_audit.txt:61–79`). Neither the post-fix run claimed at `logs/Log_2026-12-30.md:261` nor the wave-11 run at line 268 has retained test output.
- **2026-12-29T21:50:07Z kb-survey** — `pattern_pass_wave10_audit.txt:57–59,86–89` retains the deletion and truncated inline command, but neither the deleted file’s contents nor the command’s exit status. The claimed identical three citations and failed execution at `logs/Log_2026-12-30.md:237–238` cannot be established.
- **logs/Log_2026-12-30.md** — The eight token figures at lines 300–308 sum correctly to 51,796,078. Neither the 337 survey-agent rows nor the three pattern audit reports retain token measurements from which to verify those figures.

## Risky decisions

- **2026-12-29T22:40:13Z audit** — The proposed masking procedure overlooks Git history (`logs/Log_2026-12-30.md:275`). Six insights reference rank 3, but masking and resealing them in a subsequent commit would still publish the address in `c1cb811:survey/kaggle_kb/competitions/santas-stolen-sleigh.json:84`.
- **2026-12-29T21:58:49Z review-fix** — `PATTERN_BRIEF.md:117` requires checking every replacement against its insight. Only six of 38 received that additional examination (`third_reader_codex_patterns_wave10.json:515`). Flag 34 relies on the 0.001 score that `verification/google-code-golf-2025.json:52` explicitly says was unread.
- **2026-12-29T21:38:30Z review-fix** — Interim answer 16 incorrectly treats `index --check` as protection against overlapping waves (`logs/Log_2026-12-30.md:215`). `tools/kaggle_kb.py:1265–1278` compares the index with the current working tree, so both can consistently include an uncommitted next-wave record.
- **2026-12-29T22:40:13Z kb-survey** — The Avito surveyor fetched a feed copy after the original interview refused access (`logs/kaggle_kb_recipe_problems_2026-12-30.tsv:636`). The audit covers proxy retries, leaving this reported ambiguity about the alternate-address prohibition in `SURVEY_BRIEF.md:21` unresolved.

## Gaps

- **2026-12-29T22:40:13Z kb-survey** — Four `supported` insights across waves 10–11 omit six named teams’ source URLs from their evidence lists, contrary to `VERIFY_BRIEF.md:8–10,50`. Examples include `competitions/santas-stolen-sleigh.json:409–439` and `competitions/ubiquant-market-prediction.json:431–460`. Neither omission is tracked.
- **2026-12-29T22:40:13Z verify** — Neither discrepancy retained in `spot_check_wave11_vsb_r13.md:65–69` appears in TODO or the VSB follow-ups (`docs/kaggle_kb_followups.md:2436–2439,2581–2588`).
- **2026-12-29T21:50:07Z verify** — The unchecked rank-9 assertion appears three times in `patterns/rerank-retrieval-by-labels-assigned-from-train-neighbours.json:4–5,13`. The issue identified at `logs/Log_2026-12-30.md:249` is absent from both tracking documents.
- **2026-12-29T21:38:30Z review-fix** — Interim answer 22 says inferred contrasts receive no optional checking (`logs/Log_2026-12-30.md:224`). `VERIFY_BRIEF.md:30` gives no such explicit exception to its final instruction, and `verification/google-code-golf-2025.json:45` expressly records checking the inferred contrast.
