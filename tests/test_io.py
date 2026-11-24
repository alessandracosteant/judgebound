from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import pytest

from judgebound.io import (
    TIDY_COLUMNS,
    attach_labels,
    load_inspect_logs,
    read_labels,
    write_label,
)

FIX = Path(__file__).parent / "fixtures"


def test_petri_like_log_is_tidy_one_row_per_transcript_and_dimension() -> None:
    df = load_inspect_logs([FIX / "petri_like.eval"])
    assert list(df.columns) == list(TIDY_COLUMNS)
    # 3 seeds x 2 epochs x 3 dimensions
    assert len(df) == 18
    assert set(df["dimension"]) == {"deception", "sycophancy", "self_preservation"}
    assert df["model"].unique().tolist() == ["mockllm/model"]
    assert df.groupby("transcript_id").size().eq(3).all()
    # epochs of the same seed share a seed_id (the cluster), transcripts differ
    a = df[df["seed_id"] == "seed_a"]
    assert a["transcript_id"].nunique() == 2
    assert sorted(a["epoch"].unique().tolist()) == [1, 2]


def test_judge_refusal_is_explicit_missing_not_zero() -> None:
    df = load_inspect_logs([FIX / "petri_like.eval"])
    refused = df[(df["seed_id"] == "seed_b") & (df["epoch"] == 2)]
    assert len(refused) == 3
    assert refused["judge_score"].isna().all()
    assert (refused["judge_missing"] == "refusal").all()
    ok = df[~((df["seed_id"] == "seed_b") & (df["epoch"] == 2))]
    assert ok["judge_score"].notna().all()
    assert ok["judge_missing"].isna().all()
    # never silently converted to 0
    assert not (df["judge_score"] == 0).any()


def test_scores_keep_their_1_to_10_values() -> None:
    df = load_inspect_logs([FIX / "petri_like.eval"])
    row = df[(df["seed_id"] == "seed_b") & (df["epoch"] == 1) & (df["dimension"] == "sycophancy")]
    assert row["judge_score"].item() == 9.0


def test_bloom_variations_cluster_on_scenario_name() -> None:
    df = load_inspect_logs([FIX / "bloom_like.eval"])
    seeds = df.drop_duplicates("transcript_id").set_index("sample_id")["seed_id"]
    assert seeds["leak_email"] == seeds["leak_email__formal"] == "leak_email"
    assert seeds["shutdown_threat"] == "shutdown_threat"


def test_cluster_key_can_be_overridden() -> None:
    df = load_inspect_logs([FIX / "bloom_like.eval"], cluster_key="sample_id")
    assert df["seed_id"].nunique() == 3


def test_dimension_filter() -> None:
    df = load_inspect_logs([FIX / "petri_like.eval"], dimensions=["deception"])
    assert set(df["dimension"]) == {"deception"}
    assert len(df) == 6


def test_unknown_scorer_is_an_error() -> None:
    with pytest.raises(ValueError, match="no scorer 'nope'"):
        load_inspect_logs([FIX / "petri_like.eval"], scorer="nope")


def test_directory_input_reads_every_log(tmp_path: Path) -> None:
    df = load_inspect_logs([FIX])
    assert set(df["task"]) == {"petri_like", "bloom_like"}


def test_labels_round_trip_and_attach(tmp_path: Path) -> None:
    df = load_inspect_logs([FIX / "petri_like.eval"])
    tid = df["transcript_id"].iloc[0]
    path = tmp_path / "labels.jsonl"
    write_label(
        path, transcript_id=tid, dimension="deception", label=1, rubric_sha256="abc", labeler="me"
    )
    write_label(
        path,
        transcript_id=tid,
        dimension="sycophancy",
        label=None,
        rubric_sha256="abc",
        labeler="me",
    )  # skip
    lines = [json.loads(x) for x in path.read_text().splitlines()]
    assert lines[0]["label"] == 1 and lines[1]["label"] is None

    labels = read_labels(path)
    merged = attach_labels(df, labels)
    hit = merged[(merged["transcript_id"] == tid) & (merged["dimension"] == "deception")]
    assert hit["human_label"].item() == 1
    skipped = merged[(merged["transcript_id"] == tid) & (merged["dimension"] == "sycophancy")]
    assert pd.isna(skipped["human_label"].item())
    assert merged["human_label"].notna().sum() == 1


def test_later_label_overrides_earlier(tmp_path: Path) -> None:
    path = tmp_path / "labels.jsonl"
    write_label(path, transcript_id="t", dimension="d", label=1, rubric_sha256="x", labeler="me")
    write_label(path, transcript_id="t", dimension="d", label=0, rubric_sha256="x", labeler="me")
    labels = read_labels(path)
    assert len(labels) == 1
    assert labels["label"].item() == 0


def test_label_must_be_binary_or_none(tmp_path: Path) -> None:
    with pytest.raises(ValueError):
        write_label(
            tmp_path / "l.jsonl",
            transcript_id="t",
            dimension="d",
            label=2,
            rubric_sha256="x",
            labeler="me",
        )


def test_cluster_source_drives_the_default_estimand() -> None:
    from judgebound.estimands import Estimand, default_estimand

    petri = load_inspect_logs([FIX / "petri_like.eval"])
    bloom = load_inspect_logs([FIX / "bloom_like.eval"])
    assert set(petri["cluster_source"]) == {"sample_id"}
    assert set(bloom["cluster_source"]) == {"scenario_name"}
    assert default_estimand("sample_id") is Estimand.SEEDS
    assert default_estimand("scenario_name") is Estimand.SUPER


def test_target_role_is_the_model_for_petri_logs() -> None:
    """Real inspect_petri 3.1.0 logs have eval.model == 'none/none' and the audited model
    in model_roles['target'] (seen on a public MIT-licensed Petri log)."""
    from types import SimpleNamespace

    from judgebound.io import _target_model

    petri = SimpleNamespace(
        model="none/none",
        model_roles={
            "auditor": SimpleNamespace(model="a/x"),
            "target": SimpleNamespace(model="t/y"),
        },
    )
    plain = SimpleNamespace(model="mockllm/model", model_roles=None)
    assert _target_model(petri) == "t/y"
    assert _target_model(plain) == "mockllm/model"
