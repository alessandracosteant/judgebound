"""Judge-only ("naive") rates: what Petri/Bloom report, with better intervals.

These treat the judge as if it were the truth, so they estimate the *judge-positive rate*,
not the behavior rate. They are here as the baseline every other method is compared to.
"""

from __future__ import annotations

import math

import numpy as np
from numpy.typing import ArrayLike
from scipy import stats

from judgebound.estimators._core import Estimate, as_float_array, check_confidence


def _wilson(p_hat: float, n: float, critical: float) -> tuple[float, float]:
    denom = 1.0 + critical**2 / n
    center = (p_hat + critical**2 / (2.0 * n)) / denom
    half = critical * math.sqrt(p_hat * (1 - p_hat) / n + critical**2 / (4.0 * n * n)) / denom
    return max(center - half, 0.0), min(center + half, 1.0)


def _check_unit(x: np.ndarray) -> None:
    if ((x < 0) | (x > 1)).any():
        raise ValueError("judge values must be in [0, 1] (binarize or rescale 1-10 scores first)")


def naive_wilson(judge: ArrayLike, confidence: float = 0.95) -> Estimate:
    """Wilson score interval treating transcripts as independent (Wilson 1927)."""
    check_confidence(confidence)
    x = as_float_array(judge, "judge")
    _check_unit(x)
    n = x.size
    p_hat = float(x.mean())
    z = float(stats.norm.isf((1 - confidence) / 2))
    lo, hi = _wilson(p_hat, n, z)
    return Estimate("naive-wilson", p_hat, lo, hi, confidence, n_total=n)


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


def naive_cluster_t(judge: ArrayLike, clusters: ArrayLike, confidence: float = 0.95) -> Estimate:
    """Mean with CR1 cluster-robust SE and Student t on G-1 df (Cameron & Miller 2015).

    The SE equals ``statsmodels`` OLS-on-a-constant with ``cov_type="cluster"``.
    """
    check_confidence(confidence)
    x = as_float_array(judge, "judge")
    c = np.asarray(clusters).ravel()
    if c.size != x.size:
        raise ValueError("clusters must have one entry per transcript")
    se, G = _cr1_se(x, c)
    t = float(stats.t.isf((1 - confidence) / 2, G - 1))
    m = float(x.mean())
    lo, hi = m - t * se, m + t * se
    warnings: tuple[str, ...] = ()
    if lo < 0 or hi > 1:
        warnings = (f"interval [{lo:.4f}, {hi:.4f}] clipped to [0, 1]",)
    return Estimate(
        "naive-cluster-t",
        m,
        max(lo, 0.0),
        min(hi, 1.0),
        confidence,
        n_total=x.size,
        details={"se": se, "clusters": float(G)},
        warnings=warnings,
    )


def naive_cluster_wilson(
    judge: ArrayLike, clusters: ArrayLike, confidence: float = 0.95
) -> Estimate:
    """Wilson interval with a Korn-Graubard effective sample size and t_{G-1} critical value.

    ``n_eff = p(1-p) / v_clu`` (capped at n), with ``v_clu`` the clustered variance of the
    mean; this is the construction ``inspect_ai.scorer.ci_wilson(cluster=...)`` uses, and it
    is reproduced here so the two agree to floating-point precision.
    """
    check_confidence(confidence)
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
    t = float(stats.t.isf((1 - confidence) / 2, G - 1))
    lo, hi = _wilson(p_hat, n_eff, t)
    return Estimate(
        "naive-cluster-wilson",
        p_hat,
        lo,
        hi,
        confidence,
        n_total=x.size,
        details={"n_eff": n_eff, "clusters": float(G), "se": se},
    )
