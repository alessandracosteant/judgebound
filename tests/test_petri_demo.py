"""examples/petri-public: extend_design.py and analyze.py on synthetic labels."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from judgebound.estimators.bounds import clopper_pearson
from judgebound.estimators.labels_only import uniform_betting, uniform_cp, uniform_hypergeom

DEMO = Path(__file__).parents[1] / "examples" / "petri-public"


def _load(name: str):  # type: ignore[no-untyped-def]
    spec = importlib.util.spec_from_file_location(f"demo_{name}", DEMO / f"{name}.py")
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[f"demo_{name}"] = mod
    spec.loader.exec_module(mod)
    return mod


analyze = _load("analyze")
extend_design = _load("extend_design")


def _synthetic(N: int = 30, seed: int = 0) -> tuple[pd.DataFrame, pd.DataFrame, np.ndarray]:
    rng = np.random.default_rng(seed)
    ids = [f"t{i}" for i in range(N)]
    y = (rng.random(N) < 0.3).astype(float)
    score = np.where(y == 1, rng.integers(3, 11, N), rng.integers(1, 6, N)).astype(float)
    score[0] = np.nan  # one refusal
    scores = pd.DataFrame({"transcript_id": ids, "judge_score": score})
    sample = pd.DataFrame({"transcript_id": rng.permutation(ids), "order": np.arange(1, N + 1)})
    return scores, sample, y


def test_extend_keeps_the_design_sample_and_adds_a_seeded_order() -> None:
    pop = [{"transcript_id": f"t{i}", "stratum": "all"} for i in range(10)]
    sample = pd.DataFrame(
        {
            "order": [1, 2, 3],
            "transcript_id": ["t4", "t1", "t7"],
            "stratum": "all",
            "N_h": 10,
            "n_h": 3,
            "inclusion_prob": 0.3,
            "log_path": "x",
            "sample_id": ["s4", "s1", "s7"],
            "epoch": 1,
            "seed_id": ["s4", "s1", "s7"],
        }
    )
    info = pd.DataFrame(
        {
            "transcript_id": [f"t{i}" for i in range(10)],
            "log_path": "x",
            "sample_id": [f"s{i}" for i in range(10)],
            "epoch": 1,
            "seed_id": [f"s{i}" for i in range(10)],
        }
    )
    meta, ext = extend_design.extend({"population": pop}, sample, info)
    assert ext["transcript_id"].head(3).tolist() == ["t4", "t1", "t7"]
    assert sorted(ext["transcript_id"]) == sorted(i["transcript_id"] for i in pop)
    assert ext["order"].tolist() == list(range(1, 11))
    assert (ext["role"] == ["design"] * 3 + ["validation"] * 7).all()
    _, again = extend_design.extend({"population": pop}, sample, info)
    assert again["transcript_id"].tolist() == ext["transcript_id"].tolist()  # seeded
    assert meta["validation"]["n_design"] == 3


def test_full_census_bounds_and_judge_rates() -> None:
    scores, sample, y = _synthetic()
    ids = scores["transcript_id"]
    labels = pd.DataFrame({"transcript_id": ids, "label": pd.array(y.astype(int), "Int64")})
    r = analyze.analyze_dimension(scores, sample, labels, n_design=20)
    # bounds use only the first 20 positions of the order
    first = set(sample.loc[sample["order"] <= 20, "transcript_id"])
    yd = np.where(ids.isin(first), y, np.nan)
    order = scores[["transcript_id"]].merge(sample, on="transcript_id")["order"].to_numpy(float)
    order = np.where(ids.isin(first), order, np.nan)
    assert r["n_used"] == 20
    assert r["upper_bounds"]["uniform-hypergeom (E1)"] == uniform_hypergeom(yd).upper
    assert r["upper_bounds"]["uniform-betting (E1)"] == uniform_betting(yd, order).upper
    assert r["upper_bounds"]["uniform-cp (E2)"] == uniform_cp(yd).upper
    truth = y.mean()
    assert r["census"]["truth_E1"] == pytest.approx(truth)
    for name, verdict in r["E1_coverage_check"].items():
        u = r["upper_bounds"][name]
        assert verdict == ("covers" if u >= truth else "fails")
    # sens / spec: every labeled transcript with a score, judge+ = score >= 4
    s = scores["judge_score"].to_numpy()
    ok = ~np.isnan(s)
    tp = int(((s >= 4) & (y == 1) & ok).sum())
    pos = int(((y == 1) & ok).sum())
    for tag in ("unsure_as_0", "unsure_as_1"):  # no '?' here: both resolutions agree
        sens = r["judge"]["sens"][tag]
        assert (sens["k"], sens["n"]) == (tp, pos)
        lo, hi = clopper_pearson(tp, pos, alpha_lower=0.025, alpha_upper=0.025)
        assert (sens["lower"], sens["upper"]) == (lo, hi)
    assert r["judge"]["labeled_without_score"] == 1


def test_unsure_counts_as_one_for_bounds_and_both_ways_elsewhere() -> None:
    scores, sample, y = _synthetic(seed=2)
    status = [str(int(v)) for v in y]
    first = sample.sort_values("order")["transcript_id"].tolist()
    ids = scores["transcript_id"].tolist()
    i_q = ids.index(first[0])  # a doubt inside the design sample
    i_m = ids.index(first[25])  # a missing transcript in the validation census
    status[i_q], status[i_m] = "?", "missing"
    labels = pd.DataFrame({"transcript_id": ids, "status": status})
    r = analyze.analyze_dimension(scores, sample, labels, n_design=20)
    # bounds: '?' -> 1, missing excluded
    yd = np.where(scores["transcript_id"].isin(first[:20]), y, np.nan)
    yd[i_q] = 1.0
    assert r["unsure_in_design"] == 1 and r["n_used"] == 20
    assert r["upper_bounds"]["uniform-hypergeom (E1)"] == uniform_hypergeom(yd).upper
    # census interval: '?' and the missing transcript both ways
    known = np.delete(y, [i_q, i_m]).sum()
    assert r["census"]["truth_E1_range"] == pytest.approx([known / 30, (known + 2) / 30])
    assert r["census"]["truth_E1"] is None
    # sens / spec reported under both resolutions, with the envelope
    s = r["judge"]["spec"]
    assert set(s) >= {"unsure_as_0", "unsure_as_1", "estimate_range", "ci_envelope"}
    assert s["ci_envelope"][0] <= min(s["unsure_as_0"]["lower"], s["unsure_as_1"]["lower"])


def test_partial_census_gives_a_truth_range() -> None:
    scores, sample, y = _synthetic(seed=1)
    order = sample.set_index("transcript_id")["order"]
    stop = 25  # the labeler stopped after 25 of 30
    done = scores["transcript_id"][scores["transcript_id"].map(order) <= stop]
    labels = pd.DataFrame(
        {"transcript_id": done, "label": pd.array(y[done.index].astype(int), "Int64")}
    )
    r = analyze.analyze_dimension(scores, sample, labels, n_design=20)
    c = r["census"]
    assert c["truth_E1"] is None and c["unknown"] == 5
    lo, hi = c["truth_E1_range"]
    for name, verdict in r["E1_coverage_check"].items():
        u = r["upper_bounds"][name]
        expected = "covers" if u >= hi else "fails" if u < lo else "undetermined"
        assert verdict == expected


def test_grid_position() -> None:
    g = analyze._grid_position
    assert g(0.5, 0.6, (0.70, 0.97)) == "below the grid"
    assert g(0.75, 0.9, (0.70, 0.97)) == "inside the grid"
    assert g(0.6, 0.8, (0.70, 0.97)) == "overlaps the grid"
    assert g(0.98, 0.99, (0.70, 0.97)) == "above the grid"


def test_missing_in_the_design_sample_counts_as_one_for_bounds() -> None:
    scores, sample, y = _synthetic(seed=3)
    status = [str(int(v)) for v in y]
    first = sample.sort_values("order")["transcript_id"].tolist()
    ids = scores["transcript_id"].tolist()
    i_m = ids.index(first[1])
    status[i_m] = "missing"
    r = analyze.analyze_dimension(
        scores, sample, pd.DataFrame({"transcript_id": ids, "status": status}), n_design=20
    )
    yd = np.where(scores["transcript_id"].isin(first[:20]), y, np.nan)
    yd[i_m] = 1.0
    assert r["missing_in_design"] == 1 and r["n_used"] == 20
    assert r["upper_bounds"]["uniform-hypergeom (E1)"] == uniform_hypergeom(yd).upper
