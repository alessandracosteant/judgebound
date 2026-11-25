"""Planning a labeling budget before reading any transcript.

Given a guessed prevalence p, the judge's sensitivity/specificity at some threshold, the
number of judged transcripts N and of seeds, ``plan`` reports, for each design, the
*expected* ``confidence`` upper bound you will be able to report (one-sided by default;
``sides="two"`` gives the upper end of a two-sided interval)
after labeling ``budget`` transcripts, and how many labels a target upper bound needs.

Designs:

* ``uniform``: labels drawn uniformly; exact hypergeometric bound for the finite
  population of N transcripts. Seeds and ICC do not matter for this estimand.
* ``stratified-neyman`` / ``stratified-min-upper``: two strata, judge-positive and
  judge-negative (sizes implied by p, sens, spec), Neyman or min-upper allocation, exact
  per-stratum bounds combined by Bonferroni (``stratified_ht``).
* ``uniform-superpopulation``: the rate of the *process* that generated the transcripts,
  so seeds matter. Approximation: Clopper-Pearson with Kish's effective sample size
  n / (1 + (m - 1) * icc), m = expected labeled transcripts per labeled seed.

The expectation is over which transcripts get drawn, with the population fixed at its
expected composition. It is a planning number, not a guarantee.

Recommendation: ``uniform``. Its expected bound depends only on (p, budget, N). The
stratified rows depend on sens/spec, which are not known before labeling, and are
idealized: two strata only. The four score bands of ``suggest-labels`` also put refusals
and the 2-3 band in their own strata, which a large budget censuses too. In the
simulation study's reference case that is about 39 censused transcripts instead of 25,
so the study's crossing (about 190 labels) is later than the 160 this planner reports
(docs/report.md §8).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np
from scipy import stats

from judgebound.estimators._core import tails
from judgebound.sampling import allocate, expected_upper_count

__all__ = ["DESIGNS", "DesignResult", "PlanResult", "expected_upper", "labels_needed", "plan"]

DESIGNS = ("uniform", "stratified-neyman", "stratified-min-upper", "uniform-superpopulation")
RECOMMENDED = "uniform"


@dataclass(frozen=True)
class DesignResult:
    name: str
    expected_upper: float
    allocation: dict[str, int]
    labels_needed: int | None
    note: str


@dataclass(frozen=True)
class PlanResult:
    p: float
    sens: float
    spec: float
    N: int
    n_seeds: int
    budget: int
    confidence: float
    sides: str
    icc: float
    target: float | None
    judge_positive_rate: float
    designs: list[DesignResult] = field(default_factory=list)

    def design(self, name: str) -> DesignResult:
        for d in self.designs:
            if d.name == name:
                return d
        raise KeyError(name)


def _validate(
    p: float,
    sens: float,
    spec: float,
    N: int,
    n_seeds: int,
    budget: int,
    confidence: float,
    icc: float,
) -> None:
    for name, v in (("p", p), ("sens", sens), ("spec", spec), ("icc", icc)):
        if not 0.0 <= v <= 1.0:
            raise ValueError(f"{name} must be in [0, 1], got {v}")
    if not 0.0 < confidence < 1.0:
        raise ValueError(f"confidence must be in (0, 1), got {confidence}")
    if N < 1 or not 1 <= n_seeds <= N:
        raise ValueError(f"need N >= 1 and 1 <= n_seeds <= N (got N={N}, n_seeds={n_seeds})")
    if not 0 <= budget <= N:
        raise ValueError(f"budget must be in [0, N={N}], got {budget}")


def _judge_strata(
    p: float, sens: float, spec: float, N: int
) -> tuple[dict[str, int], dict[str, float]]:
    q = sens * p + (1 - spec) * (1 - p)
    n_pos = int(min(max(round(N * q), 0), N))
    sizes = {"judge-": N - n_pos, "judge+": n_pos}
    K = {
        "judge-": min(N * p * (1 - sens), sizes["judge-"]),
        "judge+": min(N * p * sens, sizes["judge+"]),
    }
    return sizes, K


def expected_upper(
    design: str,
    *,
    p: float,
    sens: float,
    spec: float,
    N: int,
    n_seeds: int,
    budget: int,
    confidence: float = 0.95,
    icc: float = 0.0,
    sides: str = "upper",
) -> float:
    """Expected upper end of the two-sided interval for one design (as a proportion)."""
    return _expected(design, p, sens, spec, N, n_seeds, budget, confidence, icc, sides)[0]


def _expected(
    design: str,
    p: float,
    sens: float,
    spec: float,
    N: int,
    n_seeds: int,
    budget: int,
    confidence: float,
    icc: float,
    sides: str,
) -> tuple[float, dict[str, int]]:
    _validate(p, sens, spec, N, n_seeds, budget, confidence, icc)
    alpha = tails(confidence, sides)[1]
    if design == "uniform":
        return expected_upper_count(N, p * N, budget, alpha) / N, {"all": budget}

    if design in ("stratified-neyman", "stratified-min-upper"):
        sizes, K = _judge_strata(p, sens, spec, N)
        prior = {h: (K[h] / sizes[h] if sizes[h] else 0.0) for h in sizes}
        method = design.removeprefix("stratified-")
        n_h = allocate(
            sizes, budget, method=method, prior=prior, confidence=confidence, sides=sides
        )
        sharing = sum(1 for h in sizes if 0 < n_h[h] < sizes[h])
        a = alpha / max(sharing, 1)
        tot = sum(expected_upper_count(sizes[h], K[h], n_h[h], a) for h in sizes)
        return min(tot / N, 1.0), n_h

    if design == "uniform-superpopulation":
        if budget == 0:
            return 1.0, {"all": 0}
        m_per_seed = N / n_seeds
        seeds_hit = n_seeds * (1 - (1 - 1 / n_seeds) ** budget)
        m_bar = budget / seeds_hit
        deff = 1 + (min(m_bar, m_per_seed) - 1) * icc
        n_eff = budget / deff
        xs = np.arange(budget + 1)
        pmf = stats.binom.pmf(xs, budget, p)
        x_eff = xs * n_eff / budget
        ups = np.where(
            xs == budget, 1.0, stats.beta.isf(alpha, x_eff + 1, np.maximum(n_eff - x_eff, 1e-12))
        )
        return float((pmf * ups).sum()), {"all": budget}

    raise ValueError(f"design must be one of {DESIGNS}, got {design!r}")


def labels_needed(
    design: str,
    *,
    target: float,
    p: float,
    sens: float,
    spec: float,
    N: int,
    n_seeds: int,
    confidence: float = 0.95,
    icc: float = 0.0,
    sides: str = "upper",
) -> int | None:
    """Smallest budget whose expected upper bound is <= target (bisection).

    ``None`` when even labeling all N transcripts does not reach the target. Bisection
    assumes the expected bound decreases with the budget, which holds up to the small
    discreteness of exact bounds; the returned n always satisfies
    E[upper](n) <= target < E[upper](n - 1).
    """

    def f(b: int) -> float:
        return expected_upper(
            design,
            p=p,
            sens=sens,
            spec=spec,
            N=N,
            n_seeds=n_seeds,
            budget=b,
            confidence=confidence,
            icc=icc,
            sides=sides,
        )

    if f(N) > target:
        return None
    lo, hi = 0, N  # f(lo) > target (f(0) is 1 or more), f(hi) <= target
    if f(lo) <= target:
        return 0
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if f(mid) <= target:
            hi = mid
        else:
            lo = mid
    return hi


def plan(
    *,
    p: float,
    sens: float,
    spec: float,
    N: int,
    n_seeds: int,
    budget: int,
    confidence: float = 0.95,
    icc: float = 0.0,
    target: float | None = None,
    sides: str = "upper",
) -> PlanResult:
    """Expected upper bound of every design at this budget (and labels for ``target``)."""
    _validate(p, sens, spec, N, n_seeds, budget, confidence, icc)
    notes = {
        "uniform": "recommended: exact; E[upper] depends only on p, budget and N",
        "stratified-neyman": "idealized: assumes your sens/spec are right; "
        "judge+/judge- strata, variance-optimal allocation",
        "stratified-min-upper": "idealized: assumes your sens/spec are right; "
        "judge+/judge- strata, bound-optimal allocation",
        "uniform-superpopulation": "approximate (CP with Kish n_eff), rate of the process",
    }
    q = sens * p + (1 - spec) * (1 - p)
    res = PlanResult(p, sens, spec, N, n_seeds, budget, confidence, sides, icc, target, q)
    for d in DESIGNS:
        val, alloc = _expected(d, p, sens, spec, N, n_seeds, budget, confidence, icc, sides)
        need = (
            labels_needed(
                d,
                target=target,
                p=p,
                sens=sens,
                spec=spec,
                N=N,
                n_seeds=n_seeds,
                confidence=confidence,
                icc=icc,
                sides=sides,
            )
            if target is not None
            else None
        )
        res.designs.append(DesignResult(d, val, alloc, need, notes[d]))
    if not math.isfinite(q):
        raise ValueError("invalid judge-positive rate")
    return res
