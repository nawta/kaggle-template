# Maintainer spot check of wave 16: `restaurant-revenue-prediction`, rank 54

What was compared: the rank 54 solution entry of
`survey/kaggle_kb/competitions/restaurant-revenue-prediction.json` against the README of the repository that the
entry cites (`https://github.com/ytmytm/kaggle-restaurant-revenue-predictio`).

Why this entry: its only source is a page that can be fetched without the page proxy, and the address ends in
`predictio`, which looked like a cut-off address. No insight of the record names rank 54, so the check covers the
solution entry only.

How: two direct fetches of the repository page on 2026-12-30 at about 15:22Z, without the page proxy, after
wave 16 had ended. The fetch tool passes the page to a small model and returns its answer. The first call asked
for the README in full and got a summary with two quotes. The second call asked eight yes-or-no questions, each
with a short quote. The maintainer did not read the whole file, so a quote that the small model got wrong would
not have been noticed.

Result: 18 items compared. 16 match the record. 1 is the record's own label, which the README does not give
(the medal). 1 is supported in part: the README says the model beat the author's other attempts, and the fetch
was not asked whether it names them. None contradicts the record. Nothing in the record was edited.

## The answers of the two fetches

First call:

- Repository name as the page shows it: `kaggle-restaurant-revenue-predictio`. The address is not cut off.
- The README is titled "Kaggle Restaurant Revenue Prediction solution", by Maciej Witkowiak.
- "Due to small amount of train data I used public leaderboard for model validation, hence all data was used for
  training."
- "I used lasso for feature selection and random forest for actual model."
- In the small model's words: the only improvement was adding log(days-since-restaurant-open) as a predictor;
  54th of 2,257 on the private leaderboard and 110th on the public leaderboard.

Second call:

1. The words "generated nice gaussian curve" are in the README.
2. "it used a small subset of features but performed the best."
3. "add log(days-since-restaurant-open) as a predictor instead of just using the raw number."
4. "The model had clear advantages when compared to my other attempts"
5. "this earned "top 10%" badge for me". No medal is named.
6. No team is named. One author is named, and the README says "My best solution."
7. No language or package is named. The file list shows `script.R` and `data.Rda`.
8. Cross-validation is not mentioned.

## The 18 items

| # | The record says | README | Result |
|---|---|---|---|
| 1 | rank 54 | 54th of 2,257 on private | match |
| 2 | 2,257 teams | the same number | match |
| 3 | public 110th | 110th on public | match |
| 4 | author Maciej Witkowiak (ytmytm) | "by Maciej Witkowiak" | match |
| 5 | medal silver | "top 10%" badge only | the record's label, see below |
| 6 | the address ends in `predictio` | the repository carries that name | match |
| 7 | Lasso for feature selection | "I used lasso for feature selection" | match |
| 8 | a random forest is the final model | "random forest for actual model" | match |
| 9 | the forest uses a small subset of features | "it used a small subset of features" | match |
| 10 | revenue was log-transformed | answer 1 of the second call | match |
| 11 | quote 'generated nice gaussian curve' | the same words | match |
| 12 | log(days since opening) as a predictor | answer 3 | match |
| 13 | it replaced the raw day count | "instead of just using the raw number" | match |
| 14 | it was the only feature that improved the model | first call, in the small model's words | match, not quoted |
| 15 | the training set was small, so all rows were used for training | first quote of the first call | match |
| 16 | the public leaderboard was the validation set | the same quote | match |
| 17 | other attempts performed worse; the README does not name them | "clear advantages when compared to my other attempts" | in part, see below |
| 18 | stack tokens `lasso`, `random-forest`, `log-target`, `feature-selection` | items 7 to 10 | match |

## The two items that are not plain matches

- Item 5, the medal: the README says only that the result earned a "top 10%" badge. The record's `silver` does
  not come from the README. The check did not look up where the label comes from.
- Item 17: the README says the model had clear advantages over the author's other attempts. The fetch was not
  asked whether the README names those attempts, so the second half of the record's sentence is not checked.
