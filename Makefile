.PHONY: test test-fast lint fixtures reproduce pilot simulate download-logs calibrate analyze smoke

test:
	uv run pytest

test-fast:
	uv run pytest -m "not slow"

lint:
	uv run ruff check .
	uv run ruff format --check .
	uv run mypy

fixtures:
	uv run python scripts/make_fixtures.py

# Regenerates every number reported in docs/ (simulation: make simulate, then analysis).
reproduce:
	mkdir -p docs/results
	uv run judgebound plan --p 0.01 --sens 0.9 --spec 0.98 --n 865 --seeds 173 \
		--budget 50 --target 0.03 --json > docs/results/plan_reference.json
	uv run judgebound plan --p 0.01 --sens 0.9 --spec 0.98 --n 865 --seeds 173 \
		--budget 50 --target 0.03 --sides two --json > docs/results/plan_reference_two_sided.json
	uv run python scripts/calibrate_petri.py > /dev/null
	uv run python scripts/bloom_design_effect.py > docs/results/bloom_design_effect.json
	@echo "wrote docs/results/"

pilot:
	uv run python scripts/simulate.py --pilot-timing --pilot-reps 3

download-logs:
	uv run python scripts/download_petri_logs.py

calibrate:
	uv run python scripts/calibrate_petri.py

# Pre-registered study (docs/prereg.md): ~21 CPU-hours, ~5-6 h on 4 workers; resumable.
simulate:
	uv run python scripts/simulate.py --reps 1000 --workers 4 --out data/sim

analyze:
	uv run python scripts/analyze.py --results data/sim --out docs/results/phase2

smoke:
	uv run python scripts/simulate.py --smoke --workers 2 --out data/sim_smoke
	uv run python scripts/analyze.py --results data/sim_smoke --out data/sim_smoke/analysis
