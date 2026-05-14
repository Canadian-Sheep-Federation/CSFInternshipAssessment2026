# Dog Re-Identification — Report

## Approach

The task is re-identification — given a reference image of a specific dog, rank query images by how likely they are to show the same individual. This is not breed classification; the model needs to distinguish one specific dog from another using fine-grained visual features.

I chose **DINOv2** (`facebook/dinov2-base`) as the feature extractor. DINOv2 is a self-supervised vision transformer trained purely on visual data, so its representations are driven by visual similarity rather than language. Language-aligned models like CLIP optimise for image-text matching, which reflects high-level categories rather than subtle appearance differences between individuals. For ReID — where you need to pick up on coat pattern, facial structure, and body markings — DINOv2 is a better fit.

For each image I extract the `[CLS]` token from the final transformer layer and L2-normalise it into a 768-dimensional embedding. Because the vectors are normalised, dot product equals cosine similarity, so ranking is just a sort with no extra computation.

**Dataset:** I manually curated 7 well-known dogs — Loki, Alvannee, Maya Polar Bear, Jiffpom, Yuki, Tuna, and Manny the Frenchie — with 8 images each from their public social media. Using dogs with a dedicated online presence guarantees every image in a folder is the same individual, which is not true of datasets like Stanford Dogs where breed folders contain many different dogs with no identity labels. Images were chosen to cover varied poses, lighting, and settings.

**Results:**

| Metric | Value |
|---|---|
| Queries evaluated | 56 (7 identities × 8 images) |
| Rank-1 Accuracy | 98.2% (55/56) |
| mAP | 95.4% |
| Precision @ 0.7 threshold | 100% |
| Recall @ 0.7 threshold | 42.3% |

---

## Failure Modes

**1. Viewpoint variation**

One query image of Maya Polar Bear — shot from behind — failed completely, scoring only 0.13 against her own gallery images. Every gallery image of Maya is front-facing. The `[CLS]` token captures the image globally, and a rear-view embedding lands in a completely different region of feature space from a front-facing one.

*Mitigation:* Use a dog detector (e.g. YOLOv8) to crop tightly before embedding, and at query time extract embeddings from multiple crops (face, full body, side) taking the max similarity across all of them.

**2. Background interference**

The same image was dominated by the Eiffel Tower and open sky. DINOv2 embeds the full frame with no mechanism to isolate the dog. A visually distinctive background pulls the embedding towards the scene rather than the animal's appearance.

*Mitigation:* Bounding box detection before embedding removes background noise at the source. Masking non-dog patches when computing features would also help without requiring a separate detector.

---

## Generalisation to Other Species

Applying this to a species with far less data — sheep, for example — exposes several assumptions that break down. DINOv2 was pre-trained on web data heavily weighted toward common pets, so it may not have learned to care about features that distinguish individual sheep, like ear tag position or fleece texture.

The bigger challenge is data collection. I built my dataset using named dogs with a social media presence — that approach doesn't exist for livestock. A sheep ReID dataset would require controlled field collection with identity labels. With very few images per individual, leave-one-out evaluation becomes unreliable. What would need to change: species-specific fine-tuning with few-shot techniques, domain-appropriate augmentations, and a structured data collection protocol.

---

## Extension: Open-Set Recognition

In a real deployment, most queries will involve dogs not in the gallery. I handle this with a similarity threshold: if the highest gallery score falls below 0.7, the system returns "unknown" rather than forcing a false match.

I tested this by holding out Loki and Alvannee entirely and querying with all 16 of their images.

| Metric | Value |
|---|---|
| Unknown queries | 16 |
| Correct rejections | 16/16 (100%) |
| False matches | 0/16 (0%) |

Loki's closest gallery match was Maya Polar Bear (both white and fluffy), but the score only reached 0.293 — well below the threshold. The trade-off is precision vs. coverage: a higher threshold means fewer false matches but more legitimate queries rejected as unknown. In a livestock context, a false "unknown" is safer than a false identity match, so a conservative threshold makes sense.
