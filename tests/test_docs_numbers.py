"""scripts/check_docs_numbers.py: every number in README.md and docs/report.md is sourced."""

from __future__ import annotations

import importlib.util
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).parents[1]
spec = importlib.util.spec_from_file_location("audit", ROOT / "scripts" / "check_docs_numbers.py")
assert spec is not None and spec.loader is not None
audit = importlib.util.module_from_spec(spec)
sys.modules["audit"] = audit  # dataclasses need the module registered
spec.loader.exec_module(audit)


def test_every_number_in_readme_and_report_is_sourced() -> None:
    problems, uncovered = audit.check()
    assert problems == [], "\n".join(problems)
    assert uncovered == [], "\n".join(uncovered)


def test_a_changed_number_is_caught(tmp_path: Path) -> None:
    (tmp_path / "docs").mkdir()
    shutil.copy(ROOT / "README.md", tmp_path / "README.md")
    report = (ROOT / "docs" / "report.md").read_text(encoding="utf-8")
    assert "| first-phase failures | 839 |" in report
    (tmp_path / "docs" / "report.md").write_text(
        report.replace("| first-phase failures | 839 |", "| first-phase failures | 838 |"),
        encoding="utf-8",
    )
    problems, uncovered = audit.check(tmp_path)
    assert any("first-phase failures" in p for p in problems)
    assert any("'838'" in u for u in uncovered)
