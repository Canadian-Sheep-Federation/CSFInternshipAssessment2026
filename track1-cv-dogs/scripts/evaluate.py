"""End-to-end evaluation: closed-set retrieval + open-set ROC/PR + figures.

Reads the cached embeddings from results/embeddings/{gallery,query,unknown}.npz,
enrols the gallery, scores every query, prints all metrics, writes them
to results/metrics.json, and saves figures under results/figures/.

Usage:
    python scripts/evaluate.py
    python scripts/evaluate.py --embeddings results/sample-embeddings --data data/sample
    python scripts/evaluate.py --threshold 0.65
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from reid.data import load_split  # noqa: E402
from reid.metrics import closed_set_metrics, confusion_at_threshold, open_set_metrics  # noqa: E402
from reid.pipeline import DogReID  # noqa: E402
from reid.viz import plot_retrieval_examples, plot_roc_pr, plot_similarity_histogram  # noqa: E402

DEFAULT_EMB = REPO_ROOT / "results" / "embeddings"
DEFAULT_DATA = REPO_ROOT / "data" / "processed"
DEFAULT_RESULTS = REPO_ROOT / "results"


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--embeddings", type=Path, default=DEFAULT_EMB, help="Directory of cached .npz embeddings")
    p.add_argument("--data", type=Path, default=DEFAULT_DATA, help="Processed data root (for retrieval figures)")
    p.add_argument("--results", type=Path, default=DEFAULT_RESULTS, help="Where to write metrics.json + figures/")
    p.add_argument("--threshold", type=float, default=None, help="Override the F1-optimal threshold for the reported operating point")
    p.add_argument("--n-examples", type=int, default=4, help="How many success + failure retrieval examples to plot")
    return p.parse_args()


def load_split_npz(path: Path) -> tuple[np.ndarray, list[str], list[str]]:
    if not path.exists():
        sys.exit(f"Missing {path}. Run scripts/embed_dataset.py first.")
    data = np.load(path, allow_pickle=False)
    return data["embeddings"], list(data["dog_ids"]), list(data["paths"])


def main() -> int:
    args = parse_args()

    g_emb, g_ids, _g_paths = load_split_npz(args.embeddings / "gallery.npz")
    q_emb, q_ids, q_paths = load_split_npz(args.embeddings / "query.npz")
    u_emb, _u_ids, _u_paths = load_split_npz(args.embeddings / "unknown.npz")

    print(f"Loaded {len(g_emb)} gallery / {len(q_emb)} known query / {len(u_emb)} unknown query embeddings.")
    print(f"Embedding dim = {g_emb.shape[1]}")

    reid = DogReID(threshold=args.threshold or 0.5)
    reid.enroll(g_emb, g_ids)
    print(f"Enrolled {reid.n_gallery} unique dogs.")

    # ---- Closed-set: known queries only --------------------------------
    sims_known = reid.score(q_emb)
    closed = closed_set_metrics(sims_known, reid.gallery_ids, q_ids)
    print("\n[closed-set]  (known queries only)")
    print(f"  n_queries = {closed.n_queries}")
    print(f"  Rank-1    = {closed.rank1:.1%}")
    print(f"  Rank-5    = {closed.rank5:.1%}")
    print(f"  mAP       = {closed.map_:.3f}")

    # ---- Open-set: known queries + 'unknown' queries ------------------
    sims_unknown = reid.score(u_emb)
    sims_all = np.concatenate([sims_known, sims_unknown], axis=0)
    labels_all = list(q_ids) + [DogReID.UNKNOWN_LABEL] * len(u_emb)
    openset = open_set_metrics(sims_all, labels_all)
    threshold = args.threshold if args.threshold is not None else openset.best_threshold

    print("\n[open-set]    (known + held-out unknown queries)")
    print(f"  ROC AUC                = {openset.roc_auc:.3f}")
    print(f"  PR  AUC                = {openset.pr_auc:.3f}")
    print(f"  F1-opt threshold       = {openset.best_threshold:.3f}  (F1 = {openset.best_f1:.3f})")
    if args.threshold is not None:
        print(f"  Reporting at user-supplied threshold = {threshold:.3f}")

    cm = confusion_at_threshold(sims_all, labels_all, threshold)
    n_known = cm["tp"] + cm["fn"]
    n_unknown = cm["fp"] + cm["tn"]
    tpr = cm["tp"] / n_known if n_known else 0.0
    fpr = cm["fp"] / n_unknown if n_unknown else 0.0
    print(f"  @ thr={threshold:.3f}:")
    print(f"    TP (known accepted)   = {cm['tp']:>3}/{n_known}  ({tpr:.1%} of known)")
    print(f"    FP (unknown admitted) = {cm['fp']:>3}/{n_unknown}  ({fpr:.1%} of unknown)")
    print(f"    TN (unknown rejected) = {cm['tn']:>3}/{n_unknown}")
    print(f"    FN (known rejected)   = {cm['fn']:>3}/{n_known}")

    # ---- Write metrics_fold0.json -------------------------------------
    # NB: this is the single-fold (one arbitrary reference per dog) view,
    # named to make the contrast with cv_metrics.json explicit.
    metrics_path = args.results / "metrics_fold0.json"
    metrics_path.parent.mkdir(parents=True, exist_ok=True)
    metrics_path.write_text(
        json.dumps(
            {
                "n_gallery_dogs": reid.n_gallery,
                "n_known_queries": closed.n_queries,
                "n_unknown_queries": len(u_emb),
                "embedding_dim": int(g_emb.shape[1]),
                "closed_set": {
                    "rank1": closed.rank1,
                    "rank5": closed.rank5,
                    "map": closed.map_,
                },
                "open_set": {
                    "roc_auc": openset.roc_auc,
                    "pr_auc": openset.pr_auc,
                    "f1_best": openset.best_f1,
                    "threshold_f1_optimal": openset.best_threshold,
                    "threshold_used": threshold,
                    "confusion": cm,
                },
            },
            indent=2,
        )
    )
    print(f"\nWrote {metrics_path.relative_to(REPO_ROOT)}")

    # ---- Figures -------------------------------------------------------
    figdir = args.results / "figures"

    plot_roc_pr(
        openset.fpr,
        openset.tpr,
        openset.precision,
        openset.recall,
        openset.roc_auc,
        openset.pr_auc,
        figdir / "openset_roc_pr.png",
    )

    plot_similarity_histogram(
        known_best_sim=sims_known.max(axis=1),
        unknown_best_sim=sims_unknown.max(axis=1),
        best_threshold=openset.best_threshold,
        out_path=figdir / "openset_similarity_hist.png",
    )

    # Retrieval examples: pick the easiest successes and the worst failures.
    rng = np.random.default_rng(42)
    gallery_records = load_split(args.data, "gallery")
    if gallery_records:
        gallery_path_by_id = {r.dog_id: r.path for r in gallery_records}
        query_records = load_split(args.data, "query")
        assert len(query_records) == len(q_emb)

        ranks = closed.per_query_rank
        n = min(args.n_examples, len(query_records))

        succ_candidates = [i for i, r in enumerate(ranks) if r == 1]
        fail_candidates = [i for i, r in enumerate(ranks) if r > 1]

        succ_pick = (
            rng.choice(succ_candidates, size=min(n, len(succ_candidates)), replace=False).tolist()
            if succ_candidates
            else []
        )
        # For failures, prefer the WORST (highest rank) so we see real problem cases.
        fail_pick = sorted(fail_candidates, key=lambda i: -ranks[i])[:n]

        if succ_pick:
            plot_retrieval_examples(
                query_paths=[query_records[i].path for i in succ_pick],
                query_ids=[query_records[i].dog_id for i in succ_pick],
                gallery_paths_by_id=gallery_path_by_id,
                sims=sims_known[succ_pick],
                gallery_ids=reid.gallery_ids,
                out_path=figdir / "retrieval_successes.png",
                title="Successes (Rank-1 correct)",
            )
        if fail_pick:
            plot_retrieval_examples(
                query_paths=[query_records[i].path for i in fail_pick],
                query_ids=[query_records[i].dog_id for i in fail_pick],
                gallery_paths_by_id=gallery_path_by_id,
                sims=sims_known[fail_pick],
                gallery_ids=reid.gallery_ids,
                out_path=figdir / "retrieval_failures.png",
                title="Failures (true match NOT at rank 1)",
            )

    print(f"Figures written under {figdir.relative_to(REPO_ROOT)}/")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
