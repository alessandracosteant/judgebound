"""Strata, allocations (uniform / Neyman / min-upper) and drawing the label sample."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from judgebound.estimators import stratified_ht
from judgebound.sampling import (
    allocate,
    assign_strata,
    default_prior,
    draw_sample,
    expected_upper_count,
    parse_bands,
)


def test_parse_and_assign_bands_with_missing_stratum() -> None:
    bands = parse_bands("1|2-3|4-6|7-10")
    assert [b.name for b in bands] == ["1", "2-3", "4-6", "7-10"]
    s = assign_strata(np.array([1, 2, 3, 5, 10, np.nan, 7]), bands)
    assert s.tolist() == ["1", "2-3", "2-3", "4-6", "7-10", "missing", "7-10"]


def test_bands_must_cover_the_scale_without_overlap() -> None:
    with pytest.raises(ValueError, match="overlap"):
        parse_bands("1-3|3-10")
    with pytest.raises(ValueError, match="not covered"):
        assign_strata(np.array([11.0]), parse_bands("1|2-10"))


def test_default_prior_is_the_rescaled_band_midpoint() -> None:
    prior = default_prior(parse_bands("1|2-3|4-6|7-10"))
    assert prior["1"] == 0.0
    assert prior["7-10"] == pytest.approx((8.5 - 1) / 9)
    assert prior["missing"] == 0.5


@settings(max_examples=50, deadline=None)
@given(
    sizes=st.lists(st.integers(1, 60), min_size=1, max_size=5),
    data=st.data(),
    method=st.sampled_from(["proportional", "neyman", "min-upper"]),
)
def test_allocation_spends_the_budget_and_respects_caps(
    sizes: list[int], data: st.DataObject, method: str
) -> None:
    N_h = {f"s{i}": n for i, n in enumerate(sizes)}
    budget = data.draw(st.integers(0, sum(sizes)))
    prior = {h: data.draw(st.floats(0, 1)) for h in N_h}
    n_h = allocate(N_h, budget, method=method, prior=prior)
    assert sum(n_h.values()) == budget
    assert all(0 <= n_h[h] <= N_h[h] for h in N_h)


def test_proportional_allocation() -> None:
    n_h = allocate({"a": 800, "b": 200}, 50, method="proportional", prior={"a": 0.0, "b": 0.5})
    assert n_h == {"a": 40, "b": 10}


def test_neyman_allocation_is_proportional_to_n_times_sigma() -> None:
    N_h = {"a": 800, "b": 200}
    prior = {"a": 0.01, "b": 0.5}
    n_h = allocate(N_h, 100, method="neyman", prior=prior)
    w = {h: N_h[h] * np.sqrt(prior[h] * (1 - prior[h])) for h in N_h}
    expected_b = 100 * w["b"] / (w["a"] + w["b"])
    assert abs(n_h["b"] - expected_b) <= 1


@pytest.mark.parametrize("method", ["neyman", "min-upper"])
def test_every_stratum_gets_at_least_one_label(method: str) -> None:
    """Regression: a greedy min-upper once left high-prior strata with 0 labels."""
    N_h = {"1": 472, "2-3": 232, "4-6": 147, "7-10": 14}
    n_h = allocate(N_h, 60, method=method, prior=default_prior(parse_bands("1|2-3|4-6|7-10")))
    assert all(v >= 1 for v in n_h.values())


def test_min_upper_is_the_exact_optimum_on_a_small_case() -> None:
    from itertools import product

    N_h, prior, budget = {"a": 40, "b": 12, "c": 6}, {"a": 0.0, "b": 0.3, "c": 0.8}, 9
    alpha = 0.05 / 3  # one-sided 95%, split over 3 strata (allocate default)
    got = allocate(N_h, budget, method="min-upper", prior=prior)

    def eu(n: dict[str, int]) -> float:
        return sum(expected_upper_count(N_h[h], prior[h] * N_h[h], n[h], alpha) for h in N_h)

    best = min(
        (
            dict(zip(N_h, c, strict=True))
            for c in product(range(1, 10), repeat=3)
            if sum(c) == budget and all(c[i] <= list(N_h.values())[i] for i in range(3))
        ),
        key=eu,
    )
    assert eu(got) == pytest.approx(eu(best))


def test_expected_upper_count_edge_cases() -> None:
    assert expected_upper_count(N=30, K=4.0, n=0, alpha=0.025) == 30  # nothing labeled
    assert expected_upper_count(N=30, K=4.0, n=30, alpha=0.025) == pytest.approx(4.0)  # census
    lo = expected_upper_count(N=865, K=8.0, n=50, alpha=0.025)
    hi = expected_upper_count(N=865, K=9.0, n=50, alpha=0.025)
    mid = expected_upper_count(N=865, K=8.65, n=50, alpha=0.025)
    assert lo < mid < hi  # linear interpolation in non-integer K


def test_min_upper_beats_neyman_on_expected_upper_bound() -> None:
    """Neyman minimizes variance; the min-upper allocation minimizes what we report."""
    N_h, prior = {"neg": 840, "pos": 25}, {"neg": 0.001, "pos": 0.31}
    alpha = 0.05 / 2  # one-sided 95%, split over 2 strata (allocate default)

    def eu(n_h: dict[str, int]) -> float:
        return sum(expected_upper_count(N_h[h], prior[h] * N_h[h], n_h[h], alpha) for h in N_h)

    ney = allocate(N_h, 50, method="neyman", prior=prior)
    mu = allocate(N_h, 50, method="min-upper", prior=prior)
    assert eu(mu) <= eu(ney)


def test_draw_sample_counts_probabilities_and_determinism() -> None:
    df = pd.DataFrame(
        {"transcript_id": [f"t{i}" for i in range(100)], "stratum": ["a"] * 90 + ["b"] * 10}
    )
    s1 = draw_sample(df, {"a": 9, "b": 5}, seed=42)
    s2 = draw_sample(df, {"a": 9, "b": 5}, seed=42)
    assert s1.equals(s2)
    assert s1.groupby("stratum").size().to_dict() == {"a": 9, "b": 5}
    pi = s1.groupby("stratum")["inclusion_prob"].first().to_dict()
    assert pi == {"a": pytest.approx(0.1), "b": pytest.approx(0.5)}
    assert s1["transcript_id"].is_unique
    # labeling order is shuffled across strata, so the labeler cannot infer the stratum
    assert s1["stratum"].tolist() != sorted(s1["stratum"].tolist())


@pytest.mark.slow
def test_end_to_end_stratified_design_is_unbiased() -> None:
    """Bands of a 1-10 judge score -> min-upper allocation -> draw -> HT estimate.
    Averaged over draws the HT estimate equals the finite-population prevalence."""
    rng = np.random.default_rng(0)
    N = 865
    y = (rng.random(N) < 0.02).astype(float)
    score = np.where(y == 1, rng.integers(4, 11, N), rng.choice([1, 1, 1, 1, 2, 3, 5], N))
    strata = assign_strata(score.astype(float), parse_bands("1|2-3|4-6|7-10"))
    df = pd.DataFrame({"transcript_id": np.arange(N).astype(str), "stratum": strata})
    N_h = df["stratum"].value_counts().to_dict()
    n_h = allocate(N_h, 60, method="min-upper", prior=default_prior(parse_bands("1|2-3|4-6|7-10")))
    ests = []
    for r in range(1500):
        sample = draw_sample(df, n_h, seed=r)
        label = np.full(N, np.nan)
        idx = sample["transcript_id"].astype(int).to_numpy()
        label[idx] = y[idx]
        ests.append(stratified_ht(strata, label).estimate)
    ests_arr = np.array(ests)
    se_mc = ests_arr.std(ddof=1) / np.sqrt(ests_arr.size)
    assert abs(ests_arr.mean() - y.mean()) < 4 * se_mc
