# Dog Re-Identification — Report

## Approach

The pipeline embeds every image with a frozen **DINOv2 ViT-S/14** backbone (loaded via `timm`), L2-normalises the 384-d vectors, and scores each query against the gallery with cosine similarity. The gallery is one centroid per dog (mean of L2-normalised reference shots, renormalised); per-query top-k retrieval falls out of an `argsort` on the resulting `(Q, n_dogs)` score matrix. Open-set behaviour ("is this dog enrolled at all?") is a threshold on the best gallery similarity, with the operating point chosen by F1-maximisation on the held-out unknown set.

Key decisions:

- **DINOv2 over CLIP.** DINOv2 is self-supervised, biased toward visual structure rather than caption-aligned semantics — exactly the inductive bias for instance-level discrimination. CLIP is more biased toward categorical features ("a golden retriever") than identity.
- **No fine-tuning.** A 5–7 day prototype should first answer "how far do pretrained features get us?" before paying the cost (data, loss design, hyperparameter search) of ArcFace/triplet training. The frozen baseline turns out to be strong enough to make that trade-off worth pricing carefully.
- **224×224 with positional-embedding interpolation.** DINOv2 was pretrained at 518; 224 cuts compute ~5× on CPU/MPS with only a marginal accuracy hit, and `timm`'s `img_size=` does the interpolation correctly.
- **Centroid gallery.** Mean of unit vectors then renormalised. Standard ReID practice; weights every shot equally on the unit sphere.

## Results (DogFaceNet, 50 known dogs × 1 ref, 150 queries; 60 open-set queries from 20 held-out dogs)

| Metric | Value |
|---|---|
| Closed-set Rank-1 | 91.3% |
| Closed-set Rank-5 | 99.3% |
| Closed-set mAP | 0.948 |
| Open-set ROC AUC | 0.912 |
| Open-set PR AUC | 0.964 |
| F1-optimal threshold | 0.617 (F1 = 0.898) |

At the F1-optimal threshold the system accepts 94% of known queries (141/150) but still admits 38% of impostors (23/60) — open-set is the harder sub-problem.

## Failure modes

**(1) Look-alike confusion within visually similar breeds.** 7 of the 13 closed-set misses are "borderline": the true match is in the top-3 but a coat-/breed-similar gallery dog scores higher by a sim gap < 0.05. Three gallery dogs (`889`, `1002`, `412`) act as "embedding magnets," winning top-1 for 3 different true dogs each. Mitigation: fine-tune a metric-learning head (ArcFace or sub-center ArcFace) on DogFaceNet identities with strong augmentation. The frozen DINOv2 features are clearly good enough for retrieval; the missing ingredient is a margin loss that pulls same-identity tighter and pushes different-identity apart in the embedding space.

**(2) Pose / head-angle change within the same dog.** The worst single failure (query 93, dog 75, rank 6, true sim 0.43) is a frontal-pose gallery shot vs. a head-rotated query of the same dog. The cosine drops far enough that an unrelated white dog (`878`) wins. Mitigation: gallery enrolment with **2–3 shots per dog spanning poses**, and **test-time augmentation** (horizontal flip + small rotations) on the query embedded together and averaged. Both are zero-training fixes likely to recover several rank-1 points and improve open-set separability simultaneously, because per-dog enrolment shrinks the within-class scatter that the threshold has to clear.

## Generalisation to a low-data species (e.g. sheep)

The frozen-backbone story works for dogs only because DINOv2's pretraining set was dog-heavy. For sheep, three assumptions break:

1. **The backbone has weaker priors.** Features for sheep faces will be noisier. Mitigations: pretrain self-supervised on unlabeled sheep imagery (DINOv2 is designed for this; a few thousand farm photos help disproportionately).
2. **Identity-discriminative cues shift from face to body.** Sheep faces are far more uniform; ear tags, fleece markings, and tail/back patterns carry more identity signal. A face-detector preprocessing step would need to become a body-detector or a full-animal crop.
3. **Public ID-labelled data may not exist.** ArcFace fine-tuning becomes infeasible. Fall back to few-shot enrolment with strong augmentations and rely more on multi-view gallery aggregation and test-time augmentation to make up the gap. Evaluation also needs to change: collect a small farm-specific eval set, accept lower absolute numbers, and prioritise mAP / open-set FPR over raw Rank-1.
