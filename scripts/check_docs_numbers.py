# ruff: noqa: RUF001  (claims reproduce the typography of the documents)
"""Audit: every number in README.md and docs/report.md comes from a CSV or JSON file.

Each *claim* rebuilds, from a results file, the exact text where numbers appear in a
document; the check fails if that text is missing (a number differs). Every other numeric
token must be a fixed design constant (``CONSTANTS``: the grid, N, S, alpha, seeds, ...).
Code blocks, inline code, link targets, headings' section numbers and identifiers such as
E1, D7, H3 or U_CP(1; n) are not numbers to audit.

    uv run python scripts/check_docs_numbers.py      # exit 1 on any problem
"""

from __future__ import annotations

import html
import importlib.util
import json
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "docs/results"
P2 = RES / "phase2"
EX = P2 / "exploratory"
README, REPORT, SITE = "README.md", "docs/report.md", "site/index.html"

# Fixed by the design or by definition (never results): grid values, sizes, levels, seeds,
# thresholds, years of cited works, small integers used as counts in definitions.
CONSTANTS = {
    *("0", "1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "11", "12", "13"),
    *("0.5%", "1%", "3%", "5%", "20%", "95%", "80%", "0.005", "0.01", "0.05", "0.2", "0.5"),
    *("0.0125", "0.1", "0.3", "0.70", "0.7", "0.90", "0.9", "0.95", "0.97", "0.98", "0.995"),
    *("0.999", "0.8", "25", "50", "100", "200", "350", "400", "825", "865", "173", "1000"),
    *("4000", "936", "180", "90", "20", "405", "20261124", "20261125", "1956", "1963"),
    *("2001", "2026", "1.0"),
}


@dataclass(frozen=True)
class Claim:
    doc: str
    text: str
    source: str


def _j(name: str) -> Any:
    return json.loads((RES / name).read_text())


def _c(path: Path) -> pd.DataFrame:
    return pd.read_csv(path)


def pct(x: float, d: int) -> str:
    return f"{100 * x:.{d}f}%"


def thousands(n: float) -> str:
    return f"{int(n):,}".replace(",", " ")


def g(x: float) -> str:
    """Compact number: 0.125, 5, 0.089, 20."""
    return f"{x:.3f}".rstrip("0") if x < 1 else f"{x:g}"


# ------------------------------------------------------------------------------ claims
def readme_claims() -> list[Claim]:
    plan_ref = _j("plan_reference.json")
    u = next(d for d in plan_ref["designs"] if d["name"] == "uniform")["expected_upper"]
    reg = _c(EX / "regret_points.csv").set_index("option")
    uni = reg.loc["uniform/uniform-hypergeom", "overall"]
    other = reg.drop("uniform/uniform-hypergeom")["overall"].min()
    cross = _c(P2 / "crossing.csv")
    c1 = cross[(cross["p"] == 0.01) & (cross["rho"] == 0.1) & cross["bands"].str.startswith("n")]
    lo, hi = c1["crossing_n_interpolated"].min(), c1["crossing_n_interpolated"].max()
    w = _c(EX / "p20_winners.csv")
    w = w[(w["comparison"] == "best of 12") & (w["sens"] == 0.97)]
    real = w[w["z"] > 3]
    h3 = _j("phase2/h3_theorem.json")
    s = _c(P2 / "summary.csv")
    v = _c(P2 / "validity_final.csv")
    exact_fails = int(v.loc[v["guarantee"] == "exact", "fails"].sum())
    cp_fails = int(v.loc[v["method"] == "uniform-cp", "fails"].sum())
    low = _c(EX / "ppi_low_np.csv")
    cal = _j("petri_calibration.json")
    return [
        Claim(README, f"about {round(100 * u)}% ({pct(u, 2)},", "plan_reference.json"),
        Claim(README, f"never more than {uni:.2f} percentage points", "regret_points.csv"),
        Claim(README, f"the best of {len(reg)} (design, combination) options", "regret_points"),
        Claim(README, f"at least {other:.1f} points behind", "regret_points.csv"),
        Claim(
            README,
            f"at p = 1%, from about {round(lo, -1):.0f}–{round(hi, -1):.0f} labels",
            "crossing.csv",
        ),
        Claim(
            README,
            f"0.97/0.995: {real['paired_diff_points'].min():.0f}–"
            f"{real['paired_diff_points'].max():.1f} points from {real['n'].min()} labels",
            "p20_winners.csv",
        ),
        Claim(
            README,
            ("no failure" if exact_fails == 0 else f"{exact_fails} failures")
            + f" in {s['cell'].nunique()} cells",
            "validity_final.csv",
        ),
        Claim(
            README,
            f"({pct(h3['u_cp1']['100'], 1)} at n = 100, {pct(h3['u_cp1']['400'], 1)} at n = 400)",
            "h3_theorem.json",
        ),
        Claim(
            README,
            "| seeds (E2) | " + ("no failure |" if cp_fails == 0 else f"{cp_fails} failures |"),
            "validity_final.csv",
        ),
        Claim(
            README,
            "they failed every cell with n·p ≤ 4"
            if (low["failed"] == low["cells"]).all()
            else "NOT every cell failed",
            "ppi_low_np.csv",
        ),
        Claim(README, f"calibrated on {cal['transcripts']} public Petri", "petri_calibration"),
    ]


def _validity() -> pd.DataFrame:
    v = _c(P2 / "validity_final.csv")
    f = _c(P2 / "validity_first_phase.csv")[["family", "design", "method", "estimand", "fails"]]
    return v.merge(f, on=["family", "design", "method", "estimand"], suffixes=("", "_first"))


def _row(v: pd.DataFrame, fam: str, design: str, method: str) -> pd.Series:
    r = v[(v["family"] == fam) & (v["design"] == design) & (v["method"] == method)]
    assert len(r) == 1, (fam, design, method)
    return r.iloc[0]


def verdict_rows() -> list[Claim]:
    v = _validity()
    out = []

    def single(fam: str, design: str, method: str, label: str, verdict: str, np_: str) -> None:
        r = _row(v, fam, design, method)
        np_txt = g(r["min_cell_np"]) if np_ == "np" else np_
        out.append(
            Claim(
                REPORT,
                f"| {fam} | {label} | {r['fails_first']} → {r['fails']} | {r['t']} | "
                f"{r['primary_fails']} / {r['t_primary']} | {verdict} | "
                f"{r['min_coverage']:.3f} | {np_txt} |",
                "validity_*.csv",
            )
        )

    def pair(
        fam: str, design: str, m1: str, m2: str, label: str, verdict: str, design2: str = ""
    ) -> None:
        a, b = _row(v, fam, design, m1), _row(v, fam, design2 or design, m2)
        same = a["fails_first"] == b["fails_first"] and a["fails"] == b["fails"]
        fails = (
            f"{a['fails_first']} → {a['fails']} each"
            if same
            else f"{a['fails_first']} → {a['fails']} / {b['fails_first']} → {b['fails']}"
        )
        prim = (
            f"{a['primary_fails']} / {a['t_primary']}"
            if a["primary_fails"] == b["primary_fails"]
            else f"{a['primary_fails']} and {b['primary_fails']} / {a['t_primary']}"
        )
        np_ = (
            g(a["min_cell_np"])
            if a["min_cell_np"] == b["min_cell_np"]
            else f"{g(a['min_cell_np'])} / {g(b['min_cell_np'])}"
        )
        out.append(
            Claim(
                REPORT,
                f"| {fam} | {label} | {fails} | {a['t']} | {prim} | {verdict} | "
                f"{a['min_coverage']:.3f} / {b['min_coverage']:.3f} | {np_} |",
                "validity_*.csv",
            )
        )

    out_regime = "outside the regime it was designed for"
    single("base", "uniform", "ppi++", "ppi++", out_regime, "np")
    single("base", "uniform", "cluster-ppi++", "cluster-ppi++", out_regime, "np")
    for m in ("rogan-gladen-bootstrap-cluster",):
        single("base", "uniform", m, m, out_regime, "np")
    single(
        "base",
        "uniform",
        "rogan-gladen-delta-cluster",
        "rogan-gladen-delta-cluster",
        "valid (at the threshold)",
        "np",
    )
    single("base", "uniform", "rogan-gladen-delta", "rogan-gladen-delta", "valid", "np")
    jn = _c(EX / "jeffreys_neyman_cells.csv")
    six = jn[jn["share_x_h_0"] > 0.5]
    single(
        "base",
        "neyman",
        "ht-bonferroni-jeffreys",
        "ht-bonferroni-jeffreys [neyman]",
        "approximate",
        f"{g(_row(v, 'base', 'neyman', 'ht-bonferroni-jeffreys')['min_cell_np'])}; decisive "
        f"stratum n_eff·p_h {six['n_eff_p_h_median'].min():.1f}–"
        f"{six['n_eff_p_h_median'].max():.1f} ({len(six)} of {len(jn)} cells, §8.1)",
    )
    single(
        "base",
        "min-upper",
        "ht-bonferroni-jeffreys",
        "ht-bonferroni-jeffreys [min-upper]",
        "valid",
        "np",
    )
    single("base", "uniform", "naive-wilson", "naive-wilson", "outside its assumptions", "np")
    single(
        "base",
        "uniform",
        "naive-cluster-wilson",
        "naive-cluster-wilson",
        "outside its assumptions",
        "np",
    )
    pair("judge-seed", "uniform", "ppi++", "cluster-ppi++", "ppi++ / cluster-ppi++", out_regime)
    pair(
        "judge-seed",
        "neyman",
        "ht-bonferroni-jeffreys",
        "ht-bonferroni-jeffreys",
        "ht-bonferroni-jeffreys [neyman / min-upper]",
        "valid",
        design2="min-upper",
    )
    pair(
        "informative-refusal",
        "uniform",
        "ppi++",
        "cluster-ppi++",
        "ppi++ / cluster-ppi++",
        out_regime,
    )
    single(
        "informative-refusal",
        "neyman",
        "ht-bonferroni-jeffreys",
        "ht-bonferroni-jeffreys [neyman]",
        "valid",
        "np",
    )
    single("conditional", "uniform", "ppi++", "ppi++", out_regime, "np")
    pair(
        "informative-bands",
        "uniform",
        "ppi++",
        "cluster-ppi++",
        "ppi++ / cluster-ppi++",
        out_regime,
    )
    groups, clean = len(v), int((v["fails"] == 0).sum())
    listed = int((v["fails_first"] > 0).sum())
    confirmed = int((v["fails"] > 0).sum())
    out += [
        Claim(
            REPORT,
            f"**{clean} of the {groups} groups have no confirmed failure.**",
            "validity_final.csv",
        ),
        Claim(
            REPORT,
            f"the {listed} groups with at least one first-phase failure ({confirmed} with a "
            "confirmed failure)",
            "validity_*.csv",
        ),
        Claim(
            REPORT,
            f"which would have reported the design's n·p = "
            f"{g(_row(v, 'base', 'neyman', 'ht-bonferroni-jeffreys')['min_cell_np'])}",
            "validity_final.csv",
        ),
    ]
    thr = v.groupby("family")[["t", "cells"]].first()
    out.append(
        Claim(
            REPORT,
            f"{thr.loc['base', 't']} of {thr.loc['base', 'cells']} cells in the base family, "
            f"{thr.loc['judge-seed', 't']} of {thr.loc['judge-seed', 'cells']} in the judge "
            f"arms, {thr.loc['conditional', 't']} of {thr.loc['conditional', 'cells']} for the "
            f"conditional configurations, {thr.loc['informative-bands', 't']} of "
            f"{thr.loc['informative-bands', 'cells']} for the bands arm",
            "validity_final.csv",
        )
    )
    return out


def report_claims() -> list[Claim]:
    out: list[Claim] = []
    cal = _j("petri_calibration.json")
    out.append(Claim(REPORT, f"calibrated on {cal['transcripts']} public Petri", "calibration"))
    # 2.1 confirmation
    conf = _c(P2 / "confirmation.csv")
    lvl1 = conf[conf["level"] == "direct"]
    rerun = conf[conf["level"] == "rerun"]
    c_m, m_ = int(conf["c_M"].iloc[0]), int(conf["M"].iloc[0])
    out += [
        Claim(REPORT, f"| first-phase failures | {len(conf)} |", "confirmation.csv"),
        Claim(
            REPORT,
            f"| confirmed at level 1 (≤ {c_m}/1000 hits, M = {m_}, c(M) = {c_m}) | "
            f"{int(lvl1['confirmed'].sum())} |",
            "confirmation.csv",
        ),
        Claim(
            REPORT,
            f"({rerun['hits'].min()}–{rerun['hits'].max()} hits) | {len(rerun)}, in "
            f"{len((P2 / 'rerun_cells.txt').read_text().split())} cells |",
            "confirmation.csv, rerun_cells.txt",
        ),
        Claim(
            REPORT,
            f"| confirmed at level 2 (exact binomial test at 0.05/k) | "
            f"{int(rerun['confirmed'].sum())} |",
            "confirmation.csv",
        ),
        Claim(REPORT, f"| not confirmed | {int((~conf['confirmed']).sum())} |", "conf"),
    ]
    out += verdict_rows()
    # 4. main panel
    s = _c(P2 / "summary.csv")
    main = s[
        (s["family"] == "base")
        & (s["p"] == 0.01)
        & (s["sens"] == 0.9)
        & (s["rho"] == 0.1)
        & (s["estimand"] == "finite")
    ]
    uni = main[main["method"] == "uniform-hypergeom"].set_index("n")
    ney = main[(main["design"] == "neyman") & (main["method"] == "ht-bonferroni-exact")]
    ney = ney.set_index("n")
    ns = [25, 50, 100, 200, 400]
    out += [
        Claim(
            REPORT,
            "| uniform (hypergeometric), E[U] | "
            + " | ".join(pct(uni.loc[n, "mean_upper"], 2) for n in ns)
            + " |",
            "summary.csv",
        ),
        Claim(
            REPORT,
            "| Neyman + Bonferroni, E[U] | "
            + " | ".join(pct(ney.loc[n, "mean_upper"], 2) for n in ns)
            + " |",
            "summary.csv",
        ),
        Claim(
            REPORT,
            f"At n = 200, P(U < 3%) is {uni.loc[200, 'p_below_target']:.3f} for uniform and "
            f"{ney.loc[200, 'p_below_target']:.3f} for Neyman",
            "summary.csv",
        ),
    ]
    cross = _c(P2 / "crossing.csv")
    neutral = cross["bands"].str.startswith("n")
    main_cross = cross[
        (cross["p"] == 0.01) & (cross["sens"] == 0.9) & (cross["rho"] == 0.1) & neutral
    ]["crossing_n_interpolated"].iloc[0]
    bands_cross = cross[~neutral]["crossing_n_interpolated"].iloc[0]
    out.append(Claim(REPORT, f"E[U] up to n ≈ {main_cross:.0f};", "crossing.csv"))
    e2 = _c(P2 / "e2_cost.csv")
    e2 = e2[(e2["family"] == "base") & (e2["p"] <= 0.01)]
    out.append(
        Claim(
            REPORT,
            f"costs {e2['mean'].min():.2f}–{e2['mean'].max():.2f} percentage points of E[U]",
            "e2_cost.csv",
        )
    )
    # 5. H3
    h3 = _j("phase2/h3_theorem.json")
    out += [
        Claim(
            REPORT,
            "| U_CP(0; n) | "
            + " | ".join(
                pct(h3["u_cp0"][str(n)], 1 if h3["u_cp0"][str(n)] > 0.1 else 2) for n in ns
            )
            + " |",
            "h3_theorem.json",
        ),
        Claim(
            REPORT,
            "| U_CP(1; n) | "
            + " | ".join(
                pct(h3["u_cp1"][str(n)], 1 if h3["u_cp1"][str(n)] > 0.1 else 2) for n in ns
            )
            + " |",
            "h3_theorem.json",
        ),
        Claim(
            REPORT,
            f"theorem region is {h3['vacuous_np_poisson']:.1f} ≲ n·p̄ ≤ "
            f"{h3['corollary_lambda_star_poisson']:.2f}",
            "h3_theorem.json",
        ),
        Claim(
            REPORT,
            f"Over {h3['non_vacuous']}\nnon-vacuous configurations "
            f"({h3['non_vacuous_k_star_ge_1']} of them",
            "h3_theorem.json",
        ),
        Claim(
            REPORT,
            f"the largest ratio is {h3['max_ratio_fail_over_binomial']:.5f}",
            "h3_theorem.json",
        ),
        Claim(
            REPORT,
            f"(n ≤ {h3['one_seed_vacuous_up_to_n']} with\nS = {h3['S']})",
            "h3_theorem.json",
        ),
    ]
    ex = h3["truncate_example"]
    out.append(
        Claim(
            REPORT,
            f"the coverage is {ex['coverage_without_truncate']:.3f}\nwithout truncation and "
            f"{ex['coverage_with_truncate']:.3f} with it",
            "h3_theorem.json",
        )
    )
    reg = _c(EX / "h3_regions_pooled.csv").set_index("region")
    for key, label, bound in (
        ("vacuous", "vacuous: p̄ ≤ U_CP(0; n)", "0 (cannot fail)"),
        ("theorem (k*=0)", "theorem: U_CP(0; n) < p̄ ≤ U_CP(1; n)", None),
        ("conjecture (k*>=1)", "conjecture: p̄ > U_CP(1; n)", "—"),
    ):
        r = reg.loc[key]
        fail = "0" if r["observed_failure"] == 0 else f"{r['observed_failure']:.3f}"
        b = bound if bound is not None else f"{r['mean_theorem_bound']:.3f}"
        out.append(
            Claim(
                REPORT,
                f"| {label} | {thousands(r['replicates'])} | {r['coverage']:.3f} | {fail} | {b} |",
                "h3_regions_pooled.csv",
            )
        )
    # 6. PPI++
    low = _c(EX / "ppi_low_np.csv")
    pp = low[low["method"] == "ppi++"]
    q = low.groupby("n_p")["p_no_positive"].max()
    out += [
        Claim(
            REPORT,
            f"{int(pp['failed'].sum())} of {int(pp['cells'].sum())} for each, with "
            f"coverage at most {low.loc[low['n_p'] == low['n_p'].max(), 'coverage_max'].max():.3f}"
            f" at n·p = {low['n_p'].max():g} and as low as {low['coverage_min'].min():.3f} at\n"
            f"n·p = {low.loc[low['coverage_min'].idxmin(), 'n_p']:g}",
            "ppi_low_np.csv",
        ),
        Claim(
            REPORT,
            f"which is {q[0.125]:.2f} at n·p = 0.125, {q[1.0]:.2f} at\nn·p = 1, {q[2.0]:.2f} "
            f"at n·p = 2 and {q[4.0]:.3f} at n·p = 4",
            "ppi_low_np.csv",
        ),
        Claim(
            REPORT,
            f"cells with n·p = 4 still cover at most "
            f"{low.loc[low['n_p'] == 4, 'coverage_max'].max():.3f}",
            "ppi_low_np.csv",
        ),
    ]
    k = _c(EX / "ppi_coverage_by_klab_primary.csv").set_index(["method", "K_lab"])["coverage"]
    out += [
        Claim(
            REPORT,
            f"regime is {k[('ppi++', 'K_lab = 0')]:.3f} (PPI++) and "
            f"{k[('cluster-ppi++', 'K_lab = 0')]:.3f} (cluster-PPI++)",
            "ppi_coverage_by_klab_primary.csv",
        ),
        Claim(
            REPORT,
            f"Given K_lab ≥ 1 the coverage is {k[('ppi++', 'K_lab >= 1')]:.3f} (PPI++) and "
            f"{k[('cluster-ppi++', 'K_lab >= 1')]:.3f}",
            "ppi_coverage_by_klab_primary.csv",
        ),
    ]
    allp = _c(EX / "ppi_by_pn_all.csv")
    top = allp[allp["n_p"] == allp["n_p"].max()].set_index("method")
    out.append(
        Claim(
            REPORT,
            f"some up to n·p = {allp['n_p'].max():g} (p = 20%, n = 400: "
            f"{top.loc['ppi++', 'confirmed_failures']} of {top.loc['ppi++', 'cells']} cells for "
            f"PPI++,\n{top.loc['cluster-ppi++', 'confirmed_failures']} of "
            f"{top.loc['cluster-ppi++', 'cells']} for cluster-PPI++)",
            "ppi_by_pn_all.csv",
        )
    )
    # 7. naive
    d = _j("derived.json")
    ps = d["naive_p_star"]
    out += [
        Claim(
            REPORT,
            f"On the grid p* is {ps['0.9/0.98']:.3f} (0.90/0.98) and {ps['0.7/0.95']:.3f} "
            f"(0.70/0.95, 0.97/0.995)",
            "derived.json",
        ),
        Claim(
            REPORT,
            f"p* ≈ {round(100 * d['naive_p_star_example_0.9/0.999'])}%",
            "derived.json",
        ),
    ]
    # 8. regret, Neyman, p = 20%
    rg = _c(EX / "regret_points.csv").set_index("option")
    rp = _c(EX / "regret_points_by_p.csv").set_index("option")
    uni_p = rp.loc["uniform/uniform-hypergeom"]
    out += [
        Claim(
            REPORT,
            f"largest regret is {rg.loc['uniform/uniform-hypergeom', 'overall']:.2f} points",
            "regret_points.csv",
        ),
        Claim(REPORT, f"the best of {len(rg)} (design, combination) options", "regret_points"),
        Claim(
            REPORT,
            f"falls to {max(uni_p['0.005'], uni_p['0.01']):.2f} points or less at p ≤ 1%",
            "regret_points_by_p.csv",
        ),
        Claim(
            REPORT,
            f"at least {rg.drop('uniform/uniform-hypergeom')['overall'].min():.1f} points; Neyman"
            f" with\nBonferroni reaches {rg.loc['neyman/ht-bonferroni-exact', 'overall']:.1f}",
            "regret_points.csv",
        ),
    ]
    ni = _c(EX / "neyman_intuition.csv").set_index("n")
    out += [
        Claim(REPORT, f"These are n_c ≈ {ni['n_c'].iloc[0]} of 865", "neyman_intuition.csv"),
        Claim(REPORT, f"W₁ ≈ {ni['W_1'].mean():.3f} of the transcripts", "neyman_intuition.csv"),
        Claim(
            REPORT,
            f"With n_c = {ni['n_c'].iloc[0]} this gives {pct(ni.loc[100, 'approx'], 2)},\n"
            f"{pct(ni.loc[200, 'approx'], 2)} and {pct(ni.loc[400, 'approx'], 2)} at n = 100, "
            f"200 and 400, against {pct(ni.loc[100, 'observed_E_U'], 2)}, "
            f"{pct(ni.loc[200, 'observed_E_U'], 2)} and {pct(ni.loc[400, 'observed_E_U'], 2)} "
            "observed",
            "neyman_intuition.csv",
        ),
    ]
    w = _c(EX / "p20_winners.csv")
    b = w[w["comparison"] == "best of 12"].set_index(["sens", "n"])

    def pm(sens: float, n: int) -> str:
        r = b.loc[(sens, n)]
        return f"{r['paired_diff_points']:.2f} ± {r['mcse_points']:.2f}"

    lo9 = b.loc[(0.9, 100)]
    hi9 = b.loc[(0.9, 200)]
    out += [
        Claim(REPORT, f"at n = 50 ({pm(0.97, 50)} points)", "p20_winners.csv"),
        Claim(
            REPORT,
            f"at n = 100 and 200 ({pm(0.97, 100)} and {pm(0.97, 200)})",
            "p20_winners.csv",
        ),
        Claim(
            REPORT,
            f"{lo9['paired_diff_points']:.2f}–{hi9['paired_diff_points']:.2f} points "
            f"({lo9['z']:.1f} and {hi9['z']:.1f} MCSE)",
            "p20_winners.csv",
        ),
    ]
    # 8.1 Jeffreys
    z = d["zero_event_thresholds"]["0.05"]
    out.append(
        Claim(
            REPORT,
            f"window is {z['jeffreys_np']:.2f} < n·p ≤ {z['cp_np']:.2f} at α′ = 0.05, and the\n"
            f"failure probability there is up to e^{{−{z['jeffreys_np']:.2f}}} = "
            f"{z['max_failure']:.3f}",
            "derived.json",
        )
    )
    jw = _c(EX / "jeffreys_fpc_window.csv")
    jw5 = jw[jw["alpha_h"] == 0.05].set_index("n_h")
    for n_h in (50, 200, 350):
        r = jw5.loc[n_h]
        out.append(
            Claim(
                REPORT,
                f"| {n_h} | ({r['lower_edge_neff_pi']:.2f}, {r['upper_edge_neff_pi']:.2f}] | "
                f"{r['max_failure']:.3f} |",
                "jeffreys_fpc_window.csv",
            )
        )
    out.append(
        Claim(
            REPORT,
            f"can therefore fail with probability up to about {jw5['max_failure'].max():.2f}",
            "jeffreys_fpc_window.csv",
        )
    )
    out.append(
        Claim(
            REPORT,
            f"The lower edge stays near {jw5['lower_edge_neff_pi'].mean():.1f}",
            "jeffreys_fpc_window.csv",
        )
    )
    jn = _c(EX / "jeffreys_neyman_cells.csv")
    six = jn[jn["share_x_h_0"] > 0.5]
    two = jn[jn["share_x_h_0"] <= 0.5]
    out += [
        Claim(REPORT, f"In all {len(jn)} failing cells the decisive", "jeffreys_neyman_cells"),
        Claim(
            REPORT,
            f"* **{len(six)} cells:** {100 * six['share_x_h_0'].min():.0f}–"
            f"{100 * six['share_x_h_0'].max():.1f}% of the failures",
            "jeffreys_neyman_cells.csv",
        ),
        Claim(
            REPORT,
            f"(N_h ≈ {six['N_h'].min():.0f}–{six['N_h'].max():.0f}, n_h ≈ "
            f"{six['n_h'].min():.0f}–{six['n_h'].max():.0f}). The stratum's n_eff·p_h has "
            f"median {six['n_eff_p_h_median'].min():.2f}–{six['n_eff_p_h_median'].max():.2f}",
            "jeffreys_neyman_cells.csv",
        ),
        Claim(
            REPORT,
            f"* **{len(two)} cells:** the failures have a median of "
            f"{two['x_h_median'].median():.0f} events",
            "jeffreys_neyman_cells.csv",
        ),
        Claim(
            REPORT,
            f"In {100 * six['share_in_window'].min():.0f}–{100 * six['share_in_window'].max():.0f}"
            f"% of the failures of the first {len(six)} cells",
            "jeffreys_neyman_cells.csv",
        ),
        Claim(REPORT, f"level-2 data, R = {int(jn['R'].iloc[0])}.", "jeffreys_neyman_cells.csv"),
    ]
    # 9. exploratory
    fam = _c(EX / "h3_vacuity_by_family.csv").set_index("family")
    out.append(
        Claim(
            REPORT,
            f"H3 is non-vacuous in {fam.loc['base', 'nonvacuous_cells']}/"
            f"{fam.loc['base', 'cells']} base cells, {fam.loc['judge-seed', 'nonvacuous_cells']}/"
            f"{fam.loc['judge-seed', 'cells']} judge-seed, "
            f"{fam.loc['informative-refusal', 'nonvacuous_cells']}/"
            f"{fam.loc['informative-refusal', 'cells']}\ninformative-refusal, "
            f"{fam.loc['informative-bands', 'nonvacuous_cells']}/"
            f"{fam.loc['informative-bands', 'cells']} bands and "
            f"{fam.loc['conditional', 'nonvacuous_cells']}/{fam.loc['conditional', 'cells']} "
            f"conditional cells. The minimum coverage on the\nnon-vacuous cells is "
            f"{fam['min_coverage_nonvacuous'].min():.3f}",
            "h3_vacuity_by_family.csv",
        )
    )
    sh = _c(EX / "exact_methods_share_possible.csv")
    prim = sh[sh["family"] == "base"][["p=0.005", "p=0.01"]].to_numpy()
    cs = sh[sh["family"] == "conditional"].set_index("method")
    strat = cs.drop(["uniform-hypergeom", "uniform-betting"])[["p=0.003578", "p=0.00578"]]
    uni_one = cs.loc[["uniform-hypergeom", "uniform-betting"], "p=0.00578"]
    uni_beta = cs.loc[["uniform-hypergeom", "uniform-betting"], "p=0.003578"]
    lo_share = 100 * prim.min()
    out += [
        Claim(
            REPORT,
            f"At p ≤ 1%: in {lo_share:.1f}–{100 * prim.max():.0f}% of replicates",
            "exact_methods_share_possible.csv",
        ),
        Claim(
            REPORT,
            (
                "configurations: never for the stratified designs; "
                if (strat == 0).all().all()
                else "STRATIFIED NOT NEVER "
            )
            + f"for `uniform-hypergeom` and `uniform-betting`, in {100 * uni_one.max():.0f}% of "
            "the *one-seed* replicates (averaged over n) and "
            + ("never in *beta-draw*" if (uni_beta == 0).all() else "NOT never in beta-draw"),
            "exact_methods_share_possible.csv",
        ),
    ]
    hp = _c(EX / "hprime_by_design_n.csv")
    hp = hp[hp["design"] == "neyman"].set_index("n")["share_H1"]
    out.append(
        Claim(
            REPORT,
            f"(H′ = 1) in {100 * hp[100]:.0f}%, {100 * hp[200]:.0f}% and {100 * hp[400]:.0f}% "
            f"of replicates at n = 100, 200 and 400",
            "hprime_by_design_n.csv",
        )
    )
    cf = _c(EX / "crossing_fixed_vs_best.csv")
    for p, lab in ((0.005, "0.5%"), (0.01, "1%"), (0.05, "5%"), (0.2, "20%")):
        cells = []
        for se in (0.7, 0.9, 0.97):
            r = cf[(cf["p"] == p) & (cf["sens"] == se)].iloc[0]
            best = r["crossing_n_interpolated_best_of_12"]
            best_txt = (
                f"≤ {int(r['first_n_stratified_better_best_of_12'])}"
                if pd.isna(best)
                else f"{best:.0f}"
            )
            cells.append(f"{best_txt} / {r['crossing_n_interpolated_neyman_bonferroni']:.0f}")
        out.append(Claim(REPORT, f"| {lab} | " + " | ".join(cells) + " |", "crossing_fixed"))
    out.append(
        Claim(
            REPORT,
            f"the crossing is {bands_cross:.0f}, against {main_cross:.0f} with\nthe calibrated",
            "crossing.csv",
        )
    )
    b9 = b.loc[(0.9, 100)]
    out.append(
        Claim(
            REPORT,
            f"where the {cross[(cross['p'] == 0.2) & (cross['sens'] == 0.9) & (cross['rho'] == 0.1)]['crossing_n_interpolated'].iloc[0]:.0f} is\n"  # noqa: E501
            f"  an interpolation between differences of {b9['z']:.1f} and "
            f"{b.loc[(0.9, 200), 'z']:.1f} MCSE",
            "crossing.csv, p20_winners.csv",
        )
    )
    es = _j("early_stopping.json")
    esd = pd.DataFrame(es["summary"])
    for t, lab in ((0.03, "3%"), (0.05, "5%")):
        for n_max in (400, 865):
            r = esd[(esd["target"] == t) & (esd["n_max"] == n_max)].iloc[0]
            out.append(
                Claim(
                    REPORT,
                    f"| {lab} | {n_max} | {r['p_reached']:.3f} | {r['mean_n_stop']:.0f} | "
                    f"{r['q80_n_stop']:.0f} | {es['fixed_n_80pct'][str(t)]} |",
                    "early_stopping.json",
                )
            )
    out += [
        Claim(
            REPORT,
            f"Coverage at the stopping time is {esd['coverage_at_stop'].min():.3f}, and "
            f"{esd['coverage_whole_path'].min():.3f}–{esd['coverage_whole_path'].max():.3f} "
            "over the whole path",
            "early_stopping.json",
        ),
        Claim(REPORT, f"p = 1%, N = {es['N']}, R = {es['R']}", "early_stopping.json"),
    ]
    # 11. reproduction: the manifests keep the pre-rewrite hashes, resolved by provenance.md
    pc = _j("phase2/provenance_confirm.json")
    prov = _j("phase2/provenance.json")
    (c1, k1), (c2, k2) = sorted(pc["cells_by_commit"].items(), key=lambda kv: -kv[1])
    out += [
        Claim(
            REPORT,
            f"commit `{resolve_commit(prov['git_commit'])}`, root seed {prov['root_seed']}, "
            f"R = {prov['reps']}",
            "provenance.json, docs/provenance.md",
        ),
        Claim(
            REPORT,
            f"root seed {pc['root_seed']}, R = {pc['reps']}: {k1} cells at "
            f"`{resolve_commit(c1)}` and {k2} at `{resolve_commit(c2)}`",
            "provenance_confirm.json, docs/provenance.md",
        ),
    ]
    return out


def commit_map(root: Path = ROOT) -> list[tuple[str, str, str, str]]:
    """(old, intermediate, new, tree) rows of docs/provenance.md ("" when there is no old)."""
    text = (root / "docs/provenance.md").read_text(encoding="utf-8")
    h = r"`([0-9a-f]{40})`"
    rows: list[tuple[str, str, str, str]] = re.findall(
        rf"^\| (?:{h}|—) \| {h} \| {h} \| {h} \|$", text, re.M
    )
    return rows


def resolve_commit(h: str) -> str:
    """Current short hash for a hash from before the rewrites (old or intermediate)."""
    for old, inter, new, _ in commit_map():
        if (old and old.startswith(h)) or inter.startswith(h):
            return new[:7]
    return h[:7]


def provenance_problems(root: Path = ROOT) -> list[str]:
    """Every rewritten commit has the tree the table lists (checked when it is present)."""
    out = []
    rows = commit_map(root)
    if not rows:
        return ["docs/provenance.md: no commit table"]
    for _old, _inter, new, tree in rows:
        got = subprocess.run(
            ["git", "-C", str(root), "rev-parse", "--verify", "--quiet", f"{new}^{{tree}}"],
            capture_output=True,
            text=True,
        )
        if got.returncode != 0:
            continue  # commit not in this clone (e.g. a shallow CI checkout)
        if got.stdout.strip() != tree:
            out.append(f"docs/provenance.md: {new[:7]} has tree {got.stdout.strip()[:7]}")
    return out


# ------------------------------------------------------------------------------ check
NUM = re.compile(r"(?<![\w.§^′₁])\d{1,3}(?: \d{3})+(?![\d.])|(?<![\w.§^′₁])\d+(?:\.\d+)?%?")
SKIP = [
    re.compile(r"```.*?```", re.S),  # code blocks
    re.compile(r"`[^`\n]*`"),  # inline code
    re.compile(r"\]\([^)]*\)"),  # link targets
    re.compile(r"<[a-zA-Z/][^>\n]*>"),  # HTML tags and their attributes in Markdown
    re.compile(r"^#+ [\d.]+ ", re.M),  # section numbers in headings
    re.compile(r"U_CP\([01]; n\)|ICC\(3,1\)|α\^\{1/n\}|\(1 − p̄\)\^n|\(1 − p\)\^n"),
    re.compile(r"\(1−p\)\^n|χ²₁\(1 − α′\)/\(2n\)|E\[z\^K\] ≤ \(1 − \(1 − z\) p̄\)\^n"),
    re.compile(r"Theorem \d|Appendix A|§\d+(\.\d+)?|\bD\d\b|\bE\d\b|\bH\d\b|\bQ\d\b"),
    re.compile(r"\[[^\]]*\.(?:csv|json|md)\]"),  # link texts that are file names
]


def _masked(text: str, spans: list[tuple[int, int]]) -> str:
    chars = list(text)
    for a, b in spans:
        for i in range(a, b):
            if chars[i] not in "\n":
                chars[i] = " "
    return "".join(chars)


def site_claims() -> list[Claim]:
    """site/index.html: the static text (what a reader without JavaScript sees)."""
    plan_ref = _j("plan_reference.json")
    hero = next(d for d in plan_ref["designs"] if d["name"] == "uniform")["expected_upper"]
    data = json.loads((ROOT / "site/data.json").read_text())
    cd = data["calc_default"]
    h3 = _j("phase2/h3_theorem.json")
    reg = _c(EX / "regret_points.csv").set_index("option")
    cross = data["main"]["crossing"]
    return [
        Claim(SITE, f"is on average {pct(hero, 2)}", "plan_reference.json"),
        Claim(
            SITE,
            f"{pct(h3['u_cp0']['50'], 2)} smallest valid upper bound with no positive in 50 labels",
            "h3_theorem.json",
        ),
        Claim(SITE, f"true rate p {pct(cd['p'], 1)}", "site/data.json"),
        Claim(SITE, f"labels n {cd['n']}", "site/data.json"),
        Claim(SITE, f"transcripts N {cd['N']}", "site/data.json"),
        Claim(SITE, f"target {pct(cd['target'], 1)}", "site/data.json"),
        Claim(
            SITE,
            f"expected upper bound E[U] {pct(cd['eu'], 2)} P(U < target) {cd['pBelow']:.2f}",
            "site/data.json",
        ),
        Claim(SITE, f"overtakes uniform at about {round(cross)} labels", "crossing.csv"),
        Claim(
            SITE,
            f"never more than {reg.loc['uniform/uniform-hypergeom', 'overall']:.2f} percentage "
            f"points behind the best option; every fixed stratified option was at least "
            f"{reg.drop('uniform/uniform-hypergeom')['overall'].min():.1f} points behind",
            "regret_points.csv",
        ),
        Claim(
            SITE,
            f"{pct(h3['u_cp0']['100'], 2)} – {pct(h3['u_cp1']['100'], 2)} theorem region at 100",
            "h3_theorem.json",
        ),
    ]


def html_text(raw: str) -> str:
    """What a reader sees: no scripts, styles, code blocks, navigation or tags."""
    for rx in (
        r"<script\b.*?</script>",
        r"<style\b.*?</style>",
        r"<pre\b.*?</pre>",
        r"<nav\b.*?</nav>",
        r"<head>.*?</head>",
    ):
        raw = re.sub(rx, " ", raw, flags=re.S)
    raw = re.sub(r"<[^>]+>", " ", raw)
    raw = re.sub(r"\b0\d · ", " ", raw)  # section numbers in kickers
    return html.unescape(raw)


def site_data_matches() -> list[str]:
    """site/data.json must be exactly what scripts/site_data.py builds from the results."""
    spec = importlib.util.spec_from_file_location("site_data", ROOT / "scripts/site_data.py")
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    fresh = json.dumps(mod.build(), sort_keys=True, separators=(",", ":")) + "\n"
    stored = (ROOT / "site/data.json").read_text()
    return [] if fresh == stored else ["site/data.json differs from scripts/site_data.py"]


PLACEHOLDER = re.compile(
    r"<OWNER>|<NOME COGNOME>|<REPO_URL>|<you>|&lt;OWNER&gt;|&lt;NOME COGNOME&gt;|&lt;REPO_URL&gt;"
)


def placeholders(root: Path = ROOT) -> list[str]:
    """Placeholders left in anything a reader sees (outreach drafts included when present)."""
    files = [root / "README.md", root / "CITATION.cff", root / "LEARNING.md"]
    files += sorted((root / "docs").rglob("*.md")) + sorted((root / "examples").rglob("*.md"))
    files += [f for f in sorted((root / "site").rglob("*")) if f.suffix in (".html", ".js", ".css")]
    out = []
    for f in files:
        if not f.is_file():
            continue
        for i, line in enumerate(f.read_text(encoding="utf-8").splitlines(), start=1):
            for m in PLACEHOLDER.finditer(line):
                out.append(f"{f.relative_to(root)}:{i}: placeholder {m.group(0)!r}")
    return out


def check(root: Path = ROOT) -> tuple[list[str], list[str]]:
    """Returns (claims whose text is missing, numeric tokens not covered)."""
    claims = readme_claims() + report_claims() + site_claims()
    problems: list[str] = site_data_matches() + placeholders(root) + provenance_problems()
    covered: dict[str, list[tuple[int, int]]] = {}
    texts = {d: (root / d).read_text(encoding="utf-8") for d in (README, REPORT, SITE)}
    texts[SITE] = html_text(texts[SITE])
    for c in claims:
        # line breaks and indentation in the document do not matter
        rx = re.compile(r"\s+".join(re.escape(w) for w in c.text.split()))
        found = [m.span() for m in rx.finditer(texts[c.doc])]
        if not found:
            problems.append(f"{c.doc}: expected (from {c.source}): {c.text!r}")
        covered.setdefault(c.doc, []).extend(found)
    uncovered: list[str] = []
    for d, t in texts.items():
        spans = list(covered.get(d, []))
        for rx in SKIP:
            spans += [m.span() for m in rx.finditer(t)]
        masked = _masked(t, spans)
        for m in NUM.finditer(masked):
            tok = m.group(0)
            if tok in CONSTANTS:
                continue
            line = t.count("\n", 0, m.start()) + 1
            uncovered.append(f"{d}:{line}: {tok!r}")
    return problems, uncovered


def main() -> None:
    problems, uncovered = check()
    for p in problems:
        print("MISMATCH", p)
    for u in uncovered:
        print("UNSOURCED", u)
    print(f"{len(problems)} mismatches, {len(uncovered)} unsourced numbers")
    sys.exit(1 if problems or uncovered else 0)


if __name__ == "__main__":
    main()
