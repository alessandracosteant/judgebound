"""RLA-literature stratified bounds: Fisher, intersection supermartingales, betting + Sidak."""

from __future__ import annotations

import itertools
import math

import numpy as np
import pytest
from scipy import stats

from judgebound.estimators.bounds import hypergeom_upper
from judgebound.estimators.rla import (
    StratumTSM,
    _minplus,
    _union_min,
    betting_lower_mean,
    stratified_rla,
    uits_greedy_draw,
)
from oracles.confseq_betting import betting_mart, lambda_aKelly, lambda_predmix_eb

# ------------------------------------------------------------------ oracles (confseq)


@pytest.mark.parametrize("seed", range(5))
def test_stratum_tsm_matches_confseq_betting_mart_with_agrapa(seed: int) -> None:
    rng = np.random.default_rng(seed)
    N, n = 60, 25
    y = (rng.random(N) < 0.3).astype(float)
    x = 1 - rng.permutation(y)[:n]  # X = 1 - Y, the papers' orientation
    tsm = StratumTSM(N, c=0.75)
    logs = []
    for v in x:
        tsm.update(1 - v)
        logs.append(tsm.log_m.copy())
    path = np.array(logs)  # (n, N + 1)
    for k in range(N + 1):
        m = (N - k) / N
        s_prev = np.append(0, np.cumsum(x)[:-1])
        eta_t = (N * m - s_prev) / (N - np.arange(n))
        if (eta_t < 0).any() or (eta_t > 1).any():
            continue  # confseq treats these as impossible point nulls; skip
        ref = betting_mart(
            x,
            m,
            theta=1,
            N=N,
            lambdas_fn_positive=lambda xx, mm: np.maximum(
                lambda_aKelly(xx, mm, N=N, trunc_scale=0.75), 0
            ),
            trunc_scale=0.75,
            m_trunc=True,
        )
        np.testing.assert_allclose(np.exp(path[:, k]), ref, rtol=1e-10)


@pytest.mark.parametrize("seed", range(4))
def test_betting_lower_bound_matches_confseq(seed: int) -> None:
    """Our WoR betting LCB = smallest m on the k/N grid never rejected by confseq's
    positive capital process with predictable-mixture bets (theta = 1, one-sided)."""
    rng = np.random.default_rng(10 + seed)
    N, n, alpha = 120, 40, 0.05
    pop = (rng.random(N) < 0.85).astype(float)
    x = rng.permutation(pop)[:n]
    ours = betting_lower_mean(x, N, alpha)
    kept = []
    for k in range(N + 1):
        cap = betting_mart(
            x,
            k / N,
            theta=1,
            N=N,
            lambdas_fn_positive=lambda xx, mm: lambda_predmix_eb(xx, alpha=alpha, fixed_n=n),
            trunc_scale=1,
            m_trunc=False,
        )
        if not (cap >= 1 / alpha).any():
            kept.append(k / N)
    assert ours == pytest.approx(min(kept))


# ------------------------------------------------------------------ closed forms


def test_fisher_with_one_stratum_is_the_exact_hypergeometric_bound() -> None:
    """chi^2_2 tail of -2 log p is p itself, so Fisher = exact bound for one stratum."""
    rng = np.random.default_rng(3)
    for _ in range(20):
        N = int(rng.integers(20, 300))
        n = int(rng.integers(1, N))
        x = int(rng.integers(0, n + 1))
        label = np.full(N, np.nan)
        label[:n] = np.r_[np.ones(x), np.zeros(n - x)]
        est = stratified_rla(np.zeros(N), label, method="fisher")
        assert est.details["upper_count"] == hypergeom_upper(x, n, N, 0.05)


def test_uits_with_one_stratum_is_the_single_tsm_bound() -> None:
    rng = np.random.default_rng(4)
    N = 200
    y = (rng.random(N) < 0.1).astype(float)
    label = np.full(N, np.nan)
    label[:50] = y[:50]
    tsm = StratumTSM(N)
    for v in y[:50]:
        tsm.update(float(v))
    ev = tsm.evidence()
    suffix = np.minimum.accumulate(ev[::-1])[::-1]
    expected = int(np.flatnonzero(suffix < math.log(20)).max())
    assert stratified_rla(np.zeros(N), label, method="uits").details["upper_count"] == expected


def test_minplus_matches_brute_force() -> None:
    rng = np.random.default_rng(5)
    arrays = [rng.random(6), rng.random(4), rng.random(5)]
    arrays[1][2] = np.inf
    G, _ = _union_min(arrays)
    for k in range(G.size):
        best = min(
            (
                sum(a[i] for a, i in zip(arrays, combo, strict=True))
                for combo in itertools.product(*(range(a.size) for a in arrays))
                if sum(combo) == k
            ),
            default=np.inf,
        )
        assert G[k] == pytest.approx(best)
    c, arg = _minplus(arrays[0], arrays[2])
    for k in range(c.size):
        assert c[k] == pytest.approx(arrays[0][arg[k]] + arrays[2][k - arg[k]])


def test_census_and_unlabeled_strata() -> None:
    strata = np.repeat(["a", "b", "c"], [30, 10, 5])
    y = np.zeros(45)
    y[30:33] = 1  # 3 positives in b
    label = np.full(45, np.nan)
    label[:20] = 0  # a: 20 of 30 labeled, all negative
    label[30:40] = y[30:40]  # b: census
    for m in ("fisher", "uits", "betting-sidak"):
        est = stratified_rla(strata, label, method=m)
        # b contributes exactly 3, c (unlabeled) up to 5, a at most 10 unseen
        assert 8 <= est.details["upper_count"] <= 3 + 5 + 10
        assert est.details["strata_sharing_alpha"] == 1
        assert any("no labels" in w for w in est.warnings)


def test_only_one_sided_upper() -> None:
    with pytest.raises(NotImplementedError):
        stratified_rla(np.zeros(5), np.zeros(5), sides="two")


# ------------------------------------------------------------------ validity


def _fisher_upper(x: tuple[int, ...], n: tuple[int, ...], N: tuple[int, ...]) -> int:
    strata = np.concatenate([np.full(Nh, f"s{h}") for h, Nh in enumerate(N)])
    label = np.full(sum(N), np.nan)
    start = 0
    for xh, nh, Nh in zip(x, n, N, strict=True):
        label[start : start + nh] = np.r_[np.ones(xh), np.zeros(nh - xh)]
        start += Nh
    return int(stratified_rla(strata, label, method="fisher").details["upper_count"])


@pytest.mark.slow
def test_fisher_union_bound_has_exact_finite_sample_coverage() -> None:
    """Exhaustive: for every (K1, K2), P(upper >= K1 + K2) >= 95%. Fisher is order-free,
    so the probability is a sum over the product of two hypergeometric laws."""
    N, n = (12, 8), (4, 3)
    uppers = {
        (x1, x2): _fisher_upper((x1, x2), n, N) for x1 in range(n[0] + 1) for x2 in range(n[1] + 1)
    }
    worst = 1.0
    for K1 in range(N[0] + 1):
        for K2 in range(N[1] + 1):
            cover = sum(
                stats.hypergeom.pmf(x1, N[0], K1, n[0]) * stats.hypergeom.pmf(x2, N[1], K2, n[1])
                for (x1, x2), u in uppers.items()
                if u >= K1 + K2
            )
            worst = min(worst, cover)
    assert worst >= 0.95 - 1e-12


@pytest.mark.slow
@pytest.mark.parametrize("method", ["uits", "betting-sidak"])
def test_order_dependent_methods_cover_in_simulation(method: str) -> None:
    rng = np.random.default_rng(11)
    strata = np.repeat(["lo", "hi"], [300, 40])
    y = np.r_[(rng.random(300) < 0.02), (rng.random(40) < 0.4)].astype(float)
    reps, hits = 400, 0
    for _ in range(reps):
        label = np.full(y.size, np.nan)
        order = np.full(y.size, np.nan)
        idx = np.r_[rng.choice(300, 30, replace=False), 300 + rng.choice(40, 10, replace=False)]
        label[idx] = y[idx]
        order[idx] = rng.permutation(idx.size) + 1
        hits += stratified_rla(strata, label, order, method=method).upper >= y.mean()
    # finite-sample valid at 95% one-sided: allow 3 MC standard errors
    assert hits / reps >= 0.95 - 3 * math.sqrt(0.95 * 0.05 / reps)


def test_greedy_draw_respects_budget_and_population() -> None:
    rng = np.random.default_rng(0)
    pop = {"a": np.r_[np.ones(3), np.zeros(97)], "b": np.r_[np.ones(10), np.zeros(10)]}
    drawn = uits_greedy_draw(pop, 30, rng=rng)
    assert len(drawn) == 30
    for h in pop:
        vals = [v for s, v, _ in drawn if s == h]
        idx = [i for s, _, i in drawn if s == h]
        assert len(set(idx)) == len(idx)  # without replacement
        assert vals == [pop[h][i] for i in idx]
    assert {s for s, _, _ in drawn[:4]} == {"a", "b"}  # warm-up round robin


@pytest.mark.slow
def test_greedy_adaptive_design_covers() -> None:
    """Adaptive selection is predictable, so the UI-TS bound stays valid."""
    rng = np.random.default_rng(12)
    pop = {"lo": (rng.random(250) < 0.02).astype(float), "hi": (rng.random(40) < 0.4).astype(float)}
    truth = sum(v.sum() for v in pop.values()) / 290
    reps, hits = 200, 0
    for _ in range(reps):
        drawn = uits_greedy_draw(pop, 40, rng=rng, refresh=5)
        full_strata = np.concatenate([np.full(v.size, h) for h, v in pop.items()])
        label = np.full(290, np.nan)
        order = np.full(290, np.nan)
        offset = {"lo": 0, "hi": 250}
        for t, (h, v, i) in enumerate(drawn, start=1):
            label[offset[h] + i] = v
            order[offset[h] + i] = t
        hits += stratified_rla(full_strata, label, order, method="uits").upper >= truth
    assert hits / reps >= 0.95 - 3 * math.sqrt(0.95 * 0.05 / reps)


def test_scalar_path_reproduces_the_vectorized_tsm() -> None:
    rng = np.random.default_rng(21)
    N = 80
    y = rng.permutation((rng.random(N) < 0.2).astype(float))[:30]
    tsm = StratumTSM(N)
    for v in y:
        tsm.update(float(v))
    for k in (0, 5, 16, 40):
        z = tsm.terms_at(k)
        if np.isfinite(tsm.log_m[k]):
            assert np.log(z).sum() == pytest.approx(tsm.log_m[k], abs=1e-9)
