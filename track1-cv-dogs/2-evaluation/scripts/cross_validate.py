"""Leave-one-shot-out cross-validated evaluation.

Reads the same cached embeddings as ``evaluate.py`` and treats every shot
of every known dog as a potential gallery reference exactly once. With
the default split (4 shots per known dog) this is 4 folds. Per fold we
run the full closed-set + open-set evaluation, then summarise across
folds with mean and std.

The unknown pool is fixed across folds -- this experiment measures
reference-pick variance, not open-set-membership variance.

Usage:
    python scripts/cross_validate.py
    python scripts/cross_validate.py --embeddings results/sample-embeddings

Writes:
    results/cv_metrics.json   # mean/std/min/max + per-fold values
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "1-prototype" / "src"))

from reid.cv import Fold, leave_one_shot_out_folds, pool_known_shots, summarise  # noqa: E402
from reid.metrics import closed_set_metrics, confusion_at_threshold, open_set_metrics  # noqa: E402
from reid.pipeline import DogReID  # noqa: E402

DEFAULT_EMB = REPO_ROOT / "2-evaluation" / "results" / "embeddings"
DEFAULT_RESULTS = REPO_ROOT / "2-evaluation" / "results"


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--embeddings", type=Path, default=DEFAULT_EMB, help="Directory of cached .npz embeddings")
    p.add_argument("--results", type=Path, default=DEFAULT_RESULTS, help="Where to write cv_metrics.json")
    return p.parse_args()


def load_split_npz(path: Path) -> tuple[np.ndarray, list[str], list[str]]:
    if not path.exists():
        sys.exit(f"Missing {path}. Run scripts/embed_dataset.py first.")
    data = np.load(path, allow_pickle=False)
    return data["embeddings"], list(data["dog_ids"]), list(data["paths"])


def evaluate_fold(
    fold: Fold,
    pool_emb: np.ndarray,
    u_emb: np.ndarray,
    n_unknown: int,
) -> dict[str, float]:
    """Run closed-set + open-set metrics on a single fold."""
    reid = DogReID()
    reid.enroll(pool_emb[fold.gallery_rows], fold.gallery_dog_ids)

    # Closed-set on the rotated query shots of known dogs.
    sims_known = reid.score(pool_emb[fold.query_rows])
    closed = closed_set_metrics(sims_known, reid.gallery_ids, fold.query_dog_ids)

    # Open-set: known queries + the fixed unknown pool.
    sims_unknown = reid.score(u_emb)
    sims_all = np.concatenate([sims_known, sims_unknown], axis=0)
    labels_all = list(fold.query_dog_ids) + [DogReID.UNKNOWN_LABEL] * n_unknown
    openset = open_set_metrics(sims_all, labels_all)

    cm = confusion_at_threshold(sims_all, labels_all, openset.best_threshold)
    n_known = cm["tp"] + cm["fn"]
    n_unknown_q = cm["fp"] + cm["tn"]
    tpr = cm["tp"] / n_known if n_known else 0.0
    fpr = cm["fp"] / n_unknown_q if n_unknown_q else 0.0

    return {
        "rank1": closed.rank1,
        "rank5": closed.rank5,
        "map": closed.map_,
        "roc_auc": openset.roc_auc,
        "pr_auc": openset.pr_auc,
        "f1_best": openset.best_f1,
        "threshold_f1_optimal": openset.best_threshold,
        "tpr_at_f1opt": tpr,
        "fpr_at_f1opt": fpr,
    }


def main() -> int:
    args = parse_args()

    g_emb, g_ids, g_paths = load_split_npz(args.embeddings / "gallery.npz")
    q_emb, q_ids, q_paths = load_split_npz(args.embeddings / "query.npz")
    u_emb, _u_ids, _u_paths = load_split_npz(args.embeddings / "unknown.npz")

    pool = pool_known_shots(g_emb, g_ids, g_paths, q_emb, q_ids, q_paths)
    print(
        f"Pooled {pool.embeddings.shape[0]} known shots across {len(pool.dog_to_indices)} dogs "
        f"({pool.n_folds} shots/dog -> {pool.n_folds} folds).",
        flush=True,
    )
    print(f"Open-set pool: {len(u_emb)} queries from held-out dogs (fixed across folds).")

    per_fold: list[dict[str, float]] = []
    for fold in leave_one_shot_out_folds(pool):
        m = evaluate_fold(fold, pool.embeddings, u_emb, n_unknown=len(u_emb))
        per_fold.append(m)
        print(
            f"  fold {fold.fold_idx}: "
            f"rank1={m['rank1']:.3f}  rank5={m['rank5']:.3f}  mAP={m['map']:.3f}  "
            f"ROC_AUC={m['roc_auc']:.3f}  PR_AUC={m['pr_auc']:.3f}  "
            f"F1*={m['f1_best']:.3f} @thr={m['threshold_f1_optimal']:.3f}"
        )

    summary = summarise(per_fold)

    print("\n--- mean +/- std across folds ---")
    for key in ("rank1", "rank5", "map", "roc_auc", "pr_auc", "f1_best", "threshold_f1_optimal"):
        s = summary[key]
        print(f"  {key:<22}  {s['mean']:.3f} +/- {s['std']:.3f}   (min={s['min']:.3f}, max={s['max']:.3f})")

    out_path = args.results / "cv_metrics.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(
        json.dumps(
            {
                "n_gallery_dogs": len(pool.dog_to_indices),
                "n_unknown_queries": int(len(u_emb)),
                "n_folds": pool.n_folds,
                "shots_per_dog": pool.n_folds,
                "summary": summary,
                "per_fold": per_fold,
            },
            indent=2,
        )
    )
    print(f"\nWrote {out_path.relative_to(REPO_ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
