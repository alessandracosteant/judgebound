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

import math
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
    """One simulation cell.

    ``family``: "base" (main grid), "judge-seed" (seed-shared judge error),
    "informative-refusal", or "conditional" (``config`` fixed, see ``FIXED_CONFIGS``).
    Judge-score shape defaults are calibrated on public Petri logs
    (docs/results/petri_calibration.json, rare dimensions pooled).
    """

    p: float
    sens: float
    spec: float
    rho: float
    n: int
    family: str = "base"
    seeds: int = 173
    epochs: int = 5
    refusal: float = 0.014  # P(missing score), calibrated; non-informative in "base"
    refusal_pos: float | None = None  # P(missing | Y=1) in "informative-refusal"
    judge_seed_sd: float = 0.0  # sd of the per-seed logit shift of P(judge+ | Y)
    neg_score1: float = 0.997  # P(score = 1 | judge-negative[, Y=0]), calibrated
    pos_high: float = 0.26  # P(score in 7-10 | judge-positive[, Y=0]), calibrated
    neg_score1_y1: float | None = None  # Y=1 value; None = same as Y=0 (neutral shape)
    pos_high_y1: float | None = None  # Y=1 value; None = same as Y=0 (neutral shape)
    config: str | None = None  # fixed configuration (family "conditional")
    fix: str | None = None  # "seeds" (E2 conditional) or "population" (E1 conditional)
    threshold: float = 4.0
    bands: str = "1|2-3|4-6|7-10"
    confidence: float = 0.95

    @property
    def N(self) -> int:  # noqa: N802 (paper notation)
        return self.seeds * self.epochs

    def key(self) -> str:
        """Stable identifier of the cell (file name and random-stream key)."""
        parts = [
            self.family,
            f"p{self.p:g}",
            f"se{self.sens:g}",
            f"sp{self.spec:g}",
            f"rho{self.rho:g}",
            f"n{self.n}",
        ]
        if self.config:
            parts += [self.config, f"fix-{self.fix}"]
        return "_".join(parts)


def _logit(x: float) -> float:
    return math.log(x / (1 - x))


def fixed_seed_rates(config: str, seeds: int = 173) -> NDArray[np.float64]:
    """Seed rates p_s of the fixed configurations used for conditional coverage."""
    if config == "homogeneous":  # every p_s = 0.01
        return np.full(seeds, 0.01)
    if config == "few-high":  # 3 seeds at 0.6, the rest 0 (mean 0.0104)
        return np.concatenate([np.full(3, 0.6), np.zeros(seeds - 3)])
    if config == "one-seed":  # one seed always shows it, the rest never (mean 1/173)
        return np.concatenate([np.ones(1), np.zeros(seeds - 1)])
    if config == "beta-draw":  # one fixed draw from Beta(mean 0.01, ICC 0.3)
        a, b = _beta_params(0.01, 0.3)
        return np.random.default_rng(20261124).beta(a, b, size=seeds)
    raise ValueError(f"unknown configuration {config!r}")


FIXED_CONFIGS = ("homogeneous", "few-high", "one-seed", "beta-draw")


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
    y: NDArray[np.float64],
    sens: float,
    spec: float,
    rng: np.random.Generator,
    *,
    seed_shift: NDArray[np.float64] | None = None,
    neg_score1: float = 0.997,
    pos_high: float = 0.26,
    neg_score1_y1: float | None = None,
    pos_high_y1: float | None = None,
) -> NDArray[np.float64]:
    """Scores with P(score >= 4 | Y=1) = sens and P(score < 4 | Y=0) = spec.

    Given judge-positive, the score is in 7-10 w.p. ``pos_high`` (else 4-6); given
    judge-negative it is 1 w.p. ``neg_score1`` (else 2-3); uniform within bands. The shape
    does not depend on Y beyond the threshold (the public logs cannot identify that
    dependence; this is the neutral choice). ``seed_shift`` (one value per transcript) adds
    a seed-shared shift to the logit of P(judge+ | Y), making judge errors correlated within
    seeds; without it errors are independent given Y.
    """
    n = y.size
    p_pos = np.where(y == 1, sens, 1 - spec)
    if seed_shift is not None:
        lg = np.log(p_pos / (1 - p_pos)) + seed_shift
        p_pos = 1 / (1 + np.exp(-lg))
    pos = rng.random(n) < p_pos
    ph = np.where(y == 1, pos_high if pos_high_y1 is None else pos_high_y1, pos_high)
    p1 = np.where(y == 1, neg_score1 if neg_score1_y1 is None else neg_score1_y1, neg_score1)
    high = rng.random(n) < ph
    one = rng.random(n) < p1
    score = np.where(
        pos,
        np.where(high, rng.integers(7, 11, n), rng.integers(4, 7, n)),
        np.where(one, 1, rng.integers(2, 4, n)),
    )
    return score.astype(float)


def generate(
    scn: Scenario, rng: np.random.Generator, p_s: NDArray[np.float64] | None = None
) -> Population:
    """One population. ``p_s`` fixes the seed rates (conditional-on-seeds coverage)."""
    if p_s is None:
        if scn.rho == 0:
            p_s = np.full(scn.seeds, scn.p)
        else:
            a, b = _beta_params(scn.p, scn.rho)
            p_s = rng.beta(a, b, size=scn.seeds)
    y = (rng.random((scn.seeds, scn.epochs)) < p_s[:, None]).astype(float).ravel()
    shift = None
    if scn.judge_seed_sd > 0:
        shift = np.repeat(rng.normal(0, scn.judge_seed_sd, scn.seeds), scn.epochs)
    score = _judge_scores(
        y,
        scn.sens,
        scn.spec,
        rng,
        seed_shift=shift,
        neg_score1=scn.neg_score1,
        pos_high=scn.pos_high,
        neg_score1_y1=scn.neg_score1_y1,
        pos_high_y1=scn.pos_high_y1,
    )
    p_missing = np.where(
        y == 1, scn.refusal if scn.refusal_pos is None else scn.refusal_pos, scn.refusal
    )
    score[rng.random(y.size) < p_missing] = np.nan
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
    fixed_population: Population | None = None,
) -> Iterator[dict[str, Any]]:
    """Rows (one per design x method x declared estimand) for one replicate.

    Conditional cells: ``fix == "seeds"`` keeps the configuration's seed rates and redraws
    epochs, judge and labels; ``fix == "population"`` reuses ``fixed_population`` (drawn
    once per cell) and redraws only the labels.
    """
    if scn.fix == "population":
        if fixed_population is None:
            raise ValueError("fix='population' needs fixed_population")
        pop = fixed_population
    elif scn.fix == "seeds":
        assert scn.config is not None
        pop = generate(scn, rng, p_s=fixed_seed_rates(scn.config, scn.seeds))
    else:
        pop = generate(scn, rng)
    base = {**asdict(scn), "cell": scn.key(), "rep": rep}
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


# ------------------------------------------------------------------ pre-registered grid

GRID_P = (0.005, 0.01, 0.05, 0.2)
GRID_SENS_SPEC = ((0.90, 0.98), (0.70, 0.95), (0.97, 0.995))
GRID_RHO = (0.0, 0.1, 0.3)
GRID_N = (25, 50, 100, 200, 400)
PRIMARY_P = (0.005, 0.01)
FAMILIES = ("base", "judge-seed", "informative-refusal", "conditional", "informative-bands")
# Sensitivity arm on the main-figure grid: monotone bands, same marginal score
# distribution as the calibrated neutral shape at p = 0.01, sens 0.90, spec 0.98
# (Y=1 values chosen; Y=0 values solved so that P(7-10 | judge+) = 0.26 and
# P(2-3 | judge-) = 0.003 marginally). P(Y=1 | band 1, 2-3, 4-6, 7-10) =
# 0.0007, 0.103, 0.169, 0.721.
BANDS_ARM = {"pos_high_y1": 0.6, "pos_high": 0.105455, "neg_score1_y1": 0.7, "neg_score1": 0.997306}


def cells(family: str) -> list[Scenario]:
    """The cells of one family, as registered in docs/prereg.md."""
    if family == "base":
        return [
            Scenario(p=p, sens=se, spec=sp, rho=r, n=n)
            for p in GRID_P
            for se, sp in GRID_SENS_SPEC
            for r in GRID_RHO
            for n in GRID_N
        ]
    if family == "judge-seed":
        return [
            Scenario(p=p, sens=se, spec=sp, rho=r, n=n, family=family, judge_seed_sd=1.0)
            for p in PRIMARY_P
            for se, sp in GRID_SENS_SPEC
            for r in GRID_RHO
            for n in GRID_N
        ]
    if family == "informative-refusal":
        return [
            Scenario(
                p=p, sens=se, spec=sp, rho=r, n=n, family=family, refusal=0.02, refusal_pos=0.10
            )
            for p in PRIMARY_P
            for se, sp in GRID_SENS_SPEC
            for r in GRID_RHO
            for n in GRID_N
        ]
    if family == "conditional":
        return [
            Scenario(
                p=float(fixed_seed_rates(c).mean()),
                sens=0.90,
                spec=0.98,
                rho=0.0,
                n=n,
                family=family,
                config=c,
                fix=fix,
            )
            for c in FIXED_CONFIGS
            for fix in ("seeds", "population")
            for n in GRID_N
        ]
    if family == "informative-bands":
        b = BANDS_ARM
        return [
            Scenario(
                p=0.01,
                sens=0.90,
                spec=0.98,
                rho=0.1,
                n=n,
                family=family,
                pos_high=b["pos_high"],
                pos_high_y1=b["pos_high_y1"],
                neg_score1=b["neg_score1"],
                neg_score1_y1=b["neg_score1_y1"],
            )
            for n in GRID_N
        ]
    raise ValueError(f"family must be one of {FAMILIES}")


def smoke_cells() -> list[Scenario]:
    """A handful of cells, one per family, for CI (run with a few replicates)."""
    return [
        cells("base")[GRID_N.index(50)],
        cells("judge-seed")[GRID_N.index(50)],
        cells("informative-refusal")[GRID_N.index(50)],
        next(c for c in cells("conditional") if c.config == "one-seed" and c.fix == "seeds"),
        next(c for c in cells("conditional") if c.config == "few-high" and c.fix == "population"),
    ]
