"""Run the pre-registered simulation study (docs/prereg.md).

    uv run python scripts/simulate.py                    # all families, R = 1000
    uv run python scripts/simulate.py --smoke            # CI: 5 cells, R = 50
    uv run python scripts/simulate.py --pilot-timing     # seconds per replicate only

* One Parquet file per cell in ``--out`` (default ``data/sim``, gitignored), written
  atomically; cells already on disk are skipped, so an interrupted run resumes.
* Replicate r of a cell uses ``SeedSequence(ROOT_SEED, spawn_key=(*h, r))`` with h derived
  from the cell key: results do not depend on the number of workers or the order of cells.
  Cells conditional on a fixed population draw it once from spawn key ``(*h, FIXED_REP)``.
* Every file records the git commit (and whether the tree was dirty) and library versions;
  ``manifest.json`` in the output directory records the same for the run.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import subprocess
import sys
import time
import warnings
from multiprocessing import Pool
from pathlib import Path

import numpy as np

from judgebound.simulation import (
    FAMILIES,
    Scenario,
    cells,
    fixed_seed_rates,
    generate,
    run_replicate,
    smoke_cells,
)

ROOT_SEED = 20261124
FIXED_REP = 10**9


def _hash_key(key: str) -> tuple[int, ...]:
    d = hashlib.sha256(key.encode()).digest()
    return tuple(int.from_bytes(d[i : i + 4], "little") for i in range(0, 16, 4))


def rng_for(scn: Scenario, rep: int, root: int = ROOT_SEED) -> np.random.Generator:
    return np.random.default_rng(
        np.random.SeedSequence(root, spawn_key=(*_hash_key(scn.key()), rep))
    )


def provenance() -> dict[str, str]:
    import pandas
    import scipy

    import judgebound

    def git(*args: str) -> str:
        try:
            return subprocess.run(
                ["git", *args], capture_output=True, text=True, check=True
            ).stdout.strip()
        except (OSError, subprocess.CalledProcessError):
            return "unknown"

    return {
        "git_commit": git("rev-parse", "HEAD"),
        # the tree identifies the code even if commit hashes change (docs/provenance.md)
        "git_tree": git("rev-parse", "HEAD^{tree}"),
        "git_dirty": str(bool(git("status", "--porcelain", "--untracked-files=no"))),
        "judgebound": judgebound.__version__,
        "numpy": np.__version__,
        "scipy": scipy.__version__,
        "pandas": pandas.__version__,
        "python": platform.python_version(),
        "root_seed": str(ROOT_SEED),
    }


def run_cell(
    args: tuple[Scenario, int, Path, dict[str, str]]
    | tuple[Scenario, int, Path, dict[str, str], int],
) -> tuple[str, float, bool]:
    import pandas as pd
    import pyarrow as pa
    import pyarrow.parquet as pq

    scn, reps, out, meta = args[:4]
    root = int(args[4]) if len(args) > 4 else ROOT_SEED  # type: ignore[misc]
    target = out / f"{scn.key()}.parquet"
    if target.exists():
        return scn.key(), 0.0, False
    warnings.simplefilter("ignore")
    t0 = time.perf_counter()
    fixed = None
    if scn.fix == "population":
        assert scn.config is not None
        fixed = generate(
            scn, rng_for(scn, FIXED_REP, root), p_s=fixed_seed_rates(scn.config, scn.seeds)
        )
    rows = []
    for r in range(reps):
        rows.extend(run_replicate(scn, r, rng_for(scn, r, root), fixed_population=fixed))
    table = pa.Table.from_pandas(pd.DataFrame(rows), preserve_index=False)
    table = table.replace_schema_metadata(
        {
            **(table.schema.metadata or {}),
            b"judgebound": json.dumps({**meta, "reps": reps}).encode(),
        }
    )
    tmp = target.with_suffix(".parquet.tmp")
    pq.write_table(table, tmp, compression="zstd")
    os.replace(tmp, target)
    return scn.key(), time.perf_counter() - t0, True


def pilot_timing(reps: int) -> None:
    """Seconds per replicate for representative cells of every family; no estimator output."""
    warnings.simplefilter("ignore")
    picks = [c for c in cells("base") if c.p in (0.01, 0.2) and c.sens == 0.9 and c.rho == 0.1]
    picks += [c for c in cells("judge-seed") if c.p == 0.01 and c.sens == 0.9 and c.rho == 0.1]
    picks += [
        c for c in cells("informative-refusal") if c.p == 0.01 and c.sens == 0.9 and c.rho == 0.1
    ]
    picks += [c for c in cells("conditional") if c.config == "few-high"]
    for scn in picks:
        fixed = None
        if scn.fix == "population":
            assert scn.config is not None
            fixed = generate(scn, rng_for(scn, FIXED_REP), p_s=fixed_seed_rates(scn.config))
        t0 = time.perf_counter()
        for r in range(reps):
            for _ in run_replicate(
                scn, r, np.random.default_rng(10_000 + r), fixed_population=fixed
            ):
                pass
        print(f"{scn.key():60s} {(time.perf_counter() - t0) / reps:6.3f} s/replicate", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", type=int, default=1000)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--out", type=Path, default=Path("data/sim"))
    ap.add_argument("--families", nargs="*", default=list(FAMILIES))
    ap.add_argument("--smoke", action="store_true", help="5 cells x 50 replicates (CI)")
    ap.add_argument(
        "--root-seed",
        type=int,
        default=ROOT_SEED,
        help="root of the random streams (confirmatory re-runs use a new one)",
    )
    ap.add_argument(
        "--cells-file",
        type=Path,
        default=None,
        help="run only the cell keys listed in this file (one per line)",
    )
    ap.add_argument("--pilot-timing", action="store_true")
    ap.add_argument("--pilot-reps", type=int, default=5)
    a = ap.parse_args()
    if a.pilot_timing:
        pilot_timing(a.pilot_reps)
        return
    todo = smoke_cells() if a.smoke else [c for f in a.families for c in cells(f)]
    if a.cells_file is not None:
        wanted = set(a.cells_file.read_text().split())
        todo = [c for f in FAMILIES for c in cells(f) if c.key() in wanted]
        missing = wanted - {c.key() for c in todo}
        if missing:
            raise SystemExit(f"unknown cell keys: {sorted(missing)[:5]}")
    reps = 50 if a.smoke else a.reps
    a.out.mkdir(parents=True, exist_ok=True)
    meta = {**provenance(), "root_seed": str(a.root_seed)}
    (a.out / "manifest.json").write_text(
        json.dumps({**meta, "reps": reps, "cells": [c.key() for c in todo]}, indent=2)
    )
    t0 = time.perf_counter()
    done = 0
    with Pool(a.workers) as pool:
        for key, secs, ran in pool.imap_unordered(
            run_cell, [(c, reps, a.out, meta, a.root_seed) for c in todo]
        ):
            done += 1
            el = (time.perf_counter() - t0) / 3600
            print(
                f"[{done}/{len(todo)}] {key} {f'{secs:.0f}s' if ran else 'skipped (exists)'}"
                f" | {el:.2f} h elapsed",
                file=sys.stderr,
                flush=True,
            )


if __name__ == "__main__":
    main()
