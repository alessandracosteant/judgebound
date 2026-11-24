"""Which transcripts to label: strata from judge-score bands, budget allocation, drawing.

Strata are bands of the judge's 1-10 score (no binarization), plus a ``missing`` stratum
for transcripts the judge refused to score: those still exist and can still show the
behavior, so they are sampled like any other stratum.

Allocations of a label budget across strata:

* ``proportional``: n_h proportional to N_h (every transcript has nearly the same chance).
  The CLI's ``uniform`` design is plain simple random sampling over all transcripts
  (one stratum), which is what Rogan-Gladen and PPI++ assume.
* ``neyman``: n_h proportional to N_h * sigma_h with sigma_h = sqrt(p_h (1 - p_h)), which
  minimizes the variance of the stratified mean (Neyman 1934).
* ``min-upper``: the allocation minimizing the *expected upper bound* that
  ``stratified_ht(interval="exact")`` will report, solved exactly by dynamic programming
  (the objective is a sum over strata). Variance is not what a safety audit reports; the
  upper bound is, and for rare events the two optima differ.

``neyman`` and ``min-upper`` give every non-empty stratum at least one label (when the
budget allows): a stratum without labels has no HT estimate and can only be bounded by
"all positive".

p_h are prior guesses (``default_prior`` uses the band midpoint rescaled to [0, 1]; pass
your own from a pilot). Priors only affect efficiency, never validity: whatever the
allocation, the drawn sample has known inclusion probabilities n_h / N_h and the
Horvitz-Thompson estimate is unbiased.
"""

from __future__ import annotations

import itertools
import json
import math
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any, cast

import numpy as np
import pandas as pd
from numpy.typing import ArrayLike, NDArray
from scipy import stats

from judgebound.estimators._core import tails
from judgebound.estimators.bounds import hypergeom_upper

__all__ = [
    "ALLOCATIONS",
    "DEFAULT_BANDS",
    "MISSING",
    "Band",
    "allocate",
    "assign_strata",
    "default_prior",
    "draw_sample",
    "expected_upper_count",
    "load_design",
    "parse_bands",
    "save_design",
]

DEFAULT_BANDS = "1|2-3|4-6|7-10"
MISSING = "missing"
ALLOCATIONS = ("proportional", "neyman", "min-upper")


@dataclass(frozen=True)
class Band:
    name: str
    lo: float
    hi: float


def parse_bands(spec: str) -> list[Band]:
    """Parse ``"1|2-3|4-6|7-10"`` into inclusive score bands."""
    bands = []
    for part in spec.split("|"):
        part = part.strip()
        lo_s, _, hi_s = part.partition("-")
        lo, hi = float(lo_s), float(hi_s or lo_s)
        if hi < lo:
            raise ValueError(f"band {part!r}: upper end below lower end")
        bands.append(Band(part, lo, hi))
    bands.sort(key=lambda b: b.lo)
    for a, b in itertools.pairwise(bands):
        if b.lo <= a.hi:
            raise ValueError(f"bands {a.name!r} and {b.name!r} overlap")
    return bands


def assign_strata(scores: ArrayLike, bands: list[Band]) -> NDArray[np.str_]:
    """Stratum name for each score; NaN (judge refusal / missing) -> ``"missing"``."""
    s = np.asarray(scores, dtype=float).ravel()
    out = np.full(s.size, MISSING, dtype=object)
    covered = np.isnan(s)
    for b in bands:
        m = (s >= b.lo) & (s <= b.hi)
        out[m] = b.name
        covered |= m
    if not covered.all():
        bad = np.unique(s[~covered])[:5]
        raise ValueError(f"scores {bad.tolist()} not covered by any band")
    return out.astype(str)


def default_prior(bands: list[Band]) -> dict[str, float]:
    """Heuristic prior p_h: the band's midpoint on the 1-10 scale rescaled to [0, 1].

    The missing stratum gets 0.5 (nothing is known about it).
    """
    prior = {b.name: ((b.lo + b.hi) / 2 - 1) / 9 for b in bands}
    prior[MISSING] = 0.5
    return prior


# ------------------------------------------------------------------ allocation


def _apportion(weights: dict[str, float], budget: int, caps: dict[str, int]) -> dict[str, int]:
    """Largest-remainder apportionment of ``budget`` proportional to weights, with caps."""
    n = {h: 0 for h in weights}
    remaining = budget
    active = {h for h in weights if caps[h] > 0}
    while remaining > 0 and active:
        tot = sum(weights[h] for h in active)
        if tot <= 0:
            share = {h: remaining / len(active) for h in active}
        else:
            share = {h: remaining * weights[h] / tot for h in active}
        capped = {h for h in active if n[h] + share[h] >= caps[h]}
        if capped:
            for h in capped:
                remaining -= caps[h] - n[h]
                n[h] = caps[h]
            active -= capped
            continue
        floors = {h: math.floor(share[h]) for h in active}
        for h in active:
            n[h] += floors[h]
        remaining -= sum(floors.values())
        order = sorted(active, key=lambda h: (share[h] - floors[h], caps[h]), reverse=True)
        for h in order[:remaining]:
            n[h] += 1
        remaining = 0
    return n


def expected_upper_count(N: int, K: float, n: int, alpha: float) -> float:
    """E[exact hypergeometric upper bound on K] when n of N are drawn and K are positive.

    Non-integer K (a prior guess p*N) is handled by linear interpolation between floor(K)
    and ceil(K). n = 0 gives N (nothing is known); n = N gives K (a census).
    """
    if not 0 <= n <= N:
        raise ValueError(f"need 0 <= n <= N, got n={n}, N={N}")
    K = min(max(K, 0.0), float(N))
    if n == 0:
        return float(N)
    if n == N:
        return K

    def at(k: int) -> float:
        xs = np.arange(max(0, n - (N - k)), min(k, n) + 1)
        pmf = stats.hypergeom.pmf(xs, N, k, n)
        keep = pmf > 1e-12  # the rest contributes at most N * 1e-12 per term
        ups = np.array([hypergeom_upper(int(x), n, N, alpha) for x in xs[keep]], dtype=float)
        return float((pmf[keep] * ups).sum())

    k0 = math.floor(K)
    frac = K - k0
    v0 = at(k0)
    return v0 if frac == 0 else (1 - frac) * v0 + frac * at(k0 + 1)


def allocate(
    N_h: Mapping[str, int],
    budget: int,
    *,
    method: str,
    prior: Mapping[str, float] | None = None,
    confidence: float = 0.95,
    sides: str = "upper",
) -> dict[str, int]:
    """Split ``budget`` labels across strata of sizes ``N_h``."""
    if method not in ALLOCATIONS:
        raise ValueError(f"method must be one of {ALLOCATIONS}, got {method!r}")
    sizes = {h: int(v) for h, v in N_h.items()}
    total = sum(sizes.values())
    if not 0 <= budget <= total:
        raise ValueError(f"budget {budget} not in [0, {total}] (the number of transcripts)")
    p = {h: min(max(float((prior or {}).get(h, 0.5)), 0.0), 1.0) for h in sizes}

    if method == "proportional":
        return _apportion({h: float(v) for h, v in sizes.items()}, budget, sizes)

    nonempty = [h for h in sizes if sizes[h] > 0]
    base = {h: 0 for h in sizes}
    if budget >= len(nonempty):
        for h in nonempty:
            base[h] = 1
    free = budget - sum(base.values())

    if method == "neyman":
        caps = {h: sizes[h] - base[h] for h in sizes}
        weights = {h: sizes[h] * math.sqrt(p[h] * (1 - p[h])) for h in sizes}
        extra = _apportion(weights, free, caps)
        return {h: base[h] + extra[h] for h in sizes}

    # min-upper: minimize sum_h E[U_h(n_h)] exactly (separable -> knapsack DP).
    # alpha is split over all non-empty strata (a fixed, slightly conservative proxy for
    # the estimator's split over sampled-but-not-censused strata).
    alpha = tails(confidence, sides)[1] / max(len(nonempty), 1)
    names = list(sizes)
    costs = []
    for h in names:
        top = min(sizes[h], base[h] + free)
        costs.append(
            [
                expected_upper_count(sizes[h], p[h] * sizes[h], k, alpha)
                if base[h] <= k <= top
                else math.inf
                for k in range(0, base[h] + free + 1)
            ]
        )
    # best[b] = (value, choice list) using first i strata and b extra labels
    no_choice: list[int] = []
    best: list[tuple[float, list[int]]] = [(0.0, no_choice)] + [(math.inf, no_choice)] * free
    for i, h in enumerate(names):
        new: list[tuple[float, list[int]]] = [(math.inf, no_choice)] * (free + 1)
        for b in range(free + 1):
            val, choice = best[b]
            if not math.isfinite(val):
                continue
            for e in range(0, free - b + 1):
                k = base[h] + e
                if k > sizes[h]:
                    break
                v = val + costs[i][k]
                if v < new[b + e][0] - 1e-12:
                    new[b + e] = (v, [*choice, k])
        best = new
    value, choice = best[free]
    if not math.isfinite(value):
        raise RuntimeError("min-upper allocation found no feasible solution")
    return dict(zip(names, choice, strict=True))


# ------------------------------------------------------------------ drawing


def draw_sample(transcripts: pd.DataFrame, n_h: Mapping[str, int], *, seed: int) -> pd.DataFrame:
    """Draw n_h transcripts uniformly without replacement in each stratum.

    ``transcripts`` needs one row per transcript with ``transcript_id`` and ``stratum``.
    Returns the sample in a shuffled labeling order (so the labeler cannot tell strata
    apart), with each row's stratum size, sample size and inclusion probability.
    """
    if not transcripts["transcript_id"].is_unique:
        raise ValueError("transcripts must have one row per transcript_id")
    rng = np.random.default_rng(seed)
    parts = []
    for h in sorted(n_h):
        ids = transcripts.loc[transcripts["stratum"] == h, "transcript_id"].to_numpy()
        k = int(n_h[h])
        if k > ids.size:
            raise ValueError(f"stratum {h!r}: asked for {k} labels but it has {ids.size}")
        if k == 0:
            continue
        pick = rng.choice(ids, size=k, replace=False)
        parts.append(
            pd.DataFrame(
                {
                    "transcript_id": pick,
                    "stratum": h,
                    "N_h": ids.size,
                    "n_h": k,
                    "inclusion_prob": k / ids.size,
                }
            )
        )
    if not parts:
        return cast(
            pd.DataFrame,
            pd.DataFrame(
                columns=["order", "transcript_id", "stratum", "N_h", "n_h", "inclusion_prob"]
            ),
        )
    out = pd.concat(parts, ignore_index=True)
    out = out.iloc[rng.permutation(len(out))].reset_index(drop=True)
    out.insert(0, "order", np.arange(1, len(out) + 1))
    return cast(pd.DataFrame, out)


def save_design(path: str | Path, sample: pd.DataFrame, meta: dict[str, Any]) -> None:
    """Write the sampling design (metadata + drawn sample) as JSON."""
    payload = {**meta, "sample": sample.to_dict(orient="records")}
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(payload, indent=2, default=str), encoding="utf-8")


def load_design(path: str | Path) -> tuple[dict[str, Any], pd.DataFrame]:
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    sample = pd.DataFrame(payload.pop("sample"))
    return cast(dict[str, Any], payload), sample
