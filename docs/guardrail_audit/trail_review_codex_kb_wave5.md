# 記録の点検（Codex、gpt-6.3-astra）: 第5波と、その記録

2026-12-29 に、コミット `38c44b2` の写しをリポジトリだけ渡して点検させた（会話の記録、ワークフローの記録、エージェントの記録は渡していない。読み取り専用。推論の強さは high）。
対象は、判断の記録の `2026-12-28T20:50:20Z` 以降の 10 行、開発ログの第5波の節、指示書と TODO と設計の文書の差分、残った記述の一覧の第5波の部分。
下は出力をそのまま載せたもの。対応は `logs/Log_2026-12-29.md` の「記録の点検（Codex、gpt-6.3-astra）3回目と、その対応」と判断の記録にある。
行番号は `38c44b2` のもので、そのあとの修正でずれている。

## Weak or misleading evidence

- **20:50:20Z · audit (row 174)** — The correction scan supports the narrow claim in J. It cannot establish whether the withdrawn instruction influenced verdicts, since the original survey drafts and the agents’ reading times are outside Git.
- **20:50:20Z · decision (row 172)** — The claim that unchecked insights cannot be cited describes a procedural rule. `tools/kaggle_kb.py:602–615` permits a missing verification file, and `PATTERN_BRIEF.md:103–104` relies on a separate acceptance query to catch it.
- **20:50:20Z · fix (row 177)** — The 28 reports include unchecked claims and unread pages, such as `docs/kaggle_kb_followups.md:612,643`. Describing all 28 as contradictions observed on a page overstates the evidence.
- **20:50:20Z · fix (row 178)** — The 13 reported budget overruns are credible, but 14 survey rows already have more than 16 fetched sources. Reports underestimate the actual overruns even before retries.
- **20:56:16Z · verify (row 179)** — The retained output supports the listed checks. “Every repository check” is too broad because `docs/guardrail_audit/final_checks.sh:8–9` explicitly excludes the real-session check, and `final_checks.txt:39–42` accepts 17 known corpus differences.

## Verification without retained proof

- **20:50:20Z · audit (row 171)** — The journal, 76 transcripts, audit script and intermediate edit comparisons are external. The 2,322 calls, 763 proxy destinations, zero prohibited operations and unchanged verdicts during consistency edits cannot be independently reconstructed.
- **20:50:20Z · decision (rows 172–173)** — The missing verification file and `BLOCKED` status are retained. The classifier response, exact stopping point, absence of another attempt, task notification, token totals and prior exchanges with the operator are external.
- **20:50:20Z · check (row 175)** — Santa’s verification notes corroborate several details, but the maintainer’s independent fetch and seven-way comparison are unavailable.
- **20:50:20Z · correction (row 176)** — The final ten solutions and reported eleven are retained at `logs/kaggle_kb_runs_2026-12-29.tsv:109`. Only the external Write transcript establishes that there were ten from the outset.
- **20:50:20Z · fix (rows 177–178)** — The original reports, extraction script and 464 WebFetch calls are external. The repository preserves the copied entries and revised briefs.
- **`logs/Log_2026-12-29.md:172,176`** — The separate 396-test result and five SQL timings have no retained command output. The full check has its own retained evidence.

## Risky decisions

- **20:50:20Z · decision (row 172)** — Keeping Ribonanza searchable exposes seven unchecked insights, including two known wording problems at `docs/kaggle_kb_followups.md:631–632`. The decision to stop verification was appropriate, but the record’s ordinary search visibility deserves explicit operator approval before pushing.
- **20:50:20Z · audit (row 174)** — H&M i4 became supported after the inaccessible range was removed. `competitions/h-and-m-personalized-fashion-recommendations.json:53,533,565–566` still preserves the numbers in a source note and relies on the same search summary for the field comparison.
- **20:50:20Z · fix (row 178)** — Relaxing survey budgets while suppressing overrun reports makes future cost growth harder to diagnose. The ninth and subsequent retrieval attempts can still consume significant resources without improving coverage.
- **`logs/Log_2026-12-29.md:147,196`** — The second pass corrected 82 statements across 22 of 23 records, yet only one record received the maintainer’s close reading. That correction rate warrants caution before treating the wave as publication-ready.

## Gaps

- **`verification/instant-gratification.json:35–38`** — The verifier explicitly leaves a tenfold discrepancy unresolved, 0.0077 versus 0.00077. The smaller value remains in `competitions/instant-gratification.json:170,484`, including the verdict-covered `impact`.
- **`verification/image-matching-challenge-2024.json:42–45`** — Supported i7 carries an unchecked four-team comparison in its title. A user filtering to supported insights can still encounter that comparison prominently.
- **`competitions/uspto-explainable-ai.json:595,676`** — Two insights assert that rank 42 never ran a query, despite the verifier’s qualification at `verification/uspto-explainable-ai.json:52`. The follow-up records the contradiction without resolving it.
- **20:50:20Z · decision (row 173)** — The stop is clear, but “Asked the user” is premature given the pending operator report. `TODO.md:8` and `logs/Log_2026-12-29.md:198` record a wait without retaining the question or authorization.
- **`logs/Log_2026-12-29.md:120,124,133,145`** — The reported 7,930,197 tokens work out to 330,425 per new competition including rechecks. Roughly 40.2 million cumulative subagent tokens is plausible, with another 1.32 million separately reported Codex review tokens whose inclusion is unclear.
- **`TODO.md:8,11`** — The pause is sufficiently clear. The operator should receive separate decisions on pushing, Ribonanza’s disposition, finishing the other 11 checks, updating patterns and starting wave 6, with estimated incremental costs for each proposed run.

## Claims A to J

| Claim | Finding |
|---|---|
| A | **Holds.** 68 ahead, 0 behind `feat/kaggle-kb-brushup` (`2aa3d75`). The corrected historical count at `364db4b` is 64. |
| B | **Holds for recorded verdicts.** 117 competitions, 1,373 solutions, 829 insights, 115 patterns. 808 checked, comprising 250 supported and 558 partial. 21 unchecked across six competitions, zero unsupported, unverifiable or stale. Actual rereading remains externally evidenced. |
| C | **Holds.** 24 new records, 291 solutions, 170 insights, 48 supported, 104 partial, 18 unchecked. The four counts are 7, 6, 4 and 1 as stated. |
| D | **Holds.** Zero pattern files changed. 974 citations cover 598 distinct insights, 189 supported and 409 partial. Both acceptance queries returned zero rows. |
| E | **Mostly holds.** Three older records and five verification files changed. ICR and Lish-MOA also changed their file dates. MABe gained two evidence entries, H&M lost the range and became supported, and Tweet i5 gained its first partial verdict. The three relevant patterns agree and contain neither removed endpoint. |
| F | **Holds for the three named URLs.** Medium is `not_accessed`, PMC and ExaWizards are `search_summary`. Zero insight citations to those URLs. |
| G | **Holds as list counts.** 41 statements across 20 competitions and 28 verifier points across 13. Earlier counts of 89, 51 and 40 bring the first kind to 221. These are not necessarily distinct unresolved defects. |
| H | **Holds.** 76 run rows, split 24/24/23/5. Taxonomy has 49 rows across 20 competitions, recipe has 134 across 24. |
| I | **Holds.** Both read-only commands exited 0, with two existing validation warnings. `final_checks.txt:3–6,22,92` records `c9393b1`, 2,236 passed, two skipped and zero failed checks. I did not rerun tests. |
| J | **Holds as written.** 616 correction entries across 23 new files. I found zero entries explicitly removing a number because its page was unread. This does not prove absence of undocumented edits. |

## Records sampled

- **`competitions/arc-prize-2026-arc-agi-2.json:346–676`** — All seven insights describe a contrast. Four use lower-ranked write-ups and three use ablations, with a defensible basis in each case. All seven verdicts are partial, and the notes acknowledge unread final-rank evidence.
- **`competitions/arc-prize-2026-arc-agi-2.json:456,547–550`** — i3 chooses seven lost tasks where `verification/arc-prize-2026-arc-agi-2.json:24` reports both seven and nine. i5 dismisses same-context disagreement too strongly given its own 20% rescue rate.
- **`competitions/arc-prize-2026-arc-agi-2.json:24–25,227,324`** — The headline generalizes 3–4-bit quantization despite rank 13 averaging 2.54 bits, omits silver rank 162 and oversimplifies throughput. The baseline credits the Flash-Next stage without carrying forward the uncertainty about whether it ran on hidden data.
- **`competitions/google-quest-challenge.json:420–717`** — All eight insights describe a contrast. The two inferred comparisons are identified honestly, and i1’s unranked participant qualifies under the self-reported-miss exception. The i6 ablation establishes the encoder comparison, while its exact concatenated baseline remains an inference.
- **`verification/google-quest-challenge.json:28–31,56–59`** — Neither supported verdict admits an unread required number or winner page. However, i4’s absence claim across eight other teams was explicitly checked for only five.
- **`competitions/google-quest-challenge.json:24–25,205,428,724`** — The headline attributes up to 0.05 to ties alone although that result includes weighted ensembling. The baseline adds a count of 13 or more models absent from the solution entry, and the limitations still imply an unprocessed submission that the verifier could not establish.

## Unfinished checks

- **`tools/kaggle_kb.py:737–743,865–871,1120,1352,1534–1538`** — Text `search`, including `--brief`, and `show` visibly mark all four records’ unchecked insights. JSON uses null, while `heuristics.verdict` gives `not checked`. I reproduced the 7/6/4/1 split.
- **`tools/kaggle_kb.py:1297–1300`** — `stats` reports 116 competitions checked and only the two existing verdict totals. It omits the 21 unchecked insights and gives no competition breakdown. Only 111 competitions are fully checked.
- **`TODO.md:11`, `docs/kaggle_kb_followups.md:575`, `logs/Log_2026-12-29.md:149`** — The classifier stop, retention and operator decision are explicit. `docs/kaggle_kb.md:129` records the stop and retention but omits the requirement for an operator decision.
- **`TODO.md:8–11`, `VERIFY_BRIEF.md:8,31`** — The proposed finishing stage targets every incomplete record, and the brief directs agents to check every insight. Ribonanza has ordinary `recorded` queue status and no machine-readable hold, so a generic finishing run could inadvertently include it after a general authorization.

## Brief changes

- **`VERIFY_BRIEF.md:11,15,71–73`** — The new prohibition on repeat reads conflicts with mandatory batching of at most three insights per call and failed-page retries. A shared page needed by four insights makes “until every insight has had its pages” circular.
- **`VERIFY_BRIEF.md:26,28,71`** — Budget exhaustion requires no check, while an unread impact number permits at most partial. The new budget wording leaves the precedence ambiguous, especially when the missing page supplies only a leaderboard number.
- **`VERIFY_BRIEF.md:52–59,84`** — The new one-line-per-contradiction requirement competes with the existing under-12-line report limit. It also lacks a structured workflow field, as acknowledged at `logs/Log_2026-12-29.md:197`.
- **`SURVEY_BRIEF.md:43,106`** — The new exceptions have no upper bound and exempt reporting without distinguishing an expected overrun from the underlying failed recipe step. The verifier remains capped at 16 even when the survey collected substantially more sources.

## Document mismatches

- **`logs/Log_2026-12-29.md:146`** — 414 fetched sources is the survey-stage total. The committed records sum to **415**, because Humpback increased from 22 to 23 during verification (`logs/kaggle_kb_runs_2026-12-29.tsv:100`, `verification/humpback-whale-identification.json:37`).
- **`logs/Log_2026-12-29.md:147,168`** — The reported 357 + 180 + 82 corrections total 619 changes, while the files contain 356 insight entries, 178 other verifier entries and 82 consistency entries. Foursquare bundles three edits into one entry at `verification/foursquare-location-matching.json:72`, and Humpback bundles edits at `verification/humpback-whale-identification.json:36–37`. The units need distinguishing.
- **`logs/Log_2026-12-29.md:145`** — “Zero errors” obscures three `ISSUES` and two `BLOCKED` stage results at `logs/kaggle_kb_runs_2026-12-29.tsv:124–125,130,135,154`. It can only describe execution-level errors.
- **`docs/kaggle_kb_followups.md:576`** — The stated 16-fetch stopping point conflicts with 17 and 18 at `logs/Log_2026-12-29.md:150–151`. The referenced TSV rows contain proxy counts of nine and seven and no outstanding page lists.
- **`docs/kaggle_kb_followups.md:570,607`** — At least one supposedly unchanged point was already corrected. Humpback’s 2:1 crop claim now names ranks 1 and 2, as recorded at `verification/humpback-whale-identification.json:41`.
- **`TODO.md:15`** — The 24 insight-versus-note conflicts were already counted before wave 5 (`logs/Log_2026-12-29.md:115`). The revised placement makes them appear to be a subset of the new 28 reports. The same line’s approximately two corrections per record is stale against 82/23, approximately 3.6.
- **`TODO.md:17`** — The leaderboard-trust pattern still cites 65 competitions, but the current denominator is 117. The stated 93 is the prior wave’s population.
- **`docs/kaggle_kb.md:128–129`** — The wave-5 total is split into 11 budget-related omissions and seven classifier-related omissions. The arithmetic agrees, but line 128 alone understates the total of 18.
- **`logs/Log_2026-12-29.md:108,167`, `logs/decisions_kaggle_kb.tsv:161`, `TODO.md:12`** — The withdrawn instruction lasted approximately 18 minutes by commit timestamps. The earlier accounts say 30 and 40 minutes, while the current TODO’s approximately 20 is reasonable.
- **20:56:16Z · verify (row 179)** — `c472648..c9393b1` contains six commits. Five commits intervene, so “5 commits earlier” is off by one when measured as revision distance.
- **`verification/icr-identify-age-related-conditions.json:3`, `verification/lish-moa.json:3`, `verification/MABe-mouse-behavior-detection.json:3,77`** — File-level dates make 11 untouched ICR/Lish checks appear newly dated, while the rechecked MABe i7 still displays December 28. SQL inherits those dates.
