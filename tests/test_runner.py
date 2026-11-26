"""scripts/simulate.py: per-cell random streams, resumability, provenance."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq

from judgebound.simulation import Scenario

ROOT = Path(__file__).parents[1]
spec = importlib.util.spec_from_file_location("simulate", ROOT / "scripts" / "simulate.py")
assert spec is not None and spec.loader is not None
simulate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(simulate)

TINY = Scenario(p=0.01, sens=0.9, spec=0.98, rho=0.1, n=25, seeds=20, epochs=3)


def test_streams_depend_only_on_cell_and_replicate() -> None:
    a = simulate.rng_for(TINY, 3).random(5)
    _ = simulate.rng_for(Scenario(p=0.2, sens=0.9, spec=0.98, rho=0.0, n=25), 3).random(5)
    b = simulate.rng_for(TINY, 3).random(5)
    c = simulate.rng_for(TINY, 4).random(5)
    assert np.array_equal(a, b) and not np.array_equal(a, c)


def test_cell_output_is_reproducible_resumable_and_stamped(tmp_path: Path) -> None:
    meta = {"git_commit": "abc", "numpy": np.__version__}
    d1, d2 = tmp_path / "one", tmp_path / "two"
    d1.mkdir()
    d2.mkdir()
    key, _, ran = simulate.run_cell((TINY, 3, d1, meta))
    assert ran
    simulate.run_cell((TINY, 3, d2, meta))
    t1 = pq.read_table(d1 / f"{key}.parquet")
    t2 = pq.read_table(d2 / f"{key}.parquet")
    assert t1.equals(t2)  # same cell, same numbers, wherever and whenever it runs
    stamp = json.loads(t1.schema.metadata[b"judgebound"])
    assert stamp["git_commit"] == "abc" and stamp["reps"] == 3
    _, _, ran_again = simulate.run_cell((TINY, 3, d1, meta))
    assert not ran_again  # resume: an existing cell is skipped
    assert not list(d1.glob("*.tmp"))


def test_manifest_records_the_tree_hash() -> None:
    import subprocess

    p = simulate.provenance()
    tree = subprocess.run(
        ["git", "rev-parse", "HEAD^{tree}"], capture_output=True, text=True, check=True
    ).stdout.strip()
    assert p["git_tree"] == tree and len(tree) == 40
