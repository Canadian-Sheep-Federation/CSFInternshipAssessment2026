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
#    Caches the parquet under data/raw/ (gitignored, ~76 MB once).
python scripts/prepare_dataset.py

# 2. Compute embeddings for every image and cache them to .npz.
python scripts/embed_dataset.py

# 3. Score retrieval + open-set metrics, write results/metrics.json,
#    and render four figures into results/figures/.
python scripts/evaluate.py

# 4. Leave-one-shot-out cross-validation (4 folds).  Reuses the cached
#    embeddings; takes a few seconds.
python scripts/cross_validate.py
```

End-to-end runtime on the default 260-image split: ~10 s on CPU (Apple M-series), under 3 s on MPS. CV runs in ~3 s on top of that (no re-embedding).

### Smoke test without downloading anything

A 164 KB sample lives in `data/sample/` (3 known dogs + 2 unknown dogs, 11 images):

```bash
python scripts/embed_dataset.py --data data/sample --out results/sample-embeddings
python scripts/evaluate.py --embeddings results/sample-embeddings --data data/sample
```

## Results

Default split: 50 known dogs and 20 held-out unknown dogs from DogFaceNet, 4 shots each, DINOv2 ViT-S/14 frozen at 224×224.

Headline numbers are **mean ± std over 4 leave-one-shot-out folds** — every shot of every known dog gets a turn as the gallery reference. This isolates true model performance from the reference-pick lottery a single-fold report bakes in.

| Metric | LOOCV mean ± std | min – max |
|---|---|---|
| Closed-set Rank-1 | **95.2% ± 2.2%** | 91.3% – 96.7% |
| Closed-set Rank-5 | **99.8% ± 0.3%** | 99.3% – 100.0% |
| Closed-set mAP | **0.972 ± 0.014** | 0.948 – 0.982 |
| Open-set ROC AUC | **0.915 ± 0.011** | 0.902 – 0.932 |
| Open-set PR AUC | **0.967 ± 0.005** | 0.960 – 0.974 |
| F1-optimal threshold | **0.618 ± 0.006** | 0.613 – 0.628 |
| F1 at that threshold | **0.898 ± 0.008** | 0.891 – 0.910 |

The F1-optimal threshold is remarkably stable across folds — strong evidence that ≈0.62 is a real operating point, not a coincidence of one reference pick.

Full per-fold values in [`results/cv_metrics.json`](./results/cv_metrics.json). [`results/metrics_fold0.json`](./results/metrics_fold0.json) is the single-fold view used by the figures below.

### Figures

| File | What it shows |
|---|---|
| [`results/figures/openset_roc_pr.png`](./results/figures/openset_roc_pr.png) | ROC + PR curves for the open-set decision. |
| [`results/figures/openset_similarity_hist.png`](./results/figures/openset_similarity_hist.png) | Best-gallery-similarity histogram, known vs unknown, with the F1-optimal threshold marked. |
| [`results/figures/retrieval_successes.png`](./results/figures/retrieval_successes.png) | Random correct retrievals: query + top-5 gallery hits, green=correct. |
| [`results/figures/retrieval_failures.png`](./results/figures/retrieval_failures.png) | The four *worst-rank* failures: query + top-5, red=wrong. |

## Sandboxed / restricted environments

If `~/.cache` is not writable (CI sandboxes, some corporate setups), point Hugging Face at a workspace-local cache:

```bash
export HF_HOME="$PWD/data/raw/hf_cache"
export HF_HUB_DISABLE_XET=1   # already defaulted in scripts/prepare_dataset.py
```

`HF_HUB_DISABLE_XET=1` is set in-script for `prepare_dataset.py` because the new Xet transport writes auxiliary state into `~/.cache` regardless of `HF_HOME`. For `embed_dataset.py`, model weights are fetched via `timm`, so both env vars need to be set if you're in a restricted environment.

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
│       ├── cv.py         # leave-one-shot-out CV utilities
│       └── viz.py        # success/failure montages
├── scripts/              # CLI entry points
│   ├── prepare_dataset.py
│   ├── embed_dataset.py
│   ├── evaluate.py       # single-fold eval + figures
│   └── cross_validate.py # leave-one-shot-out CV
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
