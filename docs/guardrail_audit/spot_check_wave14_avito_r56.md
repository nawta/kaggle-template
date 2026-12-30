# Maintainer spot check of wave 14: `avito-context-ad-clicks`, rank 56

What was compared: the rank 56 solution entry of `survey/kaggle_kb/competitions/avito-context-ad-clicks.json`
against the README of the repository that the entry cites (`https://github.com/hitchpy/Kaggle-Avito-Context-Ad`).

Why this entry: the two agents that read the record after the surveyor disagreed about it. The verifier reported
that the README gives another reason for pandas than the record does and left the sentence. The consistency agent
then wrote that the record does not show what the README says, and left it too.

How: two direct fetches of the raw `README.md` on 2026-12-30 at about 09:10Z, without the page proxy, after wave 14
had ended. The fetch tool passes the page to a small model and returns its answer. The first answer quotes the
page. The second fetch asked for three whole paragraphs. The small model refused to quote that much and returned
summaries with short quotes. The maintainer did not read the whole file, so a quote or a summary that the small
model got wrong would not have been noticed.

Result: 18 items compared. 16 match the record, 2 of them only by the small model's summary. 1 contradicts the
record and was corrected (the reason for pandas). 1 is not in this file (it comes from the entry's second source,
a discussion thread, which was not fetched). The medal of the entry was not checked.

## The answer of the first fetch

1. **Rank and teams:** "Final score is 56 among 414, with log loss of 0.045." The page calls 56 a "score", but
   the context indicates a rank out of 414 teams.
2. **Score:** "with log loss of 0.045." It also says: "Top score is close to 0.040."
3. **Model and rationale:** "Here I tried FTRL with one-hot encoded features." The reason given: "Logistic
   regression is easy and fast to train and regularization can produce sparsity."
4. **Feature encoding:** "Here I tried FTRL with one-hot encoded features."
5. **Data loading:** "Due to my server constrain(python was not built with sqlite3), I used pandas for loading
   data." On memory: "loading the whole data into RAM to train is not possible."
6. **Validation:** "And as a result, I didn't do any validation." Changes were judged by public score: "public
   score is a good metric."
7. **Training time:** "due to the long training time(one day for me)."
8. **Ordering by date:** "how to order the data by date(which I tried but couldn't get it to work)"
9. **Biggest issues:** "the limited skill in code organization and the slow iteration process are the biggest
   issues"
10. **Personalization, PhoneRequest, VisitStream:** not stated.
11. **Libraries and tools:** "(Factorization machine)FM, vowpal wabbit and FTRL(regularized logistic
    regression)." Also pandas, and PyPy: "People reported speedup from using PyPy."

## The answer of the second fetch (summaries by the small model, with short quotes)

- Paragraph with "loading the whole data into RAM to train is not possible.": the training data is too large to
  hold in memory (over 390 million rows), so the author used online learning, updating the model on streaming
  data. Logistic regression was chosen because it is fast to train and its regularization can produce sparsity.
- Paragraph with "I didn't do any validation.": the author skipped validation because the model is simple, the
  dataset is huge, and the slow training cycle (about a day) made it impractical. Other validation approaches,
  such as sorting by date, exist.
- Paragraph with "public score is a good metric.": given the model's simplicity and the dataset's size, the
  public leaderboard score served as a sufficient metric.
- The page has roughly 300 words.

## The 18 items

| # | The record says | README | Result |
|---|---|---|---|
| 1 | rank 56 | "56 among 414" | match |
| 2 | 414 teams (source note) | "56 among 414" | match |
| 3 | log loss 0.045 | "log loss of 0.045" | match |
| 4 | FTRL | "I tried FTRL" | match |
| 5 | logistic regression | "FTRL(regularized logistic regression)" | match |
| 6 | one-hot encoded features | "one-hot encoded features" | match |
| 7 | pandas was used to load the data | "I used pandas for loading data" | match |
| 8 | pandas **because the data did not fit in memory** | "python was not built with sqlite3" | contradicts, corrected |
| 9 | the data do not fit in RAM | "loading the whole data into RAM to train is not possible" | match |
| 10 | online learning chosen because of that | second fetch, summary only | match by summary |
| 11 | no validation set | "I didn't do any validation" | match |
| 12 | the public score was used to judge changes | "public score is a good metric" | match |
| 13 | because the model is simple and the data are huge | second fetch, summary only | match by summary |
| 14 | training took about one day | "one day for me" | match |
| 15 | iteration was slow | "the slow iteration process" | match |
| 16 | ordering by date was tried and did not work | "which I tried but couldn't get it to work" | match |
| 17 | code organization and slow iteration named as the main regrets | "are the biggest issues" | match, the record's word is "regrets" |
| 18 | no personalization, one model for all users | not stated | from the thread, not fetched |

## What was changed

The summary of the rank 56 entry said that the data were "loaded with pandas because the data did not fit in
memory". Two independent reads of the README (the wave's verifier and this fetch) give the reason as a Python
built without sqlite3, and give the memory limit as the reason for online learning. The sentence now says so.
No insight was edited, so no verdict is affected. Earlier spot checks edited nothing, because their findings were
statements that the fetch could not establish. This one is a contradiction that two reads agree on.
