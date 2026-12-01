# Milestone 0007: Tracewise Ignore Policy

## Status

Complete

Context building now honors non-comment exact relative paths in
`.tracewiseignore` before reading, hashing, or extracting project files.

## Verification

- `uv run pytest tests/test_cli.py` — 11 passed.
- `uv run ruff check .` — passed.
