"""Judge-only ("naive") rates: what Petri/Bloom report, with better intervals.

These treat the judge as if it were the truth, so they estimate the *judge-positive rate*,
not the behavior rate. They are here as the baseline every other method is compared to.
"""

from __future__ import annotations

import math

import numpy as np
from numpy.typing import ArrayLike
from scipy import stats

from judgebound.estimators._core import Estimate, as_float_array, tails


def _wilson_side(p_hat: float, n: float, critical: float, upper: bool) -> float:
    denom = 1.0 + critical**2 / n
    center = (p_hat + critical**2 / (2.0 * n)) / denom
    half = critical * math.sqrt(p_hat * (1 - p_hat) / n + critical**2 / (4.0 * n * n)) / denom
    return min(center + half, 1.0) if upper else max(center - half, 0.0)


def _wilson(p_hat: float, n: float, crit_lo: float | None, crit_hi: float) -> tuple[float, float]:
    lo = 0.0 if crit_lo is None else _wilson_side(p_hat, n, crit_lo, upper=False)
    return lo, _wilson_side(p_hat, n, crit_hi, upper=True)


def _check_unit(x: np.ndarray) -> None:
    if ((x < 0) | (x > 1)).any():
        raise ValueError("judge values must be in [0, 1] (binarize or rescale 1-10 scores first)")


def _z(alpha: float) -> float | None:
    return None if alpha <= 0 else float(stats.norm.isf(alpha))


def _t(alpha: float, df: int) -> float | None:
    return None if alpha <= 0 else float(stats.t.isf(alpha, df))


def naive_wilson(judge: ArrayLike, confidence: float = 0.95, *, sides: str = "two") -> Estimate:
    """Wilson score interval treating transcripts as independent (Wilson 1927)."""
    a_lo, a_hi = tails(confidence, sides)
    x = as_float_array(judge, "judge")
    _check_unit(x)
    n = x.size
    p_hat = float(x.mean())
    z_hi = _z(a_hi)
    assert z_hi is not None
    lo, hi = _wilson(p_hat, n, _z(a_lo), z_hi)
    return Estimate("naive-wilson", p_hat, lo, hi, confidence, n_total=n, sides=sides)


def _cluster_sums(resid: np.ndarray, clusters: np.ndarray) -> np.ndarray:
    _, codes = np.unique(clusters, return_inverse=True)
    return np.bincount(codes, weights=resid)


def _cr1_se(x: np.ndarray, clusters: np.ndarray) -> tuple[float, int]:
    """CR1 cluster-robust SE of a mean: sqrt(G/(G-1) * sum_g e_g^2 / n^2)."""
    n = x.size
    sums = _cluster_sums(x - x.mean(), clusters)
    G = sums.size
    if G < 2:
        raise ValueError("cluster-robust inference needs at least 2 clusters (seeds)")
    var = (sums**2).sum() / n**2 * G / (G - 1)
    return math.sqrt(max(float(var), 0.0)), G


def naive_cluster_t(
    judge: ArrayLike, clusters: ArrayLike, confidence: float = 0.95, *, sides: str = "two"
) -> Estimate:
    """Mean with CR1 cluster-robust SE and Student t on G-1 df (Cameron & Miller 2015).

    The SE equals ``statsmodels`` OLS-on-a-constant with ``cov_type="cluster"``.
    """
    a_lo, a_hi = tails(confidence, sides)
    x = as_float_array(judge, "judge")
    c = np.asarray(clusters).ravel()
    if c.size != x.size:
        raise ValueError("clusters must have one entry per transcript")
    se, G = _cr1_se(x, c)
    t_lo, t_hi = _t(a_lo, G - 1), _t(a_hi, G - 1)
    assert t_hi is not None
    m = float(x.mean())
    lo = -math.inf if t_lo is None else m - t_lo * se
    hi = m + t_hi * se
    warnings: tuple[str, ...] = ()
    if (t_lo is not None and lo < 0) or hi > 1:
        warnings = (f"interval [{max(lo, -9.99):.4f}, {hi:.4f}] clipped to [0, 1]",)
    return Estimate(
        "naive-cluster-t",
        m,
        max(lo, 0.0),
        min(hi, 1.0),
        confidence,
        n_total=x.size,
        details={"se": se, "clusters": float(G)},
        warnings=warnings,
        sides=sides,
    )


def naive_cluster_wilson(
    judge: ArrayLike, clusters: ArrayLike, confidence: float = 0.95, *, sides: str = "two"
) -> Estimate:
    """Wilson interval with a Korn-Graubard effective sample size and t_{G-1} critical value.

    ``n_eff = p(1-p) / v_clu`` (capped at n), with ``v_clu`` the clustered variance of the
    mean; this is the construction ``inspect_ai.scorer.ci_wilson(cluster=...)`` uses, and it
    is reproduced here so the two agree to floating-point precision.
    """
    a_lo, a_hi = tails(confidence, sides)
    x = as_float_array(judge, "judge")
    _check_unit(x)
    c = np.asarray(clusters).ravel()
    if c.size != x.size:
        raise ValueError("clusters must have one entry per transcript")
    n = float(x.size)
    p_hat = float(x.mean())
    se, G = _cr1_se(x, c)
    num = p_hat * (1 - p_hat)
    n_eff = min(num / se**2, n) if num > 0 and se > 0 else n
    t_hi = _t(a_hi, G - 1)
    assert t_hi is not None
    lo, hi = _wilson(p_hat, n_eff, _t(a_lo, G - 1), t_hi)
    return Estimate(
        "naive-cluster-wilson",
        p_hat,
        lo,
        hi,
        confidence,
        n_total=x.size,
        details={"n_eff": n_eff, "clusters": float(G), "se": se},
        sides=sides,
    )
