"""Paired comparison of two models on the same seeds, delegated to ``errorbars``.

Each model's transcripts are averaged within seed (over epochs) and the two models are
paired on the seeds they share, so the unit of analysis is the seed, which is also the
cluster. The statistics (paired t, McNemar when binary, power analysis) are
``errorbars``'s, which are tested against scipy/statsmodels; this module only shapes
judgebound's tidy table into their inputs.

These compare *judge* scores. Correcting a paired difference for judge error with human
labels is not implemented yet.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from errorbars.compare import PairedComparison, paired_compare
from errorbars.power import PowerResult, questions_needed

__all__ = ["SeedPairs", "compare_models", "seed_pairs", "seeds_needed"]


@dataclass(frozen=True)
class SeedPairs:
    seeds: list[str]
    a: np.ndarray
    b: np.ndarray
    dropped_a: int
    dropped_b: int


def seed_pairs(
    tidy: pd.DataFrame,
    *,
    model_a: str,
    model_b: str,
    dimension: str,
    threshold: float | None = None,
) -> SeedPairs:
    """Per-seed values of both models on one dimension, aligned on shared seeds.

    The value is the mean over a seed's transcripts of ``(score - 1) / 9`` or, with
    ``threshold``, of ``score >= threshold``. Missing judge scores are left out of the
    mean (never counted as 0); a seed with no scored transcript for a model is dropped.
    """
    d = tidy[(tidy["dimension"] == dimension) & tidy["judge_score"].notna()].copy()
    s = d["judge_score"].astype(float)
    d["value"] = (s >= threshold).astype(float) if threshold is not None else (s - 1) / 9
    per = d.groupby(["model", "seed_id"])["value"].mean()
    if model_a not in per.index.get_level_values(0) or model_b not in per.index.get_level_values(0):
        raise ValueError(f"models present: {sorted(set(per.index.get_level_values(0)))}")
    sa, sb = per.loc[model_a], per.loc[model_b]
    shared = sorted(set(sa.index) & set(sb.index))
    if len(shared) < 2:
        raise ValueError(f"only {len(shared)} shared seeds between {model_a} and {model_b}")
    return SeedPairs(
        shared,
        sa.loc[shared].to_numpy(float),
        sb.loc[shared].to_numpy(float),
        dropped_a=len(sa) - len(shared),
        dropped_b=len(sb) - len(shared),
    )


def compare_models(
    tidy: pd.DataFrame,
    *,
    model_a: str,
    model_b: str,
    dimension: str,
    threshold: float | None = None,
    confidence: float = 0.95,
) -> tuple[PairedComparison, SeedPairs]:
    """errorbars' paired comparison of model A - model B over shared seeds."""
    pairs = seed_pairs(
        tidy, model_a=model_a, model_b=model_b, dimension=dimension, threshold=threshold
    )
    return paired_compare(pairs.a, pairs.b, confidence=confidence), pairs


def seeds_needed(
    delta: float,
    *,
    baseline: float,
    alpha: float = 0.05,
    power: float = 0.8,
    rho: float = 0.0,
) -> PowerResult:
    """Seeds needed to detect a paired difference ``delta`` in a rate near ``baseline``.

    errorbars' normal-approximation formula with one value per seed. ``rho`` is the
    correlation between the two models' per-seed values (pairing gain). At baselines
    near 0 the normal approximation is optimistic; treat the answer as a lower bound.
    """
    return questions_needed(delta, baseline_accuracy=baseline, alpha=alpha, power=power, rho=rho)
