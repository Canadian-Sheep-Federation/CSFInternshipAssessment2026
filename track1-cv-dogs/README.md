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

```bash
# 1. Download DogFaceNet and lay it out as gallery / query / unknown splits.
#    Caches the parquet under data/raw/ (gitignored).
python scripts/prepare_dataset.py

# 2. Compute embeddings for every image in the split.   (next commit)
python scripts/embed_dataset.py

# 3. Score retrieval + open-set metrics and produce figures.  (next commit)
python scripts/evaluate.py
```

A tiny pre-committed subset lives in `data/sample/` (3 known dogs + 2 unknown dogs, 11 images, ~160 KB). It lets you smoke-test the pipeline with `--data data/sample` without downloading anything.

## Dataset

Source: [`dimidagd/DogFaceNet_224resize`](https://huggingface.co/datasets/dimidagd/DogFaceNet_224resize) on Hugging Face — a 224×224 face-cropped mirror of DogFaceNet, 8,363 images across 1,390 individual dogs. The original DogFaceNet repo distributes via Google Drive; the HF mirror is a clean HTTP download.

`prepare_dataset.py` defaults to enrolling **50 known dogs** (1 reference + up to 3 queries each) plus **20 held-out "unknown" dogs** whose photos only appear as queries — used to evaluate open-set behaviour. Override with `--known`, `--unknown`, `--max-queries`, `--seed`.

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
│       ├── data.py       # dataset layout helpers
│       ├── metrics.py    # rank-k, mAP, ROC/PR
│       └── viz.py        # success/failure montages
├── scripts/              # CLI entry points
│   ├── prepare_dataset.py
│   ├── embed_dataset.py
│   └── evaluate.py
├── data/
│   ├── sample/           # tiny committed sample for smoke tests
│   ├── raw/              # downloaded parquet cache (gitignored)
│   └── processed/        # gallery / query / unknown splits (gitignored)
└── results/
    ├── metrics.json
    └── figures/
```

## What this is and isn't

- **Is:** a small, honest prototype with a real evaluation, a few visualisations, and a written discussion of where it breaks.
- **Isn't:** a production system, a fine-tuned identity model, or a benchmark-chasing exercise.
