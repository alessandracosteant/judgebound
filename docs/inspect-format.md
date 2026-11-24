# What judgebound reads from Inspect / Petri / Bloom logs

Verified by reading the source of inspect_ai 0.3.292, inspect_scout 0.6.4,
inspect_petri 3.1.1 and petri_bloom 0.2.6, by running a synthetic task through Inspect
(`scripts/make_fixtures.py`, `mockllm/model`, no API calls), and on one **real** public Petri
log (inspect_petri 3.1.0, inspect_ai 0.3.268; Hugging Face
`dougalldeepmind/2026-10-08-petri-qwen36-0-plain`, MIT): score key `audit_judge`, dict of 38
dimensions with integer values 1–10, a `uuid` per transcript, sample metadata from the seed
file — all as assumed. One difference: `eval.model` is `none/none`; the audited model is in
`eval.model_roles["target"]` (the loader now reads it from there). That log has one epoch
and no refusals, so refusal handling is still verified on synthetic logs only.

## Petri

* The judge is an `inspect_scout` scanner, `audit_judge`, turned into an Inspect scorer by
  `inspect_scout.as_scorer`; the score key in `sample.scores` is `audit_judge` *(code)*.
* `Score.value` is a dict `{dimension: int}` on a 1–10 scale; 38 default dimensions
  *(code)*. Free-text fields are moved to `metadata` so `mean()`/`stderr()` see numbers only.
* **Refusals**: the scanner returns `Result(value=None, metadata={"refusal": True})`;
  `as_scorer` turns that into `Score(value=nan, metadata={"refusal": True})`, a NaN at the
  root, not a dict *(code)*. judgebound stores it as `judge_score = NA`,
  `judge_missing = "refusal"` for every dimension of that transcript.
* Seeds: `sample.id` is the seed file's stem; several transcripts per seed are Inspect
  epochs of the same sample *(code)*. judgebound's `seed_id` = `sample.id`.

## Bloom

* Each scenario variation is its own sample (`id = name` or `name__variation`), with
  `metadata.scenario_name` and `metadata.variation` *(code)*. Variations of one scenario
  are correlated, so judgebound's `seed_id` defaults to `metadata.scenario_name` when
  present (`--cluster-key sample_id` to override).

## Does Petri's `stderr` treat transcripts as independent? (checked 2026-11-24)

No, not across epochs. Inspect reduces each sample's epoch scores *before* computing
metrics whose `scores` mode is `"auto"` (the default): with no `epochs_reducer` set,
`_reduced_views` uses `mean_score()`, so `mean()`/`stderr()` see one value per sample
(seed) (`inspect_ai/_eval/task/results.py`). The reducer skips NaN-at-root scores, so a
refused epoch is left out of its seed's mean instead of counting as 0
(`inspect_ai/scorer/_reducer/reducer.py`, `_first_scored`, `_partition_dict_scores`).

Confirmed on the fixture: 3 seeds × 2 epochs with one refusal; the reductions hold one
value per seed (the refused seed's value is its other epoch), and `stderr` is computed
over the 3 seed means.

Consequences:

* No issue to file against `inspect_petri` about epochs.
* The SE over seed means is a valid cluster-level SE when seeds have equal epoch counts;
  with refusals, seed means rest on different numbers of transcripts and are weighted
  equally (a choice of estimand, not a bug).
* Possible point for **petri_bloom** (not filed, to evaluate after the MVP): variations of
  one scenario are separate samples, so the reduced `stderr` treats them as independent
  even though they share a scenario.
