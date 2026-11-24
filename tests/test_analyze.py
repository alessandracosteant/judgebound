"""The pre-registered analysis, tested on invented results (never on simulation output)."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from judgebound.analysis import (
    cell_pass_count,
    confirm_failures,
    crossing_points,
    e2_cost,
    false_fail_rate,
    family_threshold,
    relevant,
    summarize_file,
    validity,
)

ROOT = Path(__file__).parents[1]


def test_registered_thresholds_at_r_1000() -> None:
    assert cell_pass_count(1000) == 936  # coverage >= 0.936
    q = false_fail_rate(1000)
    assert q == pytest.approx(0.0207, abs=5e-4)  # P(Bin(1000, .95) <= 935)
    assert family_threshold(180, q) == 7
    assert family_threshold(90, q) == 4


def _summary_rows(method: str, fails_at: list[tuple[float, int]]) -> list[dict[str, object]]:
    """180 base cells (4 p x 45); cells in ``fails_at`` (p, index) get 920 hits."""
    rows = []
    i = 0
    for p in (0.005, 0.01, 0.05, 0.2):
        for k in range(45):
            hits = 920 if (p, k) in fails_at else 960
            rows.append(
                {
                    "cell": f"c{i}",
                    "family": "base",
                    "p": p,
                    "sens": 0.9,
                    "spec": 0.98,
                    "rho": 0.1,
                    "n": 50,
                    "config": "",
                    "fix": "",
                    "design": "uniform",
                    "method": method,
                    "estimand": "finite",
                    "guarantee": "exact",
                    "R": 1000,
                    "hits": hits,
                    "coverage": hits / 1000,
                    "passes": hits >= 936,
                    "mean_upper": 0.05,
                }
            )
            i += 1
    return rows


def test_validity_uses_total_and_primary_thresholds() -> None:
    ok = _summary_rows("A", [(0.2, k) for k in range(5)])  # 5 fails, none primary
    too_many = _summary_rows("B", [(0.2, k) for k in range(8)])  # 8 > 7
    primary = _summary_rows("C", [(0.005, k) for k in range(5)])  # 5 <= 7 but 5 > 4 primary
    v = validity(pd.DataFrame(ok + too_many + primary)).set_index("method")
    assert v.loc["A", "valid"] and v.loc["A", "fails"] == 5 and v.loc["A", "t"] == 7
    assert not v.loc["B", "valid_total"] and not v.loc["B", "valid"]
    assert v.loc["C", "valid_total"] and not v.loc["C", "valid_primary"]
    assert v.loc["C", "primary_cells"] == 90 and v.loc["C", "t_primary"] == 4
    assert v.loc["C", "min_coverage"] == pytest.approx(0.92)
    assert v.loc["C", "failed_cells"].count(";") == 4


def test_relevant_keeps_the_conditioned_estimand_only() -> None:
    s = pd.DataFrame(
        [
            {"family": "conditional", "fix": "seeds", "estimand": "seeds"},
            {"family": "conditional", "fix": "seeds", "estimand": "finite"},
            {"family": "conditional", "fix": "population", "estimand": "finite"},
            {"family": "base", "fix": "", "estimand": "super"},
        ]
    )
    assert relevant(s).index.tolist() == [0, 2, 3]


def _eu_rows(uniform: dict[int, float], strat: dict[int, float]) -> list[dict[str, object]]:
    rows = []
    for n, u in uniform.items():
        base = {
            "cell": f"n{n}",
            "family": "base",
            "p": 0.01,
            "sens": 0.9,
            "spec": 0.98,
            "rho": 0.1,
            "n": n,
            "estimand": "finite",
        }
        rows.append({**base, "design": "uniform", "method": "uniform-hypergeom", "mean_upper": u})
        rows.append({**base, "design": "min-upper", "method": "ht-fisher", "mean_upper": strat[n]})
        rows.append(
            {
                **base,
                "design": "neyman",
                "method": "ht-bonferroni-exact",
                "mean_upper": strat[n] + 0.01,
            }
        )
    return rows


def test_crossing_point_interpolation() -> None:
    uni = {25: 0.11, 50: 0.07, 100: 0.04, 200: 0.02, 400: 0.012}
    strat = {25: 0.15, 50: 0.10, 100: 0.05, 200: 0.016, 400: 0.009}
    c = crossing_points(pd.DataFrame(_eu_rows(uni, strat))).iloc[0]
    assert c["first_n_stratified_better"] == 200
    # diff = uni - strat: -0.01 at 100, +0.004 at 200 -> 100 + 100 * 0.01/0.014
    assert c["crossing_n_interpolated"] == pytest.approx(100 + 100 * 0.01 / 0.014)
    assert c["best_at_first"] == "min-upper/ht-fisher"


def test_no_crossing_is_reported_as_none() -> None:
    uni = {25: 0.1, 50: 0.06, 100: 0.03, 200: 0.02, 400: 0.01}
    strat = {k: v + 0.02 for k, v in uni.items()}
    c = crossing_points(pd.DataFrame(_eu_rows(uni, strat))).iloc[0]
    assert c["first_n_stratified_better"] is None and c["crossing_n_interpolated"] is None


def test_e2_cost_is_the_difference_in_points() -> None:
    rows = []
    for n, (cp, hg) in {50: (0.058, 0.055), 200: (0.015, 0.013)}.items():
        base = {"cell": f"n{n}", "family": "base", "p": 0.01, "n": n, "design": "uniform"}
        rows += [
            {**base, "method": "uniform-cp", "mean_upper": cp},
            {**base, "method": "uniform-hypergeom", "mean_upper": hg},
        ]
    cost = e2_cost(pd.DataFrame(rows)).set_index("n")
    assert cost.loc[50, "mean"] == pytest.approx(0.3)
    assert cost.loc[200, "mean"] == pytest.approx(0.2)


# ------------------------------------------------------------- end to end on invented raw data


def _invented_raw(tmp: Path) -> None:
    rng = np.random.default_rng(0)
    methods = [
        ("uniform", "uniform-hypergeom", "finite", "exact"),
        ("uniform", "uniform-cp", "seeds", "conjectured"),
        ("uniform", "ppi++", "seeds", "asymptotic"),
    ]
    methods += [
        (d, m, "finite", "exact")
        for d in ("neyman", "min-upper", "uits-greedy")
        for m in ("ht-bonferroni-exact", "ht-fisher", "ht-uits", "ht-betting-sidak")
    ]
    for n in (25, 50, 100, 200, 400):
        cell = f"base_p0.01_se0.9_sp0.98_rho0.1_n{n}"
        rows = []
        for rep in range(40):
            for d, m, e, g in methods:
                u = float(np.clip(3 / n + rng.normal(0, 0.005), 0, 1))
                rows.append(
                    {
                        "cell": cell,
                        "family": "base",
                        "p": 0.01,
                        "sens": 0.9,
                        "spec": 0.98,
                        "rho": 0.1,
                        "n": n,
                        "config": None,
                        "fix": None,
                        "rep": rep,
                        "design": d,
                        "method": m,
                        "estimand": e,
                        "guarantee": g,
                        "truth": 0.01,
                        "estimate": 0.01,
                        "upper": u,
                        "covers_upper": u >= 0.01,
                        "n_warnings": 0,
                        "lower2": 0.0,
                        "upper2": u + 0.01,
                        "covers_two": True,
                    }
                )
        pd.DataFrame(rows).to_parquet(tmp / f"{cell}.parquet")


def test_summarize_file_on_invented_raw(tmp_path: Path) -> None:
    _invented_raw(tmp_path)
    s = summarize_file(next(tmp_path.glob("*n50.parquet")))
    assert set(s["R"]) == {40}
    assert (s["coverage"] == s["hits"] / 40).all()
    assert {"p_below_target", "coverage_two", "mean_width_two"} <= set(s.columns)


def test_analyze_script_end_to_end_on_invented_raw(tmp_path: Path) -> None:
    raw, out = tmp_path / "raw", tmp_path / "out"
    raw.mkdir()
    _invented_raw(raw)
    r = subprocess.run(
        [
            sys.executable,
            str(ROOT / "scripts" / "analyze.py"),
            "--results",
            str(raw),
            "--out",
            str(out),
        ],
        capture_output=True,
        text=True,
    )
    assert r.returncode == 0, r.stderr
    assert json.loads(r.stdout)["cells"] == 5
    for f in (
        "summary.csv",
        "validity_first_phase.csv",
        "failed_cells.csv",
        "rerun_cells.txt",
        "rerun_estimate.json",
        "confirmation.csv",
        "validity_final.csv",
        "h3.csv",
        "e2_cost.csv",
        "crossing.csv",
        "report.md",
        "fig_main.png",
        "fig_coverage_vs_p.png",
        "fig_upper_small_multiples.png",
    ):
        assert (out / f).exists(), f
    text = (out / "report.md").read_text()
    assert text.index("H3") < text.index("Validity") < text.index("Crossing")


def _first_phase(fail_hits: int) -> pd.DataFrame:
    rows = _summary_rows("A", [(0.005, k) for k in range(5)])  # 5 primary fails: invalid
    for r in rows:
        r["family"], r["design"], r["guarantee"] = "base", "uniform", "asymptotic"
        if not r["passes"]:
            r["hits"], r["coverage"] = fail_hits, fail_hits / 1000
    return pd.DataFrame(rows)


def test_direct_threshold_matches_appendix_a() -> None:
    from judgebound.analysis import direct_threshold

    assert direct_threshold(9910) == 916
    assert direct_threshold(4000) == 918
    from scipy import stats

    for M in (180, 9910):
        c = direct_threshold(M)
        assert stats.binom.cdf(c, 1000, 0.95) <= 0.05 / M < stats.binom.cdf(c + 1, 1000, 0.95)


def test_level_one_confirms_without_rerun() -> None:
    from judgebound.analysis import direct_threshold, failed_cells

    c = direct_threshold(180)  # the invented study has M = 180 pairs
    first = _first_phase(fail_hits=c)
    f = failed_cells(first)
    assert (f["level"] == "direct").all() and (f["M"] == 180).all()
    conf = confirm_failures(first, None)
    assert conf["confirmed"].all() and (conf["status"] == "confirmed (level 1)").all()


def test_level_two_uses_rerun_with_bonferroni_k() -> None:
    first = _first_phase(fail_hits=930)  # above c(180), below 936: re-run
    failed = first.loc[~first["passes"], "cell"].tolist()
    pending = confirm_failures(first, None)
    assert (pending["status"] == "pending re-run").all() and not pending["confirmed"].any()
    hits = {failed[0]: 3700, failed[1]: 3750, failed[2]: 3800, failed[3]: 3810, failed[4]: 3790}
    rerun = pd.DataFrame(
        [
            {
                "cell": c,
                "design": "uniform",
                "method": "A",
                "estimand": "finite",
                "hits": h,
                "R": 4000,
            }
            for c, h in hits.items()
        ]
    )
    conf = confirm_failures(first, rerun).set_index("cell")
    assert (conf["k"] == 5).all()
    assert conf.loc[failed[0], "confirmed"] and conf.loc[failed[1], "confirmed"]
    assert not conf.loc[failed[2:], "confirmed"].any()
    from scipy import stats

    assert conf.loc[failed[1], "p_value_rerun"] == pytest.approx(stats.binom.cdf(3750, 4000, 0.95))


def test_final_verdict_counts_only_confirmed_failures() -> None:
    first = _first_phase(fail_hits=930)
    v1 = validity(first).iloc[0]
    assert not v1["valid"] and v1["verdict"].startswith("outside the regime")
    assert "n*p=" in v1["failed_cells"]
    failed = first.loc[~first["passes"], "cell"].tolist()
    confirmed = {(c, "uniform", "A", "finite") for c in failed[:2]}
    v2 = validity(first, confirmed).iloc[0]
    assert v2["fails"] == 2 and v2["valid"] and v2["verdict"] == "valid"


def test_exact_method_failure_is_flagged_as_a_bug() -> None:
    rows = _summary_rows("E", [(0.2, k) for k in range(9)])
    assert validity(pd.DataFrame(rows)).iloc[0]["verdict"].startswith("INVALID: bug")


def test_analyze_with_confirmation_end_to_end(tmp_path: Path) -> None:
    raw, conf, out = tmp_path / "raw", tmp_path / "conf", tmp_path / "out"
    raw.mkdir()
    conf.mkdir()
    _invented_raw(raw)
    _invented_raw(conf)  # stands in for the re-run directory
    r = subprocess.run(
        [
            sys.executable,
            str(ROOT / "scripts" / "analyze.py"),
            "--results",
            str(raw),
            "--confirm",
            str(conf),
            "--out",
            str(out),
        ],
        capture_output=True,
        text=True,
    )
    assert r.returncode == 0, r.stderr
    assert (out / "confirmation.csv").exists() and (out / "validity_final.csv").exists()
    text = (out / "report.md").read_text()
    assert "final verdict (level-1 and level-2 confirmed failures)" in text
    assert "First phase" in text and "Appendix A: M = " in text
