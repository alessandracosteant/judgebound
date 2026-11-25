"""Public API: several dimensions with one sample, --simultaneous, --balance truncate,
--format line, schema_version; the time-uniform betting path."""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from scipy import stats
from typer.testing import CliRunner

import judgebound
from judgebound.api import balance_truncate, estimate, parse_dimensions, suggest
from judgebound.cli import app
from judgebound.estimators.bounds import hypergeom_upper
from judgebound.estimators.labels_only import uniform_hypergeom
from judgebound.estimators.rla import betting_upper_count, betting_upper_path

FIX = Path(__file__).parent / "fixtures"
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
        input="y\nn\nn\nn\nn\ny\nn\nn\n",
    )
    assert r.exit_code == 0, r.output
    lab = pd.read_json(labels, lines=True)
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


def _coverage_two_type(N: int, M_A: int, n: int, p_a: float, p_b: float, pbar: float) -> float:
    """Exact E2 coverage of CP without FPC: H ~ Hyp(N, M_A, n), K = Bin(H, p_a) + Bin(n-H, p_b)."""
    cdf = stats.binom.cdf(np.arange(n + 1), n, pbar)
    below = np.flatnonzero(cdf < 0.05)
    if not below.size:
        return 1.0
    k = int(below[-1])
    h = np.arange(max(0, n - (N - M_A)), min(n, M_A) + 1)
    w = stats.hypergeom.pmf(h, N, M_A, n)
    a = np.arange(k + 1)[:, None]
    p_fail = (w * (stats.binom.pmf(a, h, p_a) * stats.binom.cdf(k - a, n - h, p_b)).sum(0)).sum()
    return float(1 - p_fail)


def test_truncate_removes_bias_when_m_s_tracks_p_s() -> None:
    """Exact enumeration. 8 seeds with p_s = 0.5 kept 1 transcript (e.g. crashed after the
    behavior), 32 seeds with p_s = 0 kept 5; p̄ = 0.1, but the transcript mean is 4/168."""
    j, S, p_a = 8, 40, 0.5
    pbar = j * p_a / S
    no_trunc = _coverage_two_type(N=j * 1 + (S - j) * 5, M_A=j, n=30, p_a=p_a, p_b=0.0, pbar=pbar)
    trunc = _coverage_two_type(N=S, M_A=j, n=30, p_a=p_a, p_b=0.0, pbar=pbar)
    assert no_trunc < 0.6
    assert trunc >= 0.95


def test_betting_path_is_time_uniform_construction() -> None:
    rng = np.random.default_rng(3)
    N = 300
    y = (rng.random(N) < 0.05).astype(float)[:150]
    path = betting_upper_path(y, N, 0.05, n_max=150)
    assert (np.diff(path) <= 0).all()  # a rejected null stays rejected
    assert path[-1] == betting_upper_count(y, N, 0.05)
    with pytest.raises(ValueError):
        betting_upper_path(y, N, 0.05, n_max=100)
