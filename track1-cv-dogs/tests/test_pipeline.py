"""Unit tests for :mod:`reid.pipeline`."""

from __future__ import annotations

import numpy as np
import pytest

from reid.pipeline import DogReID, _l2_normalize


def _normed(v: np.ndarray) -> np.ndarray:
    return v / np.linalg.norm(v)


def test_l2_normalize_unit_norm():
    rng = np.random.default_rng(0)
    x = rng.normal(size=(5, 7))
    out = _l2_normalize(x, axis=1)
    np.testing.assert_allclose(np.linalg.norm(out, axis=1), np.ones(5), atol=1e-6)


def test_l2_normalize_zero_vector_safe():
    """The eps guard should prevent NaN on zero vectors."""
    x = np.zeros((1, 4))
    out = _l2_normalize(x, axis=1)
    assert np.isfinite(out).all()


def test_enroll_single_shot_per_dog_preserves_input():
    """With one ref per dog and pre-normed inputs, centroids == inputs."""
    embeddings = np.eye(3, dtype=np.float32)  # 3 unit vectors
    reid = DogReID()
    reid.enroll(embeddings, ["a", "b", "c"])
    np.testing.assert_allclose(reid._gallery_emb, embeddings, atol=1e-6)
    assert reid.gallery_ids == ["a", "b", "c"]


def test_enroll_multi_shot_mean_then_renormalise():
    """Two unit vectors at 60 degrees should mean to a unit vector at 30 degrees."""
    cos60 = 0.5
    sin60 = np.sqrt(3) / 2
    a = np.array([1.0, 0.0], dtype=np.float32)
    b = np.array([cos60, sin60], dtype=np.float32)
    reid = DogReID()
    reid.enroll(np.stack([a, b]), ["dog", "dog"])

    expected = _normed((a + b) / 2)
    np.testing.assert_allclose(reid._gallery_emb[0], expected, atol=1e-6)
    np.testing.assert_allclose(np.linalg.norm(reid._gallery_emb[0]), 1.0, atol=1e-6)


def test_enroll_preserves_first_seen_dog_order():
    """Gallery dog ordering is stable on first-seen, which downstream score columns rely on."""
    e = np.eye(3, dtype=np.float32)
    reid = DogReID()
    reid.enroll(e[[1, 2, 0, 1, 2]], ["b", "c", "a", "b", "c"])
    assert reid.gallery_ids == ["b", "c", "a"]


def test_enroll_validates_inputs():
    reid = DogReID()
    with pytest.raises(ValueError, match="length mismatch"):
        reid.enroll(np.eye(2), ["only_one"])
    with pytest.raises(ValueError, match="empty"):
        reid.enroll(np.zeros((0, 4)), [])


def test_score_is_cosine_similarity():
    """For pre-normed inputs, score() == q @ g.T."""
    g = _l2_normalize(np.random.default_rng(1).normal(size=(4, 8)), axis=1).astype(np.float32)
    reid = DogReID()
    reid.enroll(g, list("abcd"))

    q = _l2_normalize(np.random.default_rng(2).normal(size=(3, 8)), axis=1).astype(np.float32)
    np.testing.assert_allclose(reid.score(q), q @ g.T, atol=1e-6)


def test_predict_returns_topk_descending():
    """Top-k ordering must be descending by similarity."""
    g = np.eye(5, dtype=np.float32)
    reid = DogReID()
    reid.enroll(g, list("vwxyz"))
    # Query close to 'x' (index 2)
    q = (g[2] * 0.9 + g[0] * 0.4).reshape(1, -1)
    out = reid.predict(q, top_k=3, open_set=False)
    sims = [p.similarity for p in out[0]]
    assert sims == sorted(sims, reverse=True)
    assert out[0][0].dog_id == "x"


def test_open_set_rejects_below_threshold_only_at_rank1():
    """open_set=True should flip the top-1 slot to UNKNOWN_LABEL when the
    best gallery similarity is below threshold; lower-ranked slots stay as gallery dogs."""
    g = np.eye(3, dtype=np.float32)
    reid = DogReID(threshold=0.95)
    reid.enroll(g, list("abc"))

    # Pick a query whose max sim is 0.5 -- below threshold 0.95.
    q = (g[0] + g[1]) / np.linalg.norm(g[0] + g[1])  # 45 degrees off both
    out = reid.predict(q.reshape(1, -1), top_k=3, open_set=True)
    assert out[0][0].dog_id == DogReID.UNKNOWN_LABEL
    assert out[0][1].dog_id in {"a", "b", "c"}
    assert out[0][2].dog_id in {"a", "b", "c"}


def test_open_set_accepts_above_threshold():
    g = np.eye(3, dtype=np.float32)
    reid = DogReID(threshold=0.5)
    reid.enroll(g, list("abc"))
    q = g[0].reshape(1, -1)  # exact match
    out = reid.predict(q, top_k=1, open_set=True)
    assert out[0][0].dog_id == "a"


def test_predict_threshold_override():
    g = np.eye(2, dtype=np.float32)
    reid = DogReID(threshold=0.99)  # default would reject
    reid.enroll(g, ["a", "b"])
    q = g[0].reshape(1, -1)
    accepted = reid.predict(q, open_set=True, threshold=0.5)
    assert accepted[0][0].dog_id == "a"


def test_not_enrolled_errors():
    reid = DogReID()
    with pytest.raises(RuntimeError, match="not enrolled"):
        reid.score(np.zeros((1, 4)))
    with pytest.raises(RuntimeError, match="not enrolled"):
        reid.predict(np.zeros((1, 4)))
