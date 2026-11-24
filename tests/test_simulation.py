"""The simulation's data-generating process (not the study's results)."""

from __future__ import annotations

import numpy as np
import pytest

from judgebound.estimands import METHODS
from judgebound.simulation import DESIGNS, Scenario, _judge_scores, generate, run_replicate


def test_judge_model_hits_sensitivity_and_specificity() -> None:
    rng = np.random.default_rng(0)
    y = (rng.random(400_000) < 0.3).astype(float)
    s = _judge_scores(y, 0.9, 0.98, rng)
    assert ((s >= 4) & (y == 1)).sum() / (y == 1).sum() == pytest.approx(0.9, abs=0.003)
    assert ((s < 4) & (y == 0)).sum() / (y == 0).sum() == pytest.approx(0.98, abs=0.001)
    assert set(np.unique(s)) <= set(range(1, 11))


@pytest.mark.parametrize("rho", [0.1, 0.3])
def test_beta_seed_rates_have_the_requested_mean_and_icc(rho: float) -> None:
    rng = np.random.default_rng(1)
    scn = Scenario(p=0.05, sens=0.9, spec=0.98, rho=rho, n=50, seeds=6000, epochs=5)
    pop = generate(scn, rng)
    Y = pop.y.reshape(scn.seeds, scn.epochs)
    m = scn.epochs
    msb = m * Y.mean(1).var(ddof=1)
    msw = Y.var(1, ddof=1).mean()
    icc = (msb - msw) / (msb + (m - 1) * msw)
    assert pop.p_s.mean() == pytest.approx(0.05, abs=0.003)
    assert icc == pytest.approx(rho, abs=0.04)


def test_rho_zero_means_identical_seed_rates_and_refusals_are_missing() -> None:
    pop = generate(Scenario(p=0.2, sens=0.9, spec=0.98, rho=0.0, n=50), np.random.default_rng(2))
    assert np.all(pop.p_s == 0.2)
    assert 0.0 < np.isnan(pop.score).mean() < 0.05


def test_replicate_rows_cover_every_design_and_only_declared_estimands() -> None:
    scn = Scenario(p=0.05, sens=0.9, spec=0.98, rho=0.1, n=50)
    rows = list(run_replicate(scn, 0, np.random.default_rng(3), two_sided=False))
    assert {r["design"] for r in rows} == set(DESIGNS)
    for r in rows:
        assert r["estimand"] in {e.value for e in METHODS[r["method"]].estimands}
    names = {(r["design"], r["method"]) for r in rows}
    assert ("uniform", "naive-wilson") in names and ("neyman", "naive-wilson") not in names
    assert ("min-upper", "ht-uits") in names and ("uniform", "ht-uits") not in names
