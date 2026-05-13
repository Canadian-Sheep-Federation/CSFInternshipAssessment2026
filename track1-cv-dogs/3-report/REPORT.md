# Dog Re-Identification — Report

## Approach

The pipeline embeds every image with a frozen **DINOv2 ViT-S/14** backbone (loaded via `timm`), L2-normalises the 384-d vectors, and scores each query against the gallery with cosine similarity. The gallery is one centroid per dog (mean of L2-normalised reference shots, renormalised); per-query top-k retrieval falls out of an `argsort` on the resulting `(Q, n_dogs)` score matrix. Open-set behaviour ("is this dog enrolled at all?") is a threshold on the best gallery similarity, with the operating point chosen by F1-maximisation on the held-out unknown set.

Key decisions:

- **Self-supervised ViT (DINOv2) vs supervised classifiers.** ImageNet-supervised ViTs optimise thousands of *categories*: the training signal encourages collapsing within-class appearance so different individuals of the same breed can look very similar in embedding space. DINO-style self-distillation instead rewards *instance-consistent* patch correspondences across heavy augmentations, which tends to preserve fine-grained texture, markings, and geometry — the cues that actually separate two golden retrievers. For ReID, that inductive bias is the right family to start from; the meaningful comparison is SSL versus class-supervised backbones.
- **No fine-tuning.** A 5–7 day prototype should first answer "how far do pretrained features get us?" before paying the cost (data, loss design, hyperparameter search) of ArcFace/triplet training. The frozen baseline turns out to be strong enough to make that trade-off worth pricing carefully.
- **224×224 with positional-embedding interpolation.** DINOv2 was pretrained at 518; 224 cuts compute ~5× on CPU/MPS with only a marginal accuracy hit, and `timm`'s `img_size=` does the interpolation correctly.
- **Centroid gallery.** Mean of unit vectors then renormalised. Standard ReID practice; weights every shot equally on the unit sphere.

### Alternatives to DINOv2 worth exploring

More relevant axes (DINO variants on the same folds are summarised in `ablation.json`):

1. **Stay in the DINO family, add capacity / resolution.** On our cached four-fold ablation, **DINOv2 ViT-B/14 @ 224** improves mean closed-set Rank-1 and mAP over **ViT-S/14 @ 224** with higher latency. **ViT-S @ native 518×518** does not monotonically beat ViT-S @ 224 on those folds (mean Rank-1 is slightly lower; variance across folds is visible), so resolution scaling should be **measured**, not assumed. ViT-L and 518 for larger variants remain natural next tries.
2. **Metric learning on top of frozen or partially frozen features.** ArcFace / CosFace / triplet on DogFaceNet identities directly optimises the decision boundary we care about. Often the largest practical jump for animal ReID when labels exist; pairs naturally with DINOv2 as a feature extractor before a small embedding head.
3. **Other dense SSL backbones.** iBOT, DINOv3 (when stable in `timm`), EVA / MAE hybrids — same use pattern as DINOv2: L2-normalised CLS or pooled tokens, then cosine. Worth ablating if you already have an embed cache pipeline; pick by validation mAP, not by pretraining narrative alone.
4. **Specialist face / animal checkpoints.** Human face encoders (e.g. InsightFace) or dog-face–trained networks can excel when crops and pose match how they were trained; they can hurt when domain shifts (full body, profile, motion blur). Treat as a *domain-fit* choice, not a generic default.
5. **Ensembles and test-time augmentation.** Average embeddings over flips / scales before centroiding — cheap, sometimes matches a half-step in backbone scale without new weights.

## Results (DogFaceNet, 50 known dogs × 4 shots, 60 open-set queries from 20 held-out dogs)

All headline numbers are **mean ± std over 4 leave-one-shot-out folds** — every shot of every known dog plays the gallery reference exactly once. This isolates model performance from the variance that a single arbitrary reference pick bakes in.

| Metric | LOOCV mean ± std |
|---|---|
| Closed-set Rank-1 | **95.2% ± 2.2%** |
| Closed-set Rank-5 | **99.8% ± 0.3%** |
| Closed-set mAP | **0.972 ± 0.014** |
| Open-set ROC AUC | **0.915 ± 0.011** |
| Open-set PR AUC | **0.967 ± 0.005** |
| F1-optimal threshold | **0.618 ± 0.006** (F1 = 0.898 ± 0.008) |

Two notes:

- The CV exercise raised the headline Rank-1 from 91.3% (the original arbitrary fold) to 95.2%. The original number was the worst of the four folds — visible only because we ran CV. This is exactly what reference-pick variance looks like, and exactly why a single-fold report on a 1-shot gallery is unsafe to ship as the headline.
- The F1-optimal threshold is essentially constant across folds (0.613–0.628). The open-set operating point is a property of the data, not of which reference shot we happened to pick. Even at that threshold, the system still admits ~38% of impostors — the open-set decision is the genuinely harder sub-problem, and per-fold variance there is small (PR AUC std 0.005). The failure modes below explain why.

## Failure modes

**(1) Look-alike confusion within visually similar breeds.** 7 of the 13 closed-set misses are "borderline": the true match is in the top-3 but a coat-/breed-similar gallery dog scores higher by a sim gap < 0.05. Three gallery dogs (`889`, `1002`, `412`) act as "embedding magnets," winning top-1 for 3 different true dogs each. Mitigation: fine-tune a metric-learning head (ArcFace or sub-center ArcFace) on DogFaceNet identities with strong augmentation. The frozen DINOv2 features are clearly good enough for retrieval; the missing ingredient is a margin loss that pulls same-identity tighter and pushes different-identity apart in the embedding space.

**(2) Pose / head-angle change within the same dog.** The worst single failure (query 93, dog 75, rank 6, true sim 0.43) is a frontal-pose gallery shot vs. a head-rotated query of the same dog. The cosine drops far enough that an unrelated white dog (`878`) wins. Mitigation: gallery enrolment with **2–3 shots per dog spanning poses**, and **test-time augmentation** (horizontal flip + small rotations) on the query embedded together and averaged. Both are zero-training fixes likely to recover several rank-1 points and improve open-set separability simultaneously, because per-dog enrolment shrinks the within-class scatter that the threshold has to clear.

## Generalisation to a low-data species (e.g. sheep)

The frozen-backbone story works for dogs only because DINOv2's pretraining set was dog-heavy. For sheep, three assumptions break:

1. **The backbone has weaker priors.** Features for sheep faces will be noisier. Mitigations: pretrain self-supervised on unlabeled sheep imagery (DINOv2 is designed for this; a few thousand farm photos help disproportionately).
2. **Identity-discriminative cues shift from face to body.** Sheep faces are far more uniform; ear tags, fleece markings, and tail/back patterns carry more identity signal. A face-detector preprocessing step would need to become a body-detector or a full-animal crop.
3. **Public ID-labelled data may not exist.** ArcFace fine-tuning becomes infeasible. Fall back to few-shot enrolment with strong augmentations and rely more on multi-view gallery aggregation and test-time augmentation to make up the gap. Evaluation also needs to change: collect a small farm-specific eval set, accept lower absolute numbers, and prioritise mAP / open-set FPR over raw Rank-1.
