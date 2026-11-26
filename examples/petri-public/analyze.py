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
    ``sample``: transcript_id, order (the seeded permutation). ``labels``: transcript_id
    and status "1" / "0" / "?" / "missing" (or only label 1 / 0) for this dimension.

    Bounds count "?" and "missing" as 1 (PLAN.md: upper bounds are non-decreasing in K,
    so they hold for any resolution). The census value and the judge's sensitivity and
    specificity are reported as intervals over the two resolutions "?" -> 0 and "?" -> 1."""
    lab = labels.copy()
    if "status" not in lab.columns:
        lab["status"] = [None if pd.isna(v) else str(int(v)) for v in lab["label"]]
    df = scores[["transcript_id", "judge_score"]].merge(
        sample[["transcript_id", "order"]], on="transcript_id", how="left"
    )
    df = df.merge(lab[["transcript_id", "status"]], on="transcript_id", how="left")
    N = len(df)
    st = df["status"].to_numpy(dtype=object)
    value = {"1": 1.0, "0": 0.0}

    def resolve(unsure: float) -> np.ndarray:
        return np.array([value.get(s, unsure if s == "?" else np.nan) for s in st], dtype=float)

    y_lo, y_hi = resolve(0.0), resolve(1.0)  # "?" -> 0 and "?" -> 1
    in_design = (df["order"] <= n_design).to_numpy()
    y_bound = np.where(st == "missing", 1.0, y_hi)  # bounds: "?" -> 1 and missing -> 1
    y_design = np.where(in_design, y_bound, np.nan)
    order = np.where(in_design & ~np.isnan(y_bound), df["order"].to_numpy(dtype=float), np.nan)
    n_used = int((~np.isnan(y_design)).sum())
    out: dict[str, Any] = {
        "N": N,
        "n_design": n_design,
        "n_used": n_used,
        "unsure_in_design": int((in_design & (st == "?")).sum()),
        "missing_in_design": int((in_design & (st == "missing")).sum()),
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
    # census: E1 truth if every transcript is labeled 0/1, else the range it can still take
    # ("?" resolved both ways; unlabeled and missing transcripts either way)
    known = ~np.isnan(y_hi)
    unknown = int((~known).sum())
    lo_truth = float(np.nansum(y_lo)) / N
    hi_truth = (float(np.nansum(y_hi)) + unknown) / N
    out["census"] = {
        "labeled": int(known.sum()),
        "unsure": int((st == "?").sum()),
        "missing": int((st == "missing").sum()),
        "unknown": unknown,
        "truth_E1": lo_truth if hi_truth == lo_truth else None,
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
    # judge sensitivity / specificity on every labeled transcript with a score, under both
    # resolutions of "?" (partial identification: report the interval they span)
    has_score = ~df["judge_score"].isna().to_numpy()
    pos = df["judge_score"].to_numpy(dtype=float, na_value=np.nan) >= THRESHOLD
    judge: dict[str, Any] = {
        "threshold": THRESHOLD,
        "labeled_without_score": int((known & ~has_score).sum()),
    }
    for name in ("sens", "spec"):
        per = {}
        for tag, y in (("unsure_as_0", y_lo), ("unsure_as_1", y_hi)):
            ok = ~np.isnan(y) & has_score
            yy, jp = y[ok], pos[ok]
            per[tag] = (
                _rate_ci(int((jp & (yy == 1)).sum()), int((yy == 1).sum()))
                if name == "sens"
                else _rate_ci(int((~jp & (yy == 0)).sum()), int((yy == 0).sum()))
            )
        defined = [r for r in per.values() if r["n"] > 0]
        if defined:
            lo = min(r["lower"] for r in defined)
            hi = max(r["upper"] for r in defined)
            per["estimate_range"] = [
                min(r["estimate"] for r in defined),
                max(r["estimate"] for r in defined),
            ]
            per["ci_envelope"] = [lo, hi]
            per["vs_simulation_grid"] = _grid_position(lo, hi, GRID[name])
        else:
            per["vs_simulation_grid"] = "undefined (no labeled cases)"
        judge[name] = per
    out["judge"] = judge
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
            f"({r['unsure_in_design']} marked ? and {r['missing_in_design']} missing, all "
            f"counted as 1), {r['positives_in_design']} counted positive."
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
        lines.append(
            f"- E1 truth from the census ({c['labeled']} of {r['N']} labeled, {c['unsure']} "
            f"marked ?, {c['missing']} missing): {truth}"
        )
        for name in ("sens", "spec"):
            s = r["judge"][name]
            parts = []
            for tag, label in (("unsure_as_0", "? as 0"), ("unsure_as_1", "? as 1")):
                q = s[tag]
                parts.append(
                    f"{label}: {q['k']}/{q['n']} = {_pct(q['estimate'])} "
                    f"[{_pct(q['lower'])}, {_pct(q['upper'])}]"
                )
            lines.append(
                f"- judge {name} at score ≥ {r['judge']['threshold']:g} (95% CP): "
                f"{'; '.join(parts)}; {s['vs_simulation_grid']}"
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
