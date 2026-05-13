"""Leave-one-shot-out cross-validation for the ReID pipeline.

Why CV
------
The single-fold evaluation in ``scripts/evaluate.py`` reports one Rank-1
number based on one arbitrary photo per dog being chosen as the gallery
reference. That conflates two sources of variance:

  1. *Model variance* -- what the pipeline can actually do.
  2. *Reference-pick variance* -- how lucky we got with the one shot
     we happened to put in the gallery.

LOOCV cycles which shot plays the gallery role and averages, isolating
(1) from (2). The reported number then reflects the pipeline's typical
performance instead of a coin flip.

What this module is and isn't
-----------------------------
- We rotate the *gallery photo within each known dog*. Each fold still
  has 1 reference per dog (matches the single-fold protocol).
- We do **not** change which dogs are in the open-set "unknown" pool;
  varying that requires a different experiment.
- We assume every known dog has the same number of shots (call it N);
  then there are exactly N folds. ``pool_known_shots`` enforces this
  and raises early with a clear error if violated.
"""

from __future__ import annotations

from collections import OrderedDict
from collections.abc import Iterator
from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class PooledKnownSplit:
    """All known-dog embeddings stacked, indexed by row."""

    embeddings: np.ndarray  # (N, D), L2-normalised
    dog_ids: np.ndarray  # (N,), str
    paths: np.ndarray  # (N,), str (for figures + diagnostics)
    dog_to_indices: "OrderedDict[str, list[int]]"  # dog_id -> row indices, in shot order

    @property
    def n_folds(self) -> int:
        """Number of LOO folds == constant shots-per-dog."""
        return len(next(iter(self.dog_to_indices.values())))


def pool_known_shots(
    g_emb: np.ndarray,
    g_ids: list[str],
    g_paths: list[str],
    q_emb: np.ndarray,
    q_ids: list[str],
    q_paths: list[str],
) -> PooledKnownSplit:
    """Combine the existing gallery + query caches into one per-dog pool.

    Pooling order is stable: every gallery shot for a dog appears before
    its query shots, and within each split rows are kept in their
    original order. That makes fold assignments deterministic without
    needing a seed.
    """
    embeddings = np.concatenate([g_emb, q_emb], axis=0).astype(np.float32)
    dog_ids = np.array(list(g_ids) + list(q_ids))
    paths = np.array(list(g_paths) + list(q_paths))

    dog_to_indices: "OrderedDict[str, list[int]]" = OrderedDict()
    for idx, dog_id in enumerate(dog_ids):
        dog_to_indices.setdefault(str(dog_id), []).append(int(idx))

    shot_counts = {d: len(ix) for d, ix in dog_to_indices.items()}
    unique_counts = set(shot_counts.values())
    if len(unique_counts) != 1:
        raise ValueError(
            "Leave-one-shot-out requires every known dog to have the same number "
            f"of shots. Found counts: {sorted(set(shot_counts.values()))}. "
            "Re-run prepare_dataset.py with a fixed --max-queries, or relax this "
            "check if variable-N CV is needed."
        )

    return PooledKnownSplit(
        embeddings=embeddings,
        dog_ids=dog_ids,
        paths=paths,
        dog_to_indices=dog_to_indices,
    )


@dataclass(frozen=True)
class Fold:
    """One LOO fold: which embedding rows are gallery vs query."""

    fold_idx: int
    gallery_rows: np.ndarray  # (n_dogs,), one row per known dog
    gallery_dog_ids: list[str]  # length n_dogs (same order as gallery_rows)
    query_rows: np.ndarray  # the rest of the pooled rows
    query_dog_ids: list[str]


def leave_one_shot_out_folds(pool: PooledKnownSplit) -> Iterator[Fold]:
    """Yield one Fold per shot position.

    In fold k, every dog donates its k-th shot to the gallery; the
    remaining shots become queries. With 4 shots/dog this yields 4 folds.
    """
    n_folds = pool.n_folds
    for k in range(n_folds):
        gal_rows: list[int] = []
        gal_ids: list[str] = []
        qry_rows: list[int] = []
        qry_ids: list[str] = []
        for dog_id, indices in pool.dog_to_indices.items():
            for shot_pos, row in enumerate(indices):
                if shot_pos == k:
                    gal_rows.append(row)
                    gal_ids.append(dog_id)
                else:
                    qry_rows.append(row)
                    qry_ids.append(dog_id)
        yield Fold(
            fold_idx=k,
            gallery_rows=np.array(gal_rows, dtype=np.int64),
            gallery_dog_ids=gal_ids,
            query_rows=np.array(qry_rows, dtype=np.int64),
            query_dog_ids=qry_ids,
        )


def summarise(per_fold: list[dict[str, float]]) -> dict[str, dict[str, float]]:
    """Compute mean / std / min / max for each scalar key across folds."""
    if not per_fold:
        return {}
    keys = sorted({k for d in per_fold for k in d.keys()})
    out: dict[str, dict[str, float]] = {}
    for k in keys:
        values = [d[k] for d in per_fold if k in d]
        arr = np.asarray(values, dtype=np.float64)
        out[k] = {
            "mean": float(arr.mean()),
            "std": float(arr.std(ddof=0)),
            "min": float(arr.min()),
            "max": float(arr.max()),
            "values": [float(v) for v in values],
        }
    return out
