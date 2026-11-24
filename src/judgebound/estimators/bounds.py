"""Binomial and hypergeometric confidence bounds.

* Clopper-Pearson (1934): exact for a binomial proportion (sampling with replacement or
  from an infinite population).
* Hypergeometric bounds: the exact analogue for a *finite* population of size N sampled
  without replacement (the finite population correction, done exactly). The upper bound
  for the number of positives K is ``max{K : P_K(X <= x) > alpha}``.
* Jeffreys (Brown, Cai & DasGupta 2001): Beta(x + 1/2, n - x + 1/2) quantiles. Not exact,
  but close to nominal on average. A finite population correction is applied through the
  effective sample size ``n_eff = n (N - 1) / (N - n)``, which makes the binomial variance
  of p-hat equal the without-replacement variance (same idea as Korn & Graubard 1998).
"""

from __future__ import annotations

import math
from functools import lru_cache

import numpy as np
from scipy import stats


def clopper_pearson(
    x: int, n: int, *, alpha_lower: float, alpha_upper: float
) -> tuple[float, float]:
    """Clopper-Pearson bounds with separate tail probabilities (0 disables a side)."""
    _check_xn(x, n)
    lo = 0.0 if x == 0 or alpha_lower <= 0 else float(stats.beta.ppf(alpha_lower, x, n - x + 1))
    hi = 1.0 if x == n or alpha_upper <= 0 else float(stats.beta.isf(alpha_upper, x + 1, n - x))
    return lo, hi


def jeffreys(
    x: int,
    n: int,
    *,
    alpha_lower: float,
    alpha_upper: float,
    population: int | None = None,
) -> tuple[float, float]:
    """Jeffreys interval, optionally with a finite population correction.

    With ``population == n`` (a census) the proportion is known exactly.
    """
    _check_xn(x, n)
    if population is not None:
        if population < n:
            raise ValueError(f"population {population} < sample size {n}")
        if population == n:
            return x / n, x / n
        n_eff = n * (population - 1) / (population - n) if population > 1 else float(n)
    else:
        n_eff = float(n)
    x_eff = x * n_eff / n
    a, b = x_eff + 0.5, n_eff - x_eff + 0.5
    lo = 0.0 if x == 0 or alpha_lower <= 0 else float(stats.beta.ppf(alpha_lower, a, b))
    hi = 1.0 if x == n or alpha_upper <= 0 else float(stats.beta.isf(alpha_upper, a, b))
    return lo, hi


@lru_cache(maxsize=65536)
def hypergeom_upper(x: int, n: int, N: int, alpha: float) -> int:
    """Largest K (positives in a population of N) not rejected by P_K(X <= x) <= alpha."""
    _check_xn(x, n)
    if n > N:
        raise ValueError(f"sample {n} larger than population {N}")
    ks = np.arange(x, N - (n - x) + 1)
    if alpha <= 0:
        return int(ks[-1])
    cdf = stats.hypergeom.cdf(x, N, ks, n)  # decreasing in K
    ok = ks[cdf > alpha]
    return int(ok.max()) if ok.size else x


@lru_cache(maxsize=65536)
def hypergeom_lower(x: int, n: int, N: int, alpha: float) -> int:
    """Smallest K not rejected by P_K(X >= x) <= alpha."""
    _check_xn(x, n)
    if n > N:
        raise ValueError(f"sample {n} larger than population {N}")
    ks = np.arange(x, N - (n - x) + 1)
    if alpha <= 0 or x == 0:
        return int(ks[0])
    sf = stats.hypergeom.sf(x - 1, N, ks, n)  # P(X >= x), increasing in K
    ok = ks[sf > alpha]
    return int(ok.min()) if ok.size else int(ks[-1])


def _check_xn(x: int, n: int) -> None:
    if n < 1 or x < 0 or x > n or not (math.isfinite(x) and math.isfinite(n)):
        raise ValueError(f"need 0 <= x <= n and n >= 1, got x={x}, n={n}")
