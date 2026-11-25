"""Stratified upper bounds from the risk-limiting-audit (RLA) literature.

Estimand: E1, the number K of positive transcripts among the N judged ones (finite
population), sampled without replacement within strata. All three methods test, for each
candidate k, the global null "K >= k" written as a union of intersection nulls
"K_h >= k_h for every stratum h" over allocations with sum_h k_h >= k
(Ottoboni et al. 2018; Spertus & Stark 2022; Spertus, Sridhar & Stark 2024). The upper
bound is the largest k whose global null is not rejected.

Labels are binary, strata are few and small, so the boundary of the null is enumerated
exactly ("small K, small N, discrete support" in Spertus, Sridhar & Stark 2024, Sec. 5):
the minimum over allocations of a sum of per-stratum evidences is a min-plus convolution.

* ``fisher``: per-stratum exact hypergeometric P-values p_h(k_h) = P(X_h <= x_h | K_h = k_h),
  pooled with Fisher's combining function, chi^2 on 2H' df (H' = strata sampled but not
  censused), maximized over allocations (SUITE, Ottoboni et al. 2018; as compared in
  Spertus & Stark 2022, Sec. 3.2).
* ``uits``: product of within-stratum betting test supermartingales (sampling without
  replacement, AGRAPA bets as in Spertus, Sridhar & Stark 2024, Sec. 4.2), minimized over
  allocations: the intersection-supermartingale P-value P_M* of Spertus & Stark 2022.
  For a fixed-size sample the product is evaluated at the final sample (valid by Markov's
  inequality, E[M_n] <= 1); the adaptive design ``uits_greedy_draw`` uses the paper's
  greedy UCB stratum selection.
* ``betting-sidak``: per-stratum betting confidence bounds for sampling without replacement
  (Waudby-Smith & Ramdas 2020; predictable-mixture bets, 2024), Sidak-corrected and summed
  ("combining confidence bounds", Spertus, Sridhar & Stark 2024, Sec. 3.1). With a single
  stratum this is the plain Waudby-Smith & Ramdas bound for the uniform design.

The mean of a binary stratum X = 1 - Y is tested from below, as in the papers (their
lower one-sided tests); an upper bound on positives is N_h minus a lower bound on negatives.
Only one-sided upper bounds are implemented.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import cast

import numpy as np
from numpy.typing import ArrayLike, NDArray
from scipy import stats

from judgebound.estimators._core import Estimate, as_float_array, check_binary, tails

__all__ = [
    "RLA_METHODS",
    "StratumTSM",
    "betting_upper_count",
    "stratified_rla",
    "uits_greedy_draw",
]

RLA_METHODS = ("fisher", "uits", "betting-sidak")
AGRAPA_TRUNCATION = 0.75  # c in lambda <= c / eta_t (Spertus, Sridhar & Stark 2024, Sec. 4.2)

FArr = NDArray[np.float64]


# ----------------------------------------------------------------- min-plus machinery


def _minplus(a: FArr, b: FArr) -> tuple[FArr, NDArray[np.int64]]:
    """c[k] = min_{i+j=k} a[i] + b[j], and the i achieving it."""
    if a.size > b.size:
        c, arg_b = _minplus(b, a)
        idx = np.arange(c.size)
        return c, (idx - arg_b).astype(np.int64)
    c = np.full(a.size + b.size - 1, np.inf)
    arg = np.zeros(c.size, dtype=np.int64)
    for i in range(a.size):
        if not np.isfinite(a[i]) and a[i] > 0:
            continue
        cand = a[i] + b
        seg = slice(i, i + b.size)
        better = cand < c[seg]
        c[seg] = np.where(better, cand, c[seg])
        arg[seg] = np.where(better, i, arg[seg])
    return c, arg


def _union_min(evidence: list[FArr]) -> tuple[FArr, list[NDArray[np.int64]]]:
    """G[k] = min over (k_h) with sum k of sum_h evidence[h][k_h], with traceback tables."""
    acc = evidence[0]
    backs: list[NDArray[np.int64]] = []
    for e in evidence[1:]:
        acc, arg = _minplus(acc, e)
        backs.append(arg)
    return acc, backs


def _allocation(k: int, evidence: list[FArr], backs: list[NDArray[np.int64]]) -> list[int]:
    alloc = [0] * len(evidence)
    for h in range(len(evidence) - 1, 0, -1):
        i = int(backs[h - 1][k])
        alloc[h] = k - i
        k = i
    alloc[0] = k
    return alloc


def _upper_from_evidence(evidence: list[FArr], threshold: float) -> tuple[int, list[int]]:
    """Largest k with min_{sum k_h >= k} sum evidence < threshold, and the binding allocation."""
    G, backs = _union_min(evidence)
    # union over sum >= k: suffix minimum (evidence need not be monotone in k_h)
    suffix = np.minimum.accumulate(G[::-1])[::-1]
    ok = np.flatnonzero(suffix < threshold)
    k_up = int(np.max(ok)) if ok.size else 0
    k_star = k_up + int(np.argmin(G[k_up:]))
    return k_up, _allocation(k_star, evidence, backs)


# ----------------------------------------------------------------- per-stratum evidence


def _fisher_evidence(x: int, n: int, N: int) -> FArr:
    """-log P(X <= x | K = k) for k = 0..N (exact hypergeometric P-value of K >= k)."""
    ks = np.arange(N + 1)
    if n == 0:
        return np.zeros(N + 1)
    with np.errstate(divide="ignore"):
        return np.asarray(-np.log(stats.hypergeom.cdf(x, N, ks, n)), dtype=float)


@dataclass
class StratumTSM:
    """Betting TSM, without replacement, for every null K_h >= k (k = 0..N) at once.

    Works on X = 1 - Y: the null "K_h >= k" is "mean(X) <= eta_k", eta_k = (N - k)/N.
    Bets are AGRAPA (Waudby-Smith & Ramdas 2024) with the without-replacement conditional
    means, regularized by one pseudo-observation at mean 1/2, variance 1/4, truncated to
    [0, c / eta_t] (Spertus, Sridhar & Stark 2024). ``log_m[k]`` is log M_t(eta_k).
    """

    N: int
    c: float = AGRAPA_TRUNCATION
    t: int = 0
    s: float = 0.0  # sum of X so far
    mu_hat: float = 0.5  # regularized running mean (prior 1/2, one pseudo-observation)
    v_hat: float = 0.25  # regularized running variance
    _sq: float = 0.25  # running sum of squared deviations, incl. pseudo-observation
    log_m: FArr = field(default_factory=lambda: np.zeros(0))
    xs: list[float] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.log_m = np.zeros(self.N + 1)

    def eta_t(self) -> FArr:
        """Conditional null means of the remaining items, for every k."""
        eta = (self.N - np.arange(self.N + 1)) / self.N
        return (self.N * eta - self.s) / (self.N - self.t)

    def bets(self, eta_t: FArr) -> FArr:
        cond_mu = (self.N * self.mu_hat - self.s) / (self.N - self.t)
        d = cond_mu - eta_t
        with np.errstate(divide="ignore", invalid="ignore"):
            lam = d / (self.v_hat + d * d)
            # eta_t >= 1: the null is certainly true; the lower truncation would force a
            # positive bet there (confseq treats such points as impossible point nulls)
            lam = np.where(eta_t < 1, np.maximum(-self.c / (1 - eta_t), lam), lam)
            lam = np.where(eta_t > 0, np.minimum(self.c / eta_t, lam), lam)
        return np.asarray(np.maximum(lam, 0.0), dtype=float)

    def update(self, y: float) -> None:
        x = 1.0 - y
        eta_t = self.eta_t()
        lam = self.bets(eta_t)
        with np.errstate(divide="ignore", invalid="ignore"):
            term = 1.0 + lam * (x - eta_t)
        term = np.where(np.isnan(term), 1.0, term)
        with np.errstate(divide="ignore"):
            self.log_m = self.log_m + np.log(np.maximum(term, 0.0))
        self.xs.append(x)
        self.t += 1
        self.s += x
        # running regularized mean / variance (confseq lambda_aKelly convention)
        self.mu_hat = (0.5 + self.s) / (self.t + 1)
        self._sq += (x - self.mu_hat) ** 2
        self.v_hat = self._sq / (self.t + 1)

    def evidence(self) -> FArr:
        """log M at the current sample, per null "K_h >= k".

        +inf where the null is certainly false given the data (more negatives seen than
        N - k leaves: conditional null mean < 0); a conditional null mean above 1 means the
        null is certainly true and the TSM simply cannot grow there. A census knows K_h:
        evidence 0 for k <= K_h, +inf above.
        """
        ks = np.arange(self.N + 1)
        if self.t == self.N:
            k_true = round(self.N - self.s)
            return np.where(ks <= k_true, 0.0, np.inf)
        out = self.log_m.copy()
        eta_next = ((self.N - ks) - self.s) / (self.N - self.t)
        out[eta_next < -1e-12] = np.inf
        return np.asarray(out, dtype=float)

    def terms_at(self, k: int) -> FArr:
        """The TSM factors Z_i of the null "K_h >= k" for the draws so far (for selection)."""
        path = _ScalarPath(self.N, k, self.c)
        for x in self.xs:
            path.update(x)
        return np.array(path.z, dtype=float)


@dataclass
class _ScalarPath:
    """One null "K_h >= k" of a StratumTSM, tracked incrementally (same bets)."""

    N: int
    k: int
    c: float
    s: float = 0.0
    t: int = 0
    mu: float = 0.5
    sq: float = 0.25
    v: float = 0.25
    z: list[float] = field(default_factory=list)

    def update(self, x: float) -> None:
        N, c = self.N, self.c
        eta_t = ((N - self.k) - self.s) / (N - self.t)
        d = (N * self.mu - self.s) / (N - self.t) - eta_t
        lam = d / (self.v + d * d)
        if eta_t < 1:
            lam = max(-c / (1 - eta_t), lam)
        if eta_t > 0:
            lam = min(c / eta_t, lam)
        lam = max(lam, 0.0)
        self.z.append(1.0 + lam * (x - eta_t))
        self.s += x
        self.t += 1
        self.mu = (0.5 + self.s) / (self.t + 1)
        self.sq += (x - self.mu) ** 2
        self.v = self.sq / (self.t + 1)


def _predmix_bets(x: FArr, alpha: float, fixed_n: int) -> FArr:
    """Predictable-mixture bets (Waudby-Smith & Ramdas 2024), as in confseq."""
    t = np.arange(1, x.size + 1)
    mu = np.minimum((0.5 + np.cumsum(x)) / (t + 1), 1)
    s2 = (0.25 + np.cumsum((x - mu) ** 2)) / (t + 1)
    s2_prev = np.append(0.25, s2[:-1])
    lam = np.sqrt(2 * np.log(1 / alpha) / (fixed_n * s2_prev))
    return np.asarray(np.nan_to_num(lam), dtype=float)


def betting_lower_mean(x: ArrayLike, N: int, alpha: float, trunc: float = 1.0) -> float:
    """Waudby-Smith & Ramdas lower confidence bound for the mean of a finite population.

    Positive capital process, sampling without replacement, predictable-mixture bets tuned
    for the sample size, truncated to [-trunc, trunc]; a null mean m is rejected when the
    capital reaches 1/alpha at any time (Ville). The grid is the exact set k/N.
    """
    xs = np.asarray(x, dtype=float)
    n = xs.size
    if n == 0:
        return 0.0
    lam = np.clip(_predmix_bets(xs, alpha, n), -trunc, trunc)
    m = np.arange(N + 1)[:, None] / N
    t = np.arange(1, n + 1)
    s_prev = np.append(0.0, np.cumsum(xs)[:-1])
    mu_t = (N * m - s_prev) / (N - (t - 1))
    with np.errstate(invalid="ignore"):
        cap = np.cumprod(1 + lam * (xs - mu_t), axis=1)
    cap = np.where(np.isnan(cap), 0.0, cap)
    cap = np.where((mu_t < 0) | (mu_t > 1), np.inf, cap)
    rejected = (cap >= 1 / alpha).any(axis=1)
    kept = np.flatnonzero(~rejected)
    return float(np.min(kept) / N) if kept.size else 0.0


def betting_upper_count(y: ArrayLike, N: int, alpha: float) -> int:
    """Upper bound on positives K from the betting lower bound on negatives (X = 1 - Y)."""
    yy = np.asarray(y, dtype=float)
    if yy.size == N:
        return int(yy.sum())
    lcb_x = betting_lower_mean(1.0 - yy, N, alpha)
    return int(min(N - round(lcb_x * N), N - (yy.size - yy.sum())))


def betting_upper_path(y: ArrayLike, N: int, alpha: float, n_max: int) -> NDArray[np.int64]:
    """Time-uniform upper bounds U_1, ..., U_t on the positive count K (sequential labeling).

    One capital process per null, with predictable-mixture bets tuned for ``n_max`` (fixed
    before labeling starts), so the bets do not depend on when labeling stops. A null is
    rejected from the first time its capital reaches 1/alpha, hence U_t is non-increasing
    and, by Ville's inequality, P(K > U_t for some t) <= alpha: the bound stays valid at a
    data-dependent stopping time. With ``n_max`` equal to the final sample size, the last
    value equals ``betting_upper_count``.
    """
    yy = np.asarray(y, dtype=float)
    n = yy.size
    if n == 0:
        return np.zeros(0, dtype=np.int64)
    if n > n_max:
        raise ValueError(f"{n} labels exceed n_max = {n_max}")
    xs = 1.0 - yy
    lam = np.clip(_predmix_bets(xs, alpha, n_max), -1.0, 1.0)
    m = np.arange(N + 1)[:, None] / N
    t = np.arange(1, n + 1)
    s_prev = np.append(0.0, np.cumsum(xs)[:-1])
    mu_t = (N * m - s_prev) / (N - (t - 1))
    with np.errstate(invalid="ignore", divide="ignore", over="ignore"):
        cap = np.cumprod(1 + lam * (xs - mu_t), axis=1)
    cap = np.where(np.isnan(cap), 0.0, cap)
    cap = np.where((mu_t < 0) | (mu_t > 1), np.inf, cap)
    rejected = np.logical_or.accumulate(cap >= 1 / alpha, axis=1)  # (N + 1) x n
    # lower bound on mean(X) at t: smallest null not yet rejected
    first_kept = np.argmax(~rejected, axis=0)
    none_kept = rejected.all(axis=0)
    lcb_count = np.where(none_kept, 0, first_kept)
    negatives = np.cumsum(xs)
    upper = np.minimum(N - lcb_count, N - negatives).astype(np.int64)
    if n == N:
        upper[-1] = int(yy.sum())
    return cast(NDArray[np.int64], upper)


# ----------------------------------------------------------------- public estimator


def _strata_sequences(
    strata: NDArray[np.str_], y: FArr, order: FArr | None
) -> dict[str, tuple[int, FArr]]:
    out = {}
    for h in dict.fromkeys(strata.tolist()):
        m = strata == h
        lab = m & ~np.isnan(y)
        vals = y[lab]
        if order is not None:
            vals = vals[np.argsort(order[lab], kind="stable")]
        out[h] = (int(m.sum()), vals)
    return out


def stratified_rla(
    strata: ArrayLike,
    label: ArrayLike,
    order: ArrayLike | None = None,
    *,
    method: str = "uits",
    confidence: float = 0.95,
    sides: str = "upper",
) -> Estimate:
    """One-sided upper bound on the prevalence among the N judged transcripts (E1).

    Args:
        strata: stratum of every transcript.
        label: 0/1 human label, NaN where not drawn.
        order: labeling order (1, 2, ...) of the drawn transcripts, NaN elsewhere. The
            betting methods depend on the order within each stratum; ``None`` uses the
            array order.
        method: ``"fisher"``, ``"uits"`` or ``"betting-sidak"``.
    """
    if method not in RLA_METHODS:
        raise ValueError(f"method must be one of {RLA_METHODS}, got {method!r}")
    if sides != "upper":
        raise NotImplementedError("RLA methods give one-sided upper bounds only")
    alpha = tails(confidence, sides)[1]
    y = as_float_array(label, "label", allow_nan=True)
    check_binary(y, "label")
    s = np.asarray(strata).ravel().astype(str)
    o = None if order is None else np.asarray(order, dtype=float).ravel()
    seqs = _strata_sequences(s, y, o)
    N = y.size
    sampled = [h for h, (Nh, v) in seqs.items() if 0 < v.size < Nh]
    H = max(len(sampled), 1)

    if method == "betting-sidak":
        a_h = 1 - (1 - alpha) ** (1 / H)
        k_up = 0
        for Nh, v in seqs.values():
            k_up += Nh if v.size == 0 else betting_upper_count(v, Nh, a_h)
        binding: list[int] = []
    else:
        evidence = []
        for Nh, v in seqs.values():
            if method == "fisher":
                evidence.append(_fisher_evidence(int(v.sum()), v.size, Nh))
            else:
                tsm = StratumTSM(Nh)
                for val in v:
                    tsm.update(float(val))
                evidence.append(tsm.evidence())
        if method == "fisher":
            threshold = float(stats.chi2.isf(alpha, 2 * H)) / 2  # sum(-log p) scale
        else:
            threshold = math.log(1 / alpha)
        k_up, binding = _upper_from_evidence(evidence, threshold)

    ht = 0.0
    warnings = []
    for h, (Nh, v) in seqs.items():
        if v.size == 0:
            ht = math.nan
            warnings.append(f"stratum {h!r}: no labels; bounded by [0, {Nh}] positives")
        elif not math.isnan(ht):
            ht += Nh * v.mean()
    details = {"strata_sharing_alpha": float(len(sampled)), "upper_count": float(k_up)}
    for name, b in zip(seqs, binding, strict=False):
        details[f"binding_k[{name}]"] = float(b)
    return Estimate(
        f"stratified-{method}",
        ht / N,
        0.0,
        min(k_up / N, 1.0),
        confidence,
        n_total=N,
        n_labeled=int((~np.isnan(y)).sum()),
        details=details,
        warnings=tuple(warnings),
        sides=sides,
    )


# ----------------------------------------------------------------- adaptive design


def uits_greedy_draw(
    population: dict[str, FArr],
    budget: int,
    *,
    rng: np.random.Generator,
    confidence: float = 0.95,
    warmup: int = 2,
    refresh: int = 1,
) -> list[tuple[str, float, int]]:
    """Adaptive stratified draw with the greedy UCB selection of Spertus, Sridhar & Stark.

    Each stratum is a random permutation of its values (sampling without replacement).
    After ``warmup`` round-robin draws per stratum, every ``refresh`` draws the current
    upper bound K_U and the minimizing intersection null eta* (the allocation that binds
    "K >= K_U") are recomputed; the next draw comes from the stratum whose past TSM factors
    at eta* have the largest upper confidence bound mean(Z) + 2 sd(Z)/sqrt(T) (their
    "greedy" rule). The selection depends only on past draws, so the product of the
    stratum TSMs stays a test supermartingale for every intersection null.

    Returns the draws in order as (stratum, y, index of the item within its stratum).
    """
    alpha = tails(confidence, "upper")[1]
    names = [h for h in population if population[h].size > 0]
    perm = {h: rng.permutation(population[h].size) for h in names}
    tsm = {h: StratumTSM(int(population[h].size)) for h in names}
    drawn: list[tuple[str, float, int]] = []

    def take(h: str) -> None:
        i = int(perm[h][tsm[h].t])
        v = float(population[h][i])
        tsm[h].update(v)
        drawn.append((h, v, i))

    def available(h: str) -> bool:
        return tsm[h].t < tsm[h].N

    for _ in range(warmup):
        for h in names:
            if len(drawn) < budget and available(h):
                take(h)
    target: dict[str, int] = {}
    paths: dict[str, _ScalarPath] = {}
    step = 0
    while len(drawn) < budget:
        if step % refresh == 0 or not target:
            ev = [tsm[h].evidence() for h in names]
            _, alloc = _upper_from_evidence(ev, math.log(1 / alpha))
            new_target = dict(zip(names, alloc, strict=True))
            for h in names:
                if h not in paths or new_target[h] != target.get(h):
                    paths[h] = _ScalarPath(tsm[h].N, new_target[h], tsm[h].c)
                    for x in tsm[h].xs:
                        paths[h].update(x)
            target = new_target
        best, best_ucb = None, -math.inf
        for h in names:
            if not available(h):
                continue
            z = np.asarray(paths[h].z)
            ucb = (
                math.inf if z.size < 2 else float(z.mean() + 2 * z.std(ddof=1) / math.sqrt(z.size))
            )
            if ucb > best_ucb:
                best, best_ucb = h, ucb
        if best is None:
            break
        take(best)
        paths[best].update(tsm[best].xs[-1])
        step += 1
    return drawn
