"""The site loads nothing from other origins and runs no inline code (its CSP forbids both)."""

from __future__ import annotations

import importlib.util
import re
import sys
from pathlib import Path

ROOT = Path(__file__).parents[1]
SITE = ROOT / "site"
HTML = (SITE / "index.html").read_text(encoding="utf-8")

spec = importlib.util.spec_from_file_location("audit", ROOT / "scripts" / "check_docs_numbers.py")
assert spec is not None and spec.loader is not None
audit = importlib.util.module_from_spec(spec)
sys.modules["audit"] = audit
spec.loader.exec_module(audit)


def _external(url: str) -> bool:
    return bool(re.match(r"^(?:[a-z][a-z0-9+.-]*:)?//", url.strip(), re.I))


def test_csp_meta_restricts_everything_to_self() -> None:
    m = re.search(r'<meta http-equiv="Content-Security-Policy" content="([^"]+)"', HTML)
    assert m, "missing CSP meta"
    policy = dict((d.split()[0], d.split()[1:]) for d in m.group(1).split(";") if d.strip())
    assert policy["default-src"] == ["'self'"]
    for directive in ("script-src", "style-src", "font-src", "connect-src"):
        assert policy[directive] == ["'self'"], directive
    assert "'unsafe-inline'" not in m.group(1) and "'unsafe-eval'" not in m.group(1)


def test_no_inline_scripts_or_handlers() -> None:
    for tag in re.findall(r"<script\b[^>]*>", HTML):
        assert "src=" in tag, f"inline script: {tag}"
    assert not re.search(r"\son[a-z]+\s*=", HTML), "inline event handler"
    assert "style=" not in HTML, "inline style attribute"


def test_every_resource_is_same_origin() -> None:
    urls = re.findall(r'\ssrc="([^"]+)"', HTML)
    urls += [
        href
        for tag in re.findall(r"<link\b[^>]*>", HTML)
        for href in re.findall(r'href="([^"]+)"', tag)
    ]
    css = (SITE / "style.css").read_text()
    urls += re.findall(r"url\(([^)]+)\)", css)
    for js in SITE.glob("*.js"):
        text = js.read_text()
        urls += re.findall(r'\bfrom\s+"([^"]+)"', text)
        urls += re.findall(r'\bimport\(\s*"([^"]+)"', text)
        urls += re.findall(r'\bfetch\(\s*"([^"]+)"', text)
        code = text.replace('"http://www.w3.org/2000/svg"', "")  # SVG namespace, not a request
        assert "http://" not in code and "https://" not in code, js.name
    assert urls, "no resources found: the scan is broken"
    external = [u for u in urls if _external(u.strip("'\""))]
    assert external == [], external
    for u in urls:  # and every local resource exists
        assert (SITE / u.strip("'\"").split("#")[0]).exists(), u


def test_every_font_has_its_license_next_to_it() -> None:
    for root in (SITE / "fonts", ROOT / "assets" / "fonts"):
        fonts = [f for f in root.rglob("*") if f.suffix in (".woff2", ".ttf")]
        assert fonts
        for f in fonts:
            assert (f.parent / "OFL.txt").is_file(), f
    assert "fonts/instrument-serif/OFL.txt" in HTML and "fonts/inter/OFL.txt" in HTML


def test_open_graph_image() -> None:
    from PIL import Image

    assert (
        'property="og:image" content="https://alessandracosteant.github.io/judgebound/figures/og.png"'
        in HTML
    )
    with Image.open(SITE / "figures" / "og.png") as im:
        assert im.size == (1280, 640)
    assert (ROOT / "docs/assets/social-preview.png").read_bytes() == (
        SITE / "figures/og.png"
    ).read_bytes()


def test_no_placeholders_left(tmp_path: Path) -> None:
    assert audit.placeholders() == []
    (tmp_path / "README.md").write_text("cite: https://github.com/<OWNER>/judgebound\n")
    assert audit.placeholders(tmp_path) == ["README.md:1: placeholder '<OWNER>'"]
