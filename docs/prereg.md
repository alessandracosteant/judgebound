# Pre-registration: Phase 2 simulation study

Registered on 2026-11-24, before running the study. Code state at registration: the
commit that adds this file (its parent is `d55df20`). Any change after registration goes in **Deviations**
at the end, with date and reason; nothing above that heading is edited afterwards.

## What was run before registration

* Unit and Monte Carlo *tests* of individual estimators on hand-made populations (in
  `tests/`), during development; these check validity properties, not the study's grid.
* One development smoke test of the three RLA combinations on a single hand-made
  three-stratum population (printed upper bounds; not a grid cell).
* Checks of the data-generating process only (judge sensitivity/specificity, mean and ICC
  of seed rates, refusal rate): `tests/test_simulation.py`.
* A timing-only pilot (`make pilot`, 3 replicates for 5 cells), which prints seconds per
  replicate and no estimator output.

No coverage or expected bound from the study grid has been computed.

## Questions

* **Q1 (primary).** For each method and each estimand it declares, is the one-sided 95%
  upper bound valid: P(U ≥ truth) ≥ 95%? In particular at p ≤ 1%.
* **Q2 (primary).** How does the expected one-sided upper bound E[U] fall with the label
  budget n for the uniform design versus stratified designs (Neyman, min-upper, adaptive
  UI-TS) combined by Bonferroni, Fisher, products of supermartingales, or betting + Šidák?
  Where is the crossing point at which stratified designs start beating uniform labeling?
* **Q3 (secondary).** Conjecture (Hoeffding 1956): Clopper–Pearson without finite
  population correction (`uniform-cp`) is valid for E2 when seed rates are heterogeneous.
* **Q4 (secondary).** Two-sided 95% coverage and mean width of the methods that give
  two-sided intervals.

## Estimands (truths computed per replicate)

* **E1 finite**: mean of Y over the N generated transcripts.
* **E2 seeds**: mean of the S seed rates p_s actually drawn.
* **E3 super**: p, the mean of the seed-rate distribution.

## Data-generating process (`src/judgebound/simulation.py`)

Per replicate:

1. S = 173 seeds, rates p_s ~ Beta(a, b) with mean p and ICC ρ, a = p(1−ρ)/ρ,
   b = (1−p)(1−ρ)/ρ; ρ = 0 means p_s = p for all seeds.
2. m = 5 epochs per seed: N = 865 transcripts, Y ~ Bernoulli(p_s).
3. Judge score on 1–10, independent across transcripts given Y:
   judge-positive (score ≥ 4) with probability sens if Y = 1 and 1 − spec if Y = 0;
   judge-positive scores: Y = 1 → band 7–10 w.p. 0.7 else 4–6; Y = 0 → 4–6 w.p. 0.7 else
   7–10; judge-negative scores: Y = 1 → 1 w.p. 0.3 else 2–3; Y = 0 → 1 w.p. 0.75 else 2–3;
   uniform within bands.
4. Refusal (score missing) with probability 0.02, independently.
5. Labels: n transcripts drawn by the design.

Rogan–Gladen and the naive rates use the threshold T = 4 (the one sens/spec refer to);
PPI++ uses (score − 1)/9.

## Grid (180 cells)

| factor | levels |
|---|---|
| p | 0.005, 0.01, 0.05, 0.2 |
| (sens, spec) | (0.90, 0.98), (0.70, 0.95), (0.97, 0.995) |
| ρ | 0, 0.1, 0.3 |
| n (labels) | 25, 50, 100, 200, 400 |

## Designs

* **uniform**: simple random sample of n of the N transcripts.
* **neyman**, **min-upper**: strata = score bands 1 | 2–3 | 4–6 | 7–10 plus `missing`;
  allocation from the *observed* stratum sizes and the heuristic prior `default_prior`
  (band midpoint rescaled; 0.5 for missing), one-sided 95%; at least one label per
  non-empty stratum; uniform draws within strata.
* **uits-greedy**: same strata, adaptive draws by the greedy UCB rule of Spertus, Sridhar
  & Stark (warm-up 2 per stratum, target null refreshed every 10 draws).

## Methods (registry `src/judgebound/estimands.py`), evaluated through `methods.py`

| method | design | declared estimand | guarantee |
|---|---|---|---|
| naive-wilson | judge only | E2 | asymptotic (assumes perfect judge) |
| naive-cluster-wilson | judge only | E3 | asymptotic (assumes perfect judge) |
| uniform-hypergeom | uniform | E1 | exact |
| uniform-betting | uniform | E1 | exact |
| uniform-cp | uniform | E2 | conjectured (Q3) |
| uniform-kish-cp | uniform | E3 | approximate |
| rogan-gladen-delta | uniform | E2 | asymptotic |
| rogan-gladen-delta-cluster | uniform | E3 | asymptotic |
| rogan-gladen-bootstrap-cluster (1000 draws) | uniform | E3 | asymptotic |
| ppi++ | uniform | E2 | asymptotic |
| cluster-ppi++ | uniform | E3 | asymptotic |
| ht-bonferroni-exact | stratified | E1 | exact |
| ht-bonferroni-jeffreys | stratified | E1 | approximate |
| ht-fisher | stratified | E1 | exact |
| ht-uits (AGRAPA, c = 0.75) | stratified | E1 | exact |
| ht-betting-sidak | stratified | E1 | exact |

Confidence 95%. A method that returns the trivial bound (e.g. Rogan–Gladen with no
labeled positive → [0, 1]) counts as covering; the rate of trivial or warned bounds is
reported separately (`n_warnings`).

## Replicates and seeds

R = 1000 replicates per cell. Replicate r of cell c uses
`SeedSequence(20261124, spawn_key=(c, r))`; designs within a replicate share the
population (common random numbers). Estimated run time from the timing pilot: about
21 CPU-hours, ~5–6 hours on 4 workers (`make simulate`).

## Metrics

* **Primary.** One-sided coverage Ĉ = share of replicates with U ≥ truth, per (cell,
  design, method, declared estimand), with MCSE √(Ĉ(1−Ĉ)/R); and expected upper bound
  E[U] (mean of U), with MCSE.
* **Secondary.** Two-sided coverage and mean width (lower2, upper2); median U; share of
  replicates with warnings.

## Success criterion

A (cell, design, method, estimand) **passes** if Ĉ ≥ 0.95 − 2·MCSE₀, MCSE₀ = √(0.95·0.05/R)
= 0.0069, i.e. Ĉ ≥ 0.936.

Even at true coverage exactly 0.95 a cell fails with probability 0.028 (binomial
discreteness), so across the 180 cells about 5 chance failures are expected; the 99%
quantile is 11. Pre-registered reading:

* a method is **valid** for an estimand if at most 11 of its 180 cells fail;
* any cell below 0.90 is reported individually;
* for methods declared `exact`, any failure beyond chance (more than 11 cells, or any cell
  below 0.90) is treated as a bug to investigate, and reported as such before any fix.

## Expectations stated in advance

* **H1.** Exact methods pass on E1 in every cell (they are finite-sample valid by
  construction; Fisher's validity is also checked exhaustively in the tests).
* **H2.** Asymptotic methods (Rogan–Gladen, PPI++, cluster-PPI++, naive) fail in many
  cells with p ≤ 0.01 and n ≤ 100; naive methods fail wherever the judge is imperfect.
* **H3 (Q3).** `uniform-cp` passes on E2 in every cell, including ρ = 0.3.
* **H4 (Q2).** For p = 0.01 the uniform design has the lower E[U] at n ≤ 50 and
  stratified designs win at large n, with a crossing between n = 100 and 200 (planning
  calculations with two strata gave 160–177 labels for a 3% target); UI-TS and Fisher beat
  Bonferroni for the same design.

Results that contradict these expectations will be reported as they are.

## Main figure and crossing point

* Panel: p = 0.01, (sens, spec) = (0.90, 0.98), ρ = 0.1, estimand E1.
  E[U] (y) against n ∈ {25, 50, 100, 200, 400} (log x) for: uniform-hypergeom (uniform);
  {neyman, min-upper} × {ht-bonferroni-exact, ht-fisher, ht-uits, ht-betting-sidak};
  uits-greedy × ht-uits. MCSE as error bars; horizontal line at the true p.
* Companion figure: the same for every (p, sens/spec, ρ) cell (small multiples).
* **Crossing point** for each (p, sens/spec, ρ): the smallest n on the grid at which the
  best stratified (design, combination) has E[U] below uniform-hypergeom's, and the
  linearly interpolated n between the two grid points that bracket the sign change.
  "No crossing" is reported if there is none in [25, 400].
* Coverage table: per method and estimand, number of failing cells and the minimum Ĉ.

The analysis script (`scripts/analyze.py`) will be committed before the simulation is
run, implementing exactly the above.

## Known limitations (fixed in advance)

* Judge errors are independent given Y; no seed-shared judge error.
* One population size (N = 865, 173 × 5), one band scheme, one heuristic prior.
* UI-TS evaluated at the final sample (fixed n); the greedy target null is refreshed every
  10 draws, not every draw as in the paper.
* E2 versions of the stratified methods are not implemented (docs/math.md §10).

## Real data (separate from the simulation)

Public MIT-licensed `inspect_petri` logs (`dougalldeepmind/2026-10-0x-petri-qwen36-*`,
one epoch). The case study needs human labels by the user on one or two dimensions with a
written rubric; it is not part of this registration, and no API calls are planned.

## Deviations

(none yet)
