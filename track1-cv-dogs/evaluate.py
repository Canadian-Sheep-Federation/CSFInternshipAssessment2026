"""
Evaluation Script
==================
Evaluates the Re-ID pipeline on a structured dataset.

Expected dataset layout:
    data/
        dog_001/
            img_001.jpg
            img_002.jpg
            ...
        dog_002/
            img_001.jpg
            ...

Each sub-folder = one individual dog. The first image in each folder is
treated as the reference; the rest are queries.

Metrics computed:
  - Rank-1 accuracy: is the top result the correct dog?
  - mAP (mean Average Precision): area under the precision-recall curve
  - Threshold-based precision / recall / F1 at a configurable threshold

Usage:
    python evaluate.py --data_dir data/dogs --threshold 0.75
    python evaluate.py --data_dir data/dogs --threshold 0.75 --output results/eval.json
"""

import argparse
import json
import os
from pathlib import Path

import numpy as np
from tqdm import tqdm

from pipeline import collect_image_paths, extract_embedding, cosine_similarity, load_model


def build_dataset(data_dir: str) -> list[dict]:
    """
    Scan data_dir for per-dog sub-folders.
    Returns a list of:
        {"dog_id": str, "reference": str, "positives": [str], "negatives_pool": [str]}
    where negatives_pool is populated later (images from other dogs).
    """
    data_path = Path(data_dir)
    dogs = []
    for sub in sorted(data_path.iterdir()):
        if not sub.is_dir():
            continue
        images = collect_image_paths([str(sub)])
        if len(images) < 2:
            continue  # need at least reference + 1 query
        dogs.append({
            "dog_id": sub.name,
            "reference": images[0],
            "positives": images[1:],
        })
    return dogs


def average_precision(scores: list[float], labels: list[int]) -> float:
    """Compute Average Precision given parallel score and binary-label lists."""
    paired = sorted(zip(scores, labels), key=lambda x: -x[0])
    cum_tp = 0
    ap = 0.0
    total_positives = sum(labels)
    if total_positives == 0:
        return 0.0
    for i, (_, label) in enumerate(paired):
        if label == 1:
            cum_tp += 1
            precision_at_i = cum_tp / (i + 1)
            ap += precision_at_i
    return ap / total_positives


def evaluate(data_dir: str, threshold: float, device: str = "cpu") -> dict:
    processor, model = load_model(device)

    dogs = build_dataset(data_dir)
    if not dogs:
        raise ValueError(f"No valid dog sub-folders found in {data_dir}")

    print(f"Found {len(dogs)} dogs in dataset.\n")

    # Pre-extract all embeddings
    all_images = {}
    all_paths = set()
    for d in dogs:
        all_paths.add(d["reference"])
        all_paths.update(d["positives"])

    print("Extracting embeddings...")
    for path in tqdm(sorted(all_paths)):
        all_images[path] = extract_embedding(path, processor, model, device)

    # Build negative pool: all images NOT belonging to the query dog
    rank1_correct = 0
    ap_scores = []
    tp = fp = fn = 0

    per_dog_results = []

    for dog in tqdm(dogs, desc="Evaluating"):
        ref_emb = all_images[dog["reference"]]

        # Positives: same dog, different image
        pos_paths = dog["positives"]

        # Negatives: one image from each other dog (their reference image)
        neg_paths = [
            other["reference"]
            for other in dogs
            if other["dog_id"] != dog["dog_id"]
        ]

        query_paths = pos_paths + neg_paths
        labels = [1] * len(pos_paths) + [0] * len(neg_paths)

        scores = [cosine_similarity(ref_emb, all_images[qp]) for qp in query_paths]

        # Rank-1: top result should be a positive
        top_idx = int(np.argmax(scores))
        rank1_correct += labels[top_idx]

        # mAP
        ap = average_precision(scores, labels)
        ap_scores.append(ap)

        # Threshold-based TP/FP/FN
        for score, label in zip(scores, labels):
            pred = 1 if score >= threshold else 0
            if pred == 1 and label == 1:
                tp += 1
            elif pred == 1 and label == 0:
                fp += 1
            elif pred == 0 and label == 1:
                fn += 1

        per_dog_results.append({
            "dog_id": dog["dog_id"],
            "ap": round(ap, 4),
            "rank1": bool(labels[top_idx]),
            "top_score": round(float(max(scores)), 4),
        })

    n = len(dogs)
    rank1_acc = rank1_correct / n
    mean_ap = float(np.mean(ap_scores))
    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0

    summary = {
        "num_dogs": n,
        "threshold": threshold,
        "rank1_accuracy": round(rank1_acc, 4),
        "mAP": round(mean_ap, 4),
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1": round(f1, 4),
        "per_dog": per_dog_results,
    }

    print("\n=== Evaluation Results ===")
    print(f"  Dogs evaluated : {n}")
    print(f"  Rank-1 Accuracy: {rank1_acc:.4f}")
    print(f"  mAP            : {mean_ap:.4f}")
    print(f"  Precision @{threshold:.2f} : {precision:.4f}")
    print(f"  Recall    @{threshold:.2f} : {recall:.4f}")
    print(f"  F1        @{threshold:.2f} : {f1:.4f}")

    return summary


def main():
    parser = argparse.ArgumentParser(description="Evaluate dog Re-ID pipeline")
    parser.add_argument("--data_dir", required=True, help="Path to dataset directory (one sub-folder per dog)")
    parser.add_argument("--threshold", type=float, default=0.75, help="Similarity threshold (default: 0.75)")
    parser.add_argument("--output", default=None, help="Optional: save results JSON to this path")
    parser.add_argument("--device", default="cpu")
    args = parser.parse_args()

    results = evaluate(args.data_dir, args.threshold, args.device)

    if args.output:
        out_path = Path(args.output)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        with open(out_path, "w") as f:
            json.dump(results, f, indent=2)
        print(f"\nResults saved to {args.output}")


if __name__ == "__main__":
    main()
