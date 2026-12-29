## Weak or misleading evidence

- **2026-12-29T21:23:50Z launch** — The reason for excluding 101 insights from update C misstates their history. Recomputing citations at `c4f0a28` and `c8ec6c9` gives 81 previously offered twice and 20 from wave 9 offered only once (`logs/Log_2026-12-30.md:125,183`).
- **2026-12-29T18:06:56Z review-fix** — Flag 51’s exact quotation appears in `survey/kaggle_kb/competitions/rsna-str-pulmonary-embolism-detection.json:660`. All 78 quotations resolve when evidence entries are searched, contradicting `docs/guardrail_audit/third_reader_codex_patterns_waves7_8.json:1000`. The later audit corrected the same mistake for other passes.
- **2026-12-29T15:04:51Z kb-survey** — The comparison with 16 of 24 wave-6 surveyors completing all three searches is unsupported. Eight omitted the discussion list, but 11 lacked a recognizable contrast search, leaving at most 13 under that measurement (`logs/Log_2026-12-29.md:376–382`).
- **2026-12-29T15:04:51Z review-fix** — Commit `5b59efe` removed **five** tokens across four solution entries. Favorita alone lost two (`survey/kaggle_kb/verification/favorita-grocery-sales-forecasting.json:73`). The log at line 20 and `VERIFY_BRIEF.md:114` repeat the incorrect four.
- **2026-12-29T12:54:58Z kb-survey** — Only four of the 47 competitions predate the oldest existing record. Eight more share its 2018 year (`logs/Log_2026-12-29.md:359`, `bdcbb33:survey/kaggle_kb/INDEX.md:153`).
- **2026-12-29T15:04:51Z verify** — Walmart has 16 solutions and 12 fetched sources (`logs/kaggle_kb_runs_2026-12-30.tsv:25`). The decision confuses those counts, and the seven claimed comparisons enumerate nine items (`logs/Log_2026-12-30.md:19`).
- **2026-12-29T14:18:39Z kb-survey** — The prior pattern pass took 37 minutes, ending at 07:05Z (`logs/Log_2026-12-29.md:289–291`). The decision uses 41 minutes and the reporting time of 07:09Z.
- **2026-12-29T19:22:32Z launch** — Commit `4a9c1df` landed at 19:17:05Z, one second earlier than claimed (`logs/Log_2026-12-30.md:109`). Likewise `4d7c105` landed exactly at 15:02:54Z, despite lines 21 and 38 saying earlier.

## Verification without retained proof

- **2026-12-29T18:06:56Z verify** — Neither completed pattern pass has agent rows in `logs/kaggle_kb_runs_2026-12-30.tsv:2–290`. All 289 rows concern surveys. The 44 pattern agents’ reports, 1,249 writes, absence of prohibited calls and intermediate citation removals lack retained audit output (`logs/Log_2026-12-30.md:57,69,123,142`).
- **2026-12-29T17:12:14Z verify** — The 24 summary-agent start times and brief versions cannot be established from `docs/guardrail_audit/wave8_transcript_audit.txt:18–44`. The wave-9 timing claims at `logs/Log_2026-12-30.md:99` have the same gap.
- **2026-12-29T15:04:51Z verify** — The four maintainer spot checks retain conclusions but no independent fetch extracts covering the claimed matches (`logs/Log_2026-12-30.md:19,42,103,175–177`). The last check preserves quotations for the two discrepancies only.
- **2026-12-29T12:54:58Z pipeline** — The repeated 396-test passes have no retained test output for these commits (`logs/decisions_kaggle_kb.tsv:217,226,230,235,239,243,248`). Current validation and index checks pass, but cannot establish those historical test results.

## Risky decisions

- **2026-12-29T20:01:17Z verify** — The accepted pattern `pick-planning-imitation-or-rl-by-game-dynamics.json:5` says all eight Pokémon finalists used Transformers. The verifier explicitly disputes rank 2’s attribution (`docs/kaggle_kb_followups.md:1973`), and the finishing verifier’s evidence distinguishes Transformers from attention models (`verification/pokemon-tcg-ai-battle-challenge-strategy.json:24`).
- **2026-12-29T18:06:56Z verify** — Both updates were committed before mandatory step 6, contrary to `PATTERN_BRIEF.md:108–118`. The subsequent reviews found 125 passages requiring changes. Step 7 also received incomplete evidence checks for changed statements (`logs/Log_2026-12-30.md:68,141`).
- **2026-12-29T20:01:17Z audit** — The operator retained the extra pass after estimating an additional 3.5–4 million tokens and exceeding the communicated forecast, deferring notification (`logs/Log_2026-12-30.md:130–132`). No revised spending authorization or ceiling is recorded.
- **2026-12-29T19:22:32Z launch** — Starting the next wave before auditing its predecessor abandoned the earlier sequencing safeguard. The ten-minute minimum before a first write has no retained measurements, and the same gamble was repeated for wave 11 (`logs/Log_2026-12-30.md:109,182`).
- **2026-12-29T17:12:14Z verify** — Two verifiers exceeded the 16-fetch ceiling and retained `PASS` (`logs/kaggle_kb_runs_2026-12-30.tsv:108,266`). The wave-9 double proxy call also produced no corrective action (`docs/kaggle_kb_followups.md:1824`).

## Gaps

- **2026-12-29T21:23:50Z kb-survey** — Two additional `PASS` surveys found only one lower-ranked write-up each, FIDE and Konwinski (`logs/kaggle_kb_recipe_problems_2026-12-30.tsv:528,559`). Neither appears in the five coverage exceptions at `docs/kaggle_kb_followups.md:2172–2176`.
- **2026-12-29T21:23:50Z launch** — The eight deferred competitions are named at `logs/Log_2026-12-30.md:181` but absent from TODO and the follow-ups. The 122 taxonomy reports and 624 recipe reports likewise lack an updated tracking item (`TODO.md:22`).
- **TODO.md** — Lines 10, 16–17 and 26 still report 10 unchecked insights, 674 partial verdicts, 258 listed summary issues and 138 fully checked competitions. Current counts are 18, 1,078, 450 and 233 respectively.
- **SURVEY_BRIEF.md** — Line 39 forbids building records from search summaries after proxy refusal, while line 46 instructs doing so when no write-up is accessible. The overlapping case has conflicting instructions. Line 28 also retains the superseded wave-6 count of three omissions.
- **VERIFY_BRIEF.md** — Line 30 excludes `field_did` from verdicts but then singles out inferred contrasts as exempt from judging that field. Lines 8–10 and 50 require team-specific evidence, yet NOAA i4 received `supported` solely from second-hand accounts (`verification/noaa-fisheries-steller-sea-lion-population-count.json:28–31`).
