# Maintainer spot check of wave 18: `dato-native`, rank 71

What was compared: the rank 71 solution entry of `survey/kaggle_kb/competitions/dato-native.json` and the
sentences of insights `i1`, `i2`, `i3`, `i4` and `i5` about rank 71, against the repository that the entry cites
(`https://github.com/byzheng88/Kaggle_NativeAdvertising`).

Why this entry: the transcript audit of wave 18 printed one line for this record (its verifier made 16 fetches
and 1 search and reported 16 calls), its source can be fetched without the page proxy, and five of the six
insights of the record name rank 71 on the side of the field.

How: two direct fetches on 2026-12-31 at about 05:47Z, without the page proxy, after wave 18 had ended. The
first was the repository page (README and file list) with ten questions, the second the file
`FeatureSelection_Words.py` with five questions, each to be answered with a short quote. The fetch tool passes
the page to a small model and returns its answer. The maintainer did not read the files in full, so a quote
that the small model got wrong would not have been noticed.

Result: 17 items compared. 14 match the record. 1 matches in substance, on a page that the entry's source note
does not name (item 7). 2 are the record's own labels, which the repository does not give (the team name and
the medal). None contradicts the record. Nothing in the record was edited.

## The answer of the first fetch (repository page)

1. Rank: "Finished 71/274." It stands in the repository description: "Code used for the Kaggle competition
   "Truly native" sponsored by DATO. Finished 71/274."
2. Task: "develop an algorithim to distinguish native advertising from non-sponsored content, using ~30GB of
   training data."
3. Features: "Takes counts of various string in HTML file as features." and "Counts of words in best_words from
   FeatureSelection_Words.ipynb are also included as features."
4. Word selection: only "Performs feature selection on English words in HTML files." The method is not on the
   page.
5. Models: "Prediction on test set made using average of Random Forest and Extremely Randomized Trees."
6. N-grams, TF-IDF, XGBoost, boosting, stacking, a second level: not on the page.
7. Score or validation scheme: not on the page.
8. Size of the data: "using ~30GB of training data." The number of files is not on the page.
9. Files: `FeatureSelection_Words.ipynb`, `FeatureSelection_Words.py`, `HTMLScrape-NLP.ipynb`,
   `HTMLScrape-NLP.py`, `NativeAd-Classifier.ipynb`, `NativeAd-Classifier.py`, `README.md`.
10. Anything that did not work, dates, or when pages were downloaded: not on the page.

## The answer of the second fetch (`FeatureSelection_Words.py`)

1. `best_words`: "# Output 45 words with the highest feature importance scores", then
   `best_words = [item[0] for item in word_scores[0:45]]`.
2. A frequency table over all rows of `WordCounts.csv`:
   `WordFreqs = pd.DataFrame(word_freq,columns = ["word","freq"])`. It is not split by label.
3. Two stages: "# Construct Dataframe including only the 100 most common words", then a Random Forest fitted
   on those words against the label, and its `feature_importances_`.
4. 45 words, plus a hard-coded list of 6 more (`best_words_2`).
5. It reads `WordCounts.csv` ("# This code takes WordCounts.csv from NativeAd-Classifier as input") and the
   labels in `train_v2.csv`.

## The 17 items

| # | The record says | Repository | Result |
|---|---|---|---|
| 1 | rank 71, from the author's statement 'Finished 71/274' | "Finished 71/274." | match |
| 2 | team: the GitHub handle, team name not known | the handle is in the address; no team name | the record's label |
| 3 | medal unknown | not stated | the record's label |
| 4 | source note: README and file list, no scores and no validation scheme | first fetch, items 7 and 9 | match |
| 5 | counts of various strings in each HTML file | "counts of various string in HTML file as features" | match |
| 6 | plus counts of a list of selected English words (`best_words`) | "Counts of words in best_words ... are also included as features" | match |
| 7 | the words were chosen from a word-count table of the training files | not in the README; the script reads `WordCounts.csv` and the training labels and picks 45 of the 100 most common words by Random Forest importance | in substance, see below |
| 8 | fed to a Random Forest and Extremely Randomized Trees | "Random Forest and Extremely Randomized Trees" | match |
| 9 | whose predictions were averaged | "made using average of" | match |
| 10 | no n-grams, no boosting and no second level appear in the README | first fetch, item 6 | match |
| 11 | nothing listed as not working | first fetch, item 10 | match |
| 12 | stack tokens `random-forest`, `extra-trees`, `word-counts`, `string-counts`, `word-selection`, `averaging` | first fetch, items 3 and 5 | match |
| 13 | `i1`: rank 71 averaged a Random Forest and Extra Trees | first fetch, item 5 | match |
| 14 | `i2`: the quote "Prediction on test set made using average of Random Forest and Extremely Randomized Trees." | the same sentence | match |
| 15 | `i3`: rank 71 among the teams with counts of strings and with selected English words | first fetch, item 3 | match |
| 16 | `i4`: the README does not say whether any of the counted words or strings date a page | first fetch, item 10 | match |
| 17 | `i5`: about 30GB of training data | "~30GB of training data" | match |

Item 7: the record's sentence agrees with the script, which picks the words from a table of counts per file.
The entry's source note names the README and the file list only, so a reader of the record cannot tell that
this detail comes from a script. The note was left as it is and the point is listed in the follow-ups.

Items 2 and 3: the leaderboard was not read for this check, so the team name behind the handle and the medal
of rank 71 stay as the record has them.
