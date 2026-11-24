"""Rogan-Gladen correction for an imperfect binary judge (Rogan & Gladen 1978).

The judge-positive rate q relates to the true prevalence p by
``q = sens * p + (1 - spec) * (1 - p)``, so ``p = (q + spec - 1) / (sens + spec - 1)``.
``sens`` and ``spec`` are estimated on human-labeled transcripts, which must be a uniform
random subset of the judged transcripts (stratified designs use ``stratified_ht``).

Requires an explicit threshold: the judge's 1-10 score is binarized as ``score >= t``
*before* calling this module. Report several thresholds (see ``rg_threshold_sweep``).
"""

from __future__ import annotations

import math

import numpy as np
from numpy.typing import ArrayLike
from scipy import stats

from judgebound.estimators._core import Estimate, check_binary, split_labeled, tails


def rogan_gladen_point(q: float, sens: float, spec: float) -> float:
    """``(q + spec - 1) / (sens + spec - 1)``, clipped to [0, 1]."""
    youden = sens + spec - 1
    if youden <= 0:
        raise ValueError(
            f"sens + spec - 1 = {youden:.3g} <= 0: the judge is no better than chance "
            "at this threshold, and the correction is undefined"
        )
    return min(max((q + spec - 1) / youden, 0.0), 1.0)


def _cluster_var_of_mean(x: np.ndarray, clusters: np.ndarray | None) -> float:
    n = x.size
    if clusters is None:
        return float(x.var(ddof=1) / n) if n > 1 else 0.0
    _, codes = np.unique(clusters, return_inverse=True)
    sums = np.bincount(codes, weights=x - x.mean())
    G = sums.size
    return float((sums**2).sum() / n**2 * G / (G - 1)) if G > 1 else 0.0


def _rates(j: np.ndarray, y: np.ndarray) -> tuple[float, float, int, int]:
    pos, neg = y == 1, y == 0
    n1, n0 = int(pos.sum()), int(neg.sum())
    sens = float(j[pos].mean()) if n1 else math.nan
    spec = float(1 - j[neg].mean()) if n0 else math.nan
    return sens, spec, n1, n0


def rogan_gladen(
    judge_positive: ArrayLike,
    label: ArrayLike,
    clusters: ArrayLike | None = None,
    *,
    confidence: float = 0.95,
    method: str = "delta",
    n_boot: int = 2000,
    seed: int | None = None,
    sides: str = "two",
) -> Estimate:
    """Rogan-Gladen prevalence with a delta-method or cluster-bootstrap interval.

    Args:
        judge_positive: 0/1 judge verdict for every judged transcript.
        label: human label (0/1) or NaN where unlabeled; same length.
        clusters: seed ids; used for the variance of q (delta) or resampled whole
            (bootstrap). ``None`` treats transcripts as independent.
        method: ``"delta"`` or ``"bootstrap"`` (percentile, clusters resampled).
    """
    a_lo, a_hi = tails(confidence, sides)
    j, y, lab = split_labeled(judge_positive, label)
    check_binary(j, "judge_positive")
    c = None if clusters is None else np.asarray(clusters).ravel()
    q = float(j.mean())
    sens, spec, n1, n0 = _rates(j[lab], y[lab])
    base = {"q": q, "sens": sens, "spec": spec, "labeled_pos": float(n1), "labeled_neg": float(n0)}
    n_lab = int(lab.sum())

    problems = []
    if n1 == 0:
        problems.append("sensitivity unestimable: no labeled positive transcript")
    if n0 == 0:
        problems.append("specificity unestimable: no labeled negative transcript")
    if not problems and sens + spec - 1 <= 0:
        problems.append(f"sens + spec - 1 = {sens + spec - 1:.3g} <= 0 at this threshold")
    if problems:
        return Estimate(
            f"rogan-gladen-{method}",
            math.nan,
            0.0,
            1.0,
            confidence,
            n_total=j.size,
            n_labeled=n_lab,
            details=base,
            warnings=tuple(problems),
            sides=sides,
        )

    p_hat = rogan_gladen_point(q, sens, spec)
    youden = sens + spec - 1
    raw = (q + spec - 1) / youden
    warnings: list[str] = []
    if raw < 0:
        warnings.append(f"unclipped estimate {raw:.4f} < 0 (judge-positive rate below 1-spec)")

    if method == "delta":
        # d p / d q = 1/J, d p / d spec = (1 - p)/J, d p / d sens = -p/J
        var_q = _cluster_var_of_mean(j, c)
        var_sens = sens * (1 - sens) / n1
        var_spec = spec * (1 - spec) / n0
        p = min(max(raw, 0.0), 1.0)
        var = (var_q + p**2 * var_sens + (1 - p) ** 2 * var_spec) / youden**2
        se = math.sqrt(var)
        lo = raw - float(stats.norm.isf(a_lo)) * se if a_lo > 0 else 0.0
        hi = raw + float(stats.norm.isf(a_hi)) * se
        details = {**base, "se": se}
    elif method == "bootstrap":
        lo, hi, n_bad = _cluster_bootstrap(j, y, lab, c, a_lo, a_hi, n_boot, seed)
        details = {**base, "n_boot": float(n_boot), "boot_undefined": float(n_bad)}
        if n_bad:
            warnings.append(
                f"{n_bad}/{n_boot} bootstrap draws had undefined sens/spec; "
                "they were counted as the widest outcome (0 and 1)"
            )
    else:
        raise ValueError(f"method must be 'delta' or 'bootstrap', got {method!r}")

    return Estimate(
        f"rogan-gladen-{method}",
        p_hat,
        max(lo, 0.0),
        min(hi, 1.0),
        confidence,
        n_total=j.size,
        n_labeled=n_lab,
        details=details,
        warnings=tuple(warnings),
        sides=sides,
    )


def _cluster_bootstrap(
    j: np.ndarray,
    y: np.ndarray,
    lab: np.ndarray,
    clusters: np.ndarray | None,
    a_lo: float,
    a_hi: float,
    n_boot: int,
    seed: int | None,
) -> tuple[float, float, int]:
    rng = np.random.default_rng(seed)
    if clusters is None:
        codes = np.arange(j.size)
    else:
        _, codes = np.unique(clusters, return_inverse=True)
    G = int(np.max(codes)) + 1
    # per-cluster sufficient statistics
    tot = np.bincount(codes, minlength=G).astype(float)
    jsum = np.bincount(codes, weights=j, minlength=G)
    pos = lab & (y == 1)
    neg = lab & (y == 0)
    n1 = np.bincount(codes, weights=pos.astype(float), minlength=G)
    tp = np.bincount(codes, weights=(pos & (j == 1)).astype(float), minlength=G)
    n0 = np.bincount(codes, weights=neg.astype(float), minlength=G)
    tn = np.bincount(codes, weights=(neg & (j == 0)).astype(float), minlength=G)

    draws = rng.integers(0, G, size=(n_boot, G))
    counts = np.apply_along_axis(np.bincount, 1, draws, minlength=G).astype(float)
    q_b = counts @ jsum / (counts @ tot)
    n1_b, n0_b = counts @ n1, counts @ n0
    with np.errstate(divide="ignore", invalid="ignore"):
        sens_b = (counts @ tp) / n1_b
        spec_b = (counts @ tn) / n0_b
        youden_b = sens_b + spec_b - 1
        p_b = (q_b + spec_b - 1) / youden_b
    bad = ~np.isfinite(p_b) | (youden_b <= 0)
    p_b = np.clip(p_b, 0.0, 1.0)
    # undefined draws are made maximally uninformative: half at 0, half at 1
    p_b[bad] = np.where(np.arange(int(bad.sum())) % 2 == 0, 0.0, 1.0)
    lo = float(np.quantile(p_b, a_lo)) if a_lo > 0 else 0.0
    hi = float(np.quantile(p_b, 1 - a_hi))
    return lo, hi, int(bad.sum())


def rg_threshold_sweep(
    scores: ArrayLike,
    label: ArrayLike,
    thresholds: list[float],
    clusters: ArrayLike | None = None,
    *,
    confidence: float = 0.95,
    method: str = "delta",
    sides: str = "two",
) -> list[tuple[float, Estimate]]:
    """Rogan-Gladen at each explicit threshold ``score >= t`` (sensitivity analysis)."""
    s = np.asarray(scores, dtype=float).ravel()
    out = []
    for t in thresholds:
        est = rogan_gladen(
            (s >= t).astype(float),
            label,
            clusters,
            confidence=confidence,
            method=method,
            sides=sides,
        )
        out.append((float(t), est))
    return out
