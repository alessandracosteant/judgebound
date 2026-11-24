.PHONY: test test-fast lint fixtures reproduce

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

# Regenerates every number reported in docs/. Phase 1: the planning reference case.
# Phase 2 adds the simulation study and its figures.
reproduce:
	mkdir -p docs/results
	uv run judgebound plan --p 0.01 --sens 0.9 --spec 0.98 --n 865 --seeds 173 \
		--budget 50 --target 0.03 --json > docs/results/plan_reference.json
	@echo "wrote docs/results/plan_reference.json"
