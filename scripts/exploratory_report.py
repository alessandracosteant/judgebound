"""EXPLORATORY, NOT PRE-REGISTERED: tables for the four post-hoc checks (no verdict changes).

Inputs: data/exploratory (scripts/exploratory.py), data/sim (first phase),
docs/results/phase2/summary.csv. Output: docs/results/phase2/exploratory/.

1. Vacuity: a failure is possible in a replicate only if the bound with zero labeled
   positives (U0) is below the truth. Per cell, the share of such replicates; for H3
   (uniform-cp, E2) the non-vacuous cells and their coverage.
2. PPI++ / cluster-PPI++ coverage conditional on K_lab = 0 vs >= 1 (labeled positives
   among judged transcripts, which is what PPI uses).
3. H' (strata sampled but not censused) by design and n: Fisher = Bonferroni when H' = 1.
4. Regret of each fixed (design, combination) over the base grid, E1.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

EXP = Path("data/exploratory")
RAW = Path("data/sim")
OUT = Path("docs/results/phase2/exploratory")
EXACT = ["uniform-hypergeom", "uniform-betting"] + [
    f"{d}/{m}"
    for d in ("neyman", "min-upper", "uits-greedy")
    for m in ("ht-bonferroni-exact", "ht-fisher", "ht-uits", "ht-betting-sidak")
]


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    ex = pd.concat([pd.read_parquet(f) for f in sorted(EXP.glob("*.parquet"))], ignore_index=True)
    ex["config"] = ex["cell"].str.extract(r"_(homogeneous|few-high|one-seed|beta-draw)_")
    ex["fix"] = ex["cell"].str.extract(r"fix-(\w+)$")
    lines = [
        "# EXPLORATORY, NOT PRE-REGISTERED checks",
        "",
        "These analyses were requested after the first-phase results; they do not change "
        "any pre-registered verdict.",
        "",
    ]

    # ---- 1a. H3 vacuity (uniform-cp on E2), all replicates
    raw_rows = []
    for f in sorted(RAW.glob("*.parquet")):
        r = pd.read_parquet(f, columns=["cell", "rep", "method", "estimand", "covers_upper"])
        raw_rows.append(r[r["method"].isin(["uniform-cp", "ppi++", "cluster-ppi++"])])
    raw = pd.concat(raw_rows, ignore_index=True)
    cp = raw[raw["method"] == "uniform-cp"].merge(ex, on=["cell", "rep"])
    cp = cp[(cp["family"] != "conditional") | (cp["fix"] == "seeds")]
    cp["possible"] = cp["u0_uniform-cp"] < cp["truth_seeds"]
    cell = (
        cp.groupby(["family", "cell", "p", "n"])
        .agg(
            share_possible=("possible", "mean"),
            coverage=("covers_upper", "mean"),
            reps_possible=("possible", "sum"),
            hits_when_possible=(
                "covers_upper",
                lambda s: int(s[cp.loc[s.index, "possible"]].sum()),
            ),
        )
        .reset_index()
    )
    cell["coverage_given_possible"] = cell["hits_when_possible"] / cell["reps_possible"].where(
        cell["reps_possible"] > 0
    )
    cell.to_csv(OUT / "h3_vacuity_by_cell.csv", index=False)
    fam = (
        cell.groupby("family")
        .agg(
            cells=("cell", "size"),
            nonvacuous_cells=("share_possible", lambda s: int((s > 0).sum())),
            min_coverage_nonvacuous=(
                "coverage",
                lambda s: s[cell.loc[s.index, "share_possible"] > 0].min(),
            ),
        )
        .reset_index()
    )
    fam.to_csv(OUT / "h3_vacuity_by_family.csv", index=False)
    nv = cell[cell["share_possible"] > 0]
    lines += [
        "## 1a. H3 vacuity (uniform-cp, E2)",
        "",
        "A replicate can fail only if U0 = 1 - 0.05^(1/n) < p̄ (seed mean). Within the "
        "vacuous region H3 holds by construction.",
        "",
        fam.to_markdown(index=False),
        "",
        "Non-vacuous cells (share of replicates where a failure was possible):",
        "",
        nv.sort_values(["family", "p", "n"]).to_markdown(index=False, floatfmt=".3f"),
        "",
    ]

    # ---- 1b. exact methods: share of replicates where a failure was possible
    shares = []
    for m in EXACT:
        col = f"u0_{m}"
        sub = ex[ex[col].notna()]
        sub = sub[(sub["family"] != "conditional") | (sub["fix"] == "population")]
        poss = sub[col] < sub["truth_finite"]
        shares.append(
            pd.DataFrame({"method": m, "family": sub["family"], "p": sub["p"], "possible": poss})
        )
    sh = pd.concat(shares).groupby(["method", "family", "p"])["possible"].mean().unstack("p")
    sh.columns = [f"p={c:.4g}" for c in sh.columns]
    sh.to_csv(OUT / "exact_methods_share_possible.csv")
    lines += [
        "## 1b. Exact methods: share of replicates in which a failure was possible (U0 < E1 truth)",
        "",
        "Shares averaged over the n of each p. uniform-* on all 1000 replicates per cell; "
        "stratified on the first 50 (replayed designs; uits-greedy U0 on the items "
        "actually drawn).",
        "",
        sh.reset_index().to_markdown(index=False, floatfmt=".3f"),
        "",
    ]

    # ---- 2. PPI conditional on K_lab
    ppi = raw[raw["method"].isin(["ppi++", "cluster-ppi++"])].merge(ex, on=["cell", "rep"])
    ppi = ppi[(ppi["family"] != "conditional") | (ppi["fix"] == "seeds")]
    ppi["K_lab"] = ppi["k_lab_judged"].clip(upper=1).map({0: "K_lab = 0", 1: "K_lab >= 1"})
    cond = (
        ppi.groupby(["method", "family", "K_lab"])
        .agg(replicates=("covers_upper", "size"), coverage=("covers_upper", "mean"))
        .reset_index()
    )
    cond.to_csv(OUT / "ppi_coverage_by_klab.csv", index=False)
    prim = (
        ppi[ppi["p"] <= 0.0105]
        .groupby(["method", "K_lab"])
        .agg(replicates=("covers_upper", "size"), coverage=("covers_upper", "mean"))
        .reset_index()
    )
    prim.to_csv(OUT / "ppi_coverage_by_klab_primary.csv", index=False)
    lines += [
        "## 2. PPI++ coverage conditional on labeled positives (judged transcripts)",
        "",
        "Primary regime (p <= 1%), all families:",
        "",
        prim.to_markdown(index=False, floatfmt=".4f"),
        "",
        "By family:",
        "",
        cond.to_markdown(index=False, floatfmt=".4f"),
        "",
    ]

    # ---- 3. H' by design and n
    hp = ex.melt(
        id_vars=["family", "n"],
        value_vars=[c for c in ex if c.startswith("Hprime_")],
        var_name="design",
        value_name="Hprime",
    ).dropna()
    hp["design"] = hp["design"].str.removeprefix("Hprime_")
    hp_tab = (
        hp[hp["family"] == "base"]
        .groupby(["design", "n"])["Hprime"]
        .agg(share_H1=lambda s: float((s == 1).mean()), mean="mean")
        .reset_index()
    )
    hp_tab.to_csv(OUT / "hprime_by_design_n.csv", index=False)
    lines += [
        "## 3. H' (sampled-not-censused strata), base family, first 50 replicates",
        "",
        "With H' = 1 Fisher and Bonferroni both reduce to the exact single-stratum "
        "bound. The code has no fallback (exact min-plus convolution): 0 fallbacks.",
        "",
        hp_tab.to_markdown(index=False, floatfmt=".3f"),
        "",
    ]

    # ---- 4. regret
    s = pd.read_csv("docs/results/phase2/summary.csv")
    b = s[
        (s["family"] == "base")
        & (s["estimand"] == "finite")
        & s["method"].isin(
            ["uniform-hypergeom", "ht-bonferroni-exact", "ht-fisher", "ht-uits", "ht-betting-sidak"]
        )
    ].copy()
    b["option"] = b["design"] + "/" + b["method"]
    piv = b.pivot_table(
        index=["p", "sens", "spec", "rho", "n"], columns="option", values="mean_upper"
    )
    reg = piv.sub(piv.min(axis=1), axis=0) * 100
    by_n = reg.groupby(level="n").max().T
    by_n["overall"] = reg.max()
    by_n = by_n.sort_values("overall")
    by_n.to_csv(OUT / "regret_points.csv")
    by_p = reg.groupby(level="p").max().T
    by_p.to_csv(OUT / "regret_points_by_p.csv")
    lines += [
        "## 4. Regret (points of E[U]) of each fixed option vs the best of all 13, "
        "max over (p, sens/spec, rho), base family, E1",
        "",
        by_n.reset_index().to_markdown(index=False, floatfmt=".2f"),
        "",
    ]
    (OUT / "exploratory.md").write_text("\n".join(lines))
    print("\n".join(lines))


if __name__ == "__main__":
    main()
