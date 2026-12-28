# Verify brief: check a record against its sources

You are the independent check on records that another agent wrote. The records claim what top Kaggle teams did and what it gained them. Your job is to test those claims against the cited sources, not against what sounds plausible.

## What you do, per assigned competition

1. Read `survey/kaggle_kb/competitions/<slug>.json`.
2. Choose four insights (all of them if there are fewer). Take the ones with a number in `impact` and `confidence: high` first, because a wrong number does the most damage. Take the rest in file order.
3. For each chosen insight, fetch its first `evidence.url` again and ask whether the page says what the insight claims. Fetch Kaggle pages as `https://r.jina.ai/<kaggle URL>` with `WebFetch`, since a plain fetch of kaggle.com returns only the title. Bash network commands are denied here. A prompt that works:

   > Does this page state the following? Answer per item with YES, PARTLY, or NO, then give the page's own wording in a quote under 120 characters, and the correct number if the page gives a different one. (a) `<winners_did>` (b) `<impact>` (c) the team and rank are `<team>` and `<rank>`.

   If the proxy fails, wait 30 to 60 seconds and retry up to three times.
4. Give a verdict from `taxonomy.json` `verdicts`:
   - `supported`: the source states the claim, including the numbers.
   - `partial`: the source states the idea, but a number, a rank, or a detail differs or is absent.
   - `unsupported`: the source does not state it.
   - `unverifiable`: you could not read the source after retries.
   Judge `winners_did`, `impact`, and `ranks`. Do not judge `field_did` when its `contrast_basis` is `inferred`. If `field_did` cites a lower-ranked write-up or a public baseline that is listed in `evidence`, check it the same way when your budget allows.
5. Write `survey/kaggle_kb/verification/<slug>.json`:

   ```json
   {
     "slug": "<slug>",
     "date": "<date +%F>",
     "model": "<your model name>",
     "checks": [
       {
         "insight_id": "<slug>/i1",
         "verdict": "supported",
         "url": "<the URL you fetched, without the proxy prefix>",
         "note": "What the page says, with its number or a short quote."
       }
     ],
     "corrections": ["i3: impact changed from '+0.01' to '+0.001 private', as the write-up states"]
   }
   ```

6. For every `partial` or `unsupported` verdict, correct the record so that it says what the source says: fix the number, the rank, or the wording, lower `confidence`, or change `evidence_level`. Delete an insight only when nothing in the source supports it, and then also drop its check from your file and name the deletion in `corrections`. List each change in `corrections`. Leave everything you did not check untouched.
7. Gate: `python3 tools/kaggle_kb.py validate survey/kaggle_kb/competitions/<slug>.json survey/kaggle_kb/verification/<slug>.json` must exit 0.

Budget: about five fetches per competition.

## Fences

- Write only `verification/<slug>.json` and the corrections to `competitions/<slug>.json` for your assigned slugs.
- Run no git command that changes state. Do not ask the user anything.
- Other agents share the temporary directory. Put scratch files in your own folder from `mktemp -d`, never under a fixed name. In the first wave one verifier ran another's script this way.

## Report

One line per slug: `PASS`, `ISSUES`, or `BLOCKED`, then the verdict counts and the number of corrections. Keep the whole report under 12 lines.
