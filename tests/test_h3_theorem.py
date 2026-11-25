"""scripts/h3_theorem.py: the lemma E[z^K] <= (1-(1-z)p̄)^n and the CP corollary, exactly."""

from __future__ import annotations

import importlib.util
import itertools
from pathlib import Path

import numpy as np
import pytest
from hypothesis import given, settings
from hypothesis import strategies as st
from scipy import stats

from judgebound.estimators.labels_only import cp_proven_up_to, uniform_cp

ROOT = Path(__file__).parents[1]
spec = importlib.util.spec_from_file_location("h3_theorem", ROOT / "scripts" / "h3_theorem.py")
assert spec is not None and spec.loader is not None
h3 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(h3)


def brute_force_pmf(p_s: np.ndarray, m: int, n: int) -> np.ndarray:
    """Exact pmf of K by enumerating every n-subset of the N = S*m transcripts."""
    p = np.repeat(p_s, m)
    subsets = list(itertools.combinations(range(p.size), n))
    pmf = np.zeros(n + 1)
    for sub in subsets:
        pb = np.array([1.0])
        for i in sub:  # Poisson-binomial pmf of the labeled transcripts
            pb = np.convolve(pb, [1 - p[i], p[i]])
        pmf += pb
    return pmf / len(subsets)


@pytest.mark.parametrize("n,pbar", [(20, 0.08), (50, 0.03), (200, 0.01), (400, 0.01), (100, 0.2)])
def test_k_star_is_exactly_the_cp_failure_set(n: int, pbar: float) -> None:
    ks = h3.k_star(n, pbar)
    for k in range(n + 1):
        lab = np.r_[np.ones(k), np.zeros(n - k)]
        assert (uniform_cp(lab).upper < pbar) == (k <= ks)


def test_two_level_formulas_match_enumeration() -> None:
    s, m, n, j, p_h, p_l = 4, 2, 3, 1, 0.7, 0.1
    pmf = brute_force_pmf(np.array([p_h] + [p_l] * (s - j)), m, n)
    for k in range(n + 1):
        assert h3.two_level_cdf(k, n, j, p_h, p_l, s, m) == pytest.approx(pmf[: k + 1].sum())
    for z in (0.0, 0.3, 0.9):
        assert h3.two_level_pgf(z, n, j, p_h, p_l, s, m) == pytest.approx(
            (pmf * z ** np.arange(n + 1)).sum()
        )


@settings(max_examples=40, deadline=None)
@given(
    p_s=st.lists(st.floats(0, 1), min_size=4, max_size=4),
    n=st.integers(1, 8),
    z=st.floats(0, 1),
)
def test_lemma_on_arbitrary_heterogeneous_populations(p_s: list[float], n: int, z: float) -> None:
    """Any p_s (not only two-level), balanced m = 2, exact by enumeration."""
    p = np.array(p_s)
    pmf = brute_force_pmf(p, 2, n)
    pgf = float((pmf * z ** np.arange(n + 1)).sum())
    assert pgf <= (1 - (1 - z) * p.mean()) ** n + 1e-12


@pytest.mark.parametrize(
    "j,p_h,p_l,n",
    [(170, 0.005, 0.003, 700), (3, 0.6, 0.0, 400), (1, 1.0, 0.0, 600), (20, 0.1, 0.001, 300)],
)
def test_failure_probability_below_binomial(j: int, p_h: float, p_l: float, n: int) -> None:
    pbar = (j * p_h + (h3.S - j) * p_l) / h3.S
    ks = h3.k_star(n, pbar)
    assert ks >= 0
    p_fail = h3.two_level_cdf(ks, n, j, p_h, p_l)
    assert p_fail <= stats.binom.cdf(ks, n, pbar) + 1e-12 < h3.ALPHA


def test_corollary_constants() -> None:
    assert h3.n_max_corollary(0.01) == 472
    assert h3.lambda_star() == pytest.approx(4.7439, abs=1e-3)
    # n p̄ within the corollary region: failures only at K = 0
    assert h3.k_star(472, 0.01) == 0 and h3.k_star(473, 0.01) == 1


def test_closed_form_of_the_regime() -> None:
    """P_Bin(n, p)(X <= 1) >= alpha  <=>  p <= U_CP(1; n)."""
    expected = {25: 0.17612, 50: 0.09140, 100: 0.04656, 200: 0.02350, 400: 0.01180}
    for n, u in expected.items():
        x = cp_proven_up_to(n)
        assert x == pytest.approx(u, abs=5e-5)
        assert stats.binom.cdf(1, n, x * (1 - 1e-9)) >= h3.ALPHA
        assert stats.binom.cdf(1, n, x * (1 + 1e-6)) < h3.ALPHA
        assert h3.k_star(n, x * (1 - 1e-9)) <= 0 and h3.k_star(n, x * (1 + 1e-6)) == 1
