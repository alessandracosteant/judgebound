"""EXPLORATORY, NOT PRE-REGISTERED: does stopping at the first U_t <= target save labels?

Setting: N = 865 transcripts, Y ~ Bernoulli(p = 1%) i.i.d. per replicate (estimand E1 =
K/N), labels drawn uniformly in random order. Sequential rule: time-uniform betting bound
U_t (``rla.betting_upper_path``, bets tuned for the budget n_max), stop at the first t
with U_t <= target, else at n_max. Reported: coverage at the stopping time, P(target
reached), E[n_stop], the 80% quantile of n_stop, against the fixed n at which the exact
hypergeometric bound reaches the target with probability 0.8 (computed exactly).

    uv run python scripts/early_stopping.py      # writes docs/results/early_stopping.*
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

from judgebound.estimators.bounds import hypergeom_upper
from judgebound.estimators.rla import betting_upper_path

N, P, ALPHA, R = 865, 0.01, 0.05, 1000
TARGETS = (0.03, 0.05)
BUDGETS = (200, 400, 865)
SEED = 20261126
OUT = Path("docs/results")


def p_fixed_reaches(n: int, target: float) -> float:
    """Exact P(U_hypergeom(n) <= target) with K ~ Bin(N, P)."""
    ks = np.arange(0, 60)
    wk = stats.binom.pmf(ks, N, P)
    xs = np.arange(0, min(n, 59) + 1)
    ok = np.array([hypergeom_upper(int(x), n, N, ALPHA) <= target * N for x in xs])
    tot = 0.0
    for k, w in zip(ks, wk, strict=True):
        px = stats.hypergeom.pmf(xs, N, k, n)
        tot += w * float(px[ok].sum())
    return tot


def fixed_n80(target: float) -> int:
    """Smallest n with P(U_hypergeom(n) <= target) >= 0.8 (linear scan: not monotone)."""
    return next(n for n in range(1, N + 1) if p_fixed_reaches(n, target) >= 0.8)


def simulate(n_max: int, rng: np.random.Generator) -> pd.DataFrame:
    rows = []
    for r in range(R):
        y = (rng.random(N) < P).astype(float)
        order = rng.permutation(N)[:n_max]
        path = betting_upper_path(y[order], N, ALPHA, n_max)
        K = int(y.sum())
        for target in TARGETS:
            hit = np.flatnonzero(path <= target * N)
            t = int(hit[0]) + 1 if hit.size else n_max
            rows.append(
                {
                    "n_max": n_max,
                    "target": target,
                    "rep": r,
                    "K": K,
                    "reached": bool(hit.size),
                    "n_stop": t,
                    "covers_at_stop": bool(path[t - 1] >= K),
                    "covers_whole_path": bool((path >= K).all()),
                }
            )
    return pd.DataFrame(rows)


def main() -> None:
    rng = np.random.default_rng(SEED)
    df = pd.concat([simulate(m, rng) for m in BUDGETS], ignore_index=True)
    summ = (
        df.groupby(["target", "n_max"])
        .agg(
            coverage_at_stop=("covers_at_stop", "mean"),
            coverage_whole_path=("covers_whole_path", "mean"),
            p_reached=("reached", "mean"),
            mean_n_stop=("n_stop", "mean"),
            q80_n_stop=("n_stop", lambda s: float(np.quantile(s, 0.8))),
        )
        .reset_index()
    )
    fixed = {t: fixed_n80(t) for t in TARGETS}
    summ["fixed_n_80pct_hypergeom"] = summ["target"].map(fixed)
    check = {
        str(t): [round(p_fixed_reaches(fixed[t] + d, t), 4) for d in (-1, 0, 1)] for t in TARGETS
    }
    OUT.mkdir(parents=True, exist_ok=True)
    summ.to_csv(OUT / "early_stopping.csv", index=False)
    (OUT / "early_stopping.json").write_text(
        json.dumps(
            {
                "label": "EXPLORATORY, NOT PRE-REGISTERED",
                "N": N,
                "p": P,
                "alpha": ALPHA,
                "R": R,
                "seed": SEED,
                "fixed_n_80pct": {str(k): v for k, v in fixed.items()},
                "p_reached_at_fixed_n_minus1_n_plus1": check,
                "summary": summ.to_dict(orient="records"),
            },
            indent=2,
        )
        + "\n"
    )
    print(summ.to_string(index=False))
    print(check)


if __name__ == "__main__":
    main()
