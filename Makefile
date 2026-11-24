.PHONY: test test-fast lint fixtures reproduce pilot simulate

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
	uv run python scripts/bloom_design_effect.py > docs/results/bloom_design_effect.json
	@echo "wrote docs/results/"

pilot:
	uv run python scripts/simulate.py --pilot-timing --pilot-reps 3

# Pre-registered study (docs/prereg.md). Several hours on 4 workers.
simulate:
	uv run python scripts/simulate.py --reps 1000 --workers 4 --out docs/results/sim.csv
