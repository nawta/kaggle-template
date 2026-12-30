# 記録の点検（Codex、gpt-6.3-astra）: 仕上げの照合、第6波、定石の更新と、その記録

2026-12-29 に、コミット `cfa5be2` の写しをリポジトリだけ渡して点検させた（会話の記録、ワークフローの記録、エージェントの記録は渡していない。読み取り専用。推論の強さは high。Codex のトークンは約 20 万）。
対象は、判断の記録の `2026-12-29T03:56:00Z` 以降の 17 行、開発ログの「利用者の 5 つの回答」以降の節、指示書と TODO と設計の文書の差分、残った記述の一覧の新しい 3 節、第6波の記録の監査の出力、定石の読み直しの指摘の一覧。
下は出力をそのまま載せたもの。対応は `logs/Log_2026-12-29.md` の「記録の点検（Codex、gpt-6.3-astra）4回目と、その対応」と判断の記録にある。
行番号は `cfa5be2` のもので、そのあとの修正でずれている。

## Weak or misleading evidence

- **04:04:06Z finish** — The nine new verdicts are reproducible. The claim that six insights required exactly 16 pages, with no failed fetches, depends on the external run journal.
- **06:28:27Z kb-survey** — The reported zero discrepancies cover solutions, insights and verdicts. Fetched-source counts differ between survey reports and committed records in two competitions.
- **06:28:28Z pipeline** — The comparison uses 11/161 for wave 5. The 06:28:48Z audit correctly supersedes it with 11/163, excluding the seven stopped checks.
- **06:28:28Z kb-survey** — The previous 34 flags in 27 patterns are retained, but their classification into six kinds is not recorded per flag. The stated breakdown cannot be independently reproduced without reclassifying them.
- **07:09:03Z kb-survey** — The row implies the maintainer read all ten cited insights of the sampled pattern. `logs/Log_2026-12-29.md:305` says two were read fully and eight checked by matching 34 terms.
- **07:24:12Z kb-survey** — Contrary to the audit's explanation, the evidence quotations for flags 56 and 69 occur verbatim in the named insights' nested evidence notes, at `competitions/foursquare-location-matching.json:475` and `competitions/santa-2025.json:672`. The script apparently searched only selected fields.

## Verification without retained proof

- **03:56:00Z decide, ship** — The five answers are recorded second-hand. Git confirms 70 commits and 69,457 added lines, but the conversation, privacy scan results, push, PR state and CI outcome are external.
- **03:56:00Z finish, 04:04:06Z finish** — The six agent reports survive. Their transcripts, the audit script, the four independent leaderboard checks and the 396-test result do not.
- **04:06:47Z kb-survey, pipeline** — The selected competitions can be reconstructed. The workflow script, kickoff instructions and actual conditional execution logic are outside the repository.
- **04:38:22Z and 06:28:27Z kb-survey** — `docs/guardrail_audit/wave6_transcript_audit.txt:3–5` explicitly disclaims reproducibility. The classifier continuation, independent source reads, transcript checks and historical test results remain reported observations.
- **06:28:28Z and 07:09:03Z kb-survey** — The 382 eligible insights and aggregate agent counts check out. The assignment lists, 682-write audit, command restrictions, per-agent behaviour and elapsed times rest on external journals.
- **07:24:12Z kb-survey** — The flag file accounts for all 106 patterns, but cannot establish that all six readers examined every relevant sentence or that the maintainer independently checked every replacement. Historical test output is absent.

## Risky decisions

- **04:06:47Z kb-survey** — The extra finisher was within the approved objective, but added an estimated 150,000 tokens without renewed cost discussion after the original 12-call allocation proved insufficient.
- **04:06:47Z kb-survey** — Replacing Stanford RNA 3D Folding with Lux was anticipatory selection based on subject matter. It changes the sampling rule and may systematically underrepresent particular domains.
- **06:28:28Z pipeline** — Two verifiers exceeded the hard 16-call ceiling and five agents misreported counts. Reporting the overruns leaves the underlying budget-control problem unresolved.
- **06:28:28Z kb-survey** — Three placement agents subsequently used prohibited inline Python. The reported commands were harmless, but the new taxonomy-reading sentence addresses their motivation without enforcing the command boundary.
- **07:09:03Z kb-survey** — Acceptance was recorded before the mandatory outside review, which subsequently flagged 57 of 106 patterns. The intermediate commit should be treated as provisional.
- **07:24:12Z kb-survey** — Both rejected flags deserve reconsideration. The maintainer also rewrote nine replacements without a subsequent independent reading.

## Gaps

- **06:28:27Z kb-survey** — Several surveyors skipped required discovery steps despite reporting PASS. See `logs/kaggle_kb_recipe_problems_2026-12-29.tsv:322,325,401` against `SURVEY_BRIEF.md:23–26`. This particularly weakens conclusions about lower-ranked teams.
- **07:11:27Z kb-survey** — The four manual fixes were justified, but another internally decidable contradiction remains. `competitions/tensorflow2-question-answering.json:776` says rank 1 evidence contains no quotations, although the verifier added them, as reported at `docs/kaggle_kb_followups.md:985`.
- **07:24:12Z decide** — No wave 7 or other additional survey appears in the trail. The 58 older insights and six outside-reader shares extended the approved pattern update, with their rationale documented.
- **07:24:12Z decide** — The proposed 49 competitions require more than two standard 24-competition waves. They also include the two deliberately excluded competitions, so the count of immediately eligible candidates needs qualification.
- **03:56:00Z ship** — The documented privacy scan covers the original 70 commits. There is no retained equivalent for the next 21,533 added lines awaiting public push.

## Claims A to K

| Claim | Finding |
|---|---|
| A | **Holds.** 80 commits ahead of `2aa3d75`, 10 ahead of `052d620`. |
| B | **Holds numerically.** 141 competitions, 1,661 solutions, 991 insights, 142 patterns. Verdicts are 306 supported, 674 partial, 1 unverifiable, 0 unsupported. The 10 unchecked split 7/2/1 as claimed. Actual rereading is not independently established. |
| C | **Holds.** 24 new records, 288 solutions, 162 insights, verdicts 54/107/1/0 unchecked. Mitsui i6 is the exception. The 11 earlier gaps closed with 2 supported and 9 partial. |
| D | **Holds.** 27 new and 79 modified, then 56 text-only modifications. 900 distinct insights, 1,388 citations, 140 competitions, 285 supported and 615 partial. Both queries returned zero data rows. No earlier citation, pattern ID or evidence entry was lost. No Ribonanza citation. |
| E | **Holds.** 89 flags across 57 patterns, 87 accepted and 2 rejected. All 87 replacements occur in their named fields. The original passage disappeared in 78 cases and survives inside the replacement in 9. |
| F | **Holds as historical counts.** 4 summary statements and 21 verifier points for finishing, 33 statements across 19 competitions and 117 points across 24 for wave 6. Summary total 89+51+40+41+4+33 = 258. |
| G | **Holds.** 6, 75 and 22 rows. Wave 6 splits 24/24/2/25 and patterns 11/11. Taxonomy 45 rows across 17 competitions, recipe 144 across 24. |
| H | **Holds.** Three limitations fields, one source note and four appended correction entries. No insight, check or seal changed. |
| I | **Holds.** Both commands exited 0. Validation retained the Santander contrast warning and Santa 2023 uncited-URL warning. No tests run during this review. |
| J | **Holds.** 729 total, 141 recorded, 1 blocked, 587 queued. Queued buckets 63/134/105/153/132, including 49 specified kinds in the first bucket. Recorded buckets 136/5. |
| K | **Consistent to reported precision.** 541,987, 8,077,377 and 4,875,906, totaling 13,495,270 against approximately 13 million estimated, plus approximately 660,000 outside-reader tokens. Decision rows round the latter two workflow totals. Notifications are external. |

## Records sampled

- **`competitions/mitsui-commodity-prediction-challenge.json:368–561`** — All six insights describe the field. The four lower-ranked contrasts have supporting entries, while i3 is conservatively marked inferred despite direct comparisons and i4 relies on rank 15's account of other failures. Neither supported verdict admits a missing required page or number.
- **Mitsui `:23–24,61,369,375,415,511`** — The headline is appropriately bounded, but the Prophet baseline has no listed source. The diary's tentative overlap becomes categorical in its source note, and the explanations generalize luck, random model selection and variance reduction beyond the evidence.
- **`competitions/llm-prompt-recovery.json:403–640`** — All five insights describe lower-ranked teams, with ranks 19 and 42 supplying the contrast. The sole supported verdict, i4, has no admitted missing required number or page.
- **LLM `:26–27,522–524,605`** — The Gemma baseline range lacks a matching source. Rank 6 estimated a target embedding, which does not establish that it fitted a local validation set, and i3/i5 turn missing descriptions into claims about what silver teams could not or did not do. See `verification/llm-prompt-recovery.json:24,38` and `docs/kaggle_kb_followups.md:910`.
- **`verification/open-problems-multimodal.json:10`** — Outside the two samples, the newly supported i1 explicitly relies on an earlier verifier for ranks 2, 6 and 7. The retained earlier checks do not document affirmative confirmation of all those i1 claims.

## Patterns sampled

- **`patterns/give-the-network-the-numeric-signal-beside-its-image-or-text.json:4–13`** — All three citations reviewed. Maintainer flag 1 accurately distinguishes transformer similarities from scalar model outputs, and the rank 23 unread-page caveat survives.
- **`patterns/match-the-input-shape-to-the-objects-aspect-ratio.json:4–13`** — Both citations reviewed. Flag 24's replacement still recommends cropping generally, while PetFinder i7 conditions that recommendation on the displayed layout influencing human reactions. The anti-pattern also implies ranks 31 and 68 never compared shapes.
- **`patterns/merge-runs-in-weight-space-when-one-model-must-serve.json:4–11`** — All three citations reviewed. Flag 64 correctly limits the observed averaging to within architectures, but the general statement implies a deployment constraint for all three examples despite the explicit absence of that motivation for CZII.
- **`patterns/set-the-share-of-positives-with-the-sampler-and-tune-it.json:14`** — All three citations reviewed. Rejected flag 47 is persuasive. SIIM i3 reports 60% and no schedule mentioned, which does not establish that rank 33 held the rate fixed.
- **`patterns/seed-search-with-structure-and-use-large-neighborhoods.json:4,29–40`** — Rejected flag 68 concerns older wording, but the external evidence notes establish separate examples of structured starts and larger search loops. They do not substantiate the solver-tour example or the full combined practice across several teams.

## Safety stops

- **04:38:22Z kb-survey** — The distinction is recorded consistently in `logs/Log_2026-12-29.md:227–230,265`, `docs/kaggle_kb.md:129`, `TODO.md:11` and `docs/kaggle_kb_followups.md:579,810`. Ribonanza stopped entirely and remains unchecked. CAFA continued under the reported system instruction and retained seven verdicts.
- **`queue/blocked.jsonl:2`, `VERIFY_BRIEF.md:7,97`, `README.md:181`** — No explicit instruction authorizes rerouting a stopped verification. The hold and operator decision are clear, although the generic advice to reread unchecked numerical sources in `.claude/skills/kaggle-kb/SKILL.md:50` lacks a hold-list exception.
- **04:06:47Z kb-survey** — The unattempted Stanford RNA 3D Folding exclusion is visible in `TODO.md:8`, `docs/kaggle_kb.md:129` and the log at line 248. It remains queued, correctly distinguished from a classifier stop.

## Brief changes

- **`VERIFY_BRIEF.md:11,31,92–95`** — The finisher inherits instructions to fetch again and recheck every insight while being told to reuse quotations and preserve previous checks. Specify which instructions take precedence and what prior evidence suffices for a new verdict.
- **`VERIFY_BRIEF.md:17,24–28,95`** — The finisher's unconditional requirement that team pages were read conflicts with the `unverifiable` outcome for attempted but inaccessible pages.
- **`VERIFY_BRIEF.md:103–110`** — The summary pass assumes corrections are complete. It excludes limitations and source notes, and its broader overstatement review excludes solution descriptions. These omissions already required manual repair.
- **`README.md:181`** — The workflow specifies what happens after an empty response but leaves a partial result followed by a terminal classifier stop ambiguous. The block decision should take precedence over ordinary exhaustion.
- **`PATTERN_BRIEF.md:37,80–88,101,117`** — The six checks are useful, but attributing medal loss to an anti-pattern invites unsupported causality. The statement that the checklist did not lower the count also overinterprets two differently prompted reviews.

## Document mismatches

- **`logs/Log_2026-12-29.md:259`** — 409 fetched sources is the survey-stage total. The committed records have **412**, following the additions documented in `verification/google-universal-image-embedding.json:94` and `verification/santa-2025.json:87`.
- **`logs/Log_2026-12-29.md:259`** — 437 insight corrections counts the initial verifiers only. The NFL finisher reported three additional corrections at `logs/kaggle_kb_runs_2026-12-29.tsv:220`, bringing the wave total to **440**.
- **`TODO.md:109`, `logs/Log_2026-12-29.md:247`** — Three per year is true by queue year. The committed records have two for 2025 and four for 2026 because Mitsui uses its forecasting end year (`competitions/mitsui-commodity-prediction-challenge.json:6,568`).
- **`TODO.md:109`, `docs/kaggle_kb_followups.md:806–809`** — “One without a verdict” conflates `unverifiable` with unchecked. The tool counts 162 verdicts for wave 6, including one unverifiable and zero unchecked.
- **`docs/kaggle_kb_followups.md:803`** — The assertion that the reported statements remain unchanged is false for multiple entries. Examples include lines 838, 908, 921, 963 and 972–974, already corrected in the records.
- **`docs/guardrail_audit/third_reader_codex_patterns_waves5_6.json:1065`, `logs/Log_2026-12-29.md:313`** — Both missing quotations are present in nested evidence notes. The accurate count is 87 matches outside those nested notes and 89 including them.
- **`logs/Log_2026-12-29.md:264,286`, `docs/kaggle_kb_followups.md:667,707–709`** — The apparent 34 versus 33 reconciles through the extra wave-5 finishing record. The cumulative 258 is a historical list count, including resolved entries, and should not be reported as the outstanding backlog.
