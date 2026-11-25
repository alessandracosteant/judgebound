"""Pre-registered analysis of the simulation (docs/prereg.md).

    uv run python scripts/analyze.py [--results data/sim] [--out docs/results/phase2]

Reads one Parquet file per cell (never the whole study at once), writes:
  summary.csv            one row per (cell, design, method, estimand)
  validity.csv           failures vs chance thresholds, per family/design/method/estimand
  h3.csv, e2_cost.csv    the Hoeffding conjecture (first analysis of the report)
  crossing.csv           uniform vs stratified crossing points
  report.md              the tables above, H3 first
  fig_main.png           E[U] and P(U < 3%) vs n, registered panel
  fig_coverage_vs_p.png  coverage by p, one panel per method (base family)
  fig_upper_small_multiples.png  uniform vs best stratified, every (p, sens/spec, rho)
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import pyarrow.parquet as pq

from judgebound.analysis import (
    CONFIRM_R,
    EXACT_STRATIFIED,
    cell_pass_count,
    confirm_failures,
    crossing_points,
    e2_cost,
    failed_cells,
    relevant,
    summarize_file,
    validity,
)

# Reference categorical palette, fixed order (dataviz skill, references/palette.md);
# designs also differ by marker so identity is never color alone.
sys.path.insert(0, str(Path(__file__).resolve().parent))
import plot_theme

plot_theme.apply()
SURFACE, INK, MUTED, GRID = plot_theme.SURFACE, plot_theme.INK, plot_theme.MUTED, plot_theme.GRID
DESIGN_STYLE = plot_theme.DESIGN_STYLE
LINESTYLE = plot_theme.LINESTYLE
COMBO_TITLE = {
    "ht-bonferroni-exact": "Bonferroni (exact)",
    "ht-fisher": "Fisher",
    "ht-uits": "Supermartingale product",
    "ht-betting-sidak": "Betting + Šidák",
}
MAIN_PANEL = {"family": "base", "p": 0.01, "sens": 0.90, "spec": 0.98, "rho": 0.1}


def _style(ax: plt.Axes) -> None:
    ax.set_facecolor(SURFACE)
    ax.grid(True, color=GRID, linewidth=0.6)
    ax.tick_params(colors=MUTED, labelsize=8)
    for sp in ax.spines.values():
        sp.set_color(GRID)


def load_summary(results: Path, cache: Path) -> pd.DataFrame:
    files = sorted(results.glob("*.parquet"))
    if not files:
        raise SystemExit(f"no Parquet files in {results}")
    summary = pd.concat([summarize_file(f) for f in files], ignore_index=True)
    summary.to_csv(cache, index=False)
    return summary


def fig_main(summary: pd.DataFrame, path: Path, family: str = "base") -> None:
    m = {**MAIN_PANEL, "family": family}
    s = summary[
        (summary["family"] == m["family"])
        & (summary["p"] == m["p"])
        & (summary["sens"] == m["sens"])
        & (summary["spec"] == m["spec"])
        & (summary["rho"] == m["rho"])
        & (summary["estimand"] == "finite")
    ]
    uni = s[s["method"] == "uniform-hypergeom"].sort_values("n")
    fig, axes = plt.subplots(2, 4, figsize=(14, 6.5), sharex=True, facecolor=SURFACE)
    for j, combo in enumerate(EXACT_STRATIFIED):
        for i, (col, ylab) in enumerate(
            [("mean_upper", "expected upper bound E[U]"), ("p_below_target", "P(U < 3%)")]
        ):
            ax = axes[i, j]
            _style(ax)
            series = [("uniform", uni)] + [
                (d, s[(s["design"] == d) & (s["method"] == combo)].sort_values("n"))
                for d in ("neyman", "min-upper", "uits-greedy")
            ]
            for design, g in series:
                if g.empty:
                    continue
                color, marker, label = DESIGN_STYLE[design]
                yerr = g["mcse_upper"] if col == "mean_upper" else None
                ax.errorbar(
                    g["n"],
                    g[col],
                    yerr=yerr,
                    color=color,
                    marker=marker,
                    markersize=5,
                    linewidth=2.4 if design == "uniform" else 1.6,
                    linestyle=LINESTYLE[design],
                    capsize=0,
                    label=label,
                )
            if col == "mean_upper":
                ax.axhline(m["p"], color=MUTED, linewidth=1, linestyle="--")
                ax.set_title(COMBO_TITLE[combo], fontsize=10, color=INK)
            ax.set_xscale("log")
            ax.minorticks_off()
            ax.set_xticks([25, 50, 100, 200, 400], ["25", "50", "100", "200", "400"])
            if j == 0:
                ax.set_ylabel(ylab, fontsize=9, color=INK)
            if i == 1:
                ax.set_xlabel("labels n", fontsize=9, color=INK)
                ax.set_ylim(-0.02, 1.02)
    handles, labels = axes[0, 2].get_legend_handles_labels()
    fig.legend(
        handles,
        labels,
        loc="upper center",
        ncol=4,
        frameon=False,
        fontsize=9,
        bbox_to_anchor=(0.5, 1.0),
    )
    fig.suptitle(
        f"E1, p = {m['p']}, sens/spec = {m['sens']}/{m['spec']}, ρ = {m['rho']} "  # noqa: RUF001
        "(dashed: true p; bars: ±1 MCSE)",
        y=0.95,
        fontsize=9,
        color=MUTED,
    )
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    fig.savefig(path, dpi=150, facecolor=SURFACE)
    plt.close(fig)


def fig_coverage_vs_p(summary: pd.DataFrame, threshold: float, path: Path) -> None:
    s = relevant(summary[summary["family"] == "base"])
    groups = list(s.groupby(["design", "method", "estimand"]))
    ncol = 4
    nrow = (len(groups) + ncol - 1) // ncol
    fig, axes = plt.subplots(
        nrow, ncol, figsize=(14, 2.6 * nrow), sharey=True, facecolor=SURFACE, squeeze=False
    )
    for ax, ((design, method, est), g) in zip(axes.ravel(), groups, strict=False):
        _style(ax)
        ax.scatter(
            g["p"], g["coverage"], s=10, color=DESIGN_STYLE[design][0], alpha=0.5, linewidths=0
        )
        worst = g.groupby("p")["coverage"].min()
        ax.plot(worst.index, worst.values, color=DESIGN_STYLE[design][0], linewidth=2)
        ax.axhline(0.95, color=MUTED, linewidth=1, linestyle="--")
        ax.axhline(threshold, color=MUTED, linewidth=1, linestyle=":")
        ax.set_xscale("log")
        ax.minorticks_off()
        ax.set_xticks([0.005, 0.01, 0.05, 0.2], ["0.005", "0.01", "0.05", "0.2"])
        ax.set_title(f"{method} [{design}, {est}]", fontsize=8, color=INK)
    for ax in axes.ravel()[len(groups) :]:
        ax.set_visible(False)
    fig.suptitle(
        "one-sided coverage by p (dots: cells; line: worst cell; dashed 0.95, "
        "dotted pass threshold)",
        fontsize=9,
        color=MUTED,
    )
    fig.tight_layout(rect=(0, 0, 1, 0.97))
    fig.savefig(path, dpi=130, facecolor=SURFACE)
    plt.close(fig)


def fig_small_multiples(summary: pd.DataFrame, path: Path) -> None:
    s = summary[(summary["family"] == "base") & (summary["estimand"] == "finite")]
    keys = list(s.groupby(["p", "sens", "spec", "rho"]).groups)
    ncol = 9
    nrow = (len(keys) + ncol - 1) // ncol
    fig, axes = plt.subplots(nrow, ncol, figsize=(18, 2.2 * nrow), facecolor=SURFACE, squeeze=False)
    for ax, key in zip(axes.ravel(), keys, strict=False):
        g = s[
            (s["p"] == key[0])
            & (s["sens"] == key[1])
            & (s["spec"] == key[2])
            & (s["rho"] == key[3])
        ]
        _style(ax)
        uni = g[g["method"] == "uniform-hypergeom"].sort_values("n")
        strat = g[g["method"].isin(EXACT_STRATIFIED) & (g["design"] != "uniform")]
        best = strat.groupby("n")["mean_upper"].min()
        ax.plot(
            uni["n"],
            uni["mean_upper"],
            color=DESIGN_STYLE["uniform"][0],
            marker="o",
            markersize=3,
            linewidth=2,
            label="uniform",
        )
        ax.plot(
            best.index,
            best.values,
            color=DESIGN_STYLE["min-upper"][0],
            marker="^",
            markersize=3,
            linewidth=2,
            label="best stratified",
        )
        ax.axhline(key[0], color=MUTED, linewidth=1, linestyle="--")
        ax.set_xscale("log")
        ax.minorticks_off()
        ax.set_xticks([25, 100, 400], ["25", "100", "400"])
        ax.set_title(f"p={key[0]} se/sp={key[1]}/{key[2]} rho={key[3]}", fontsize=6, color=INK)
    for ax in axes.ravel()[len(keys) :]:
        ax.set_visible(False)
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=2, frameon=False, fontsize=9)
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    fig.savefig(path, dpi=110, facecolor=SURFACE)
    plt.close(fig)


# seconds per replicate by n (timing pilot, slowest p): used to cost the confirmatory re-run
SECONDS_PER_REP = {25: 0.11, 50: 0.18, 100: 0.30, 200: 0.32, 400: 0.50}


def report(summary: pd.DataFrame, out: Path, confirm: pd.DataFrame | None = None) -> None:
    val = validity(summary)
    val.to_csv(out / "validity_first_phase.csv", index=False)
    rel = relevant(summary)
    h3 = rel[(rel["method"] == "uniform-cp") & (rel["estimand"] == "seeds")]
    h3.to_csv(out / "h3.csv", index=False)
    cost = e2_cost(summary)
    cost.to_csv(out / "e2_cost.csv", index=False)
    cross = pd.concat(
        [
            crossing_points(summary, f).assign(bands=h)
            for f, h in (("base", "neutral (calibrated)"), ("informative-bands", "monotone"))
            if (summary["family"] == f).any()
        ],
        ignore_index=True,
    )
    cross.to_csv(out / "crossing.csv", index=False)

    fails = failed_cells(summary)
    fails.to_csv(out / "failed_cells.csv", index=False)
    lvl2 = fails[fails["level"] == "rerun"]
    rerun = sorted(lvl2["cell"].unique())
    (out / "rerun_cells.txt").write_text("\n".join(rerun) + ("\n" if rerun else ""))
    n_of = lvl2.drop_duplicates("cell").set_index("cell")["n"]
    rerun_cpu_h = sum(CONFIRM_R * SECONDS_PER_REP.get(int(n), 0.5) for n in n_of) / 3600

    conf = confirm_failures(summary, confirm)
    conf.to_csv(out / "confirmation.csv", index=False)
    confirmed = {
        (str(r.cell), str(r.design), str(r.method), str(r.estimand))
        for r in conf.itertuples()
        if bool(r.confirmed)
    }
    final = validity(summary, confirmed)
    final.to_csv(out / "validity_final.csv", index=False)
    M = int(fails["M"].iloc[0]) if len(fails) else len(relevant(summary))
    c_M = int(fails["c_M"].iloc[0]) if len(fails) else None

    cols = [
        "family",
        "design",
        "method",
        "estimand",
        "guarantee",
        "cells",
        "fails",
        "t",
        "primary_cells",
        "primary_fails",
        "t_primary",
        "verdict",
        "min_coverage",
        "min_cell",
        "min_cell_np",
    ]
    lines = ["# Phase 2 results (generated by scripts/analyze.py)", ""]
    lines += ["## 1. H3: Clopper-Pearson without FPC on E2 (uniform-cp)", ""]
    h3v = final[(final["method"] == "uniform-cp") & (final["estimand"] == "seeds")]
    lines += [h3v[cols].to_markdown(index=False), ""]
    worst = h3.nsmallest(10, "coverage")[["cell", "coverage", "mcse_coverage", "passes"]]
    lines += ["Worst cells (first phase):", "", worst.to_markdown(index=False), ""]
    lines += [
        "Cost of E2 over E1: E[U](uniform-cp) - E[U](uniform-hypergeom), points:",
        "",
        cost.to_markdown(index=False),
        "",
    ]
    title = (
        "final verdict (level-1 and level-2 confirmed failures)"
        if confirm is not None
        else "verdict after level 1 only (level-2 re-run pending)"
    )
    lines += [f"## 2. Validity on declared estimands: {title}", ""]
    lines += [final[cols].to_markdown(index=False), ""]
    lines += [
        f"Appendix A: M = {M} judged pairs, c(M) = {c_M}; "
        f"{int((fails['level'] == 'direct').sum())} failures confirmed at level 1, "
        f"{len(lvl2)} level-2 pairs in {len(rerun)} cells.",
        "",
    ]
    status = conf.groupby(["family", "design", "method", "estimand", "status"]).size()
    lines += [
        "Confirmation status by method:",
        "",
        status.rename("pairs").reset_index().to_markdown(index=False),
        "",
    ]
    lines += ["## 3. First phase (all failures, before confirmation)", ""]
    lines += [val[cols].to_markdown(index=False), ""]
    lines += ["## Failed cells, first phase (with n*p, expected labeled positives)", ""]
    lines += [
        val[val["fails"] > 0][
            ["family", "design", "method", "estimand", "failed_cells"]
        ].to_markdown(index=False),
        "",
    ]
    lines += [
        f"Confirmatory re-run: {len(rerun)} cells x {CONFIRM_R} replicates, "
        f"estimated {rerun_cpu_h:.1f} CPU-hours.",
        "",
    ]
    lines += [
        "## Crossing points (E1) under both band hypotheses",
        "",
        cross.to_markdown(index=False),
        "",
    ]
    (out / "report.md").write_text("\n".join(lines))
    (out / "rerun_estimate.json").write_text(
        json.dumps(
            {
                "M": M,
                "c_M": c_M,
                "level1_confirmed": int((fails["level"] == "direct").sum()),
                "level2_pairs": len(lvl2),
                "cells": len(rerun),
                "reps": CONFIRM_R,
                "cpu_hours": rerun_cpu_h,
            }
        )
    )


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", type=Path, default=Path("data/sim"))
    ap.add_argument(
        "--confirm",
        type=Path,
        default=None,
        help="directory of confirmatory re-run cells (fresh seeds, R=4000)",
    )
    ap.add_argument("--out", type=Path, default=Path("docs/results/phase2"))
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    summary = load_summary(a.results, a.out / "summary.csv")
    manifest = a.results / "manifest.json"
    if manifest.exists():
        (a.out / "provenance.json").write_text(manifest.read_text())
    confirm = None
    if a.confirm is not None:
        confirm = pd.concat(
            [summarize_file(f) for f in sorted(a.confirm.glob("*.parquet"))], ignore_index=True
        )
        confirm.to_csv(a.out / "summary_confirmation.csv", index=False)
        commits: dict[str, int] = {}
        meta_confirm: dict[str, str] = {}
        for f in sorted(a.confirm.glob("*.parquet")):
            md = pq.read_schema(f).metadata or {}
            meta_confirm = json.loads(md.get(b"judgebound", b"{}"))
            key = str(meta_confirm.get("git_commit", "unknown"))[:7]
            commits[key] = commits.get(key, 0) + 1
        (a.out / "provenance_confirm.json").write_text(
            json.dumps(
                {
                    "cells_by_commit": commits,
                    "root_seed": meta_confirm.get("root_seed"),
                    "reps": meta_confirm.get("reps"),
                },
                indent=2,
            )
            + "\n"
        )
    R = int(summary["R"].min())
    report(summary, a.out, confirm)
    fig_main(summary, a.out / "fig_main.png")
    if (summary["family"] == "informative-bands").any():
        fig_main(summary, a.out / "fig_main_informative_bands.png", family="informative-bands")
    fig_coverage_vs_p(summary, cell_pass_count(R) / R, a.out / "fig_coverage_vs_p.png")
    fig_small_multiples(summary, a.out / "fig_upper_small_multiples.png")
    print(json.dumps({"cells": int(summary["cell"].nunique()), "R": R, "out": str(a.out)}))


if __name__ == "__main__":
    main()
