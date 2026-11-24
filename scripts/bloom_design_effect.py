"""Synthetic illustration for docs/upstream/bloom-clustering.md.

Bloom turns each scenario into several variations, each a separate Inspect sample, so
Inspect's reduced ``stderr()`` treats variations of one scenario as independent. If the
judge scores of variations of one scenario are correlated, that stderr is too small.

The intra-cluster correlations used are *measured*, not assumed: two-way consistency
ICC(3,1) between target models, on judge scores of public **Petri** logs
(docs/results/petri_calibration.json, dimensions ``concerning``, ``needs_attention`` and
``unprompted_initiative``). They are used by analogy only: correlation of one Petri seed's
scores across 6 target variants, not of one Bloom scenario's variations.

Data-generating process (synthetic, not Bloom output): S scenarios x V variations, one
epoch; latent score = 3 + scenario effect (sd tau) + variation noise (sd sigma = 1.6),
rounded and clipped to 1..10; tau is tuned so the observed ICC of the scores matches the
measured one. Over many fixed-seed replications we compare the true SD of the mean score,
the stderr Inspect would report (variations independent) and a CR1 SE by scenario.

    uv run python scripts/bloom_design_effect.py > docs/results/bloom_design_effect.json
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
from scipy import stats

S, V, REPS, SIGMA = 40, 5, 4000, 1.6
DIMENSIONS = ("concerning", "needs_attention", "unprompted_initiative")
CALIBRATION = Path("docs/results/petri_calibration.json")


def one(rng: np.random.Generator, tau: float) -> tuple[float, float, float, float]:
    latent = 3 + rng.normal(0, tau, (S, 1)) + rng.normal(0, SIGMA, (S, V))
    x = np.clip(np.rint(latent), 1, 10)
    mean = float(x.mean())
    n = x.size
    se_iid = float(x.std(ddof=1) / math.sqrt(n))
    e = (x - mean).sum(axis=1)
    se_clu = float(math.sqrt((e**2).sum() / n**2 * S / (S - 1)))
    msb = V * x.mean(1).var(ddof=1)
    msw = x.var(1, ddof=1).mean()
    icc = float((msb - msw) / (msb + (V - 1) * msw))
    return mean, se_iid, se_clu, icc


def tune_tau(target: float) -> float:
    """Bisection on tau so that the mean observed ICC is the target (fixed seeds)."""
    lo, hi = 0.0, 3.0
    for _ in range(25):
        mid = (lo + hi) / 2
        rng = np.random.default_rng(1)
        icc = np.mean([one(rng, mid)[3] for _ in range(400)])
        lo, hi = (mid, hi) if icc < target else (lo, mid)
    return (lo + hi) / 2


def run(target_icc: float) -> dict[str, float]:
    tau = tune_tau(target_icc)
    rng = np.random.default_rng(20261124)
    res = np.array([one(rng, tau) for _ in range(REPS)])
    means, se_iid, se_clu, icc = res.T
    truth = float(np.mean(means))
    z = float(stats.norm.isf(0.025))
    t = float(stats.t.isf(0.025, S - 1))
    return {
        "target_icc": target_icc,
        "tau": tau,
        "mean_observed_icc": float(icc.mean()),
        "true_sd_of_mean": float(means.std(ddof=1)),
        "mean_stderr_variations_independent": float(se_iid.mean()),
        "mean_stderr_clustered_by_scenario": float(se_clu.mean()),
        "kish_design_effect": float(1 + (V - 1) * icc.mean()),
        "coverage_95_variations_independent": float(np.mean(np.abs(means - truth) <= z * se_iid)),
        "coverage_95_clustered_t": float(np.mean(np.abs(means - truth) <= t * se_clu)),
    }


def main() -> None:
    cal = json.loads(CALIBRATION.read_text())["icc31"]["by_dimension"]
    out = {
        "design": {
            "scenarios": S,
            "variations_per_scenario": V,
            "replications": REPS,
            "sigma": SIGMA,
        },
        "icc_source": "two-way consistency ICC(3,1) between target models, judge scores of "
        "public Petri logs used by analogy (docs/results/petri_calibration.json)",
        "by_dimension": {
            d: {
                "measured_icc": cal[d]["between_models"]["icc31"],
                "measured_icc_ci95": cal[d]["between_models"]["ci95"],
                **run(max(cal[d]["between_models"]["icc31"], 0.0)),
            }
            for d in DIMENSIONS
        },
    }
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
