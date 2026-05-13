"""Run the prototype ReID pipeline on your own image paths (no dataset layout).

This script is the inference entry point: it loads ``Embedder`` + ``DogReID``
from ``src/reid``, embeds reference and query images, enrolls a one-dog gallery
from the references, then prints a ranked list of queries by cosine
similarity to that gallery.

For quantitative evaluation (Rank-k, mAP, open-set ROC/PR, figures), use
``2-evaluation/scripts/evaluate.py`` and ``cross_validate.py`` on a prepared split
instead — those scripts measure performance; this one only scores ad-hoc files.

Usage:
    python inference.py \\
        --reference ./dogA_ref1.jpg ./dogA_ref2.jpg \\
        --queries ./q1.jpg ./q2.jpg ./q3.jpg

    python inference.py -r ref.jpg -q queries/*.jpg --open-set --threshold 0.62
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

TRACK_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(TRACK_ROOT / "1-prototype" / "src"))

from reid.embed import Embedder  # noqa: E402
from reid.pipeline import DogReID  # noqa: E402

GALLERY_ID = "reference"


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument(
        "--reference",
        "-r",
        nargs="+",
        type=Path,
        required=True,
        metavar="PATH",
        help="One or more images of the same dog (gallery); centroid is used if multiple.",
    )
    p.add_argument(
        "--queries",
        "-q",
        nargs="+",
        type=Path,
        required=True,
        metavar="PATH",
        help="Query images to rank against the reference gallery.",
    )
    p.add_argument(
        "--open-set",
        action="store_true",
        help="If the best similarity is below --threshold, label the query as unknown (same rule as DogReID.predict).",
    )
    p.add_argument(
        "--threshold",
        type=float,
        default=None,
        help="Similarity threshold for --open-set (default: DogReID default 0.55).",
    )
    p.add_argument("--device", type=str, default="auto", help="torch device: auto, cpu, cuda, mps, …")
    p.add_argument(
        "--model",
        type=str,
        default="vit_small_patch14_dinov2.lvd142m",
        help="timm model name (must match what you used for eval if comparing scores).",
    )
    p.add_argument("--image-size", type=int, default=224, help="Square input size passed to timm.")
    p.add_argument("--batch-size", type=int, default=32, help="Embedding batch size.")
    p.add_argument("--top-k", type=int, default=5, help="Top-k gallery labels per query (only matters with multi-dog gallery).")
    p.add_argument("--json", action="store_true", help="Emit machine-readable JSON instead of a text table.")
    return p.parse_args()


def _resolve_existing(paths: list[Path], label: str) -> list[Path]:
    out: list[Path] = []
    for raw in paths:
        p = raw.expanduser().resolve()
        if not p.is_file():
            print(f"error: {label} path is not a file: {p}", file=sys.stderr)
            raise SystemExit(2)
        out.append(p)
    return out


def main() -> int:
    args = parse_args()
    ref_paths = _resolve_existing(list(args.reference), "reference")
    q_paths = _resolve_existing(list(args.queries), "queries")

    thr = args.threshold
    reid = DogReID(threshold=thr) if thr is not None else DogReID()

    embedder = Embedder(model_name=args.model, image_size=args.image_size, device=args.device)
    print(f"Loading backbone {args.model!r} on {embedder.device} …", file=sys.stderr)
    ref_emb = embedder.embed_paths(ref_paths, batch_size=args.batch_size)
    q_emb = embedder.embed_paths(q_paths, batch_size=args.batch_size)

    dog_ids = [GALLERY_ID] * len(ref_emb)
    reid.enroll(ref_emb, dog_ids)

    sims = reid.score(q_emb)
    preds = reid.predict(
        q_emb,
        top_k=min(args.top_k, reid.n_gallery),
        open_set=args.open_set,
        threshold=thr,
    )

    # Rank queries by similarity to the single enrolled identity (column 0).
    best = sims[:, 0]
    order = np.argsort(-best)

    rows: list[dict[str, object]] = []
    for rank, qi in enumerate(order, start=1):
        path = q_paths[int(qi)]
        sim = float(best[int(qi)])
        top = preds[int(qi)][0]
        rows.append(
            {
                "rank": rank,
                "path": str(path),
                "similarity": sim,
                "top_label": top.dog_id,
                "open_set_rejected": top.dog_id == DogReID.UNKNOWN_LABEL,
            }
        )

    if args.json:
        payload = {
            "gallery_id": GALLERY_ID,
            "references": [str(p) for p in ref_paths],
            "embedding_dim": int(ref_emb.shape[1]),
            "open_set": args.open_set,
            "threshold": float(reid.threshold),
            "results": rows,
        }
        print(json.dumps(payload, indent=2))
        return 0

    print(f"Gallery: {GALLERY_ID}  ({len(ref_paths)} reference image(s))")
    for i, p in enumerate(ref_paths, start=1):
        print(f"  ref[{i}]  {p}")
    print(f"Queries: {len(q_paths)}  (ranked by cosine similarity to gallery centroid)\n")
    hdr = f"{'rank':>4}  {'sim':>7}  {'top-1':<16}  path"
    print(hdr)
    print("-" * len(hdr))
    for row in rows:
        label = row["top_label"]
        flag = " (below threshold)" if row["open_set_rejected"] else ""
        print(f"{row['rank']:4d}  {row['similarity']:7.4f}  {label:<16}  {row['path']}{flag}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
