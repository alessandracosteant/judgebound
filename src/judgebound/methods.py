"""Run the registered methods on one labeled dataset.

Shared by ``judgebound estimate`` and by the simulation study, so that the simulation
evaluates exactly the code a user runs.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

from judgebound.estimands import METHODS, Estimand, methods_for
from judgebound.estimators import (
    Estimate,
    cluster_ppi_mean,
    naive_cluster_wilson,
    naive_wilson,
    ppi_mean,
    rogan_gladen,
    stratified_ht,
    stratified_rla,
    uniform_betting,
    uniform_cp,
    uniform_hypergeom,
    uniform_kish_cp,
)

__all__ = ["LabeledData", "run_for_estimand", "run_method"]


@dataclass(frozen=True)
class LabeledData:
    """All N judged transcripts of one dimension.

    ``judge_score`` is NaN for refusals; ``label`` and ``order`` are NaN where not drawn;
    ``stratum`` is None for a uniform design. ``threshold`` (score >= T is judge-positive)
    is needed only by naive rates and Rogan-Gladen.
    """

    judge_score: NDArray[np.float64]
    seed: NDArray[np.str_]
    label: NDArray[np.float64]
    order: NDArray[np.float64]
    stratum: NDArray[np.str_] | None = None
    threshold: float | None = None

    @property
    def design(self) -> str:
        return "uniform" if self.stratum is None else "stratified"


def _judged(d: LabeledData) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    ok = ~np.isnan(d.judge_score)
    return d.judge_score[ok], d.seed[ok], d.label[ok]


def _run_raw(
    name: str,
    d: LabeledData,
    *,
    confidence: float = 0.95,
    sides: str = "upper",
    n_boot: int = 1000,
    seed: int = 0,
) -> Estimate | None:
    """One method on one dataset, or None when it does not apply (design, threshold)."""
    info = METHODS[name]
    if info.design not in ("judge-only", "any", d.design):
        return None
    score, seeds, lab_j = _judged(d)
    f = (score - 1) / 9
    t = d.threshold
    jpos = None if t is None else (score >= t).astype(float)
    if name == "naive-wilson":
        return None if jpos is None else naive_wilson(jpos, confidence=confidence, sides=sides)
    if name == "naive-cluster-wilson":
        return (
            None
            if jpos is None
            else naive_cluster_wilson(jpos, seeds, confidence=confidence, sides=sides)
        )
    if name == "uniform-hypergeom":
        return uniform_hypergeom(d.label, confidence=confidence, sides=sides)
    if name == "uniform-betting":
        return (
            uniform_betting(d.label, d.order, confidence=confidence, sides=sides)
            if sides == "upper"
            else None
        )
    if name == "uniform-cp":
        return uniform_cp(d.label, confidence=confidence, sides=sides)
    if name == "uniform-kish-cp":
        return uniform_kish_cp(d.label, d.seed, confidence=confidence, sides=sides)
    if name.startswith("rogan-gladen"):
        if jpos is None:
            return None
        if name == "rogan-gladen-delta":
            return rogan_gladen(jpos, lab_j, None, confidence=confidence, sides=sides)
        if name == "rogan-gladen-delta-cluster":
            return rogan_gladen(jpos, lab_j, seeds, confidence=confidence, sides=sides)
        return rogan_gladen(
            jpos,
            lab_j,
            seeds,
            method="bootstrap",
            n_boot=n_boot,
            seed=seed,
            confidence=confidence,
            sides=sides,
        )
    if name == "ppi++":
        return (
            ppi_mean(f, lab_j, confidence=confidence, sides=sides)
            if np.isfinite(lab_j).sum() >= 2
            else None
        )
    if name == "cluster-ppi++":
        return (
            cluster_ppi_mean(f, lab_j, seeds, confidence=confidence, sides=sides)
            if np.isfinite(lab_j).sum() >= 2
            else None
        )
    assert d.stratum is not None
    if name == "ht-bonferroni-exact":
        return stratified_ht(
            d.stratum, d.label, interval="exact", confidence=confidence, sides=sides
        )
    if name == "ht-bonferroni-jeffreys":
        return stratified_ht(
            d.stratum, d.label, interval="jeffreys", confidence=confidence, sides=sides
        )
    if sides != "upper":
        return None  # RLA combinations: one-sided upper bounds only
    rla = {"ht-fisher": "fisher", "ht-uits": "uits", "ht-betting-sidak": "betting-sidak"}
    return stratified_rla(
        d.stratum, d.label, d.order, method=rla[name], confidence=confidence, sides=sides
    )


def run_method(
    name: str,
    d: LabeledData,
    *,
    confidence: float = 0.95,
    sides: str = "upper",
    n_boot: int = 1000,
    seed: int = 0,
) -> Estimate | None:
    """One method on one dataset (result named as in the registry), or None if N/A."""
    est = _run_raw(name, d, confidence=confidence, sides=sides, n_boot=n_boot, seed=seed)
    return None if est is None else _named(est, name)


def run_for_estimand(
    estimand: Estimand | str,
    d: LabeledData,
    *,
    confidence: float = 0.95,
    sides: str = "upper",
) -> list[Estimate]:
    out = []
    for name in methods_for(estimand):
        est = run_method(name, d, confidence=confidence, sides=sides)
        if est is not None:
            out.append(est)
    return out


def _named(est: Estimate, name: str) -> Estimate:
    return Estimate(
        name,
        est.estimate,
        est.lower,
        est.upper,
        est.confidence,
        est.n_total,
        est.n_labeled,
        est.details,
        est.warnings,
        est.sides,
    )
