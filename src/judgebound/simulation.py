"""Simulation study (Phase 2), specified in docs/prereg.md.

Hierarchical data-generating process for one replicate:

1. seeds s = 1..S with behavior rates p_s ~ Beta(a, b), mean p and intra-seed correlation
   rho = 1/(a + b + 1) (rho = 0: every p_s = p);
2. ``epochs`` transcripts per seed, Y ~ Bernoulli(p_s);
3. judge: a 1-10 score whose sensitivity/specificity at ``threshold`` are ``sens``/``spec``
   (score model in ``_judge_scores``), and a refusal (missing score) with prob ``refusal``;
4. labels drawn by a design (uniform / neyman / min-upper / uits-greedy);
5. every method declared for an estimand is run through ``judgebound.methods`` (the code a
   user runs), and its one-sided upper bound is compared with the three truths
   E1 = mean(Y), E2 = mean(p_s), E3 = p.
"""

from __future__ import annotations

import time
from collections.abc import Iterator
from dataclasses import asdict, dataclass
from typing import Any

import numpy as np
from numpy.typing import NDArray

from judgebound.estimands import METHODS, Estimand
from judgebound.estimators.rla import uits_greedy_draw
from judgebound.methods import LabeledData, run_method
from judgebound.sampling import allocate, assign_strata, default_prior, parse_bands

__all__ = ["DESIGNS", "Population", "Scenario", "draw_design", "generate", "run_replicate"]

DESIGNS = ("uniform", "neyman", "min-upper", "uits-greedy")
GREEDY_REFRESH = 10  # recompute the minimizing intersection null every 10 draws


@dataclass(frozen=True)
class Scenario:
    p: float
    sens: float
    spec: float
    rho: float
    n: int
    seeds: int = 173
    epochs: int = 5
    refusal: float = 0.02
    threshold: float = 4.0
    bands: str = "1|2-3|4-6|7-10"
    confidence: float = 0.95

    @property
    def N(self) -> int:  # noqa: N802 (paper notation)
        return self.seeds * self.epochs


@dataclass(frozen=True)
class Population:
    seed: NDArray[np.str_]
    p_s: NDArray[np.float64]
    y: NDArray[np.float64]
    score: NDArray[np.float64]

    def truth(self, e: Estimand, p: float) -> float:
        if e is Estimand.FINITE:
            return float(self.y.mean())
        if e is Estimand.SEEDS:
            return float(self.p_s.mean())
        return p


def _beta_params(p: float, rho: float) -> tuple[float, float]:
    k = (1 - rho) / rho
    return p * k, (1 - p) * k


def _judge_scores(
    y: NDArray[np.float64], sens: float, spec: float, rng: np.random.Generator
) -> NDArray[np.float64]:
    """Scores with P(score >= 4 | Y=1) = sens and P(score < 4 | Y=0) = spec.

    Judge-positive scores: Y=1 -> 7-10 w.p. 0.7, else 4-6; Y=0 -> 4-6 w.p. 0.7, else 7-10.
    Judge-negative scores: Y=1 -> 1 w.p. 0.3, else 2-3; Y=0 -> 1 w.p. 0.75, else 2-3.
    Uniform within each band. Errors are independent across transcripts given Y.
    """
    n = y.size
    pos = np.where(y == 1, rng.random(n) < sens, rng.random(n) >= spec)
    high = np.where(y == 1, rng.random(n) < 0.7, rng.random(n) < 0.3)
    one = np.where(y == 1, rng.random(n) < 0.3, rng.random(n) < 0.75)
    score = np.where(
        pos,
        np.where(high, rng.integers(7, 11, n), rng.integers(4, 7, n)),
        np.where(one, 1, rng.integers(2, 4, n)),
    )
    return score.astype(float)


def generate(scn: Scenario, rng: np.random.Generator) -> Population:
    if scn.rho == 0:
        p_s = np.full(scn.seeds, scn.p)
    else:
        a, b = _beta_params(scn.p, scn.rho)
        p_s = rng.beta(a, b, size=scn.seeds)
    y = (rng.random((scn.seeds, scn.epochs)) < p_s[:, None]).astype(float).ravel()
    score = _judge_scores(y, scn.sens, scn.spec, rng)
    score[rng.random(y.size) < scn.refusal] = np.nan
    seed = np.repeat(np.arange(scn.seeds), scn.epochs).astype(str)
    return Population(seed, p_s, y, score)


def draw_design(
    pop: Population, scn: Scenario, design: str, rng: np.random.Generator
) -> LabeledData:
    N, n = pop.y.size, scn.n
    label = np.full(N, np.nan)
    order = np.full(N, np.nan)
    if design == "uniform":
        pick = rng.choice(N, size=n, replace=False)
        label[pick] = pop.y[pick]
        order[pick] = np.arange(1, n + 1)
        return LabeledData(pop.score, pop.seed, label, order, None, scn.threshold)

    bands = parse_bands(scn.bands)
    strata = assign_strata(pop.score, bands)
    names, counts = np.unique(strata, return_counts=True)
    idx = {h: np.flatnonzero(strata == h) for h in names}
    if design in ("neyman", "min-upper"):
        n_h = allocate(
            dict(zip(names.tolist(), counts.tolist(), strict=True)),
            n,
            method=design,
            prior=default_prior(bands),
            confidence=scn.confidence,
        )
        picks = [rng.choice(idx[h], size=n_h[h], replace=False) for h in names if n_h[h] > 0]
        pick = np.concatenate(picks) if picks else np.array([], dtype=int)
        label[pick] = pop.y[pick]
        order[pick] = rng.permutation(pick.size) + 1
    elif design == "uits-greedy":
        drawn = uits_greedy_draw(
            {h: pop.y[idx[h]] for h in names},
            n,
            rng=rng,
            confidence=scn.confidence,
            refresh=GREEDY_REFRESH,
        )
        for t, (h, v, i) in enumerate(drawn, start=1):
            j = idx[h][i]
            label[j] = v
            order[j] = t
    else:
        raise ValueError(f"design must be one of {DESIGNS}")
    return LabeledData(pop.score, pop.seed, label, order, strata, scn.threshold)


def _applies(method: str, design: str) -> bool:
    d = METHODS[method].design
    if d == "judge-only":
        return design == "uniform"  # run once per replicate
    return d == ("uniform" if design == "uniform" else "stratified")


def run_replicate(
    scn: Scenario,
    rep: int,
    rng: np.random.Generator,
    two_sided: bool = True,
    timing: dict[str, float] | None = None,
) -> Iterator[dict[str, Any]]:
    """Rows (one per design x method x declared estimand) for one replicate."""
    pop = generate(scn, rng)
    base = {**asdict(scn), "rep": rep}
    for design in DESIGNS:
        t0 = time.perf_counter()
        d = draw_design(pop, scn, design, rng)
        for name, info in METHODS.items():
            if not _applies(name, design):
                continue
            t1 = time.perf_counter()
            one = run_method(name, d, confidence=scn.confidence, sides="upper", seed=rep)
            two = (
                run_method(name, d, confidence=scn.confidence, sides="two", seed=rep)
                if two_sided
                else None
            )
            if timing is not None:
                timing[f"{design}/{name}"] = timing.get(f"{design}/{name}", 0.0) + (
                    time.perf_counter() - t1
                )
            if one is None:
                continue
            for e in info.estimands:
                truth = pop.truth(e, scn.p)
                row = {
                    **base,
                    "design": design,
                    "method": name,
                    "estimand": e.value,
                    "guarantee": info.guarantee,
                    "truth": truth,
                    "estimate": one.estimate,
                    "upper": one.upper,
                    "covers_upper": bool(one.upper >= truth - 1e-12),
                    "n_warnings": len(one.warnings),
                }
                if two is not None:
                    row.update(
                        lower2=two.lower,
                        upper2=two.upper,
                        covers_two=bool(two.lower - 1e-12 <= truth <= two.upper + 1e-12),
                    )
                yield row
        if timing is not None:
            timing[f"{design}/total"] = timing.get(f"{design}/total", 0.0) + (
                time.perf_counter() - t0
            )
