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


def _logc(a: int, b: int) -> float:
    return math.lgamma(a + 1) - math.lgamma(b + 1) - math.lgamma(a - b + 1)


def _hyper_tail(x: int, N: int, K: int, n: int, lower: bool) -> float:
    """P(X <= x) (lower) or P(X >= x) (upper tail) for X ~ Hypergeometric(N, K, n).

    Exact sum of log-space pmf terms, summing whichever side has fewer terms.
    """
    lo, hi = max(0, n - (N - K)), min(K, n)
    if lower:
        if x >= hi:
            return 1.0
        if x < lo:
            return 0.0
        a, b, complement = (lo, x, False) if x - lo <= hi - x else (x + 1, hi, True)
    else:
        if x <= lo:
            return 1.0
        if x > hi:
            return 0.0
        a, b, complement = (x, hi, False) if hi - x <= x - lo else (lo, x - 1, True)
    # first term in log space, then the exact ratio pmf(j+1)/pmf(j)
    lt = _logc(K, a) + _logc(N - K, n - a) - _logc(N, n)
    total = math.exp(lt)
    for j in range(a, b):
        lt += math.log((K - j) * (n - j) / ((j + 1) * (N - K - n + j + 1)))
        total += math.exp(lt)
    return max(0.0, 1.0 - total) if complement else min(total, 1.0)


@lru_cache(maxsize=262144)
def hypergeom_upper(x: int, n: int, N: int, alpha: float) -> int:
    """Largest K (positives in a population of N) not rejected by P_K(X <= x) <= alpha.

    P_K(X <= x) decreases in K, so the boundary is found by bisection.
    """
    _check_xn(x, n)
    if n > N:
        raise ValueError(f"sample {n} larger than population {N}")
    lo, hi = x, N - (n - x)
    if alpha <= 0 or _hyper_tail(x, N, hi, n, lower=True) > alpha:
        return hi
    # invariant: cdf(lo) > alpha (cdf(x) at K = x is 1), cdf(hi) <= alpha
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if _hyper_tail(x, N, mid, n, lower=True) > alpha:
            lo = mid
        else:
            hi = mid
    return lo


@lru_cache(maxsize=262144)
def hypergeom_lower(x: int, n: int, N: int, alpha: float) -> int:
    """Smallest K not rejected by P_K(X >= x) <= alpha (bisection; P_K(X >= x) grows in K)."""
    _check_xn(x, n)
    if n > N:
        raise ValueError(f"sample {n} larger than population {N}")
    lo, hi = x, N - (n - x)
    if alpha <= 0 or x == 0 or _hyper_tail(x, N, lo, n, lower=False) > alpha:
        return lo
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if _hyper_tail(x, N, mid, n, lower=False) > alpha:
            hi = mid
        else:
            lo = mid
    return hi


def _check_xn(x: int, n: int) -> None:
    if n < 1 or x < 0 or x > n or not (math.isfinite(x) and math.isfinite(n)):
        raise ValueError(f"need 0 <= x <= n and n >= 1, got x={x}, n={n}")
