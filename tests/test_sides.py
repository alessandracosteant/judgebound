"""One-sided upper bounds: the default of `plan` and of the report.

A one-sided 95% upper bound is the upper end of a two-sided 90% interval, for every
estimator, and its lower end is 0.
"""

from __future__ import annotations

from collections.abc import Callable

import numpy as np
import pytest

from judgebound.estimators import (
    Estimate,
    cluster_ppi_mean,
    naive_cluster_t,
    naive_cluster_wilson,
    naive_wilson,
    ppi_mean,
    rogan_gladen,
    stratified_ht,
)

rng = np.random.default_rng(0)
N = 600
seeds = np.repeat(np.arange(120), 5)
y = (rng.random(N) < 0.15).astype(float)
f = np.clip(0.6 * y + 0.15 + 0.1 * rng.standard_normal(N), 0, 1)
j = (f > 0.45).astype(float)
label = np.where(rng.random(N) < 0.2, y, np.nan)
strata = np.where(f > 0.45, "hi", "lo")

CASES: dict[str, Callable[[float, str], Estimate]] = {
    "naive_wilson": lambda c, s: naive_wilson(j, c, sides=s),
    "naive_cluster_t": lambda c, s: naive_cluster_t(f, seeds, c, sides=s),
    "naive_cluster_wilson": lambda c, s: naive_cluster_wilson(j, seeds, c, sides=s),
    "rg_delta": lambda c, s: rogan_gladen(j, label, seeds, confidence=c, sides=s),
    "rg_boot": lambda c, s: rogan_gladen(
        j, label, seeds, confidence=c, method="bootstrap", n_boot=500, seed=1, sides=s
    ),
    "ppi": lambda c, s: ppi_mean(f, label, confidence=c, sides=s),
    "cluster_ppi": lambda c, s: cluster_ppi_mean(f, label, seeds, confidence=c, sides=s),
    "ht_exact": lambda c, s: stratified_ht(strata, label, confidence=c, sides=s),
    "ht_jeffreys": lambda c, s: stratified_ht(
        strata, label, confidence=c, interval="jeffreys", sides=s
    ),
}


@pytest.mark.parametrize("name", list(CASES))
def test_one_sided_95_equals_upper_end_of_two_sided_90(name: str) -> None:
    one = CASES[name](0.95, "upper")
    two = CASES[name](0.90, "two")
    assert one.upper == pytest.approx(two.upper, abs=1e-12)
    assert one.lower == 0.0
    assert one.sides == "upper"


@pytest.mark.parametrize("name", list(CASES))
def test_one_sided_bound_is_tighter_than_two_sided_at_same_level(name: str) -> None:
    assert CASES[name](0.95, "upper").upper <= CASES[name](0.95, "two").upper + 1e-12


def test_bad_sides_value() -> None:
    with pytest.raises(ValueError, match="sides"):
        naive_wilson(j, sides="lower")


def test_labels_only_estimators() -> None:
    from judgebound.estimators import (
        uniform_betting,
        uniform_cp,
        uniform_hypergeom,
        uniform_kish_cp,
    )

    lab = np.full(N, np.nan)
    pick = rng.choice(N, 80, replace=False)
    lab[pick] = y[pick]
    order = np.full(N, np.nan)
    order[pick] = np.arange(1, 81)
    x = int(np.nansum(lab))
    cp = uniform_cp(lab)
    from scipy import stats

    assert cp.upper == pytest.approx(float(stats.beta.isf(0.05, x + 1, 80 - x)))
    hg = uniform_hypergeom(lab)
    assert hg.upper <= cp.upper + 1e-12  # FPC can only help
    assert uniform_betting(lab, order).upper >= hg.upper - 1e-12  # exact is the floor
    kish = uniform_kish_cp(lab, seeds)
    assert kish.details["n_eff"] <= 80
