"""Exact and approximate binomial/hypergeometric bounds."""

from __future__ import annotations

import math

import numpy as np
import pytest
from hypothesis import given, settings
from hypothesis import strategies as st
from scipy import stats
from statsmodels.stats.proportion import proportion_confint

from judgebound.estimators.bounds import (
    clopper_pearson,
    hypergeom_lower,
    hypergeom_upper,
    jeffreys,
)


def test_rule_of_three_zero_successes() -> None:
    # one-sided 95% CP upper bound with 0/n is 1 - 0.05^(1/n) ~= 3/n
    for n in (50, 100, 300):
        _, upper = clopper_pearson(0, n, alpha_lower=0.0, alpha_upper=0.05)
        assert upper == pytest.approx(1 - 0.05 ** (1 / n), rel=1e-10)
        assert upper == pytest.approx(3 / n, rel=0.06)


@pytest.mark.parametrize("x,n", [(0, 10), (3, 10), (10, 10), (7, 50), (1, 865)])
def test_clopper_pearson_matches_statsmodels(x: int, n: int) -> None:
    lo, hi = clopper_pearson(x, n, alpha_lower=0.025, alpha_upper=0.025)
    ref_lo, ref_hi = proportion_confint(x, n, alpha=0.05, method="beta")
    assert lo == pytest.approx(ref_lo, abs=1e-12)
    assert hi == pytest.approx(ref_hi, abs=1e-12)


@pytest.mark.parametrize("x,n", [(1, 10), (3, 10), (7, 50)])
def test_jeffreys_without_fpc_matches_statsmodels(x: int, n: int) -> None:
    lo, hi = jeffreys(x, n, alpha_lower=0.025, alpha_upper=0.025)
    ref_lo, ref_hi = proportion_confint(x, n, alpha=0.05, method="jeffreys")
    assert lo == pytest.approx(ref_lo, abs=1e-12)
    assert hi == pytest.approx(ref_hi, abs=1e-12)


def test_jeffreys_fpc_shrinks_interval_and_census_is_exact() -> None:
    lo_inf, hi_inf = jeffreys(2, 40, alpha_lower=0.025, alpha_upper=0.025)
    lo_fpc, hi_fpc = jeffreys(2, 40, alpha_lower=0.025, alpha_upper=0.025, population=60)
    assert hi_fpc < hi_inf and lo_fpc > lo_inf
    assert jeffreys(2, 40, alpha_lower=0.025, alpha_upper=0.025, population=40) == (0.05, 0.05)


def test_hypergeom_census_has_no_uncertainty() -> None:
    assert hypergeom_upper(4, 25, 25, 0.025) == 4
    assert hypergeom_lower(4, 25, 25, 0.025) == 4


def test_hypergeom_approaches_clopper_pearson_for_huge_population() -> None:
    N = 2_000_000
    k_up = hypergeom_upper(2, 50, N, 0.025)
    _, hi = clopper_pearson(2, 50, alpha_lower=0.0, alpha_upper=0.025)
    assert k_up / N == pytest.approx(hi, rel=2e-3)


@pytest.mark.parametrize("N,n", [(20, 5), (30, 10), (40, 40), (25, 1)])
@pytest.mark.parametrize("alpha", [0.025, 0.1])
def test_hypergeom_bounds_have_exact_finite_sample_coverage(N: int, n: int, alpha: float) -> None:
    """For EVERY true K, P_K(upper >= K) >= 1 - alpha. Exhaustive, no Monte Carlo."""
    xs = np.arange(0, n + 1)
    uppers = np.array([hypergeom_upper(int(x), n, N, alpha) for x in xs])
    lowers = np.array([hypergeom_lower(int(x), n, N, alpha) for x in xs])
    for K in range(N + 1):
        pmf = stats.hypergeom.pmf(xs, N, K, n)
        assert pmf[uppers >= K].sum() >= 1 - alpha - 1e-12
        assert pmf[lowers <= K].sum() >= 1 - alpha - 1e-12


@settings(max_examples=60, deadline=None)
@given(
    N=st.integers(1, 300),
    data=st.data(),
    alpha=st.floats(0.001, 0.4),
)
def test_hypergeom_bounds_bracket_the_ht_estimate(
    N: int, data: st.DataObject, alpha: float
) -> None:
    n = data.draw(st.integers(1, N))
    x = data.draw(st.integers(0, n))
    lo, hi = hypergeom_lower(x, n, N, alpha), hypergeom_upper(x, n, N, alpha)
    # Bounds are integers, so they bracket the integer neighbours of the HT estimate
    # x*N/n, not the fractional value itself (hypothesis found N=8, n=7, x=1, alpha=0.25:
    # HT = 1.14, upper = 1, which is correct: P_{K=2}(X <= 1) = 0.25 is not > alpha).
    assert x <= lo <= math.ceil(x * N / n)
    assert math.floor(x * N / n) <= hi <= N - (n - x)


@settings(max_examples=60, deadline=None)
@given(n=st.integers(1, 400), data=st.data())
def test_bounds_monotone_in_successes(n: int, data: st.DataObject) -> None:
    x = data.draw(st.integers(0, n - 1))
    a = clopper_pearson(x, n, alpha_lower=0.025, alpha_upper=0.025)
    b = clopper_pearson(x + 1, n, alpha_lower=0.025, alpha_upper=0.025)
    assert b[0] >= a[0] and b[1] >= a[1]


def _scipy_upper(x: int, n: int, N: int, alpha: float) -> int:
    ks = np.arange(x, N - (n - x) + 1)
    ok = ks[stats.hypergeom.cdf(x, N, ks, n) > alpha]
    return int(ok.max()) if ok.size else x


def _scipy_lower(x: int, n: int, N: int, alpha: float) -> int:
    ks = np.arange(x, N - (n - x) + 1)
    if x == 0:
        return int(ks[0])
    ok = ks[stats.hypergeom.sf(x - 1, N, ks, n) > alpha]
    return int(ok.min()) if ok.size else int(ks[-1])


def test_bisection_bounds_equal_the_scipy_scan() -> None:
    """Regression oracle for the fast bisection: the original vectorized scipy scan."""
    rng = np.random.default_rng(0)
    for _ in range(3000):
        N = int(rng.integers(1, 1200))
        n = int(rng.integers(1, N + 1))
        x = (
            int(rng.integers(0, n + 1))
            if rng.random() < 0.5
            else int(rng.integers(0, min(n, 6) + 1))
        )
        alpha = float(rng.choice([0.05, 0.025, 0.0125, 0.01, 0.001]))
        assert hypergeom_upper(x, n, N, alpha) == _scipy_upper(x, n, N, alpha), (x, n, N, alpha)
        assert hypergeom_lower(x, n, N, alpha) == _scipy_lower(x, n, N, alpha), (x, n, N, alpha)
