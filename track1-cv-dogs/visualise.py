"""
Visualisation script — shows top matches for a query and highlights
successes (same dog) vs failures (different dog).

Usage:
    python visualise.py --data_dir data/dogs/ --n_queries 5
"""

import argparse
import random
from pathlib import Path
from collections import defaultdict

import matplotlib
matplotlib.use("Agg")  # Non-interactive backend for saving to file
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from PIL import Image
import numpy as np

from pipeline import load_model, embed_image, collect_images, rank_queries


def load_gallery(data_dir):
    data_dir = Path(data_dir)
    image_paths, labels = [], []
    for identity_dir in sorted(data_dir.iterdir()):
        if not identity_dir.is_dir():
            continue
        images = collect_images(identity_dir)
        if len(images) < 2:
            continue
        for img in images:
            image_paths.append(img)
            labels.append(identity_dir.name)
    return image_paths, labels


def embed_gallery(image_paths, model, processor):
    embeddings = []
    for path in image_paths:
        try:
            embeddings.append(embed_image(path, model, processor))
        except Exception:
            embeddings.append(None)
    return embeddings


def plot_query_results(query_path, query_label, ranked, labels_map, top_k=5, title="", save_path=None):
    n_cols = top_k + 1
    fig, axes = plt.subplots(1, n_cols, figsize=(3 * n_cols, 4))
    fig.suptitle(title, fontsize=13, fontweight="bold")

    # Reference image
    ax = axes[0]
    try:
        img = Image.open(query_path).convert("RGB")
        ax.imshow(img)
    except Exception:
        ax.set_facecolor("#cccccc")
    ax.set_title("Reference", fontsize=10, fontweight="bold")
    ax.axis("off")
    for spine in ax.spines.values():
        spine.set_edgecolor("royalblue")
        spine.set_linewidth(3)

    # Top-k matches
    for i, (path, score) in enumerate(ranked[:top_k]):
        ax = axes[i + 1]
        match_label = labels_map.get(str(path), "unknown")
        is_correct = (match_label == query_label)

        try:
            img = Image.open(path).convert("RGB")
            ax.imshow(img)
        except Exception:
            ax.set_facecolor("#cccccc")

        colour = "#2ecc71" if is_correct else "#e74c3c"
        label = "✓ Match" if is_correct else "✗ Wrong"
        ax.set_title(f"#{i+1} {label}\n{score:.3f}", fontsize=9, color=colour, fontweight="bold")
        ax.axis("off")
        for spine in ax.spines.values():
            spine.set_edgecolor(colour)
            spine.set_linewidth(3)

    plt.tight_layout()
    if save_path:
        plt.savefig(save_path, dpi=120, bbox_inches="tight")
        print(f"  Saved: {save_path}")
    plt.close()


def run(data_dir, n_queries=5, top_k=5, output_dir="results"):
    output_dir = Path(output_dir)
    output_dir.mkdir(exist_ok=True)

    print("Loading model...")
    model, processor = load_model()

    print(f"Loading gallery from {data_dir}...")
    image_paths, labels = load_gallery(data_dir)
    labels_map = {str(p): l for p, l in zip(image_paths, labels)}

    print("Embedding gallery...")
    embeddings = embed_gallery(image_paths, model, processor)
    emb_map = {str(p): e for p, e in zip(image_paths, embeddings)}

    # Pick diverse queries — one per identity where possible
    identities = defaultdict(list)
    for path, label in zip(image_paths, labels):
        identities[label].append(path)

    eligible = [(label, imgs) for label, imgs in identities.items() if len(imgs) >= 2]
    selected = random.sample(eligible, min(n_queries, len(eligible)))

    print(f"\nGenerating visualisations for {len(selected)} queries...")
    summary_rows = []

    for idx, (query_label, imgs) in enumerate(selected):
        query_path = imgs[0]
        query_emb = emb_map.get(str(query_path))
        if query_emb is None:
            continue

        gallery_paths = [p for p in image_paths if str(p) != str(query_path)]
        gallery_embs = [emb_map.get(str(p)) for p in gallery_paths]

        ranked = rank_queries(query_emb, gallery_paths, gallery_embs)
        top_result_label = labels_map.get(str(ranked[0][0]), "") if ranked else ""
        rank1_correct = top_result_label == query_label

        title = f"Query: {query_label} — Rank-1: {'✓ Correct' if rank1_correct else '✗ Wrong'}"
        save_path = output_dir / f"query_{idx+1:02d}_{query_label}.png"
        plot_query_results(query_path, query_label, ranked, labels_map, top_k=top_k, title=title, save_path=save_path)
        summary_rows.append((query_label, rank1_correct, ranked[0][1] if ranked else 0))

    # Summary figure
    print("\nGenerating summary chart...")
    correct = sum(1 for _, ok, _ in summary_rows if ok)
    total = len(summary_rows)
    scores_correct = [s for _, ok, s in summary_rows if ok]
    scores_wrong = [s for _, ok, s in summary_rows if not ok]

    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    fig.suptitle("ReID Evaluation Summary", fontsize=14, fontweight="bold")

    axes[0].bar(["Correct", "Wrong"], [correct, total - correct], color=["#2ecc71", "#e74c3c"])
    axes[0].set_title(f"Rank-1 Accuracy: {correct}/{total} ({100*correct/total:.0f}%)")
    axes[0].set_ylabel("Count")

    if scores_correct:
        axes[1].hist(scores_correct, bins=10, alpha=0.7, color="#2ecc71", label="Correct")
    if scores_wrong:
        axes[1].hist(scores_wrong, bins=10, alpha=0.7, color="#e74c3c", label="Wrong")
    axes[1].set_title("Similarity Score Distribution")
    axes[1].set_xlabel("Cosine Similarity")
    axes[1].legend()

    plt.tight_layout()
    summary_path = output_dir / "summary.png"
    plt.savefig(summary_path, dpi=120, bbox_inches="tight")
    plt.close()
    print(f"  Saved: {summary_path}")
    print(f"\nAll visualisations saved to {output_dir}/")


def run_open_set(data_dir, held_out=None, top_k=5, threshold=0.7, output_dir="results"):
    if held_out is None:
        held_out = []
    output_dir = Path(output_dir)
    output_dir.mkdir(exist_ok=True)

    print("Loading model...")
    model, processor = load_model()

    print(f"Loading gallery from {data_dir}...")
    image_paths, labels = load_gallery(data_dir)
    labels_map = {str(p): l for p, l in zip(image_paths, labels)}

    print("Embedding gallery...")
    embeddings = embed_gallery(image_paths, model, processor)
    emb_map = {str(p): e for p, e in zip(image_paths, embeddings)}

    # Split into known gallery and unknown probes
    gallery_paths = [p for p, l in zip(image_paths, labels) if l not in held_out]
    probe_paths = [p for p, l in zip(image_paths, labels) if l in held_out]

    print(f"\nGenerating open-set visualisations for held-out: {held_out}...")

    # One visualisation per held-out identity (first image as representative)
    seen = set()
    for query_path in probe_paths:
        query_label = labels_map[str(query_path)]
        if query_label in seen:
            continue
        seen.add(query_label)

        query_emb = emb_map.get(str(query_path))
        if query_emb is None:
            continue

        gallery_embs = [emb_map.get(str(p)) for p in gallery_paths]
        ranked = rank_queries(query_emb, gallery_paths, gallery_embs)
        max_score = ranked[0][1] if ranked else 0
        rejected = max_score < threshold

        n_cols = top_k + 1
        fig, axes = plt.subplots(1, n_cols, figsize=(3 * n_cols, 4))
        status = f"REJECTED (max score {max_score:.3f} < {threshold})" if rejected else f"FALSE MATCH (score {max_score:.3f})"
        colour = "#2ecc71" if rejected else "#e74c3c"
        fig.suptitle(f"Open-Set Query: {query_label} — {status}", fontsize=12, fontweight="bold", color=colour)

        ax = axes[0]
        try:
            img = Image.open(query_path).convert("RGB")
            ax.imshow(img)
        except Exception:
            ax.set_facecolor("#cccccc")
        ax.set_title("Unknown Query", fontsize=10, fontweight="bold", color="grey")
        ax.axis("off")
        for spine in ax.spines.values():
            spine.set_edgecolor("grey")
            spine.set_linewidth(3)

        for i, (path, score) in enumerate(ranked[:top_k]):
            ax = axes[i + 1]
            match_label = labels_map.get(str(path), "unknown")
            try:
                img = Image.open(path).convert("RGB")
                ax.imshow(img)
            except Exception:
                ax.set_facecolor("#cccccc")
            c = "#e74c3c" if score >= threshold else "#aaaaaa"
            ax.set_title(f"#{i+1} {match_label}\n{score:.3f}", fontsize=9, color=c, fontweight="bold")
            ax.axis("off")
            for spine in ax.spines.values():
                spine.set_edgecolor(c)
                spine.set_linewidth(3)

        plt.tight_layout()
        save_path = output_dir / f"open_set_{query_label}.png"
        plt.savefig(save_path, dpi=120, bbox_inches="tight")
        plt.close()
        print(f"  Saved: {save_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Visualise dog ReID results")
    parser.add_argument("--data_dir", default="data/dogs", help="Dataset directory")
    parser.add_argument("--n_queries", type=int, default=5, help="Number of query examples to visualise")
    parser.add_argument("--top_k", type=int, default=5, help="Top-k matches to show per query")
    parser.add_argument("--output_dir", default="results", help="Where to save visualisations")
    parser.add_argument("--open_set", nargs="+", default=None, help="Identities to treat as unknown for open-set visualisation")
    parser.add_argument("--threshold", type=float, default=0.7, help="Similarity threshold for open-set rejection")
    args = parser.parse_args()

    run(args.data_dir, n_queries=args.n_queries, top_k=args.top_k, output_dir=args.output_dir)

    if args.open_set:
        run_open_set(args.data_dir, held_out=args.open_set, top_k=args.top_k, threshold=args.threshold, output_dir=args.output_dir)
