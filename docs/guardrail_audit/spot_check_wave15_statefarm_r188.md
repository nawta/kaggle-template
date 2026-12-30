# Maintainer spot check of wave 15: `state-farm-distracted-driver-detection`, rank 188

What was compared: the rank 188 solution entry of
`survey/kaggle_kb/competitions/state-farm-distracted-driver-detection.json` and the sentences of insights `i1` to
`i6` about rank 188, against the README of the repository that the entry cites
(`https://github.com/bdutta19/kaggle_statefarm`).

Why this entry: it is an entry without a medal whose only source is a file that can be fetched without the page
proxy, and six insights name it on the side of the field.

How: one direct fetch of the raw `README.md` on 2026-12-30 at about 11:05Z, without the page proxy, after wave 15
had ended. The fetch tool passes the page to a small model and returns its answer. The text below is that answer,
asked to quote verbatim. The maintainer did not read the whole file, so a quote that the small model got wrong
would not have been noticed.

Result: 21 items compared. 18 match the record. 3 match in substance, with a word in the record that the README
does not use; they are listed at the end. None contradicts the record. Nothing in the record was edited.

## The answer of the fetch

1. **Final rank and teams:** "Result: 188th / 1440 (Top 14%)". The page also says the score "ranks around Top 9%",
   which does not match.
2. **Own score:** "My submission scored around 0.25 in Public Leaderboard which ranks around Top 9%." It is
   labelled public. No private score is given.
3. **Architectures and frameworks:** the page does not use the term "fine-tuned". It says "CNN Models: VGG-16,
   VGG-19, ResNet-50" and "Implemented on Caffe, Keras". It also says "VGG-16 ImageNet pre-trained weights (Keras)"
   and "ResNet ImageNet pre-trained weights (Caffe)".
4. **Input size:** "Original image(640x480) to (224x224)." Whole image versus crops is not stated.
5. **Cross-validation:** "7-Fold Cross Validation split by driver." On correlation: "Inhouse Validation loss
   correlated well with Public Leaderboard."
6. **Augmentation:** "Occlusion: Zero out random block of 150x100 to simulate occlusion", "Translation: Random
   translation upto 0.2*Min(width, height)", "Scale: Scale change of +/- 0.2". Rotation: not stated.
7. **Hyperparameter search:** "Stochastic Gradient Descent, RMSprop, Adadelta, Adagrad", "[1e-1, 1e-2, 1e-3,
   1e-4, 1e-5]", "[5, 10, 20] Epochs".
8. **CAM:** "Visualization inspired by VGG-CAM model in Keras" and "Visualizing CNN is cumbersome, but definitely
   fun!" The page does not say what the maps were used for beyond visualization.
9. **What did not work:** "Resnet-152, the best CNN model who won ImageNet2015, is too big for this model
   (overfits)", "VGG-16, VGG-19, GoogleNet, ResNet-50 trained from scratch did not converge", "Intended same setup
   in Keras, Caffe, Tensorflow, but results differ -> need to dig deeper into implementation of each platforms".
10. **Gap to the top:** "I need to improve on Machine Learning part (cross-validation, generalization, quick and
    smart iteration)." Also: "I have the same tools/model architecture as top ranking kagglers."
11. **Nearest neighbours, pseudo labels, test images:** not stated for the author's own solution. They appear
    only in the section that describes other competitors.

## The 21 items

| # | The record says | README | Result |
|---|---|---|---|
| 1 | rank 188 | "188th / 1440" | match |
| 2 | 1,440 teams | "188th / 1440" | match |
| 3 | about 0.25 on the public LB | "around 0.25 in Public Leaderboard" | match |
| 4 | VGG-16, VGG-19 and ResNet-50 | "CNN Models: VGG-16, VGG-19, ResNet-50" | match |
| 5 | Caffe and Keras | "Implemented on Caffe, Keras" | match |
| 6 | the three networks were fine-tuned | pre-trained weights named for VGG-16 and ResNet | in substance, see below |
| 7 | images resized from 640x480 to 224x224 | "Original image(640x480) to (224x224)" | match |
| 8 | the whole image was used | not stated | in substance, see below |
| 9 | 7-fold cross-validation by driver | "7-Fold Cross Validation split by driver" | match |
| 10 | validation loss correlated well with the public leaderboard | "correlated well with Public Leaderboard" | match |
| 11 | zeroing a random 150x100 block | "Zero out random block of 150x100" | match |
| 12 | translation up to 0.2 of the shorter side | "upto 0.2*Min(width, height)" | match |
| 13 | scale of plus or minus 0.2 | "Scale change of +/- 0.2" | match |
| 14 | optimizers SGD, RMSprop, Adadelta, Adagrad | the same four | match |
| 15 | learning rates 1e-1 to 1e-5 | "[1e-1, 1e-2, 1e-3, 1e-4, 1e-5]" | match |
| 16 | 5, 10 or 20 epochs | "[5, 10, 20] Epochs" | match |
| 17 | CAM maps were used for visualisation only | "Visualization inspired by VGG-CAM" | in substance, see below |
| 18 | ResNet-152 was too big and overfit | "is too big for this model (overfits)" | match |
| 19 | VGG-16, VGG-19, GoogleNet and ResNet-50 from scratch did not converge | the same sentence | match |
| 20 | the same setup gave different results in Keras, Caffe and TensorFlow | "but results differ" | match |
| 21 | cross-validation, generalization and iteration named as the gap, not tools or architectures | items 10 above | match, the record's word is "disciplined" where the README has "quick and smart" |

Items 1 to 5 and 7 to 21 are in the solution entry. Insights `i1` and `i2` say that the rank 188 author does not
mention neighbours or pseudo labels; point 11 of the answer agrees. Insight `i3` repeats items 9 and 10, `i4`
items 8 and 17, and `i5` items 11 to 13 and 19. Insight `i6` says that rank 188 fed single frames, which the
README neither states nor contradicts.

## The three items that match only in substance

- Item 6, "fine-tuned": the README names ImageNet pre-trained weights for VGG-16 (Keras) and for ResNet (Caffe)
  and says that the networks trained from scratch did not converge. It does not use the word "fine-tuned" and
  names no pre-trained weights for VGG-19.
- Item 8, "whole images": the README gives only the resize. It mentions no crop, and it does not say "whole".
  Insight `i4` lists rank 188 among the pipelines that fed the whole frame.
- Item 17, "for visualisation only": the README shows the maps under a visualization heading and names no other
  use. "Only" is the record's word.
