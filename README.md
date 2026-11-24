# judgebound

**Independent project, not affiliated with Anthropic, Meridian Labs or the UK AI Security
Institute.**

LLM-judge audits (Petri, Bloom, any Inspect log) report behavior rates like "3% of
transcripts" that ignore judge error, correlation between transcripts of the same seed,
and the failure of normal intervals near 0. judgebound gives confidence bounds that hold
at low prevalence, and tells you which transcripts to read by hand and how to combine
your labels with the judge's.

> Status: Phase 2 in progress — the simulation study is pre-registered
> ([docs/prereg.md](docs/prereg.md)) but not yet run, so no performance claims are made here.

## Quickstart

```bash
uv sync
uv run judgebound plan --p 0.01 --sens 0.9 --spec 0.98 --n 865 --seeds 173 --budget 50
uv run judgebound suggest-labels logs/ -d deception --budget 50 --allocation min-upper
uv run judgebound label --design labels/design-deception.json --labels labels/deception.jsonl --labeler me
uv run judgebound estimate logs/ -d deception --labels labels/deception.jsonl --design labels/design-deception.json
```

`label` refuses to start until `rubrics/<dimension>.md` exists (copy
`rubrics/TEMPLATE.md`). The judge's score is hidden while you label. Bounds are one-sided
95% upper bounds by default (`--sides two` for two-sided intervals).

## Commands

| command | what it does |
|---|---|
| `plan` | expected upper bound after labeling a budget, per design, and labels needed for a target |
| `suggest-labels` | strata from judge-score bands, allocation (`uniform`, `neyman`, `min-upper`), seeded draw |
| `label` | terminal labeling (y / n / skip), resumable, stores the rubric's hash with every label |
| `estimate` | the methods that target the chosen estimand (`--estimand finite\|seeds\|super`; default seeds for Petri, super for Bloom): naive, Rogan–Gladen (explicit threshold, ±1 sensitivity), PPI++, Cluster-Robust PPI++, labels-only bounds, stratified Horvitz–Thompson with Bonferroni, Fisher, supermartingale and betting combinations |
| `compare`, `power` | paired model comparison over shared seeds (via [errorbars](https://github.com/antonsoo/errorbars)) |

## Documentation

- [docs/math.md](docs/math.md): every formula, its derivation and its source
- [docs/related-work.md](docs/related-work.md): prior art and what is reused
- [docs/inspect-format.md](docs/inspect-format.md): what is read from Petri/Bloom logs
- [docs/prereg.md](docs/prereg.md): pre-registration of the simulation study
- [docs/upstream/bloom-clustering.md](docs/upstream/bloom-clustering.md): draft question for petri_bloom (not filed)
- [LEARNING.md](LEARNING.md): explanations in Italian

## Limitations (current)

- Log reading was verified on synthetic logs and on one public Petri log (one epoch, no
  refusals).
- Rogan–Gladen and PPI++ assume uniformly drawn labels; stratified designs use the
  Horvitz–Thompson estimator only.
- Stratified bounds target E1 only (the observed transcripts); the RLA combinations give
  one-sided upper bounds only.
- `compare` compares judge scores; correcting a paired difference for judge error is not
  implemented.

## Development

```bash
uv sync
uv run pytest            # add -m "not slow" to skip Monte Carlo tests
uv run ruff check . && uv run mypy
```

## Data and attribution

Calibration and the real-data checks use public Petri logs published on Hugging Face by
`dougalldeepmind` under the MIT license (`2026-10-0x-petri-qwen36-0-*`, six datasets).
They are not redistributed here: `make download-logs` fetches them into `data/`
(gitignored) after checking each dataset's license.

## License

MIT
