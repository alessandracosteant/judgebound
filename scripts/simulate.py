"""Run the pre-registered simulation study (docs/prereg.md).

    uv run python scripts/simulate.py --pilot-timing      # seconds per replicate only
    uv run python scripts/simulate.py --reps 1000 --workers 4 --out docs/results/sim.csv

Replicate r of grid cell c uses the random stream SeedSequence(ROOT_SEED, spawn_key=(c, r)),
so any cell can be rerun alone and gives the same numbers.
"""

from __future__ import annotations

import argparse
import csv
import itertools
import os
import sys
import time
import warnings
from multiprocessing import Pool
from pathlib import Path

import numpy as np

from judgebound.simulation import Scenario, run_replicate

ROOT_SEED = 20261124
P = (0.005, 0.01, 0.05, 0.2)
SENS_SPEC = ((0.90, 0.98), (0.70, 0.95), (0.97, 0.995))
RHO = (0.0, 0.1, 0.3)
N_LABELS = (25, 50, 100, 200, 400)


def grid() -> list[Scenario]:
    return [
        Scenario(p=p, sens=se, spec=sp, rho=rho, n=n)
        for p, (se, sp), rho, n in itertools.product(P, SENS_SPEC, RHO, N_LABELS)
    ]


def _cell(args: tuple[int, Scenario, int, int]) -> list[dict[str, object]]:
    c, scn, start, stop = args
    warnings.simplefilter("ignore")
    rows: list[dict[str, object]] = []
    for r in range(start, stop):
        rng = np.random.default_rng(np.random.SeedSequence(ROOT_SEED, spawn_key=(c, r)))
        rows.extend({"cell": c, **row} for row in run_replicate(scn, r, rng))
    return rows


def pilot_timing(reps: int) -> None:
    """Seconds per replicate for a few cells; prints no estimator output."""
    warnings.simplefilter("ignore")
    for n in N_LABELS:
        scn = Scenario(p=0.01, sens=0.9, spec=0.98, rho=0.1, n=n)
        timing: dict[str, float] = {}
        t0 = time.perf_counter()
        for r in range(reps):
            rng = np.random.default_rng(np.random.SeedSequence(999, spawn_key=(n, r)))
            for _ in run_replicate(scn, r, rng, timing=timing):
                pass
        per = (time.perf_counter() - t0) / reps
        top = sorted(
            ((v / reps, k) for k, v in timing.items() if not k.endswith("total")), reverse=True
        )[:3]
        print(
            f"n={n:4d}: {per:6.2f} s/replicate; slowest: "
            + ", ".join(f"{k} {v:.2f}s" for v, k in top)
        )


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", type=int, default=1000)
    ap.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 2) // 2))
    ap.add_argument("--chunk", type=int, default=50)
    ap.add_argument("--out", type=Path, default=Path("docs/results/sim.csv"))
    ap.add_argument("--pilot-timing", action="store_true")
    ap.add_argument("--pilot-reps", type=int, default=3)
    a = ap.parse_args()
    if a.pilot_timing:
        pilot_timing(a.pilot_reps)
        return
    cells = grid()
    jobs = [
        (c, scn, s, min(s + a.chunk, a.reps))
        for c, scn in enumerate(cells)
        for s in range(0, a.reps, a.chunk)
    ]
    a.out.parent.mkdir(parents=True, exist_ok=True)
    writer = None
    t0 = time.perf_counter()
    with a.out.open("w", newline="") as fh, Pool(a.workers) as pool:
        for i, rows in enumerate(pool.imap_unordered(_cell, jobs), start=1):
            if writer is None and rows:
                writer = csv.DictWriter(fh, fieldnames=list(rows[0]))
                writer.writeheader()
            if writer is not None:
                writer.writerows(rows)
            fh.flush()
            el = time.perf_counter() - t0
            print(f"\r{i}/{len(jobs)} chunks, {el / 60:.1f} min", end="", file=sys.stderr)
    print(file=sys.stderr)


if __name__ == "__main__":
    main()
