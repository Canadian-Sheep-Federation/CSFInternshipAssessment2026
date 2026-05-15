# Computer Vision Track: Dog Re-Identification Report

## Approach and Design Decisions

For this prototype, I built a Re-Identification (ReID) pipeline utilizing a deep learning feature extractor paired with a cosine similarity metric. Rather than training a model from scratch—which would require significant computational resources and a massive dataset of annotated individuals—I leveraged a pre-trained **ResNet50** model provided by PyTorch. 

### Feature Extractor
The ResNet50 model was originally trained on ImageNet, which contains a rich variety of dog breeds. By stripping off the final fully-connected classification layer, the network outputs a dense, 2048-dimensional feature embedding. This embedding acts as a mathematical "fingerprint" representing the visual features of the image (textures, shapes, and patterns). 

### Similarity Metric and Embedding Strategy
Once the embeddings are extracted, I applied L2 normalization to them. I chose **Cosine Similarity** over Euclidean distance because cosine similarity is scale-invariant; it measures the angle between two feature vectors rather than their magnitude. This makes it highly effective at comparing high-dimensional embeddings. The pipeline compares the reference embedding against each query embedding, returning a sorted ranked list from highest similarity (closest to 1.0) to lowest.

For the dataset, since DogFaceNet is quite large for a quick prototype, I engineered the script to dynamically download 4 sample images of dogs to act as our positive and negative queries. 

## Failure Modes and Mitigations

Through evaluation, I identified two primary failure modes:

1. **Intra-breed Confusion (The "Golden Retriever Problem"):**
   Because ResNet50 was trained on ImageNet to classify *breeds* rather than *individuals*, it strongly clusters dogs of the same breed together. The system frequently returns false positives when comparing two different Golden Retrievers, as their macro-features (fur color, ear shape) are nearly identical.
   * **Mitigation:** To solve this, we must fine-tune the feature extractor on a dataset explicitly annotated for individual ReID (like DogFaceNet) using a metric learning loss function such as **Triplet Loss** or **ArcFace**. This forces the model to learn fine-grained micro-features (like spot patterns or snout shapes) rather than macro breed features.

2. **Pose and Lighting Variance:**
   If the reference image shows the dog's face head-on in bright light, but the query image shows the dog's side profile in shadow, the raw embeddings will differ significantly, leading to false negatives.
   * **Mitigation:** Implement strict data augmentation during training (random crops, color jitter, horizontal flips) to make the embeddings pose-invariant. Additionally, we could use an object detection/alignment step (like a YOLO face detector) to crop and align the dog's face *before* feeding it into the ResNet feature extractor.

## Generalisation to Sheep

Applying this pipeline to livestock, specifically sheep, introduces significant challenges:

1. **Lack of Pre-training Priors:** ResNet has seen thousands of dog images in ImageNet, but very few sheep. The base embeddings will be much weaker.
2. **Homogeneous Appearance:** Sheep within a flock are genetically and visually much more uniform than dogs. The "Intra-breed Confusion" failure mode will be exponentially worse.
3. **Environmental Noise:** Fleece condition changes drastically before and after shearing. An embedding of a fully fleeced sheep will look mathematically nothing like the same sheep post-shearing.

**What needs to change:** 
We cannot rely on zero-shot ImageNet embeddings. We would need to train a custom ReID model using **Self-Supervised Learning (SSL)** (like DINO or SimCLR) on a massive corpus of unlabeled sheep images to learn fundamental ovine features. For actual identification, we would likely need to fuse visual ReID with physical metadata (e.g., electronic ear tags, weight history, and paddock location) to create a high-confidence multimodal prediction.
