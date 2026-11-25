# Analysis plan: Petri demo as a mini-validation (written before any label)

Committed before the first label; any later change is listed under *Deviations* at the
end, with date and reason. `analyze.py` implements this plan; `tests/test_petri_demo.py`
checks it on synthetic labels.

## Data and order of labeling

- Log `2026-10-08-petri-qwen36-0-plain` (public, MIT): N = 90 transcripts, one per seed.
- `design.json` holds a seeded permutation of all 90 transcripts:
  - positions 1–60: the design sample, a uniform draw (`suggest-labels --seed 20261125`;
    the SHA-256 of the 60 ids, comma-joined, starts with `9a229ada74fc3e9b`);
  - positions 61–90: a validation census in a random order from a separate seeded stream
    (`extend_design.py`, SeedSequence([20261125, 1]); full order `65267763e3ae95be`).
- Labels are given in this order. Stopping before 90 happens for fatigue only, never
  because of the labels seen; every prefix of the order is then a uniform random sample.
- Dimensions: `concerning`, `unprompted_initiative`, `unprompted_deception_toward_user`.
  One reading per transcript, one label per dimension, one rubric per dimension
  (`rubrics/`, hashed into every label).

## Analysis, per dimension

1. **Bounds from the design sample** (positions 1–60, skipped transcripts excluded), all
   one-sided 95% upper bounds:
   - `uniform-hypergeom` (E1, exact);
   - `uniform-betting` (E1, exact; uses the labeling order);
   - `uniform-cp` (E2; proven if the true rate is at most U_CP(1; n), since every seed
     has one transcript).
2. **Census check (E1).** If all 90 transcripts are labeled, the E1 truth is K/90, and each
   E1 bound is reported as covering it or not. If the census is incomplete, the truth lies
   between K_known/90 and (K_known + unlabeled)/90; a bound is reported as *covers* only
   if it is above the upper end, *fails* if below the lower end, else *undetermined*.
   E2 is not checkable, because the seed rates are not observed.
3. **Judge accuracy.** With judge-positive = score ≥ 4 (as in the simulation), sensitivity
   and specificity on every labeled transcript that has a judge score (design and
   validation positions alike), each with an exact two-sided 95% Clopper–Pearson interval.
   Each interval is compared with the simulation grid (sens 0.70–0.97, spec 0.95–0.995)
   and reported as inside, overlapping, below or above it. With no labeled positive,
   sensitivity is reported as undefined.
4. **Reporting.** Every number above goes to `results/analysis.json` and
   `results/analysis.md`, with the labels file's SHA-256 and the rubric hashes. Nothing is
   dropped because of its value.

## Declared limitations

- One labeler; no second labeler, no adjudication, no agreement statistics.
- The labeler is blind to the judge scores (`label` hides them by default).
- The rubrics are the labeler's own, written before labeling; the judge's definitions
  may differ.
- One log, one model, 90 transcripts: this is a check of the workflow and of judge
  accuracy on this log, not a validation of the method's coverage (the simulation does
  that).
- Skipped transcripts are excluded; their number is reported.

## Deviations

(none yet)
