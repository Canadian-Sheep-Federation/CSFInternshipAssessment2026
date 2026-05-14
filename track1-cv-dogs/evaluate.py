"""
Evaluation script for the dog ReID pipeline.

Metrics:
  - Rank-1 accuracy: is the correct dog the top-ranked result?
  - mAP: mean Average Precision across all queries
  - Precision/Recall at a similarity threshold

Usage:
    python evaluate.py --data_dir data/dogs/
"""

import argparse
from pathlib import Path
from collections import defaultdict

import numpy as np
from sklearn.metrics import average_precision_score

from pipeline import load_model, embed_image, collect_images


def build_gallery(data_dir):
    """
    Expects data_dir/<identity_id>/<image>.jpg structure.
    Returns:
        image_paths: list of all image paths
        labels: corresponding identity labels (folder name)
    """
    data_dir = Path(data_dir)
    image_paths, labels = [], []

    for identity_dir in sorted(data_dir.iterdir()):
        if not identity_dir.is_dir():
            continue
        images = collect_images(identity_dir)
        if len(images) < 2:
            continue  # Need at least 2 images to evaluate
        for img in images:
            image_paths.append(img)
            labels.append(identity_dir.name)

    return image_paths, labels


def embed_gallery(image_paths, model, processor):
    from pipeline import embed_image
    embeddings = []
    for i, path in enumerate(image_paths):
        if i % 20 == 0:
            print(f"  Embedded {i}/{len(image_paths)} images...")
        try:
            embeddings.append(embed_image(path, model, processor))
        except Exception as e:
            print(f"  Warning: {path}: {e}")
            embeddings.append(None)
    return embeddings


def compute_rank1_and_map(image_paths, labels, embeddings):
    """
    For each image, use it as a query against all others (leave-one-out).
    Computes Rank-1 accuracy and mAP.
    """
    rank1_correct = 0
    aps = []
    valid_queries = 0

    for i, (query_path, query_label, query_emb) in enumerate(zip(image_paths, labels, embeddings)):
        if query_emb is None:
            continue

        scores = []
        gt = []
        for j, (gallery_label, gallery_emb) in enumerate(zip(labels, embeddings)):
            if i == j or gallery_emb is None:
                continue
            score = float(np.dot(query_emb, gallery_emb))
            scores.append(score)
            gt.append(1 if gallery_label == query_label else 0)

        if sum(gt) == 0:
            continue  # No positive matches for this query

        valid_queries += 1
        ranked_gt = [g for _, g in sorted(zip(scores, gt), reverse=True)]
        if ranked_gt[0] == 1:
            rank1_correct += 1

        ap = average_precision_score(gt, scores)
        aps.append(ap)

    rank1 = rank1_correct / valid_queries if valid_queries > 0 else 0
    mAP = np.mean(aps) if aps else 0

    return rank1, mAP, valid_queries


def compute_precision_recall_at_threshold(labels, embeddings, threshold=0.7):
    tp = fp = fn = 0

    for i, (query_label, query_emb) in enumerate(zip(labels, embeddings)):
        if query_emb is None:
            continue
        for j, (gallery_label, gallery_emb) in enumerate(zip(labels, embeddings)):
            if i >= j or gallery_emb is None:
                continue
            score = float(np.dot(query_emb, gallery_emb))
            same = (query_label == gallery_label)
            predicted_same = score >= threshold

            if predicted_same and same:
                tp += 1
            elif predicted_same and not same:
                fp += 1
            elif not predicted_same and same:
                fn += 1

    precision = tp / (tp + fp) if (tp + fp) > 0 else 0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0
    return precision, recall


def run(data_dir, threshold=0.7):
    from pipeline import load_model

    print("Loading model...")
    model, processor = load_model()

    print(f"\nBuilding gallery from {data_dir}...")
    image_paths, labels = build_gallery(data_dir)

    identity_counts = defaultdict(int)
    for l in labels:
        identity_counts[l] += 1
    print(f"  {len(image_paths)} images across {len(identity_counts)} identities")
    print(f"  Avg images per identity: {np.mean(list(identity_counts.values())):.1f}")

    print("\nEmbedding gallery...")
    embeddings = embed_gallery(image_paths, model, processor)

    print("\nComputing metrics...")
    rank1, mAP, valid_queries = compute_rank1_and_map(image_paths, labels, embeddings)
    precision, recall = compute_precision_recall_at_threshold(labels, embeddings, threshold)

    print("\n" + "=" * 40)
    print("EVALUATION RESULTS")
    print("=" * 40)
    print(f"Queries evaluated:  {valid_queries}")
    print(f"Rank-1 Accuracy:    {rank1:.3f} ({rank1*100:.1f}%)")
    print(f"mAP:                {mAP:.3f} ({mAP*100:.1f}%)")
    print(f"Precision @ {threshold}: {precision:.3f}")
    print(f"Recall @ {threshold}:    {recall:.3f}")
    print("=" * 40)

    return {
        "rank1": rank1,
        "mAP": mAP,
        "precision": precision,
        "recall": recall,
        "valid_queries": valid_queries,
        "threshold": threshold,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Evaluate dog ReID pipeline")
    parser.add_argument("--data_dir", default="data/dogs", help="Dataset directory")
    parser.add_argument("--threshold", type=float, default=0.7, help="Similarity threshold for precision/recall")
    args = parser.parse_args()

    run(args.data_dir, threshold=args.threshold)
