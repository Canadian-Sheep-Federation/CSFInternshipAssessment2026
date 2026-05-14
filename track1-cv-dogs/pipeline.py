"""
Dog Re-Identification Pipeline using DINOv2 embeddings + cosine similarity.

DINOv2 is a self-supervised vision transformer trained purely on visual data.
Its features capture fine-grained appearance details (texture, coat pattern, shape)
better than language-aligned models like CLIP, making it well suited for ReID.

Usage:
    python pipeline.py --reference data/dogs/dog_001/img_01.jpg \
                       --query_dir data/dogs/ \
                       --top_k 5
"""

import argparse
from pathlib import Path

import numpy as np
import torch
from PIL import Image
from transformers import AutoImageProcessor, AutoModel


MODEL_NAME = "facebook/dinov2-base"


def load_model():
    print(f"Loading DINOv2 model ({MODEL_NAME})...")
    processor = AutoImageProcessor.from_pretrained(MODEL_NAME)
    model = AutoModel.from_pretrained(MODEL_NAME)
    model.eval()
    return model, processor


def embed_image(image_path, model, processor):
    image = Image.open(image_path).convert("RGB")
    inputs = processor(images=image, return_tensors="pt")
    with torch.no_grad():
        outputs = model(**inputs)
        # Use the [CLS] token as the image embedding
        features = outputs.last_hidden_state[:, 0, :]
        features = features / features.norm(dim=-1, keepdim=True)
    return features.squeeze(0).numpy()


def embed_images(image_paths, model, processor):
    embeddings = []
    for path in image_paths:
        try:
            embeddings.append(embed_image(path, model, processor))
        except Exception as e:
            print(f"  Warning: could not load {path}: {e}")
            embeddings.append(None)
    return embeddings


def rank_queries(reference_embedding, query_paths, query_embeddings):
    scored = []
    for path, emb in zip(query_paths, query_embeddings):
        if emb is not None:
            score = float(np.dot(reference_embedding, emb))
            scored.append((path, score))
    scored.sort(key=lambda x: x[1], reverse=True)
    return scored


def collect_images(directory, extensions=(".jpg", ".jpeg", ".png")):
    return sorted([p for p in Path(directory).rglob("*") if p.suffix.lower() in extensions])


def run(reference_path, query_dir, top_k=10):
    model, processor = load_model()

    print(f"Embedding reference: {reference_path}")
    ref_embedding = embed_image(reference_path, model, processor)

    query_paths = collect_images(query_dir)
    query_paths = [p for p in query_paths if str(p.resolve()) != str(Path(reference_path).resolve())]
    print(f"Found {len(query_paths)} query images in {query_dir}")

    print("Embedding query images...")
    query_embeddings = embed_images(query_paths, model, processor)

    ranked = rank_queries(ref_embedding, query_paths, query_embeddings)

    print(f"\nTop {top_k} matches:")
    print(f"{'Rank':<6} {'Score':<8} Path")
    print("-" * 70)
    for i, (path, score) in enumerate(ranked[:top_k], 1):
        print(f"{i:<6} {score:.4f}   {path}")

    return ranked, model, processor


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Dog ReID pipeline using DINOv2")
    parser.add_argument("--reference", required=True, help="Path to reference image")
    parser.add_argument("--query_dir", required=True, help="Directory of query images")
    parser.add_argument("--top_k", type=int, default=10, help="Number of top matches to show")
    args = parser.parse_args()

    run(args.reference, args.query_dir, top_k=args.top_k)
