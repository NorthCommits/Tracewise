# Milestone 0012: Invalid Trace Reporting

## Status

Complete

The reporting importer preserves valid JSONL events while returning the line
numbers of invalid records for quarantine and operator review.

## Verification

- `uv run pytest tests/test_traces.py` — 3 passed.
- `uv run ruff check .` — passed.
