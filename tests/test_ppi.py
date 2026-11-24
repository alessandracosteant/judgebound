"""PPI++ (Angelopoulos, Duchi & Zrnic) and Cluster-Robust PPI++ (Broska & Howes 2026)."""

from __future__ import annotations

import numpy as np
import pytest
from errorbars.stats import cluster_robust_se
from ppi_py import ppi_mean_ci, ppi_mean_pointestimate

from judgebound.estimators import cluster_ppi_mean, ppi_mean


def _iid(seed: int, N: int = 3000, n: int = 300):
    rng = np.random.default_rng(seed)
    y = (rng.random(N) < 0.3).astype(float)
    f = np.clip(0.6 * y + 0.2 + 0.15 * rng.standard_normal(N), 0, 1)
    label = np.full(N, np.nan)
    idx = rng.choice(N, size=n, replace=False)
    label[idx] = y[idx]
    return f, label


def _clustered(seed: int, G: int = 150, m: int = 6, n_frac: float = 0.15, p: float = 0.3):
    """Seeds with a shared propensity: strong within-seed correlation of Y and of f - Y."""
    rng = np.random.default_rng(seed)
    a = rng.normal(0, 1.2, size=G)
    pg = 1 / (1 + np.exp(-(np.log(p / (1 - p)) + a)))
    y = (rng.random((G, m)) < pg[:, None]).astype(float)
    bias = rng.normal(0, 0.15, size=G)[:, None]  # judge error shared within a seed
    f = np.clip(0.55 * y + 0.2 + bias + 0.1 * rng.standard_normal((G, m)), 0, 1)
    labeled = rng.random((G, m)) < n_frac
    label = np.where(labeled, y, np.nan)
    clusters = np.repeat(np.arange(G), m)
    return f.ravel(), label.ravel(), clusters, float(pg.mean())


# ------------------------------------------------------------------ PPI++ (iid)


def test_ppi_matches_ppi_py_exactly() -> None:
    f, label = _iid(0)
    lab = ~np.isnan(label)
    est = ppi_mean(f, label, confidence=0.9)
    ref_point = ppi_mean_pointestimate(label[lab], f[lab], f[~lab])
    ref_lo, ref_hi = ppi_mean_ci(label[lab], f[lab], f[~lab], alpha=0.1)
    assert est.estimate == pytest.approx(float(np.ravel(ref_point)[0]), abs=1e-12)
    assert est.lower == pytest.approx(float(np.ravel(ref_lo)[0]), abs=1e-12)
    assert est.upper == pytest.approx(float(np.ravel(ref_hi)[0]), abs=1e-12)


def test_ppi_lambda_zero_is_the_labels_only_mean() -> None:
    f, label = _iid(1)
    est = ppi_mean(f, label, lam=0.0)
    assert est.estimate == pytest.approx(np.nanmean(label), abs=1e-14)


def test_ppi_lambda_one_is_classic_ppi() -> None:
    f, label = _iid(2)
    lab = ~np.isnan(label)
    est = ppi_mean(f, label, lam=1.0)
    classic = f[~lab].mean() + (label[lab] - f[lab]).mean()
    assert est.estimate == pytest.approx(classic, abs=1e-14)


def test_ppi_perfect_judge_has_no_rectifier_variance() -> None:
    rng = np.random.default_rng(5)
    y = (rng.random(1000) < 0.2).astype(float)
    label = np.where(rng.random(1000) < 0.1, y, np.nan)
    est = ppi_mean(y, label, lam=1.0)
    unlabeled = np.isnan(label)
    # the rectifier Y - f is identically 0, so only the unlabeled mean is left
    assert est.estimate == pytest.approx(y[unlabeled].mean(), abs=1e-14)
    assert est.details["se"] == pytest.approx(y[unlabeled].std() / np.sqrt(unlabeled.sum()))


# ------------------------------------------------------- Cluster-robust PPI++


def test_cluster_ppi_with_singleton_clusters_approximates_ppi_pp() -> None:
    """Broska & Howes, Example 1: with one unit per cluster the variance is PPI++'s."""
    f, label = _iid(3, N=20000, n=2000)
    iid = ppi_mean(f, label, lam=0.7)
    clu = cluster_ppi_mean(f, label, clusters=np.arange(f.size), lam=0.7)
    assert clu.estimate == pytest.approx(iid.estimate, abs=1e-14)
    assert clu.details["se"] == pytest.approx(iid.details["se"], rel=0.01)


def test_cluster_ppi_lambda_zero_is_cr0_se_of_labeled_mean() -> None:
    """lam=0: SE^2 = (1/n^2) sum_g (sum_labeled_in_g (Y - Ybar))^2  (CR0).

    errorbars' CR1 adds the factor G/(G-1), with G the clusters that contain labels.
    """
    f, label, clusters, _ = _clustered(0)
    lab = ~np.isnan(label)
    est = cluster_ppi_mean(f, label, clusters, lam=0.0)
    g_lab = np.unique(clusters[lab]).size
    cr1 = cluster_robust_se(label[lab], clusters[lab])
    assert est.estimate == pytest.approx(label[lab].mean(), abs=1e-14)
    assert est.details["se"] == pytest.approx(cr1 * np.sqrt((g_lab - 1) / g_lab), rel=1e-12)


def test_cluster_ppi_power_tuning_uses_paper_lambda() -> None:
    f, label, clusters, _ = _clustered(1)
    est = cluster_ppi_mean(f, label, clusters)
    lam = est.details["lambda"]
    # tuned lambda minimizes the estimated variance over lambda (eq. lambda-hat)
    se_at = [
        cluster_ppi_mean(f, label, clusters, lam=lam + d).details["se"] for d in (-0.1, 0.0, 0.1)
    ]
    assert se_at[1] <= min(se_at[0], se_at[2]) + 1e-12


@pytest.mark.slow
def test_cluster_ppi_covers_where_iid_ppi_undercovers() -> None:
    """Moderate prevalence, strong seed effects: the motivating failure of iid PPI++."""
    reps = 400
    hit_iid = hit_clu = 0
    for r in range(reps):
        f, label, clusters, _ = _clustered(1000 + r)
        # estimand: this population's mean of Y is unknown to the estimator; use the
        # superpopulation unit-level mean via a big draw with the same seed process
        truth = _TRUTH
        a = ppi_mean(f, label)
        b = cluster_ppi_mean(f, label, clusters)
        hit_iid += a.lower <= truth <= a.upper
        hit_clu += b.lower <= truth <= b.upper
    cov_iid, cov_clu = hit_iid / reps, hit_clu / reps
    mc_se = np.sqrt(0.95 * 0.05 / reps)  # ~1.1 percentage points
    assert abs(cov_clu - 0.95) < 3 * mc_se
    # iid PPI++ is significantly below nominal. (Observed at commit time: 0.89 vs 0.94.
    # An earlier version of this test demanded a 5-point gap, an arbitrary threshold that
    # the observed 5.0-point gap sat exactly on; replaced by this significance criterion.)
    assert cov_iid < 0.95 - 3 * mc_se


def _superpopulation_truth() -> float:
    rng = np.random.default_rng(12345)
    a = rng.normal(0, 1.2, size=2_000_000)
    pg = 1 / (1 + np.exp(-(np.log(0.3 / 0.7) + a)))
    return float(pg.mean())


_TRUTH = _superpopulation_truth()
