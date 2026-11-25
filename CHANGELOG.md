# Changelog

## Unreleased

### Changed

- `suggest-labels`: the default allocation is now `uniform` (was `min-upper`), following
  the simulation study (docs/report.md §8). `neyman` and `min-upper` remain available
  with `--allocation`.
- `estimate`: the guarantee shown for `uniform-cp` (estimand E2) is now
  "proven if true rate ≤ X% (U_CP(1; n)); conjectured above", with X computed for the
  actual number of labels (docs/math.md §10). If the seeds in the logs have unequal
  numbers of transcripts it shows "conjectured", and a single warning in the header
  covers every E2 method.
- `estimate --json` now returns an object with `schema_version`, run metadata and one
  entry per dimension (it was a list of rows). Design files and `plan --json` also carry
  `schema_version`.
- `plan`: uniform is marked as the recommended design; the stratified rows are marked
  "idealized: assumes your sens/spec are right" (two strata only), and the JSON output
  has a `recommended` field.

### Added

- Several dimensions with one sample: `suggest-labels`, `label` and `estimate` accept
  `-d a,b,c`. One uniform draw; each transcript is shown once and labeled on every
  dimension (one rubric each). `estimate --simultaneous`: Bonferroni over the dimensions,
  reporting the factor ln(D/α)/ln(1/α).
- `--balance truncate` (`suggest-labels`, `estimate`): keep the first m_min transcripts of
  every seed by epoch index, for E2 with unequal seeds.
- `estimate --format line`: one citable line per dimension (headline bound, rounded
  outward, with version and commit).
- Public Python API: `judgebound.plan`, `judgebound.suggest`, `judgebound.estimate`.
- `rla.betting_upper_path`: time-uniform betting bounds with bets fixed for a budget.
  Used only by the exploratory `scripts/early_stopping.py`. Stopping at the first
  U_t ≤ target did not save labels, so there is no `label --target`.

- `labels_only.cp_proven_up_to(n)`: U_CP(1; n), the upper end of the proven regime.
- `scripts/h3_theorem.py`: exact check of the H3 lemma and corollary.
