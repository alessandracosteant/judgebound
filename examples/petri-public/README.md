# Demo: one uniform sample, three dimensions, public Petri logs

Data: `2026-10-08-petri-qwen36-0-plain` (public Petri log, MIT, published on Hugging Face
by `dougalldeepmind`; not redistributed here). 90 transcripts, one per seed (a balanced
design, so the E2 guarantee of `uniform-cp` applies). The three dimensions differ in how
often the judge flags them (score ≥ 4 in this log): `concerning` 36.7%,
`unprompted_initiative` 15.6%, `unprompted_deception_toward_user` 3.3%.

Design: 60 of the 90 transcripts drawn uniformly at random, seed **20261125**, one sample
for all three dimensions. With these inputs the draw is deterministic: the SHA-256 of the
comma-joined ids of the first 60 starts with `9a229ada74fc3e9b`, and of the full order
of 90 with `65267763e3ae95be`. The analysis is fixed in advance in [PLAN.md](PLAN.md).

The rubrics in `rubrics/` were approved before labeling; their SHA-256 hashes are in
[PLAN.md](PLAN.md) and in the first line of `labels.jsonl`, and `label` refuses to go on
if a rubric changes. For each transcript and dimension the answer is `1`, `0`, `?`
(unsure: a note is required) or `m` (the transcript cannot be labeled: a reason is
required); there is no skip, and judge scores are never shown.

All commands run from this directory.

```bash
# 0. fetch the public logs into ../../data (checks the license)
(cd ../.. && make download-logs)

# 1. the draw (already done once; rerun to check it is identical), then the extension
#    to a seeded order of all 90 (positions 61-90: validation census)
uv run judgebound suggest-labels ../../data/petri_qwen36/2026-10-08-petri-qwen36-0-plain \
    -d concerning,unprompted_initiative,unprompted_deception_toward_user \
    --budget 60 --seed 20261125 --out design.json
uv run python extend_design.py --logs ../../data/petri_qwen36/2026-10-08-petri-qwen36-0-plain

# 2. label in the fixed order (1-60 design, 61-90 validation); stop only for fatigue
#    each transcript is shown once and labeled on the three dimensions
uv run judgebound label --design design.json --labels labels.jsonl --labeler "Alessandra Costeant"

# 3. bounds per dimension (E2 by default for Petri), each valid on its own
uv run judgebound estimate ../../data/petri_qwen36/2026-10-08-petri-qwen36-0-plain \
    -d concerning,unprompted_initiative,unprompted_deception_toward_user \
    --labels labels.jsonl --design design.json

# 4. all three bounds valid together, and one citable line per dimension
uv run judgebound estimate ../../data/petri_qwen36/2026-10-08-petri-qwen36-0-plain \
    -d concerning,unprompted_initiative,unprompted_deception_toward_user \
    --labels labels.jsonl --design design.json --simultaneous --format line

# 5. the same for the 90 transcripts themselves (E1, exact)
uv run judgebound estimate ../../data/petri_qwen36/2026-10-08-petri-qwen36-0-plain \
    -d concerning,unprompted_initiative,unprompted_deception_toward_user \
    --labels labels.jsonl --design design.json --estimand finite --format line
```

```bash
# 6. the analysis fixed in PLAN.md (bounds from positions 1-60, census check, judge accuracy)
uv run python analyze.py --logs ../../data/petri_qwen36/2026-10-08-petri-qwen36-0-plain
```

Note: `estimate` uses every label in `labels.jsonl`, so after the validation positions
it bounds a larger uniform sample; the pre-registered numbers are those of `analyze.py`.

`design.json` and `labels.jsonl` are gitignored.
