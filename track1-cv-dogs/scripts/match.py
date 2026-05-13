"""Match a set of query images against a reference image (or small gallery).

This is the ad-hoc, one-shot version of the pipeline -- the brief's literal
phrasing ("takes a reference image of a dog... given a set of query images,
identify which contain the same dog"). For dataset-scale evaluation see
``evaluate.py`` and ``cross_validate.py``.

Usage:
    # Single reference vs many queries:
    python scripts/match.py --reference ref.jpg --queries q1.jpg q2.jpg q3.jpg

    # Small reference gallery (averaged into one centroid) vs many queries:
    python scripts/match.py --reference r1.jpg r2.jpg r3.jpg --queries q1.jpg q2.jpg

    # Override the F1-optimal threshold from cv_metrics.json:
    python scripts/match.py --reference ref.jpg --queries q.jpg --threshold 0.70

The script prints a ranked table: query path, similarity to reference,
match/no-match at the chosen threshold.
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

os.environ.setdefault("HF_HUB_DISABLE_XET", "1")

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from reid.embed import Embedder  # noqa: E402
from reid.pipeline import DogReID  # noqa: E402


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument(
        "--reference",
        type=Path,
        nargs="+",
        required=True,
        help="One or more reference images of the SAME dog. Multiple shots are mean-aggregated into one centroid.",
    )
    p.add_argument(
        "--queries",
        type=Path,
        nargs="+",
        required=True,
        help="Query images to score against the reference.",
    )
    p.add_argument(
        "--threshold",
        type=float,
        default=0.618,
        help="Cosine similarity above which the query is considered a match. "
        "Default 0.618 is the LOOCV F1-optimal threshold from cv_metrics.json.",
    )
    p.add_argument("--model", default="vit_small_patch14_dinov2.lvd142m", help="timm backbone name")
    p.add_argument("--image-size", type=int, default=224)
    p.add_argument("--device", default="auto", help="auto / cpu / mps / cuda")
    return p.parse_args()


def main() -> int:
    args = parse_args()

    for path in [*args.reference, *args.queries]:
        if not path.exists():
            sys.exit(f"Image not found: {path}")

    print(f"Loading {args.model} on device={args.device} @ {args.image_size}x{args.image_size}...", file=sys.stderr)
    embedder = Embedder(model_name=args.model, image_size=args.image_size, device=args.device)

    # Embed the reference gallery as a single "dog" so DogReID's centroid
    # aggregation kicks in for multi-shot references.
    ref_emb = embedder.embed_paths(args.reference)
    reid = DogReID(threshold=args.threshold)
    reid.enroll(ref_emb, ["reference"] * len(ref_emb))

    query_emb = embedder.embed_paths(args.queries)
    sims = reid.score(query_emb).reshape(-1)  # (Q,)

    # Pretty table.
    order = sorted(range(len(args.queries)), key=lambda i: -sims[i])
    print()
    print(f"{'rank':<5}{'similarity':<12}{'match?':<8}{'query'}")
    print("-" * 60)
    for rank, i in enumerate(order, start=1):
        verdict = "YES" if sims[i] >= args.threshold else "no"
        print(f"{rank:<5}{sims[i]:<12.4f}{verdict:<8}{args.queries[i]}")
    print()
    print(f"Reference gallery: {len(args.reference)} image(s)")
    print(f"Threshold: {args.threshold:.4f} (LOOCV F1-optimal default)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
