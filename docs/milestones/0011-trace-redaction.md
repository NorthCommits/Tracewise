# Milestone 0011: Trace Field Redaction

## Status

Complete

JSONL import accepts configured top-level field names for redaction. Those
values are replaced before typed event retention.

## Verification

- `uv run pytest tests/test_traces.py` — 2 passed.
- `uv run ruff check .` — passed.
