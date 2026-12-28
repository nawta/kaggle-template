## Weak or misleading evidence

- **12:14:17Z / 13:03:12Z · kb-db** — “All four reproduced” overstates both rounds. Claude-1 explicitly says it ran neither SQL nor tests in `review4_kb_db_round1.md:16` and `review4_kb_db_round2.md:14`.
- **13:03:12Z · kb-db** — The correction to D1-03 is itself inaccurate. At `0f0eb8a`, two of the three README examples selected `primary_category`, `verdict` and `evidence_level` (lines 90 and 93).
- **13:06:55Z · kb-survey** — The initial wave added **263 solutions**, against the reported 264. The indexes at `2aa3d75` and `b4a86fc` show 534 and 797 respectively.
- **13:06:55Z · kb-survey** — The repair decision cites “this row” as evidence. The later 15:23:11Z audit corrects its start order, the nonexistent 12:39Z reference and the changed-pattern count.
- **14:41:17Z · kb-survey** — “The proxy answered every call” exceeds the evidence of zero agents reporting a block. `verification/MABe-mouse-behavior-detection.json:52` explicitly records a leaderboard 403 and two scores left unread.
- **14:41:17Z · kb-survey** — The reduction from 7.6 to 2.2 residual corrections per record compares different competition cohorts. The retained corrections support the counts, but this comparison cannot isolate the effect of changing the brief.
- **15:19:01Z · kb-survey** — The finishing pass also encountered a 403. `verification/h-and-m-personalized-fashion-recommendations.json:31` says the score range still rests on a search summary.

## Verification without retained proof

- **11:33:09Z · ship** — [PR 16](https://github.com/nawta/kaggle-template/pull/16) and [CI run 52285446144](https://github.com/nawta/kaggle-template/actions/runs/52285446144) resolve and match the reported results. The approval conversation and pre-push private-information scan have no retained output here.
- **11:33:09Z–15:19:01Z · kb-survey** — Journals for `wf_e5f12215-eb2`, `wf_d9dd6a35-936`, `wf_4a60c9b5-8bd` and `wf_a549a9e8-bf8` are outside the repository. Agent counts, concurrency, fetch histories, stop conditions and individual checker actions remain independently unverified.
- **12:01:03Z–13:59:21Z · kb-db** — The successive test totals, SIGINT timings, peak-memory measurements and temporary-file reports rely on the model's or delegates' command runs outside the repository. The retained reviews establish substantially narrower independent test coverage.
- **15:19:01Z / 15:23:11Z · kb-survey / audit** — Git confirms 44 new and 52 modified patterns. The additional unchanged pattern reviewed, 87 narrowed, 66 citations removed and 106 added require the external journal.
- **15:22:11Z · verify** — No retained full-suite transcript or final-head CI result. The row acknowledges document edits during the full run and only the KB suite being rerun afterward.

## Risky decisions

- **12:38:10Z / 13:59:21Z · kb-db** — A delegate installed pytest without prior approval and left temporary files. Another wrote and deleted five generically named shared temporary files without checking ownership (`logs/Log_2026-12-28.md:388`).
- **13:51:27Z · kb-db** — Removing SQLite's length limit fixed a silent wrong answer but reopened multi-gigabyte allocations. The documented 2.7–2.9 GB cases remain relevant despite the result-size guard.
- **13:59:21Z · kb-db** — The final fixes received no further independent review. The cited PR's CI covers the earlier branch, before any database commits.
- **14:44:09Z · kb-survey** — Parallel verification and pattern generation depended on timing. Comparing `e65a4c2` with the final records shows **20 newly checked, edited insights cited by 15 patterns**, including 17 with changed verdict-covered fields. The final references are valid, but there is no retained ordering proof.
- **15:23:11Z · audit** — The reported figures sum to 21.75 million subagent tokens, excluding reviews and lead turns. Survey plus repair plus finishing alone reached 16.16 million, against an initial estimate of roughly 7.2 million for 24 competitions. The underlying notifications are external.

## Gaps

- **`survey/kaggle_kb/VERIFY_BRIEF.md:24–27`** — Required pages left unread should produce no check or `unverifiable`. MABe/i7 and H&M/i4 retain `partial` despite inaccessible evidence, and 14 previously `unverifiable` IDs became unchecked during repair. Zero final `unverifiable` labels deserves qualification.
- **`tools/kaggle_kb.py:592–615`** — Validation rejects unsupported and certain unreadable citations but does not enforce the run's supported-or-partial-only rule against unchecked, unverifiable or otherwise stale insights.
- **`TODO.md:11–15`** — The 347 partial verdicts have no independent post-correction verification. The lead read only one complete new pattern, and outside evidence and suspected near-duplicates remain unchecked.
- **`docs/kaggle_kb_followups.md:231–233,249`** — The 140 bullets include repeated issues and historical statements overtaken by later checks. BirdCLEF 2026/i2 now has a verdict despite the follow-up saying otherwise.
- **`tools/kaggle_kb.py:582–588,628–633`** — Simulating a missing `blocked.jsonl` returned exit 0 and offered the blocked competition again. An unreadable existing file correctly returned 1.
- **`tools/kaggle_kb.py:1592–1626`** — Concurrent builds can overwrite newer data. A build with invalid records can also replace a good database with a partial one before returning exit 1.
- **`survey/kaggle_kb/verification/santa-2023.json:16`** and **`competitions/santander-customer-transaction-prediction.json:252`** — Both existing validation warnings persist. The latter insight is now cited by a pattern.

## Claims A to F

| Claim | Result |
|---|---|
| A | **Outdated.** Initially 47 ahead at `83038da`. A log-only commit landed during review. Current `03f2a81` is **48 ahead, 0 behind**. GitHub branch search confirms no `feat/kaggle-kb-db` branch. |
| B | **Counts hold.** 69 competitions, 817 solutions, 492 insights, 103 patterns. 142 supported, 347 partial, 3 unchecked, 0 unsupported, 0 unverifiable. All 489 have URLs and notes. Complete source rereading remains unproven. |
| C | **Holds.** 725 citation links covering 436 distinct insights across 69 competitions, comprising 131 supported and 305 partial, zero other verdicts. Five patterns have zero competitions and seven have one. |
| D | **Holds as recorded.** 48 rows, 45 fixed and 3 documented. The labels overstate closure in two sampled cases below. |
| E | **Holds for tested cases.** Write authorization refused with exit 2 using `EXPLAIN UPDATE`. Endless recursive query stopped after 30.26 seconds, exit 2. Oversized result refused with empty stdout, exit 2. The specified count returned 1 on SQLite 3.51.0 and 3.54.1. Simulated malformed queue files returned 1. Six brief pattern results displayed `leak_exploitation`. |
| F | **Unverified.** Reported 2,236 passed, 2 skipped and 396 KB tests. The available earlier PR CI confirms 2,041 passed, 1 skipped and 11,970 warnings. I did not rerun the write-dependent suites. |

## Spot-checks of fixed findings

Code and test line numbers refer to `tools/kaggle_kb.py` and `tests/test_kaggle_kb.py`, respectively.

| Finding | Assessment | Evidence |
|---|---|---|
| D1-01 | Holds | Code 1515–1518, tests 1912–1945. SQL and search returned identical 21 validation patterns. |
| D1-07 | Holds | Code 1404–1412, tests 2310–2332. In-memory omission of `metric` yielded NULL. |
| D1-19 | Partial | Code 1417–1423, tests 2497–2517. Skipped files are recorded, but no build revision, source fingerprint or timestamp establishes freshness. |
| D1-22 | **Incomplete** | Code 1662–1679, tests 2090–2134. Held results are bounded, but `49a3456` reversed the early SQLite rejection still claimed in the finding's note. |
| D2-02 | Holds | Code 1765–1772, tests 2221–2234. `2**63` rejected with exit 2, `2**63-1` accepted. |
| D2-05 | Holds | Code 1673–1678, tests 2086–2111. JSON column names are charged on every row. |
| D2-06 | Holds | Code 541–588, tests 2584–2610. Recorded and missing files come from the initial load. |
| D3-01 | Holds | Code 1662–1663, test 2132–2134. Both installed SQLite versions returned 1. |
| D3-02 | Holds within stated scope | Code 1162–1167, tests 2454–2468. Both queue files failed closed for malformed, duplicate and unreadable input. Missing blocklist caveat above. |
| D3-04 | Holds | Code 954–959, tests 409–416. Brief output includes secondary leak categories. |

## Patterns sampled

All three are additions in `46348a8`. I checked nine cited insights using `show`.

- **`accept-a-feature-only-if-it-holds-under-the-test-shift.json:4–12`** — `LANL-Earthquake-Prediction/i4` directly shows KS screening. `m5-forecasting-accuracy/i5` shows rejection on increased CV variability. `commonlit-evaluate-student-summaries/i6` supports keeping a submission without GBDT, with different model sets confounding the comparison. **Three relevant citations.**
- **`aggregate-entity-history-over-recent-windows-and-add-recency.json:4–10`** — `home-credit-default-risk/i3` shows recent windows, `elo-merchant-category-recommendation/i5` shows recency and transaction gaps, and `data-science-bowl-2019/i4` shows 5/12/48-hour slices among thousands of candidates. **Three relevant citations**, with no isolated gain established.
- **`apply-the-training-symmetry-at-inference-and-average.json:4–11`** — `um-game-playing-strength-of-mcts-variants/i6` shows flipped averaging, `us-patent-phrase-to-phrase-matching/i3` shows two-shuffle averaging, and `google-research-identify-contrails-reduce-global-warming/i1` shows eight-view inference after correcting label alignment. **Three direct matches.**
