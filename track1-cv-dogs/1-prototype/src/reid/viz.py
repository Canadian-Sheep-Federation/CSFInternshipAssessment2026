"""Plotting helpers: ROC + PR curves, retrieval montages, similarity histograms.

Everything writes to disk via matplotlib; nothing here pops a GUI window.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # headless: no GUI required
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image


def plot_roc_pr(
    fpr: np.ndarray,
    tpr: np.ndarray,
    precision: np.ndarray,
    recall: np.ndarray,
    roc_auc: float,
    pr_auc: float,
    out_path: Path,
) -> None:
    """Side-by-side ROC and PR curves for open-set evaluation."""
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5))

    axes[0].plot(fpr, tpr, lw=2, label=f"DINOv2 (AUC = {roc_auc:.3f})")
    axes[0].plot([0, 1], [0, 1], ls="--", c="gray", lw=1, label="chance")
    axes[0].set_xlabel("False positive rate")
    axes[0].set_ylabel("True positive rate")
    axes[0].set_title("Open-set ROC")
    axes[0].grid(alpha=0.3)
    axes[0].legend(loc="lower right")

    axes[1].plot(recall, precision, lw=2, label=f"DINOv2 (AUC = {pr_auc:.3f})")
    axes[1].set_xlabel("Recall (known queries accepted)")
    axes[1].set_ylabel("Precision (accepted that are truly known)")
    axes[1].set_title("Open-set PR")
    axes[1].grid(alpha=0.3)
    axes[1].legend(loc="lower left")

    fig.tight_layout()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=150)
    plt.close(fig)


def plot_similarity_histogram(
    known_best_sim: np.ndarray,
    unknown_best_sim: np.ndarray,
    best_threshold: float,
    out_path: Path,
) -> None:
    """Histogram of best-gallery similarity, split by known vs unknown."""
    fig, ax = plt.subplots(figsize=(7, 4))
    bins = np.linspace(0, 1, 40)
    ax.hist(known_best_sim, bins=bins, alpha=0.6, label=f"known queries (n={len(known_best_sim)})", color="#2a9d8f")
    ax.hist(unknown_best_sim, bins=bins, alpha=0.6, label=f"unknown queries (n={len(unknown_best_sim)})", color="#e76f51")
    ax.axvline(best_threshold, ls="--", c="black", lw=1.2, label=f"F1-opt threshold = {best_threshold:.3f}")
    ax.set_xlabel("Best similarity to gallery (top-1 cosine)")
    ax.set_ylabel("Count")
    ax.set_title("Open-set separability: known vs unknown")
    ax.legend()
    ax.grid(alpha=0.3)
    fig.tight_layout()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=150)
    plt.close(fig)


def plot_retrieval_examples(
    query_paths: list[Path],
    query_ids: list[str],
    gallery_paths_by_id: dict[str, Path],
    sims: np.ndarray,
    gallery_ids: list[str],
    out_path: Path,
    title: str,
    top_k: int = 5,
) -> None:
    """Grid of query rows: query thumbnail + top-k gallery hits.

    Correct matches get a green border, wrong matches get a red border.
    """
    n = len(query_paths)
    fig, axes = plt.subplots(n, top_k + 1, figsize=((top_k + 1) * 2, n * 2.2))
    if n == 1:
        axes = axes[np.newaxis, :]

    order = np.argsort(-sims, axis=1)

    for row_idx, (qp, qid) in enumerate(zip(query_paths, query_ids)):
        # Query thumbnail
        ax = axes[row_idx, 0]
        ax.imshow(Image.open(qp).convert("RGB"))
        ax.set_title(f"Q: dog {qid}", fontsize=9)
        ax.set_xticks([])
        ax.set_yticks([])
        for spine in ax.spines.values():
            spine.set_edgecolor("black")
            spine.set_linewidth(1.0)

        # Top-k gallery hits
        for rank in range(top_k):
            g_idx = int(order[row_idx, rank])
            g_id = gallery_ids[g_idx]
            sim = float(sims[row_idx, g_idx])
            ax = axes[row_idx, rank + 1]
            gpath = gallery_paths_by_id.get(g_id)
            if gpath is not None:
                ax.imshow(Image.open(gpath).convert("RGB"))
            correct = g_id == qid
            color = "#2a9d8f" if correct else "#e76f51"
            ax.set_title(f"#{rank+1}: {g_id} ({sim:.2f})", fontsize=8, color=color)
            ax.set_xticks([])
            ax.set_yticks([])
            for spine in ax.spines.values():
                spine.set_edgecolor(color)
                spine.set_linewidth(2.0)

    fig.suptitle(title, fontsize=12)
    fig.tight_layout()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    # 100 dpi keeps the committed PNG well under 1 MB while keeping
    # 224x224 thumbnails readable. Bump for slide-deck output.
    fig.savefig(out_path, dpi=100)
    plt.close(fig)
