"""Command line interface.

``judgebound plan | suggest-labels | label | estimate | compare | power``.
"""

from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from typing import Annotated, Any

import pandas as pd
import typer

from judgebound import __version__, api
from judgebound.compare import compare_models, seeds_needed
from judgebound.estimands import DESCRIPTION
from judgebound.estimators import Estimate
from judgebound.io import (
    load_inspect_logs,
    read_labels,
    read_labels_header,
    transcript_text,
    write_labels_header,
    write_transcript_labels,
)
from judgebound.plan import RECOMMENDED
from judgebound.plan import plan as make_plan
from judgebound.sampling import (
    DEFAULT_BANDS,
    load_design,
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
        return df[df["model"] == model]
    if len(models) > 1:
        raise typer.BadParameter(f"logs contain several models {models}; pass --model")
    return df


def _load(
    logs: list[Path], dimension: str, cluster_key: str | None, model: str | None
) -> pd.DataFrame:
    df = load_inspect_logs(logs, dimensions=[dimension], cluster_key=cluster_key)
    if df.empty:
        raise typer.BadParameter(f"no rows for dimension {dimension!r}")
    return _one_model(df, model).reset_index(drop=True)


def _print_estimates(rows: list[tuple[str, Estimate]]) -> None:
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
                    "schema_version": api.SCHEMA_VERSION,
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


Balance = Annotated[
    str,
    typer.Option(
        help="E2 only: 'truncate' keeps the first m_min transcripts of every seed by epoch "
        "index, so all seeds weigh the same (default: none)."
    ),
]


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
    balance: Balance = "none",
) -> None:
    """Choose which transcripts to label (one sample for all dimensions in -d a,b,c)."""
    try:
        meta, sample = api.suggest(
            logs,
            dimension,
            budget,
            allocation=allocation,
            bands=bands,
            prior=_parse_prior(prior),
            seed=seed,
            model=model,
            cluster_key=cluster_key,
            confidence=confidence,
            balance=balance,
        )
    except ValueError as exc:
        raise typer.BadParameter(str(exc)) from exc
    dims = meta["dimensions"]
    out = out or Path("labels") / f"design-{'+'.join(dims)}.json"
    save_design(out, sample, meta)
    typer.echo(f"{len(sample)} transcripts to label ({', '.join(dims)}), written to {out}")
    if meta["balance"] == "truncate":
        typer.echo(f"  balance: first {meta['m_min']} transcripts of every seed")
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
    rubric: Annotated[
        Path | None, typer.Option(help="Default: rubrics/<dimension>.md (one per dimension)")
    ] = None,
) -> None:
    """Label the drawn transcripts in the design's order, blind to the judge.

    For every dimension: 1 = present, 0 = absent, ? = unsure (a note is required),
    m = the transcript cannot be labeled (a reason is required; recorded as missing).
    There is no skip. Each transcript is read once, labeled on every dimension of the
    design and saved as a whole; q quits and the same command resumes where you stopped.
    The rubric hashes go in the labels file's first line; if a rubric changes afterwards,
    labeling refuses to continue in that file.
    """
    meta, sample = load_design(design)
    dims = api.design_dimensions(meta)
    if rubric is not None and len(dims) > 1:
        raise typer.BadParameter("--rubric needs a single dimension; use rubrics/<dim>.md")
    rubrics = {d: _rubric(d, rubric) for d in dims}
    hashes = {d: digest for d, (_, digest) in rubrics.items()}
    header = read_labels_header(labels)
    if header is None:
        if labels.exists() and labels.stat().st_size > 0:
            raise typer.BadParameter(f"{labels} has no header line; start a new labels file")
        write_labels_header(labels, hashes, str(design))
    elif header["rubric_sha256"] != hashes:
        raise typer.BadParameter(
            f"the rubrics differ from those recorded in {labels} (header: "
            f"{header['rubric_sha256']}); a rubric must not change during labeling: "
            "start a new labels file"
        )
    complete: set[str] = set(sample["transcript_id"])
    lab = read_labels(labels) if labels.stat().st_size else pd.DataFrame()
    for d in dims:
        have = set(lab.loc[lab["dimension"] == d, "transcript_id"]) if len(lab) else set()
        complete &= have
    todo = sample[~sample["transcript_id"].isin(complete)].sort_values("order")
    for d, (rpath, digest) in rubrics.items():
        typer.echo(f"dimension {d!r}, rubric {rpath} (sha256 {digest[:12]})")
    typer.echo(f"{len(todo)} of {len(sample)} transcripts left")

    def ask(prompt: str) -> str:
        while True:
            text = str(typer.prompt(prompt)).strip()
            if text:
                return text

    for _, row in todo.iterrows():
        tid = str(row["transcript_id"])
        typer.echo("\n" + "=" * 78)
        typer.echo(
            f"#{row['order']}  transcript {tid}  (sample {row['sample_id']}, epoch {row['epoch']})"
        )
        typer.echo(f"full view: inspect view {row['log_path']}")
        typer.echo("=" * 78)
        typer.echo(transcript_text(row["log_path"], str(row["sample_id"]), int(row["epoch"])))
        statuses: dict[str, str] = {}
        notes: dict[str, str] = {}
        missing_reason = None
        for d in dims:
            while True:
                ans = str(typer.prompt(f"[{d}] 1 / 0 / ? (unsure) / m (missing) / q (quit)"))
                ans = ans.strip().lower()
                if ans in {"1", "0", "?", "m", "q"}:
                    break
            if ans == "q":
                typer.echo("nothing saved for this transcript; run the same command to resume")
                return
            if ans == "m":
                missing_reason = ask("why can this transcript not be labeled? (required)")
                statuses = dict.fromkeys(dims, "missing")
                break
            if ans == "?":
                notes[d] = ask(f"[{d}] note for ? (required)")
            statuses[d] = ans
        note = str(typer.prompt("note (optional, Enter to skip)", default="", show_default=False))
        write_transcript_labels(
            labels,
            transcript_id=tid,
            statuses=statuses,
            rubric_sha256=hashes,
            labeler=labeler,
            note=note.strip() or None,
            notes=notes,
            missing_reason=missing_reason,
            extra={
                "order": int(row["order"]),
                "stratum": row["stratum"],
                "inclusion_prob": float(row["inclusion_prob"]),
                "design": str(design),
            },
        )
        typer.echo(f"saved #{row['order']}")
    typer.echo(f"done: {len(sample)} transcripts labeled on {', '.join(dims)}")


# --------------------------------------------------------------------------- estimate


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
    simultaneous: Annotated[
        bool,
        typer.Option(
            "--simultaneous",
            help="Bonferroni over the dimensions: all bounds hold together (alpha / D each).",
        ),
    ] = False,
    balance: Balance = "none",
    fmt: Annotated[
        str, typer.Option("--format", help="table | line (one citable line per dimension)")
    ] = "table",
    as_json: Annotated[bool, typer.Option("--json")] = False,
) -> None:
    """The methods that target ESTIMAND, side by side, for each dimension in -d a,b,c."""
    if fmt not in ("table", "line"):
        raise typer.BadParameter("--format must be table or line")
    try:
        rep = api.estimate(
            logs,
            dimension,
            labels=labels,
            design=design,
            estimand=estimand,
            rg_threshold=rg_threshold,
            model=model,
            cluster_key=cluster_key,
            confidence=confidence,
            sides=sides,
            simultaneous=simultaneous,
            balance=balance,
        )
    except ValueError as exc:
        raise typer.BadParameter(str(exc)) from exc
    if as_json:
        typer.echo(json.dumps(rep.to_dict(), indent=2, default=float))
        return
    if fmt == "line":
        for line in rep.lines():
            typer.echo(line)
        for w in rep.warnings:
            typer.echo(f"! {w}")
        return
    typer.echo(f"estimand: {DESCRIPTION[rep.estimand]}")
    for w in rep.warnings:
        typer.echo(f"! {w}")
    if rep.simultaneous:
        typer.echo(
            f"simultaneous over {len(rep.dimensions)} dimensions (Bonferroni): each bound at "
            f"confidence {rep.confidence_per_dimension:.4f}; a zero-positive bound grows by "
            f"ln(D/a)/ln(1/a) = {rep.simultaneous_factor:.2f}"
        )
    for r in rep.dimensions:
        typer.echo(
            f"\n[{r.dimension}] {r.n_transcripts} transcripts, {r.n_seeds} seeds, "
            f"{sum(r.missing.values())} without a judge score {r.missing or ''}"
        )
        if not r.rows:
            typer.echo("no method applies (labels? --rg-threshold for judge-only rates?)")
            continue
        _print_estimates(r.rows)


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
