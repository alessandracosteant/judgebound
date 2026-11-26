"""scripts/check_docs_numbers.py: every number in README.md, docs/report.md and the site's
static text is sourced; the site stays small, readable and in contrast."""

from __future__ import annotations

import importlib.util
import re
import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1]
spec = importlib.util.spec_from_file_location("audit", ROOT / "scripts" / "check_docs_numbers.py")
assert spec is not None and spec.loader is not None
audit = importlib.util.module_from_spec(spec)
sys.modules["audit"] = audit  # dataclasses need the module registered
spec.loader.exec_module(audit)


def test_every_number_in_readme_report_and_site_is_sourced() -> None:
    problems, uncovered = audit.check()
    assert problems == [], "\n".join(problems)
    assert uncovered == [], "\n".join(uncovered)


def _copy_docs(tmp_path: Path) -> None:
    (tmp_path / "docs").mkdir()
    (tmp_path / "site").mkdir()
    for f in ("README.md", "docs/report.md", "site/index.html"):
        shutil.copy(ROOT / f, tmp_path / f)


@pytest.mark.parametrize(
    "doc,old,new,token",
    [
        (
            "docs/report.md",
            "| first-phase failures | 839 |",
            "| first-phase failures | 838 |",
            "838",
        ),
        (
            "site/index.html",
            '<span class="big">7.18%</span>',
            '<span class="big">6.18%</span>',
            "6.18%",
        ),
    ],
)
def test_a_changed_number_is_caught(
    tmp_path: Path, doc: str, old: str, new: str, token: str
) -> None:
    _copy_docs(tmp_path)
    text = (tmp_path / doc).read_text(encoding="utf-8")
    assert old in text
    (tmp_path / doc).write_text(text.replace(old, new), encoding="utf-8")
    problems, uncovered = audit.check(tmp_path)
    assert problems and any(f"'{token}'" in u for u in uncovered)


def test_site_size_budget() -> None:
    """Everything the site ships except figures stays under 150 KB."""
    files = [f for f in (ROOT / "site").rglob("*") if f.is_file() and "figures" not in f.parts]
    assert sum(f.stat().st_size for f in files) < 150 * 1024


def _lum(hexcol: str) -> float:
    rgb = [int(hexcol[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    lin = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def _contrast(a: str, b: str) -> float:
    la, lb = sorted((_lum(a), _lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def test_wcag_aa_contrast_in_both_themes() -> None:
    css = (ROOT / "site" / "style.css").read_text()
    themes = re.findall(r"\{(--bg:#[0-9a-f]{6};[^}]*)\}", css)
    assert len(themes) == 3  # dark, light by system preference, light by toggle
    for t in themes:
        v = dict(re.findall(r"--(\w+):(#[0-9a-f]{3,6})", t))
        v = {k: c if len(c) == 7 else "#" + "".join(ch * 2 for ch in c[1:]) for k, c in v.items()}
        for fg in ("ink", "muted", "accent"):  # every text colour, on page and on cards
            for bg in ("bg", "surface"):
                assert _contrast(v[fg], v[bg]) >= 4.5, (fg, bg, t)


def test_site_data_and_figure_come_from_the_results() -> None:
    assert audit.site_data_matches() == []
    assert (ROOT / "site/figures/fig_main.png").read_bytes() == (
        ROOT / "docs/results/phase2/fig_main.png"
    ).read_bytes()


def test_old_hashes_resolve_through_the_provenance_table() -> None:
    rows = audit.commit_map()
    assert len(rows) >= 53 and all(len(h) == 40 for row in rows for h in row[1:])
    old, inter, new, _ = rows[0]
    assert audit.resolve_commit(old[:7]) == new[:7]
    assert audit.resolve_commit(inter[:7]) == new[:7]
    assert audit.provenance_problems() == []
