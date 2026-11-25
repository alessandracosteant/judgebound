"""Extend design.json to a seeded permutation of all N transcripts (mini-validation).

The first n rows stay exactly the design sample drawn by ``suggest-labels`` (role
"design"). The remaining N - n transcripts are appended in a random order from a separate
seeded stream (role "validation"): they exist only to complete a census against which the
E1 bounds of the first n can be checked. Labels are given in this order; stopping early
(fatigue) keeps every prefix a uniform random sample, because the order was fixed before
any label.

    uv run python extend_design.py --logs ../../data/petri_qwen36/2026-10-08-petri-qwen36-0-plain
"""

from __future__ import annotations

import argparse
import hashlib
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from judgebound.api import design_dimensions, load
from judgebound.sampling import load_design, save_design

SEED = 20261125
STREAM = 1  # the validation order uses SeedSequence([SEED, STREAM]), not the design's stream


def extend(
    meta: dict[str, Any], sample: pd.DataFrame, info: pd.DataFrame, seed: int = SEED
) -> tuple[dict[str, Any], pd.DataFrame]:
    """``info``: one row per transcript with log_path, sample_id, epoch, seed_id."""
    if "role" in sample.columns:
        return meta, sample  # already extended
    design = sample.sort_values("order").assign(role="design")
    n = len(design)
    pop = pd.DataFrame(meta["population"])
    rest = pop[~pop["transcript_id"].isin(design["transcript_id"])].reset_index(drop=True)
    rest = rest.iloc[np.random.default_rng([seed, STREAM]).permutation(len(rest))]
    rest = rest.reset_index(drop=True).merge(info, on="transcript_id", how="left")
    rest = rest.assign(
        order=np.arange(n + 1, n + len(rest) + 1),
        N_h=len(pop),
        n_h=len(rest),
        inclusion_prob=1.0,
        role="validation",
    )
    out = pd.concat([design, rest[design.columns]], ignore_index=True)
    meta = {
        **meta,
        "validation": {
            "seed": [seed, STREAM],
            "n_design": n,
            "n_total": len(out),
            "note": "rows after n_design complete a census for validation only",
        },
    }
    return meta, out


def order_hash(sample: pd.DataFrame) -> str:
    ids = ",".join(sample.sort_values("order")["transcript_id"].astype(str))
    return hashlib.sha256(ids.encode()).hexdigest()[:16]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--logs", type=Path, required=True)
    ap.add_argument("--design", type=Path, default=Path("design.json"))
    a = ap.parse_args()
    meta, sample = load_design(a.design)
    df = load([a.logs], design_dimensions(meta))
    info = df.drop_duplicates("transcript_id")[
        ["transcript_id", "log_path", "sample_id", "epoch", "seed_id"]
    ]
    first = order_hash(sample)
    meta, ext = extend(meta, sample, info)
    save_design(a.design, ext, meta)
    print(f"design sample (first {meta['validation']['n_design']}): {first}")
    print(f"full order ({len(ext)}): {order_hash(ext)}")


if __name__ == "__main__":
    main()
