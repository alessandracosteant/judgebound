"""The method registry: every declared method runs on its design, for its estimands."""

from __future__ import annotations

import numpy as np
import pytest

from judgebound.estimands import METHODS, Estimand, methods_for
from judgebound.methods import LabeledData, run_for_estimand, run_method


def _data(stratified: bool) -> LabeledData:
    rng = np.random.default_rng(0)
    N = 400
    seed = np.repeat(np.arange(80), 5).astype(str)
    y = (rng.random(N) < 0.1).astype(float)
    score = np.where(y == 1, rng.integers(5, 11, N), rng.integers(1, 5, N)).astype(float)
    score[::50] = np.nan  # refusals
    label = np.full(N, np.nan)
    pick = rng.choice(N, 60, replace=False)
    label[pick] = y[pick]
    order = np.full(N, np.nan)
    order[pick] = np.arange(1, 61)
    stratum = None
    if stratified:
        stratum = np.where(np.isnan(score), "missing", np.where(score >= 5, "hi", "lo"))
    return LabeledData(score, seed, label, order, stratum, threshold=5.0)


@pytest.mark.parametrize("estimand", list(Estimand))
@pytest.mark.parametrize("stratified", [False, True])
def test_every_applicable_method_runs(estimand: Estimand, stratified: bool) -> None:
    d = _data(stratified)
    got = {e.method for e in run_for_estimand(estimand, d)}
    expected = {
        m
        for m in methods_for(estimand)
        if METHODS[m].design in ("judge-only", "stratified" if stratified else "uniform")
    }
    assert got == expected
    for e in run_for_estimand(estimand, d):
        assert 0.0 <= e.lower <= e.upper <= 1.0
        assert e.sides == "upper"


def test_every_method_declares_at_least_one_estimand_and_a_guarantee() -> None:
    for info in METHODS.values():
        assert info.estimands
        assert info.guarantee in {"exact", "asymptotic", "approximate", "conjectured"}


def test_design_mismatch_returns_none() -> None:
    assert run_method("ht-fisher", _data(stratified=False)) is None
    assert run_method("ppi++", _data(stratified=True)) is None


def test_finite_estimand_only_lists_finite_sample_or_approximate_methods() -> None:
    for m in methods_for(Estimand.FINITE):
        assert METHODS[m].guarantee in {"exact", "approximate"}
