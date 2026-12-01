# Milestone 0008: Tracewise Ignore Globs

## Status

Complete

`.tracewiseignore` now supports deterministic glob patterns such as
`fixtures/**`, evaluated before files are read, hashed, or extracted.

## Verification

- `uv run pytest tests/test_cli.py` — 12 passed.
- `uv run ruff check .` — passed.
