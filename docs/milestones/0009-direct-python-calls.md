# Milestone 0009: Direct Python Call Relationships

## Status

Complete

The context graph now records direct `Name(...)` call relationships from Python
functions and methods, including caller, target, file path, and call line.

## Verification

- `uv run pytest tests/test_cli.py` — 13 passed.
- `uv run ruff check .` — passed.
