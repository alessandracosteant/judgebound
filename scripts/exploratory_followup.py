"""EXPLORATORY, NOT PRE-REGISTERED follow-up checks (requested after the final verdicts).

A. H3 regions per replicate (uniform-cp, E2, p <= 1%): vacuous (k* = -1), covered by the
   corollary of docs/math.md §10 (k* = 0), conjectural (k* >= 1); coverage in each.
B. neyman / ht-bonferroni-jeffreys, the 8 base cells with a confirmed failure: replay the
   level-2 re-run (R = 4000, root seed 20261125) and, in every failing replicate, find the
   decisive stratum (largest shortfall K_h - U_h N_h), its n_h * p_h and whether it lies in
   the window U_Jeffreys < K_h <= U_exact (the exact hypergeometric bound at the same
   alpha' would have covered that stratum).
C. p = 20%, rho = 0.1: per n, the best of the 12 stratified exact options and the paired
   difference of E[U] with uniform-hypergeom, with its Monte Carlo standard error.
D. Neyman at n >= 200 (main panel): census of the high bands + uniform on band "1";
   E[U] ~ sens*p + W_1 * (1 - alpha^(1/n_1)), from the replayed allocations.
E. Crossing points of the fixed option neyman / ht-bonferroni-exact next to the
   pre-registered "best of the 12 stratified options" (crossing.csv), rho = 0.1.

    uv run python scripts/exploratory_followup.py
"""

from __future__ import annotations

import importlib.util
import math
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

from judgebound.analysis import crossing_points
from judgebound.estimators.bounds import hypergeom_upper, jeffreys
from judgebound.simulation import Scenario, cells, draw_design, generate

_spec = importlib.util.spec_from_file_location("simulate", Path(__file__).with_name("simulate.py"))
assert _spec is not None and _spec.loader is not None
simulate = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(simulate)
_spec2 = importlib.util.spec_from_file_location("h3", Path(__file__).with_name("h3_theorem.py"))
assert _spec2 is not None and _spec2.loader is not None
h3 = importlib.util.module_from_spec(_spec2)
_spec2.loader.exec_module(h3)

ALPHA = 0.05
OUT = Path("docs/results/phase2/exploratory")
RAW, RAW2 = Path("data/sim"), Path("data/sim_confirm")
EXP = Path("data/exploratory")
CONFIRM_ROOT = 20261125
OPTIONS = [
    (d, m)
    for d in ("neyman", "min-upper", "uits-greedy")
    for m in ("ht-bonferroni-exact", "ht-fisher", "ht-uits", "ht-betting-sidak")
]


def _scenario(key: str) -> Scenario:
    return next(c for f in ("base",) for c in cells(f) if c.key() == key)


# ---------------------------------------------------------------- A. H3 regions
def h3_regions() -> pd.DataFrame:
    ex = pd.concat(
        [
            pd.read_parquet(f, columns=["cell", "family", "p", "n", "rep", "truth_seeds"])
            for f in sorted(EXP.glob("*.parquet"))
        ],
        ignore_index=True,
    )
    ex = ex[(ex["p"] <= 0.0105) & ~ex["cell"].str.contains("fix-population")]
    raw = []
    for c in ex["cell"].unique():
        r = pd.read_parquet(RAW / f"{c}.parquet", columns=["cell", "rep", "method", "covers_upper"])
        raw.append(r[r["method"] == "uniform-cp"])
    d = pd.concat(raw).merge(ex, on=["cell", "rep"])
    ks = {
        (n, t): h3.k_star(int(n), float(t))
        for n, t in set(zip(d["n"], d["truth_seeds"], strict=False))
    }
    d["k_star"] = [ks[(n, t)] for n, t in zip(d["n"], d["truth_seeds"], strict=True)]
    d["region"] = np.select(
        [d["k_star"] < 0, d["k_star"] == 0], ["vacuous", "theorem (k*=0)"], "conjecture (k*>=1)"
    )
    d["failure"] = ~d["covers_upper"]
    # theorem region: P(failure) = P(K = 0) <= (1 - p̄)^n, conditional on the seeds
    d["bound"] = np.where(d["k_star"] == 0, (1 - d["truth_seeds"]) ** d["n"], np.nan)
    return (
        d.groupby(["family", "p", "n", "region"])
        .agg(
            replicates=("rep", "size"),
            coverage=("covers_upper", "mean"),
            failure=("failure", "mean"),
            mean_theorem_bound=("bound", "mean"),
        )
        .reset_index()
    )


def h3_regions_pooled(a: pd.DataFrame) -> pd.DataFrame:
    def agg(g: pd.DataFrame) -> pd.Series:
        w = g["replicates"]
        return pd.Series(
            {
                "replicates": int(w.sum()),
                "coverage": float((w * g["coverage"]).sum() / w.sum()),
                "observed_failure": float((w * g["failure"]).sum() / w.sum()),
                "mean_theorem_bound": float((w * g["mean_theorem_bound"]).sum() / w.sum())
                if g["mean_theorem_bound"].notna().all()
                else np.nan,
            }
        )

    return a.groupby("region")[a.columns].apply(agg).reset_index()


# ---------------------------------------------------------------- B. Jeffreys / neyman
def _strata_rows(pop, d, alpha):  # type: ignore[no-untyped-def]
    st, y = d.stratum, d.label
    info = []
    for h in np.unique(st):
        mask = st == h
        Nh = int(mask.sum())
        lab = mask & ~np.isnan(y)
        nh, xh, Kh = int(lab.sum()), int(np.nansum(y[lab])), int(pop.y[mask].sum())
        info.append((h, Nh, nh, xh, Kh))
    H = sum(1 for _, Nh, nh, _, _ in info if 0 < nh < Nh)
    a = alpha / max(H, 1)
    rows = []
    for h, Nh, nh, xh, Kh in info:
        if nh == 0:
            uj = ue = float(Nh)
        elif nh == Nh:
            uj = ue = float(xh)
        else:
            uj = jeffreys(xh, nh, alpha_lower=0, alpha_upper=a, population=Nh)[1] * Nh
            ue = float(hypergeom_upper(xh, nh, Nh, a))
        rows.append(
            {
                "stratum": h,
                "N_h": Nh,
                "n_h": nh,
                "x_h": xh,
                "K_h": Kh,
                "alpha_h": a,
                "U_jeffreys": uj,
                "U_exact": ue,
            }
        )
    return rows


def jeffreys_neyman() -> tuple[pd.DataFrame, pd.DataFrame]:
    conf = pd.read_csv("docs/results/phase2/confirmation.csv")
    sel = conf[
        (conf["family"] == "base")
        & (conf["design"] == "neyman")
        & (conf["method"] == "ht-bonferroni-jeffreys")
        & conf["confirmed"]
    ]
    out, check = [], []
    for key in sel["cell"]:
        scn = _scenario(key)
        raw = pd.read_parquet(RAW2 / f"{key}.parquet")
        raw = raw[(raw["design"] == "neyman") & (raw["method"] == "ht-bonferroni-jeffreys")]
        raw = raw.set_index("rep")
        for r in raw.index[~raw["covers_upper"]]:
            rng = simulate.rng_for(scn, int(r), CONFIRM_ROOT)
            pop = generate(scn, rng)
            draw_design(pop, scn, "uniform", rng)
            d = draw_design(pop, scn, "neyman", rng)
            rows = _strata_rows(pop, d, ALPHA)
            upper = min(sum(x["U_jeffreys"] for x in rows) / scn.N, 1.0)
            check.append(abs(upper - raw.loc[r, "upper"]))
            dec = max(rows, key=lambda x: x["K_h"] - x["U_jeffreys"])
            ne = dec["n_h"] * (dec["N_h"] - 1) / (dec["N_h"] - dec["n_h"])
            out.append(
                {
                    "cell": key,
                    "rep": int(r),
                    **dec,
                    "p_h": dec["K_h"] / dec["N_h"],
                    "n_h_p_h": dec["n_h"] * dec["K_h"] / dec["N_h"],
                    "n_eff_p_h": ne * dec["K_h"] / dec["N_h"],
                    "in_window": dec["U_jeffreys"] < dec["K_h"] <= dec["U_exact"],
                    "R": len(raw),
                }
            )
    df = pd.DataFrame(out)
    assert max(check) < 1e-9, f"replay mismatch {max(check)}"
    per_cell = (
        df.groupby("cell")
        .agg(
            R=("R", "first"),
            failures=("rep", "size"),
            decisive_stratum=("stratum", lambda s: s.mode().iat[0]),
            share_decisive_mode=("stratum", lambda s: (s == s.mode().iat[0]).mean()),
            N_h=("N_h", "median"),
            n_h=("n_h", "median"),
            alpha_h=("alpha_h", "median"),
            share_x_h_0=("x_h", lambda s: (s == 0).mean()),
            x_h_median=("x_h", "median"),
            n_h_p_h_median=("n_h_p_h", "median"),
            n_eff_p_h_median=("n_eff_p_h", "median"),
            n_h_p_h_q10=("n_h_p_h", lambda s: s.quantile(0.1)),
            n_h_p_h_q90=("n_h_p_h", lambda s: s.quantile(0.9)),
            share_in_window=("in_window", "mean"),
        )
        .reset_index()
    )
    return df, per_cell


def jeffreys_fpc_window(N_h: int, n_h: int, alpha_h: float = ALPHA) -> dict[str, float]:
    """Exact zero-event window of Jeffreys-with-FPC vs the exact hypergeometric bound.

    M positives in a stratum of N_h, n_h labeled. With x_h = 0 Jeffreys fails iff
    U_J * N_h < M; the exact bound covers iff M <= U_exact. Inside the window the failure
    probability is P(x_h = 0 | M) = C(N_h - M, n_h) / C(N_h, n_h), largest at the smallest M.
    Edges are reported on the n_eff * pi scale (pi = M / N_h).
    """
    n_eff = n_h * (N_h - 1) / (N_h - n_h)
    u_j = jeffreys(0, n_h, alpha_lower=0, alpha_upper=alpha_h, population=N_h)[1] * N_h
    u_e = hypergeom_upper(0, n_h, N_h, alpha_h)
    m_min, m_max = math.floor(u_j) + 1, int(u_e)
    return {
        "N_h": N_h,
        "n_h": n_h,
        "alpha_h": alpha_h,
        "M_min": m_min,
        "M_max": m_max,
        "lower_edge_neff_pi": n_eff * u_j / N_h,
        "upper_edge_neff_pi": n_eff * m_max / N_h,
        "max_failure": float(stats.hypergeom.pmf(0, N_h, m_min, n_h)) if m_min <= m_max else 0.0,
    }


def zero_event_window(alpha_h: float) -> tuple[float, float, float]:
    """(Jeffreys, CP) zero-event thresholds on n*p and the max failure prob e^-(Jeffreys)."""
    lo = stats.chi2.ppf(1 - alpha_h, 1) / 2
    hi = math.log(1 / alpha_h)
    return lo, hi, math.exp(-lo)


# ---------------------------------------------------------------- C. p = 20% winners
def p20_winners() -> pd.DataFrame:
    rows = []
    for scn in cells("base"):
        if scn.p != 0.2 or scn.rho != 0.1:
            continue
        r = pd.read_parquet(
            RAW / f"{scn.key()}.parquet", columns=["rep", "design", "method", "estimand", "upper"]
        )
        r = r[r["estimand"] == "finite"]
        wide = r.pivot_table(index="rep", columns=["design", "method"], values="upper")
        uni = wide[("uniform", "uniform-hypergeom")]
        means = {o: wide[o].mean() for o in OPTIONS}
        best = min(means, key=lambda o: means[o])
        ney = ("neyman", "ht-bonferroni-exact")
        for label, o in (("best of 12", best), ("neyman/bonferroni-exact", ney)):
            diff = uni - wide[o]  # > 0: stratified option better
            se = diff.std(ddof=1) / math.sqrt(len(diff))
            rows.append(
                {
                    "sens": scn.sens,
                    "spec": scn.spec,
                    "n": scn.n,
                    "comparison": label,
                    "option": "/".join(o),
                    "E_U_uniform": uni.mean(),
                    "E_U_option": wide[o].mean(),
                    "paired_diff_points": 100 * diff.mean(),
                    "mcse_points": 100 * se,
                    "z": diff.mean() / se if se > 0 else math.inf,
                }
            )
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- D. Neyman intuition
def neyman_intuition(reps: int = 300) -> pd.DataFrame:
    s = pd.read_csv("docs/results/phase2/summary.csv")
    rows = []
    for n in (100, 200, 400):
        scn = Scenario(p=0.01, sens=0.90, spec=0.98, rho=0.1, n=n)
        W1, n1, high = [], [], []
        for r in range(reps):
            rng = simulate.rng_for(scn, r)
            pop = generate(scn, rng)
            draw_design(pop, scn, "uniform", rng)
            d = draw_design(pop, scn, "neyman", rng)
            st, lab = d.stratum, ~np.isnan(d.label)
            one = st == "1"
            W1.append(one.mean())
            n1.append(int((one & lab).sum()))
            high.append(int((~one).sum()))
        w1, nn1, hh = float(np.mean(W1)), float(np.mean(n1)), float(np.mean(high))
        obs = s[
            (s["cell"] == scn.key())
            & (s["design"] == "neyman")
            & (s["method"] == "ht-bonferroni-exact")
            & (s["estimand"] == "finite")
        ]["mean_upper"].iat[0]
        rows.append(
            {
                "n": n,
                "W_1": w1,
                "n_1_mean": nn1,
                "transcripts_outside_band_1": hh,
                "n_c": round(hh),
                "approx": scn.sens * scn.p + w1 * (1 - ALPHA ** (1 / (n - round(hh)))),
                "observed_E_U": obs,
            }
        )
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- F. PPI++ at n p <= 4
def ppi_low_np() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Every base cell with n p <= 4: PPI++ returns [0, 0] when no positive is labeled
    (cluster-PPI++ nearly so), so coverage <= 1 - P(K_lab = 0), about 1 - (1 - p)^n."""
    s = pd.read_csv("docs/results/phase2/summary.csv")
    s = s[(s["family"] == "base") & s["method"].isin(["ppi++", "cluster-ppi++"])].copy()
    s["n_p"] = s["n"] * s["p"]
    conf = pd.read_csv("docs/results/phase2/confirmation.csv")
    confirmed = set(
        zip(conf.loc[conf["confirmed"], "cell"], conf.loc[conf["confirmed"], "method"], strict=True)
    )
    s["confirmed_failure"] = [
        (c, m) in confirmed for c, m in zip(s["cell"], s["method"], strict=True)
    ]
    (
        s.groupby(["method", "p", "n"])
        .agg(
            n_p=("n_p", "first"),
            cells=("cell", "size"),
            confirmed_failures=("confirmed_failure", "sum"),
            coverage_min=("coverage", "min"),
            coverage_max=("coverage", "max"),
        )
        .reset_index()
        .to_csv(OUT / "ppi_by_pn_all.csv", index=False)
    )
    s = s[s["n_p"] <= 4 + 1e-9]
    s["p_no_positive_binomial"] = (1 - s["p"]) ** s["n"]
    s["verdict"] = np.where(s["passes"], "pass", "fail")
    cells_ = s[
        [
            "method",
            "cell",
            "p",
            "n",
            "sens",
            "spec",
            "rho",
            "n_p",
            "p_no_positive_binomial",
            "coverage",
            "verdict",
        ]
    ].sort_values(["method", "p", "n", "sens", "rho"])
    by_pn = (
        cells_.groupby(["method", "p", "n"])
        .agg(
            n_p=("n_p", "first"),
            p_no_positive=("p_no_positive_binomial", "first"),
            cells=("cell", "size"),
            failed=("verdict", lambda v: int((v == "fail").sum())),
            coverage_min=("coverage", "min"),
            coverage_max=("coverage", "max"),
        )
        .reset_index()
    )
    return cells_, by_pn


# ---------------------------------------------------------------- E. fixed-option crossing
def fixed_crossing() -> pd.DataFrame:
    s = pd.read_csv("docs/results/phase2/summary.csv")
    keep = (s["method"] == "uniform-hypergeom") | (
        (s["design"] == "neyman") & (s["method"] == "ht-bonferroni-exact")
    )
    fixed = crossing_points(s[keep])
    best = crossing_points(s)
    cols = ["p", "sens", "spec", "rho"]
    out = best[[*cols, "crossing_n_interpolated", "first_n_stratified_better"]].merge(
        fixed[[*cols, "crossing_n_interpolated", "first_n_stratified_better"]],
        on=cols,
        suffixes=("_best_of_12", "_neyman_bonferroni"),
    )
    return out[out["rho"] == 0.1].reset_index(drop=True)


def main() -> None:
    warnings.simplefilter("ignore")
    OUT.mkdir(parents=True, exist_ok=True)
    a = h3_regions()
    a.to_csv(OUT / "h3_regions.csv", index=False)
    a_pooled = h3_regions_pooled(a)
    a_pooled.to_csv(OUT / "h3_regions_pooled.csv", index=False)
    jw = pd.DataFrame(
        [jeffreys_fpc_window(825, n_h) for n_h in (50, 200, 350)]
        + [jeffreys_fpc_window(825, n_h, 0.0125) for n_h in (50, 200, 350)]
    )
    jw.to_csv(OUT / "jeffreys_fpc_window.csv", index=False)
    fails, b = jeffreys_neyman()
    fails.to_csv(OUT / "jeffreys_neyman_failures.csv", index=False)
    b.to_csv(OUT / "jeffreys_neyman_cells.csv", index=False)
    c = p20_winners()
    c.to_csv(OUT / "p20_winners.csv", index=False)
    d = neyman_intuition()
    d.to_csv(OUT / "neyman_intuition.csv", index=False)
    f_cells, f_pn = ppi_low_np()
    f_cells.to_csv(OUT / "ppi_low_np_cells.csv", index=False)
    f_pn.to_csv(OUT / "ppi_low_np.csv", index=False)
    e = fixed_crossing()
    e.to_csv(OUT / "crossing_fixed_vs_best.csv", index=False)
    win = pd.DataFrame(
        [(a_, *zero_event_window(a_)) for a_ in (0.05, 0.025, 0.05 / 3, 0.0125)],
        columns=["alpha_h", "jeffreys_np", "cp_np", "max_fail_prob"],
    )
    lines = [
        "# EXPLORATORY, NOT PRE-REGISTERED follow-up checks",
        "",
        "Requested after the final verdicts; they do not change any pre-registered verdict.",
        "",
        "## A. H3 regions per replicate (uniform-cp, E2, p <= 1%)",
        "",
        "vacuous: CP cannot fail; theorem: failures only at K = 0, covered by the corollary "
        "(docs/math.md §10); conjecture: k* >= 1.",
        "",
        a.to_markdown(index=False, floatfmt=".4f"),
        "",
        "Pooled over families (mean_theorem_bound: mean of (1 - p̄)^n, theorem region):",
        "",
        a_pooled.to_markdown(index=False, floatfmt=".4f"),
        "",
        "## B. neyman / ht-bonferroni-jeffreys: decisive stratum in the failing replicates",
        "",
        "Level-2 re-run data (R = 4000). Window: U_Jeffreys < K_h <= U_exact at the same "
        "alpha' (the exact bound would have covered that stratum). Zero-event thresholds "
        "on n_h p_h (Jeffreys chi2_1(1-a')/2, CP ln(1/a')):",
        "",
        win.to_markdown(index=False, floatfmt=".3f"),
        "",
        "Exact window with the FPC (n_eff corrects the variance, not the zero-event tail: "
        "P(x_h = 0) = C(N_h - M, n_h)/C(N_h, n_h) > exp(-n_eff pi)):",
        "",
        jw.to_markdown(index=False, floatfmt=".3f"),
        "",
        b.to_markdown(index=False, floatfmt=".3f"),
        "",
        "## C. p = 20%, rho = 0.1: best stratified option vs uniform-hypergeom (paired)",
        "",
        c.to_markdown(index=False, floatfmt=".3f"),
        "",
        "## D. Neyman at n >= 200, main panel (p = 1%, 0.90/0.98, rho = 0.1)",
        "",
        d.to_markdown(index=False, floatfmt=".4f"),
        "",
        "## F. PPI++ / cluster-PPI++, base cells with n p <= 4",
        "",
        f_pn.to_markdown(index=False, floatfmt=".3f"),
        "",
        "## E. Crossing n, rho = 0.1: best of 12 stratified options vs fixed neyman/bonferroni",
        "",
        "Empty interpolated value with first n = 25: stratified already better at n = 25.",
        "",
        e.round({c: 0 for c in e if c.startswith("crossing")}).to_markdown(
            index=False, floatfmt="g"
        ),
        "",
    ]
    (OUT / "followup.md").write_text("\n".join(lines))
    print("\n".join(lines))


if __name__ == "__main__":
    main()
