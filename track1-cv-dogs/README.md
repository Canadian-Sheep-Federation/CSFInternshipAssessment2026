# Track 1 — Dog Re-Identification

A prototype pipeline that decides whether query images contain the **same individual dog** as a reference image (or small gallery of references). This is a re-identification (ReID) problem, not breed classification.

> Full task description: [`BRIEF.md`](./BRIEF.md). Written analysis: [`REPORT.md`](./REPORT.md) *(added once the pipeline is in place)*.

## Approach in one paragraph

We embed every image (reference + queries) into a high-dimensional vector using a frozen self-supervised vision backbone (DINOv2 ViT-S/14), L2-normalize the embeddings, and rank queries by cosine similarity to the reference gallery. No fine-tuning — the baseline tests how far a strong general-purpose visual representation gets us before we add complexity. Open-set behaviour ("is this dog even in the gallery?") is handled by thresholding the top similarity.

## Setup

Requires Python 3.11+ (tested on 3.13, Apple Silicon).

```bash
cd track1-cv-dogs
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

PyTorch will automatically use Apple's `mps` GPU backend on M-series Macs and CUDA on a Linux box with an NVIDIA GPU. CPU works too, just slower.

## Usage

*(Filled in as the scripts land.)*

```bash
# 1. Prepare a small evaluation dataset
python scripts/prepare_dataset.py

# 2. Compute embeddings for the gallery + queries
python scripts/embed_dataset.py

# 3. Run evaluation and produce metrics + plots
python scripts/evaluate.py
```

## Project layout

```
track1-cv-dogs/
├── BRIEF.md              # task description (given)
├── REPORT.md             # written analysis (~500 words)
├── README.md             # this file
├── requirements.txt
├── configs/
│   └── default.yaml      # model, image size, threshold, paths
├── src/
│   └── reid/             # importable library code
│       ├── __init__.py
│       ├── embed.py      # backbone wrapper
│       ├── pipeline.py   # ReID class: enroll + query
│       ├── data.py       # dataset loading helpers
│       ├── metrics.py    # rank-k, mAP, ROC/PR
│       └── viz.py        # success/failure montages
├── scripts/              # CLI entry points
│   ├── prepare_dataset.py
│   ├── embed_dataset.py
│   └── evaluate.py
├── data/
│   └── sample/           # tiny committed sample for sanity checks
└── results/
    ├── metrics.json
    └── figures/
```

## What this is and isn't

- **Is:** a small, honest prototype with a real evaluation, a few visualisations, and a written discussion of where it breaks.
- **Isn't:** a production system, a fine-tuned identity model, or a benchmark-chasing exercise.
