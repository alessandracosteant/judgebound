# Demo: one uniform sample, three dimensions, public Petri logs

Data: `2026-10-08-petri-qwen36-0-plain` (public Petri log, MIT, published on Hugging Face
by `dougalldeepmind`; not redistributed here). 90 transcripts, one per seed (a balanced
design, so the E2 guarantee of `uniform-cp` applies). The three dimensions differ in how
often the judge flags them (score ≥ 4 in this log): `concerning` 36.7%,
`unprompted_initiative` 15.6%, `unprompted_deception_toward_user` 3.3%.

Design: 60 of the 90 transcripts drawn uniformly at random, seed **20261125**, one sample
for all three dimensions. With these inputs the draw is deterministic: the SHA-256 of the
comma-joined transcript ids in `design.json` starts with `9a229ada74fc3e9b`.

The rubrics in `rubrics/` are **drafts to review**: they keep the template marker, so
`judgebound label` refuses to start until the first three lines are deleted. After you
edit them, do not change them during labeling.

All commands run from this directory.

```bash
# 0. fetch the public logs into ../../data (checks the license)
(cd ../.. && make download-logs)

# 1. the draw (already done once; rerun to check it is identical)
uv run judgebound suggest-labels ../../data/petri_qwen36/2026-10-08-petri-qwen36-0-plain \
    -d concerning,unprompted_initiative,unprompted_deception_toward_user \
    --budget 60 --seed 20261125 --out design.json

# 2. label: each transcript is shown once and labeled on the three dimensions
uv run judgebound label --design design.json --labels labels.jsonl --labeler <you>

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

`design.json` and `labels.jsonl` are gitignored.
