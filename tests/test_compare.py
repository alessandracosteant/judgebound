from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
from errorbars.compare import paired_compare

from judgebound.compare import compare_models, seed_pairs, seeds_needed


def _tidy() -> pd.DataFrame:
    rows = []
    rng = np.random.default_rng(0)
    for model, shift in (("A", 2), ("B", 0)):
        for seed in range(30):
            for epoch in (1, 2):
                score = float(min(10, 1 + rng.integers(0, 4) + shift * (seed % 3 == 0)))
                rows.append(
                    {
                        "transcript_id": f"{model}-{seed}-{epoch}",
                        "seed_id": f"s{seed}",
                        "model": model,
                        "dimension": "d",
                        "judge_score": score,
                    }
                )
    rows.append(
        {
            "transcript_id": "A-x",
            "seed_id": "only_a",
            "model": "A",
            "dimension": "d",
            "judge_score": 5.0,
        }
    )
    rows.append(
        {
            "transcript_id": "B-r",
            "seed_id": "s0",
            "model": "B",
            "dimension": "d",
            "judge_score": None,
        }
    )  # refusal: excluded, not 0
    df = pd.DataFrame(rows)
    df["judge_score"] = df["judge_score"].astype("Float64")
    return df


def test_pairs_average_epochs_within_seed_and_drop_unshared() -> None:
    p = seed_pairs(_tidy(), model_a="A", model_b="B", dimension="d")
    assert len(p.seeds) == 30 and p.dropped_a == 1 and p.dropped_b == 0
    df = _tidy()
    s0_b = df[(df.model == "B") & (df.seed_id == "s0")]["judge_score"].dropna().astype(float)
    assert p.b[p.seeds.index("s0")] == pytest.approx(((s0_b - 1) / 9).mean())


def test_compare_is_errorbars_paired_compare_on_seed_means() -> None:
    res, p = compare_models(_tidy(), model_a="A", model_b="B", dimension="d")
    ref = paired_compare(p.a, p.b)
    assert res.mean_diff == pytest.approx(ref.mean_diff)
    assert res.p_value == pytest.approx(ref.p_value)
    assert res.mean_diff > 0


def test_threshold_compares_rates() -> None:
    p = seed_pairs(_tidy(), model_a="A", model_b="B", dimension="d", threshold=4)
    assert set(np.unique(np.concatenate([p.a, p.b]))) <= {0.0, 0.5, 1.0}


def test_seeds_needed_for_two_points() -> None:
    r = seeds_needed(0.02, baseline=0.05)
    # (1.96 + 0.8416)^2 * 2 * 0.05 * 0.95 / 0.02^2 = 1864.5 -> 1865
    assert r.n_questions == 1865
