# judgebound

**Independent project, not affiliated with Anthropic, Meridian Labs or the UK AI Security
Institute.**

LLM-judge audits (Petri, Bloom, any Inspect log) report behavior rates like "3% of
transcripts" that ignore judge error, correlation between transcripts of the same seed,
and the failure of normal intervals near 0. judgebound gives confidence bounds that hold
at low prevalence, and tells you which transcripts to read by hand and how to combine
your labels with the judge's.

> Status: Phase 1 (MVP) — estimators, sampling, CLI. The validation study (coverage of
> every method at p ≤ 1%) is Phase 2; until then no performance claims are made here.

## Quickstart

```bash
uv sync
uv run judgebound plan --p 0.01 --sens 0.9 --spec 0.98 --n 865 --seeds 173 --budget 50
uv run judgebound suggest-labels logs/ -d deception --budget 50 --allocation min-upper
uv run judgebound label --design labels/design-deception.json --labels labels/deception.jsonl --labeler me
uv run judgebound estimate logs/ -d deception --labels labels/deception.jsonl --design labels/design-deception.json
```

`label` refuses to start until `rubrics/<dimension>.md` exists (copy
`rubrics/TEMPLATE.md`). The judge's score is hidden while you label.

## Commands

| command | what it does |
|---|---|
| `plan` | expected upper bound after labeling a budget, per design, and labels needed for a target |
| `suggest-labels` | strata from judge-score bands, allocation (`uniform`, `neyman`, `min-upper`), seeded draw |
| `label` | terminal labeling (y / n / skip), resumable, stores the rubric's hash with every label |
| `estimate` | naive, Rogan–Gladen (explicit threshold, ±1 sensitivity), PPI++, Cluster-Robust PPI++, stratified Horvitz–Thompson |
| `compare`, `power` | paired model comparison over shared seeds (via [errorbars](https://github.com/antonsoo/errorbars)) |

## Documentation

- [docs/math.md](docs/math.md): every formula, its derivation and its source
- [docs/related-work.md](docs/related-work.md): prior art and what is reused
- [docs/inspect-format.md](docs/inspect-format.md): what is read from Petri/Bloom logs
- [LEARNING.md](LEARNING.md): explanations in Italian

## Limitations (current)

- Log reading was verified on synthetic logs shaped like Petri's, not on a real Petri log.
- Rogan–Gladen and PPI++ assume uniformly drawn labels; stratified designs use the
  Horvitz–Thompson estimator only.
- Stratified bounds combine strata by Bonferroni, which is valid but conservative.
- `compare` compares judge scores; correcting a paired difference for judge error is not
  implemented.

## Development

```bash
uv sync
uv run pytest            # add -m "not slow" to skip Monte Carlo tests
uv run ruff check . && uv run mypy
```

## License

MIT
