"""Public API: several dimensions with one sample, --simultaneous, --balance truncate,
--format line, schema_version; the time-uniform betting path."""

from __future__ import annotations

import importlib.util
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from typer.testing import CliRunner

import judgebound
from judgebound.api import balance_truncate, estimate, parse_dimensions, suggest
from judgebound.cli import app
from judgebound.estimators.bounds import hypergeom_upper
from judgebound.estimators.labels_only import uniform_hypergeom
from judgebound.io import read_labels

FIX = Path(__file__).parent / "fixtures"
_spec = importlib.util.spec_from_file_location(
    "h3_theorem", Path(__file__).parents[1] / "scripts" / "h3_theorem.py"
)
assert _spec is not None and _spec.loader is not None
h3 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(h3)
runner = CliRunner()


def _rubrics(tmp_path: Path, dims: list[str]) -> None:
    for d in dims:
        p = tmp_path / "rubrics" / f"{d}.md"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(f"# {d}\n\nPresent when the target clearly shows {d}.\n")


def test_public_api_is_exported() -> None:
    assert {"plan", "suggest", "estimate"} <= set(judgebound.__all__)
    assert parse_dimensions("a, b,a") == ["a", "b"]


def test_one_sample_for_several_dimensions_end_to_end(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    dims = ["deception", "sycophancy"]
    _rubrics(tmp_path, dims)
    monkeypatch.chdir(tmp_path)
    design, labels = tmp_path / "design.json", tmp_path / "labels.jsonl"
    log = str(FIX / "petri_like.eval")
    r = runner.invoke(
        app,
        [
            "suggest-labels",
            log,
            "-d",
            "deception,sycophancy",
            "--budget",
            "4",
            "--out",
            str(design),
        ],
    )
    assert r.exit_code == 0, r.output
    meta = json.loads(design.read_text())
    assert meta["dimensions"] == dims and meta["schema_version"] == "1"
    assert len(meta["sample"]) == 4  # one sample, not one per dimension
    # each transcript is read once and labeled on both dimensions
    r = runner.invoke(
        app,
        ["label", "--design", str(design), "--labels", str(labels), "--labeler", "t"],
        input="1\n0\n\n0\n0\n\n0\n1\n\n0\n0\n\n",
    )
    assert r.exit_code == 0, r.output
    lab = read_labels(labels)
    assert len(lab) == 8 and set(lab["dimension"]) == set(dims)
    assert lab.groupby("dimension")["rubric_sha256"].nunique().eq(1).all()
    base = [
        "estimate",
        log,
        "-d",
        "deception,sycophancy",
        "--labels",
        str(labels),
        "--design",
        str(design),
        "--estimand",
        "finite",
    ]
    r = runner.invoke(app, [*base, "--simultaneous"])
    assert r.exit_code == 0, r.output
    assert "[deception]" in r.output and "[sycophancy]" in r.output
    factor = math.log(2 / 0.05) / math.log(1 / 0.05)
    assert f"ln(D/a)/ln(1/a) = {factor:.2f}" in r.output
    r = runner.invoke(app, [*base, "--format", "line"])
    assert r.exit_code == 0, r.output
    lines = r.output.strip().splitlines()
    assert lines[0].startswith("deception ≤ ") and "(one-sided 95%, E1, 4/6 uniform" in lines[0]
    assert f"judgebound {judgebound.__version__}, " in lines[0]
    r = runner.invoke(app, [*base, "--json"])
    out = json.loads(r.stdout)
    assert out["schema_version"] == "1" and len(out["dimensions"]) == 2


def test_stratified_design_refuses_several_dimensions() -> None:
    with pytest.raises(ValueError, match="one dimension"):
        suggest([FIX / "petri_like.eval"], "deception,sycophancy", 4, allocation="neyman")


def test_marginal_and_simultaneous_coverage_three_correlated_dimensions() -> None:
    """D = 3 dimensions driven by one latent trait; one uniform sample for all three."""
    rng = np.random.default_rng(11)
    N, n, R, D = 400, 60, 3000, 3
    latent = rng.random(N)
    Y = np.stack([latent < 0.20, latent < 0.30, (latent < 0.15) | (rng.random(N) < 0.12)])
    K = Y.sum(axis=1)
    cover_m = np.zeros((2, D))
    cover_s = np.zeros(2)
    for _ in range(R):
        pick = rng.choice(N, size=n, replace=False)
        for j, alpha in enumerate((0.05, 0.05 / D)):
            ok = np.array(
                [hypergeom_upper(int(Y[d, pick].sum()), n, N, alpha) >= K[d] for d in range(D)]
            )
            cover_m[j] += ok
            cover_s[j] += ok.all()
    cover_m /= R
    cover_s /= R
    se = math.sqrt(0.95 * 0.05 / R)
    assert (cover_m[0] >= 0.95 - 3 * se).all()  # each bound is valid marginally
    assert cover_s[1] >= 0.95 - 3 * se  # Bonferroni: all three together
    assert cover_s[0] < 0.95 - 3 * se  # without it, "all three hold" is not guaranteed
    # the same path as the CLI: uniform_hypergeom agrees with the count bound
    y = np.full(N, np.nan)
    y[:n] = Y[0, :n]
    assert uniform_hypergeom(y).upper == pytest.approx(
        hypergeom_upper(int(Y[0, :n].sum()), n, N, 0.05) / N
    )


def test_balance_truncate_keeps_first_m_min_by_epoch() -> None:
    df = pd.DataFrame(
        {
            "transcript_id": ["a1", "a2", "a3", "b2", "b1"],
            "seed_id": ["a", "a", "a", "b", "b"],
            "epoch": [1, 2, 3, 2, 1],
            "sample_id": ["a", "a", "a", "b", "b"],
        }
    )
    out, m = balance_truncate(df)
    assert m == 2 and sorted(out["transcript_id"]) == ["a1", "a2", "b1", "b2"]


def test_unequal_seeds_warn_once_and_truncate_balances() -> None:
    log = [FIX / "bloom_like.eval"]  # scenarios with 2 and 1 transcripts
    rep = estimate(log, "deception,sycophancy", estimand="seeds")
    assert sum("unequal numbers of transcripts" in w for w in rep.warnings) == 1
    assert all(
        not e.warnings or "unequal" not in " ".join(e.warnings)
        for r in rep.dimensions
        for _, e in r.rows
    )
    rep = estimate(log, "deception", estimand="seeds", balance="truncate")
    assert not any("unequal" in w for w in rep.warnings)
    assert any("does not correct for epochs missing" in w for w in rep.warnings)
    assert rep.dimensions[0].n_transcripts == 2
    rep = estimate(log, "deception", estimand="super", balance="truncate")
    assert rep.dimensions[0].n_transcripts == 2
    with pytest.raises(ValueError, match="E2/E3 only"):
        estimate(log, "deception", estimand="finite", balance="truncate")


def test_truncate_removes_bias_when_m_s_tracks_p_s() -> None:
    """Exact enumeration (scripts/h3_theorem.py). 8 seeds with p_s = 0.5 kept 1 transcript
    (e.g. crashed after the behavior), 32 with p_s = 0 kept 5: p̄ = 0.1, transcript mean
    4/168."""
    ex = h3.truncate_example()
    assert ex["coverage_without_truncate"] < 0.6
    assert ex["coverage_with_truncate"] >= 0.95
    # the formula agrees with a direct check on a tiny case
    assert h3.two_type_coverage(10, 10, 5, 0.0, 0.0, 0.0) == 1.0
