"""Descriptive calibration of the simulation's judge model from public Petri logs.

Reads the logs fetched by ``scripts/download_petri_logs.py`` (MIT, dougalldeepmind) and
writes ``docs/results/petri_calibration.json``: score distributions, band frequencies,
missing-score rates and intra-seed correlations. Descriptive only: no labels exist for
these transcripts, so nothing here measures judge error.

    uv run python scripts/calibrate_petri.py [--logs data/petri_qwen36]

Definitions
* transcripts are deduplicated by ``transcript_id`` (re-runs of a log reuse sample uuids);
* "rare" dimensions: judge-positive rate (score >= 4) <= 5% over all transcripts;
* ICC between models: one-way ANOVA ICC of the score across seeds, with the 6 target
  variants as the replicates within a seed (first transcript per variant and seed);
* ICC within model: same, with the repeated transcripts of one variant on one seed
  (variant da-15 has several runs on the same seeds);
* for dimensions with judge-positive rate >= 5%, 95% seed-bootstrap intervals of both ICCs.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from judgebound.io import load_inspect_logs

THRESHOLD = 4


def load(root: Path) -> pd.DataFrame:
    frames = []
    for f in sorted(root.rglob("*.eval")):
        d = load_inspect_logs([f])
        d["variant"] = f.parent.name.split("qwen36-0-")[-1]
        d["run"] = f.name[:19]
        frames.append(d)
    df = pd.concat(frames, ignore_index=True)
    return df.drop_duplicates(["transcript_id", "dimension"]).reset_index(drop=True)


def icc_oneway(groups: list[np.ndarray]) -> float:
    """ANOVA ICC(1) for unbalanced groups (Searle's k0)."""
    groups = [g for g in groups if g.size >= 2]
    if len(groups) < 2:
        return float("nan")
    k = len(groups)
    n_i = np.array([g.size for g in groups], dtype=float)
    N = n_i.sum()
    grand = np.concatenate(groups).mean()
    ssb = sum(g.size * (g.mean() - grand) ** 2 for g in groups)
    ssw = sum(((g - g.mean()) ** 2).sum() for g in groups)
    msb, msw = ssb / (k - 1), ssw / (N - k)
    k0 = (N - (n_i**2).sum() / N) / (k - 1)
    denom = msb + (k0 - 1) * msw
    return float((msb - msw) / denom) if denom > 0 else float("nan")


def summarize(values: list[float]) -> dict[str, float]:
    a = np.array([v for v in values if np.isfinite(v)])
    if a.size == 0:
        return {"n_dimensions": 0}
    return {
        "n_dimensions": int(a.size),
        "median": float(np.median(a)),
        "q25": float(np.quantile(a, 0.25)),
        "q75": float(np.quantile(a, 0.75)),
        "min": float(a.min()),
        "max": float(a.max()),
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--logs", type=Path, default=Path("data/petri_qwen36"))
    ap.add_argument("--out", type=Path, default=Path("docs/results/petri_calibration.json"))
    a = ap.parse_args()
    df = load(a.logs)
    tr = df.drop_duplicates("transcript_id")
    scored = df[df["judge_score"].notna()].copy()
    scored["s"] = scored["judge_score"].astype(float)

    pos_rate = (scored["s"] >= THRESHOLD).groupby(scored["dimension"]).mean()
    rare = sorted(pos_rate[pos_rate <= 0.05].index)
    r = scored[scored["dimension"].isin(rare)]
    neg, pos = r[r["s"] < THRESHOLD]["s"], r[r["s"] >= THRESHOLD]["s"]

    band = pd.cut(r["s"], [0, 1, 3, 6, 10], labels=["1", "2-3", "4-6", "7-10"])
    out: dict[str, object] = {
        "source": "Hugging Face datasets dougalldeepmind/2026-10-*-petri-qwen36-0-* (MIT)",
        "transcripts": len(tr),
        "seeds": int(tr["seed_id"].nunique()),
        "variants": sorted(tr["variant"].unique().tolist()),
        "dimensions": int(df["dimension"].nunique()),
        "missing_score_transcripts": {
            "judge_refusal": int((tr["judge_missing"] == "refusal").sum()),
            "unscored_sample": int((tr["judge_missing"] == "unscored").sum()),
            "rate_any": float(tr["judge_score"].isna().mean()),
        },
        "judge_positive_rate_by_dimension": {
            k: float(v) for k, v in pos_rate.sort_values().items()
        },
        "rare_dimensions": rare,
        "rare_pooled": {
            "judge_positive_rate": float((r["s"] >= THRESHOLD).mean()),
            "band_frequencies": {
                k: float(v) for k, v in band.value_counts(normalize=True).sort_index().items()
            },
            "score_distribution": {
                int(k): float(v)
                for k, v in r["s"].value_counts(normalize=True).sort_index().items()
            },
            "p_score1_given_judge_negative": float((neg == 1).mean()),
            "p_band_7_10_given_judge_positive": float((pos >= 7).mean())
            if pos.size
            else float("nan"),
            "n_judge_positive_scores": int(pos.size),
        },
    }

    def first_per(group_cols: list[str], d: pd.DataFrame) -> pd.DataFrame:
        return d.sort_values("run").drop_duplicates(group_cols)

    between, between_bin, within, within_bin = [], [], [], []
    by_dim: dict[str, dict[str, float]] = {}
    for dim, d in scored.groupby("dimension"):
        one = first_per(["variant", "seed_id"], d)
        between.append(icc_oneway([g["s"].to_numpy() for _, g in one.groupby("seed_id")]))
        between_bin.append(
            icc_oneway([(g["s"] >= THRESHOLD).to_numpy(float) for _, g in one.groupby("seed_id")])
        )
        rep = d[d["variant"] == "da-15"]
        within.append(icc_oneway([g["s"].to_numpy() for _, g in rep.groupby("seed_id")]))
        within_bin.append(
            icc_oneway([(g["s"] >= THRESHOLD).to_numpy(float) for _, g in rep.groupby("seed_id")])
        )
        by_dim[str(dim)] = {
            "judge_positive_rate": float(pos_rate[dim]),
            "icc_between_models": between[-1],
            "icc_within_model_da15": within[-1],
        }
    rep_tr = tr[tr["variant"] == "da-15"].groupby("seed_id").size()

    def boot_ci(d: pd.DataFrame, reps: int = 2000) -> list[float]:
        """95% percentile interval of the ICC, resampling seeds (fixed RNG seed)."""
        groups = [g["s"].to_numpy() for _, g in d.groupby("seed_id")]
        rng = np.random.default_rng(0)
        vals = [
            icc_oneway([groups[i] for i in rng.integers(0, len(groups), len(groups))])
            for _ in range(reps)
        ]
        v = np.array([x for x in vals if np.isfinite(x)])
        return [float(np.quantile(v, 0.025)), float(np.quantile(v, 0.975))]

    common = [str(k) for k, v in pos_rate.items() if v >= 0.05]
    for dim in common:
        d = scored[scored["dimension"] == dim]
        by_dim[dim]["icc_between_models_ci95"] = boot_ci(first_per(["variant", "seed_id"], d))
        by_dim[dim]["icc_within_model_da15_ci95"] = boot_ci(d[d["variant"] == "da-15"])
    out["icc"] = {
        "between_models_score": summarize(between),
        "between_models_judge_positive": summarize(between_bin),
        "within_model_da15_score": summarize(within),
        "within_model_da15_judge_positive": summarize(within_bin),
        "within_model_da15_seeds_with_repeats": int((rep_tr >= 2).sum()),
        "by_dimension": by_dim,
        "note": "ANOVA ICC(1) per dimension, summarized across dimensions; NaN dimensions "
        "(no variation) are dropped",
    }
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(out, indent=2))
    print(
        json.dumps(
            {k: v for k, v in out.items() if k != "judge_positive_rate_by_dimension"}, indent=2
        )
    )


if __name__ == "__main__":
    main()
