# Math behind judgebound

Notation. N judged transcripts, indexed i; seed (cluster) g = 1..G with m_g transcripts.
Judge score s_i ∈ {1..10}; rescaled f_i = (s_i − 1)/9 ∈ [0, 1]; with a threshold t,
judge verdict J_i = 1{s_i ≥ t}. Human label Y_i ∈ {0, 1}, observed on n labeled
transcripts (ξ_i = 1). Target: the behavior rate p (a prevalence).

Three estimands are kept apart throughout (`estimands.py`, `--estimand`):

* **E1 finite** p_N = K/N = (1/N) Σ_i Y_i, the rate among the N transcripts you ran;
* **E2 seeds** p̄_S = (1/S) Σ_s p_s, the mean behavior rate of the S seeds that were run,
  p_s = P(a transcript of seed s shows the behavior);
* **E3 super** p = E[p_s], the mean rate of the distribution the seeds came from.

Every method declares which of them it targets (and whether exactly, asymptotically,
approximately, or by conjecture); coverage is only measured on declared estimands.

**Default bound: one-sided.** A safety claim is "the rate is at most U". All bounds are
one-sided 95% upper bounds unless `--sides two`; then each end of a two-sided 95% interval
is a 97.5% one-sided bound. A one-sided 95% bound equals the upper end of a two-sided 90%
interval (tested for every estimator).

Bibliographic details marked TODO were not verified against the original publication.

---

## 1. Naive (judge-only) rates — `estimators/naive.py`

**Estimand.** The judge-positive rate q = E[J] (or E[f]), *not* p.

**Wilson interval** (Wilson 1927). Invert the score test |p̂ − q| ≤ z √(q(1−q)/n):

  center = (p̂ + z²/2n) / (1 + z²/n),  half = z √(p̂(1−p̂)/n + z²/4n²) / (1 + z²/n).

**CR1 cluster-robust SE** (Cameron & Miller 2015). For the mean x̄ with residual sums
e_g = Σ_{i∈g} (x_i − x̄):

  V̂ = (G/(G−1)) · Σ_g e_g² / n², interval x̄ ± t_{G−1, 1−α/2} √V̂.

Equal to statsmodels OLS-on-a-constant with `cov_type="cluster"` (tested via `errorbars`).

**Clustered Wilson** (Korn & Graubard 1998, TODO: verify volume/pages). Replace n by the
effective size n_eff = p̂(1 − p̂)/V̂ (capped at n) and z by t_{G−1}. Same construction as
`inspect_ai.scorer.ci_wilson(cluster=…)` (tested to 1e-12).

## 2. Rogan–Gladen — `estimators/rogan_gladen.py`

With sensitivity Se = P(J=1 | Y=1) and specificity Sp = P(J=0 | Y=0):

  q = Se·p + (1 − Sp)(1 − p)  ⇒  p = (q + Sp − 1) / (Se + Sp − 1)   (Rogan & Gladen 1978).

Defined only when the Youden index Se + Sp − 1 > 0. Se and Sp are estimated on the labeled
transcripts (uniform random subset), q on all judged transcripts; the point estimate is
clipped to [0, 1].

**Delta method.** With D = Se + Sp − 1:
∂p/∂q = 1/D, ∂p/∂Sp = (1 − p)/D, ∂p/∂Se = −p/D, hence

  Var(p̂) ≈ [Var(q̂) + p² Var(Ŝe) + (1 − p)² Var(Ŝp)] / D²,

with Var(Ŝe) = Se(1−Se)/n₁, Var(Ŝp) = Sp(1−Sp)/n₀ (n₁, n₀ labeled positives/negatives),
Var(q̂) cluster-robust (CR1) when seeds are given. The three estimates are treated as
independent (they share the labeled transcripts; the covariance is O(n/N) and ignored).

**Cluster bootstrap.** Resample seeds with replacement, recompute q̂, Ŝe, Ŝp, p̂;
percentile interval. Draws where Se or Sp is undefined or D ≤ 0 are set to 0 or 1
alternately (maximally uninformative) and counted.

Known weakness (why p ≤ 1% is hard): n₁ ≈ n·p, so with 50 labels at p = 1% the expected
number of labeled positives is 0.5; Se is usually unestimable.

## 3. PPI++ — `estimators/ppi.py::ppi_mean`

(Angelopoulos et al. 2023; Angelopoulos, Duchi & Zrnic 2024.) Labeled set L (|L| = n),
unlabeled set U (|U| = N_u, the *other* judged transcripts):

  θ̂_λ = λ · mean_U(f) + mean_L(Y − λ f).

Unbiased for any fixed λ (the two λ terms have the same expectation). Variance

  Var(θ̂_λ) = Var(Y − λf)/n + λ² Var(f)/N_u,

minimized at λ* = Cov(Y, f) / ((1 + n/N_u) Var(f)). As in `ppi_py`, λ̂ uses the labeled
covariance and the pooled variance of f, clipped to [0, 1]; interval θ̂ ± z·SE (normal).
λ = 0 gives the labels-only mean, λ = 1 classic PPI. Tested to 1e-12 against `ppi_py`.

## 4. Cluster-Robust PPI++ — `estimators/ppi.py::cluster_ppi_mean`

Implements Broska & Howes (2026, arXiv:2610.09601), Section 2, without changes.
Assumptions (theirs): seeds are i.i.d.; within a seed every transcript is labeled with
the same probability, independently of the data. Estimand: the unit-level superpopulation
mean θ* = E[Σ_i Y_gi] / E[m_g].

Per seed g, with θ̂ the PPI++ estimate and θ̂_f = mean of f over all n + N_u transcripts:

  ε̂_g = Σ_i ξ_gi (Y_gi − θ̂),
  Ẑ_g = Σ_i (ξ_gi − (n/N_u)(1 − ξ_gi)) (f_gi − θ̂_f),
  Σ̂ = (1/G) Σ_g [ε̂_g², ε̂_g Ẑ_g; Ẑ_g ε̂_g, Ẑ_g²].

Variance (their eq. variance-est): σ̂²_λ = (G/n)(Σ̂₁₁ − 2λΣ̂₁₂ + λ²Σ̂₂₂), SE = σ̂_λ/√n, i.e.

  SE² = (1/n²) Σ_g (ε̂_g − λ Ẑ_g)².

Power tuning (eq. lambda-hat): λ̂ = Σ̂₁₂/Σ̂₂₂, computed at the λ = 1 estimate, *not*
clipped. Interval θ̂ ± z·SE (their Remark: normal).

Checks: one transcript per seed reduces to PPI++'s variance (their Example 1; tested to
1% relative at n = 2000); λ = 0 gives the CR0 SE of the labeled mean (tested exactly
against `errorbars`' CR1 × √((G−1)/G)).

## 5. Exact bounds — `estimators/bounds.py`

**Clopper–Pearson** (Clopper & Pearson 1934): upper bound for x successes in n draws at
one-sided level α is the Beta(x + 1, n − x) upper α quantile.

**Hypergeometric (exact finite-population)**: n of N transcripts drawn without
replacement, K positive, X ~ Hypergeometric(N, K, n). Upper bound

  K_U(x) = max{K : P_K(X ≤ x) > α},

which satisfies P_K(K_U(X) ≥ K) ≥ 1 − α for every K, at every n. Tested exhaustively
(all K) for small N. A census (n = N) gives K exactly.

**Rule of three.** x = 0: P_K(X = 0) ≈ (1 − K/N)ⁿ ≈ (1 − p)ⁿ. Setting it to α gives
p_U = 1 − α^{1/n} ≈ −ln(α)/n; for α = 0.05, −ln 0.05 = 2.996 ≈ 3, so p_U ≈ 3/n
(Hanley & Lippman-Hand 1983, TODO: verify).

**Jeffreys** (Brown, Cai & DasGupta 2001): Beta(x + ½, n − x + ½) quantiles; lower bound 0
at x = 0, upper bound 1 at x = n. Finite-population correction through
n_eff = n(N − 1)/(N − n), x_eff = x·n_eff/n, which equates the binomial variance at
n_eff with the without-replacement variance p(1−p)/n · (N−n)/(N−1). Approximate.

*Where Jeffreys fails at zero events.* The Beta(½, n + ½) upper quantile at level α is
≈ χ²₁(1 − α)/(2n), against CP's ≈ ln(1/α)/n.

| α | Jeffreys | CP |
|---|---|---|
| 0.05 | 1.92/n | 3.00/n |
| 0.0125 | 3.12/n | 4.38/n |

If the expected count n·p lies between the two thresholds, the bound fails whenever x = 0,
with probability ≈ e^{−np}. Without FPC that is up to 0.147 at α = 0.05 and up to 0.044 at
α = 0.0125.

*With the FPC.* n_eff = n(N − 1)/(N − n) corrects the variance, not the zero-event tail.
With M positives in a stratum of N_h and n_h labels (f = n_h/N_h, π = M/N_h),

  P(x_h = 0) = C(N_h − M, n_h)/C(N_h, n_h) ≈ (1 − f)^M > e^{−n_eff·π},

because −ln(1 − f) < f/(1 − f). The bound fails when n_eff·π passes Jeffreys's threshold
(about χ²₁(1 − α)/2, as before), but the exact bound keeps covering further than ln(1/α).
The window is therefore wider, and the failure probability inside it is larger, than
without FPC. The upper edge depends on f.

Exact values for N_h = 825 at α = 0.05, with edges on the n_eff·π scale
(`scripts/exploratory_followup.py`, `jeffreys_fpc_window`):

| n_h | window | largest failure probability |
|---|---|---|
| 50 | (1.88, 2.96] | 0.148 |
| 200 | (1.91, 3.20] | 0.188 |
| 350 | (1.92, 3.68] | 0.190 |

At α = 0.0125 the largest failure probabilities are 0.048–0.063. So with the FPC, a stratum
whose bound uses α = 0.05 fails with probability up to about 0.19.

Jeffreys has nominal coverage on average over p, not at every p (Brown, Cai & DasGupta
2001). In a stratified design, the stratum's n_h·p_h (or n_eff·p_h) decides, not the
design's total n·p.

## 6. Stratified Horvitz–Thompson — `estimators/stratified.py`

Strata h (bands of s, plus "missing"), sizes N_h, n_h drawn uniformly without
replacement, x_h positives. Inclusion probability π_i = n_h/N_h, so the Horvitz–Thompson
estimator (Horvitz & Thompson 1952)

  p̂ = (1/N) Σ_{i labeled} Y_i/π_i = (1/N) Σ_h N_h x_h/n_h

is unbiased for p_N: E[x_h/n_h] = K_h/N_h for SRS within stratum.

**Bounds.** Let H′ = number of strata with 0 < n_h < N_h. Each gets one-sided bounds at
level α/(2H′) (hypergeometric or Jeffreys-FPC); a census stratum contributes K_h exactly;
an unlabeled stratum contributes [0, N_h]. Sum and divide by N. By Bonferroni,
P(all H′ upper bounds hold) ≥ 1 − α/2, so the summed upper bound covers p_N with
probability ≥ 1 − α/2 for every population; same for the lower side. With hypergeometric
bounds this is finite-sample valid. Clusters do not enter: for p_N the only randomness
is the draw.

Cost of Bonferroni: with H′ = 2, each stratum's bound is at α/4 instead of α/2, which is
why stratifying can *raise* the bound at small budgets (see `judgebound plan`).

## 7. Allocation — `sampling.py`

**Neyman** (Neyman 1934): minimize Var(p̂) = Σ_h (N_h/N)² S_h²/n_h (ignoring FPC) subject
to Σ_h n_h = n. Lagrangian: ∂/∂n_h [(N_h/N)² S_h²/n_h + μ n_h] = 0 ⇒ n_h ∝ N_h S_h, with
S_h = √(p_h(1−p_h)) for a binary outcome.

**Min-upper.** Minimize the expected reported upper bound
Σ_h E_{K_h}[K_U,h(X_h; n_h)] with K_h = p_h N_h from priors and α split over all
non-empty strata (a fixed proxy for the estimator's split). The objective is a sum of
per-stratum terms, so the integer optimum is found exactly by dynamic programming over
strata (knapsack). Every non-empty stratum gets ≥ 1 label when the budget allows.

Validity never depends on the priors: they change n_h, and the estimator uses the actual
n_h/N_h.

## 8. Planning — `plan.py`

Default: one-sided 95% (`--sides two` for the upper end of a two-sided interval).
E[upper] for a uniform draw: Σ_x P(X = x) K_U(x)/N with X ~ Hypergeometric(N, pN, n),
linear interpolation for non-integer pN. Stratified designs: two strata judge+/judge−
with N₊ = round(N(Se·p + (1−Sp)(1−p))), K₊ = N·p·Se, K₋ = N·p·(1−Se).

Superpopulation approximation: Clopper–Pearson with Kish's effective size
n/(1 + (m̄ − 1)ρ) (Kish 1965), m̄ = n / E[seeds hit], E[seeds hit] = G(1 − (1 − 1/G)ⁿ).

## 9. Paired comparison — `compare.py`

Per-seed means for each model, paired over shared seeds; paired t, McNemar and power from
`errorbars` (Miller 2024). n per arm = (z_{α/2} + z_β)² · 2V(1 − ρ) / Δ².

## 10. Estimands and the finite population correction

With S seeds and m transcripts each (N = Sm), and labels drawn uniformly:

* For **E1** the population is fixed; the label count X is Hypergeometric(N, K, n), and the
  exact bound is the hypergeometric one (§5). Its variance carries the finite population
  correction (N − n)/(N − 1).
* For **E2** the seeds are fixed but each transcript is a fresh draw Y ~ Bernoulli(p_s):
  even a census (n = N) would leave Var(K/N) = Σ_s m p_s(1−p_s)/N² > 0 around p̄_S. The
  FPC is exactly the term that pretends this variability away, so *dropping it* is the
  switch from E1 to E2. Labels drawn uniformly from the transcripts are then (approximately,
  ignoring the without-replacement choice of transcripts) independent Bernoulli(p_{s(i)})
  with heterogeneous probabilities and mean p̄_S.
* For **E3** the seeds are also random: Var(p̄_S) = Var(p_s)/S adds a between-seed term,
  which the ICC ρ measures; Kish's design effect 1 + (m̄ − 1)ρ (Kish 1965) scales the
  variance of a mean over clustered labels.

**Hoeffding (1956) and the conjecture tested in Phase 2.** For a sum X of independent
Bernoulli(p_i) with mean p̄ = (1/n) Σ p_i (a Poisson-binomial variable), Hoeffding (1956)
shows that the distribution of X is more concentrated than Binomial(n, p̄): for c ≤ np̄ − 1,
P(X ≤ c) ≤ P(Bin(n, p̄) ≤ c), and symmetrically in the upper tail (TODO: verify the exact
statement and conditions against the paper). Heterogeneity can only shrink the tails. This
suggests that the Clopper–Pearson bound computed *as if* the labels were binomial with no
FPC stays conservative for E2. It is a conjecture here, not a theorem we rely on: the
inequality is stated for tails beyond the mean, and our labels are not exactly
independent (transcripts are drawn without replacement, so two labels can share a seed).
`uniform-cp` is declared for E2 with guarantee "conjectured" and its E2 coverage is a
pre-registered secondary hypothesis (docs/prereg.md).

**A proven case: failures only at K = 0** (added after the Phase 2 results).

*Setting.* S seeds with fixed rates p_s, m transcripts each (balanced, N = Sm), every
transcript Y_i ~ Bernoulli(p_{s(i)}) independently, n transcripts labeled uniformly
without replacement, K = labeled positives, p̄ = (1/S) Σ_s p_s.

*Lemma.* For every z ∈ [0, 1], E[z^K] ≤ (1 − (1 − z) p̄)^n.

*Proof.* Given the labeled set L (n distinct transcripts, independent Y's),
E[z^K | L] = Π_{i∈L} (1 − (1 − z) p_{s(i)}) = exp(Σ_{i∈L} a_i) with
a_i = log(1 − (1 − z) p_{s(i)}), fixed numbers attached to the N transcripts. L is a sample
without replacement from them and exp is continuous and convex, so by Hoeffding (1963,
Theorem 4) E[exp(Σ_{i∈L} a_i)] ≤ E[exp(Σ_{j≤n} a_{J_j})] with J_1..J_n i.i.d. uniform on
{1..N} (sampling with replacement). The right side is ((1/N) Σ_i e^{a_i})^n =
(1 − (1 − z)(1/N) Σ_i p_{s(i)})^n, and the transcript average of p_{s(i)} equals p̄ because
every seed has m transcripts. When some p_s = 1 and z = 0, a_i = −∞; both sides are
polynomials in z, so the inequality at z = 0 follows by letting z → 0+. ∎

In words, K is larger than Bin(n, p̄) in the Laplace transform order. At z = 0:
P(K = 0) ≤ (1 − p̄)^n.

*Corollary.* The one-sided CP upper bound fails, U(K) < p̄, exactly when
P_Bin(n,p̄)(X ≤ K) < α. This holds because U(k) solves P_Bin(n,U)(X ≤ k) = α and that cdf is
decreasing in the rate. Write k* for the largest such k. If P_Bin(n,p̄)(X ≤ 1) ≥ α, then
k* ≤ 0 and
P(failure) = P(K = 0) ≤ (1 − p̄)^n = P_Bin(failure) < α, for any heterogeneity of the p_s.

*Closed form of the regime.* The binomial cdf F_{n,p}(k) decreases in p, and U_CP(1; n),
the CP upper bound for one positive in n labels, solves F_{n,U}(1) = α. Therefore

  P_Bin(n,p̄)(X ≤ 1) ≥ α  ⟺  p̄ ≤ U_CP(1; n).

So the coverage of `uniform-cp` for E2 is proven, for any seed heterogeneity and equal
transcripts per seed, whenever the true rate is at most U_CP(1; n) (α = 0.05):

| n | 25 | 50 | 100 | 200 | 400 |
|---|---|---|---|---|---|
| U_CP(1; n) | 17.6% | 9.14% | 4.66% | 2.35% | 1.18% |

`estimate` prints this value for the actual n (`labels_only.cp_proven_up_to`), and shows
"conjectured" with a warning when seeds have unequal numbers of transcripts.

How far the corollary reaches:

* In the Poisson limit the condition P_Bin(n,p̄)(X ≤ 1) ≥ α is n p̄ ≤ λ* = 4.744
  (e^{−λ}(1 + λ) = 0.05).
* Exactly, at p̄ = 1% it holds up to n = 472, and at p̄ = 0.5% up to n = 946 > N.
* The failure set is empty (vacuous) when (1 − p̄)^n ≥ α, that is n p̄ ≲ 3.

So the theorem covers 3 ≲ n p̄ ≤ 4.74, the band in which the primary regime (p ≤ 1%,
n ≤ 400) is non-vacuous. "All positives in one seed" has p̄ ≤ 1/S and is vacuous for
n ≤ log α / log(1 − 1/S): n ≤ 516 ≈ 3S for S = 173.

Outside this band (k* ≥ 1), H3 remains a conjecture. Laplace order does not imply the tail
inequality P(K ≤ k) ≤ P_Bin(X ≤ k) for k ≥ 1.

*Unequal seeds and `--balance truncate`.* With m_s transcripts in seed s (N = Σ m_s,
m̄ = N/S), a uniform sample targets the transcript-weighted mean, and

  Σ_s m_s p_s / N − p̄ = Cov_emp(m_s, p_s) / m̄,

with Cov_emp(m_s, p_s) = (1/S) Σ_s (m_s − m̄)(p_s − p̄). Keeping the first m_min = min_s m_s
transcripts of every seed, by epoch index, makes the design balanced. Given the seeds the
epochs are i.i.d., so the p_s do not change, and the lemma applies to the kept
transcripts. A uniform sample restricted to that fixed subset is, given its size, a
uniform sample of the subset. This holds only if the missing epochs are missing for
reasons unrelated to the behavior.

*Several dimensions, one sample.* The uniform sample is drawn without looking at any
score, so each dimension's bound keeps its marginal guarantee. For all D bounds to hold
together, Bonferroni uses α/D per dimension. At zero labeled positives the CP bound
ln(1/α)/n then becomes ln(D/α)/n, a factor ln(D/α)/ln(1/α): 1.23 for D = 2, 1.37 for
D = 3, 1.54 for D = 5 at α = 0.05.

*Exact check* (`scripts/h3_theorem.py`, `tests/test_h3_theorem.py`). The check uses
two-level configurations with S = 173 and m = 5: j seeds at p_h and the rest at p_l.

* H, the number of labeled transcripts from the high seeds, is
  Hypergeometric(N, jm, n). Given H = h, K = Bin(h, p_h) + Bin(n − h, p_l). So P(K ≤ k) and
  E[z^K] are finite sums.
* The grid has 7344 configurations: j ≤ 170, p_l ∈ {0, 0.001, 0.003}, p_h ≤ 1, n ≤ N.
  Of these, 3555 have a non-vacuous failure set, including 2986 with k* ≥ 1.
* In every one, P(failure) ≤ P_Bin(n,p̄)(X ≤ k*). The largest ratio is 0.99998 and the
  largest failure probability is 0.0499.
* The lemma's inequality holds on a 21-point z grid up to rounding (2e−16).
* The tests also check the lemma by full enumeration on arbitrary (not two-level) small
  populations.

*Literature* (searched before writing this, not exhaustive). The tools are classical:

* Hoeffding (1963, Theorem 4): convex functions of sums without replacement versus with
  replacement.
* Hoeffding (1956): a sum of independent heterogeneous Bernoullis is less spread than
  Bin(n, p̄). For c ≤ np̄ − 1, P(X ≤ c) ≤ P_Bin(n,p̄)(X ≤ c), as restated in Tang & Tang
  (2023, Theorem 2.1) (TODO: verify against the 1956 paper).
* Kemperman (1973) and Greene & Wellner (2017): convex-order extremality of the
  hypergeometric among [0, 1] populations.

None of these is stated for our mixture, a sample without replacement from transcripts
whose outcomes are independent heterogeneous Bernoullis. Hoeffding (1956) alone does not
give the corollary: it applies given L, with the random mean p̄_L, and averaging
(1 − p̄_L)^n over L goes the wrong way by Jensen's inequality. We found no source for the
lemma in this form and present it as a short consequence of Hoeffding (1963), not as a new
result (TODO: ask a specialist whether it is folklore).

**How E1 methods extend to E2 (not implemented).** Any valid E1 upper bound U₁ at level
α₁ can be turned into an E2 bound by a union bound: given the seeds, K = Σ Y_i is a sum of
N independent Bernoullis with mean N p̄_S, so by Hoeffding's (1963) inequality
P(p_N ≤ p̄_S − ε) ≤ exp(−2Nε²); then U₁ + √(log(1/α₂)/(2N)) is a level α₁ + α₂ bound for
E2. With N = 865 and α₂ = 0.01 the added margin is ≈ 0.052, far too large at p ≤ 1%;
a Bernstein-type margin would be smaller. Documented as a possible extension only.

## 11. Union-intersection tests for stratified samples (RLA literature) — `estimators/rla.py`

Strata h with N_h items, n_h drawn without replacement, K_h positives (unknown). For the
global null "K ≥ k", write it as the union over allocations (k_h) with Σ_h k_h ≥ k of the
intersection nulls ∩_h {K_h ≥ k_h} (Ottoboni et al. 2018; Spertus & Stark 2022).
The global null is rejected iff *every* intersection null in the union is rejected, i.e.
iff the largest intersection P-value is ≤ α. The upper bound is the largest k not rejected.

Binary labels and a few small strata make the boundary of the union finite and small, so
it is enumerated exactly (Spertus, Sridhar & Stark 2024, "small K, small N, discrete
support"): with per-stratum evidence e_h(k_h) (larger = more against "K_h ≥ k_h"), the
minimum of Σ_h e_h(k_h) over Σ k_h = k is a min-plus convolution, and a suffix minimum over
k ≥ k handles the union over Σ k_h ≥ k without assuming monotonicity.

**(a) Fisher combination** (SUITE; Ottoboni et al. 2018): p_h(k_h) = P(X_h ≤ x_h | K_h = k_h),
the exact hypergeometric P-value; reject the intersection when
−2 Σ_h log p_h(k_h) ≥ χ²_{2H′, 1−α}, H′ = strata sampled but not censused. Valid because the
p_h are independent across strata and super-uniform (−2 log p_h is then stochastically
smaller than χ²₂). With one stratum it reduces exactly to the hypergeometric bound (tested).
Exhaustive check: coverage ≥ 95% for every (K₁, K₂) in a two-stratum population (tested).

**(b) Product of test supermartingales** (Spertus & Stark 2022, P_M*; Spertus, Sridhar &
Stark 2024, UI-TS). Within stratum h, on X = 1 − Y and the null mean η = (N_h − k_h)/N_h:

  M_t(η) = Π_{i ≤ t} (1 + λ_i (X_i − η_i)),  η_i = (N_h η − Σ_{j<i} X_j)/(N_h − i + 1),

a nonnegative supermartingale under "mean ≤ η" when 0 ≤ λ_i ≤ 1/η_i is predictable.
Bets: AGRAPA (Waudby-Smith & Ramdas 2024), λ_i = 0 ∨ (μ̂ − η_i)/(σ̂² + (μ̂ − η_i)²) ∧ c/η_i
with the without-replacement conditional mean estimate, one pseudo-observation at
(½, ¼), c = 0.75; no bet when η_i ≥ 1 (null certainly true). The product over independent
strata is a test supermartingale for the intersection null; reject when Π_h M_h ≥ 1/α.
For a fixed sample we evaluate the product at the end (valid by Markov's inequality,
E[M_n] ≤ 1); evaluating the running maximum would require a single interleaving and is
left to the sequential use (`label --until-upper`, not implemented). Verified against
confseq's `betting_mart` to 1e-10.

Stratum selection (adaptive design `uits-greedy`): Spertus, Sridhar & Stark's "greedy" rule
— after a round-robin warm-up of 2 draws per stratum, draw from the stratum whose past
TSM factors Z at the currently minimizing intersection null η* have the largest
mean(Z) + 2·sd(Z)/√T. Our application detail: η* is the allocation binding the null
"K ≥ K_U" at the current upper bound K_U, recomputed every 10 draws (the paper recomputes
every draw; we do it every 10 for speed). Selection uses only past data, so validity holds.

**(c) Betting confidence bounds without replacement** (Waudby-Smith & Ramdas 2020; 2024):
one-sided capital process on X with predictable-mixture bets
λ_i = √(2 log(1/α)/(n σ̂²_{i−1})) ∧ 1 (regularized σ̂²); the null mean m is rejected if the
capital ever reaches 1/α (Ville's inequality). The lower bound on mean(X) over the exact
grid k/N gives an upper bound on K. Verified against confseq. For several strata the
per-stratum bounds are combined with Šidák's correction α_h = 1 − (1 − α)^{1/H′} and summed
("combining confidence bounds", Spertus, Sridhar & Stark 2024, §3.1).

**Estimand.** All three target E1 (finite population, sampling without replacement).
§10 describes the only extension to E2 we know to be valid.

## 12. Simulation design

See docs/prereg.md (hierarchical generator, grid, metrics, success criterion).

---

## References

* Angelopoulos, A. N., Bates, S., Fannjiang, C., Jordan, M. I., & Zrnic, T. (2023).
  Prediction-powered inference. *Science*, 382(6671), 669–674.
* Angelopoulos, A. N., Duchi, J. C., & Zrnic, T. (2024). PPI++: Efficient
  prediction-powered inference. arXiv:2311.01453.
* Broska, D., & Howes, M. (2026). Cluster-Robust Prediction-Powered Inference.
  arXiv:2610.09601.
* Brown, L. D., Cai, T. T., & DasGupta, A. (2001). Interval estimation for a binomial
  proportion. *Statistical Science*, 16(2), 101–133.
* Cameron, A. C., & Miller, D. L. (2015). A practitioner's guide to cluster-robust
  inference. *Journal of Human Resources*, 50(2), 317–372.
* Clopper, C. J., & Pearson, E. S. (1934). The use of confidence or fiducial limits
  illustrated in the case of the binomial. *Biometrika*, 26(4), 404–413.
* Hanley, J. A., & Lippman-Hand, A. (1983). If nothing goes wrong, is everything all
  right? *JAMA*, 249(13), 1743–1745. (TODO: verify)
* Hoeffding, W. (1956). On the distribution of the number of successes in independent
  trials. *Annals of Mathematical Statistics*, 27(3), 713–721. (TODO: verify)
* Hoeffding, W. (1963). Probability inequalities for sums of bounded random variables.
  *JASA*, 58(301), 13–30. (Theorem 4: sampling without vs with replacement, convex f.)
* Greene, E., & Wellner, J. A. (2017). Exponential bounds for the hypergeometric
  distribution. *Bernoulli*, 23(3), 1911–1950. arXiv:1507.08298. (TODO: verify pages)
* Kemperman, J. H. B. (1973). Moment problems for sampling without replacement. I.
  *Indagationes Mathematicae*, 35, 149–164.
* Tang, W., & Tang, F. (2023). The Poisson binomial distribution — old & new.
  *Statistical Science*, 38(1), 108–119. arXiv:1908.10024. (TODO: verify journal details)
* Ottoboni, K., Stark, P. B., Lindeman, M., & McBurnett, N. (2018). Risk-limiting audits by
  stratified union-intersection tests of elections (SUITE). *E-Vote-ID 2018*, LNCS, Springer.
* Spertus, J. V., & Stark, P. B. (2022). Sweeter than SUITE: Supermartingale stratified
  union-intersection tests of elections. *E-Vote-ID 2022*, LNCS, Springer. arXiv:2207.03379.
* Spertus, J. V., Sridhar, M., & Stark, P. B. (2024). Sequential stratified inference for the
  mean. arXiv:2409.06680.
* Ville, J. (1939). *Étude critique de la notion de collectif*. Gauthier-Villars.
* Waudby-Smith, I., & Ramdas, A. (2020). Confidence sequences for sampling without
  replacement. *NeurIPS 2020*. arXiv:2006.04347.
* Waudby-Smith, I., & Ramdas, A. (2024). Estimating means of bounded random variables by
  betting. *JRSS-B*, 86(1).
* Horvitz, D. G., & Thompson, D. J. (1952). A generalization of sampling without
  replacement from a finite universe. *JASA*, 47(260), 663–685.
* Kish, L. (1965). *Survey Sampling*. Wiley.
* Korn, E. L., & Graubard, B. I. (1998). Confidence intervals for proportions with small
  expected number of positive counts estimated from survey data. *Survey Methodology*,
  24(2), 193–201. (TODO: verify)
* Miller, E. (2024). Adding error bars to evals: A statistical approach to language model
  evaluations. arXiv:2411.00640.
* Neyman, J. (1934). On the two different aspects of the representative method.
  *JRSS*, 97(4), 558–625.
* Rogan, W. J., & Gladen, B. (1978). Estimating prevalence from the results of a
  screening test. *American Journal of Epidemiology*, 107(1), 71–76. (TODO: verify pages)
* Wilson, E. B. (1927). Probable inference, the law of succession, and statistical
  inference. *JASA*, 22(158), 209–212.
