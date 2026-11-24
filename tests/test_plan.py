"""`judgebound plan`: expected upper bound for a labeling budget, and labels needed."""

from __future__ import annotations

import itertools

import pytest

from judgebound.plan import expected_upper, labels_needed, plan


def test_reference_case_from_the_brief() -> None:
    """p=1%, sens 0.90, spec 0.98, N=865 (173 seeds x 5), 50 labels.

    Default: one-sided 95% upper bound, exact for the finite population. With 50 uniform
    labels only ~0.5 positives are expected, so the bound is driven by the rule of three
    (~3/n), not by the true 1%: about 7.2%.
    """
    res = plan(p=0.01, sens=0.90, spec=0.98, N=865, n_seeds=173, budget=50)
    assert res.sides == "upper"
    assert 0.070 <= res.design("uniform").expected_upper <= 0.074


def test_reference_case_two_sided() -> None:
    """Same case, upper end of a two-sided 95% interval: about 8.5% (Phase 1 default)."""
    res = plan(p=0.01, sens=0.90, spec=0.98, N=865, n_seeds=173, budget=50, sides="two")
    assert 0.08 <= res.design("uniform").expected_upper <= 0.09


def test_expected_upper_decreases_with_budget() -> None:
    vals = [
        expected_upper("uniform", p=0.01, sens=0.9, spec=0.98, N=865, n_seeds=173, budget=b)
        for b in (25, 50, 100, 200, 400)
    ]
    assert all(a > b for a, b in itertools.pairwise(vals))


def test_census_recovers_the_truth() -> None:
    v = expected_upper("uniform", p=0.01, sens=0.9, spec=0.98, N=865, n_seeds=173, budget=865)
    assert v == pytest.approx(0.01)


def test_labels_needed_is_the_smallest_budget_meeting_the_target() -> None:
    kw = dict(p=0.01, sens=0.9, spec=0.98, N=865, n_seeds=173)
    n = labels_needed("uniform", target=0.03, **kw)
    assert n is not None
    assert expected_upper("uniform", budget=n, **kw) <= 0.03
    assert expected_upper("uniform", budget=n - 1, **kw) > 0.03


def test_unreachable_target_returns_none() -> None:
    kw = dict(p=0.01, sens=0.9, spec=0.98, N=865, n_seeds=173)
    assert labels_needed("uniform", target=0.005, **kw) is None  # below the truth


def test_min_upper_stratified_never_worse_than_neyman() -> None:
    res = plan(p=0.01, sens=0.90, spec=0.98, N=865, n_seeds=173, budget=50)
    assert (
        res.design("stratified-min-upper").expected_upper
        <= res.design("stratified-neyman").expected_upper
    )


def test_icc_widens_the_superpopulation_bound() -> None:
    kw = dict(p=0.05, sens=0.9, spec=0.98, N=865, n_seeds=40, budget=200)
    a = expected_upper("uniform-superpopulation", icc=0.0, **kw)
    b = expected_upper("uniform-superpopulation", icc=0.3, **kw)
    assert b > a


def test_inputs_are_validated() -> None:
    with pytest.raises(ValueError):
        plan(p=1.5, sens=0.9, spec=0.98, N=865, n_seeds=173, budget=50)
    with pytest.raises(ValueError):
        plan(p=0.01, sens=0.9, spec=0.98, N=865, n_seeds=173, budget=900)
