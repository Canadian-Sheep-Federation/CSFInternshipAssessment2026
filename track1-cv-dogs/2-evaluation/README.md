# Deliverable 2 — Evaluation

How to reproduce every number and figure in the report.

## What's here

```
2-evaluation/
├── scripts/
│   ├── embed_dataset.py     # build the (N, 384) embedding cache once
│   ├── evaluate.py          # single-fold metrics + 4 figures
│   └── cross_validate.py    # leave-one-shot-out CV across 4 folds
├── notebooks/
│   └── eda.ipynb            # dataset characterisation: class balance, splits, sample montage
└── results/
    ├── metrics.json         # single-fold (fold 0) metrics
    ├── cv_metrics.json      # LOOCV summary + per-fold values
    ├── ablation.json        # 4-model ablation reference data
    ├── embeddings/*.npz     # cached embeddings (gitignored)
    └── figures/
        ├── openset_roc_pr.png
        ├── openset_similarity_hist.png
        ├── retrieval_successes.png
        └── retrieval_failures.png
```

Every result here can be regenerated from a clean checkout in three commands (see below).

## EDA notebook

[`notebooks/eda.ipynb`](./notebooks/eda.ipynb) characterises the dataset before the pipeline ever runs: shots-per-dog distribution across the full 1,393 dogs, the 50 / 20 / 60 split layout, a within-dog variation montage, a gallery × gallery similarity heatmap, and the known-vs-unknown best-similarity histogram. **Outputs are committed inline (~1.2 MB), so it renders directly on GitHub.**

To re-execute locally:

```bash
pip install notebook        # not in requirements.txt -- optional viewer dep
jupyter notebook 2-evaluation/notebooks/eda.ipynb
```

## Reproducing all numbers

Assumes you've already run `1-prototype/scripts/prepare_dataset.py` (76 MB DogFaceNet download). From the repo root:

```bash
# Build the embedding cache (~6 s CPU, ~2 s MPS for 260 images).
python 2-evaluation/scripts/embed_dataset.py

# Single-fold evaluation: writes results/metrics.json + 4 figures.
python 2-evaluation/scripts/evaluate.py

# Leave-one-shot-out cross-validation: writes results/cv_metrics.json.
python 2-evaluation/scripts/cross_validate.py
```

Each script accepts `--help` for the full flag list.

## Headline numbers

LOOCV is the right number to quote — single-fold reports conflate model performance with reference-pick luck. Full table in the [root README](../README.md#results-at-a-glance); short version:

- Rank-1 = **95.2% ± 2.2%** (mean ± std over 4 LOO folds)
- ROC AUC (open-set) = **0.915 ± 0.011**
- F1-optimal threshold = **0.618 ± 0.006** — stable across folds, defensible as the production default.

## Smoke test

The 164 KB committed sample lets you run the entire eval path without downloading anything:

```bash
python 2-evaluation/scripts/embed_dataset.py \
  --data data/sample \
  --out 2-evaluation/results/sample-embeddings

python 2-evaluation/scripts/evaluate.py \
  --embeddings 2-evaluation/results/sample-embeddings \
  --data data/sample \
  --results 2-evaluation/results/sample
```

Numbers will be meaningless (3 dogs is too few) but every code path exercises.

## Figures

| File | What it shows |
|---|---|
| [`results/figures/openset_roc_pr.png`](./results/figures/openset_roc_pr.png) | ROC + PR curves for the open-set "is this dog known?" decision. |
| [`results/figures/openset_similarity_hist.png`](./results/figures/openset_similarity_hist.png) | Best-gallery-similarity distribution, known vs unknown, with the F1-optimal threshold marked. The visual case for *why* open-set is hard. |
| [`results/figures/retrieval_successes.png`](./results/figures/retrieval_successes.png) | 4 random correct retrievals — query + top-5 gallery hits, green border = correct. |
| [`results/figures/retrieval_failures.png`](./results/figures/retrieval_failures.png) | The 4 *worst-rank* failures — query + top-5, red border = wrong. The visual case for the failure modes in the report. |

## Metric definitions (one-liners)

- **Rank-1 / Rank-5**: fraction of queries whose true match is at rank 1 / within top-5 of the cosine-similarity ranking.
- **mAP**: with 1 gallery item per dog this collapses to mean reciprocal rank of the true match across queries.
- **ROC AUC (open-set)**: AUC of the curve relating "fraction of impostors admitted" to "fraction of known queries accepted" as the similarity threshold sweeps.
- **PR AUC**: more informative than ROC when unknown queries are rare relative to known queries.
- **F1-optimal threshold**: the threshold maximising the harmonic mean of open-set precision and recall — a balanced operating point with no need to pick a relative cost of FP vs FN.

## Ablation data (`results/ablation.json`)

`ablation.json` contains LOOCV summaries for four model configurations (DINOv2 ViT-S @ 224, ViT-S @ 518, ViT-B @ 224, CLIP ViT-B @ 224) generated during development. The ablation script itself was removed during cleanup; rerunning is straightforward via `embed_dataset.py --model <name> --image-size <px>` followed by `cross_validate.py`. The data is retained as a comparison reference.
