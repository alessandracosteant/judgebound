"""Naive (judge-only) estimators, checked against inspect_ai and errorbars as oracles."""

from __future__ import annotations

import numpy as np
import pytest
from errorbars.stats import cluster_robust_se
from inspect_ai.scorer import SampleScore, Score, ci_wilson
from statsmodels.stats.proportion import proportion_confint

from judgebound.estimators import naive_cluster_t, naive_cluster_wilson, naive_wilson


def _rng_clustered(seed: int = 0, G: int = 40, m: int = 5) -> tuple[np.ndarray, np.ndarray]:
    rng = np.random.default_rng(seed)
    p_g = rng.beta(1, 9, size=G)
    x = (rng.random((G, m)) < p_g[:, None]).astype(float).ravel()
    clusters = np.repeat(np.arange(G), m)
    return x, clusters


def test_wilson_matches_statsmodels() -> None:
    x = np.array([1, 0, 0, 0, 1, 0, 0, 0, 0, 0], dtype=float)
    est = naive_wilson(x, confidence=0.95)
    lo, hi = proportion_confint(2, 10, alpha=0.05, method="wilson")
    assert est.estimate == pytest.approx(0.2)
    assert (est.lower, est.upper) == pytest.approx((lo, hi), abs=1e-12)


def test_cluster_wilson_matches_inspect_ai() -> None:
    x, clusters = _rng_clustered()
    est = naive_cluster_wilson(x, clusters, confidence=0.95)
    scores = [
        SampleScore(score=Score(value=float(v)), sample_id=i, sample_metadata={"seed": int(c)})
        for i, (v, c) in enumerate(zip(x, clusters, strict=True))
    ]
    ref = ci_wilson(level=0.95, cluster="seed")(scores)
    assert isinstance(ref, dict)
    assert est.lower == pytest.approx(ref["lower"], abs=1e-12)
    assert est.upper == pytest.approx(ref["upper"], abs=1e-12)


def test_cluster_t_se_matches_errorbars_cr1() -> None:
    x, clusters = _rng_clustered(seed=3)
    est = naive_cluster_t(x, clusters, confidence=0.95)
    assert est.details["se"] == pytest.approx(cluster_robust_se(x, clusters), rel=1e-12)


def test_clustering_widens_the_interval_when_icc_is_positive() -> None:
    x, clusters = _rng_clustered(seed=1)
    iid = naive_wilson(x)
    clu = naive_cluster_wilson(x, clusters)
    assert clu.upper - clu.lower > iid.upper - iid.lower


def test_missing_judge_values_are_rejected_not_zeroed() -> None:
    with pytest.raises(ValueError, match="missing"):
        naive_wilson(np.array([1.0, np.nan, 0.0]))


def test_cluster_t_is_clipped_to_unit_interval_with_warning() -> None:
    est = naive_cluster_t(np.array([0.0, 0.0, 1.0, 0.0, 0.0, 0.0]), np.array([1, 1, 2, 2, 3, 3]))
    assert est.lower == 0.0
    assert est.warnings and "clipped" in est.warnings[0]
