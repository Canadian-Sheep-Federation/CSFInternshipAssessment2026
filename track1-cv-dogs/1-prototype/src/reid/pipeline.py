"""ReID pipeline: enroll a gallery, score queries, optionally reject unknowns.

The pipeline is intentionally tiny. Its only state is a per-dog centroid
matrix in the gallery; everything else lives in the score matrix returned
by :meth:`score`, which downstream metrics consume.
"""

from __future__ import annotations

from collections import OrderedDict
from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class Prediction:
    """One ranked retrieval result for a single query."""

    dog_id: str  # gallery dog_id, or "__unknown__" if rejected by threshold
    similarity: float


def _l2_normalize(x: np.ndarray, axis: int = -1, eps: float = 1e-12) -> np.ndarray:
    norms = np.linalg.norm(x, axis=axis, keepdims=True)
    return x / np.maximum(norms, eps)


class DogReID:
    """Mean-centroid gallery with cosine-similarity scoring.

    Inputs are assumed already L2-normalised (the Embedder does this), but
    we re-normalise after centroid aggregation in case a dog has multiple
    gallery shots.
    """

    UNKNOWN_LABEL = "__unknown__"

    def __init__(self, threshold: float = 0.55):
        self.threshold = threshold
        self._gallery_emb: np.ndarray | None = None  # (n_dogs, D)
        self._gallery_ids: list[str] | None = None  # length n_dogs

    @property
    def is_enrolled(self) -> bool:
        return self._gallery_emb is not None

    @property
    def n_gallery(self) -> int:
        return 0 if self._gallery_ids is None else len(self._gallery_ids)

    @property
    def gallery_ids(self) -> list[str]:
        if self._gallery_ids is None:
            raise RuntimeError("Pipeline not enrolled yet; call enroll() first.")
        return list(self._gallery_ids)

    def enroll(self, embeddings: np.ndarray, dog_ids: list[str]) -> None:
        """Build a centroid per dog from one or more gallery embeddings.

        Centroids are mean of L2-normalised inputs, then renormalised --
        this weights every shot equally on the unit sphere instead of
        letting large-norm shots dominate the mean.
        """
        if len(embeddings) != len(dog_ids):
            raise ValueError(
                f"embeddings ({len(embeddings)}) and dog_ids ({len(dog_ids)}) length mismatch"
            )
        if len(embeddings) == 0:
            raise ValueError("Cannot enroll an empty gallery.")

        # Group embeddings by dog_id, preserve first-seen order for stable indexing.
        grouped: "OrderedDict[str, list[np.ndarray]]" = OrderedDict()
        for emb, dog_id in zip(embeddings, dog_ids):
            grouped.setdefault(dog_id, []).append(emb)

        ids = list(grouped.keys())
        centroids = np.stack([np.mean(np.stack(grouped[d]), axis=0) for d in ids])
        centroids = _l2_normalize(centroids, axis=1)

        self._gallery_emb = centroids.astype(np.float32)
        self._gallery_ids = ids

    def score(self, query_embeddings: np.ndarray) -> np.ndarray:
        """Cosine similarity (Q, n_dogs). Higher is more similar."""
        if self._gallery_emb is None:
            raise RuntimeError("Pipeline not enrolled yet; call enroll() first.")
        # Inputs assumed L2-normed; defensive re-norm is cheap.
        q = _l2_normalize(query_embeddings, axis=1).astype(np.float32)
        return q @ self._gallery_emb.T

    def predict(
        self,
        query_embeddings: np.ndarray,
        top_k: int = 5,
        open_set: bool = False,
        threshold: float | None = None,
    ) -> list[list[Prediction]]:
        """Top-k ranked dogs per query.

        With ``open_set=True``, if the best similarity for a query is below
        ``threshold`` (defaults to ``self.threshold``), the top-1 slot is
        replaced with an UNKNOWN_LABEL entry whose similarity is the
        actual best gallery sim. Lower-ranked slots are unchanged.
        """
        if self._gallery_ids is None:
            raise RuntimeError("Pipeline not enrolled yet; call enroll() first.")

        thr = self.threshold if threshold is None else threshold
        sims = self.score(query_embeddings)  # (Q, n_dogs)
        # argsort descending; partial sort would be faster but n_dogs is tiny here.
        order = np.argsort(-sims, axis=1)[:, :top_k]

        results: list[list[Prediction]] = []
        for q_idx in range(sims.shape[0]):
            row: list[Prediction] = []
            for rank_idx, g_idx in enumerate(order[q_idx]):
                sim = float(sims[q_idx, g_idx])
                dog_id = self._gallery_ids[int(g_idx)]
                if rank_idx == 0 and open_set and sim < thr:
                    row.append(Prediction(self.UNKNOWN_LABEL, sim))
                else:
                    row.append(Prediction(dog_id, sim))
            results.append(row)
        return results
