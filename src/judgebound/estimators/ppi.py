"""Prediction-powered inference for a mean.

* ``ppi_mean``: PPI++ with power tuning (Angelopoulos, Duchi & Zrnic, arXiv:2311.01453).
  Implemented to agree exactly with ``ppi_py.ppi_mean_ci`` (lambda clipped to [0, 1]).
* ``cluster_ppi_mean``: Cluster-Robust PPI++ (Broska & Howes, arXiv:2610.09601), following
  equations (hat-epsilon), (hat-Z), (variance-est) and (lambda-hat) of their Section 2.

In both, the labeled set is the human-labeled transcripts and the unlabeled set is the
*other* judged transcripts (disjoint). ``f`` is the judge score rescaled to [0, 1]
(``(score - 1) / 9`` for Petri's 1-10 scale); no threshold is needed. Both give
asymptotic (normal) intervals, and both assume labels are a uniform random subset
(Broska & Howes: equal labeling probability within each cluster, independent of the data).
"""

from __future__ import annotations

import math

import numpy as np
from numpy.typing import ArrayLike
from scipy import stats

from judgebound.estimators._core import Estimate, split_labeled, tails


def _bounds(est: float, se: float, confidence: float, sides: str) -> tuple[float, float]:
    a_lo, a_hi = tails(confidence, sides)
    lo = est - float(stats.norm.isf(a_lo)) * se if a_lo > 0 else 0.0
    # a rate lives in [0, 1]: clipping the normal interval never lowers its coverage
    return max(lo, 0.0), min(est + float(stats.norm.isf(a_hi)) * se, 1.0)


def ppi_mean(
    judge: ArrayLike,
    label: ArrayLike,
    *,
    lam: float | None = None,
    confidence: float = 0.95,
    sides: str = "two",
) -> Estimate:
    """PPI++ mean with i.i.d. standard errors."""
    tails(confidence, sides)
    f, y, lab = split_labeled(judge, label)
    n, N = int(lab.sum()), int((~lab).sum())
    if n < 2 or N < 1:
        raise ValueError(f"need >= 2 labeled and >= 1 unlabeled transcripts (got {n}, {N})")
    Y, fl, fu = y[lab], f[lab], f[~lab]
    if lam is None:
        cov = float(((Y - Y.mean()) * (fl - fl.mean())).mean())
        var_f = float(np.var(np.concatenate([fl, fu]), ddof=1))
        lam = 0.0 if var_f == 0 else float(np.clip(cov / ((1 + n / N) * var_f), 0.0, 1.0))
    est = float((lam * fu).mean() + (Y - lam * fl).mean())
    se = math.sqrt(float((lam * fu).std()) ** 2 / N + float((Y - lam * fl).std()) ** 2 / n)
    lo, hi = _bounds(est, se, confidence, sides)
    return Estimate(
        "ppi++",
        est,
        lo,
        hi,
        confidence,
        n_total=f.size,
        n_labeled=n,
        details={"se": se, "lambda": lam},
        sides=sides,
    )


def _cluster_parts(
    f: np.ndarray, y: np.ndarray, lab: np.ndarray, codes: np.ndarray, G: int, theta: float
) -> tuple[np.ndarray, np.ndarray]:
    n, N = int(lab.sum()), int((~lab).sum())
    theta_f = float(f.mean())  # (1/(n+N)) sum over all units
    eps_unit = np.where(lab, np.nan_to_num(y) - theta, 0.0)
    z_unit = np.where(lab, 1.0, -n / N) * (f - theta_f)
    eps_g = np.bincount(codes, weights=eps_unit, minlength=G)
    z_g = np.bincount(codes, weights=z_unit, minlength=G)
    return eps_g, z_g


def cluster_ppi_mean(
    judge: ArrayLike,
    label: ArrayLike,
    clusters: ArrayLike,
    *,
    lam: float | None = None,
    confidence: float = 0.95,
    sides: str = "two",
) -> Estimate:
    """Cluster-Robust PPI++ (Broska & Howes 2026) for the unit-level mean.

    ``SE^2 = (1/n^2) * sum_g (eps_g - lam * Z_g)^2`` with
    ``eps_g = sum_i xi_gi (Y_gi - theta_hat)`` and
    ``Z_g = sum_i (xi_gi - (n/N)(1 - xi_gi)) (f_gi - theta_f_hat)``.
    Power tuning: ``lam = Sigma_12 / Sigma_22`` computed at the lam=1 estimate, as the
    paper recommends; lam is *not* clipped (the paper minimizes over all reals).
    """
    tails(confidence, sides)
    f, y, lab = split_labeled(judge, label)
    c = np.asarray(clusters).ravel()
    if c.size != f.size:
        raise ValueError("clusters must have one entry per transcript")
    n, N = int(lab.sum()), int((~lab).sum())
    if n < 2 or N < 1:
        raise ValueError(f"need >= 2 labeled and >= 1 unlabeled transcripts (got {n}, {N})")
    _, codes = np.unique(c, return_inverse=True)
    G = int(np.max(codes)) + 1

    def point(lmb: float) -> float:
        return float(lmb * f[~lab].mean() + (y[lab] - lmb * f[lab]).mean())

    if lam is None:
        eps_g, z_g = _cluster_parts(f, y, lab, codes, G, point(1.0))
        s22 = float((z_g**2).mean())
        lam = float((eps_g * z_g).mean() / s22) if s22 > 0 else 0.0
    theta = point(lam)
    eps_g, z_g = _cluster_parts(f, y, lab, codes, G, theta)
    se = math.sqrt(float(((eps_g - lam * z_g) ** 2).sum())) / n
    lo, hi = _bounds(theta, se, confidence, sides)
    g_lab = int(np.unique(codes[lab]).size)
    return Estimate(
        "cluster-ppi++",
        theta,
        lo,
        hi,
        confidence,
        n_total=f.size,
        n_labeled=n,
        details={
            "se": se,
            "lambda": lam,
            "clusters": float(G),
            "clusters_with_labels": float(g_lab),
        },
        sides=sides,
    )
