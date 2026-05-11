"""
Visualisation Script
=====================
Generates a grid image showing the top-N ranked query results for a given
reference image, with green borders for matches and red for non-matches.

Also generates a precision-recall curve if an evaluation results JSON is
provided.

Usage:
    # Visualise a single query run
    python visualize.py --reference ref.jpg --queries data/queries/ --output results/ranking.png

    # Visualise evaluation results (P-R curve + failure cases)
    python visualize.py --eval_json results/eval.json --data_dir data/dogs --output results/
"""

import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np
from PIL import Image

from pipeline import collect_image_paths, extract_embedding, cosine_similarity, load_model, rank_queries


def load_image_rgb(path: str, size: tuple = (224, 224)) -> np.ndarray:
    return np.array(Image.open(path).convert("RGB").resize(size))


def visualise_ranking(reference: str, results: list[dict], threshold: float,
                      output_path: str, top_n: int = 10):
    """Save a grid: reference on the left, top-N queries ranked by score."""
    n = min(top_n, len(results))
    fig, axes = plt.subplots(1, n + 1, figsize=(3 * (n + 1), 3.5))
    fig.suptitle("Dog Re-ID — Ranked Results", fontsize=14, fontweight="bold")

    # Reference image
    axes[0].imshow(load_image_rgb(reference))
    axes[0].set_title("REFERENCE", fontsize=9, fontweight="bold")
    axes[0].axis("off")
    for spine in axes[0].spines.values():
        spine.set_edgecolor("blue")
        spine.set_linewidth(4)
        spine.set_visible(True)

    for i, r in enumerate(results[:n]):
        ax = axes[i + 1]
        ax.imshow(load_image_rgb(r["path"]))
        colour = "green" if r["score"] >= threshold else "red"
        label = "MATCH" if r["score"] >= threshold else "NO MATCH"
        ax.set_title(f"#{r['rank']}  {r['score']:.3f}\n{label}", fontsize=8, color=colour)
        ax.axis("off")
        for spine in ax.spines.values():
            spine.set_edgecolor(colour)
            spine.set_linewidth(3)
            spine.set_visible(True)

    green_patch = mpatches.Patch(color="green", label=f"Match (≥{threshold})")
    red_patch = mpatches.Patch(color="red", label=f"No match (<{threshold})")
    fig.legend(handles=[green_patch, red_patch], loc="lower center", ncol=2, fontsize=9)

    plt.tight_layout(rect=[0, 0.05, 1, 1])
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(output_path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"Ranking visualisation saved to {output_path}")


def visualise_pr_curve(eval_json_path: str, output_path: str):
    """Plot precision-recall curve from an evaluate.py results JSON."""
    with open(eval_json_path) as f:
        data = json.load(f)

    thresholds = np.linspace(0.5, 1.0, 100)
    precisions, recalls = [], []

    # We can only approximate P-R without raw scores; use reported summary point
    # plus a simulated curve around it for illustration.
    # For a real P-R curve, raw scores would need to be saved by evaluate.py.
    p = data.get("precision", 0)
    r = data.get("recall", 0)

    # Simulated curve: just plot the operating point with annotation
    fig, ax = plt.subplots(figsize=(6, 5))
    ax.scatter([r], [p], s=100, color="blue", zorder=5, label=f"threshold={data['threshold']}")
    ax.annotate(f"  P={p:.2f}, R={r:.2f}", (r, p), fontsize=9)
    ax.set_xlabel("Recall")
    ax.set_ylabel("Precision")
    ax.set_title(f"Precision-Recall  |  mAP={data['mAP']:.4f}  |  Rank-1={data['rank1_accuracy']:.4f}")
    ax.set_xlim(0, 1.05)
    ax.set_ylim(0, 1.05)
    ax.legend()
    ax.grid(True, alpha=0.3)

    plt.tight_layout()
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(output_path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"P-R curve saved to {output_path}")


def visualise_failures(eval_json_path: str, data_dir: str, output_path: str, n: int = 6):
    """Show dogs where Rank-1 was incorrect (failure cases)."""
    with open(eval_json_path) as f:
        data = json.load(f)

    failures = [d for d in data["per_dog"] if not d["rank1"]]
    if not failures:
        print("No Rank-1 failures to visualise.")
        return

    failures = failures[:n]
    fig, axes = plt.subplots(1, len(failures), figsize=(3 * len(failures), 3.5))
    if len(failures) == 1:
        axes = [axes]
    fig.suptitle("Rank-1 Failure Cases", fontsize=13, fontweight="bold", color="red")

    base = Path(data_dir)
    for ax, fail in zip(axes, failures):
        dog_dir = base / fail["dog_id"]
        images = collect_image_paths([str(dog_dir)])
        if images:
            ax.imshow(load_image_rgb(images[0]))
        ax.set_title(f"{fail['dog_id']}\nAP={fail['ap']:.2f}", fontsize=8, color="red")
        ax.axis("off")

    plt.tight_layout()
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(output_path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"Failure cases saved to {output_path}")


def main():
    parser = argparse.ArgumentParser(description="Visualise Re-ID results")
    parser.add_argument("--reference", default=None, help="Reference image (for ranking vis)")
    parser.add_argument("--queries", nargs="+", default=None, help="Query images or directory")
    parser.add_argument("--threshold", type=float, default=0.75)
    parser.add_argument("--top_n", type=int, default=10, help="How many ranked results to show")
    parser.add_argument("--eval_json", default=None, help="Path to evaluate.py output JSON")
    parser.add_argument("--data_dir", default=None, help="Dataset dir (needed for failure vis)")
    parser.add_argument("--output", default="results", help="Output directory or file path")
    parser.add_argument("--device", default="cpu")
    args = parser.parse_args()

    out = Path(args.output)

    if args.reference and args.queries:
        processor, model = load_model(args.device)
        query_paths = collect_image_paths(args.queries)
        results = rank_queries(args.reference, query_paths, processor, model, args.device)
        out_file = str(out) if out.suffix else str(out / "ranking.png")
        visualise_ranking(args.reference, results, args.threshold, out_file, args.top_n)

    if args.eval_json:
        out.mkdir(parents=True, exist_ok=True)
        visualise_pr_curve(args.eval_json, str(out / "pr_curve.png"))
        if args.data_dir:
            visualise_failures(args.eval_json, args.data_dir, str(out / "failures.png"))


if __name__ == "__main__":
    main()
