# Changelog

## Unreleased

### Changed

- `suggest-labels`: the default allocation is now `uniform` (was `min-upper`), following
  the simulation study (docs/report.md §8). `neyman` and `min-upper` remain available
  with `--allocation`.
- `estimate`: the guarantee shown for `uniform-cp` (estimand E2) is now
  "proven if true rate ≤ X% (U_CP(1; n)); conjectured above", with X computed for the
  actual number of labels (docs/math.md §10). If the seeds in the logs have unequal
  numbers of transcripts, the proof does not apply: it shows "conjectured" with a warning.
- `plan`: uniform is marked as the recommended design; the stratified rows are marked
  "idealized: assumes your sens/spec are right" (two strata only), and the JSON output
  has a `recommended` field.

### Added

- `labels_only.cp_proven_up_to(n)`: U_CP(1; n), the upper end of the proven regime.
- `scripts/h3_theorem.py`: exact check of the H3 lemma and corollary.
