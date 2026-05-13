"""Download DogFaceNet from Hugging Face and lay it out for ReID evaluation.

Source:
    dimidagd/DogFaceNet_224resize  (8,363 face-cropped images, 1,390 dogs,
    224x224, parquet, ~76 MB)

Output layout under --out (default: ``data/processed/``)::

    gallery/<dog_id>/<n>.jpg    # 1 reference per known dog
    query/<dog_id>/<n>.jpg      # remaining queries for known dogs (capped)
    unknown/<dog_id>/<n>.jpg    # queries for dogs NOT in the gallery
                                # (used for open-set evaluation)

Sampling is deterministic given --seed.

Usage:
    python scripts/prepare_dataset.py
    python scripts/prepare_dataset.py --known 80 --unknown 30 --max-queries 5

Re-running is safe: the parquet is cached under ``~/.cache/huggingface``
and the output directory is rebuilt from scratch each time.
"""

from __future__ import annotations

import argparse
import io
import os
import random
import shutil
import sys
from collections import defaultdict
from pathlib import Path

# Disable the Xet transport before huggingface_hub is imported. Xet writes
# auxiliary state into ~/.cache regardless of HF_HOME and breaks in
# sandboxed or read-only-home environments. The classic HTTP transport is
# plenty fast for a 76 MB parquet.
os.environ.setdefault("HF_HUB_DISABLE_XET", "1")

import pyarrow.parquet as pq  # noqa: E402
from huggingface_hub import hf_hub_download  # noqa: E402
from PIL import Image  # noqa: E402
from tqdm import tqdm  # noqa: E402

REPO_ID = "dimidagd/DogFaceNet_224resize"
PARQUET_FILENAME = "data/train-00000-of-00001.parquet"

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_OUT = REPO_ROOT / "data" / "processed"
DEFAULT_CACHE = REPO_ROOT / "data" / "raw" / "hf_cache"


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--out", type=Path, default=DEFAULT_OUT, help="Output directory (default: %(default)s)")
    p.add_argument("--known", type=int, default=50, help="Number of dogs to enrol in the gallery")
    p.add_argument("--unknown", type=int, default=20, help="Number of dogs reserved for open-set queries")
    p.add_argument("--min-images", type=int, default=4, help="Skip dogs with fewer than this many images")
    p.add_argument("--max-queries", type=int, default=3, help="Cap queries per dog for class balance")
    p.add_argument("--seed", type=int, default=42)
    p.add_argument(
        "--cache-dir",
        type=Path,
        default=DEFAULT_CACHE,
        help="Where to cache the downloaded parquet (default: %(default)s)",
    )
    return p.parse_args()


def download_parquet(cache_dir: Path) -> Path:
    cache_dir.mkdir(parents=True, exist_ok=True)
    print(f"Downloading {REPO_ID}/{PARQUET_FILENAME} (cached at {cache_dir})...", file=sys.stderr)
    return Path(
        hf_hub_download(
            repo_id=REPO_ID,
            filename=PARQUET_FILENAME,
            repo_type="dataset",
            cache_dir=str(cache_dir),
        )
    )


def group_by_dog(parquet_path: Path, min_images: int) -> dict[int, list[bytes]]:
    """Return {dog_id: [raw image bytes, ...]} for every dog with >= min_images shots."""
    table = pq.read_table(parquet_path)
    images = table.column("image").to_pylist()  # list of {"bytes": ..., "path": ...}
    labels = table.column("label").to_pylist()

    by_dog: dict[int, list[bytes]] = defaultdict(list)
    for img, label in zip(images, labels):
        by_dog[int(label)].append(img["bytes"])

    return {d: imgs for d, imgs in by_dog.items() if len(imgs) >= min_images}


def write_image(raw: bytes, dest: Path) -> None:
    """Decode + re-encode as JPEG. Re-encoding normalises the on-disk format."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    img = Image.open(io.BytesIO(raw)).convert("RGB")
    img.save(dest, format="JPEG", quality=92)


def main() -> int:
    args = parse_args()
    rng = random.Random(args.seed)

    parquet_path = download_parquet(args.cache_dir)
    by_dog = group_by_dog(parquet_path, args.min_images)
    print(f"Found {len(by_dog)} dogs with >= {args.min_images} images.", file=sys.stderr)

    needed = args.known + args.unknown
    if len(by_dog) < needed:
        sys.exit(
            f"Not enough eligible dogs ({len(by_dog)}) for --known {args.known} "
            f"+ --unknown {args.unknown}. Lower --min-images or --known/--unknown."
        )

    dog_ids = sorted(by_dog.keys())
    rng.shuffle(dog_ids)
    known_ids = dog_ids[: args.known]
    unknown_ids = dog_ids[args.known : args.known + args.unknown]

    out = args.out
    if out.exists():
        shutil.rmtree(out)
    (out / "gallery").mkdir(parents=True)
    (out / "query").mkdir(parents=True)
    (out / "unknown").mkdir(parents=True)

    n_gallery = n_query = n_unknown = 0

    for dog_id in tqdm(known_ids, desc="known dogs"):
        shots = list(by_dog[dog_id])
        rng.shuffle(shots)
        reference, *rest = shots
        write_image(reference, out / "gallery" / str(dog_id) / "00.jpg")
        n_gallery += 1
        for i, raw in enumerate(rest[: args.max_queries]):
            write_image(raw, out / "query" / str(dog_id) / f"{i:02d}.jpg")
            n_query += 1

    for dog_id in tqdm(unknown_ids, desc="unknown dogs"):
        shots = list(by_dog[dog_id])
        rng.shuffle(shots)
        for i, raw in enumerate(shots[: args.max_queries]):
            write_image(raw, out / "unknown" / str(dog_id) / f"{i:02d}.jpg")
            n_unknown += 1

    print(
        f"Done. Wrote {n_gallery} gallery + {n_query} known-query + "
        f"{n_unknown} unknown-query images to {out}/",
        file=sys.stderr,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
