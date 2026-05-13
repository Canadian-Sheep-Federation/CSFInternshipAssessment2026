# Report

## Approach

The pipeline embeds every image with a frozen **DINOv2 ViT-S/14** backbone (loaded via `timm`), L2-normalises the 384-d vectors, and scores each query against the gallery with cosine similarity. The gallery is one centroid per dog (mean of L2-normalised reference shots); per-query top-k retrieval falls out of an `argsort` on the resulting `(Q, n_dogs)` score matrix. Open-set behaviour is a threshold on the best gallery similarity, with the threshold chosen by F1-maximisation on the held-out unknown set.

Key decisions:

- **Self-supervised ViT (DINOv2) vs supervised classifiers.** ImageNet-supervised ViTs optimise thousands of *categories*: the training signal encourages collapsing within-class appearance so different individuals of the same breed can look very similar in embedding space. DINO-style self-distillation instead rewards *instance-consistent* patch correspondences across heavy augmentations, which tends to preserve fine-grained texture, markings, and geometry — the cues that actually separate two golden retrievers.
- **No fine-tuning.** A 5–7 day prototype should first answer "how far do pretrained features get us?" before paying the cost (data, loss design, hyperparameter search) of ArcFace/triplet training. The frozen baseline turns out to be strong enough to make that trade-off worth pricing carefully.
- **224×224 with positional-embedding interpolation.** DINOv2 was pretrained at 518; 224 cuts compute ~5× on CPU/MPS with only a marginal accuracy hit, and `timm`'s `img_size=` does the interpolation correctly.
- **Centroid gallery.** Mean of unit vectors then renormalised. This weights every shot equally on the unit sphere.

## Results (DogFaceNet, 50 known dogs × 4 shots, 60 open-set queries from 20 held-out dogs)

All headline numbers are **mean ± std over 4 leave-one-shot-out folds** — every shot of every known dog plays the gallery reference exactly once. This isolates model performance from the variance that a single arbitrary reference pick bakes in.


| Metric               | LOOCV mean ± std                       |
| -------------------- | -------------------------------------- |
| Closed-set Rank-1    | **95.2% ± 2.2%**                       |
| Closed-set Rank-5    | **99.8% ± 0.3%**                       |
| Closed-set mAP       | **0.972 ± 0.014**                      |
| Open-set ROC AUC     | **0.915 ± 0.011**                      |
| Open-set PR AUC      | **0.967 ± 0.005**                      |
| F1-optimal threshold | **0.618 ± 0.006** (F1 = 0.898 ± 0.008) |


Notes:

- The F1-optimal threshold is essentially constant across folds (0.613–0.628). Even at this threshold, the system still admits ~38% of impostors due to the open-set decision being a harder sub-problem. The failure modes below explain why.

## Failure modes

**(1) Look-alike confusion within visually similar breeds.** 7 of the 13 closed-set misses are "borderline": the true match is in the top-3 but a coat-/breed-similar gallery dog scores higher by a sim gap < 0.05. Three gallery dogs (`889`, `1002`, `412`) act as "embedding magnets," winning top-1 for 3 different true dogs each. Mitigation: fine-tune a metric-learning head (ArcFace or sub-center ArcFace) on DogFaceNet identities via augmentation.

**(2) Pose / head-angle change within the same dog.** The worst single failure (query 93, dog 75, rank 6, true sim 0.43) is a frontal-pose gallery shot vs. a head-rotated query of the same dog. The cosine drops far enough that an unrelated white dog (`878`) wins. Mitigation: gallery enrolment with **2–3 shots per dog spanning poses**, and **test-time augmentation** (horizontal flip + small rotations) on the query embedded together and averaged.

## Generalisation to a low-data species (sheep)

The frozen-backbone story works for dogs only because DINOv2's pretraining set was dog-heavy. For sheep, two main assumptions break:

1. **The backbone has weaker priors.** Features for sheep faces will be noisier. Mitigations: pretrain self-supervised on unlabeled sheep imagery (DINOv2 is designed for this; a few thousand farm photos help disproportionately).
2. **Identity-discriminative cues shift from face to body.** Sheep faces are far more uniform; ear tags, fleece markings, and tail/back patterns carry more identity signal. A face-detector preprocessing step would need to become a body-detector or a full-animal crop.

