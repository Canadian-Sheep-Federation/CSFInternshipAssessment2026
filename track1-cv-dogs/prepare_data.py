"""
Download and prepare the DogFaceNet dataset from HuggingFace.

Source: https://huggingface.co/datasets/dimidagd/DogFaceNet_224resize

The dataset contains dog face images with individual identity labels.
This script downloads the dataset and organises it into:

    data/dogs/
        dog_0001/
            img_0000.jpg
            img_0001.jpg
            ...
        dog_0002/
            ...

Each sub-folder = one individual dog, ready for pipeline.py and evaluate.py.

Usage:
    py -3.12 prepare_data.py
    py -3.12 prepare_data.py --output data/dogs --min_images 2
"""

import argparse
from pathlib import Path


def download_and_prepare(output_dir: str = "data/dogs", min_images: int = 2):
    try:
        from datasets import load_dataset
    except ImportError:
        print("Installing 'datasets' package...")
        import subprocess
        import sys
        subprocess.check_call([sys.executable, "-m", "pip", "install", "datasets"])
        from datasets import load_dataset

    from PIL import Image as PILImage
    from collections import defaultdict

    print("Downloading DogFaceNet_224resize from HuggingFace...")
    print("(This may take a few minutes on first run — ~500MB)\n")

    ds = load_dataset("dimidagd/DogFaceNet_224resize", split="train")

    print(f"Dataset loaded: {len(ds)} images")
    print(f"Columns: {ds.column_names}\n")

    # Find the label/identity column
    label_col = None
    for candidate in ["label", "identity", "dog_id", "id", "class"]:
        if candidate in ds.column_names:
            label_col = candidate
            break

    if label_col is None:
        # Use the first non-image column
        for col in ds.column_names:
            if col != "image":
                label_col = col
                break

    if label_col is None:
        print("ERROR: Could not find a label column in the dataset.")
        print(f"Available columns: {ds.column_names}")
        return

    print(f"Using '{label_col}' as individual identity column.")

    # Group images by individual
    groups = defaultdict(list)
    for i, example in enumerate(ds):
        label = example[label_col]
        groups[label].append(example["image"])

    print(f"Found {len(groups)} individual dogs.\n")

    # Filter dogs with enough images
    valid_groups = {k: v for k, v in groups.items() if len(v) >= min_images}
    print(f"Dogs with >= {min_images} images: {len(valid_groups)}")

    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)

    saved_dogs = 0
    saved_images = 0

    for dog_id, images in sorted(valid_groups.items()):
        dog_dir = out_path / f"dog_{str(dog_id).zfill(4)}"
        dog_dir.mkdir(exist_ok=True)

        for img_idx, img in enumerate(images):
            dest = dog_dir / f"img_{str(img_idx).zfill(4)}.jpg"
            if not dest.exists():
                if not isinstance(img, PILImage.Image):
                    img = PILImage.fromarray(img)
                img.convert("RGB").save(dest, "JPEG", quality=95)
            saved_images += 1

        saved_dogs += 1
        if saved_dogs % 20 == 0:
            print(f"  Saved {saved_dogs}/{len(valid_groups)} dogs...")

    print(f"\nDone! Saved {saved_images} images across {saved_dogs} dogs.")
    print(f"Output: {out_path.resolve()}")
    print(f"\nRun evaluation with:")
    print(f"  py -3.12 evaluate.py --data_dir {output_dir} --threshold 0.75")


def main():
    parser = argparse.ArgumentParser(description="Download and prepare DogFaceNet dataset")
    parser.add_argument("--output", default="data/dogs", help="Output directory (default: data/dogs)")
    parser.add_argument("--min_images", type=int, default=2,
                        help="Minimum images per dog to include (default: 2)")
    args = parser.parse_args()

    download_and_prepare(args.output, args.min_images)


if __name__ == "__main__":
    main()
