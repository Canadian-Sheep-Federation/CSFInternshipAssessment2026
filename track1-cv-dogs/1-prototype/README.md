# Deliverable 1 — Working Prototype

The actual ReID pipeline as a small importable Python package.

## What's here

```
1-prototype/
├── src/reid/                # library code
│   ├── data.py              # ImageRecord + split walker
│   ├── embed.py             # DINOv2 backbone wrapper -> L2-normalised vectors
│   ├── pipeline.py          # DogReID class: enroll(gallery), score(queries), predict()
│   ├── metrics.py           # rank-k, mAP, ROC/PR, confusion-at-threshold
│   ├── cv.py                # leave-one-shot-out fold generator + aggregation
│   └── viz.py               # matplotlib plots (headless via Agg)
└── scripts/
    └── prepare_dataset.py   # download DogFaceNet, build gallery/query/unknown splits
```

`src/reid/` is the library; it has no I/O or argparse and is meant to be used either directly from a notebook or via the scripts in [`2-evaluation/`](../2-evaluation/).

## The pipeline in 10 lines

```python
from PIL import Image
from reid.embed import Embedder
from reid.pipeline import DogReID

embedder = Embedder(model_name="vit_small_patch14_dinov2.lvd142m")
reid = DogReID(threshold=0.62)

# Enrol the gallery: N reference images, one ID label per image.
gallery_vecs = embedder.embed_images([Image.open(p) for p in gallery_paths])
reid.enroll(gallery_vecs, gallery_ids)

# Score one or many queries; predict() also handles the open-set "unknown" path.
query_vecs = embedder.embed_images([Image.open(p) for p in query_paths])
for preds in reid.predict(query_vecs, top_k=5, open_set=True):
    for p in preds:
        print(f"  {p.dog_id:>10}  sim={p.similarity:.3f}")
```

## Key design choices (one-liners, full discussion in [`../3-report/REPORT.md`](../3-report/REPORT.md))

- **DINOv2 ViT-S/14 over CLIP** — self-supervised, instance-level features beat caption-aligned ones for identity.
- **Frozen, no fine-tuning** — establish the zero-training ceiling before paying for ArcFace/triplet training.
- **224×224 input** — pretrained pos-embeddings interpolated from the native 518, ~5× faster on CPU/MPS with marginal accuracy hit.
- **L2-normalised embeddings + cosine similarity** — equivalent to Euclidean on the unit sphere, removes feature-magnitude as a confound.
- **Mean centroid per dog** — supports 1 or N reference shots; mean of unit vectors then renormalise weights every shot equally.
- **Score matrix as the primitive** — `pipeline.score()` returns a full `(Q, n_dogs)` cosine matrix; all metrics derive from it.

## Setting up the dataset

```bash
# Downloads the 76 MB parquet to data/raw/ (gitignored), then materialises
# gallery / query / unknown splits to data/processed/ (gitignored).
# Re-runs are safe; the parquet is cached.
python 1-prototype/scripts/prepare_dataset.py
```

Default: 50 known dogs (1 reference + up to 3 queries each) + 20 unknown dogs (3 queries each, no gallery entry) seeded with `--seed 42`. Override with `--known`, `--unknown`, `--max-queries`.

A 164 KB pre-committed sample lives under `data/sample/` for smoke tests — see [`../2-evaluation/README.md`](../2-evaluation/README.md#smoke-test).

## Library API surface

- **`Embedder(model_name, image_size, device)`** — pretrained backbone wrapper. `.embed_images(pil_list)` / `.embed_paths(paths)` return `(N, D)` L2-normalised numpy arrays.
- **`DogReID(threshold)`** — `enroll(embeddings, dog_ids)`, `score(queries) -> (Q, n_dogs)`, `predict(queries, top_k, open_set, threshold) -> list[list[Prediction]]`.
- **`reid.metrics`** — pure functions: `closed_set_metrics`, `open_set_metrics`, `confusion_at_threshold`.
- **`reid.cv`** — `pool_known_shots`, `leave_one_shot_out_folds`, `summarise`.
- **`reid.viz`** — `plot_roc_pr`, `plot_similarity_histogram`, `plot_retrieval_examples`.

No globals, no module-level state, no side-effecting imports. The scripts in `2-evaluation/scripts/` add `1-prototype/src/` to `sys.path` and import directly.
