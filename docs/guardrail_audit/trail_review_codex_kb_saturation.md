# Review of the decision trail of the saturation run (Codex, gpt-6.3-astra, read-only)

Run on 2026-12-30 on a clean copy of commit `dd1333c`, with the repository only. The reviewer had no conversation, no workflow journal and no agent transcript. Scope: the decision rows from `2026-12-29T23:59:43Z` on. The operator's answers are in `logs/Log_2026-12-30.md`, in the section headed 「記録の点検（Codex）と、その答え（飽和の実験）」. The text below is the reviewer's answer as it came.

## Weak or misleading evidence

- **2026-12-30T03:23:10Z decide** — `docs/kaggle_kb_saturation.md:226` calls three additional patterns from one competition unlikely because the maximum was 1.04. That is a wave average. In wave 10 alone, `airbus-ship-detection`, `landmark-retrieval-2020` and `landmark-retrieval-2021` each contributed to three newly created patterns (`waves.json:582–598`).
- **2026-12-30T03:23:10Z decide** — `docs/kaggle_kb_saturation.md:192,203` claims the comparison row preserves wave 10's acceptance values. At `5b99bf6`, 99/150 insights were under earlier rules (66%), versus the reported 100/150 (67%) from the subsequent update. Compare `series_3543bb2.tsv:14` and `series_156bb61.tsv:14`.
- **2026-12-30T03:23:10Z decide** — `docs/kaggle_kb_saturation.md:217` says both waves were at most half the plateau level. Wave 11's five created rules per 16 competitions equal 7.5 per 24, above half of 13.6 (6.8). The actual stopping limits of five and seven are correct.
- **2026-12-30T03:23:10Z decide** — `docs/kaggle_kb_saturation.md:184,202` retains the 24-competition power-law prediction of 13.5 when comparing against 23 competitions. The fitted coefficients give 12.90 for the actual increment from 253 to 276.
- **2026-12-30T03:23:10Z decide** — `docs/kaggle_kb_saturation.md:217` describes 84% and 81% as entering pre-existing patterns. Counting patterns actually present before each update gives 90/108 and 115/144 (83% and 80%). The retrospective definition at lines 25–31 credits newly written patterns to earlier waves.
- **2026-12-30T01:15:10Z review-fix** — The claim that no earlier defect recurred overlooks the denominator problem already identified in `review4_kb_saturation_round2.md:147–153` and raised again in round 3 at lines 25–30.
- **2026-12-30T00:31:38Z audit** — Three reviewers identified the exponent discrepancy, rather than two (`review4_kb_saturation_round1.md:58,147,293`). The corrected exponent itself is 0.631432.

## Verification without retained proof

- **2026-12-29T23:59:43Z decide** — The first Git evidence of the rule is `a26995e` at 00:07:30Z, containing both the decision and launch rows (`logs/decisions_kaggle_kb.tsv:282–284`). The experiment document followed at 00:09:56Z, after both launches (`logs/Log_2026-12-30.md:382–385`). Pre-launch fixation cannot be independently established.
- **2026-12-30T00:11:01Z ship** — `logs/Log_2026-12-30.md:391–395` records approval and three scan hits. There is no original approval, retained scan output or PR-update receipt. The local origin tracking reference ends at `a783897`, eight commits behind HEAD.
- **2026-12-30T01:15:10Z review-fix** — `logs/Log_2026-12-30.md:384,416,437,455,507,511` claims successful detection of 72 deliberately introduced faults across six batches. The mutations and corresponding failure reports are absent. The retained reviews also do not establish the claimed full-suite runs after each fix.
- **2026-12-30T03:23:10Z decide** — The three figures at `logs/Log_2026-12-30.md:501` sum correctly to 15,417,944 tokens. Neither the agent TSV nor the retained audit summaries contain token accounting that independently establishes those figures.
- **TODO.md** — Line 131 credits the plotting script with three reviews. `logs/Log_2026-12-30.md:513` promises the third result, but only two plotting review reports exist.

## Risky decisions

- **2026-12-30T02:31:24Z decide** — The held record and verification JSON are absent from HEAD, but substantive details survive in `logs/kaggle_kb_taxonomy_gaps_2026-12-30.tsv:168–169` and `logs/kaggle_kb_recipe_problems_2026-12-30.tsv:854–858`. These seven rows include data characteristics and solution comparisons, weakening the publication hold.
- **2026-12-30T03:23:10Z decide** — The venue exception was not unique. `patterns/rerun-the-pipeline-end-to-end-inside-a-short-final-stage.json:18–19` also pairs a wave 12 insight with an older, previously uncited insight, contrary to the alternatives in `PATTERN_BRIEF.md:76`. Only one such exception received a recorded decision.
- **2026-12-30T03:23:10Z audit** — Scratch commit `62d9924` bypassed the pending-update safeguard (`tools/kb_saturation.py:384–387`) to preview the stopping result before independent review. The accepted counts agree, but launching wave 13 on that preview would have defeated the safeguard.
- **2026-12-30T00:31:38Z review-fix** — All five retained review reports specify Claude effort `xhigh` at line 4, despite `AGENTS.md:28` and `.claude/skills/review4/reviewers.env:13` requiring `max`.

## Gaps

- **2026-12-30T03:23:10Z review-fix** — Flag 13 corrected the pattern but left the contradictory `supported` insight untouched (`third_reader_codex_patterns_wave12.json:217–224,435`, `competitions/iwildcam-2020-fgvc7.json:364,404`). TODO.md does not track its correction.
- **docs/kaggle_kb.md** — Lines 128,133–134 retain three unverifiable cases, 482 consistency follow-ups, 240 checked uncited insights and 126/235 leaderboard citations. Current totals are four, 525, 163 and 142/274. Lines 133–134 also omit wave 12's 112 verifier reports and both latest pattern reviews.
- **TODO.md** — Lines 18,25–31,35 retain the old duplicate-prevention status and totals. Current figures include 1,233 partial verdicts, 224 patterns, 185 uncited insights overall, 274 verification files, 272 fully checked competitions, 177 taxonomy reports and 920 recipe reports.
- **2026-12-30T03:23:10Z decide** — The original experiment promised comparisons of solutions read (`a7e66fa:docs/kaggle_kb_saturation.md:128`). The final record at line 204 reports only insight density. The solution counts are 208, 154 and 213 for waves 10–12.
- **2026-12-30T01:15:10Z review-fix** — TODO.md:22–23 omits the unresolved update-assignment check (`logs/Log_2026-12-30.md:453`), shared Git helper work (438), and the ambiguity over search-summary-only top solutions (`docs/kaggle_kb_followups.md:2741`).
