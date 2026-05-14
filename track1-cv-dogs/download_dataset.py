"""
Downloads a subset of the DogFaceNet dataset for evaluation.

DogFaceNet provides images of individual dogs with identity labels,
making it suitable for ReID evaluation. We download a curated subset
with enough identities and images-per-identity for meaningful metrics.

Usage:
    python download_dataset.py
"""

import os
import json
import shutil
import requests
from pathlib import Path


# DogFaceNet dataset — subset via GitHub raw content
# Source: https://github.com/GuillaumeMougeot/DogFaceNet
DATASET_URL = "https://raw.githubusercontent.com/GuillaumeMougeot/DogFaceNet/master/datasets/small_dataset/after_4_bis"

OUTPUT_DIR = Path("data/dogs")


def download_image(url, dest_path):
    try:
        response = requests.get(url, timeout=15)
        if response.status_code == 200:
            dest_path.parent.mkdir(parents=True, exist_ok=True)
            dest_path.write_bytes(response.content)
            return True
    except Exception as e:
        print(f"  Failed {url}: {e}")
    return False


def build_dataset_from_local(source_dir, dest_dir, min_images=3, max_identities=30):
    """
    If you have the DogFaceNet dataset locally, this reorganises it into
    data/dogs/<identity_id>/<image>.jpg structure.
    """
    source_dir = Path(source_dir)
    dest_dir = Path(dest_dir)

    identities = [d for d in source_dir.iterdir() if d.is_dir()]
    identities = [d for d in identities if len(list(d.glob("*.jpg"))) >= min_images]
    identities = identities[:max_identities]

    print(f"Copying {len(identities)} identities from {source_dir}")
    for identity in identities:
        dest = dest_dir / identity.name
        dest.mkdir(parents=True, exist_ok=True)
        for img in identity.glob("*.jpg"):
            shutil.copy(img, dest / img.name)

    print(f"Done. Dataset saved to {dest_dir}")
    return identities


def create_sample_dataset():
    """
    Creates a minimal synthetic dataset structure for testing the pipeline
    when the real dataset is not yet downloaded. Uses placeholder images.
    """
    print("Creating sample dataset structure for pipeline testing...")
    sample_dir = OUTPUT_DIR

    # Create 5 mock identities with 3 images each using solid colour placeholders
    from PIL import Image as PILImage
    import random

    colours = [
        (139, 90, 43),   # brown
        (200, 180, 140), # tan
        (50, 50, 50),    # dark
        (220, 200, 180), # light
        (100, 70, 40),   # medium brown
    ]

    for i, colour in enumerate(colours):
        dog_dir = sample_dir / f"dog_{i+1:03d}"
        dog_dir.mkdir(parents=True, exist_ok=True)
        for j in range(4):
            # Add slight variation to simulate different images of same dog
            r = max(0, min(255, colour[0] + random.randint(-20, 20)))
            g = max(0, min(255, colour[1] + random.randint(-20, 20)))
            b = max(0, min(255, colour[2] + random.randint(-20, 20)))
            img = PILImage.new("RGB", (224, 224), color=(r, g, b))
            img.save(dog_dir / f"img_{j+1:02d}.jpg")

    print(f"Sample dataset created at {sample_dir}")
    print("NOTE: Replace with real DogFaceNet data for meaningful evaluation.")
    print("See README.md for download instructions.")


if __name__ == "__main__":
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    print("DogFaceNet Dataset Setup")
    print("=" * 40)
    print("To use the real dataset:")
    print("  1. Download from: https://github.com/GuillaumeMougeot/DogFaceNet")
    print("  2. Extract the 'after_4_bis' folder")
    print(f"  3. Run: python download_dataset.py --source /path/to/after_4_bis")
    print()
    print("Creating sample dataset for pipeline testing...")
    create_sample_dataset()
