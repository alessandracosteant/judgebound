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


def test_cell_keys_are_stable_and_distinct() -> None:
    a = Scenario(p=0.01, sens=0.9, spec=0.98, rho=0.1, n=50)
    b = Scenario(p=0.01, sens=0.9, spec=0.98, rho=0.1, n=50, family="judge-seed", judge_seed_sd=1.0)
    assert a.key() == "base_p0.01_se0.9_sp0.98_rho0.1_n50"
    assert a.key() != b.key()


def test_informative_refusals() -> None:
    scn = Scenario(
        p=0.3,
        sens=0.9,
        spec=0.98,
        rho=0.0,
        n=50,
        seeds=4000,
        family="informative-refusal",
        refusal=0.02,
        refusal_pos=0.10,
    )
    pop = generate(scn, np.random.default_rng(4))
    miss = np.isnan(pop.score)
    assert miss[pop.y == 1].mean() == pytest.approx(0.10, abs=0.01)
    assert miss[pop.y == 0].mean() == pytest.approx(0.02, abs=0.005)


def test_seed_shared_judge_error_correlates_false_positives_within_seed() -> None:
    def icc_fp(sd: float) -> float:
        scn = Scenario(
            p=0.0001, sens=0.9, spec=0.9, rho=0.0, n=50, seeds=5000, judge_seed_sd=sd, refusal=0.0
        )
        pop = generate(scn, np.random.default_rng(5))
        fp = (pop.score >= 4).astype(float).reshape(5000, 5)
        msb = 5 * fp.mean(1).var(ddof=1)
        msw = fp.var(1, ddof=1).mean()
        return float((msb - msw) / (msb + 4 * msw))

    assert abs(icc_fp(0.0)) < 0.02
    assert icc_fp(1.0) > 0.05


def test_fixed_configurations() -> None:
    from judgebound.simulation import FIXED_CONFIGS, fixed_seed_rates

    means = {c: fixed_seed_rates(c).mean() for c in FIXED_CONFIGS}
    assert means["homogeneous"] == pytest.approx(0.01)
    assert means["few-high"] == pytest.approx(1.8 / 173)
    assert means["one-seed"] == pytest.approx(1 / 173)
    assert np.array_equal(fixed_seed_rates("beta-draw"), fixed_seed_rates("beta-draw"))


def test_conditional_cells_fix_what_they_claim() -> None:
    from judgebound.simulation import fixed_seed_rates

    seeds_cell = Scenario(
        p=0.01,
        sens=0.9,
        spec=0.98,
        rho=0.0,
        n=25,
        family="conditional",
        config="one-seed",
        fix="seeds",
    )
    rows = list(run_replicate(seeds_cell, 0, np.random.default_rng(6), two_sided=False))
    e2 = {r["truth"] for r in rows if r["estimand"] == "seeds"}
    assert len(e2) == 1
    assert e2.pop() == pytest.approx(fixed_seed_rates("one-seed").mean())

    pop_cell = Scenario(
        p=0.01,
        sens=0.9,
        spec=0.98,
        rho=0.0,
        n=25,
        family="conditional",
        config="few-high",
        fix="population",
    )
    fixed = generate(pop_cell, np.random.default_rng(7), p_s=fixed_seed_rates("few-high"))
    t1 = {
        r["truth"]
        for r in run_replicate(
            pop_cell, 0, np.random.default_rng(8), two_sided=False, fixed_population=fixed
        )
        if r["estimand"] == "finite"
    }
    t2 = {
        r["truth"]
        for r in run_replicate(
            pop_cell, 1, np.random.default_rng(9), two_sided=False, fixed_population=fixed
        )
        if r["estimand"] == "finite"
    }
    assert t1 == t2 == {fixed.y.mean()}


def test_informative_bands_arm_keeps_the_calibrated_marginals_and_is_monotone() -> None:
    from dataclasses import replace

    from judgebound.simulation import cells

    scn = replace(cells("informative-bands")[0], seeds=200_000, rho=0.0, refusal=0.0)
    pop = generate(scn, np.random.default_rng(11))
    s, y = pop.score, pop.y
    pos, neg = s >= 4, s < 4
    assert (s[pos] >= 7).mean() == pytest.approx(0.26, abs=0.01)
    assert ((s[neg] >= 2) & (s[neg] <= 3)).mean() == pytest.approx(0.003, abs=0.0003)
    band = np.select([s == 1, s <= 3, s <= 6], ["1", "2-3", "4-6"], "7-10")
    ppv = [y[band == b].mean() for b in ("1", "2-3", "4-6", "7-10")]
    assert ppv == sorted(ppv)
    assert ppv[3] == pytest.approx(0.721, abs=0.02)
    assert ppv[2] == pytest.approx(0.169, abs=0.02)
