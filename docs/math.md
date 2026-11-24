# Math behind judgebound

Notation. N judged transcripts, indexed i; seed (cluster) g = 1..G with m_g transcripts.
Judge score s_i ∈ {1..10}; rescaled f_i = (s_i − 1)/9 ∈ [0, 1]; with a threshold t,
judge verdict J_i = 1{s_i ≥ t}. Human label Y_i ∈ {0, 1}, observed on n labeled
transcripts (ξ_i = 1). Target: the behavior rate p (a prevalence).

Two estimands are kept apart throughout:

* **finite-population** p_N = (1/N) Σ_i Y_i, the rate among the transcripts you ran;
* **superpopulation** p = E[Y], the rate of the process (model × seed distribution) that
  produced them. Seed correlation matters only for this one.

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

E[upper] for a uniform draw: Σ_x P(X = x) K_U(x)/N with X ~ Hypergeometric(N, pN, n),
linear interpolation for non-integer pN. Stratified designs: two strata judge+/judge−
with N₊ = round(N(Se·p + (1−Sp)(1−p))), K₊ = N·p·Se, K₋ = N·p·(1−Se).

Superpopulation approximation: Clopper–Pearson with Kish's effective size
n/(1 + (m̄ − 1)ρ) (Kish 1965), m̄ = n / E[seeds hit], E[seeds hit] = G(1 − (1 − 1/G)ⁿ).

## 9. Paired comparison — `compare.py`

Per-seed means for each model, paired over shared seeds; paired t, McNemar and power from
`errorbars` (Miller 2024). n per arm = (z_{α/2} + z_β)² · 2V(1 − ρ) / Δ².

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
