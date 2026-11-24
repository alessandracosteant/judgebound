# Related work

What already exists, what judgebound reuses, and where it differs. Surveyed 2026-11-24;
package versions are the ones read at that date.

## Software

| Tool | Covers | Does not cover | How judgebound uses it |
|---|---|---|---|
| **`inspect_ai`** 0.3.292 | `stderr(cluster=)`, `ci(method="t"\|"bootstrap", cluster=)`, `ci_wilson(cluster=)` (Korn–Graubard effective size, t on G−1 df); epoch reduction per sample before metrics | Judge-error correction, PPI, label selection | Reads logs (`read_eval_log`); oracle for the clustered Wilson interval |
| **`errorbars`** 0.2.4 | CR1 cluster-robust SE, Wilson, paired comparison (also clustered), McNemar, power analysis with design effect, Inspect log reader | Judge error, PPI, label selection; rejects dict-valued scores (Petri's format) | `compare` and `power` delegate to it; oracle for CR1 |
| **`ppi_py`** 0.2.3 | PPI and PPI++ for means and GLMs, with weights | Clustering; only normal (Wald) intervals | Test-only oracle for PPI++ |
| `Michael-Howes/ppi_py` (fork, draft) | Authors' Cluster-Robust PPI++ implementation | Work in progress at survey time (debug prints, λ re-tuned even when fixed) | Not used; judgebound implements the paper's equations instead |
| `debias-llm-as-a-judge` (R) | Rogan–Gladen, PPI, PPI++, EIF, MLE for LLM-judge prevalence | Python, clustering, label selection | — |
| `LLM-judge-reporting` (Python, GitHub only) | Rogan–Gladen and calibration-sample allocation between classes | Clustering, Inspect | — |
| **`evalstats`** 0.3.4 | PPI-corrected tests (t, Wilcoxon, ANOVA, …) for small samples | Clustering, label selection (assumes random labels), Rogan–Gladen | — |
| `judgecal` (Siquan-Wang, GitHub) | PPI-style means with one-way cluster variance | Label selection, Inspect | — |
| `tijana-zrnic/active-inference` | Notebooks for Active Statistical Inference | Library, clustering | — |
| **`confseq`** (MIT) | Betting confidence sequences/intervals, incl. sampling without replacement (Waudby-Smith & Ramdas) | Stratification, union-intersection | Three functions copied verbatim into `tests/oracles/` as test oracle (PyPI wheels stop at CPython 3.10) |
| SHANGRLA (`pbstark/SHANGRLA`) | Reference RLA implementation (ALPHA, SUITE-style tests) | — | **Not used: AGPL-3.0** |
| `spertus/UI-TS` | Code of Spertus, Sridhar & Stark 2024 | — | **Not used: no license** (all rights reserved) |
| `spertus/sweeter-than-SUITE` (CC0, R) | Code of Spertus & Stark 2022 | Python | Not used (R); could serve as a cross-check later |

## Papers

| Paper | Contribution | Gap judgebound addresses |
|---|---|---|
| Miller 2024, arXiv:2411.00640 | Error bars for evals; clustered SEs; paired comparisons; power | Judge error and rare events |
| Rogan & Gladen 1978 | Prevalence corrected for test sensitivity/specificity | Finite-sample behavior at p ≤ 1% |
| Angelopoulos et al. 2023 (*Science*); Angelopoulos, Duchi & Zrnic 2024, arXiv:2311.01453 | PPI and power-tuned PPI++ | Asymptotic intervals; independence assumed |
| Zrnic & Candès 2024 (ICML) | Active statistical inference: label where the model is uncertain | Asymptotic; no clustering |
| Chen et al. 2026, arXiv:2601.05420 | Efficient (EIF) estimators for noisy LLM-judge evaluation; when PPI beats measurement-error correction | Asymptotic; no clustering or label selection |
| **Ashouritaklimi et al. 2026, arXiv:2607.08347 (Prediction-Powered Active Testing)** | PPI-style control variate on top of an unbiased active-testing estimator (LURE), with rules for choosing which points to label and asymptotic CIs | No clustering, no low-prevalence regime, asymptotic intervals only |
| Ottoboni, Stark, Lindeman & McBurnett 2018 (SUITE) | Stratified union-intersection tests with Fisher combination | Elections; not LLM evals |
| Spertus & Stark 2022, arXiv:2207.03379 (Sweeter than SUITE) | Products of stratum supermartingales (P_M*) vs Fisher; adaptive stratum selection | Elections; tests a single null, not a confidence bound |
| Spertus, Sridhar & Stark 2024, arXiv:2409.06680 | UI-TS: sequential stratified inference for a bounded mean; betting I-TSMs; greedy selection | Elections; implemented here for the upper bound of a rare rate |
| Waudby-Smith & Ramdas 2020 (NeurIPS) and 2024 (JRSS-B) | Betting confidence sequences, with and without replacement | Single population; combined across strata here with Šidák |
| **Broska & Howes 2026, arXiv:2610.09601 (Cluster-Robust PPI)** | Cluster-robust sandwich variance and cluster-aware power tuning for PPI++, including partially labeled clusters | Asymptotic (normal) intervals; labels must be uniform within cluster |

## Where judgebound sits

PPAT and Cluster-Robust PPI++ each solve half of the problem (label selection; clusters)
and both give asymptotic intervals. judgebound's aim is **finite-sample validity at
p ≤ 1%**, the regime of alignment audits, for the upper bound a safety claim rests on:

* exact per-stratum hypergeometric bounds under a stratified design chosen from the judge's
  1–10 score, with an allocation that minimizes the expected *upper bound* rather than the
  variance;
* the asymptotic methods (Rogan–Gladen, PPI++, Cluster-Robust PPI++ as published) as
  comparators, evaluated in the Phase 2 simulation where they are expected to under-cover;
* direct reading of Petri/Bloom logs (dict scores, refusals, seeds, scenario variations).

## Public data

* `dougalldeepmind/2026-10-0x-petri-qwen36-*` on Hugging Face (MIT): six datasets with
  `.eval` logs from runs of target variants of one model. One was inspected
  (`...-qwen36-0-plain`: inspect_petri 3.1.0, 90 seeds, 38 dimensions, one epoch) and
  judgebound's loader was checked on it (`docs/inspect-format.md`); the others are unverified.
  Candidate for the real case study; single-epoch, so it says nothing about within-seed
  correlation.
* `BeschB/thesis-petri-transcripts`: ~400 `.eval` files but no license; not used.
