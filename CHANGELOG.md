# Changelog

## 0.1.0 — 2026-11-25

First release.

### Changed

- Requires Python ≥ 3.11 (3.10 reached end of life in October 2026).
- `suggest-labels`: the default allocation is now `uniform` (was `min-upper`), following
  the simulation study (docs/report.md §8). `neyman` and `min-upper` remain available
  with `--allocation`.
- `estimate`: the guarantee shown for `uniform-cp` (estimand E2) is now
  "proven if true rate ≤ X% (U_CP(1; n)); conjectured above", with X computed for the
  actual number of labels (docs/math.md §10). If the seeds in the logs have unequal
  numbers of transcripts it shows "conjectured", and a single warning in the header
  covers every E2 method.
- `estimate --json` returns an object with `schema_version`, run metadata and one entry
  per dimension. The earlier list-of-rows format is gone, with no compatibility layer
  (nothing was published before 0.1.0). Design files and `plan --json` also carry
  `schema_version`.
- `label`: answers are `1` / `0` / `?` (unsure, note required) / `m` (missing, reason
  required); there is no skip and no way to show judge scores (`--show-judge` removed).
  Each transcript is labeled on every dimension and saved as a whole; the labels file
  starts with the rubric hashes, and labeling refuses to continue if a rubric changes.
  `estimate` counts `?` as 1 for one-sided upper bounds (they stay valid for any
  resolution), refuses two-sided intervals while `?` labels remain, and leaves missing
  labels out with a warning.
- `plan`: uniform is marked as the recommended design; the stratified rows are marked
  "idealized: assumes your sens/spec are right" (two strata only), and the JSON output
  has a `recommended` field.

### Added

- Several dimensions with one sample: `suggest-labels`, `label` and `estimate` accept
  `-d a,b,c`. One uniform draw; each transcript is shown once and labeled on every
  dimension (one rubric each). `estimate --simultaneous`: Bonferroni over the dimensions,
  reporting the factor ln(D/α)/ln(1/α).
- `--balance truncate` (`suggest-labels`, `estimate`): keep the first m_min transcripts of
  every seed by epoch index, for E2 and E3 with unequal seeds. Refused for E1, whose
  methods are exact for any seed sizes.
- `estimate --format line`: one citable line per dimension (headline bound, rounded
  outward, with version and commit).
- Public Python API: `judgebound.plan`, `judgebound.suggest`, `judgebound.estimate`.
- CI on GitHub Actions: ruff, mypy and `pytest -m "not slow"` on Python 3.11–3.13, plus
  the Monte Carlo tests and a simulation smoke run.
- `scripts/check_docs_numbers.py` (run by `make reproduce` and the tests): every number in
  README.md and docs/report.md is rebuilt from the CSV/JSON it comes from.
- `examples/petri-public/`: a uniform 60-transcript design on three dimensions of a public
  Petri log, with draft rubrics.
- `labels_only.cp_proven_up_to(n)`: U_CP(1; n), the upper end of the proven regime.
- `scripts/h3_theorem.py`: exact check of the H3 lemma and corollary.
- `site/`: a one-page static site (no framework, no build step) with an exact calculator
  for the uniform design in plain JavaScript, checked against Python on 500 random points
  per function (`node --test tests/js`). Its data (`site/data.json`) is built from the
  result files, and the audit covers its static text. Pages deployment is prepared in
  `.github/workflows/pages.yml` but stays off until `PAGES_ENABLED` is set.
- A shared figure theme (`scripts/plot_theme.py`, fonts Instrument Serif and Inter under
  the SIL Open Font License in `assets/fonts/`); figures regenerated, data unchanged.
- Not added: `label --target` (stop at the first U_t ≤ target). In the exploratory
  `scripts/early_stopping.py` it never saved labels (docs/report.md §9, D7).
