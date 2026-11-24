"""Rogan-Gladen misclassification correction."""

from __future__ import annotations

import numpy as np
import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from judgebound.estimators import rogan_gladen, rogan_gladen_point


def _population(p: float, sens: float, spec: float, N: int, n: int, seed: int):
    rng = np.random.default_rng(seed)
    y = (rng.random(N) < p).astype(float)
    j = np.where(y == 1, rng.random(N) < sens, rng.random(N) > spec).astype(float)
    label = np.full(N, np.nan)
    idx = rng.choice(N, size=n, replace=False)
    label[idx] = y[idx]
    return j, label, y


def test_worked_example_from_the_brief() -> None:
    # true p = 1%, sens 0.90, spec 0.98 -> observed rate 0.9*0.01 + 0.02*0.99 = 0.0288
    q = 0.9 * 0.01 + 0.02 * 0.99
    assert q == pytest.approx(0.0288)
    assert rogan_gladen_point(q, 0.90, 0.98) == pytest.approx(0.01)


@settings(max_examples=100, deadline=None)
@given(q=st.floats(0, 1))
def test_perfect_judge_equals_naive(q: float) -> None:
    assert rogan_gladen_point(q, 1.0, 1.0) == pytest.approx(q)


@settings(max_examples=100, deadline=None)
@given(q=st.floats(0, 1), sens=st.floats(0.55, 1), spec=st.floats(0.55, 1))
def test_point_is_clipped_to_unit_interval(q: float, sens: float, spec: float) -> None:
    assert 0.0 <= rogan_gladen_point(q, sens, spec) <= 1.0


def test_youden_index_not_positive_is_an_error() -> None:
    with pytest.raises(ValueError, match="sens \\+ spec"):
        rogan_gladen_point(0.3, 0.4, 0.5)


def test_delta_interval_contains_point_and_is_in_unit_interval() -> None:
    j, label, _ = _population(0.2, 0.85, 0.9, N=2000, n=300, seed=0)
    est = rogan_gladen(j, label, method="delta")
    assert 0.0 <= est.lower <= est.estimate <= est.upper <= 1.0
    assert est.details["sens"] > 0.7 and est.details["spec"] > 0.8


def test_bootstrap_close_to_delta_at_moderate_prevalence() -> None:
    j, label, _ = _population(0.25, 0.85, 0.9, N=3000, n=600, seed=1)
    d = rogan_gladen(j, label, method="delta")
    b = rogan_gladen(j, label, method="bootstrap", n_boot=2000, seed=0)
    assert b.estimate == pytest.approx(d.estimate)
    assert (b.upper - b.lower) == pytest.approx(d.upper - d.lower, rel=0.2)


def test_no_labeled_positive_means_sensitivity_is_unestimable() -> None:
    j = np.array([0, 1, 0, 0, 0, 0], dtype=float)
    label = np.array([0, np.nan, 0, np.nan, 0, np.nan])
    est = rogan_gladen(j, label)
    assert (est.lower, est.upper) == (0.0, 1.0)
    assert "sensitivity unestimable" in est.warnings[0]


def test_judge_must_be_binary() -> None:
    with pytest.raises(ValueError, match="binary"):
        rogan_gladen(np.array([0.5, 1.0]), np.array([1.0, np.nan]))


@pytest.mark.slow
def test_delta_coverage_at_moderate_prevalence() -> None:
    """At p=0.2 with 400 labels the asymptotics should hold: ~95% coverage."""
    hits = 0
    reps = 400
    for r in range(reps):
        j, label, _ = _population(0.2, 0.85, 0.9, N=4000, n=400, seed=100 + r)
        est = rogan_gladen(j, label)
        hits += est.lower <= 0.2 <= est.upper
    # binomial SE of coverage at 400 reps ~ 1.1pp; allow 3.5 SE
    assert abs(hits / reps - 0.95) < 0.04
