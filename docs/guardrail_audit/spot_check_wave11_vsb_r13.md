# Maintainer spot check of wave 11: `vsb-power-line-fault-detection`, rank 13

What was compared: the rank 13 solution entry of `survey/kaggle_kb/competitions/vsb-power-line-fault-detection.json`
and the sentences of insights `i1` and `i6` about rank 13, against the README of the repository that the entry cites
(`https://github.com/MaxHalford/kaggle-vsb-power`).

How: one direct fetch on 2026-12-29 at about 22:02Z, without the page proxy, while wave 11 was still running. The
record had finished its three phases (survey, check, summary pass) by then. The fetch tool passes the page to a small
model and returns its answer. The text below is that answer, asked to quote verbatim. The maintainer did not read the
whole page, so a quote that the small model got wrong would not have been noticed.

Result: 16 items compared. 14 match the record. 1 is not established by this fetch and 1 is a difference of wording;
both are listed at the end. The score of the entry (0.68333) comes from the leaderboard and was not checked. Nothing
in the record was edited.

## The answer of the fetch

**(1) Title and rank**

- Title: "Kaggle VSB power line fault detection"
- Rank: "I managed to reach the top 10 of the competition." The exact "13th place" appears only in the page's About
  sidebar ("13th place solution"), not in the README body.

**(2) Combining the three signals, classes, and permuting/augmenting**

- "Because each signal has a binary label and there were 3 signals per label this resulted in an `2^3 = 8` class problem."
- "I then converted the problem to a multi-class classification problem by joining the signals of each measurement together."
- "What's more by permuting the 3 signals I was able to augment the multi-label dataset by a factor of `3! = 6`."

**(3) Aligning signals, zero crossings, sine period, k-means**

- "Although each signal represents one period of an electrical sine wave, they don't all start at the same time."
- "To align the signals I used a simple method which starts by searching for the two points where the signal crosses 0."
- "Because there is a lot of noise I used a k-means clustering scheme with `k = 2` to approximate the two positions."

**(4) Cross-validation folds, saving, caching, parallelism**

- "I save these as a JSON file called `folds.json` in the `oof` directory and load them during the machine learning phase."
- "putting signals from the same measurement in the training folds as well as the validation folds" (describing leak prevention)
- "before computing the features I first loaded the ones that had already been computed"
- "extracted the features in parallel using a `ThreadPoolExecutor`"

**(5) Model and features**

- Model: "My solution is very standard and consists in manually extracting features before feeding them to LightGBM."
  No other model is named.
- Features: "I won't go into detail about which features I extracted". The README does not list the features.

**(6) Leaderboard position and stopping**

- "I managed to reach the top 10 of the competition."
- "I gave up the competition when RNNs arrived."

**(7) RNNs, neural networks, deep learning**

- "However RNNs seem to be the right way to go, but I'm not very interested in deep learning."
- "I didn't really exploit this as I gave up the competition when RNNs arrived."

**(8) Scores or metric values**

- Not on the page.

## The two items that do not match

1. The entry's key point says the alignment makes a signal "start at 0 and rise". The quotes returned speak of the
   two points where the signal crosses 0. Whether the README also says that the aligned signal rises is not
   established by this fetch.
2. The note of the source calls the page the "README of the repository titled '13th place solution'". The words
   "13th place solution" are the repository's description, not the title of the README. A difference of wording.
