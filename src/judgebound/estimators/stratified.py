"""Stratified Horvitz-Thompson estimate with per-stratum finite-population bounds.

Design: the N judged transcripts are split into strata (bands of the judge score, plus a
"missing" stratum for refusals), and n_h transcripts are drawn uniformly without
replacement in stratum h. The estimand is the *finite-population* prevalence among these
N transcripts. Every transcript in stratum h has inclusion probability pi = n_h / N_h, so
the Horvitz-Thompson estimate is ``sum_h N_h * x_h / n_h / N`` (Horvitz & Thompson 1952).

Bounds: each stratum's positive count K_h gets a one-sided bound at level alpha/(2H'),
where H' counts the strata that are sampled but not censused; the bounds are summed.
By Bonferroni's inequality the total is a valid two-sided ``confidence`` interval for
any population, at any sample size (with ``interval="exact"``, hypergeometric bounds).
A censused stratum (n_h = N_h) is known exactly and spends no alpha; an unlabeled
stratum contributes [0, N_h] and spends no alpha either.

Because the estimand is the prevalence in these N transcripts and the only randomness is
which transcripts were labeled, within-seed correlation does not affect validity here.
"""

from __future__ import annotations

import math

import numpy as np
from numpy.typing import ArrayLike

from judgebound.estimators._core import Estimate, as_float_array, check_binary, check_confidence
from judgebound.estimators.bounds import hypergeom_lower, hypergeom_upper, jeffreys


def stratified_ht(
    strata: ArrayLike,
    label: ArrayLike,
    *,
    confidence: float = 0.95,
    interval: str = "exact",
) -> Estimate:
    """HT prevalence estimate with Bonferroni-combined per-stratum bounds.

    Args:
        strata: stratum id of every judged transcript.
        label: 0/1 human label, NaN where the transcript was not drawn.
        interval: ``"exact"`` (hypergeometric, finite-sample valid) or ``"jeffreys"``
            (Jeffreys with a finite population correction; approximate).
    """
    check_confidence(confidence)
    if interval not in ("exact", "jeffreys"):
        raise ValueError(f"interval must be 'exact' or 'jeffreys', got {interval!r}")
    y = as_float_array(label, "label", allow_nan=True)
    check_binary(y, "label")
    s = np.asarray(strata).ravel()
    if s.size != y.size:
        raise ValueError("strata must have one entry per transcript")
    N = y.size
    names = list(dict.fromkeys(s.tolist()))

    info = []
    for h in names:
        mask = s == h
        Nh = int(mask.sum())
        lab = mask & ~np.isnan(y)
        nh = int(lab.sum())
        xh = int(y[lab].sum())
        info.append((h, Nh, nh, xh))

    sharing = sum(1 for _, Nh, nh, _ in info if 0 < nh < Nh)
    alpha_side = (1 - confidence) / 2 / max(sharing, 1)

    lo_total = hi_total = 0.0
    ht = 0.0
    warnings: list[str] = []
    details: dict[str, float] = {}
    for h, Nh, nh, xh in info:
        details[f"N[{h}]"], details[f"n[{h}]"], details[f"x[{h}]"] = Nh, nh, xh
        if nh == 0:
            warnings.append(f"stratum {h!r}: no labels; bounded by [0, {Nh}] positives")
            hi_total += Nh
            ht = math.nan
            continue
        ht += Nh * xh / nh
        if nh == Nh:
            lo_total += xh
            hi_total += xh
        elif interval == "exact":
            lo_total += hypergeom_lower(xh, nh, Nh, alpha_side)
            hi_total += hypergeom_upper(xh, nh, Nh, alpha_side)
        else:
            lo_p, hi_p = jeffreys(
                xh, nh, alpha_lower=alpha_side, alpha_upper=alpha_side, population=Nh
            )
            lo_total += lo_p * Nh
            hi_total += hi_p * Nh

    details["strata_sharing_alpha"] = float(sharing)
    details["alpha_per_side_per_stratum"] = alpha_side
    n_lab = int((~np.isnan(y)).sum())
    return Estimate(
        f"stratified-ht-{interval}",
        ht / N,
        lo_total / N,
        min(hi_total / N, 1.0),
        confidence,
        n_total=N,
        n_labeled=n_lab,
        details=details,
        warnings=tuple(warnings),
    )
