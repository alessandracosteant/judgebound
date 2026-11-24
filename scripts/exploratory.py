"""EXPLORATORY, NOT PRE-REGISTERED checks on the Phase 2 simulation (do not change verdicts).

Replays the exact random streams of the first phase (same root seed and cell keys as
scripts/simulate.py) to recover, per replicate, quantities the raw results do not store:

* K_lab: labeled positives in the uniform design (all 1000 replicates), to condition
  PPI++ coverage on K_lab = 0 vs >= 1;
* for the first ``--reps-strat`` replicates: the number H' of sampled-but-not-censused
  strata per stratified design, and for every exact method the bound U0 it would report
  with zero labeled positives on the same design; a failure was possible only if U0 < truth.

    uv run python scripts/exploratory.py --workers 2 --out data/exploratory

Only population generation and design draws are replayed (they are the only consumers of
the replicate's random stream before the methods run), so designs are identical to the
first phase. Exception, stated: for uits-greedy U0 is computed on the items actually
drawn, although with all-zero labels the adaptive rule could have drawn others.
"""

from __future__ import annotations

import argparse
import importlib.util
import warnings
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

from judgebound.estimators import stratified_ht, stratified_rla
from judgebound.estimators.bounds import hypergeom_upper
from judgebound.estimators.rla import betting_upper_count
from judgebound.simulation import (
    DESIGNS,
    FAMILIES,
    Scenario,
    cells,
    draw_design,
    fixed_seed_rates,
    generate,
)

_spec = importlib.util.spec_from_file_location("simulate", Path(__file__).with_name("simulate.py"))
assert _spec is not None and _spec.loader is not None
simulate = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(simulate)

ALPHA = 0.05


def _strat_u0(stratum: np.ndarray, label: np.ndarray, order: np.ndarray) -> dict[str, float]:
    zero = np.where(np.isnan(label), np.nan, 0.0)
    return {
        "ht-bonferroni-exact": stratified_ht(stratum, zero, sides="upper").upper,
        "ht-fisher": stratified_rla(stratum, zero, order, method="fisher").upper,
        "ht-uits": stratified_rla(stratum, zero, order, method="uits").upper,
        "ht-betting-sidak": stratified_rla(stratum, zero, order, method="betting-sidak").upper,
    }


def run_cell(args: tuple[Scenario, int, int]) -> pd.DataFrame:
    scn, reps, reps_strat = args
    warnings.simplefilter("ignore")
    fixed = None
    if scn.fix == "population":
        assert scn.config is not None
        fixed = generate(
            scn, simulate.rng_for(scn, simulate.FIXED_REP), p_s=fixed_seed_rates(scn.config)
        )
    N = scn.N
    u0_uniform = hypergeom_upper(0, scn.n, N, ALPHA) / N
    u0_betting = betting_upper_count(np.zeros(scn.n), N, ALPHA) / N
    u0_cp = 1 - ALPHA ** (1 / scn.n)
    rows = []
    for r in range(reps):
        rng = simulate.rng_for(scn, r)
        if fixed is not None:
            pop = fixed
        elif scn.fix == "seeds":
            assert scn.config is not None
            pop = generate(scn, rng, p_s=fixed_seed_rates(scn.config))
        else:
            pop = generate(scn, rng)
        e1, e2 = float(pop.y.mean()), float(pop.p_s.mean())
        uni = draw_design(pop, scn, "uniform", rng)
        lab = ~np.isnan(uni.label)
        judged = ~np.isnan(uni.judge_score)
        row: dict[str, object] = {
            "cell": scn.key(),
            "family": scn.family,
            "p": scn.p,
            "sens": scn.sens,
            "spec": scn.spec,
            "rho": scn.rho,
            "n": scn.n,
            "rep": r,
            "truth_finite": e1,
            "truth_seeds": e2,
            "k_lab": int(np.nansum(uni.label)),
            "k_lab_judged": int(np.nansum(uni.label[lab & judged])),
            "u0_uniform-hypergeom": u0_uniform,
            "u0_uniform-betting": u0_betting,
            "u0_uniform-cp": u0_cp,
        }
        if r < reps_strat:
            for design in DESIGNS[1:]:
                d = draw_design(pop, scn, design, rng)
                assert d.stratum is not None
                st, y = d.stratum, d.label
                sizes = {
                    h: (int((st == h).sum()), int(((st == h) & ~np.isnan(y)).sum()))
                    for h in np.unique(st)
                }
                row[f"Hprime_{design}"] = sum(1 for N_h, n_h in sizes.values() if 0 < n_h < N_h)
                for m, u in _strat_u0(st, y, d.order).items():
                    row[f"u0_{design}/{m}"] = u
        rows.append(row)
    return pd.DataFrame(rows)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", type=int, default=1000)
    ap.add_argument("--reps-strat", type=int, default=50)
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--out", type=Path, default=Path("data/exploratory"))
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    todo = [c for f in FAMILIES for c in cells(f)]
    with Pool(a.workers) as pool:
        for i, df in enumerate(
            pool.imap_unordered(run_cell, [(c, a.reps, a.reps_strat) for c in todo]), start=1
        ):
            df.to_parquet(a.out / f"{df['cell'].iloc[0]}.parquet")
            print(f"[{i}/{len(todo)}]", flush=True)


if __name__ == "__main__":
    main()
