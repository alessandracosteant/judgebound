"""Pre-registered analysis of the simulation study (docs/prereg.md), numeric part.

Raw results are one Parquet file per cell; ``summarize_file`` reduces each to one row per
(cell, design, method, estimand), so the full study is never loaded into memory at once.

Success criterion (registered):
* a cell passes if hits >= c*(R) = floor(R * (0.95 - 2 * sqrt(0.95 * 0.05 / R))), i.e.
  coverage >= 0.936 at R = 1000 (hits >= 936);
* q(R) = P(Bin(R, 0.95) < c*) is the chance a cell with exactly nominal coverage fails;
* for a family of m cells, t(m) = smallest t with P(Bin(m, q) > t) <= 5%; a method is
  valid on a family if it fails at most t(m) cells, AND at most t(m_p) of the m_p cells of
  the primary regime (p <= 1%).
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import cast

import numpy as np
import pandas as pd
from scipy import stats

__all__ = [
    "CELL_COLUMNS",
    "CONFIRM_R",
    "cell_pass_count",
    "confirm_failures",
    "crossing_points",
    "direct_threshold",
    "e2_cost",
    "failed_cells",
    "false_fail_rate",
    "family_threshold",
    "relevant",
    "summarize_file",
    "validity",
]

NOMINAL = 0.95
TARGET_UPPER = 0.03
PRIMARY_MAX_P = 0.0105  # p <= 1% (conditional configurations sit at 0.0058-0.0104)
CELL_COLUMNS = ["cell", "family", "p", "sens", "spec", "rho", "n", "config", "fix"]
KEY = [*CELL_COLUMNS, "design", "method", "estimand", "guarantee"]
EXACT_STRATIFIED = ("ht-bonferroni-exact", "ht-fisher", "ht-uits", "ht-betting-sidak")
STRATIFIED_DESIGNS = ("neyman", "min-upper", "uits-greedy")
CONFIRM_R = 4000  # replicates per re-run cell in the confirmatory phase
CONFIRM_LEVEL = 0.05


def cell_pass_count(R: int) -> int:
    """c*(R): the smallest number of covering replicates that passes a cell."""
    return math.floor(R * (NOMINAL - 2 * math.sqrt(NOMINAL * (1 - NOMINAL) / R)) + 1e-9)


def false_fail_rate(R: int) -> float:
    """q(R) = P(Bin(R, 0.95) < c*(R))."""
    return float(stats.binom.cdf(cell_pass_count(R) - 1, R, NOMINAL))


def family_threshold(m: int, q: float, level: float = 0.05) -> int:
    """Smallest t with P(Bin(m, q) > t) <= level."""
    for t in range(m + 1):
        if stats.binom.sf(t, m, q) <= level:
            return t
    return m


def summarize_file(path: str | Path) -> pd.DataFrame:
    """One row per (cell, design, method, estimand) from one cell's raw Parquet file."""
    raw = pd.read_parquet(path)
    for col in ("config", "fix"):
        if col not in raw:
            raw[col] = None
    raw[["config", "fix"]] = (
        raw[["config", "fix"]].astype(object).where(raw[["config", "fix"]].notna(), "")
    )
    raw["below_target"] = raw["upper"] < TARGET_UPPER
    agg = {
        "R": ("rep", "size"),
        "hits": ("covers_upper", "sum"),
        "mean_upper": ("upper", "mean"),
        "var_upper": ("upper", "var"),
        "median_upper": ("upper", "median"),
        "p_below_target": ("below_target", "mean"),
        "warn_rate": ("n_warnings", lambda s: float((s > 0).mean())),
    }
    if "covers_two" in raw:
        raw["width2"] = raw["upper2"] - raw["lower2"]
        agg["coverage_two"] = ("covers_two", "mean")
        agg["mean_width_two"] = ("width2", "mean")
    out = raw.groupby(KEY, dropna=False).agg(**agg).reset_index()
    out["coverage"] = out["hits"] / out["R"]
    out["mcse_coverage"] = np.sqrt(out["coverage"] * (1 - out["coverage"]) / out["R"])
    out["mcse_upper"] = np.sqrt(out["var_upper"].fillna(0) / out["R"])
    out["passes"] = out["hits"] >= out["R"].map(cell_pass_count)
    return cast(pd.DataFrame, out)


def relevant(summary: pd.DataFrame) -> pd.DataFrame:
    """Rows on which coverage is judged: conditional cells only on the estimand they fix
    (fix=seeds -> E2 seeds, fix=population -> E1 finite)."""
    s = summary
    cond = s["family"] == "conditional"
    keep = (
        ~cond
        | ((s["fix"] == "seeds") & (s["estimand"] == "seeds"))
        | ((s["fix"] == "population") & (s["estimand"] == "finite"))
    )
    return cast(pd.DataFrame, s[keep])


def _verdict(valid: bool, guarantee: str, method: str) -> str:
    if valid:
        return "valid"
    if method.startswith("naive"):
        return "outside its assumptions (treats the judge as perfect)"
    if guarantee == "exact":
        return "INVALID: bug to investigate"
    if guarantee == "conjectured":
        return "conjecture rejected"
    return "outside the regime it is designed for (asymptotic/approximate)"


def validity(
    summary: pd.DataFrame, confirmed: set[tuple[str, str, str, str]] | None = None
) -> pd.DataFrame:
    """Per (family, design, method, estimand): failures vs the chance thresholds.

    With ``confirmed`` (keys (cell, design, method, estimand) whose failure the confirmatory
    phase confirmed), only confirmed failures count toward the verdict.
    """
    rows = []
    for key, g in relevant(summary).groupby(["family", "design", "method", "estimand"]):
        R = int(g["R"].min())
        q = false_fail_rate(R)
        failed = ~g["passes"]
        if confirmed is not None:
            mask = np.array([(str(c), key[1], key[2], key[3]) in confirmed for c in g["cell"]])
            failed = failed & pd.Series(mask, index=g.index)
        primary = g["p"] <= PRIMARY_MAX_P
        m, m_p = len(g), int(primary.sum())
        fails, fails_p = int(failed.sum()), int((failed & primary).sum())
        t = family_threshold(m, q)
        t_p = family_threshold(m_p, q) if m_p else 0
        worst = g.iloc[int(np.argmin(g["coverage"].to_numpy()))]
        valid = fails <= t and fails_p <= t_p
        fc = g[failed]
        rows.append(
            {
                "family": key[0],
                "design": key[1],
                "method": key[2],
                "estimand": key[3],
                "guarantee": g["guarantee"].iloc[0],
                "R": R,
                "q": q,
                "cells": m,
                "fails": fails,
                "t": t,
                "primary_cells": m_p,
                "primary_fails": fails_p,
                "t_primary": t_p,
                "valid_total": fails <= t,
                "valid_primary": fails_p <= t_p,
                "valid": valid,
                "verdict": _verdict(valid, str(g["guarantee"].iloc[0]), str(key[2])),
                "min_coverage": float(worst["coverage"]),
                "min_cell": str(worst["cell"]),
                "min_cell_np": float(worst["n"] * worst["p"]),
                "cells_below_0.90": int((g["coverage"] < 0.90).sum()),
                "failed_cells": ";".join(
                    f"{c} (n*p={n * p:.2g})"
                    for c, n, p in sorted(zip(fc["cell"], fc["n"], fc["p"], strict=True))
                ),
            }
        )
    return cast(pd.DataFrame, pd.DataFrame(rows))


def direct_threshold(M: int, R: int = 1000) -> int:
    """c(M): the largest c with P(Bin(R, 0.95) <= c) <= 0.05 / M (Appendix A, level 1)."""
    alpha = CONFIRM_LEVEL / M
    c = int(stats.binom.ppf(alpha, R, NOMINAL))
    while c >= 0 and stats.binom.cdf(c, R, NOMINAL) > alpha:
        c -= 1
    while stats.binom.cdf(c + 1, R, NOMINAL) <= alpha:
        c += 1
    return c


def failed_cells(summary: pd.DataFrame) -> pd.DataFrame:
    """First-phase failures with their confirmation level (Appendix A).

    ``level`` is "direct" when hits <= c(M, R) (confirmed without re-run, M = number of
    judged pairs in ``summary``) and "rerun" otherwise.
    """
    r = relevant(summary)
    M = len(r)
    cols = ["family", "cell", "design", "method", "estimand", "guarantee", "n", "p", "hits", "R"]
    f = r.loc[~r["passes"], cols].reset_index(drop=True)
    c = {int(R): direct_threshold(M, int(R)) for R in f["R"].unique()}
    f["c_M"] = f["R"].map(lambda R: c[int(R)])
    f["level"] = np.where(f["hits"] <= f["c_M"], "direct", "rerun")
    f["M"] = M
    return cast(pd.DataFrame, f)


def confirm_failures(first: pd.DataFrame, rerun: pd.DataFrame | None) -> pd.DataFrame:
    """Two-level confirmation (Appendix A).

    Level 1: failures with hits <= c(M) are confirmed directly (p-value from the first
    phase). Level 2: the others are judged on fresh replicates of their cell, exact
    one-sided binomial test of H0: coverage >= 0.95, confirmed if p <= 0.05 / k, with k the
    number of level-2 pairs of that (family, design, method, estimand). Without ``rerun``
    level-2 pairs stay unconfirmed (pending).
    """
    fails = failed_cells(first)
    group = ["family", "design", "method", "estimand"]
    lvl2 = fails["level"] == "rerun"
    fails["k"] = lvl2.groupby([fails[g] for g in group]).transform("sum").astype(int)
    fails["p_value_first"] = [
        float(stats.binom.cdf(h, r, NOMINAL))
        for h, r in zip(fails["hits"], fails["R"], strict=True)
    ]
    key = ["cell", "design", "method", "estimand"]
    if rerun is not None:
        re = rerun[[*key, "hits", "R"]].rename(columns={"hits": "hits_rerun", "R": "R_rerun"})
        out = fails.merge(re, on=key, how="left")
    else:
        out = fails.assign(hits_rerun=np.nan, R_rerun=np.nan)
    out["p_value_rerun"] = [
        float(stats.binom.cdf(h, r, NOMINAL)) if pd.notna(h) and pd.notna(r) else float("nan")
        for h, r in zip(out["hits_rerun"], out["R_rerun"], strict=True)
    ]
    out["coverage_rerun"] = out["hits_rerun"] / out["R_rerun"]
    direct = out["level"] == "direct"
    by_rerun = (out["level"] == "rerun") & (out["p_value_rerun"] <= CONFIRM_LEVEL / out["k"])
    out["confirmed"] = direct | by_rerun
    out["status"] = np.where(
        direct,
        "confirmed (level 1)",
        np.where(
            by_rerun,
            "confirmed (level 2)",
            np.where(out["p_value_rerun"].isna(), "pending re-run", "not confirmed"),
        ),
    )
    return cast(pd.DataFrame, out)


def e2_cost(summary: pd.DataFrame) -> pd.DataFrame:
    """H3 companion: E[U] of the E2 bound (uniform-cp) minus the E1 bound
    (uniform-hypergeom) on the same cells, in percentage points, by family, p and n."""
    s = summary[(summary["design"] == "uniform")]
    a = s[s["method"] == "uniform-cp"].set_index("cell")["mean_upper"]
    b = s[s["method"] == "uniform-hypergeom"].set_index("cell")["mean_upper"]
    cells = s.drop_duplicates("cell").set_index("cell")[["family", "p", "n"]]
    d = cells.join((a - b).rename("diff")).dropna()
    d["diff_points"] = 100 * d["diff"]
    return cast(
        pd.DataFrame,
        d.groupby(["family", "p", "n"])["diff_points"].agg(["mean", "max"]).reset_index(),
    )


def crossing_points(summary: pd.DataFrame, family: str = "base") -> pd.DataFrame:
    # family "informative-bands" gives the crossing under the monotone-bands hypothesis
    """Per (p, sens, spec, rho): first grid n where the best stratified (design, exact
    combination) has a lower E[U] than uniform-hypergeom, and the linearly interpolated n."""
    s = summary[(summary["family"] == family) & (summary["estimand"] == "finite")]
    rows = []
    for key, g in s.groupby(["p", "sens", "spec", "rho"]):
        uni = g[g["method"] == "uniform-hypergeom"].set_index("n")["mean_upper"]
        strat = g[g["design"].isin(STRATIFIED_DESIGNS) & g["method"].isin(EXACT_STRATIFIED)]
        best_idx = strat.groupby("n")["mean_upper"].idxmin()
        best = strat.loc[best_idx].set_index("n")
        ns = sorted(set(uni.index) & set(best.index))
        diff = np.array([uni[n] - best.loc[n, "mean_upper"] for n in ns])  # > 0: stratified wins
        first = next((n for n, d in zip(ns, diff, strict=True) if d > 0), None)
        interp = None
        for i in range(1, len(ns)):
            if diff[i - 1] <= 0 < diff[i]:
                n0, n1 = ns[i - 1], ns[i]
                interp = n0 + (n1 - n0) * (-diff[i - 1]) / (diff[i] - diff[i - 1])
                break
        if first == ns[0] and diff[0] > 0:
            interp = None  # stratified already better at the smallest n
        rows.append(
            {
                "p": key[0],
                "sens": key[1],
                "spec": key[2],
                "rho": key[3],
                "first_n_stratified_better": first,
                "crossing_n_interpolated": interp,
                "best_at_first": None
                if first is None
                else f"{best.loc[first, 'design']}/{best.loc[first, 'method']}",
            }
        )
    return cast(pd.DataFrame, pd.DataFrame(rows))
