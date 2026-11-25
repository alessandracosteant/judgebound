"""scripts/early_stopping.py (EXPLORATORY, NOT PRE-REGISTERED): the time-uniform path."""

from __future__ import annotations

import importlib.util
from pathlib import Path

import numpy as np
import pytest

from judgebound.estimators.rla import betting_upper_count

ROOT = Path(__file__).parents[1]
spec = importlib.util.spec_from_file_location("early", ROOT / "scripts" / "early_stopping.py")
assert spec is not None and spec.loader is not None
early = importlib.util.module_from_spec(spec)
spec.loader.exec_module(early)


def test_betting_path_is_time_uniform_construction() -> None:
    rng = np.random.default_rng(3)
    N = 300
    y = (rng.random(N) < 0.05).astype(float)[:150]
    path = early.betting_upper_path(y, N, 0.05, n_max=150)
    assert (np.diff(path) <= 0).all()  # a rejected null stays rejected
    assert path[-1] == betting_upper_count(y, N, 0.05)
    with pytest.raises(ValueError):
        early.betting_upper_path(y, N, 0.05, n_max=100)
