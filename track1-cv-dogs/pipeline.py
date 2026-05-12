"""
Dog Re-Identification Pipeline
================================
Uses DINOv2 (facebook/dinov2-base) to extract image embeddings,
then ranks query images by cosine similarity to a reference image.

Usage:
    python pipeline.py --reference path/to/ref.jpg --queries path/to/queries/
    python pipeline.py --reference ref.jpg --queries q1.jpg q2.jpg q3.jpg
"""

import argparse
import os
from pathlib import Path

import numpy as np
import torch
from PIL import Image
from transformers import AutoImageProcessor, AutoModel


DINOV2_MODEL = "facebook/dinov2-base"


def load_model(device: str = "cpu"):
    """Load DINOv2 model and processor."""
    print(f"Loading {DINOV2_MODEL}...")
    processor = AutoImageProcessor.from_pretrained(DINOV2_MODEL)
    model = AutoModel.from_pretrained(DINOV2_MODEL)
    model.eval()
    model.to(device)
    print("Model loaded.")
    return processor, model


def extract_embedding(image_path: str, processor, model, device: str = "cpu") -> np.ndarray:
    """Extract a normalised L2 embedding from a single image."""
    image = Image.open(image_path).convert("RGB")
    inputs = processor(images=image, return_tensors="pt")
    inputs = {k: v.to(device) for k, v in inputs.items()}

    with torch.no_grad():
        outputs = model(**inputs)

    # Use the [CLS] token embedding
    embedding = outputs.last_hidden_state[:, 0, :].squeeze().cpu().numpy()

    # L2 normalise so cosine similarity == dot product
    embedding = embedding / (np.linalg.norm(embedding) + 1e-8)
    return embedding


def cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
    return float(np.dot(a, b))


def rank_queries(reference_path: str, query_paths: list[str], processor, model, device: str = "cpu") -> list[dict]:
    """
    Rank query images by similarity to the reference.

    Returns a list of dicts sorted by score descending:
        [{"path": ..., "score": float, "rank": int}, ...]
    """
    ref_embedding = extract_embedding(reference_path, processor, model, device)

    results = []
    for qpath in query_paths:
        try:
            q_embedding = extract_embedding(qpath, processor, model, device)
            score = cosine_similarity(ref_embedding, q_embedding)
            results.append({"path": qpath, "score": score})
        except Exception as e:
            print(f"  Warning: could not process {qpath}: {e}")

    results.sort(key=lambda x: x["score"], reverse=True)
    for i, r in enumerate(results):
        r["rank"] = i + 1

    return results


def collect_image_paths(sources: list[str]) -> list[str]:
    """Accept a mix of file paths and directories."""
    extensions = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}
    paths = []
    for src in sources:
        p = Path(src)
        if p.is_dir():
            for f in sorted(p.iterdir()):
                if f.suffix.lower() in extensions:
                    paths.append(str(f))
        elif p.is_file() and p.suffix.lower() in extensions:
            paths.append(str(p))
    return paths


def main():
    parser = argparse.ArgumentParser(description="Dog Re-ID pipeline")
    parser.add_argument("--reference", required=True, help="Reference image path")
    parser.add_argument("--queries", nargs="+", required=True, help="Query image paths or directories")
    parser.add_argument("--threshold", type=float, default=0.75,
                        help="Cosine similarity threshold to predict 'same dog' (default: 0.75)")
    parser.add_argument("--device", default="cpu", help="Device: cpu or cuda")
    args = parser.parse_args()

    query_paths = collect_image_paths(args.queries)
    if not query_paths:
        print("No query images found.")
        return

    processor, model = load_model(args.device)

    print(f"\nReference: {args.reference}")
    print(f"Queries:   {len(query_paths)} images\n")

    results = rank_queries(args.reference, query_paths, processor, model, args.device)

    print(f"{'Rank':<6} {'Score':<8} {'Match?':<8} {'Path'}")
    print("-" * 70)
    for r in results:
        match = "YES" if r["score"] >= args.threshold else "no"
        print(f"{r['rank']:<6} {r['score']:.4f}   {match:<8} {r['path']}")


if __name__ == "__main__":
    main()
