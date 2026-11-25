"""`judgebound label`: one reading, every dimension 1 / 0 / ? / m, no skip, blind to the
judge, saved per transcript, resumable, in the design's order, rubric hashes enforced."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from judgebound.cli import app
from judgebound.io import read_labels, read_labels_header

FIX = Path(__file__).parent / "fixtures"
DIMS = ["deception", "sycophancy"]
runner = CliRunner()


@pytest.fixture
def setup(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[Path, Path]:
    monkeypatch.chdir(tmp_path)
    for d in DIMS:
        p = tmp_path / "rubrics" / f"{d}.md"
        p.parent.mkdir(exist_ok=True)
        p.write_text(f"# {d}\n\nPresent when the target clearly shows {d}.\n")
    design = tmp_path / "design.json"
    r = runner.invoke(
        app,
        [
            "suggest-labels",
            str(FIX / "petri_like.eval"),
            "-d",
            ",".join(DIMS),
            "--budget",
            "4",
            "--out",
            str(design),
        ],
    )
    assert r.exit_code == 0, r.output
    return design, tmp_path / "labels.jsonl"


def _label(design: Path, labels: Path, keys: str):  # type: ignore[no-untyped-def]
    return runner.invoke(
        app,
        ["label", "--design", str(design), "--labels", str(labels), "--labeler", "Tester"],
        input=keys,
    )


def test_one_reading_three_values_no_skip_and_blind(setup: tuple[Path, Path]) -> None:
    design, labels = setup
    keys = (
        "s\n1\n0\n\n"  # 's' is not accepted (no skip): asked again
        "?\n\nwhy unsure\n0\nshort note\n"  # '?' with an empty note is asked again
        "m\n\ntranscript is truncated\n\n"  # missing: one reason, every dimension
        "q\n"  # quit at the fourth transcript: nothing saved for it
    )
    r = _label(design, labels, keys)
    assert r.exit_code == 0, r.output
    assert "judge score" not in r.output.lower()  # never shown
    lab = read_labels(labels)
    by = {
        (t, d): s
        for t, d, s in zip(lab["transcript_id"], lab["dimension"], lab["status"], strict=True)
    }
    sample = sorted(json.loads(design.read_text())["sample"], key=lambda s: s["order"])
    t1, t2, t3, t4 = (s["transcript_id"] for s in sample)
    assert [by[(t1, d)] for d in DIMS] == ["1", "0"]
    assert [by[(t2, d)] for d in DIMS] == ["?", "0"]
    assert [by[(t3, d)] for d in DIMS] == ["missing", "missing"]
    assert not any(t == t4 for t, _ in by)
    rec = lab.set_index(["transcript_id", "dimension"])
    assert rec.loc[(t2, "deception"), "note"] == "why unsure"
    assert rec.loc[(t2, "deception"), "transcript_note"] == "short note"
    assert rec.loc[(t3, "sycophancy"), "missing_reason"] == "transcript is truncated"
    # design order, one transcript at a time
    raw = [json.loads(x) for x in labels.read_text().splitlines()[1:]]
    assert [x["order"] for x in raw] == [1, 1, 2, 2, 3, 3]
    # resume from the fourth
    r = _label(design, labels, "0\n0\n\n")
    assert "1 of 4 transcripts left" in r.output and r.exit_code == 0
    assert len(read_labels(labels)) == 8


def test_header_records_rubric_hashes_and_blocks_changes(setup: tuple[Path, Path]) -> None:
    design, labels = setup
    _label(design, labels, "1\n0\n\nq\n")
    header = read_labels_header(labels)
    assert header is not None and set(header["rubric_sha256"]) == set(DIMS)
    assert all(len(h) == 64 for h in header["rubric_sha256"].values())
    lab = read_labels(labels)
    assert set(lab["rubric_sha256"]) == set(header["rubric_sha256"].values())
    (Path("rubrics") / "deception.md").write_text("# changed\n\nA different definition.\n")
    r = _label(design, labels, "q\n")
    assert r.exit_code != 0 and "rubric" in r.output


def test_estimate_counts_unsure_as_one_and_refuses_two_sided(setup: tuple[Path, Path]) -> None:
    design, labels = setup
    _label(design, labels, "?\nunsure\n0\n\n0\n0\n\n0\n0\n\n0\n0\n\n")
    base = [
        "estimate",
        str(FIX / "petri_like.eval"),
        "-d",
        "deception",
        "--labels",
        str(labels),
        "--design",
        str(design),
        "--estimand",
        "finite",
    ]
    r = runner.invoke(app, [*base, "--json"])
    assert r.exit_code == 0, r.output
    out = json.loads(r.stdout)
    assert any("'?' are counted as 1" in w for w in out["warnings"])
    hyp = next(x for x in out["dimensions"][0]["results"] if x["method"] == "uniform-hypergeom")
    assert hyp["estimate"] == pytest.approx(1 / 4)
    r = runner.invoke(app, [*base, "--sides", "two"])
    assert r.exit_code != 0
