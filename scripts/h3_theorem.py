"""H3 (uniform Clopper-Pearson without FPC, estimand E2): exact checks of the lemma and
its corollary (docs/math.md §10). Post hoc, requested after the Phase 2 results.

Setting: S seeds with fixed rates p_s, m transcripts each (balanced, N = S*m), every
transcript Y ~ Bernoulli(p_s) independently, n transcripts labeled uniformly without
replacement; K = labeled positives; target p̄ = mean(p_s).

Lemma: E[z^K] <= (1 - (1-z) p̄)^n for every z in [0, 1].
Corollary: if P_Bin(n, p̄)(X <= 1) >= alpha, CP fails only at K = 0, so
P(failure) = P(K = 0) <= (1 - p̄)^n = P_Bin(failure) < alpha.

Exact check (no simulation): two-level configurations, j seeds at p_h and S - j at p_l.
The number H of labeled transcripts from the high seeds is Hypergeometric(N, j*m, n) and,
given H = h, K = Bin(h, p_h) + Bin(n - h, p_l), so P(K <= k) is a finite sum. For every
configuration with a non-vacuous failure set (k* >= 0) we compare P(failure) with the
binomial value P_Bin(n, p̄)(X <= k*); k* >= 1 is included (outside the corollary).

    uv run python scripts/h3_theorem.py            # writes docs/results/phase2/h3_theorem.*
"""

from __future__ import annotations

import itertools
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import optimize, stats

ALPHA = 0.05
S, M = 173, 5
OUT = Path("docs/results/phase2")

GRID_J = (1, 2, 3, 5, 8, 13, 20, 35, 50, 85, 120, 170)
GRID_PL = (0.0, 0.001, 0.003)
GRID_PH = (0.005, 0.01, 0.02, 0.03, 0.05, 0.1, 0.2, 0.3, 0.5, 0.7, 0.9, 1.0)
GRID_N = (10, 25, 50, 75, 100, 150, 200, 250, 300, 350, 400, 472, 500, 600, 700, 800, 865)


def k_star(n: int, pbar: float, alpha: float = ALPHA) -> int:
    """Largest k with P_Bin(n, pbar)(X <= k) < alpha, or -1 (CP can never fail).

    The one-sided CP upper bound U(k) solves P_Bin(n, U)(X <= k) = alpha and the cdf is
    decreasing in the rate, so U(k) < pbar  <=>  P_Bin(n, pbar)(X <= k) < alpha.
    """
    cdf = stats.binom.cdf(np.arange(n + 1), n, pbar)
    below = np.flatnonzero(cdf < alpha)
    return int(below[-1]) if below.size else -1


def _h_pmf(n: int, j: int, s: int = S, m: int = M) -> tuple[np.ndarray, np.ndarray]:
    N, high = s * m, j * m
    h = np.arange(max(0, n - (N - high)), min(n, high) + 1)
    return h, stats.hypergeom.pmf(h, N, high, n)


def two_level_cdf(k: int, n: int, j: int, p_h: float, p_l: float, s: int = S, m: int = M) -> float:
    """Exact P(K <= k) for the two-level configuration."""
    if k < 0:
        return 0.0
    h, w = _h_pmf(n, j, s, m)
    a = np.arange(k + 1)[:, None]
    inner = stats.binom.pmf(a, h[None, :], p_h) * stats.binom.cdf(k - a, n - h[None, :], p_l)
    return float(np.clip((w * inner.sum(axis=0)).sum(), 0.0, 1.0))


def two_level_pgf(
    z: float, n: int, j: int, p_h: float, p_l: float, s: int = S, m: int = M
) -> float:
    """Exact E[z^K] for the two-level configuration."""
    h, w = _h_pmf(n, j, s, m)
    return float((w * (1 - (1 - z) * p_h) ** h * (1 - (1 - z) * p_l) ** (n - h)).sum())


def lambda_star(alpha: float = ALPHA) -> float:
    """Poisson limit of the corollary's condition: e^-l (1 + l) = alpha."""
    return float(optimize.brentq(lambda x: math.exp(-x) * (1 + x) - alpha, 0.1, 20))


def n_max_corollary(p: float, alpha: float = ALPHA) -> int:
    """Largest n with P_Bin(n, p)(X <= 1) >= alpha."""
    n = 1
    while stats.binom.cdf(1, n + 1, p) >= alpha:
        n += 1
    return n


def two_type_coverage(N: int, M_A: int, n: int, p_a: float, p_b: float, pbar: float) -> float:
    """Exact E2 coverage of CP without FPC when M_A of N transcripts come from seeds with
    rate p_a and the rest from seeds with rate p_b; the target is the seed mean pbar."""
    k = k_star(n, pbar)
    if k < 0:
        return 1.0
    h = np.arange(max(0, n - (N - M_A)), min(n, M_A) + 1)
    w = stats.hypergeom.pmf(h, N, M_A, n)
    a = np.arange(k + 1)[:, None]
    p_fail = (w * (stats.binom.pmf(a, h, p_a) * stats.binom.cdf(k - a, n - h, p_b)).sum(0)).sum()
    return float(1 - p_fail)


def truncate_example() -> dict[str, float]:
    """8 seeds with p_s = 0.5 kept 1 transcript, 32 seeds with p_s = 0 kept 5 (S = 40):
    p̄ = 0.1, transcript mean 4/168. n = 30 labels, without and with --balance truncate."""
    j, s, p_a, n = 8, 40, 0.5, 30
    pbar = j * p_a / s
    return {
        "seeds": s,
        "high_seeds": j,
        "p_high": p_a,
        "n": n,
        "pbar": pbar,
        "coverage_without_truncate": two_type_coverage(j + (s - j) * 5, j, n, p_a, 0.0, pbar),
        "coverage_with_truncate": two_type_coverage(s, j, n, p_a, 0.0, pbar),
    }


def check_grid() -> pd.DataFrame:
    rows = []
    zs = np.linspace(0, 1, 21)
    for j, p_l, p_h, n in itertools.product(GRID_J, GRID_PL, GRID_PH, GRID_N):
        if p_h <= p_l:
            continue
        pbar = (j * p_h + (S - j) * p_l) / S
        ks = k_star(n, pbar)
        pgf_gap = max(two_level_pgf(z, n, j, p_h, p_l) - (1 - (1 - z) * pbar) ** n for z in zs)
        row = {
            "j": j,
            "p_l": p_l,
            "p_h": p_h,
            "n": n,
            "pbar": pbar,
            "n_pbar": n * pbar,
            "k_star": ks,
            "lemma_max_gap": pgf_gap,
        }
        if ks >= 0:
            p_fail = two_level_cdf(ks, n, j, p_h, p_l)
            p_bin = float(stats.binom.cdf(ks, n, pbar))
            row |= {"p_fail": p_fail, "p_fail_binomial": p_bin, "ratio": p_fail / p_bin}
        rows.append(row)
    return pd.DataFrame(rows)


def main() -> None:
    df = check_grid()
    nv = df[df["k_star"] >= 0]
    worst = nv.loc[nv["ratio"].idxmax()]
    summary = {
        "configurations": len(df),
        "non_vacuous": len(nv),
        "non_vacuous_k_star_ge_1": int((nv["k_star"] >= 1).sum()),
        "max_ratio_fail_over_binomial": float(nv["ratio"].max()),
        "worst": {k: float(v) for k, v in worst.items()},
        "max_p_fail": float(nv["p_fail"].max()),
        "lemma_max_gap_over_z_grid": float(df["lemma_max_gap"].max()),
        "corollary_lambda_star_poisson": lambda_star(),
        "corollary_n_max_at_p_0.01": n_max_corollary(0.01),
        "corollary_n_max_at_p_0.005": n_max_corollary(0.005),
        "one_seed_vacuous_up_to_n": math.floor(math.log(ALPHA) / math.log(1 - 1 / S)),
        "vacuous_np_poisson": math.log(1 / ALPHA),
        "u_cp0": {str(n): 1 - ALPHA ** (1 / n) for n in (25, 50, 100, 200, 400)},
        "u_cp1": {str(n): float(stats.beta.isf(ALPHA, 2, n - 1)) for n in (25, 50, 100, 200, 400)},
        "truncate_example": truncate_example(),
        "S": S,
        "m": M,
        "alpha": ALPHA,
    }
    OUT.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT / "h3_theorem_grid.csv", index=False)
    (OUT / "h3_theorem.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
