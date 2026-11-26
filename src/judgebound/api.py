"""Public Python API: ``plan``, ``suggest``, ``estimate`` (the CLI calls these).

from judgebound import plan, suggest, estimate

meta, sample = suggest(["logs/"], ["deception", "sycophancy"], budget=200)
# ... label the sample (judgebound label), then:
report = estimate(["logs/"], ["deception", "sycophancy"],
                  labels="labels/labels.jsonl", design="labels/design.json")
print("\\n".join(report.lines()))
"""

from __future__ import annotations

import datetime as _dt
import math
import subprocess
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, cast

import numpy as np
import pandas as pd

from judgebound import __version__
from judgebound.estimands import DESCRIPTION, METHODS, Estimand, default_estimand, methods_for
from judgebound.estimators import Estimate
from judgebound.estimators._core import tails
from judgebound.estimators.labels_only import cp_proven_up_to
from judgebound.io import attach_labels, load_inspect_logs, read_labels
from judgebound.methods import LabeledData, run_method
from judgebound.plan import plan
from judgebound.sampling import (
    DEFAULT_BANDS,
    allocate,
    assign_strata,
    default_prior,
    draw_sample,
    load_design,
    parse_bands,
)

__all__ = [
    "SCHEMA_VERSION",
    "DimensionResult",
    "Report",
    "balance_truncate",
    "design_dimensions",
    "estimate",
    "load",
    "parse_dimensions",
    "plan",
    "suggest",
]

SCHEMA_VERSION = "1"
BALANCE_OPTIONS = ("none", "truncate")
TRUNCATE_WARNING = (
    "--balance truncate kept the first {m} transcripts of every seed by epoch index "
    "({kept} of {total}); it does not correct for epochs missing for reasons related to "
    "the behavior (crashes, timeouts)"
)
# The single bound reported by --format line, per estimand and design (fixed in advance,
# never the smallest of several methods).
HEADLINE = {
    (Estimand.FINITE, "uniform"): "uniform-hypergeom",
    (Estimand.FINITE, "stratified"): "ht-bonferroni-exact",
    (Estimand.SEEDS, "uniform"): "uniform-cp",
    (Estimand.SUPER, "uniform"): "uniform-kish-cp",
}


def parse_dimensions(spec: str | Sequence[str]) -> list[str]:
    """``"a,b,c"`` or ``["a", "b"]`` -> unique dimension names, order kept."""
    items = spec.split(",") if isinstance(spec, str) else list(spec)
    dims = list(dict.fromkeys(d.strip() for d in items if d.strip()))
    if not dims:
        raise ValueError("no dimension given")
    return dims


def design_dimensions(meta: dict[str, Any]) -> list[str]:
    """Dimensions of a design file (older files have a single ``dimension``)."""
    if "dimensions" in meta:
        return [str(d) for d in meta["dimensions"]]
    return [str(meta["dimension"])]


def load(
    logs: Sequence[str | Path],
    dimensions: Sequence[str],
    *,
    cluster_key: str | None = None,
    model: str | None = None,
) -> pd.DataFrame:
    """Tidy judge table (one row per transcript and dimension) for one model."""
    df = load_inspect_logs(list(logs), dimensions=list(dimensions), cluster_key=cluster_key)
    for d in dimensions:
        if not (df["dimension"] == d).any():
            raise ValueError(f"no rows for dimension {d!r}")
    models = sorted(df["model"].unique())
    if model is not None:
        if model not in models:
            raise ValueError(f"model {model!r} not in logs; models: {models}")
        df = df[df["model"] == model]
    elif len(models) > 1:
        raise ValueError(f"logs contain several models {models}; pass model")
    return df.reset_index(drop=True)


def balance_truncate(df: pd.DataFrame) -> tuple[pd.DataFrame, int]:
    """Keep the first m_min transcripts of every seed, by (epoch, sample_id, transcript_id).

    The order uses only indices fixed before any outcome or score is seen, so given the
    seeds the kept transcripts are still i.i.d. draws of their seed and every seed keeps
    the same number m_min: the balanced design of docs/math.md §10.
    """
    t = df.drop_duplicates("transcript_id")[["transcript_id", "seed_id", "epoch", "sample_id"]]
    t = t.sort_values(["seed_id", "epoch", "sample_id", "transcript_id"], kind="stable")
    m_min = int(t.groupby("seed_id").size().min())
    rank = t.groupby("seed_id").cumcount()
    keep = set(t.loc[rank < m_min, "transcript_id"])
    return df[df["transcript_id"].isin(keep)].reset_index(drop=True), m_min


def _seed_sizes(df: pd.DataFrame) -> pd.Series:
    return cast(pd.Series, df.drop_duplicates("transcript_id").groupby("seed_id").size())


def suggest(
    logs: Sequence[str | Path],
    dimensions: str | Sequence[str],
    budget: int,
    *,
    allocation: str = "uniform",
    bands: str = DEFAULT_BANDS,
    prior: dict[str, float] | None = None,
    seed: int = 0,
    model: str | None = None,
    cluster_key: str | None = None,
    confidence: float = 0.95,
    balance: str = "none",
) -> tuple[dict[str, Any], pd.DataFrame]:
    """Draw the transcripts to label. Returns (design metadata, sample in labeling order).

    With several dimensions only ``allocation="uniform"`` is possible: one sample, read once,
    labeled on every dimension. A stratified design depends on one dimension's scores.
    """
    dims = parse_dimensions(dimensions)
    if balance not in BALANCE_OPTIONS:
        raise ValueError(f"balance must be one of {BALANCE_OPTIONS}")
    df = load(logs, dims, cluster_key=cluster_key, model=model)
    m_min = None
    if balance == "truncate":
        df, m_min = balance_truncate(df)
    trans = df.drop_duplicates("transcript_id").reset_index(drop=True)
    priors: dict[str, float] = {}
    if allocation == "uniform":
        strata = np.full(len(trans), "all")
        n_h = {"all": budget}
    elif allocation in ("neyman", "min-upper", "proportional"):
        if len(dims) > 1:
            raise ValueError(
                "a stratified design depends on one dimension's scores: with several "
                "dimensions use allocation 'uniform' (one sample), or one design per dimension"
            )
        band_list = parse_bands(bands)
        strata = assign_strata(
            trans["judge_score"].astype("float64").to_numpy(na_value=np.nan), band_list
        )
        N_h = {str(k): int(v) for k, v in pd.Series(strata).value_counts().items()}
        priors = {**default_prior(band_list), **(prior or {})}
        n_h = allocate(N_h, budget, method=allocation, prior=priors, confidence=confidence)
    else:
        raise ValueError("allocation must be uniform, neyman, min-upper or proportional")
    trans = trans.assign(stratum=strata)
    sample = draw_sample(trans[["transcript_id", "stratum"]], n_h, seed=seed)
    sample = sample.merge(
        trans[["transcript_id", "log_path", "sample_id", "epoch", "seed_id"]],
        on="transcript_id",
        how="left",
    )
    meta: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "judgebound_version": __version__,
        "created": _dt.datetime.now(_dt.UTC).isoformat(),
        "dimensions": dims,
        "model": str(trans["model"].iloc[0]),
        "allocation": allocation,
        "bands": None if allocation == "uniform" else bands,
        "prior": priors,
        "seed": seed,
        "budget": budget,
        "balance": balance,
        "m_min": m_min,
        "strata": {
            h: {"N_h": int((strata == h).sum()), "n_h": int(n_h.get(h, 0))}
            for h in sorted(set(strata.tolist()))
        },
        "population": trans[["transcript_id", "stratum"]].to_dict(orient="records"),
    }
    return meta, sample


# ------------------------------------------------------------------------------ estimate


@dataclass
class DimensionResult:
    dimension: str
    n_transcripts: int
    n_seeds: int
    missing: dict[str, int]
    design: str
    rows: list[tuple[str, Estimate]]
    headline: tuple[str, Estimate] | None = None


@dataclass
class Report:
    estimand: Estimand
    confidence: float
    confidence_per_dimension: float
    sides: str
    simultaneous: bool
    dimensions: list[DimensionResult]
    warnings: list[str] = field(default_factory=list)
    judgebound_version: str = __version__
    commit: str = "unknown"
    schema_version: str = SCHEMA_VERSION

    @property
    def simultaneous_factor(self) -> float:
        """ln(D/a)/ln(1/a): how much a zero-positive bound grows under Bonferroni."""
        a = tails(self.confidence, self.sides)[1]
        D = len(self.dimensions)
        return math.log(D / a) / math.log(1 / a)

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "judgebound_version": self.judgebound_version,
            "commit": self.commit,
            "estimand": self.estimand.value,
            "estimand_description": DESCRIPTION[self.estimand],
            "confidence": self.confidence,
            "confidence_per_dimension": self.confidence_per_dimension,
            "sides": self.sides,
            "simultaneous": self.simultaneous,
            "simultaneous_factor": self.simultaneous_factor if self.simultaneous else None,
            "warnings": list(self.warnings),
            "dimensions": [
                {
                    "dimension": r.dimension,
                    "n_transcripts": r.n_transcripts,
                    "n_seeds": r.n_seeds,
                    "missing": r.missing,
                    "design": r.design,
                    "headline": None
                    if r.headline is None
                    else {"label": r.headline[0], **r.headline[1].as_dict()},
                    "results": [{"label": lab, **e.as_dict()} for lab, e in r.rows],
                }
                for r in self.dimensions
            ],
        }

    def lines(self) -> list[str]:
        """One citable line per dimension (the headline bound, rounded outward)."""
        e_name = {Estimand.FINITE: "E1", Estimand.SEEDS: "E2", Estimand.SUPER: "E3"}
        level = f"{self.confidence:.0%}"
        kind = "one-sided" if self.sides == "upper" else "two-sided"
        simul = f" simultaneous over {len(self.dimensions)} dimensions" if self.simultaneous else ""
        out = []
        for r in self.dimensions:
            if r.headline is None:
                out.append(f"{r.dimension}: no bound (no human labels)")
                continue
            e = r.headline[1]
            up = math.ceil(1000 * e.upper - 1e-9) / 10
            what = (
                f"≤ {up:.1f}%"
                if self.sides == "upper"
                else f"in [{math.floor(1000 * e.lower + 1e-9) / 10:.1f}%, {up:.1f}%]"
            )
            out.append(
                f"{r.dimension} {what} ({kind} {level}{simul}, {e_name[self.estimand]}, "
                f"{e.n_labeled}/{r.n_transcripts} {r.design} human labels; "
                f"judgebound {self.judgebound_version}, {self.commit})"
            )
        return out


def _commit() -> str:
    here = str(Path(__file__).parent)
    try:
        rev = subprocess.run(
            ["git", "-C", here, "rev-parse", "--short", "HEAD"],
            capture_output=True,
            text=True,
            timeout=5,
            check=True,
        ).stdout.strip()
        dirty = subprocess.run(
            ["git", "-C", here, "status", "--porcelain", "--untracked-files=no"],
            capture_output=True,
            text=True,
            timeout=5,
            check=True,
        ).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return "no git commit"
    return rev + ("-dirty" if dirty else "") if rev else "no git commit"


def uniform_cp_guarantee(n_labeled: int, balanced: bool, confidence: float, sides: str) -> str:
    """Guarantee shown for uniform-cp (E2): proven up to U_CP(1; n) for equal seeds."""
    if not balanced:
        return "conjectured"
    x = cp_proven_up_to(n_labeled, confidence=confidence, sides=sides)
    return f"proven if true rate ≤ {100 * x:.2f}% (U_CP(1; n)); conjectured above"


def estimate(
    logs: Sequence[str | Path],
    dimensions: str | Sequence[str],
    *,
    labels: str | Path | None = None,
    design: str | Path | None = None,
    estimand: str | None = None,
    rg_threshold: float | None = None,
    model: str | None = None,
    cluster_key: str | None = None,
    confidence: float = 0.95,
    sides: str = "upper",
    simultaneous: bool = False,
    balance: str = "none",
) -> Report:
    """Every method that targets the estimand, per dimension.

    ``simultaneous``: Bonferroni over the D dimensions (each bound at alpha / D), so that
    all D bounds hold together with the stated confidence. Without it each bound is valid
    marginally: the uniform sample is independent of every score.
    """
    dims = parse_dimensions(dimensions)
    if balance not in BALANCE_OPTIONS:
        raise ValueError(f"balance must be one of {BALANCE_OPTIONS}")
    tails(confidence, sides)
    df_all = load(logs, dims, cluster_key=cluster_key, model=model)
    target = (
        Estimand(estimand) if estimand else default_estimand(str(df_all["cluster_source"].iloc[0]))
    )
    warnings: list[str] = []
    meta: dict[str, Any] | None = None
    sample: pd.DataFrame | None = None
    if design is not None:
        meta, sample = load_design(design)
        missing_dims = [d for d in dims if d not in design_dimensions(meta)]
        if missing_dims:
            warnings.append(f"design {design} was not drawn for {missing_dims}")
        pop = pd.DataFrame(meta["population"])
        df_all = df_all.merge(pop, on="transcript_id", how="inner")
        if meta.get("balance") == "truncate":
            balance = "truncate"
    if balance == "truncate" and target is Estimand.FINITE:
        raise ValueError(
            "--balance truncate is for E2/E3 only: the E1 methods are exact for any numbers "
            "of transcripts per seed, and truncating would change the population of N "
            "transcripts that E1 is about"
        )
    if balance == "truncate":
        total = int(df_all["transcript_id"].nunique())
        df_all, m_min = balance_truncate(df_all)
        warnings.append(
            TRUNCATE_WARNING.format(m=m_min, kept=df_all["transcript_id"].nunique(), total=total)
        )
    sizes = _seed_sizes(df_all)
    balanced = bool(sizes.nunique() == 1)
    if target is Estimand.SEEDS and not balanced:
        warnings.append(
            f"seeds have unequal numbers of transcripts ({sizes.min()} to {sizes.max()}): "
            "every E2 method here estimates the transcript-weighted mean sum_s m_s p_s / N, "
            "which differs from the mean seed rate by Cov(m_s, p_s) / mean(m_s); the proof "
            "for uniform-cp does not apply. --balance truncate keeps the first m_min "
            "transcripts of every seed."
        )
    D = len(dims)
    conf_d = 1 - (1 - confidence) / D if simultaneous else confidence
    lab_df = read_labels(labels) if labels is not None else None
    if lab_df is not None:
        lab_df = lab_df[lab_df["dimension"].isin(dims)].copy()
        unsure = lab_df["status"] == "?"
        if unsure.any():
            if sides != "upper":
                raise ValueError(
                    f"{int(unsure.sum())} labels are '?': a two-sided interval needs them "
                    "resolved (use --sides upper, where '?' counts as 1)"
                )
            lab_df.loc[unsure, "label"] = 1
            warnings.append(
                f"{int(unsure.sum())} labels marked '?' are counted as 1: upper bounds do not "
                "decrease in the number of positives, so they hold for any resolution"
            )
        unlabelable = lab_df["status"] == "missing"
        if unlabelable.any():
            if sides != "upper":
                raise ValueError(
                    f"{int(unlabelable.sum())} labels are missing: a two-sided interval needs "
                    "them resolved (use --sides upper, where missing counts as 1)"
                )
            lab_df.loc[unlabelable, "label"] = 1
            warnings.append(
                f"{int(unlabelable.sum())} labels recorded as missing are counted as 1, so the "
                "upper bounds hold whatever the reason they could not be labeled"
            )
    stratified = meta is not None and meta["allocation"] != "uniform"
    results = []
    for dim in dims:
        df = df_all[df_all["dimension"] == dim].reset_index(drop=True)
        if lab_df is not None:
            df = attach_labels(df, lab_df[lab_df["dimension"] == dim])
        else:
            df = df.assign(human_label=pd.array([pd.NA] * len(df), dtype="Int64"))
        if sample is not None:
            df = df.merge(sample[["transcript_id", "order"]], on="transcript_id", how="left")
        else:
            df = df.assign(order=np.nan)
        stratum = df["stratum"].to_numpy().astype(str) if stratified else None

        def data(threshold: float | None, df: pd.DataFrame = df, stratum: Any = stratum) -> Any:
            return LabeledData(
                judge_score=np.asarray(
                    df["judge_score"].astype("float64").to_numpy(na_value=np.nan), dtype=np.float64
                ),
                seed=df["seed_id"].to_numpy().astype(str),
                label=np.asarray(
                    df["human_label"].astype("float64").to_numpy(na_value=np.nan), dtype=np.float64
                ),
                order=np.asarray(df["order"].astype("float64").to_numpy(), dtype=np.float64),
                stratum=stratum,
                threshold=threshold,
            )

        rows: list[tuple[str, Estimate]] = []
        headline = None
        has_labels = bool(np.isfinite(data(None).label).any())
        design_kind = "stratified" if stratified else "uniform"
        for name in methods_for(target):
            info = METHODS[name]
            if info.design != "judge-only" and not has_labels:
                continue
            thresholds: list[float | None] = [rg_threshold]
            if name.startswith("rogan-gladen") and rg_threshold is not None:
                thresholds = [rg_threshold - 1, rg_threshold, rg_threshold + 1]
            for t in thresholds:
                est = run_method(name, data(t), confidence=conf_d, sides=sides)
                if est is None:
                    continue
                label = (
                    name
                    if t is None or not name.startswith(("rogan", "naive"))
                    else f"{name} (score>={t:g})"
                )
                guarantee = info.guarantee
                if name == "uniform-cp":
                    guarantee = uniform_cp_guarantee(est.n_labeled, balanced, conf_d, sides)
                rows.append((f"{label} [{guarantee}]", est))
                if HEADLINE.get((target, design_kind)) == name:
                    headline = (label, est)
        missing = df.loc[df["judge_score"].isna(), "judge_missing"].value_counts().to_dict()
        results.append(
            DimensionResult(
                dimension=dim,
                n_transcripts=len(df),
                n_seeds=int(df["seed_id"].nunique()),
                missing={str(k): int(v) for k, v in missing.items()},
                design=design_kind if has_labels else "none",
                rows=rows,
                headline=headline,
            )
        )
    return Report(
        estimand=target,
        confidence=confidence,
        confidence_per_dimension=conf_d,
        sides=sides,
        simultaneous=simultaneous,
        dimensions=results,
        warnings=warnings,
        commit=_commit(),
    )
