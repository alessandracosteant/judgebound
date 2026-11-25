"""Shared visual theme for the matplotlib figures and the site (site/style.css uses the
same palette). Colour-blind safe: the designs differ by line style and marker, not only
by hue; a single accent colour marks the uniform design."""

from __future__ import annotations

from pathlib import Path

import matplotlib as mpl
from matplotlib import font_manager

FONTS = Path(__file__).resolve().parents[1] / "assets" / "fonts"

# light theme of the site
SURFACE = "#f6f7f9"
INK = "#12161c"
MUTED = "#525c6a"
GRID = "#dce1e8"
ACCENT = "#0b66a8"

# (colour, marker, label) and line style per design
DESIGN_STYLE = {
    "uniform": (ACCENT, "o", "uniform"),
    "neyman": (INK, "s", "Neyman"),
    "min-upper": (MUTED, "^", "min-upper"),
    "uits-greedy": ("#8a93a0", "D", "UI-TS greedy"),
}
LINESTYLE = {"uniform": "-", "neyman": "--", "min-upper": ":", "uits-greedy": "-."}


def apply() -> None:
    """Register the OFL fonts shipped in assets/fonts and set the rcParams."""
    for f in FONTS.rglob("*.ttf"):
        font_manager.fontManager.addfont(str(f))
    mpl.rcParams.update(
        {
            "font.family": "Inter",
            "font.size": 9,
            "axes.titleweight": "semibold",
            "figure.facecolor": SURFACE,
            "axes.facecolor": SURFACE,
            "savefig.facecolor": SURFACE,
            "text.color": INK,
            "axes.labelcolor": INK,
            "xtick.color": MUTED,
            "ytick.color": MUTED,
            "axes.edgecolor": GRID,
        }
    )
