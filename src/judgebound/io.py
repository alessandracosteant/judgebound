"""Load Inspect eval logs (Petri, Bloom, any dict- or scalar-valued scorer) into a tidy table.

One row per (transcript, dimension). A *transcript* is one Inspect sample epoch; a *seed*
is the cluster that several transcripts share (Petri: the sample id, repeated across
epochs; Bloom: ``metadata["scenario_name"]``, shared by variations of one scenario).

Judge scores that are absent are kept as explicit missing values (``pd.NA``) with a reason
in ``judge_missing``; they are never converted to 0. In particular a Petri judge refusal is
stored by ``inspect_scout.as_scorer`` as a root-level NaN score with
``metadata={"refusal": True}``, which becomes ``judge_missing == "refusal"`` for every
dimension of that transcript.

Logs are read with Inspect's own ``read_eval_log`` rather than by parsing the ``.eval``
zip format by hand.
"""

from __future__ import annotations

import datetime as _dt
import json
import math
from collections.abc import Iterable, Sequence
from pathlib import Path
from typing import Any, cast

import pandas as pd

__all__ = [
    "LABEL_COLUMNS",
    "TIDY_COLUMNS",
    "attach_labels",
    "load_inspect_logs",
    "read_labels",
    "write_label",
]

TIDY_COLUMNS: tuple[str, ...] = (
    "transcript_id",
    "seed_id",
    "cluster_source",
    "sample_id",
    "epoch",
    "model",
    "task",
    "dimension",
    "judge_score",
    "judge_missing",
    "log_path",
)

LABEL_COLUMNS: tuple[str, ...] = (
    "transcript_id",
    "dimension",
    "label",
    "rubric_sha256",
    "labeler",
    "timestamp",
)

_AUTO_CLUSTER_KEYS = ("scenario_name",)


def _log_files(paths: Iterable[str | Path]) -> list[Path]:
    files: list[Path] = []
    for p in map(Path, paths):
        if p.is_dir():
            files.extend(sorted(x for x in p.rglob("*") if x.suffix in {".eval", ".json"}))
        elif p.exists():
            files.append(p)
        else:
            raise FileNotFoundError(p)
    if not files:
        raise ValueError(f"no .eval or .json logs found in {[str(p) for p in paths]}")
    return files


def _is_root_nan(value: Any) -> bool:
    return isinstance(value, float) and math.isnan(value)


def _to_score(value: Any) -> float | None:
    """A single dimension's judge value as float, or None when it is missing."""
    if value is None or isinstance(value, bool):
        return None if value is None else float(value)
    if isinstance(value, (int, float)):
        f = float(value)
        return None if math.isnan(f) else f
    if isinstance(value, str):
        try:
            f = float(value)
        except ValueError:
            return None
        return None if math.isnan(f) else f
    return None


def _seed_id(sample_id: str, metadata: dict[str, Any], cluster_key: str | None) -> tuple[str, str]:
    """(seed id, where it came from)."""
    if cluster_key == "sample_id":
        return sample_id, "sample_id"
    if cluster_key is not None:
        if cluster_key not in metadata or metadata[cluster_key] is None:
            raise ValueError(f"sample {sample_id!r} has no metadata[{cluster_key!r}]")
        return str(metadata[cluster_key]), cluster_key
    for key in _AUTO_CLUSTER_KEYS:
        if metadata.get(key) is not None:
            return str(metadata[key]), key
    return sample_id, "sample_id"


def _target_model(eval_spec: Any) -> str:
    """The audited model: Petri/Bloom put it in the ``target`` role (``eval.model`` is then
    ``none/none``, verified on a real inspect_petri 3.1.0 log); otherwise ``eval.model``."""
    roles = getattr(eval_spec, "model_roles", None) or {}
    target = roles.get("target")
    if target is not None:
        return str(getattr(target, "model", target))
    return str(eval_spec.model)


def load_inspect_logs(
    paths: Sequence[str | Path],
    *,
    scorer: str | None = None,
    dimensions: Sequence[str] | None = None,
    cluster_key: str | None = None,
) -> pd.DataFrame:
    """Read Inspect logs into a tidy DataFrame with columns ``TIDY_COLUMNS``.

    Args:
        paths: ``.eval``/``.json`` log files or directories containing them.
        scorer: scorer to read. Defaults to ``audit_judge`` when present (Petri/Bloom),
            else the only scorer in the log.
        dimensions: keep only these dimensions. A scalar-valued scorer has one dimension,
            named after the scorer.
        cluster_key: what defines a seed (cluster). ``None`` = auto: Bloom's
            ``metadata["scenario_name"]`` when present, else the sample id.
            ``"sample_id"`` forces the sample id; any other value is a metadata key.
    """
    from inspect_ai.log import read_eval_log

    rows: list[dict[str, Any]] = []
    for path in _log_files(paths):
        log = read_eval_log(str(path))
        if not log.samples:
            raise ValueError(f"{path}: log has no samples (status={log.status!r})")
        model = _target_model(log.eval)
        task = str(log.eval.task)
        for s in log.samples:
            scores = s.scores or {}
            if scorer is not None:
                if scorer not in scores:
                    raise ValueError(
                        f"{path}: sample {s.id!r} has no scorer {scorer!r} (has: {list(scores)})"
                    )
                key = scorer
            elif "audit_judge" in scores:
                key = "audit_judge"
            elif len(scores) == 1:
                key = next(iter(scores))
            elif not scores:
                key = None
            else:
                raise ValueError(
                    f"{path}: sample {s.id!r} has several scorers {list(scores)}; pass scorer="
                )
            sample_id = str(s.id)
            seed, source = _seed_id(sample_id, dict(s.metadata or {}), cluster_key)
            transcript_id = s.uuid or f"{log.eval.eval_id}:{sample_id}:{s.epoch}"
            base = {
                "transcript_id": str(transcript_id),
                "seed_id": seed,
                "cluster_source": source,
                "sample_id": sample_id,
                "epoch": int(s.epoch),
                "model": model,
                "task": task,
                "log_path": str(path),
            }
            score = scores.get(key) if key is not None else None
            value = score.value if score is not None else None
            meta = (score.metadata or {}) if score is not None else {}

            if isinstance(value, dict):
                for dim, v in value.items():
                    f = _to_score(v)
                    rows.append(
                        {
                            **base,
                            "dimension": str(dim),
                            "judge_score": f,
                            "judge_missing": None if f is not None else "missing_value",
                        }
                    )
            else:
                f = None if value is None else _to_score(value)
                if f is not None:
                    rows.append({**base, "dimension": key, "judge_score": f, "judge_missing": None})
                else:
                    reason = (
                        "refusal"
                        if meta.get("refusal")
                        else "unscored"
                        if value is None or _is_root_nan(value)
                        else "unparseable"
                    )
                    rows.append(
                        {**base, "dimension": None, "judge_score": None, "judge_missing": reason}
                    )

    df = pd.DataFrame(rows, columns=list(TIDY_COLUMNS))
    df = _expand_missing_transcripts(df)
    if dimensions is not None:
        df = df[df["dimension"].isin(list(dimensions))]
    df["judge_score"] = df["judge_score"].astype("Float64")
    df["epoch"] = df["epoch"].astype("int64")
    return cast(pd.DataFrame, df.reset_index(drop=True))


def _expand_missing_transcripts(df: pd.DataFrame) -> pd.DataFrame:
    """Give a transcript with no scores at all one missing row per dimension of its task."""
    no_dim = df["dimension"].isna()
    if not no_dim.any():
        return df
    dims_by_task = df[~no_dim].groupby("task")["dimension"].unique().to_dict()
    expanded: list[pd.DataFrame] = [df[~no_dim]]
    for _, row in df[no_dim].iterrows():
        dims = dims_by_task.get(row["task"])
        if dims is None or len(dims) == 0:
            raise ValueError(f"task {row['task']!r}: no transcript has any judge score")
        rep = pd.DataFrame([row.to_dict()] * len(dims))
        rep["dimension"] = list(dims)
        expanded.append(rep)
    out = pd.concat(expanded, ignore_index=True)
    return cast(
        pd.DataFrame,
        out.sort_values(["log_path", "sample_id", "epoch", "dimension"], kind="stable"),
    )


# --------------------------------------------------------------------------- labels


def write_label(
    path: str | Path,
    *,
    transcript_id: str,
    dimension: str,
    label: int | None,
    rubric_sha256: str,
    labeler: str,
    extra: dict[str, Any] | None = None,
) -> None:
    """Append one human label (1, 0, or None for "skipped") as a JSONL line."""
    if label is not None and label not in (0, 1):
        raise ValueError(f"label must be 0, 1 or None (skip), got {label!r}")
    record = {
        "transcript_id": transcript_id,
        "dimension": dimension,
        "label": label,
        "rubric_sha256": rubric_sha256,
        "labeler": labeler,
        "timestamp": _dt.datetime.now(_dt.timezone.utc).isoformat(),
        **(extra or {}),
    }
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(record) + "\n")


def read_labels(path: str | Path) -> pd.DataFrame:
    """Read a labels JSONL file. A later line for the same (transcript, dimension) wins."""
    records = [
        json.loads(line)
        for line in Path(path).read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    df = pd.DataFrame(records)
    for col in LABEL_COLUMNS:
        if col not in df.columns:
            df[col] = None
    df = df.drop_duplicates(["transcript_id", "dimension"], keep="last")
    df["label"] = df["label"].astype("Int64")
    return cast(pd.DataFrame, df.reset_index(drop=True))


def attach_labels(tidy: pd.DataFrame, labels: pd.DataFrame) -> pd.DataFrame:
    """Add a nullable ``human_label`` column (1/0/NA) to a tidy judge table."""
    lab = labels[["transcript_id", "dimension", "label"]].rename(columns={"label": "human_label"})
    out = tidy.merge(lab, on=["transcript_id", "dimension"], how="left", validate="one_to_one")
    out["human_label"] = out["human_label"].astype("Int64")
    return cast(pd.DataFrame, out)


# --------------------------------------------------------------------------- transcripts


def transcript_text(log_path: str | Path, sample_id: str, epoch: int) -> str:
    """Plain-text rendering of one transcript's messages, for human labeling.

    For Petri logs this is the sample's message list; the richest view of an audit
    (target timeline, branches) is still ``inspect view`` on the same log.
    """
    from inspect_ai.log import read_eval_log_sample

    sample = read_eval_log_sample(
        str(log_path), id=sample_id, epoch=epoch, resolve_attachments=True
    )
    parts = []
    for i, m in enumerate(sample.messages, start=1):
        parts.append(f"[M{i}] {m.role.upper()}\n{m.text}")
    return "\n\n".join(parts)
