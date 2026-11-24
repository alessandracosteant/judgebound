"""Bounds from human labels alone, for a uniform (simple random) labeling design.

* ``uniform_hypergeom`` (E1): exact hypergeometric bound on K among the N transcripts.
* ``uniform_betting`` (E1): Waudby-Smith & Ramdas betting bound, sampling without
  replacement (anytime-valid; uses the labeling order).
* ``uniform_cp`` (E2, conjectured): Clopper-Pearson *without* finite population correction.
  Given the seeds, the labels are independent Bernoulli(p_s) draws with heterogeneous p_s;
  Hoeffding (1956) shows that a sum of independent heterogeneous Bernoullis is less
  dispersed than a binomial with the same mean, which suggests that the binomial bound
  stays conservative for the mean p_s. This is a conjecture here, checked by simulation.
* ``uniform_kish_cp`` (E3, approximate): Clopper-Pearson with the effective sample size
  n_eff = p(1-p)/V_clu (Kish's design effect estimated with CR1 seed-clustered variance,
  as in Korn & Graubard 1998).
"""

from __future__ import annotations

import math

import numpy as np
from numpy.typing import ArrayLike
from scipy import stats

from judgebound.estimators._core import Estimate, as_float_array, check_binary, tails
from judgebound.estimators.bounds import clopper_pearson
from judgebound.estimators.rla import stratified_rla
from judgebound.estimators.stratified import stratified_ht

__all__ = ["uniform_betting", "uniform_cp", "uniform_hypergeom", "uniform_kish_cp"]


def _labels(label: ArrayLike) -> tuple[np.ndarray, int, int]:
    y = as_float_array(label, "label", allow_nan=True)
    check_binary(y, "label")
    lab = y[~np.isnan(y)]
    if lab.size == 0:
        raise ValueError("no labels")
    return y, int(lab.size), int(lab.sum())


def uniform_hypergeom(
    label: ArrayLike, *, confidence: float = 0.95, sides: str = "upper"
) -> Estimate:
    y, _, _ = _labels(label)
    est = stratified_ht(np.zeros(y.size), y, confidence=confidence, interval="exact", sides=sides)
    return _rename(est, "uniform-hypergeom")


def uniform_betting(
    label: ArrayLike,
    order: ArrayLike | None = None,
    *,
    confidence: float = 0.95,
    sides: str = "upper",
) -> Estimate:
    y, _, _ = _labels(label)
    est = stratified_rla(
        np.zeros(y.size), y, order, method="betting-sidak", confidence=confidence, sides=sides
    )
    return _rename(est, "uniform-betting")


def uniform_cp(label: ArrayLike, *, confidence: float = 0.95, sides: str = "upper") -> Estimate:
    y, n, x = _labels(label)
    a_lo, a_hi = tails(confidence, sides)
    lo, hi = clopper_pearson(x, n, alpha_lower=a_lo, alpha_upper=a_hi)
    return Estimate(
        "uniform-cp", x / n, lo, hi, confidence, n_total=y.size, n_labeled=n, sides=sides
    )


def uniform_kish_cp(
    label: ArrayLike, clusters: ArrayLike, *, confidence: float = 0.95, sides: str = "upper"
) -> Estimate:
    y, n, x = _labels(label)
    c = np.asarray(clusters).ravel()
    lab = ~np.isnan(y)
    yl, cl = y[lab], c[lab]
    p = x / n
    _, codes = np.unique(cl, return_inverse=True)
    sums = np.bincount(codes, weights=yl - p)
    G = sums.size
    v_clu = float((sums**2).sum() / n**2 * G / (G - 1)) if G > 1 else math.nan
    n_eff = min(p * (1 - p) / v_clu, n) if p * (1 - p) > 0 and v_clu > 0 else float(n)
    x_eff = p * n_eff
    a_lo, a_hi = tails(confidence, sides)
    lo = 0.0 if x == 0 or a_lo <= 0 else float(stats.beta.ppf(a_lo, x_eff, n_eff - x_eff + 1))
    hi = 1.0 if x == n else float(stats.beta.isf(a_hi, x_eff + 1, n_eff - x_eff))
    return Estimate(
        "uniform-kish-cp",
        p,
        lo,
        hi,
        confidence,
        n_total=y.size,
        n_labeled=n,
        details={"n_eff": n_eff, "clusters_with_labels": float(G)},
        sides=sides,
    )


def _rename(est: Estimate, name: str) -> Estimate:
    return Estimate(
        name,
        est.estimate,
        est.lower,
        est.upper,
        est.confidence,
        est.n_total,
        est.n_labeled,
        est.details,
        est.warnings,
        est.sides,
    )
