# Maintainer spot check of wave 10: `pku-autonomous-driving`, rank 32

What was compared: the rank 32 solution entry of `survey/kaggle_kb/competitions/pku-autonomous-driving.json` and the
sentence of insight `i1` about rank 32, against the README of the repository that the entry cites
(`https://github.com/RayXie29/Kaggle-Peking-University-Baidu-Autonomous-Driving-32-place-solution`).

How: one direct fetch on 2026-12-29 at about 21:20Z, without the page proxy. The fetch tool passes the page to a small
model and returns its answer. The text below is that answer, asked to quote verbatim. The maintainer did not read the
whole page, so a quote that the small model got wrong would not have been noticed.

Result: 17 items compared. 15 match the record. 2 differ and are listed at the end. Nothing in the record was edited.

## The answer of the fetch

**(1) Final ensemble models, backbones, decoders**

- "I trained 4 models for this competition, and ensemble them in the end to be my final submission answer."
- "1. CenterNet(UNet++ decoder) with efficietnet B3 backbone"
- "2. CenterNet(msra decoder) with efficietnet B2 backbone"
- "3. CenterNet(msra decoder) with efficietnet B3 backbone"
- "4. CenterNet(msra decoder) with efficietnet B4 backbone"
- "I changed the decoder to UNet++ in the last few days."

**(2) Loss functions and weights**

- "Focal Loss for heatmap head"
- "L1 Loss for rotation and depth head"
- "The total loss is sum by some weightings of these 3 losses, which are"
- `0.1 : (0.9)*1.25 : (0.9)*1.5 = heatmap_loss : rotation_loss : depth_loss`

**(3) Sigmoid on the heatmap output**

- "But there is a different between my implementation and original article,"
- "I performed the sigmoid activation on output of heatmap head."
- "This change can make the training much stable."

**(4) Train/validation split and k-fold**

- "Training data : 80% of original dataset, validation data : 20% of original dataset."
- "(I didn't perform k-fold training, so there is no hold-out dataset.)"

**(5) Optimizer and learning-rate schedule**

- "Optimizer : Adam optimizer"
- "Intital learning rate : 6e-4"
- "The learning rate is decreased by x = x*0.5 if the validation mAP didn't improve in 2 epochs."

**(6) Model selection**

- "Instead, I use the prediction of validation dataset to calculate the mAP in the end of every epoch,"
- "and use the mAP score to be the monitering metric of training."
- "I discard the validation on losses of validation dataset."

The README does not use the phrase "best model." It says validation mAP is the monitoring metric, and validation loss
was dropped for that purpose.

**(7) Augmentations**

- "1. Random Gamma", "2. Random brightness", "3. Random contrast", "4. Gaussian noise", "5. Blur", "4. Horizontal flip",
  "5. Camera rotation" (the list as written, with numbering repeated)
- "Camera rotation is added after the comptition, this is a very important augmentation techique in this competition."
- "Since there are only around 4000 pictures for training,"
- "so camera rotation is a great way to expand the training dataset."

**(8) Credits to other people or kernels**

- "The main architecture of this solution is CenterNet, which is a very great work from Objects as Points."
- "The implementation of Rotation head came from a great public kernel in this competition."
- "And the heatmap and depth heads came from the original article of CentetNet."
- "And this augmentation techique is shared by a person who won the first place - outrunner in this compeititon."
- The References section lists kernels by title, and their author names appear only in the URLs (for example, hocop1
  in the centernet-baseline link).

**(9) Rank, medal, or leaderboard scores**

Not on the page. The README text states no rank, medal, or public or private leaderboard score. The "32-place" appears
only in the repository name, not in the README.

## The two differences

1. The entry's summary says "the rotation head of the hocop1 kernel". The README says "a great public kernel in this
   competition" and names no author in that sentence. The record says more than the page.
2. The entry's key point says "Model selection on validation mAP computed after every epoch, not on validation loss".
   The README calls the mAP "the monitering metric of training" and does not speak of selecting a model. A difference
   of wording.

## Not retained for earlier waves

The spot checks of waves 7, 8 and 9 (`walmart-recruiting-store-sales-forecasting`, `mercari-price-suggestion-challenge`,
`facebook-v-predicting-check-ins`) were done the same way. Their fetch answers are in the session record only and were
not saved to the repository, so the log's statements about them cannot be checked from the repository.
