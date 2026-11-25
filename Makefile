.PHONY: test test-fast lint fixtures reproduce pilot simulate download-logs calibrate analyze smoke confirm exploratory site-test site-serve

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
	uv run python scripts/h3_theorem.py > /dev/null
	uv run python scripts/early_stopping.py > /dev/null
	uv run python scripts/derived_numbers.py > /dev/null
	uv run python scripts/site_data.py
	uv run python scripts/site_reference.py
	uv run python scripts/make_og_image.py
	uv run python scripts/make_readme_header.py
	uv run python scripts/check_docs_numbers.py
	@echo "wrote docs/results/"

# The site's JavaScript against the Python reference values (needs Node >= 20).
site-test:
	node --test tests/js/*.test.mjs

# Serve the site locally: http://localhost:8000
site-serve:
	cd site && python3 -m http.server 8000

pilot:
	uv run python scripts/simulate.py --pilot-timing --pilot-reps 3

download-logs:
	uv run python scripts/download_petri_logs.py

calibrate:
	uv run python scripts/calibrate_petri.py

# Pre-registered study (docs/prereg.md): ~21 CPU-hours, ~5-6 h on 4 workers; resumable.
simulate:
	mkdir -p data/sim
	uv run python scripts/simulate.py --reps 1000 --workers 4 --out data/sim 2>> data/sim/run.log

analyze:
	uv run python scripts/analyze.py --results data/sim --out docs/results/phase2

# Confirmatory phase: re-run first-phase failures with fresh seeds, R = 4000 (cost it first:
# docs/results/phase2/rerun_estimate.json).
confirm:
	mkdir -p data/sim_confirm
	uv run python scripts/simulate.py --reps 4000 --workers 4 --root-seed 20261125 \
		--cells-file docs/results/phase2/rerun_cells.txt --out data/sim_confirm 2>> data/sim_confirm/run.log
	uv run python scripts/analyze.py --results data/sim --confirm data/sim_confirm --out docs/results/phase2

# EXPLORATORY, NOT PRE-REGISTERED checks (need data/sim and data/sim_confirm).
exploratory:
	uv run python scripts/exploratory.py --workers 4 --out data/exploratory
	uv run python scripts/exploratory_report.py > /dev/null
	uv run python scripts/exploratory_followup.py > /dev/null

smoke:
	uv run python scripts/simulate.py --smoke --workers 2 --out data/sim_smoke
	uv run python scripts/analyze.py --results data/sim_smoke --out data/sim_smoke/analysis
