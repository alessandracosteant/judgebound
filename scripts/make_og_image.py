"""Open Graph / social preview image (1280 x 640 px) in the site's dark theme. No numbers.

    uv run python scripts/make_og_image.py
Writes site/figures/og.png (og:image) and docs/assets/social-preview.png (upload it in
GitHub: Settings → General → Social preview).
"""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import plot_theme  # noqa: E402

BG, INK, MUTED, FAINT, ACCENT = "#0e1116", "#e9ecef", "#a3acb8", "#262d38", "#5ab4e5"


def main() -> None:
    plot_theme.apply()
    fig = plt.figure(figsize=(12.8, 6.4), dpi=100, facecolor=BG)
    ax = fig.add_axes((0, 0, 1, 1))
    ax.set_xlim(0, 1280)
    ax.set_ylim(640, 0)
    ax.axis("off")
    ax.set_facecolor(BG)
    # the field of transcripts, a few drawn uniformly at random
    rng = np.random.default_rng(20261125)
    cols, rows, step, x0, y0 = 25, 26, 19.5, 760, 70
    total = cols * rows
    drawn = set(rng.choice(total, 44, replace=False).tolist())
    xs = x0 + (np.arange(total) % cols) * step
    ys = y0 + (np.arange(total) // cols) * step
    mask = np.array([i in drawn for i in range(total)])
    ax.scatter(xs[~mask], ys[~mask], s=34, color=FAINT, linewidths=0)
    ax.scatter(xs[mask], ys[mask], s=40, color=ACCENT, linewidths=0)
    ax.text(84, 250, "judgebound", fontfamily="Instrument Serif", fontsize=96, color=INK)
    ax.text(
        88,
        330,
        "Honest bounds for LLM-judge audits,\nfrom a few human labels.",
        fontfamily="Inter",
        fontsize=26,
        color=MUTED,
        linespacing=1.4,
        va="top",
    )
    ax.text(
        88,
        560,
        "Independent project, not affiliated with Anthropic.",
        fontfamily="Inter",
        fontsize=15,
        color=MUTED,
    )
    out = ROOT / "site/figures/og.png"
    fig.savefig(out, dpi=100, facecolor=BG)
    shutil.copy(out, ROOT / "docs/assets/social-preview.png")


if __name__ == "__main__":
    main()
