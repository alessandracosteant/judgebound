"""Closed-form numbers quoted in README/report (no simulation), so that every number
there comes from a file: naive p*, Jeffreys and CP zero-event thresholds, the
simultaneous-bound factor.

    uv run python scripts/derived_numbers.py     # writes docs/results/derived.json
"""

from __future__ import annotations

import json
import math
from pathlib import Path

from scipy import stats

OUT = Path("docs/results/derived.json")
GRID_SENS_SPEC = ((0.90, 0.98), (0.70, 0.95), (0.97, 0.995))


def p_star(sens: float, spec: float) -> float:
    """Prevalence above which the judge-positive rate is below the true rate."""
    return (1 - spec) / ((1 - spec) + (1 - sens))


def main() -> None:
    zero = {}
    for a in (0.05, 0.0125):
        j = float(stats.chi2.ppf(1 - a, 1) / 2)
        zero[str(a)] = {"jeffreys_np": j, "cp_np": math.log(1 / a), "max_failure": math.exp(-j)}
    out = {
        "naive_p_star": {f"{se}/{sp}": p_star(se, sp) for se, sp in GRID_SENS_SPEC},
        "naive_p_star_example_0.9/0.999": p_star(0.90, 0.999),
        "zero_event_thresholds": zero,
        "simultaneous_factor_alpha_0.05": {
            str(d): math.log(d / 0.05) / math.log(1 / 0.05) for d in (2, 3, 5)
        },
    }
    OUT.write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
