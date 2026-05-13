"""Unit tests for :mod:`reid.cv`."""

from __future__ import annotations

import numpy as np
import pytest

from reid.cv import leave_one_shot_out_folds, pool_known_shots, summarise


def _make_pool(shots_per_dog: int, n_dogs: int = 3, dim: int = 4):
    """Build a dummy pooled split with uniform shots/dog."""
    rng = np.random.default_rng(0)
    total = n_dogs * shots_per_dog
    half = (total + 1) // 2
    g_emb = rng.normal(size=(half, dim)).astype(np.float32)
    q_emb = rng.normal(size=(total - half, dim)).astype(np.float32)
    # Interleave dog labels so each dog appears in both gallery and query splits
    # but each dog ends up with exactly shots_per_dog total shots.
    dog_ids = [f"d{i}" for i in range(n_dogs) for _ in range(shots_per_dog)]
    g_ids = dog_ids[:half]
    q_ids = dog_ids[half:]
    g_paths = [f"g{i}" for i in range(half)]
    q_paths = [f"q{i}" for i in range(total - half)]
    return pool_known_shots(g_emb, g_ids, g_paths, q_emb, q_ids, q_paths)


def test_pool_known_shots_uniform():
    pool = _make_pool(shots_per_dog=4, n_dogs=3)
    assert pool.embeddings.shape == (12, 4)
    assert pool.n_folds == 4
    assert set(pool.dog_to_indices.keys()) == {"d0", "d1", "d2"}
    for indices in pool.dog_to_indices.values():
        assert len(indices) == 4


def test_pool_known_shots_rejects_non_uniform():
    """If one dog has more shots than others, pool should raise loudly."""
    rng = np.random.default_rng(0)
    g_emb = rng.normal(size=(3, 4)).astype(np.float32)
    q_emb = rng.normal(size=(2, 4)).astype(np.float32)
    g_ids = ["a", "b", "c"]
    q_ids = ["a", "a"]  # a now has 3 shots, b/c have 1
    with pytest.raises(ValueError, match="same number of shots"):
        pool_known_shots(g_emb, g_ids, ["g0", "g1", "g2"], q_emb, q_ids, ["q0", "q1"])


def test_folds_form_partition():
    """In each fold every row appears either as gallery or as query, never both."""
    pool = _make_pool(shots_per_dog=4, n_dogs=5)
    n_rows = pool.embeddings.shape[0]
    folds = list(leave_one_shot_out_folds(pool))
    assert len(folds) == 4
    for fold in folds:
        gset = set(fold.gallery_rows.tolist())
        qset = set(fold.query_rows.tolist())
        assert gset.isdisjoint(qset)
        assert gset | qset == set(range(n_rows))
        # One gallery shot per dog, rest queries.
        assert len(fold.gallery_dog_ids) == 5
        assert len(fold.query_dog_ids) == 5 * (4 - 1)


def test_every_row_acts_as_gallery_exactly_once_across_folds():
    """Across all folds combined, every row is in the gallery exactly once."""
    pool = _make_pool(shots_per_dog=4, n_dogs=3)
    seen = []
    for fold in leave_one_shot_out_folds(pool):
        seen.extend(fold.gallery_rows.tolist())
    assert sorted(seen) == list(range(pool.embeddings.shape[0]))


def test_summarise_basic_stats():
    per_fold = [
        {"a": 0.5, "b": 1.0},
        {"a": 0.7, "b": 0.0},
        {"a": 0.6, "b": 0.5},
    ]
    s = summarise(per_fold)
    assert s["a"]["mean"] == pytest.approx(0.6)
    assert s["a"]["min"] == 0.5
    assert s["a"]["max"] == 0.7
    assert s["b"]["mean"] == pytest.approx(0.5)
    assert s["a"]["values"] == [0.5, 0.7, 0.6]


def test_summarise_handles_empty():
    assert summarise([]) == {}
