<p align="center"><img src="docs/assets/header.svg" alt="judgebound: a field of transcripts, a few of them drawn for labeling" width="720"></p>

# judgebound

[![CI](https://github.com/alessandracosteant/judgebound/actions/workflows/ci.yml/badge.svg)](https://github.com/alessandracosteant/judgebound/actions/workflows/ci.yml)

Confidence bounds on LLM-judge behavior rates from a small set of human labels, for
alignment audits run with Petri, Bloom or any Inspect log.

**Independent project, not affiliated with Anthropic, Meridian Labs or the UK AI Security
Institute.**

## The problem

A behavior rate computed from an LLM judge's verdicts carries the judge's errors, both
missed behaviors and false alarms. Petri's metrics give a mean and a standard error over
seeds; any interval computed from them with a normal approximation can undercover when
few positives are expected. Bounding the rate from human labels without those assumptions is
possible but costs labels: at a true rate of 1%, 50 labels drawn uniformly from 865
transcripts give an expected one-sided 95% upper bound of about 7% (7.18%,
`judgebound plan` below).

An interactive explainer with an exact calculator for the uniform design:
<https://alessandracosteant.github.io/judgebound/>

<a href="https://alessandracosteant.github.io/judgebound/#calc"><img src="docs/assets/calculator.png" alt="The site's calculator: sliders for the true rate, the number of labels, the number of transcripts and the target, with the expected upper bound, the probability of reaching the target and the distribution of the bound." width="720"></a>

## Quickstart

```bash
uv sync
# 1. How low can the bound go with 50 labels?
uv run judgebound plan --p 0.01 --sens 0.9 --spec 0.98 --n 865 --seeds 173 --budget 50
# 2. Draw the transcripts to label, uniformly at random (the draw is seeded and recorded)
uv run judgebound suggest-labels logs/ -d deception --budget 50 \
    --out labels/design-deception.json
# 3. Label them in the terminal (needs rubrics/deception.md; the judge's score is hidden)
uv run judgebound label --design labels/design-deception.json \
    --labels labels/deception.jsonl --labeler me
# 4. Bound the rate
uv run judgebound estimate logs/ -d deception \
    --labels labels/deception.jsonl --design labels/design-deception.json
```

`suggest-labels` draws uniformly by default (`--allocation neyman` or `min-upper` for
stratified designs). `label` refuses to start until `rubrics/<dimension>.md` exists (copy
`rubrics/TEMPLATE.md`). `estimate` reports one-sided 95% upper bounds by default
(`--sides two` for intervals). It shows every method that targets the chosen estimand:

* `--estimand finite`: the N transcripts you have;
* `--estimand seeds`: the mean rate of the seeds you ran (default for Petri);
* `--estimand super`: the population the seeds were drawn from (default for Bloom).

`-d deception,sycophancy,...` draws one sample for several dimensions: each transcript is
read once and labeled on each of them, with one rubric per dimension. Every bound stays
valid on its own, because the uniform sample does not depend on any score.
`--simultaneous` makes all of them hold together (Bonferroni, α/D each). `--format line`
prints one citable line per dimension, in this form:

```
<dimension> ≤ <U>% (one-sided 95%, E2, <n>/<N> uniform human labels; judgebound <version>, <commit>)
```

For E2 with seeds of unequal size, `--balance truncate` keeps the first m_min transcripts
of every seed (by epoch index); it is refused for E1, whose bounds are exact for any seed
sizes. `estimate` warns when seeds are unequal.

From Python:

```python
from judgebound import plan, suggest, estimate

meta, sample = suggest(["logs/"], "deception,sycophancy", budget=200)  # then label them
report = estimate(
    ["logs/"], "deception,sycophancy", labels="labels/labels.jsonl", design="labels/design.json"
)
print("\n".join(report.lines()))
```

## Recommendation: label uniformly

In the pre-registered simulation study ([docs/report.md](docs/report.md)), drawing the
labels uniformly at random was never more than 2.71 percentage points of expected upper
bound behind the best of 13 (design, combination) options, over the whole grid (p from
0.5% to 20%, n from 25 to 400). Every fixed stratified design was at least 9.7 points
behind somewhere.

In the study grid, stratifying by judge score helped in two cases:

* when the labels could census the high-score bands: at p = 1%, from about 160–310 labels
  depending on the judge, and then by a few tenths of a point;
* at high prevalence with an accurate judge (p = 20%, sensitivity/specificity
  0.97/0.995: 1–2.3 points from 50 labels).

A second reason to label uniformly: one uniform sample serves every dimension at once,
while a stratified design depends on one dimension's scores and would need one sample per
dimension.

![Expected upper bound and P(U < 3%) by number of labels](docs/results/phase2/fig_main.png)

*p = 1%, judge sensitivity/specificity 0.90/0.98, intra-seed correlation 0.1, estimand
E1. Top: expected upper bound E[U]; bottom: probability that the bound is below 3%. One
column per way of combining strata; uniform is the same curve in each.*

## What is guaranteed

The guarantees come in four levels:

* **exact**: one-sided 95% coverage for any population and any number of labels;
* **proven in a regime**: coverage proven where stated, conjectured outside it;
* **approximate**: coverage holds on average or for large n, not in every case;
* **naive**: bounds a different quantity.

| guarantee | methods | estimand | simulation result |
|---|---|---|---|
| exact | `uniform-hypergeom`, `uniform-betting`; stratified `ht-bonferroni-exact`, `ht-fisher`, `ht-uits`, `ht-betting-sidak` | finite (E1) | no failure in 405 cells |
| proven in a regime | `uniform-cp` (Clopper–Pearson without FPC): proven for any seed heterogeneity when the true rate is at most U_CP(1; n), the Clopper–Pearson bound for one labeled positive (4.7% at n = 100, 1.2% at n = 400), with equal transcripts per seed; conjectured above | seeds (E2) | no failure |
| approximate | `ht-bonferroni-jeffreys`, `uniform-kish-cp`, Rogan–Gladen (delta, cluster, bootstrap), PPI++, Cluster-Robust PPI++ | E1 / E2 / E3 | PPI++ variants fail when no positive is labeled, which happens with probability (1−p)^n; they failed every cell with n·p ≤ 4. Jeffreys and the cluster bootstrap failed some cells |
| naive | `naive-wilson`, `naive-cluster-wilson` (judge verdicts only) | E2 / E3 | they bound the judge-positive rate, which is below the true rate when p > (1 − spec)/((1 − spec) + (1 − sens)) |

Verdicts, with the number of expected positives for each failure, are in
[docs/report.md §3](docs/report.md#3-verdicts).

## Documentation

- [docs/report.md](docs/report.md): simulation study results (draft)
- [docs/prereg.md](docs/prereg.md): pre-registration and log of deviations
- [docs/math.md](docs/math.md): every formula, its derivation and its source
- [docs/related-work.md](docs/related-work.md): prior art and what is reused
- [docs/inspect-format.md](docs/inspect-format.md): what is read from Petri/Bloom logs
- [LEARNING.md](LEARNING.md): explanations in Italian

## Limitations

The study used one population size (865 transcripts, 173 seeds × 5), equal transcripts per
seed, and a judge-score model calibrated on 647 public Petri transcripts without human
labels. No real human labels have been collected yet. Stratified bounds target the
observed transcripts (E1) only. See [docs/report.md §10](docs/report.md#10-limitations).

## Reproduce

```bash
uv run pytest                 # tests (add -m "not slow" to skip Monte Carlo tests)
make reproduce                # planning reference, calibration, exact H3 check
make simulate && make confirm # simulation study (tens of CPU-hours; resumable)
```

## Data and attribution

Calibration uses public Petri logs published on Hugging Face by `dougalldeepmind` under
the MIT license (`2026-10-0x-petri-qwen36-0-*`, six datasets). They are not redistributed
here: `make download-logs` fetches them into `data/` (gitignored) after checking each
dataset's license.

## License and citation

MIT. If you use judgebound, please cite it ([CITATION.cff](CITATION.cff)):

```bibtex
@software{judgebound,
  title  = {judgebound: confidence bounds on LLM-judge behavior rates},
  author = {Alessandra Costeant},
  year   = {2026},
  note   = {Independent project, not affiliated with Anthropic}
}
```

## Corrections

If you are an author of a method evaluated here and find an error in how it was
implemented or described, please open an issue; corrections will be made publicly and
logged in the CHANGELOG.

Built with assistance from Claude Code; all results are reproducible with `make reproduce`.
