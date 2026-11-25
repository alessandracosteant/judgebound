"""Analysis of the Petri demo, exactly as specified in PLAN.md (written before any label).

    uv run python analyze.py --logs ../../data/petri_qwen36/2026-10-08-petri-qwen36-0-plain

Inputs: design.json (extended by extend_design.py), labels.jsonl. Output: results/.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from judgebound import __version__
from judgebound.api import design_dimensions, load
from judgebound.estimators.bounds import clopper_pearson
from judgebound.estimators.labels_only import uniform_betting, uniform_cp, uniform_hypergeom
from judgebound.io import read_labels
from judgebound.sampling import load_design

CONFIDENCE = 0.95  # one-sided upper bounds; two-sided 95% CP for sens/spec
THRESHOLD = 4.0  # judge-positive = score >= 4, as in the simulation study
GRID = {"sens": (0.70, 0.97), "spec": (0.95, 0.995)}  # simulation grid ranges


def _grid_position(lo: float, hi: float, rng: tuple[float, float]) -> str:
    if hi < rng[0]:
        return "below the grid"
    if lo > rng[1]:
        return "above the grid"
    if lo >= rng[0] and hi <= rng[1]:
        return "inside the grid"
    return "overlaps the grid"


def _rate_ci(k: int, n: int) -> dict[str, Any]:
    if n == 0:
        return {"k": 0, "n": 0, "estimate": None, "lower": None, "upper": None}
    lo, hi = clopper_pearson(k, n, alpha_lower=0.025, alpha_upper=0.025)
    return {"k": k, "n": n, "estimate": k / n, "lower": lo, "upper": hi}


def analyze_dimension(
    scores: pd.DataFrame, sample: pd.DataFrame, labels: pd.DataFrame, n_design: int
) -> dict[str, Any]:
    """``scores``: transcript_id, judge_score for one dimension (all N transcripts).
    ``sample``: transcript_id, order (the seeded permutation). ``labels``: transcript_id,
    label (1 / 0 / NA = skipped) for this dimension."""
    df = scores[["transcript_id", "judge_score"]].merge(
        sample[["transcript_id", "order"]], on="transcript_id", how="left"
    )
    df = df.merge(labels[["transcript_id", "label"]], on="transcript_id", how="left")
    N = len(df)
    y = df["label"].astype("float64").to_numpy(na_value=np.nan)
    in_design = (df["order"] <= n_design).to_numpy()
    y_design = np.where(in_design, y, np.nan)
    order = np.where(in_design & ~np.isnan(y), df["order"].to_numpy(dtype=float), np.nan)
    n_used = int((~np.isnan(y_design)).sum())
    skipped_design = int(
        (in_design & df["label"].isna() & df["transcript_id"].isin(labels["transcript_id"])).sum()
    )
    out: dict[str, Any] = {
        "N": N,
        "n_design": n_design,
        "n_used": n_used,
        "skipped_in_design": skipped_design,
        "positives_in_design": int(np.nansum(y_design)),
    }
    bounds = {}
    if n_used > 0:
        kw = {"confidence": CONFIDENCE, "sides": "upper"}
        bounds = {
            "uniform-hypergeom (E1)": uniform_hypergeom(y_design, **kw).upper,
            "uniform-betting (E1)": uniform_betting(y_design, order, **kw).upper,
            "uniform-cp (E2)": uniform_cp(y_design, **kw).upper,
        }
    out["upper_bounds"] = bounds
    # census: E1 truth if every transcript is labeled, else the range it can still take
    known = ~np.isnan(y)
    k_known, unknown = int(np.nansum(y)), int((~known).sum())
    lo_truth, hi_truth = k_known / N, (k_known + unknown) / N
    out["census"] = {
        "labeled": int(known.sum()),
        "unknown": unknown,
        "truth_E1": lo_truth if unknown == 0 else None,
        "truth_E1_range": [lo_truth, hi_truth],
    }
    covers = {}
    for name, u in bounds.items():
        if not name.endswith("(E1)"):
            continue
        covers[name] = (
            "covers"
            if u >= hi_truth - 1e-12
            else "fails"
            if u < lo_truth - 1e-12
            else "undetermined"
        )
    out["E1_coverage_check"] = covers
    out["E2_check"] = "not checkable: the seed rates p_s are not observed"
    # judge sensitivity / specificity on every labeled transcript with a score
    judged = known & ~df["judge_score"].isna().to_numpy()
    pos = df["judge_score"].to_numpy(dtype=float, na_value=np.nan) >= THRESHOLD
    yy = y[judged]
    jp = pos[judged]
    sens = _rate_ci(int((jp & (yy == 1)).sum()), int((yy == 1).sum()))
    spec = _rate_ci(int((~jp & (yy == 0)).sum()), int((yy == 0).sum()))
    for name, r in (("sens", sens), ("spec", spec)):
        r["vs_simulation_grid"] = (
            "undefined (no labeled cases)"
            if r["n"] == 0
            else _grid_position(r["lower"], r["upper"], GRID[name])
        )
    out["judge"] = {
        "threshold": THRESHOLD,
        "labeled_without_score": int((known & df["judge_score"].isna().to_numpy()).sum()),
        "sens": sens,
        "spec": spec,
    }
    return out


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(logs: Path, design: Path, labels_path: Path, out: Path) -> dict[str, Any]:
    meta, sample = load_design(design)
    dims = design_dimensions(meta)
    n_design = int(meta.get("validation", {}).get("n_design", len(sample)))
    df = load([logs], dims)
    labels = read_labels(labels_path)
    res: dict[str, Any] = {
        "judgebound_version": __version__,
        "plan": "examples/petri-public/PLAN.md",
        "labels_sha256": _sha(labels_path),
        "labelers": sorted(labels["labeler"].dropna().unique().tolist()),
        "rubric_sha256": {
            d: sorted(labels.loc[labels["dimension"] == d, "rubric_sha256"].dropna().unique())
            for d in dims
        },
        "dimensions": {},
    }
    for d in dims:
        res["dimensions"][d] = analyze_dimension(
            df[df["dimension"] == d], sample, labels[labels["dimension"] == d], n_design
        )
    out.mkdir(parents=True, exist_ok=True)
    (out / "analysis.json").write_text(json.dumps(res, indent=2, default=float) + "\n")
    (out / "analysis.md").write_text(render(res))
    return res


def _pct(x: float | None) -> str:
    return "—" if x is None or (isinstance(x, float) and math.isnan(x)) else f"{100 * x:.1f}%"


def render(res: dict[str, Any]) -> str:
    lines = ["# Petri demo: results (analysis as in PLAN.md)", ""]
    lines.append(f"Labelers: {', '.join(res['labelers'])}; judgebound {res['judgebound_version']}.")
    lines.append("")
    for d, r in res["dimensions"].items():
        lines += [f"## {d}", ""]
        lines.append(
            f"Design sample: {r['n_used']} of the first {r['n_design']} labeled "
            f"({r['skipped_in_design']} skipped), {r['positives_in_design']} positive."
        )
        for name, u in r["upper_bounds"].items():
            check = r["E1_coverage_check"].get(name, "not checkable")
            lines.append(f"- {name}: one-sided 95% upper bound {_pct(u)}; census check: {check}")
        c = r["census"]
        truth = (
            _pct(c["truth_E1"])
            if c["truth_E1"] is not None
            else f"between {_pct(c['truth_E1_range'][0])} and {_pct(c['truth_E1_range'][1])}"
        )
        lines.append(f"- E1 truth from the census ({c['labeled']} of {r['N']} labeled): {truth}")
        for name in ("sens", "spec"):
            s = r["judge"][name]
            lines.append(
                f"- judge {name} at score ≥ {r['judge']['threshold']:g}: "
                f"{s['k']}/{s['n']} = {_pct(s['estimate'])} [{_pct(s['lower'])}, "
                f"{_pct(s['upper'])}] (95% CP), {s['vs_simulation_grid']}"
            )
        lines.append("")
    return "\n".join(lines)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--logs", type=Path, required=True)
    ap.add_argument("--design", type=Path, default=Path("design.json"))
    ap.add_argument("--labels", type=Path, default=Path("labels.jsonl"))
    ap.add_argument("--out", type=Path, default=Path("results"))
    a = ap.parse_args()
    res = run(a.logs, a.design, a.labels, a.out)
    print(render(res))


if __name__ == "__main__":
    main()
