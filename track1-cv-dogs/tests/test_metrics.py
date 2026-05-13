"""Unit tests for :mod:`reid.metrics`."""

from __future__ import annotations

import numpy as np
import pytest

from reid.metrics import closed_set_metrics, confusion_at_threshold, open_set_metrics


def test_closed_set_perfect_retrieval():
    """If the diagonal of sims is the maximum per row, Rank-1 = 1.0."""
    sims = np.eye(4, dtype=np.float32) + 0.01 * np.random.default_rng(0).normal(size=(4, 4))
    np.fill_diagonal(sims, 1.0)
    gallery_ids = list("abcd")
    query_ids = list("abcd")
    m = closed_set_metrics(sims, gallery_ids, query_ids)
    assert m.rank1 == 1.0
    assert m.rank5 == 1.0
    assert m.map_ == pytest.approx(1.0)


def test_closed_set_known_ranks():
    """Hand-crafted matrix where we control the rank of the truth row per query."""
    # 3 queries, 4 gallery dogs. Truth: q0 -> 'a', q1 -> 'b', q2 -> 'c'.
    # Constructed so q0 puts 'a' at rank 1, q1 at rank 2, q2 at rank 4.
    sims = np.array(
        [
            [0.9, 0.5, 0.4, 0.3],  # q0: a wins -> rank 1
            [0.8, 0.7, 0.1, 0.0],  # q1: a wins, b is rank 2
            [0.6, 0.5, 0.1, 0.9],  # q2: d wins, then a, then b, then c -> c at rank 4
        ],
        dtype=np.float32,
    )
    m = closed_set_metrics(sims, ["a", "b", "c", "d"], ["a", "b", "c"])
    assert m.per_query_rank.tolist() == [1, 2, 4]
    assert m.rank1 == pytest.approx(1 / 3)
    assert m.rank5 == pytest.approx(1.0)
    # AP simplifies to reciprocal rank for single-relevant retrieval.
    expected_map = (1.0 + 0.5 + 0.25) / 3
    assert m.map_ == pytest.approx(expected_map)


def test_closed_set_truth_not_in_gallery_counts_as_miss():
    sims = np.array([[0.9, 0.1], [0.2, 0.8]], dtype=np.float32)
    # q1's true id is "z", not in the gallery.
    m = closed_set_metrics(sims, ["a", "b"], ["a", "z"])
    # q0 hits at rank 1; q1 is a guaranteed miss.
    assert m.rank1 == 0.5
    assert m.per_query_rank[1] > sims.shape[1]


def test_closed_set_shape_mismatch_raises():
    with pytest.raises(ValueError):
        closed_set_metrics(np.zeros((2, 3)), gallery_ids=["a", "b"], query_ids=["a", "b"])
    with pytest.raises(ValueError, match="No queries"):
        closed_set_metrics(np.zeros((0, 2)), gallery_ids=["a", "b"], query_ids=[])


def test_open_set_perfect_separation():
    """If known queries all score 1.0 and unknowns all score 0.0, AUCs = 1.0."""
    # 3 known queries, 2 unknown.
    sims = np.array(
        [
            [1.0, 0.0],  # known
            [1.0, 0.0],  # known
            [1.0, 0.0],  # known
            [0.0, 0.0],  # unknown
            [0.0, 0.0],  # unknown
        ],
        dtype=np.float32,
    )
    labels = ["a", "a", "a", "__unknown__", "__unknown__"]
    m = open_set_metrics(sims, labels)
    assert m.roc_auc == pytest.approx(1.0)
    assert m.pr_auc == pytest.approx(1.0)
    assert m.best_f1 == pytest.approx(1.0)


def test_open_set_chance_random():
    """Random scores should give ROC AUC near 0.5."""
    rng = np.random.default_rng(42)
    n = 400
    sims = rng.uniform(size=(n, 1))
    labels = ["a" if rng.random() < 0.5 else "__unknown__" for _ in range(n)]
    m = open_set_metrics(sims, labels)
    assert 0.4 < m.roc_auc < 0.6


def test_open_set_requires_both_classes():
    sims = np.array([[0.9]], dtype=np.float32)
    with pytest.raises(ValueError, match="both known and unknown"):
        open_set_metrics(sims, ["a"])  # only known
    with pytest.raises(ValueError, match="both known and unknown"):
        open_set_metrics(sims, ["__unknown__"])  # only unknown


def test_confusion_at_threshold_counts():
    sims = np.array(
        [
            [0.9],  # known, will be accepted at thr=0.5
            [0.4],  # known, rejected
            [0.6],  # unknown, accepted (FP)
            [0.1],  # unknown, rejected (TN)
        ],
        dtype=np.float32,
    )
    labels = ["a", "a", "__unknown__", "__unknown__"]
    cm = confusion_at_threshold(sims, labels, threshold=0.5)
    assert cm == {"tp": 1, "fn": 1, "fp": 1, "tn": 1}
