"""Subset the two OFL fonts used by the site and the figures (run once; outputs committed).

Sources (SIL Open Font License 1.1, no Reserved Font Name), from github.com/google/fonts:
  ofl/instrumentserif/InstrumentSerif-Regular.ttf, InstrumentSerif-Italic.ttf
  ofl/inter/Inter[opsz,wght].ttf

    uv run --with brotli python scripts/make_fonts.py <dir with the source .ttf files>

Writes site/fonts/*.woff2 (web) and assets/fonts/*.ttf (matplotlib), plus the licenses.
"""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

ROOT = Path(__file__).resolve().parents[1]
WEB, MPL = ROOT / "site/fonts", ROOT / "assets/fonts"
UNICODES = (
    "U+0020-007E,U+00A0-00FF,U+0131,U+0160-0161,U+0304,U+03B1-03C9,U+2009,U+2013-2014,U+2018-201D,"
    "U+2022,U+2026,U+2032,U+2081,U+2190-2193,U+2211,U+2212,U+221A,U+2248,U+2264-2265"
)


DIGITS = "U+0020,U+0025,U+002B-002E,U+0030-0039,U+2009,U+2212,U+2248,U+2264-2265"


def _subset(font: TTFont, out: Path, flavor: str | None, unicodes: str = UNICODES) -> None:
    opts = subset.Options()
    opts.layout_features = ["kern", "liga", "tnum", "lnum", "case", "ss01"]
    opts.flavor = flavor
    opts.name_IDs = ["*"]
    opts.notdef_outline = True
    s = subset.Subsetter(opts)
    s.populate(unicodes=subset.parse_unicodes(unicodes))
    s.subset(font)
    font.flavor = flavor
    out.parent.mkdir(parents=True, exist_ok=True)
    font.save(out)


def main() -> None:
    src = Path(sys.argv[1])
    for style in ("Regular", "Italic"):
        f = src / f"InstrumentSerif-{style}.ttf"
        # the italic is used only for the large figures (digits and signs)
        uni = UNICODES if style == "Regular" else DIGITS
        _subset(TTFont(f), WEB / "instrument-serif" / f"{style.lower()}.woff2", "woff2", uni)
        if style == "Regular":
            _subset(TTFont(f), MPL / "instrument-serif" / "InstrumentSerif-Regular.ttf", None)
    # subset the variable font first (instancing first breaks the subsetter on Inter)
    tmp = WEB / "_inter_subset.ttf"
    _subset(TTFont(src / "Inter[opsz,wght].ttf"), tmp, None)
    web = instancer.instantiateVariableFont(TTFont(tmp), {"opsz": 14, "wght": (400, 650)})
    web.flavor = "woff2"
    (WEB / "inter").mkdir(parents=True, exist_ok=True)
    web.save(WEB / "inter" / "inter-var.woff2")
    (MPL / "inter").mkdir(parents=True, exist_ok=True)
    for w, name in ((400, "Regular"), (600, "SemiBold")):
        static = instancer.instantiateVariableFont(TTFont(tmp), {"opsz": 14, "wght": w})
        static.save(MPL / "inter" / f"Inter-{name}.ttf")
    tmp.unlink()
    # every font folder carries its own license
    for lic, folder in (("OFL.txt", "instrument-serif"), ("OFL-inter.txt", "inter")):
        for d in (WEB, MPL):
            shutil.copy(src / lic, d / folder / "OFL.txt")


if __name__ == "__main__":
    main()
