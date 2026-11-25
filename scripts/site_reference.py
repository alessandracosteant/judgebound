"""Reference values for the site's JavaScript (tests/js/stats.test.mjs), from the Python
implementation: 500 random points per function. Deterministic (seeded).

    uv run python scripts/site_reference.py     # writes tests/js/reference.json
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
from scipy import stats

from judgebound.estimators.bounds import clopper_pearson, hypergeom_upper
from judgebound.sampling import expected_upper_count

OUT = Path(__file__).resolve().parents[1] / "tests/js/reference.json"
POINTS = 500


def prob_below(p: float, n: int, N: int, target: float, alpha: float = 0.05) -> float:
    """P(U < target) for the uniform design, same model and truncation as
    sampling.expected_upper_count (X ~ Hypergeometric(N, pN, n), interpolated in K)."""
    K = min(max(p * N, 0.0), float(N))
    if n == N:
        return float(target > K / N)

    def at(k: int) -> float:
        xs = np.arange(max(0, n - (N - k)), min(k, n) + 1)
        pmf = stats.hypergeom.pmf(xs, N, k, n)
        keep = pmf > 1e-12
        ups = np.array([hypergeom_upper(int(x), n, N, alpha) for x in xs[keep]])
        return float(pmf[keep][ups < target * N].sum())

    k0 = math.floor(K)
    frac = K - k0
    v0 = at(k0)
    return v0 if frac == 0 else (1 - frac) * v0 + frac * at(k0 + 1)


def main() -> None:
    rng = np.random.default_rng(20261125)
    cp, hyp, plan = [], [], []
    for _ in range(POINTS):
        n = int(rng.integers(1, 3000))
        k = (
            int(rng.integers(0, n + 1))
            if rng.random() < 0.5
            else int(rng.integers(0, min(n, 8) + 1))
        )
        a = float(rng.choice([0.05, 0.025, 0.01, 0.0125, 0.1]))
        cp.append(
            {
                "k": k,
                "n": n,
                "alpha": a,
                "upper": clopper_pearson(k, n, alpha_lower=0, alpha_upper=a)[1],
            }
        )
        N = int(rng.integers(20, 3000))
        nn = int(rng.integers(1, N + 1))
        x = (
            int(rng.integers(0, nn + 1))
            if rng.random() < 0.3
            else int(rng.integers(0, min(nn, 10) + 1))
        )
        hyp.append({"x": x, "n": nn, "N": N, "alpha": a, "upper": hypergeom_upper(x, nn, N, a)})
        N2 = int(rng.integers(50, 1500))
        n2 = (
            int(rng.integers(1, N2 + 1))
            if rng.random() < 0.3
            else int(rng.integers(1, min(N2, 400) + 1))
        )
        p = float(rng.choice([rng.uniform(0.001, 0.03), rng.uniform(0.001, 0.25)]))
        t = float(rng.uniform(0.005, 0.2))
        plan.append(
            {
                "p": p,
                "n": n2,
                "N": N2,
                "target": t,
                "eu": expected_upper_count(N2, p * N2, n2, 0.05) / N2,
                "pBelow": prob_below(p, n2, N2, t),
            }
        )
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({"cp": cp, "hypergeom": hyp, "plan": plan}) + "\n")


if __name__ == "__main__":
    main()
