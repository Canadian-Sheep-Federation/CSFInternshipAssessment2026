"""Retrieval + open-set metrics.

Everything here is a pure function of (similarity matrix, ground-truth
labels). Nothing knows about images, backbones, or files.

Conventions
-----------
- ``sims`` has shape (Q, G): one row per query, one column per gallery
  dog. Higher = more similar.
- ``gallery_ids`` is a length-G list of gallery dog ids.
- ``query_ids`` is a length-Q list of ground-truth dog ids for each query.
  For open-set queries (dogs not in the gallery), the query id is set to
  ``DogReID.UNKNOWN_LABEL`` ("__unknown__"). It is treated as a
  guaranteed miss for closed-set metrics and as the positive class for
  the open-set ROC/PR.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
from sklearn.metrics import auc, precision_recall_curve, roc_curve

from .pipeline import DogReID


def _is_known_query(query_ids: list[str], unknown_label: str) -> np.ndarray:
    """1 = in-gallery dog, 0 = open-set unknown placeholder."""
    return np.array([0 if qid == unknown_label else 1 for qid in query_ids], dtype=np.int64)


@dataclass
class ClosedSetMetrics:
    """Rank-k accuracy + mAP for queries whose ground-truth dog IS in the gallery."""

    n_queries: int
    rank1: float
    rank5: float
    map_: float
    per_query_rank: np.ndarray = field(repr=False)  # rank of the correct gallery row (1-indexed)


@dataclass
class OpenSetMetrics:
    """ROC / PR for the binary 'is this query an in-gallery dog?' decision."""

    roc_auc: float
    pr_auc: float
    fpr: np.ndarray = field(repr=False)
    tpr: np.ndarray = field(repr=False)
    precision: np.ndarray = field(repr=False)
    recall: np.ndarray = field(repr=False)
    thresholds_roc: np.ndarray = field(repr=False)
    thresholds_pr: np.ndarray = field(repr=False)
    best_f1: float
    best_threshold: float


def closed_set_metrics(sims: np.ndarray, gallery_ids: list[str], query_ids: list[str]) -> ClosedSetMetrics:
    """Rank-1, Rank-5, mAP. Queries whose label is not in gallery_ids count as misses."""
    if sims.shape[0] == 0:
        raise ValueError("No queries supplied.")
    if sims.shape[1] != len(gallery_ids):
        raise ValueError(f"sims has {sims.shape[1]} gallery columns but {len(gallery_ids)} gallery ids.")

    gallery_idx = {gid: i for i, gid in enumerate(gallery_ids)}
    # Descending sort indices per query.
    order = np.argsort(-sims, axis=1)
    ranks = np.full(len(query_ids), fill_value=sims.shape[1] + 1, dtype=np.int64)

    for q, true_id in enumerate(query_ids):
        true_col = gallery_idx.get(true_id)
        if true_col is None:
            # Truth not in gallery -> impossible to be in any rank slot.
            continue
        # Position of true_col in this query's ranking, 1-indexed.
        pos = int(np.where(order[q] == true_col)[0][0]) + 1
        ranks[q] = pos

    rank1 = float(np.mean(ranks == 1))
    rank5 = float(np.mean(ranks <= 5))
    # With one gallery item per dog, AP simplifies to reciprocal rank of
    # the single relevant document. Set AP=0 for queries with no match
    # (which is what mAP definitions require).
    inv = np.where(ranks <= sims.shape[1], 1.0 / ranks, 0.0)
    map_ = float(np.mean(inv))

    return ClosedSetMetrics(
        n_queries=len(query_ids),
        rank1=rank1,
        rank5=rank5,
        map_=map_,
        per_query_rank=ranks,
    )


def open_set_metrics(sims: np.ndarray, query_ids: list[str], unknown_label: str = DogReID.UNKNOWN_LABEL) -> OpenSetMetrics:
    """Binary decision: 'this query's dog IS in the gallery'.

    Score = best gallery similarity per query. Label = 1 if query is a
    known dog (i.e. its id is not the unknown placeholder), else 0.
    """
    if sims.shape[0] != len(query_ids):
        raise ValueError("sims rows must match number of query ids.")
    scores = sims.max(axis=1)
    y_true = _is_known_query(query_ids, unknown_label)

    if y_true.sum() == 0 or y_true.sum() == len(y_true):
        raise ValueError(
            "Open-set evaluation needs both known and unknown queries; "
            f"got {int(y_true.sum())} known and {len(y_true) - int(y_true.sum())} unknown."
        )

    fpr, tpr, thr_roc = roc_curve(y_true, scores)
    precision, recall, thr_pr = precision_recall_curve(y_true, scores)
    roc_auc = float(auc(fpr, tpr))
    pr_auc = float(auc(recall, precision))

    # F1-optimal operating point on the PR curve.
    # precision_recall_curve returns one extra precision/recall pair than
    # thresholds; we align by trimming.
    p, r, t = precision[:-1], recall[:-1], thr_pr
    with np.errstate(divide="ignore", invalid="ignore"):
        f1 = np.where((p + r) > 0, 2 * p * r / (p + r), 0.0)
    best_idx = int(np.argmax(f1))

    return OpenSetMetrics(
        roc_auc=roc_auc,
        pr_auc=pr_auc,
        fpr=fpr,
        tpr=tpr,
        precision=precision,
        recall=recall,
        thresholds_roc=thr_roc,
        thresholds_pr=thr_pr,
        best_f1=float(f1[best_idx]),
        best_threshold=float(t[best_idx]),
    )


def confusion_at_threshold(sims: np.ndarray, query_ids: list[str], threshold: float, unknown_label: str = DogReID.UNKNOWN_LABEL) -> dict[str, int]:
    """Counts of the four outcomes when we threshold + take top-1."""
    scores = sims.max(axis=1)
    y_known = _is_known_query(query_ids, unknown_label)
    accepted = scores >= threshold

    tp = int(((accepted == 1) & (y_known == 1)).sum())  # known + accepted
    fp = int(((accepted == 1) & (y_known == 0)).sum())  # unknown + accepted ("impostor admitted")
    tn = int(((accepted == 0) & (y_known == 0)).sum())  # unknown + rejected (correct)
    fn = int(((accepted == 0) & (y_known == 1)).sum())  # known + rejected (lost)

    return {"tp": tp, "fp": fp, "tn": tn, "fn": fn}
