"""Embed every image in a processed split and cache the result.

Reads the directory layout produced by ``prepare_dataset.py``:

    <data>/gallery/<dog_id>/*.jpg
    <data>/query/<dog_id>/*.jpg
    <data>/unknown/<dog_id>/*.jpg

and writes one .npz per split to <out>:

    gallery.npz:  embeddings (N, D) float32,  dog_ids (N,), paths (N,)
    query.npz:    same schema
    unknown.npz:  same schema

Embeddings are L2-normalised by the Embedder. Re-embedding is the slow
step; caching to disk makes the eval script milliseconds-fast.

Usage:
    python scripts/embed_dataset.py
    python scripts/embed_dataset.py --data data/sample --out results/sample-embeddings
    python scripts/embed_dataset.py --model vit_base_patch14_dinov2.lvd142m
"""

from __future__ import annotations

import argparse
import os
import sys
import time
from pathlib import Path

# Force-disable Xet for sandbox / readonly-home friendliness; see prepare_dataset.py.
os.environ.setdefault("HF_HUB_DISABLE_XET", "1")

import numpy as np  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "1-prototype" / "src"))

from reid.data import load_split  # noqa: E402
from reid.embed import Embedder  # noqa: E402

DEFAULT_DATA = REPO_ROOT / "data" / "processed"
DEFAULT_OUT = REPO_ROOT / "2-evaluation" / "results" / "embeddings"
SPLITS = ("gallery", "query", "unknown")


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--data", type=Path, default=DEFAULT_DATA, help="Processed data root (default: %(default)s)")
    p.add_argument("--out", type=Path, default=DEFAULT_OUT, help="Where to cache .npz files (default: %(default)s)")
    p.add_argument("--model", default="vit_small_patch14_dinov2.lvd142m", help="timm model name")
    p.add_argument("--image-size", type=int, default=224)
    p.add_argument("--batch-size", type=int, default=32)
    p.add_argument("--device", default="auto", help="auto / cpu / mps / cuda")
    return p.parse_args()


def embed_split(embedder: Embedder, data_root: Path, split: str, batch_size: int):
    records = load_split(data_root, split)
    if not records:
        print(f"[{split}] no images found in {data_root / split}", file=sys.stderr)
        return None
    t0 = time.perf_counter()
    embeddings = embedder.embed_paths((r.path for r in records), batch_size=batch_size)
    dt = time.perf_counter() - t0
    rate = len(records) / dt if dt > 0 else float("inf")
    print(
        f"[{split}] {len(records)} images -> ({embeddings.shape[0]}, {embeddings.shape[1]}) "
        f"in {dt:.1f}s ({rate:.1f} img/s)",
        file=sys.stderr,
    )
    dog_ids = np.array([r.dog_id for r in records])
    paths = np.array([str(r.path.relative_to(REPO_ROOT)) for r in records])
    return embeddings, dog_ids, paths


def main() -> int:
    args = parse_args()
    if not args.data.exists():
        sys.exit(
            f"Data directory {args.data} not found. Run scripts/prepare_dataset.py first, "
            "or pass --data data/sample for a smoke test."
        )

    args.out.mkdir(parents=True, exist_ok=True)

    print(f"Loading {args.model} on device={args.device} @ {args.image_size}x{args.image_size}...", file=sys.stderr)
    embedder = Embedder(model_name=args.model, image_size=args.image_size, device=args.device)
    print(f"Backbone ready: dim={embedder.dim}, device={embedder.device}", file=sys.stderr)

    for split in SPLITS:
        result = embed_split(embedder, args.data, split, args.batch_size)
        if result is None:
            continue
        embeddings, dog_ids, paths = result
        out_path = args.out / f"{split}.npz"
        np.savez_compressed(out_path, embeddings=embeddings, dog_ids=dog_ids, paths=paths)
        print(f"[{split}] wrote {out_path.relative_to(REPO_ROOT)}", file=sys.stderr)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
