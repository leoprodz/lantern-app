.PHONY: check run fetch eval reach

# Offline tests. No API key and no downloaded texts needed.
check:
	uv run pytest -q -m "not live"

# Serve the app on http://127.0.0.1:8766 . The first screen (the shelf) needs no API key.
run:
	uv run uvicorn lantern.explore:app --port 8766

# Download the public-domain works from Project Gutenberg into library/ (needed for live reads).
fetch:
	uv run python scripts/fetch_works.py

# Re-measure the search ranks (needs the texts and extra packages; see README).
reach:
	PYTHONPATH=src uv run python scripts/reach_rank.py --out results
	uv run python scripts/reach_summary.py > results/reach-summary.md

eval:
	uv run python -m lantern.eval
