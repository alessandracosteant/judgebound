"""Data for the site (site/data.json) and its no-JS figure, built only from result files.

uv run python scripts/site_data.py      # run by make reproduce; checked by the audit
"""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path
from typing import Any

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from site_reference import prob_below  # noqa: E402

from judgebound.sampling import expected_upper_count  # noqa: E402

RES = ROOT / "docs/results"
SITE = ROOT / "site"
PETRI = ROOT / "examples/petri-public/results/analysis.json"
COMBOS = ("ht-bonferroni-exact", "ht-fisher", "ht-uits", "ht-betting-sidak")
DESIGNS = ("neyman", "min-upper", "uits-greedy")


def build() -> dict[str, Any]:
    plan = json.loads((RES / "plan_reference.json").read_text())
    inp = plan["inputs"]
    hero = next(d for d in plan["designs"] if d["name"] == "uniform")["expected_upper"]
    p, n, N, t = inp["p"], inp["budget"], inp["N"], inp["target"]
    h3 = json.loads((RES / "phase2/h3_theorem.json").read_text())
    s = pd.read_csv(RES / "phase2/summary.csv")
    m = s[
        (s["family"] == "base")
        & (s["p"] == 0.01)
        & (s["sens"] == 0.9)
        & (s["rho"] == 0.1)
        & (s["estimand"] == "finite")
    ]

    def series(design: str, method: str) -> list[dict[str, float]]:
        g = m[(m["design"] == design) & (m["method"] == method)].sort_values("n")
        return [
            {
                "n": int(r["n"]),
                "eu": float(r["mean_upper"]),
                "mcse": float(r["mcse_upper"]),
                "pBelow": float(r["p_below_target"]),
            }
            for _, r in g.iterrows()
        ]

    cross = pd.read_csv(RES / "phase2/crossing.csv")
    c = cross[(cross["p"] == 0.01) & (cross["sens"] == 0.9) & (cross["rho"] == 0.1)]
    neutral = c[c["bands"].str.startswith("n")]["crossing_n_interpolated"].iloc[0]
    reg = pd.read_csv(RES / "phase2/exploratory/regret_points.csv").set_index("option")
    return {
        "schema_version": "1",
        "hero": {"p": p, "n": n, "N": N, "eu": hero},
        "calc_default": {
            "p": p,
            "n": n,
            "N": N,
            "target": t,
            "eu": expected_upper_count(N, p * N, n, 0.05) / N,
            "pBelow": prob_below(p, n, N, t),
        },
        "zero": {"n": 50, "u0": h3["u_cp0"]["50"]},
        "main": {
            "panel": {"p": 0.01, "sens": 0.9, "spec": 0.98, "rho": 0.1, "estimand": "E1"},
            "uniform": series("uniform", "uniform-hypergeom"),
            "stratified": {c_: {d: series(d, c_) for d in DESIGNS} for c_ in COMBOS},
            "crossing": float(neutral),
        },
        "regret": {
            "uniform_max": float(reg.loc["uniform/uniform-hypergeom", "overall"]),
            "fixed_min": float(reg.drop("uniform/uniform-hypergeom")["overall"].min()),
        },
        "h3": {"u_cp0": h3["u_cp0"], "u_cp1": h3["u_cp1"]},
        "petri": json.loads(PETRI.read_text()) if PETRI.exists() else None,
    }


def main() -> None:
    (SITE / "data.json").write_text(
        json.dumps(build(), sort_keys=True, separators=(",", ":")) + "\n"
    )
    (SITE / "figures").mkdir(exist_ok=True)
    shutil.copy(RES / "phase2/fig_main.png", SITE / "figures/fig_main.png")


if __name__ == "__main__":
    main()
