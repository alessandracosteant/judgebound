"""Shared result type and input validation for estimators."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import numpy as np
from numpy.typing import ArrayLike, NDArray

FloatArray = NDArray[np.float64]


@dataclass(frozen=True)
class Estimate:
    """A point estimate of a behavior rate with a two-sided confidence interval.

    ``lower``/``upper`` are the ends of a two-sided ``confidence`` interval, so each end
    is a one-sided bound at level ``1 - (1 - confidence) / 2`` (97.5% for a 95% interval).
    """

    method: str
    estimate: float
    lower: float
    upper: float
    confidence: float
    n_total: int
    n_labeled: int = 0
    details: dict[str, float] = field(default_factory=dict)
    warnings: tuple[str, ...] = ()

    def as_dict(self) -> dict[str, Any]:
        return {
            "method": self.method,
            "estimate": self.estimate,
            "lower": self.lower,
            "upper": self.upper,
            "confidence": self.confidence,
            "n_total": self.n_total,
            "n_labeled": self.n_labeled,
            **self.details,
            "warnings": list(self.warnings),
        }


def as_float_array(values: ArrayLike, name: str, *, allow_nan: bool = False) -> FloatArray:
    arr = np.asarray(values, dtype=np.float64).ravel()
    if not allow_nan and np.isnan(arr).any():
        raise ValueError(
            f"{name} has {int(np.isnan(arr).sum())} missing values; judge refusals and other "
            "missing scores must be handled explicitly (drop them and report it, or put them "
            "in their own stratum), never imputed as 0"
        )
    return arr


def check_binary(arr: FloatArray, name: str) -> None:
    vals = arr[~np.isnan(arr)]
    if not np.isin(vals, (0.0, 1.0)).all():
        raise ValueError(f"{name} must be binary (0/1); got values {np.unique(vals)[:5]}")


def check_confidence(confidence: float) -> None:
    if not 0.0 < confidence < 1.0:
        raise ValueError(f"confidence must be in (0, 1), got {confidence}")


def split_labeled(
    judge: ArrayLike, label: ArrayLike
) -> tuple[FloatArray, FloatArray, NDArray[np.bool_]]:
    """Validate a (judge, label) pair over the same transcripts.

    ``label`` is NaN where a transcript has no human label.
    """
    f = as_float_array(judge, "judge")
    y = as_float_array(label, "label", allow_nan=True)
    if f.shape != y.shape:
        raise ValueError(f"judge and label differ in length: {f.size} vs {y.size}")
    check_binary(y, "label")
    lab = ~np.isnan(y)
    return f, y, lab
