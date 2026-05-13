# Track 1 — Dog Re-Identification

A prototype pipeline that decides whether query images contain the **same individual dog** as a reference image (or small gallery of references). This is a re-identification (ReID) problem, not breed classification or detection.

Full task description: `[BRIEF.md](./BRIEF.md)`.

## Deliverables

The folder layout mirrors the three deliverables required by the brief:


| #   | Folder                             | Deliverable           | What lives there                                                                                                         |
| --- | ---------------------------------- | --------------------- | ------------------------------------------------------------------------------------------------------------------------ |
| 1   | `[1-prototype/](./1-prototype/)`   | **Working Prototype** | `src/reid/` library, `[inference.py](./1-prototype/scripts/inference.py)` (ad-hoc images), and `prepare_dataset.py` (DogFaceNet layout). |
| 2   | `[2-evaluation/](./2-evaluation/)` | **Evaluation**        | `embed_dataset.py`, `evaluate.py`, `cross_validate.py`, an EDA notebook, plus `results/` (metrics + figures + ablation). |
| 3   | `[3-report/](./3-report/)`         | **Written Report**    | `[3-report/REPORT.md](./3-report/REPORT.md)` — approach, failure modes, generalisation.                                  |


Shared across deliverables: `data/` (sample + downloaded cache), `requirements.txt`.

## Setup

Requires Python 3.11+ (tested on 3.13, Apple Silicon).

```bash
cd track1-cv-dogs
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

PyTorch will automatically use Apple's `mps` GPU backend on M-series Macs and CUDA on a Linux box with an NVIDIA GPU. CPU works too, just slower.

### Prototype inference vs evaluation

- **`1-prototype/scripts/inference.py`** — runs the **same prototype stack** (`Embedder` + `DogReID`) on image paths you pass on the command line: one or more **reference** shots of a dog, then **queries**. It prints a **ranked list** (cosine similarity to the reference centroid). Use this for demos or one-off “is this the same dog?” checks. First run downloads DINOv2 weights via `timm` (~80 MB).

- **`2-evaluation/scripts/evaluate.py`** (and `embed_dataset.py`, `cross_validate.py`) — **measure performance** on a prepared dataset split: closed-set Rank-k / mAP, open-set ROC/PR, figures under `2-evaluation/results/`. These do not replace inference; they quantify how well the prototype behaves on DogFaceNet (or your own split if you wire the same layout).

## Quickstart (full pipeline, ~15 s end-to-end on Apple M-series)

```bash
# 0. (Optional) Score your own JPEGs with the prototype — no dataset prep.
#    python 1-prototype/scripts/inference.py -r ref1.jpg ref2.jpg -q a.jpg b.jpg c.jpg

# 1. Pull DogFaceNet (76 MB, cached after first run) and lay out the splits.
python 1-prototype/scripts/prepare_dataset.py

# 2. Embed everything and cache to 2-evaluation/results/embeddings/.
python 2-evaluation/scripts/embed_dataset.py

# 3. Score retrieval + open-set metrics, write metrics.json, render 4 figures.
python 2-evaluation/scripts/evaluate.py

# 4. Leave-one-shot-out cross-validation (4 folds). Reuses the cache.
python 2-evaluation/scripts/cross_validate.py
```

A small pre-committed sample under `data/sample/` lets you smoke-test without downloading the full dataset — pass `--data data/sample` (and matching `--embeddings`) to `embed_dataset.py` / `evaluate.py` if your layout mirrors the processed split.

## Results at a glance

Default split: 50 known dogs and 20 held-out unknown dogs from DogFaceNet, 4 shots each, DINOv2 ViT-S/14 frozen at 224×224.

Headline numbers are **mean ± std over 4 leave-one-shot-out folds** — every shot of every known dog gets a turn as the gallery reference, so the result reflects model performance rather than reference-pick luck.


| Metric               | LOOCV mean ± std  | min – max      |
| -------------------- | ----------------- | -------------- |
| Closed-set Rank-1    | **95.2% ± 2.2%**  | 91.3% – 96.7%  |
| Closed-set Rank-5    | **99.8% ± 0.3%**  | 99.3% – 100.0% |
| Closed-set mAP       | **0.972 ± 0.014** | 0.948 – 0.982  |
| Open-set ROC AUC     | **0.915 ± 0.011** | 0.902 – 0.932  |
| Open-set PR AUC      | **0.967 ± 0.005** | 0.960 – 0.974  |
| F1-optimal threshold | **0.618 ± 0.006** | 0.613 – 0.628  |
| F1 at that threshold | **0.898 ± 0.008** | 0.891 – 0.910  |


Per-fold values in `[2-evaluation/results/cv_metrics.json](./2-evaluation/results/cv_metrics.json)`; discussion + failure analysis + sheep generalisation in `[3-report/REPORT.md](./3-report/REPORT.md)`.

## Full project layout

```
track1-cv-dogs/
├── BRIEF.md                 # task description (given)
├── README.md                # this file (deliverable index)
├── requirements.txt
├── data/
│   ├── sample/              # committed smoke-test sample (~160 KB)
│   ├── raw/                 # downloaded parquet cache  (gitignored)
│   └── processed/           # gallery / query / unknown (gitignored)
│
├── 1-prototype/             # Deliverable 1: Working Prototype
│   ├── src/reid/
│   │   ├── data.py          # dataset layout helpers
│   │   ├── embed.py         # DINOv2 backbone wrapper
│   │   ├── pipeline.py      # ReID class: enroll + score + predict
│   │   ├── metrics.py       # rank-k, mAP, ROC/PR (pure functions)
│   │   ├── cv.py            # leave-one-shot-out utilities
│   │   └── viz.py           # matplotlib helpers
│   └── scripts/
│       ├── inference.py       # ad-hoc reference + query paths (prototype)
│       └── prepare_dataset.py
│
├── 2-evaluation/            # Deliverable 2: Evaluation
│   ├── scripts/
│   │   ├── embed_dataset.py
│   │   ├── evaluate.py
│   │   └── cross_validate.py
│   ├── notebooks/
│   │   └── eda.ipynb        # dataset exploration
│   └── results/
│       ├── metrics.json       # single-fold (fold 0)
│       ├── cv_metrics.json    # LOOCV summary + per-fold
│       ├── ablation.json      # DINOv2 variant ablation (same folds)
│       └── figures/*.png      # 4 PNGs
│
└── 3-report/                # Deliverable 3: Written Report
    └── REPORT.md
```

