"""Command line interface.

``judgebound plan | suggest-labels | label | estimate | compare | power``.
"""

from __future__ import annotations

import datetime as _dt
import hashlib
import json
import math
from dataclasses import replace
from pathlib import Path
from typing import Annotated, Any, cast

import numpy as np
import pandas as pd
import typer

from judgebound import __version__
from judgebound.compare import compare_models, seeds_needed
from judgebound.estimands import DESCRIPTION, METHODS, Estimand, default_estimand, methods_for
from judgebound.estimators import Estimate
from judgebound.estimators.labels_only import cp_proven_up_to
from judgebound.io import (
    attach_labels,
    load_inspect_logs,
    read_labels,
    transcript_text,
    write_label,
)
from judgebound.methods import LabeledData, run_method
from judgebound.plan import RECOMMENDED
from judgebound.plan import plan as make_plan
from judgebound.sampling import (
    DEFAULT_BANDS,
    allocate,
    assign_strata,
    default_prior,
    draw_sample,
    load_design,
    parse_bands,
    save_design,
)

app = typer.Typer(
    add_completion=False,
    no_args_is_help=True,
    help="Finite-sample bounds for LLM-judge behavior rates. "
    "Independent project, not affiliated with Anthropic.",
)

Logs = Annotated[list[Path], typer.Argument(help="Inspect .eval/.json logs or directories.")]
Dimension = Annotated[str, typer.Option("--dimension", "-d", help="Judge dimension.")]
Confidence = Annotated[float, typer.Option(help="Confidence level.")]
SidesOpt = Annotated[
    str, typer.Option("--sides", help="'upper' (one-sided upper bound, default) or 'two'.")
]
ClusterKey = Annotated[
    str | None,
    typer.Option(help="What defines a seed: 'sample_id' or a metadata key (default: auto)."),
]
TEMPLATE_MARKER = "<!-- judgebound:template -->"


def _pct(x: float) -> str:
    return "  n/a " if x is None or (isinstance(x, float) and math.isnan(x)) else f"{100 * x:6.2f}%"


def _one_model(df: pd.DataFrame, model: str | None) -> pd.DataFrame:
    models = sorted(df["model"].unique())
    if model is not None:
        if model not in models:
            raise typer.BadParameter(f"model {model!r} not in logs; models: {models}")
        return cast(pd.DataFrame, df[df["model"] == model])
    if len(models) > 1:
        raise typer.BadParameter(f"logs contain several models {models}; pass --model")
    return df


def _load(
    logs: list[Path], dimension: str, cluster_key: str | None, model: str | None
) -> pd.DataFrame:
    df = load_inspect_logs(logs, dimensions=[dimension], cluster_key=cluster_key)
    if df.empty:
        raise typer.BadParameter(f"no rows for dimension {dimension!r}")
    return cast(pd.DataFrame, _one_model(df, model).reset_index(drop=True))


def _print_estimates(rows: list[tuple[str, Estimate]], as_json: bool) -> None:
    if as_json:
        typer.echo(
            json.dumps([{"label": lab, **e.as_dict()} for lab, e in rows], indent=2, default=float)
        )
        return
    width = max([44, *(len(lab) for lab, _ in rows)])
    typer.echo(f"{'method':{width}s} {'estimate':>9s} {'lower':>9s} {'upper':>9s}  n_lab")
    for lab, e in rows:
        typer.echo(
            f"{lab:{width}s} {_pct(e.estimate):>9s} {_pct(e.lower):>9s} {_pct(e.upper):>9s}"
            f"  {e.n_labeled}"
        )
        for w in e.warnings:
            typer.echo(f"{'':4s}! {w}")


# --------------------------------------------------------------------------- plan


@app.command()
def plan(
    p: Annotated[float, typer.Option(help="Guessed true prevalence.")],
    sens: Annotated[float, typer.Option(help="Judge sensitivity at your threshold.")],
    spec: Annotated[float, typer.Option(help="Judge specificity at your threshold.")],
    n: Annotated[int, typer.Option("--n", help="Number of judged transcripts N.")],
    seeds: Annotated[int, typer.Option(help="Number of seeds (clusters).")],
    budget: Annotated[int, typer.Option(help="Transcripts you can label.")],
    target: Annotated[float | None, typer.Option(help="Target upper bound (proportion).")] = None,
    icc: Annotated[float, typer.Option(help="Intra-seed correlation (superpopulation).")] = 0.0,
    confidence: Confidence = 0.95,
    sides: SidesOpt = "upper",
    as_json: Annotated[bool, typer.Option("--json")] = False,
) -> None:
    """Expected upper bound after labeling BUDGET transcripts, per labeling design."""
    try:
        res = make_plan(
            p=p,
            sens=sens,
            spec=spec,
            N=n,
            n_seeds=seeds,
            budget=budget,
            confidence=confidence,
            icc=icc,
            target=target,
            sides=sides,
        )
    except ValueError as exc:
        raise typer.BadParameter(str(exc)) from exc
    if as_json:
        typer.echo(
            json.dumps(
                {
                    "inputs": {
                        "p": p,
                        "sens": sens,
                        "spec": spec,
                        "N": n,
                        "seeds": seeds,
                        "budget": budget,
                        "target": target,
                        "icc": icc,
                        "confidence": confidence,
                        "sides": sides,
                    },
                    "judge_positive_rate": res.judge_positive_rate,
                    "recommended": RECOMMENDED,
                    "designs": [d.__dict__ for d in res.designs],
                },
                indent=2,
            )
        )
        return
    typer.echo(
        f"judge-positive rate expected: {_pct(res.judge_positive_rate)} "
        f"(true {_pct(p)}); "
        + (
            f"upper = one-sided {confidence:.0%} bound"
            if sides == "upper"
            else f"upper = end of a two-sided {confidence:.0%} interval"
        )
    )
    head = f"{'design':26s} {'E[upper]':>9s}  allocation"
    if target is not None:
        head += f"   labels for upper <= {100 * target:.2g}%"
    typer.echo(head)
    for d in res.designs:
        line = f"{d.name:26s} {_pct(d.expected_upper):>9s}  {d.allocation}"
        if target is not None:
            line += f"   {d.labels_needed if d.labels_needed is not None else 'unreachable'}"
        typer.echo(line)
        typer.echo(f"{'':28s}{d.note}")
    typer.echo(
        "Recommended: uniform. Stratified rows are idealized: two strata and the sens/spec "
        "you entered,\nwhich are unknown before labeling. Real score bands census more "
        "transcripts (refusals, low\nbands), so stratification needs more labels than "
        "shown (docs/report.md §8)."
    )


# --------------------------------------------------------------------------- suggest


def _parse_prior(spec: str | None) -> dict[str, float] | None:
    if not spec:
        return None
    out = {}
    for part in spec.split(","):
        k, _, v = part.partition(":")
        out[k.strip()] = float(v)
    return out


@app.command("suggest-labels")
def suggest_labels(
    logs: Logs,
    dimension: Dimension,
    budget: Annotated[int, typer.Option(help="How many transcripts you will label.")],
    allocation: Annotated[
        str, typer.Option(help="uniform (recommended) | neyman | min-upper")
    ] = "uniform",
    bands: Annotated[str, typer.Option(help="Judge-score bands = strata.")] = DEFAULT_BANDS,
    prior: Annotated[
        str | None, typer.Option(help="Prior rate per stratum, e.g. '1:0.002,7-10:0.6'.")
    ] = None,
    seed: Annotated[int, typer.Option(help="Random seed of the draw (recorded).")] = 0,
    out: Annotated[Path | None, typer.Option(help="Design file to write.")] = None,
    model: Annotated[str | None, typer.Option()] = None,
    cluster_key: ClusterKey = None,
    confidence: Confidence = 0.95,
) -> None:
    """Choose which transcripts to label, with known inclusion probabilities."""
    df = _load(logs, dimension, cluster_key, model)
    if allocation == "uniform":
        strata = np.full(len(df), "all")
        n_h = {"all": budget}
        priors: dict[str, float] = {}
    elif allocation in ("neyman", "min-upper", "proportional"):
        band_list = parse_bands(bands)
        strata = assign_strata(
            df["judge_score"].astype("float64").to_numpy(na_value=np.nan), band_list
        )
        N_h = pd.Series(strata).value_counts().to_dict()
        priors = {**default_prior(band_list), **(_parse_prior(prior) or {})}
        try:
            n_h = allocate(N_h, budget, method=allocation, prior=priors, confidence=confidence)
        except ValueError as exc:
            raise typer.BadParameter(str(exc)) from exc
    else:
        raise typer.BadParameter("allocation must be uniform, neyman, min-upper or proportional")
    df = df.assign(stratum=strata)
    sample = draw_sample(df[["transcript_id", "stratum"]], n_h, seed=seed)
    sample = sample.merge(
        df[["transcript_id", "log_path", "sample_id", "epoch", "seed_id"]],
        on="transcript_id",
        how="left",
    )
    out = out or Path("labels") / f"design-{dimension}.json"
    meta = {
        "judgebound_version": __version__,
        "created": _dt.datetime.now(_dt.timezone.utc).isoformat(),
        "dimension": dimension,
        "model": str(df["model"].iloc[0]),
        "allocation": allocation,
        "bands": None if allocation == "uniform" else bands,
        "prior": priors,
        "seed": seed,
        "budget": budget,
        "strata": {
            h: {"N_h": int((strata == h).sum()), "n_h": int(n_h.get(h, 0))}
            for h in sorted(set(strata.tolist()))
        },
        "population": df[["transcript_id", "stratum"]].to_dict(orient="records"),
    }
    save_design(out, sample, meta)
    typer.echo(f"{len(sample)} transcripts to label, written to {out}")
    for h, v in meta["strata"].items():
        typer.echo(f"  stratum {h:8s} N_h={v['N_h']:5d}  n_h={v['n_h']:4d}")


# --------------------------------------------------------------------------- label


def _rubric(dimension: str, rubric: Path | None) -> tuple[Path, str]:
    path = rubric or Path("rubrics") / f"{dimension}.md"
    if not path.exists():
        raise typer.BadParameter(
            f"write the rubric for {dimension!r} in {path} before labeling "
            "(start from rubrics/TEMPLATE.md): labels are only meaningful against a "
            "fixed, written definition"
        )
    text = path.read_text(encoding="utf-8")
    if TEMPLATE_MARKER in text or not text.strip():
        raise typer.BadParameter(f"{path} is still the template; fill it in first")
    return path, hashlib.sha256(text.encode("utf-8")).hexdigest()


@app.command()
def label(
    design: Annotated[Path, typer.Option(help="Design file from suggest-labels.")],
    labels: Annotated[Path, typer.Option(help="JSONL file to append labels to.")],
    labeler: Annotated[str, typer.Option(help="Your name or handle (stored with labels).")],
    rubric: Annotated[Path | None, typer.Option(help="Default: rubrics/<dimension>.md")] = None,
    show_judge: Annotated[
        bool, typer.Option(help="Show the judge score (off: avoids anchoring).")
    ] = False,
) -> None:
    """Label the drawn transcripts in order: y = behavior present, n = absent, s = skip."""
    meta, sample = load_design(design)
    dimension = str(meta["dimension"])
    rpath, digest = _rubric(dimension, rubric)
    done: set[str] = set()
    if labels.exists():
        done = set(read_labels(labels).query("dimension == @dimension")["transcript_id"])
    todo = sample[~sample["transcript_id"].isin(done)].sort_values("order")
    typer.echo(
        f"dimension {dimension!r}, rubric {rpath} (sha256 {digest[:12]}), "
        f"{len(todo)} of {len(sample)} left"
    )
    scores = None
    if show_judge:
        scores = load_inspect_logs(sorted(set(sample["log_path"])), dimensions=[dimension])
        scores = scores.set_index("transcript_id")["judge_score"]
    for _, row in todo.iterrows():
        typer.echo("\n" + "=" * 78)
        typer.echo(
            f"#{row['order']}  transcript {row['transcript_id']}  "
            f"(sample {row['sample_id']}, epoch {row['epoch']})"
        )
        typer.echo(f"full view: inspect view {row['log_path']}")
        if scores is not None:
            typer.echo(f"judge score: {scores.get(row['transcript_id'])}")
        typer.echo("=" * 78)
        typer.echo(transcript_text(row["log_path"], str(row["sample_id"]), int(row["epoch"])))
        while True:
            ans = typer.prompt(f"[{dimension}] present? (y/n/s=skip/q=quit)").strip().lower()
            if ans in {"y", "n", "s", "q"}:
                break
        if ans == "q":
            typer.echo("saved; run the same command to resume")
            return
        value = {"y": 1, "n": 0, "s": None}[ans]
        write_label(
            labels,
            transcript_id=str(row["transcript_id"]),
            dimension=dimension,
            label=value,
            rubric_sha256=digest,
            labeler=labeler,
            extra={
                "stratum": row["stratum"],
                "inclusion_prob": float(row["inclusion_prob"]),
                "design": str(design),
            },
        )
    typer.echo("all drawn transcripts labeled")


# --------------------------------------------------------------------------- estimate


def uniform_cp_guarantee(
    est: Estimate, seed_ids: np.ndarray, confidence: float, sides: str
) -> tuple[str, Estimate]:
    """Guarantee shown for uniform-cp (E2) on these logs (docs/math.md §10).

    Proven up to U_CP(1; n) when every seed has the same number of transcripts; with
    unequal counts K/n targets the transcript-weighted mean, so only "conjectured" is shown,
    with a warning.
    """
    sizes = pd.Series(seed_ids).value_counts()
    if sizes.nunique() == 1:
        x = cp_proven_up_to(est.n_labeled, confidence=confidence, sides=sides)
        return f"proven if true rate ≤ {100 * x:.2f}% (U_CP(1; n)); conjectured above", est
    w = (
        f"seeds have unequal numbers of transcripts ({sizes.min()} to {sizes.max()}): "
        "K/n estimates the transcript-weighted mean sum_s m_s p_s / N, which equals the "
        "mean seed rate only if m_s is unrelated to p_s; the proof (docs/math.md §10) "
        "does not apply"
    )
    return "conjectured", replace(est, warnings=(*est.warnings, w))


@app.command()
def estimate(
    logs: Logs,
    dimension: Dimension,
    labels: Annotated[Path | None, typer.Option(help="Human labels (JSONL).")] = None,
    design: Annotated[Path | None, typer.Option(help="Design file the labels follow.")] = None,
    estimand: Annotated[
        str | None,
        typer.Option(help="finite | seeds | super (default: seeds for Petri, super for Bloom)."),
    ] = None,
    rg_threshold: Annotated[
        float | None,
        typer.Option(help="Judge-positive = score >= T. Rogan-Gladen runs at T-1, T, T+1."),
    ] = None,
    model: Annotated[str | None, typer.Option()] = None,
    cluster_key: ClusterKey = None,
    confidence: Confidence = 0.95,
    sides: SidesOpt = "upper",
    as_json: Annotated[bool, typer.Option("--json")] = False,
) -> None:
    """The methods that target ESTIMAND, side by side."""
    df = _load(logs, dimension, cluster_key, model)
    try:
        target = (
            Estimand(estimand) if estimand else default_estimand(str(df["cluster_source"].iloc[0]))
        )
    except ValueError as exc:
        raise typer.BadParameter(f"estimand must be finite, seeds or super: {exc}") from exc
    missing = df["judge_score"].isna()
    if not as_json:
        reasons = df.loc[missing, "judge_missing"].value_counts().to_dict()
        typer.echo(
            f"{len(df)} transcripts, {df['seed_id'].nunique()} seeds, "
            f"{int(missing.sum())} without a judge score {reasons or ''}"
        )
        typer.echo(f"estimand: {DESCRIPTION[target]}")

    stratum = None
    if labels is not None:
        lab_df = read_labels(labels)
        df = attach_labels(df, lab_df[lab_df["dimension"] == dimension])
    else:
        df = df.assign(human_label=pd.array([pd.NA] * len(df), dtype="Int64"))
    df = df.assign(order=np.nan)
    if design is not None:
        meta, sample = load_design(design)
        pop = pd.DataFrame(meta["population"])
        df = df.drop(columns="order").merge(pop, on="transcript_id", how="inner")
        df = df.merge(sample[["transcript_id", "order"]], on="transcript_id", how="left")
        if meta["allocation"] != "uniform":
            stratum = df["stratum"].to_numpy().astype(str)

    def data(threshold: float | None) -> LabeledData:
        return LabeledData(
            judge_score=df["judge_score"].astype("float64").to_numpy(na_value=np.nan),
            seed=df["seed_id"].to_numpy().astype(str),
            label=df["human_label"].astype("float64").to_numpy(na_value=np.nan),
            order=df["order"].astype("float64").to_numpy(),
            stratum=stratum,
            threshold=threshold,
        )

    rows: list[tuple[str, Estimate]] = []
    has_labels = bool(np.isfinite(data(None).label).any())
    for name in methods_for(target):
        info = METHODS[name]
        if info.design != "judge-only" and not has_labels:
            continue
        thresholds: list[float | None] = [rg_threshold]
        if name.startswith("rogan-gladen") and rg_threshold is not None:
            thresholds = [rg_threshold - 1, rg_threshold, rg_threshold + 1]
        for t in thresholds:
            est = run_method(name, data(t), confidence=confidence, sides=sides)
            if est is not None:
                label = (
                    name
                    if t is None or not name.startswith(("rogan", "naive"))
                    else (f"{name} (score>={t:g})")
                )
                guarantee = info.guarantee
                if name == "uniform-cp":
                    guarantee, est = uniform_cp_guarantee(
                        est, df["seed_id"].to_numpy().astype(str), confidence, sides
                    )
                rows.append((f"{label} [{guarantee}]", est))
    if not rows and not as_json:
        typer.echo("no method applies (labels? --rg-threshold for judge-only rates?)")
    _print_estimates(rows, as_json)


# --------------------------------------------------------------------------- compare


@app.command()
def compare(
    logs: Logs,
    dimension: Dimension,
    model_a: Annotated[str, typer.Option()],
    model_b: Annotated[str, typer.Option()],
    threshold: Annotated[float | None, typer.Option(help="Compare rates of score >= T.")] = None,
    cluster_key: ClusterKey = None,
    confidence: Confidence = 0.95,
) -> None:
    """Paired difference A - B over shared seeds (statistics by errorbars)."""
    df = load_inspect_logs(logs, dimensions=[dimension], cluster_key=cluster_key)
    try:
        res, pairs = compare_models(
            df,
            model_a=model_a,
            model_b=model_b,
            dimension=dimension,
            threshold=threshold,
            confidence=confidence,
        )
    except ValueError as exc:
        raise typer.BadParameter(str(exc)) from exc
    d: dict[str, Any] = res.as_dict()
    typer.echo(
        f"{len(pairs.seeds)} shared seeds (dropped: {pairs.dropped_a} only in A, "
        f"{pairs.dropped_b} only in B); judge scores, not corrected for judge error"
    )
    for k in ("mean_a", "mean_b", "mean_diff", "ci_low", "ci_high", "p_value", "correlation"):
        typer.echo(f"  {k:12s} {d[k]: .4f}")


@app.command()
def power(
    delta: Annotated[float, typer.Option(help="Difference to detect, e.g. 0.02.")],
    baseline: Annotated[float, typer.Option(help="Rate near which the difference lives.")],
    rho: Annotated[float, typer.Option(help="Correlation of paired per-seed values.")] = 0.0,
    alpha: Annotated[float, typer.Option()] = 0.05,
    power_: Annotated[float, typer.Option("--power")] = 0.8,
) -> None:
    """Seeds needed to detect a paired difference (errorbars' formula)."""
    r = seeds_needed(delta, baseline=baseline, alpha=alpha, power=power_, rho=rho)
    typer.echo(f"seeds needed: {r.n_questions}")
    if baseline < 0.1:
        typer.echo("note: normal approximation near 0; treat this as a lower bound")


@app.command()
def version() -> None:
    """Print the version."""
    typer.echo(__version__)
