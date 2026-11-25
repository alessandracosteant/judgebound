"""README header (docs/assets/header.svg): the wordmark as outlines (Instrument Serif, OFL)
and a row of transcripts, a few drawn. No text nodes, so it renders without fonts; colours
follow the reader's light or dark theme.

    uv run python scripts/make_readme_header.py
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parents[1]
FONT = ROOT / "assets/fonts/instrument-serif/InstrumentSerif-Regular.ttf"
OUT = ROOT / "docs/assets/header.svg"


def wordmark(text: str, size: float, x0: float, baseline: float) -> str:
    font = TTFont(FONT)
    gs, cmap = font.getGlyphSet(), font.getBestCmap()
    scale = size / font["head"].unitsPerEm
    x, out = x0, []
    for ch in text:
        name = cmap[ord(ch)]
        pen = SVGPathPen(gs)
        gs[name].draw(TransformPen(pen, (scale, 0, 0, -scale, x, baseline)))
        out.append(pen.getCommands())
        x += gs[name].width * scale
    return " ".join(out)


def main() -> None:
    w, h = 880, 170
    path = wordmark("judgebound", 64, 40, 88)
    rng = np.random.default_rng(20261125)
    cols, r, step = 86, 3.2, 9.6
    drawn = set(rng.choice(cols * 3, 10, replace=False).tolist())
    dots = []
    for i in range(cols * 3):
        cx, cy = 44 + (i % cols) * step, 122 + (i // cols) * step
        cls = "a" if i in drawn else "f"
        dots.append(f'<circle class="{cls}" cx="{cx:.1f}" cy="{cy:.1f}" r="{r}"/>')
    head = f'viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="judgebound"'
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" {head}>
<style>.w{{fill:#12161c}}.a{{fill:#0b66a8}}.f{{fill:#dce1e8}}
@media (prefers-color-scheme:dark){{.w{{fill:#e9ecef}}.a{{fill:#5ab4e5}}.f{{fill:#262d38}}}}</style>
<path class="w" d="{path}"/>
{"".join(dots)}
</svg>
"""
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(svg)


if __name__ == "__main__":
    main()
