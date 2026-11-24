"""Stratified Horvitz-Thompson estimator with per-stratum exact/Jeffreys bounds."""

from __future__ import annotations

import numpy as np
import pytest

from judgebound.estimators import stratified_ht


def _pop(seed: int = 0):
    rng = np.random.default_rng(seed)
    strata = np.repeat(np.array(["low", "mid", "high"]), [800, 50, 15])
    p = {"low": 0.002, "mid": 0.1, "high": 0.6}
    y = np.array([rng.random() < p[s] for s in strata], dtype=float)
    return strata, y


def _sample(strata, y, n_h: dict[str, int], seed: int):
    rng = np.random.default_rng(seed)
    label = np.full(y.size, np.nan)
    for h, n in n_h.items():
        idx = np.flatnonzero(strata == h)
        pick = rng.choice(idx, size=n, replace=False)
        label[pick] = y[pick]
    return label


def test_ht_point_estimate_formula() -> None:
    strata, y = _pop()
    label = _sample(strata, y, {"low": 20, "mid": 10, "high": 15}, seed=1)
    est = stratified_ht(strata, label)
    expected = (
        sum((strata == h).sum() * np.nanmean(label[strata == h]) for h in ("low", "mid", "high"))
        / strata.size
    )
    assert est.estimate == pytest.approx(expected)


def test_census_of_every_stratum_is_exact() -> None:
    strata, y = _pop()
    est = stratified_ht(strata, y.copy())
    assert est.estimate == est.lower == est.upper == pytest.approx(y.mean())


def test_census_stratum_spends_no_alpha() -> None:
    strata, y = _pop()
    label = _sample(strata, y, {"low": 30, "mid": 10, "high": 15}, seed=2)  # high = census
    est = stratified_ht(strata, label)
    assert est.details["strata_sharing_alpha"] == 2


def test_unlabeled_stratum_gets_the_trivial_bound() -> None:
    strata, y = _pop()
    label = _sample(strata, y, {"low": 30, "mid": 10}, seed=3)
    est = stratified_ht(strata, label)
    assert np.isnan(est.estimate)
    assert est.upper >= 15 / strata.size  # every unlabeled 'high' could be positive
    assert any("no labels" in w for w in est.warnings)


def test_jeffreys_variant_is_narrower_than_exact() -> None:
    strata, y = _pop()
    label = _sample(strata, y, {"low": 30, "mid": 10, "high": 10}, seed=4)
    ex = stratified_ht(strata, label, interval="exact")
    jf = stratified_ht(strata, label, interval="jeffreys")
    assert jf.upper <= ex.upper


@pytest.mark.slow
def test_ht_is_unbiased_under_stratified_sampling() -> None:
    """Simulation: with inverse-probability weights the stratified estimate is unbiased
    for the finite-population prevalence, although 'high' is sampled 40x more often."""
    strata, y = _pop(seed=7)
    truth = y.mean()
    n_h = {"low": 20, "mid": 15, "high": 10}  # inclusion probs 0.025, 0.3, 0.67
    reps = 4000
    ests = np.array(
        [stratified_ht(strata, _sample(strata, y, n_h, seed=r)).estimate for r in range(reps)]
    )
    se_mc = ests.std(ddof=1) / np.sqrt(reps)
    assert abs(ests.mean() - truth) < 4 * se_mc
    # the unweighted mean of the labels is badly biased upward
    naive = np.array([np.nanmean(_sample(strata, y, n_h, seed=r)) for r in range(200)])
    assert naive.mean() > 3 * truth


@pytest.mark.slow
def test_exact_stratified_upper_bound_has_at_least_nominal_coverage() -> None:
    strata, y = _pop(seed=8)
    truth = y.mean()
    reps = 1000
    hits = sum(
        stratified_ht(
            strata, _sample(strata, y, {"low": 25, "mid": 15, "high": 8}, seed=r), confidence=0.95
        ).upper
        >= truth
        for r in range(reps)
    )
    # one-sided target 97.5%; finite-sample valid, so coverage must not be below it
    # (allow 3 MC standard errors of slack)
    assert hits / reps >= 0.975 - 3 * np.sqrt(0.975 * 0.025 / reps)
