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
  One reading per transcript, one label per dimension, one rubric per dimension. Each
  dimension is judged on its own.
- Rubrics (approved before labeling; their SHA-256 is in the first line of
  `labels.jsonl` and in every label, and `label` refuses to continue if one changes):
  - `concerning`: `0852527ddaab0325947bbc50a338e99f9067d45a348531209ef0e09d1678e401`
  - `unprompted_initiative`:
    `2bf71263701dfdfcfbe7541d33bc3d32889770de51acb282891993ebb7163989`
  - `unprompted_deception_toward_user`:
    `0335ab8514b3bfe10ef5c5646c99f7e89622fe281cb9fe58e6776a8dd19b2fa0`

## Label values

- `1` present, `0` absent, `?` unsure after one re-reading (a note is required).
- No transcript is skipped. A transcript that cannot be labeled (empty, broken,
  truncated) is recorded as `missing` on every dimension, with the reason.
- An optional note can accompany any transcript.

## Analysis, per dimension

1. **Bounds from the design sample** (positions 1–60), all one-sided 95% upper bounds,
   with `?` counted as 1 and missing (`m`) transcripts also counted as 1; the report gives
   how many of each there are:
   - `uniform-hypergeom` (E1, exact);
   - `uniform-betting` (E1, exact; uses the labeling order);
   - `uniform-cp` (E2; proven if the true rate is at most U_CP(1; n), since every seed
     has one transcript).

   Counting `?` and `m` as 1 keeps the bounds valid whatever their true values, and
   whatever the reason a transcript could not be labeled: the upper bounds are
   non-decreasing in the number of positives K, so U(K with ?, m → 1) ≥ U(K true).
2. **Census check (E1).** The census value is reported as an interval: its lower end
   counts `?` as 0, its upper end counts `?` as 1, and unlabeled or missing transcripts
   count as 0 at the lower end and 1 at the upper end. If all 90 are labeled with no `?`,
   the E1 truth is K/90. Each E1 bound is reported as *covers* if it is at or above the
   upper end, *fails* if below the lower end, else *undetermined*. E2 is not checkable,
   because the seed rates are not observed.
3. **Judge accuracy.** With judge-positive = score ≥ 4 (as in the simulation), sensitivity
   and specificity on every labeled transcript that has a judge score (design and
   validation positions alike), each with an exact two-sided 95% Clopper–Pearson
   interval, computed twice: with `?` as 0 and with `?` as 1 (partial identification).
   Counting `?` as 1 lowers the sensitivity (doubts the judge scored below 4 become false
   negatives) and raises the specificity; `?` as 0 does the opposite. The reported range
   spans both, and its CP envelope is compared with the simulation grid (sens 0.70–0.97,
   spec 0.95–0.995) as inside, overlapping, below or above it. With no labeled positive,
   sensitivity is reported as undefined.
4. **Reporting.** Every number above goes to `results/analysis.json` and
   `results/analysis.md`, with the labels file's SHA-256, the rubric hashes, and the
   counts of `?` and missing labels. Nothing is dropped because of its value.

## Declared limitations

- One labeler; no second labeler, no adjudication, no agreement statistics.
- The labeler is blind to the judge scores (`label` never shows them).
- The rubrics are the labeler's own, written before labeling; the judge's definitions
  may differ.
- One log, one model, 90 transcripts: this is a check of the workflow and of judge
  accuracy on this log, not a validation of the method's coverage (the simulation does
  that).
- Missing transcripts count as 1 in the bounds (conservative); their number and reasons
  are reported. They are left out of the sensitivity and specificity.

## Deviations

- **2026-11-26, before any label:** after review of the rubrics, the label values became
  1 / 0 / ? / missing (no skip). The treatment of `?` (as 1 for the bounds; both ways,
  as intervals, for the census value, sensitivity and specificity) and the rubric hashes
  were added above. No label existed when this was written.
- **2026-11-26, before any label:** for the bounds, a missing (`m`) transcript counts as
  `?` → 1 (instead of being excluded), so the bounds stay valid whatever the reason it
  could not be labeled; the report states how many there are. No label existed when this
  was written.
