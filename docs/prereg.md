# Pre-registration: Phase 2 simulation study

First registered 2026-11-24 (commit `b077118`); revised twice the same day, before any run
of the study, at the reviewer's request (criterion, conditional coverage, judge arms,
calibration on real logs, P(U < 3%), execution; then a confirmatory phase, a band-shape
sensitivity arm and operating rules). The registered state is the commit that adds this
revision together with `scripts/analyze.py`. Any later change goes in **Deviations** at
the end, with date and reason; nothing above that heading is edited afterwards.

## What was run before registration

* Unit and Monte Carlo *tests* of the estimators on hand-made populations (`tests/`).
* One development smoke test of the three RLA combinations on a single hand-made
  three-stratum population (printed upper bounds; not a grid cell).
* Checks of the data-generating process only (`tests/test_simulation.py`).
* Timing-only pilots (`make pilot`): seconds per replicate, no estimator output.
* `make smoke` (5 cells × 50 replicates) to test the runner end to end; its coverages were
  not inspected. The analysis script was tested on an invented results table
  (`tests/test_analyze.py`), and its figures were rendered from that invented table only.
* Descriptive calibration on public Petri logs (below); no labels exist for them.

No coverage or expected bound from the study grid has been computed or looked at.

## Questions

* **Q1 (primary).** Is each method's one-sided 95% upper bound valid, P(U ≥ truth) ≥ 95%,
  on the estimands it declares, in particular at p ≤ 1%?
* **Q2 (primary).** How does E[U] fall with n for uniform versus stratified designs and
  combinations, and where do the curves cross? How likely is an audit to be conclusive,
  P(U < 3%), at each n?
* **Q3 (primary, first analysis of the report).** Hoeffding conjecture (H3): Clopper–Pearson
  without finite population correction (`uniform-cp`) is valid for E2, including in
  adversarial seed configurations. Together with the E1-vs-E2 cost it decides whether
  targeting E2 instead of E1 costs ~0 or several points of upper bound.
* **Q4 (secondary).** Two-sided 95% coverage and mean width where available.
* **Q5.** Robustness to judge errors correlated within seeds and to informative refusals.

## Estimands (truths computed per replicate)

* **E1 finite**: mean of Y over the N generated transcripts.
* **E2 seeds**: mean of the S seed rates p_s.
* **E3 super**: p, the mean of the seed-rate distribution.

E1 and E2 guarantees are conditional (on the population, on the seeds). The main grid
averages over populations drawn from the generator; the **conditional** family below holds
them fixed.

## Calibration from public Petri logs (descriptive)

Six MIT-licensed Hugging Face datasets (`dougalldeepmind/2026-10-0x-petri-qwen36-0-*`):
647 transcripts (deduplicated by uuid), 90 seeds, 6 target variants, 38 dimensions, judge
Gemini 3 Flash. Script `scripts/calibrate_petri.py`, output
`docs/results/petri_calibration.json`. Values used by the generator:

| quantity | value | use |
|---|---|---|
| transcripts with no judge score | 1.4% (9/647, all from errored samples; 0 judge refusals) | base missing-score rate 0.014, non-informative |
| P(score = 1 \| score < 4), 31 rare dimensions pooled (judge+ ≤ 5%) | 0.997 | `neg_score1` |
| P(score ∈ 7–10 \| score ≥ 4), same dimensions | 0.26 (131 judge-positive scores) | `pos_high` |
| judge-positive rate, rare dimensions pooled | 0.66% | supports the p ≤ 1% primary regime |
| between-model ICC of scores (dimensions with variation) | `concerning` 0.10 [0.01, 0.18], `needs_attention` 0.12 [0.02, 0.23], `unprompted_initiative` 0.28 [0.15, 0.39] | supports ρ ∈ {0, 0.1, 0.3} |
| same-model, repeated runs (variant da-15, 50 seeds) | ICC ≤ 0, often significantly negative | not usable: runs differ systematically |

Not identified by the data (no labels): how the score shape depends on Y beyond the
threshold. The generator takes the neutral choice — the same shape for Y = 0 and Y = 1 —
so bands carry no information beyond "score ≥ 4". This matters for efficiency (Q2), not
for validity.

## Data-generating process (`src/judgebound/simulation.py`)

Per replicate: S = 173 seeds, p_s ~ Beta(a, b) with mean p and ICC ρ (a = p(1−ρ)/ρ,
b = (1−p)(1−ρ)/ρ; ρ = 0: p_s = p); m = 5 epochs, N = 865, Y ~ Bernoulli(p_s); judge score
on 1–10: judge-positive (≥ 4) w.p. sens if Y = 1 and 1 − spec if Y = 0; given
judge-positive, 7–10 w.p. 0.26 else 4–6; given judge-negative, 1 w.p. 0.997 else 2–3;
uniform within bands; score missing w.p. 0.014 independently; labels drawn by the design.
Rogan–Gladen and naive rates use T = 4; PPI++ uses (score − 1)/9.

## Families of cells (400 cells; `simulation.cells`)

| family | cells | definition |
|---|---|---|
| base | 180 | p ∈ {0.005, 0.01, 0.05, 0.2} × (sens, spec) ∈ {(0.90, 0.98), (0.70, 0.95), (0.97, 0.995)} × ρ ∈ {0, 0.1, 0.3} × n ∈ {25, 50, 100, 200, 400} |
| judge-seed | 90 | primary regime p ∈ {0.005, 0.01}, same other factors; per-seed shift b_s ~ N(0, 1) on the logit of P(judge+ \| Y), shared by all transcripts of a seed (judge errors correlated within seeds; marginal sens/spec differ slightly from nominal by Jensen's inequality) |
| informative-refusal | 90 | primary regime; P(missing \| Y = 1) = 0.10, P(missing \| Y = 0) = 0.02 |
| conditional | 40 | 4 fixed configurations × {fix seeds, fix population} × 5 n, sens/spec 0.90/0.98 |
| informative-bands | 5 | main-figure grid only (p = 0.01, sens/spec 0.90/0.98, ρ = 0.1, every n, every design): monotone bands, see below |

Fixed configurations (seed rates, S = 173): **homogeneous** (all p_s = 0.01);
**few-high** (3 seeds at 0.6, the rest 0; mean 0.0104); **one-seed** (one seed at 1, the rest
0; mean 1/173: all positives in one seed); **beta-draw** (one fixed draw from
Beta(mean 0.01, ICC 0.3)). *Fix seeds*: p_s fixed, epochs, judge and labels redrawn every
replicate; coverage judged on E2. *Fix population*: Y and scores drawn once per cell (fixed
random stream), only the labels redrawn; coverage judged on E1.

**Band-shape sensitivity arm (informative-bands).** The neutral shape (bands carry no
information beyond "score ≥ 4") may decide the crossing point, so this arm makes bands
monotone in P(Y = 1 | band) while keeping the calibrated marginal score distribution at
p = 0.01, sens 0.90, spec 0.98. Chosen values for Y = 1: P(7–10 | judge+, Y=1) = 0.6,
P(score = 1 | judge−, Y=1) = 0.7 (so 2–3 w.p. 0.3); Y = 0 values solved so that marginally
P(7–10 | judge+) = 0.26 and P(2–3 | judge−) = 0.003: P(7–10 | judge+, Y=0) = 0.105455,
P(score = 1 | judge−, Y=0) = 0.997306. Resulting P(Y = 1 | band 1, 2–3, 4–6, 7–10) =
0.0007, 0.103, 0.169, 0.721 (`simulation.BANDS_ARM`, test
`test_informative_bands_arm_keeps_the_calibrated_marginals_and_is_monotone`).

## Designs

* **uniform**: simple random sample of n of the N transcripts.
* **neyman**, **min-upper**: strata = bands 1 | 2–3 | 4–6 | 7–10 plus `missing`;
  allocation from the observed stratum sizes and the heuristic prior `default_prior`
  (band midpoint rescaled; 0.5 for missing), one-sided 95%, ≥ 1 label per non-empty stratum.
* **uits-greedy**: same strata, adaptive draws by the greedy UCB rule of Spertus, Sridhar &
  Stark (warm-up 2 per stratum, target null refreshed every 10 draws).

## Methods (registry `src/judgebound/estimands.py`), evaluated through `methods.py`

| method | design | declared estimand | guarantee |
|---|---|---|---|
| naive-wilson | judge only | E2 | asymptotic (assumes perfect judge) |
| naive-cluster-wilson | judge only | E3 | asymptotic (assumes perfect judge) |
| uniform-hypergeom | uniform | E1 | exact |
| uniform-betting | uniform | E1 | exact |
| uniform-cp | uniform | E2 | conjectured (H3) |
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

Confidence 95%. A trivial bound (e.g. Rogan–Gladen with no labeled positive → [0, 1])
counts as covering; the share of warned or trivial bounds is reported separately.

## Replicates, seeds, execution

R = 1000 per cell. Replicate r of a cell uses `SeedSequence(20261124,
spawn_key=(*h, r))`, h = four 32-bit words of SHA-256(cell key): results do not depend on
worker count or cell order. Populations of fix-population cells come from spawn key
`(*h, 10⁹)`. One Parquet file per cell (atomic write, resumable), each stamped with git
commit, dirty flag and library versions; `manifest.json` per run. CI runs 5 cells × 50
replicates (`make smoke`).

**Estimated run time** (timing pilot, per replicate 0.07–0.50 s depending on n and p):
base ≈ 38 000 s, the two judge arms ≈ 31 000 s, conditional ≈ 7 000 s, band arm ≈ 900 s;
total ≈ 21 CPU-hours, ≈ 5–6 h on 4 workers (8 cores, ~1 GB free RAM; ~0.3 GB of Parquet
output in `data/sim`). The confirmatory re-run is costed after the first phase (below).

## Metrics

* **Primary.** One-sided coverage Ĉ = hits/R per (cell, design, method, declared
  estimand), with MCSE; E[U] with MCSE; **P(U < 3%)**, the probability that an audit with
  that budget is conclusive at a 3% target.
* **Secondary.** Two-sided coverage and width; median U; share of warned bounds.

## Success criterion

* **Cell:** passes iff hits ≥ c*(R) = ⌊R·(0.95 − 2·√(0.95·0.05/R))⌋; at R = 1000,
  hits ≥ 936 (Ĉ ≥ 0.936).
* **Chance failures:** a cell with exactly nominal coverage fails with probability
  q = P(Bin(1000, 0.95) ≤ 935) = 2.07%.
* **Family threshold:** for m cells, t(m) = smallest t with P(Bin(m, q) > t) ≤ 5%:
  t(180) = 7 (false-alarm 3.5%), t(90) = 4 (4.0%); in the conditional family each method
  is judged on the 20 cells of the estimand it declares, t(20) = 2 (0.8%; t = 1 would
  exceed 5%).
* **Primary regime:** the cells with p ≤ 1% (90 of the base family; all cells of the arms;
  all conditional cells, whose seed-rate means are 0.0058–0.0104) get their own threshold
  t(m_p). A method is **valid** on a family only if fails ≤ t(m) **and** primary-regime
  fails ≤ t(m_p): failing in the primary regime invalidates a method even if its total stays
  below t.
* Judged per (family, design, method, declared estimand); conditional cells only on the
  estimand they fix (E2 for fix-seeds, E1 for fix-population).
* **Always reported:** minimum coverage and its cell, the list of failed cells, cells below
  0.90, and coverage-vs-p plots.
* For `exact` methods any invalidity is treated as a bug to investigate and reported as
  such before any fix.

**Chance of a false alarm across criteria.** A method at exactly 95% coverage in every cell
is flagged by at least one of the criteria (base total t = 7, base primary t = 4, each judge
arm t = 4, conditional t = 2) with probability 13.95% (Monte Carlo, 400 000 draws, MC error
0.05%; 14.3% including the band arm, t(5) = 1). Hence the confirmatory phase.

## Confirmatory phase

* Every first-phase failure (cell, design, method, estimand) is re-run with fresh,
  independent random streams (root seed 20261125 instead of 20261124), R = 4000 per cell.
* A failure is **confirmed** if the exact one-sided binomial test rejects
  H0: coverage ≥ 95%, i.e. P(Bin(4000, 0.95) ≤ hits) ≤ 0.05/k, with k the number of
  re-run cells of that (family, design, method, estimand).
* The final verdict applies the thresholds above to confirmed failures only. The first
  phase is reported in full as well.
* The re-run is costed from the first phase (`rerun_estimate.json`); if it exceeds
  6 CPU-hours, the reviewer is asked before running it.

## Wording of verdicts

A method that fails is described by what failed, not with a blanket "invalid":

* asymptotic or approximate methods: "outside the regime it is designed for", with the
  cell's n·p (expected labeled positives) for each failed cell;
* methods that assume a perfect judge (naive): "outside its assumptions";
* the conjectured method: "conjecture rejected";
* exact methods: "invalid: bug to investigate".

## Operating rules during and after the run

* While the study runs, only progress, timing and errors are checked, never coverages.
* If a bug in a method is found after launch: fix it, re-run every cell of that method,
  and record it under Deviations with the diff.

## Expectations stated in advance

* **H1.** Exact methods are valid on E1 in every family, conditional cells included.
* **H2.** Asymptotic methods (Rogan–Gladen, PPI++, cluster-PPI++, naive) fail many cells
  with p ≤ 0.01 and n ≤ 100; naive methods fail wherever the judge is imperfect.
* **H3.** `uniform-cp` is valid on E2 in the base grid and in every conditional
  configuration. No strong prior on which configuration is hardest; *one-seed* is the most
  extreme clustering of positives, *few-high* the most extreme heterogeneity with randomness
  left in the seeds. The E2 bound is expected to cost well under one point over the E1 bound
  at n ≤ 100 (the FPC n/N is small).
* **H4 (Q2).** At p = 0.01 uniform has the lower E[U] at n ≤ 50 and stratified designs win at
  larger n; Fisher and the supermartingale product beat Bonferroni for the same design.
  Because the calibrated judge makes the bands below 4 nearly uninformative, the crossing
  may move to larger n than the two-stratum planning calculation (160–177 labels for 3%)
  suggested, or disappear.
* **H5 (Q5).** Design-based methods (uniform-hypergeom, uniform-betting, all ht-*) stay
  valid under both arms: their validity does not depend on the judge. Methods that use
  judge scores in the estimator (PPI++, cluster-PPI++, Rogan–Gladen, naive) can break:
  correlated judge errors understate their variance; informative refusals bias them,
  because transcripts without a score drop out of their estimand.

Results that contradict these expectations will be reported as they are.

## Report order and figures (`scripts/analyze.py`)

1. **H3 first**: validity of `uniform-cp` on E2 (base grid and conditional configurations),
   worst cells, and the E2-minus-E1 cost E[U](uniform-cp) − E[U](uniform-hypergeom) by p, n.
2. Validity table of every (family, design, method, estimand) with the thresholds above;
   failed cells.
3. Confirmatory phase and final verdicts (first phase reported in full).
4. Crossing points under both band hypotheses.

* **Main figure** (`fig_main.png`): panel p = 0.01, sens/spec 0.90/0.98, ρ = 0.1, E1; one
  column per combination (Bonferroni, Fisher, supermartingale product, betting + Šidák);
  top row E[U] vs n (log scale) with ±1 MCSE, bottom row P(U < 3%) vs n; lines for
  uniform (uniform-hypergeom, in every column), Neyman, min-upper and UI-TS greedy.
* `fig_coverage_vs_p.png`: one panel per (design, method, estimand) of the base family,
  coverage of each cell vs p, worst cell per p, 0.95 and the pass threshold.
* `fig_upper_small_multiples.png`: uniform vs best stratified E[U] for every
  (p, sens/spec, ρ).
* `fig_main_informative_bands.png`: the same panel under the monotone-bands arm; the
  crossing point is reported under both band hypotheses.
* **Crossing point** for each (p, sens/spec, ρ): the smallest grid n at which the best
  stratified (design, exact combination) has E[U] below uniform-hypergeom's, and the
  linearly interpolated n between the bracketing grid points; "none" if no crossing in
  [25, 400].

## Known limitations (fixed in advance)

* One population size (N = 865), one band scheme, one heuristic prior; the score shape is
  the same for Y = 0 and Y = 1 beyond the threshold.
* UI-TS evaluated at the final sample; greedy target refreshed every 10 draws.
* E2 versions of the stratified methods are not implemented (docs/math.md §10).
* The calibration logs have one epoch per seed and no labels; ICC between epochs of one
  model could not be measured.

## Real data (separate from the simulation)

The same public logs are the candidate case study; it needs human labels by the user on
one or two dimensions with a written rubric, is not part of this registration, and needs
no API calls.

## Deviations

* **2026-11-24, after the final verdicts (presentation only; no verdict changes):** H3 is
  now partly a theorem (docs/math.md §10). Where CP can fail only at K = 0
  (P_Bin(n,p̄)(X ≤ 1) ≥ α), its E2 coverage is proven for any heterogeneity of the p_s. The
  report presents H3 in three parts:
  * proven in that region;
  * exactly verified on two-level configurations (`scripts/h3_theorem.py`);
  * conjectured elsewhere, with simulated evidence.

  Further exploratory checks, all labeled as not pre-registered, are in
  `docs/results/phase2/exploratory/followup.md`:
  * H3 regions per replicate;
  * the decisive stratum of the Jeffreys/Neyman failures;
  * the p = 20% winners with paired Monte Carlo errors;
  * the Neyman approximation.

  The verdict of `neyman / ht-bonferroni-jeffreys` in the base family is unchanged (8 > 7
  confirmed failures). Its wording changes:
  * registered: "outside the regime it is designed for", reporting the design's n·p = 20;
  * new: "approximate: nominal coverage on average, not cell by cell" (Brown, Cai &
    DasGupta 2001), reporting the decisive stratum's n_eff·p_h. n·p does not explain the
    failures.

  The crossing table compares uniform with the best of the 12 stratified (design, exact
  combination) options, as `analysis.crossing_points` always did. An earlier message to the
  reviewer said "best of 9"; that was a slip in the message, not in the analysis.

* **2026-11-24, level-2 re-run:** the 6 CPU-hour cap was exceeded (estimated 15.9
  CPU-hours for the 54 level-2 cells) with the user's authorization; the analysis is
  unchanged (all level-2 pairs re-run, root seed 20261125, R = 4000, 0.05/k).
* **2026-11-24, found after the first phase (text error, no effect on the analysis):** the
  conditional configurations' seed-rate means are 0.0036 (beta-draw), 0.0058 (one-seed),
  0.0100 (homogeneous) and 0.0104 (few-high), not "0.0058–0.0104" as written above. All are
  ≤ 1%, so the primary-regime membership and thresholds are unchanged.
* **2026-11-24, during the first phase, before any analysis:** the confirmatory phase is
  replaced by the two-level rule of Appendix A (reviewer's decision at the pre-registered
  6 CPU-hour point).
* **2026-11-24, after launch, descriptive only (generator unchanged).** At the reviewer's
  request the calibration ICCs were recomputed as two-way consistency ICC(3,1) with
  seed-bootstrap intervals (`scripts/calibrate_petri.py`, key `icc31`). Between models:
  `concerning` 0.11 [0.02, 0.20], `needs_attention` 0.13 [0.03, 0.24],
  `unprompted_initiative` 0.28 [0.17, 0.40] (one-way values in the table above: 0.10,
  0.12, 0.28). The "same model, repeated runs" row above is superseded: the negative
  one-way ICCs came from a defective run (da-15, 2026-10-09T12: its 50 new transcripts
  score 1 on every behavior dimension; the author re-ran those seeds). On the usable pair
  of runs the same-model ICC(3,1) is small and noisy (e.g. `concerning` −0.03
  [−0.07, 0.00]) and degenerate where only one run varies. Excluding the defective run
  changes the generator's calibrated values by less than 0.01 (P(score = 1 | judge−)
  0.9969 vs 0.9971; P(7–10 | judge+) 0.267 vs 0.260), so the registered generator stands.

## Appendix A: two-level confirmation rule (decision at the 6 CPU-hour point)

Added 2026-11-24 while the first phase was still running, **before `make analyze` and
before any coverage was computed or seen**; committed on its own so that the commit
precedes the analysis. It replaces the confirmatory phase above as the reviewer's decision
at the pre-registered 6 CPU-hour decision point.

**M.** The number of (cell, design, method, estimand) pairs judged in the study, counted
from the design of the study (one replicate per kind of cell, rows counted after the
`relevant` filter; no coverage computed): 26 pairs per cell in the base, judge-seed,
informative-refusal and informative-bands families (11 uniform-design pairs + 3 stratified
designs × 5 combinations), 4 in conditional fix-seeds cells (E2 methods), 17 in
conditional fix-population cells (E1 methods):
M = 180·26 + 90·26 + 90·26 + 20·4 + 20·17 + 5·26 = **9910**.

**Level 1, direct confirmation (no re-run).** For every pair, the exact one-sided binomial
test of H0: coverage ≥ 95% on the first phase, Bonferroni over all M pairs:
c(M) = max{c : P(Bin(1000, 0.95) ≤ c) ≤ 0.05/M}. With M = 9910, 0.05/M = 5.045·10⁻⁶ and
**c(M) = 916** (P(Bin ≤ 916) = 3.85·10⁻⁶; P(Bin ≤ 917) = 6.80·10⁻⁶). A pair with
hits ≤ 916 is a confirmed failure. If a pair has R ≠ 1000 (a method that returned no bound
in some replicate), c is computed the same way for its own R.

**Level 2, re-run.** Only failed pairs with 917 ≤ hits ≤ 935 are re-run: their cells, with
fresh independent random streams (root seed 20261125), R = 4000, confirmed if
P(Bin(4000, 0.95) ≤ hits) ≤ 0.05/k, k = number of level-2 pairs of that (family, design,
method, estimand). A cell is re-run if it holds at least one level-2 pair.

**Final verdict.** The family thresholds of the main criterion are applied to the union of
level-1 and level-2 confirmed failures. The first phase is reported in full.

**Cost.** The cost of the level-2 re-run is estimated after the first-phase analysis; if it
exceeds 6 CPU-hours, the reviewer is asked before it is run.
