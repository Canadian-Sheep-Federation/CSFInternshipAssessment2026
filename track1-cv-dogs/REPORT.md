# Report — Dog Re-Identification Pipeline

## Approach

The core challenge of re-identification is not detecting or classifying a dog by breed, but distinguishing one specific individual from another including those of the same breed. This is a fine-grained visual similarity problem.

Rather than training a model from scratch, I used OpenAI's CLIP (Contrastive Language-Image Pretraining) vision encoder as a pretrained feature extractor. A model that has already been exposed to hundreds of millions of images has developed a wide-ranging representation of visual appearance through texture, shape, colour, and fine-grained facial structure. A model trained from scratch on a small dog dataset would have no such foundation and would be far more likely to overfit or fail on unseen individuals.

The pipeline works as follows:

1. Each image (reference and query) is passed through CLIP's vision encoder, producing a 512-dimensional embedding vector that represents its visual content
2. If multiple reference images are provided, their embeddings are averaged into a single reference vector
3. Every query embedding is compared to the reference vector using cosine similarity, producing a score between 0 and 1
4. Results are ranked from highest to lowest similarity, and a threshold (default 0.75) determines whether a query is classified as a match

This approach requires no training, no labelled dataset, and runs on a standard laptop CPU. The similarity metric is simple and interpretable — a score of 0.79 is meaningfully different from 0.61, which gives reviewers a clear signal.

---

## Failure Modes

**1. Image quality and distortion**

During evaluation, one of the reference images of the target dog (Doug the Pug) was horizontally stretched, and several query images were visibly blurry. This directly affects the quality of the embedding since CLIP encodes what it sees, so a distorted or low-resolution image produces a less accurate representation of the dog's actual appearance. In a real system this would cause both false negatives (missing a real match because the photo is poor quality) and potentially false positives (a blurry image of a different dog happening to score high).

**Mitigation:** Add a preprocessing step that checks image resolution and aspect ratio before embedding, rejecting or flagging images that fall below a quality threshold. Standardising images to a consistent crop and resolution before embedding would also reduce distortion artifacts.

**2. Same-breed confusion**

The current pipeline was tested against dogs of clearly different breeds, which makes the task relatively easy. In a harder scenario with two different pugs, the model may struggle to distinguish individuals because the high-level visual features (flat face, wrinkled skin, dark colouring) are shared across the breed. CLIP was not trained for fine-grained within-breed identity matching, so its embeddings may not capture the subtle differences that distinguish one pug from another.

**Mitigation:** Fine-tune the model on a dog ReID dataset with identity labels (such as DogFaceNet) using a contrastive or triplet loss. This would push embeddings of the same individual closer together and embeddings of different individuals further apart, even within the same breed.

---

## Generalisation to Sheep

Applying this pipeline to sheep re-identification would expose several assumptions that break down quickly.

First, data availability: dogs have large, well-labelled public datasets (Stanford Dogs, DogFaceNet, OpenImages). Sheep ReID datasets are extremely scarce, which means fine-tuning the model on sheep-specific identity pairs would be difficult without significant data collection effort.

Second, visual uniformity: sheep within a flock are far more visually similar to each other than dogs of the same breed. Wool colour, facial markings, and body shape vary much less across individuals, giving the model very little signal to work with. CLIP's embeddings, which were not trained on livestock, would likely cluster all sheep very close together in embedding space, making meaningful separation between individuals nearly impossible without domain-specific fine-tuning.

Third, the features that distinguish individual sheep such as ear tag markings, subtle facial patterns, or gait are not the kinds of features CLIP was trained to represent. A sheep ReID system would likely require a purpose-built feature extractor trained on sheep imagery, and possibly additional modalities such as structured light or thermal imaging to capture features not visible in standard photographs.

In short, the current pipeline could serve as a starting point since the cosine similarity framework and overall architecture would transfer but the feature extractor would need to be retrained from scratch or fine-tuned heavily on sheep-specific data to produce meaningful results.
