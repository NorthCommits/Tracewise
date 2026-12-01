# Milestone 0004: Python Symbol Extraction

## Status

Complete

`tracewise context build` now emits local `graph.jsonl` entities for Python
classes, methods, and functions. Each entity records its qualified name, kind,
file path, and source line. Syntax-invalid or non-text Python files are skipped
without preventing snapshot creation.

## Verification

- `uv run pytest tests/test_cli.py` — 8 passed.
- `uv run ruff check .` — passed.
