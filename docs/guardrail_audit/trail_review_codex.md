**Weak or misleading evidence**
- `wave1 23:27:31` — “No claim was absent” overstates the verdicts. Cassava i2’s verifier explicitly found the field claim wrong. IEEE i2 is `supported` despite the silver write-ups going unchecked.
- `wave1 23:27:31` — Only 64/156 insights were checked, preferentially high-confidence numerical ones. The claim that unchecked insights carry the same error rate is unsupported.
- `84ef101` — `VERIFY_BRIEF.md` instructs verifiers to delete wholly unsupported insights **and their checks**. Zero unsupported verdicts cannot establish that none were encountered.
- `guardrail-audit 23:27:31` — The local hook probe and results were committed in `9829179`, as were the original cases and consolidated before/after TSV. Raw timing and fuzz results were not.
- `9829179` — Experiment 5’s baseline comes from reviewer reports. `eval_proofs.py` survives, but neither execution transcript does. The claimed independent reproductions cannot be checked.

**Verification without retained proof**
- `guardrail-verify 00:45:49`, `review-fix 01:36:40` — No committed pytest output supports the intermediate clean runs or final 1,568 passes. Hydra/wandb integration can skip and remains open in TODO.
- `review 01:36:40` — Neither local review report is committed. The audit summarizes 13 of 20 findings. The second round remains “running,” with no disposition. The KB’s second review is also unrecorded.
- `guardrail-verify 00:45:49` — The six session results exist, but cover `6759c66`, preceding subsequent hook changes. The harness always returns zero, and submission denial cannot distinguish hook enforcement from permission rules.

**Risky decisions**
- `pilot 22:43:38` — Scaled after reading one of six records and two of 59 patterns. Eight subsequent agents had already received the outdated brief.
- `8d8fe8d` — `VERIFY_BRIEF.md` quietly discloses that one verifier executed another’s temporary script. Neither the trail nor TODO identifies the affected records or documents rechecking.
- `fe3f48b` / `9829179` — The 369/369 regression result uses 15 revised expectations and a frozen test fixture. The original measurement remains 352/369. Hugging Face restrictions also expanded the template’s scope based on personal permissions.

**Easily missed consequences and omissions**
- `9ef1a64` / `87d1f59` — Existing freezes require refreezing and older runs require retraining. Yet `collect_results.merge` preserves previously comparable ledger rows when their artifact directories disappear.
- `87d1f59` — Per-run CV checks now respect target dtype, but series fingerprints still round targets to float32. The regression test’s 100000001 and 100000000 can still share a series despite RMSE 1 versus 0.
- `dd46fae` / `b26d648` — Notebook submissions require `--run`, but the notebook version’s actual provenance remains unverified. Postprocessed files require `--untracked` and lose CV attribution.
- `e37898c` — `loop_guard check` consumes a trial before job launch. A failed or duplicate launch can spend budget without training.
- `e695e02` — TODO still lists the fixed `time_column`/`train_on="rest"` defect and outdated reviewer status. The three final `01:41:20` trail rows are uncommitted.
