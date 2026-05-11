# Dog Re-Identification Pipeline

A computer vision pipeline that re-identifies individual dogs across images using
[DINOv2](https://arxiv.org/abs/2304.07193) embeddings and cosine similarity.

Given a **reference image** of a dog, the pipeline ranks a set of query images
by how likely they contain the same individual.

## Requirements

- Python 3.12+
- CPU is sufficient; no GPU required

## Setup

```bash
cd track1-cv-dogs
python -m venv .venv
.venv\Scripts\activate      # Windows
# source .venv/bin/activate  # macOS / Linux

pip install -r requirements.txt
```

The first run downloads the `facebook/dinov2-base` model (~330 MB) from HuggingFace.
It is cached locally afterwards.

## Dataset

See [data/README.md](data/README.md) for the expected folder structure and
recommended data sources (Stanford Dogs Dataset).

## Usage

### 1. Rank queries against a reference

```bash
python pipeline.py --reference data/dogs/dog_001/ref.jpg --queries data/dogs/
```

```bash
python pipeline.py \
  --reference data/dogs/dog_001/ref.jpg \
  --queries data/dogs/dog_002/ data/dogs/dog_003/ \
  --threshold 0.75
```

Output:
```
Rank   Score    Match?   Path
----------------------------------------------------------------------
1      0.9312   YES      data/dogs/dog_001/img_002.jpg
2      0.8847   YES      data/dogs/dog_001/img_003.jpg
3      0.7101   no       data/dogs/dog_002/img_001.jpg
...
```

### 2. Evaluate on a full dataset

```bash
python evaluate.py --data_dir data/dogs --threshold 0.75 --output results/eval.json
```

Output:
```
=== Evaluation Results ===
  Dogs evaluated : 20
  Rank-1 Accuracy: 0.8500
  mAP            : 0.7923
  Precision @0.75: 0.8200
  Recall    @0.75: 0.7600
  F1        @0.75: 0.7888
```

### 3. Visualise results

```bash
# Ranking grid for a single reference
python visualize.py \
  --reference data/dogs/dog_001/ref.jpg \
  --queries data/dogs/ \
  --output results/ranking.png

# P-R curve + failure cases from evaluation
python visualize.py \
  --eval_json results/eval.json \
  --data_dir data/dogs \
  --output results/
```

## Project Structure

```
track1-cv-dogs/
├── pipeline.py       # Core Re-ID pipeline (feature extraction + ranking)
├── evaluate.py       # Batch evaluation: Rank-1, mAP, precision/recall
├── visualize.py      # Result visualisations and failure cases
├── requirements.txt  # Python dependencies
├── data/
│   └── README.md     # Dataset setup instructions
├── results/          # Generated outputs (gitignored)
└── REPORT.md         # Written report
```

## Approach Summary

1. **Feature Extractor**: DINOv2 (`facebook/dinov2-base`) — a Vision Transformer
   pre-trained with self-supervised learning. The `[CLS]` token embedding (768-dim)
   captures rich visual features without any fine-tuning.

2. **Similarity Metric**: Cosine similarity on L2-normalised embeddings.

3. **Matching Decision**: A configurable threshold (default `0.75`) determines
   whether a query is predicted as the same dog.

See [REPORT.md](REPORT.md) for a full discussion of design choices, failure modes,
and generalisation to other species.
