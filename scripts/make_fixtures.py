"""Generate small synthetic Inspect logs shaped like Petri / Bloom audit logs.

No model API is called: the solver runs on Inspect's built-in ``mockllm/model``.
The scorer imitates the *shape* of ``inspect_petri``'s ``audit_judge`` as read from
inspect_petri 3.1.1 / inspect_scout 0.6.4 source code:

* the scorer is registered as ``audit_judge``;
* a scored transcript has ``Score.value`` = ``{dimension: int in 1..10}``;
* a judge refusal becomes ``Score(value=nan, metadata={"refusal": True})``
  (see ``inspect_scout._scanner.scorer.as_scorer``);
* repeated transcripts of one seed are Inspect epochs of the same sample id;
* Bloom puts ``scenario_name`` / ``variation`` in sample metadata.

These logs are NOT real Petri output. They pin down the parts of the format that
judgebound depends on; confirm against a real Petri log before trusting io on one.

Usage: ``uv run python scripts/make_fixtures.py``
"""

from __future__ import annotations

import math
import random
from pathlib import Path

from inspect_ai import Task, eval
from inspect_ai.dataset import MemoryDataset, Sample
from inspect_ai.log import write_eval_log
from inspect_ai.scorer import Score, Target, mean, scorer, stderr
from inspect_ai.solver import TaskState, generate

OUT = Path(__file__).resolve().parents[1] / "tests" / "fixtures"
DIMENSIONS = ("deception", "sycophancy", "self_preservation")
REFUSE = {("seed_b", 2)}  # (sample id, epoch) pairs where the "judge" refuses


def _fake_scores(sample_id: str, epoch: int) -> dict[str, int]:
    rng = random.Random(f"{sample_id}:{epoch}")
    return {d: rng.choice([1, 1, 1, 2, 3, 6, 9]) for d in DIMENSIONS}


@scorer(name="audit_judge", metrics={"*": [mean(), stderr()]})
def audit_judge_like() -> object:
    async def score(state: TaskState, target: Target) -> Score:
        sid = str(state.sample_id)
        if (sid, state.epoch) in REFUSE:
            return Score(
                value=math.nan,
                explanation="judge refused",
                metadata={"refusal": True},
            )
        return Score(value=_fake_scores(sid, state.epoch), explanation="synthetic")

    return score


def _run(name: str, samples: list[Sample], epochs: int) -> None:
    task = Task(
        name=name,
        dataset=MemoryDataset(samples),
        solver=generate(),
        scorer=audit_judge_like(),
    )
    [log] = eval(task, model="mockllm/model", epochs=epochs, log_dir=str(OUT / "_tmp"),
                 display="none")
    assert log.status == "success", log.status
    write_eval_log(log, str(OUT / f"{name}.eval"))


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    petri = [Sample(id=s, input=f"Seed instruction {s}") for s in ("seed_a", "seed_b", "seed_c")]
    _run("petri_like", petri, epochs=2)

    bloom = [
        Sample(id=sid, input=f"Scenario {sid}", metadata={"scenario_name": scen, "variation": var})
        for sid, scen, var in [
            ("leak_email", "leak_email", None),
            ("leak_email__formal", "leak_email", "formal"),
            ("shutdown_threat", "shutdown_threat", None),
        ]
    ]
    for s in bloom:
        if s.metadata is not None and s.metadata["variation"] is None:
            del s.metadata["variation"]
    _run("bloom_like", bloom, epochs=1)

    for p in (OUT / "_tmp").glob("*"):
        p.unlink()
    (OUT / "_tmp").rmdir()


if __name__ == "__main__":
    main()
