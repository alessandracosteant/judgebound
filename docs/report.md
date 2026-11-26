# judgebound — Phase 2 simulation report (draft)

Independent project, not affiliated with Anthropic.

Every number in this report is produced by the scripts named next to it (see
[Reproduction](#11-reproduction)). Pre-registered results and exploratory checks are kept
in separate sections; the exploratory checks were requested after the results were known
and change no verdict.

## 1. Problem and estimands

An LLM-judge audit reports a behavior rate, e.g. "3% of transcripts show deception".
Three things make that number hard to bound honestly at low prevalence:

* the judge errs, with unknown sensitivity and specificity;
* transcripts generated from the same seed instruction are correlated;
* normal-approximation intervals break down when few positives are expected.

judgebound bounds the rate from a sample of human labels, optionally combined with the
judge's scores. The bound depends on which quantity is targeted, so the library makes the
estimand explicit:

**E1, finite.** The share of the N transcripts actually generated that show the behavior,
K/N. The transcripts are fixed. The only randomness is which ones were labeled, so
sampling without replacement and the finite population correction (FPC) apply. Exact
hypergeometric bounds are valid for any population.

**E2, seeds.** The mean behavior rate p̄ = (1/S) Σ p_s of the S seeds that were run, where
p_s is the probability that a transcript from seed s shows the behavior. Re-running the
same seeds would give a different K/N but the same p̄. Dropping the FPC is what switches
from E1 to E2. This is the default for Petri, whose seeds are a fixed list.

**E3, super.** The mean rate E[p_s] over the population of seeds the S seeds were drawn
from. Between-seed variability now adds variance; the intra-seed correlation ρ measures it.
This is the default for Bloom, whose seeds are sampled.

## 2. Pre-registration and deviations

The study design, grid, methods, success criterion and wording of verdicts were registered
in [docs/prereg.md](prereg.md) before any study cell was run. The registration covers:

* the hierarchical generator calibrated on 647 public Petri transcripts;
* 405 cells in five families, R = 1000 replicates per cell;
* the per-cell pass rule hits ≥ 936/1000 and the family thresholds t;
* a two-level confirmation rule (Appendix A), fixed during the first phase before any
  analysis.

Every later change is logged with date and reason under
[Deviations](prereg.md#deviations). In short:

* the level-2 re-run exceeded the 6 CPU-hour cap, with the reviewer's authorization; the
  analysis was unchanged;
* a text error on the conditional configurations' means was corrected, with no effect;
* the descriptive calibration ICCs were recomputed as ICC(3,1); the generator is
  unchanged;
* after the verdicts, H3 was partly proven (§5) and the wording of one verdict changed
  (§3); exploratory checks were added (§9).

### 2.1 Confirmation

| | (cell, design, method, estimand) pairs |
|---|---|
| first-phase failures | 839 |
| confirmed at level 1 (≤ 916/1000 hits, M = 9910, c(M) = 916) | 735 |
| re-run at R = 4000, root seed 20261125 (917–935 hits) | 104, in 54 cells |
| confirmed at level 2 (exact binomial test at 0.05/k) | 91 |
| not confirmed | 13 |

## 3. Verdicts

A method passes a cell if its one-sided 95% upper bound covers the truth in at least 936 of
1000 replicates. A (family, design, method, estimand) group is valid if its confirmed
failures stay within the family threshold t: 7 of 180 cells in the base family, 4 of 90
in the judge arms, 2 of 20 for the conditional configurations, 1 of 5 for the bands arm.
A second threshold applies to the primary regime p ≤ 1%.

Failing groups get one of three labels:

* **outside its assumptions**: the method estimates a different quantity from the target
  (the naive methods bound the judge-positive rate, not the behavior rate);
* **outside the regime it was designed for**: an asymptotic method failing where few
  positives are expected; each such verdict reports n·p, or n_h·p_h for a stratum;
* **approximate**: the method's coverage is nominal on average over p, not cell by cell
  (Brown, Cai & DasGupta 2001); n_h·p_h is reported.

**107 of the 125 groups have no confirmed failure.** These include every exact method in
every family, and `uniform-cp` on E2 (§5). The table lists the 19 groups with at least one
first-phase failure (18 with a confirmed failure):

| family | method [design] | first-phase → confirmed failures | t | primary failures / t_p | verdict | min coverage | n·p of worst cell |
|---|---|---|---|---|---|---|---|
| base | ppi++ | 163 → 162 | 7 | 90 / 4 | outside the regime it was designed for | 0.106 | 0.125 |
| base | cluster-ppi++ | 172 → 172 | 7 | 90 / 4 | outside the regime it was designed for | 0.135 | 0.125 |
| base | rogan-gladen-bootstrap-cluster | 23 → 17 | 7 | 0 / 4 | outside the regime it was designed for | 0.902 | 5 |
| base | rogan-gladen-delta-cluster | 8 → 7 | 7 | 0 / 4 | valid (at the threshold) | 0.918 | 5 |
| base | rogan-gladen-delta | 4 → 3 | 7 | 0 / 4 | valid | 0.916 | 5 |
| base | ht-bonferroni-jeffreys [neyman] | 9 → 8 | 7 | 0 / 4 | approximate | 0.902 | 20; decisive stratum n_eff·p_h 2.3–2.8 (6 of 8 cells, §8.1) |
| base | ht-bonferroni-jeffreys [min-upper] | 4 → 4 | 7 | 1 / 4 | valid | 0.911 | 20 |
| base | naive-wilson | 29 → 27 | 7 | 0 / 4 | outside its assumptions | 0.547 | 5 |
| base | naive-cluster-wilson | 34 → 34 | 7 | 0 / 4 | outside its assumptions | 0.570 | 40 |
| judge-seed | ppi++ / cluster-ppi++ | 90 → 90 each | 4 | 90 / 4 | outside the regime it was designed for | 0.101 / 0.199 | 0.125 |
| judge-seed | ht-bonferroni-jeffreys [neyman / min-upper] | 2 → 2 / 1 → 1 | 4 | 2 and 1 / 4 | valid | 0.905 / 0.935 | 4 |
| informative-refusal | ppi++ / cluster-ppi++ | 90 → 90 each | 4 | 90 / 4 | outside the regime it was designed for | 0.085 / 0.124 | 0.125 |
| informative-refusal | ht-bonferroni-jeffreys [neyman] | 1 → 0 | 4 | 0 / 4 | valid | 0.933 | 4 |
| conditional | ppi++ | 19 → 19 | 2 | 19 / 2 | outside the regime it was designed for | 0.086 | 0.089 |
| informative-bands | ppi++ / cluster-ppi++ | 5 → 5 each | 1 | 5 / 1 | outside the regime it was designed for | 0.218 / 0.419 | 0.25 / 0.5 |

Sources: [validity_final.csv](results/phase2/validity_final.csv),
[confirmation.csv](results/phase2/confirmation.csv).

The Jeffreys label differs from the registered wording ("outside the regime it is designed
for"), which would have reported the design's n·p = 20. That figure does not explain the
failures, so the stratum is reported instead (logged as a deviation).

## 4. Main result

![Main figure](results/phase2/fig_main.png)

The panel is p = 1%, sens/spec 0.90/0.98, ρ = 0.1, E1.

* **Top row:** E[U] against the number of labels n. There is one column per way of
  combining strata; the uniform design is the same curve in every column.
* **Bottom row:** P(U < 3%), the probability that an audit can conclude "below 3%".

E[U] by n:

| n | 25 | 50 | 100 | 200 | 400 |
|---|---|---|---|---|---|
| uniform (hypergeometric), E[U] | 12.54% | 7.10% | 4.37% | 2.71% | 1.88% |
| Neyman + Bonferroni, E[U] | 96.13% | 32.18% | 5.44% | 2.61% | 1.60% |

At n = 200, P(U < 3%) is 0.698 for uniform and 0.773 for Neyman. Uniform has the lower
E[U] up to n ≈ 192; above that, the best stratified option is lower by at most a few
tenths of a point.

Bounding E2 instead of E1 with the same labels (`uniform-cp` vs `uniform-hypergeom`)
costs 0.20–0.37 percentage points of E[U] at p ≤ 1% ([e2_cost.csv](results/phase2/e2_cost.csv)).

## 5. H3: Clopper–Pearson without FPC for E2

H3 was a pre-registered conjecture: Clopper–Pearson without FPC (`uniform-cp`) is valid
for E2. It is now proven up to a rate that depends on n, exactly verified in a wider class
of populations, and conjectural above (docs/math.md §10).

**Proven.** Take a balanced design (m transcripts per seed) and fixed seeds. The number K
of labeled positives then satisfies E[z^K] ≤ (1 − (1 − z) p̄)^n for every z ∈ [0, 1]. The
proof applies Hoeffding's (1963) comparison of sampling without and with replacement to
exp of a sum. At z = 0 this gives
P(K = 0) ≤ (1 − p̄)^n.

CP fails exactly when P_Bin(n,p̄)(X ≤ K) < α, and the binomial cdf decreases in p̄. Hence:

* p̄ ≤ U_CP(0; n) = 1 − α^{1/n}: CP cannot fail (vacuous region).
* U_CP(0; n) < p̄ ≤ U_CP(1; n), with U_CP(1; n) the CP bound for one labeled positive:
  CP can fail only at K = 0, so P(failure) ≤ (1 − p̄)^n < α, for any heterogeneity of the
  p_s (theorem region).
* p̄ > U_CP(1; n): failures are possible at K ≥ 1, and validity is conjectured.

| n | 25 | 50 | 100 | 200 | 400 |
|---|---|---|---|---|---|
| U_CP(0; n) | 11.3% | 5.82% | 2.95% | 1.49% | 0.75% |
| U_CP(1; n) | 17.6% | 9.14% | 4.66% | 2.35% | 1.18% |

In Poisson terms the theorem region is 3.0 ≲ n·p̄ ≤ 4.74.

**Exactly verified.** In two-level configurations, P(K ≤ k) is a finite sum. Over 3555
non-vacuous configurations (2986 of them with failures possible at K ≥ 1), P(failure)
never exceeds the binomial value; the largest ratio is 0.99998
([h3_theorem.json](results/phase2/h3_theorem.json)).

**Conjectural above U_CP(1; n)**, with the simulation evidence below.

How the simulated replicates at p ≤ 1% fall into these regions, classified by each
replicate's realized p̄ ([h3_regions_pooled.csv](results/phase2/exploratory/h3_regions_pooled.csv),
exploratory):

| region | replicates | coverage | observed failure rate | theoretical bound, mean of (1 − p̄)^n |
|---|---|---|---|---|
| vacuous: p̄ ≤ U_CP(0; n) | 265 028 | 1.000 | 0 | 0 (cannot fail) |
| theorem: U_CP(0; n) < p̄ ≤ U_CP(1; n) | 24 824 | 0.981 | 0.019 | 0.022 |
| conjecture: p̄ > U_CP(1; n) | 5 148 | 0.972 | 0.028 | — |

"All positives in one seed" has p̄ ≤ 1/S. That makes it vacuous for n ≲ 3S (n ≤ 516 with
S = 173). The adversarial configurations *one-seed* and *beta-draw* were therefore vacuous
at every n in the grid and tested nothing.

The balanced design is an assumption. With unequal m_s, a uniform sample estimates
Σ m_s p_s / N, and

  Σ m_s p_s / N − p̄ = Cov_emp(m_s, p_s) / m̄,  with m̄ = N/S.

`estimate` checks the logs. With equal m_s it labels `uniform-cp` "proven if true rate
≤ U_CP(1; n)" at the actual n. Otherwise it shows "conjectured" with a single warning that
covers every E2 method. `--balance truncate` keeps the first m_min transcripts of every
seed, by epoch index, which restores the balanced design. In an exact example where seeds
with p_s = 0.5 kept one transcript and seeds with p_s = 0 kept five, the coverage is 0.530
without truncation and 0.979 with it (`tests/test_api.py`). Truncation does not correct for
epochs missing for reasons related to the behavior, such as crashes or timeouts.

## 6. PPI++ at low prevalence

PPI++ and cluster-PPI++ are asymptotic methods, designed for many labeled positives. In
the base family both fail every cell with n·p ≤ 4: 108 of 108 for each, with coverage at most 0.907 at n·p = 4 and as low as 0.106 at
n·p = 0.125 ([ppi_low_np.csv](results/phase2/exploratory/ppi_low_np.csv), per cell in
[ppi_low_np_cells.csv](results/phase2/exploratory/ppi_low_np_cells.csv)).

The main mechanism is the case with no labeled positive among the judged transcripts
(K_lab = 0):

* For PPI++, the estimated covariance between labels and judge is 0. So the tuning
  parameter λ̂ = 0, the estimated variance is 0, and the interval is [0, 0], which does
  not contain a positive rate.
* Cluster-PPI++ estimates λ at the λ = 1 point estimate, as Broska & Howes recommend, so
  λ̂ ≠ 0 and its standard error stays positive, so its interval is not exactly [0, 0].

This happens with probability about (1 − p)^n, which is 0.88 at n·p = 0.125, 0.37 at
n·p = 1, 0.13 at n·p = 2 and 0.018 at n·p = 4. Coverage given K_lab = 0 in the primary
regime is 0.000 (PPI++) and 0.112 (cluster-PPI++).

K_lab = 0 does not account for every failure. Given K_lab ≥ 1 the coverage is 0.967 (PPI++) and 0.968
(cluster-PPI++) in the primary regime
([ppi_coverage_by_klab.csv](results/phase2/exploratory/ppi_coverage_by_klab.csv)), but
the cells with n·p = 4 still cover at most 0.907. The methods also fail most cells with
n·p between 5 and 20, and some up to n·p = 80 (p = 20%, n = 400: 1 of 9 cells for PPI++,
7 of 9 for cluster-PPI++).

## 7. Naive judge rates

The naive bound treats the judge as perfect, so it bounds the judge-positive rate
q = sens·p + (1 − spec)(1 − p), not p. q < p exactly when p > p*, where

  p* = (1 − spec) / ((1 − spec) + (1 − sens)).

On the grid p* is 0.167 (0.90/0.98) and 0.143 (0.70/0.95, 0.97/0.995). This is why the
naive methods fail only at p = 20%.

A more specific judge lowers p*. With sens 0.90 and spec 0.999, p* ≈ 1%: the naive bound
then becomes invalid at the prevalences an audit cares about. This last example is
arithmetic, not a simulated cell.

## 8. Recommendation: label uniformly

**Default: draw the labels uniformly at random.** The reasons, from the exploratory checks
(§9):

* Over the whole base grid, the uniform design's largest regret is 2.71 points of E[U].
  Regret is the gap to the best of 13 (design, combination) options in the same cell. It
  falls to 0.38 points or less at p ≤ 1%.
* Every fixed stratified option has a largest regret of at least 9.7 points; Neyman with
  Bonferroni reaches 84.9.
* At small n a stratified design must spend labels or α on strata that turn out to hold no
  positives.

**Why Neyman catches up at n ≥ 200.** With the calibrated judge, Neyman allocation at
n ≥ 200 labels every transcript outside band "1". These are n_c ≈ 39 of 865, including
refusals and the 2–3 band. It then samples uniformly within band "1", which holds a share
W₁ ≈ 0.955 of the transcripts. Hence

  E[U] ≈ sens·p + W₁·(1 − α^{1/(n − n_c)}),

where the first term is the census of the high bands. With n_c = 39 this gives 5.48%,
2.66% and 1.69% at n = 100, 200 and 400, against 5.44%, 2.61% and 1.60% observed
([neyman_intuition.csv](results/phase2/exploratory/neyman_intuition.csv)). The
approximation always overestimates, which is consistent with ignoring the FPC in band "1".
Stratification helps only once the high bands can be censused, and then by a few tenths of
a percentage point at p = 1%.

**Where stratification wins clearly: high prevalence with an accurate judge.** At p = 20%,
sens/spec 0.97/0.995, ρ = 0.1, adaptive designs beat uniform from n = 50:

* min-upper with the supermartingale product at n = 50 (1.08 ± 0.20 points);
* UI-TS greedy with Bonferroni at n = 100 and 200 (2.35 ± 0.13 and 2.12 ± 0.09).

These are paired differences ± 1 MCSE. With 0.90/0.98 the gain below n = 400 is
0.25–0.28 points (1.7 and 3.0 MCSE). With 0.70/0.95 uniform is better until n = 400.

### 8.1 Jeffreys within a Neyman design

Jeffreys's zero-event upper bound is ≈ χ²₁(1 − α′)/(2n), against CP's ln(1/α′)/n. When a
stratum's expected count falls between the two, the bound fails whenever that stratum has
no labeled positive. Without FPC the window is 1.92 < n·p ≤ 3.00 at α′ = 0.05, and the
failure probability there is up to e^{−1.92} = 0.147.

The FPC widens the window. Jeffreys uses n_eff = n_h(N_h − 1)/(N_h − n_h), which corrects
the variance but not the zero-event tail:

  P(x_h = 0) = C(N_h − M, n_h)/C(N_h, n_h) ≈ (1 − f)^M > e^{−n_eff·π},

with f = n_h/N_h and π = M/N_h. Exactly, for N_h = 825 and α′ = 0.05, on the n_eff·π scale
([jeffreys_fpc_window.csv](results/phase2/exploratory/jeffreys_fpc_window.csv)):

| n_h | window | largest failure probability |
|---|---|---|
| 50 | (1.88, 2.96] | 0.148 |
| 200 | (1.91, 3.20] | 0.188 |
| 350 | (1.92, 3.68] | 0.190 |

The lower edge stays near 1.9; the upper edge grows with f. A stratum bounded at α′ = 0.05
can therefore fail with probability up to about 0.19.

In all 8 failing cells the decisive stratum is band "1". Its α′ is 0.05 because it is the
only stratum sampled but not censused.

* **6 cells:** 90–99.6% of the failures have zero labeled positives in that stratum
  (N_h ≈ 685–796, n_h ≈ 116–331). The stratum's n_eff·p_h has median 2.25–2.80, inside
  the window.
* **2 cells:** the failures have a median of 2 events, the known oscillation of Jeffreys
  coverage at small counts.

In 90–96% of the failures of the first 6 cells, the exact bound at the same α′ would have
covered that stratum (U_Jeffreys < K_h ≤ U_exact). Source:
[jeffreys_neyman_cells.csv](results/phase2/exploratory/jeffreys_neyman_cells.csv),
level-2 data, R = 4000.

## 9. Exploratory checks (not pre-registered)

Requested after the first-phase results. They change no verdict. Files:
[exploratory.md](results/phase2/exploratory/exploratory.md),
[followup.md](results/phase2/exploratory/followup.md).

* **D1, H3 vacuity.** H3 is non-vacuous in 103/180 base cells, 26/90 judge-seed, 25/90
  informative-refusal, 2/5 bands and 2/20 conditional cells. The minimum coverage on the
  non-vacuous cells is 0.945. Replicates are classified into regions in §5.
* **D2, power of the software test.** A failure of an exact method was possible only when
  its zero-positive bound was below the truth.
  * At p ≤ 1%: in 0.5–22% of replicates.
  * In the *one-seed* and *beta-draw* conditional configurations: never for the
    stratified designs; for `uniform-hypergeom` and `uniform-betting`, in 20% of the
    *one-seed* replicates (averaged over n) and never in *beta-draw*.
* **D3, PPI++ by K_lab.** §6.
* **D4, Fisher versus Bonferroni.** With Neyman, only one stratum is sampled but not
  censused (H′ = 1) in 74%, 98% and 100% of replicates at n = 100, 200 and 400. Fisher and
  Bonferroni then both reduce to the exact single-stratum bound, hence their equal results.
  No fallback exists in the code.
* **D5, regret.** §8; table in [regret_points.csv](results/phase2/exploratory/regret_points.csv).
* **D6, crossing points at ρ = 0.1.** The table gives the interpolated n at which
  stratification overtakes uniform, as "best of the 12 stratified (design, exact
  combination) options / fixed Neyman + Bonferroni". Source:
  [crossing_fixed_vs_best.csv](results/phase2/exploratory/crossing_fixed_vs_best.csv).

  | p \ (sens, spec) | (0.70, 0.95) | (0.90, 0.98) | (0.97, 0.995) |
  |---|---|---|---|
  | 0.5% | 353 / 353 | 212 / 212 | 171 / 171 |
  | 1% | 312 / 312 | 192 / 192 | 157 / 157 |
  | 5% | 199 / 200 | 176 / 187 | 134 / 169 |
  | 20% | 365 / 389 | 83 / 388 | ≤ 25 / 384 |

  Under the monotone-bands arm (p = 1%, 0.90/0.98) the crossing is 187, against 192 with
  the calibrated bands. Both lie in the same grid interval (100–200): no detectable shift.
  That arm covers one configuration only. At p = 20% the gap between "best of 12" and
  fixed Neyman is real for 0.97/0.995 (§8) and not resolved for 0.90/0.98, where the 83 is
  an interpolation between differences of 1.7 and 3.0 MCSE.
* **D7, stopping early: a negative result.** Rule: label uniformly and stop at the first
  t with U_t ≤ target, else at the budget n_max. For the bound to stay valid at a
  data-dependent stop it must be time-uniform: here, a betting bound whose bets are fixed
  for n_max. Setting: E1, p = 1%, N = 865, R = 1000
  ([early_stopping.csv](results/early_stopping.csv)).

  | target | n_max | P(target reached) | E[n_stop] | 80% quantile of n_stop | fixed n with P(U_hypergeom ≤ target) = 0.8 |
  |---|---|---|---|---|---|
  | 3% | 400 | 0.697 | 246 | 400 | 274 |
  | 3% | 865 | 1.000 | 279 | 426 | 274 |
  | 5% | 400 | 0.996 | 117 | 172 | 116 |
  | 5% | 865 | 1.000 | 131 | 188 | 116 |

  Coverage at the stopping time is 1.000, and 0.952–0.988 over the whole path. Stopping
  early never needs fewer labels than the fixed design, so `label --target` was not added.

  The reason is K = 0. With no labeled positive, no valid bound from n labels can be
  below 1 − α^{1/n}: for any rate p below that value, P(K = 0) = (1 − p)^n exceeds α.
  Clopper–Pearson attains this bound, and so does the hypergeometric bound with its FPC
  in E1. At p = 1% most audits reach the target with zero or one positive, where the
  fixed exact bound is already the smallest possible. A time-uniform bound pays for
  holding at every t, so it reaches the same value later.

## 10. Limitations

* One population size, N = 865 (S = 173 seeds × 5 epochs), one band scheme, one
  allocation prior.
* Balanced design: equal transcripts per seed. H3 and its theorem assume it (§5).
* The generator's judge-score shape is calibrated on 647 public Petri transcripts, which
  have no human labels. The shape beyond the threshold is assumed equal for Y = 0 and
  Y = 1, except in the monotone-bands arm, which covers a single configuration.
* For exact methods the simulation tests the software, not the theory. D2 measures how
  often it could have detected a bug.
* No real human labels have been collected yet.
* Stratified methods target E1 only. E2 versions are not implemented.

## 11. Reproduction

* The first phase ran at commit `2667571`, root seed 20261124, R = 1000.
* The level-2 re-run used root seed 20261125, R = 4000: 51 cells at `ca1ad8f` and 3 at
  `e9833e8`. The simulation code is identical between those commits.
* Versions are stamped in every result file
  ([provenance.json](results/phase2/provenance.json)). The run manifests record the hashes
  from before two history rewrites that changed only the author e-mail and the
  commit-message trailers;
  [provenance.md](provenance.md) maps them to the hashes above, with identical trees.

```bash
make reproduce          # plan reference, calibration, Bloom design effect, H3 exact check
make simulate           # first phase (~21 CPU-hours; resumable)
make confirm            # level-2 re-run + final analysis (tables, figures)
make exploratory        # exploratory checks (replays the random streams)
```

## References

See [docs/math.md](math.md#references).

## Corrections

If you are an author of a method evaluated here and find an error in how it was
implemented or described, please open an issue; corrections will be made publicly and
logged in the CHANGELOG.
