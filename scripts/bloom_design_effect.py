"""Synthetic illustration for docs/upstream/bloom-clustering.md.

Bloom turns each scenario into several variations, each a separate Inspect sample, so
Inspect's reduced ``stderr()`` treats variations of one scenario as independent. If the
judge scores of variations of one scenario are correlated, that stderr is too small.

Data-generating process (synthetic, not Bloom output): S scenarios x V variations, one
epoch; latent score = 3 + scenario effect (sd tau) + variation noise (sd sigma), rounded and
clipped to 1..10. Compared, over many replications with fixed seeds:
the true sampling SD of the mean score, the stderr Inspect would report (variations as
independent), and a cluster-robust (CR1) SE by scenario.

    uv run python scripts/bloom_design_effect.py > docs/results/bloom_design_effect.json
"""

from __future__ import annotations

import json
import math

import numpy as np
from scipy import stats

S, V, REPS = 40, 5, 4000
TAU, SIGMA = 1.2, 1.6  # latent ICC = tau^2 / (tau^2 + sigma^2) = 0.36


def one(rng: np.random.Generator) -> tuple[float, float, float, float]:
    latent = 3 + rng.normal(0, TAU, (S, 1)) + rng.normal(0, SIGMA, (S, V))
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


def main() -> None:
    rng = np.random.default_rng(20261124)
    res = np.array([one(rng) for _ in range(REPS)])
    means, se_iid, se_clu, icc = res.T
    truth = float(np.mean(means))  # Monte Carlo estimate of E[mean]
    z = float(stats.norm.isf(0.025))
    t = float(stats.t.isf(0.025, S - 1))
    out = {
        "design": {
            "scenarios": S,
            "variations_per_scenario": V,
            "replications": REPS,
            "tau": TAU,
            "sigma": SIGMA,
        },
        "true_sd_of_mean": float(means.std(ddof=1)),
        "mean_stderr_variations_independent": float(se_iid.mean()),
        "mean_stderr_clustered_by_scenario": float(se_clu.mean()),
        "mean_observed_icc": float(icc.mean()),
        "kish_design_effect_1_plus_(V-1)icc": float(1 + (V - 1) * icc.mean()),
        "observed_variance_ratio_clustered_over_iid": float(
            (se_clu**2).mean() / (se_iid**2).mean()
        ),
        "coverage_95_variations_independent": float(np.mean(np.abs(means - truth) <= z * se_iid)),
        "coverage_95_clustered_t": float(np.mean(np.abs(means - truth) <= t * se_clu)),
    }
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
