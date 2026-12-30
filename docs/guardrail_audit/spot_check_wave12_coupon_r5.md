# Maintainer spot check of wave 12: `coupon-purchase-prediction`, rank 5

What was compared: the rank 5 solution entry of `survey/kaggle_kb/competitions/coupon-purchase-prediction.json`
and the sentences of insights `i1` and `i6` about rank 5, against two files of the repository that the entry cites
(`https://github.com/nagadomi/kaggle-coupon-purchase-prediction`): `README.md` and `train.py`.

How: two direct fetches of the raw files on 2026-12-30 at about 02:29Z, without the page proxy, after wave 12 had
ended. The fetch tool passes the page to a small model and returns its answer. The text below is those answers, asked
to quote verbatim. The maintainer did not read the whole files, so a quote that the small model got wrong would not
have been noticed.

Result: 18 items compared. 16 match the record. 2 are not established by these fetches; both are listed at the end.
The score of the entry (0.00890) comes from the leaderboard and was not checked; the README gives 0.008905 for the
submitted solution. Nothing in the record was edited.

## The answer of the fetch of `train.py`

**(1) Hidden layers and dropout:** `"h1": 512, "h2": 32,` and `"dropout1": 0.5,` and `"dropout2": 0.1,`

**(2) Standardisation:** `scaler = StandardScaler()`. The scaler is fit on training data with `scaler.fit(x)` and
applied with `x = scaler.transform(x)`.

**(3) Batch size:** `BATCH_SIZE = 128`, passed as `model.train(x, y, batchsize=BATCH_SIZE, verbose=True)`.

**(4) Epochs:** `N_EPOCH = 120`.

**(5) Learning rate:** The initial rate is `"lr": 0.01,`. At epoch 100 the rate is decayed:
- `if epoch == 100:`
- `model.learning_rate_decay(0.5)`

**(6) Training data generation:** Each epoch runs `x, y = dataset.gen_train_data(num_nega=NEGA_WEIGHT)`, where
`NEGA_WEIGHT = 2`. The data is resampled every epoch.

**(7) Validation data:** The file loads `dataset = Dataset.load_pkl("data/valid_28.pkl")` in validation mode. The
script does not say which weeks are held out. The filename is the only hint. The negatives are set by
`x0_test, x1_test = dataset.gen_valid_data_pairwise(num_nega=20)`.

**(8) Validation metrics:**
- Every epoch, in validation mode: `print("valid pairwise ranking accuracy: {}".format(float(acc.data)))`
- Every 10 epochs, in validation mode: `if epoch % 10 == 0:` followed by `eval_map(model, scaler, dataset, k=10)`,
  which prints `"valid MAP@{}: {}\n"`.
- Training output: `model.train(..., verbose=True)` runs every epoch, but the file contains no explicit
  training-loss print.

**(9) Deep learning library:** `from chainer import Variable`. The model class `MLP3` is imported from a local `mlp3`
module, so its underlying framework is not shown beyond that.

**(10) XGBoost:** Not in the file.

## The answer of the fetch of `README.md`

**1. Placement and "simple version"**
- "This code is able to achieve a 5th place score (Private LB: 0.008776)."
- "This repositoy provides a simple version of 5th place solution." (The README spells "repositoy" this way.)

**2. Score numbers**
- Private LB 0.008776: "This code is able to achieve a 5th place score (Private LB: 0.008776)."
- Private LB 0.008905: "But this is not a full version of my submitted solution (Private LB: 0.008905)."
- Public LB: not stated.

**3. Model**
- Number of layers: not stated.
- Library: "pip: numpy(1.9), scipy, pandas, sklearn, sklearn-pandas, chainer"
- The only architecture hint is the output filename, "submission_mlp.csv," which suggests an MLP. The README does not
  say this explicitly.

**4. XGBoost and averaging**
- "My submitted solution is average of this solution and another XGBoost solution."
- The README does not say whether this repository includes any XGBoost code.

**5. Validation**
- "validation-set: last 4 weeks."
- Commands: "python make_data.py --validation" and "python train.py --validation"

## Items of the record, one by one

| # | What the record says (rank 5) | Where | Result |
|---|---|---|---|
| 1 | the repository is a simple version of the 5th place solution | source note | match |
| 2 | this code scores 0.008776 private | source note, summary, key point | match |
| 3 | the submitted solution scored 0.008905 private | source note, summary, key point | match |
| 4 | the submitted solution averages the network with a separate XGBoost solution | summary, key point | match |
| 5 | the network is written in chainer | summary, stack | match |
| 6 | hidden sizes 512 and 32 | key point | match |
| 7 | dropout 0.5 and 0.1 | key point | match |
| 8 | inputs standardised | key point | match |
| 9 | batch size 128 | key point | match |
| 10 | 120 epochs | key point | match |
| 11 | learning rate 0.01, halved at epoch 100 | key point | match |
| 12 | the training set is drawn again at every epoch with `gen_train_data(num_nega=2)` | key point, i1 | match |
| 13 | local validation on the last 4 weeks | key point, i6 | match |
| 14 | pairwise ranking accuracy against 20 negatives every epoch | key point | match |
| 15 | MAP@10 every 10 epochs | key point | match |
| 16 | the features and the loss were not read | summary, source note | match (the loss is in `mlp3.py`, which these fetches did not read either) |
| 17 | the network has 3 layers ("3-layer MLP") | summary | not established: the class is named `MLP3` and the README gives no number of layers. The record takes the number from a search summary and says so in the note of its third source |
| 18 | the accuracy is of `f(x0) > f(x1)` | key point | not established: the answer quotes the printed name of the metric and the call that builds the pairs, not the comparison |
