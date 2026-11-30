# Milestone 0003: Deterministic Context Snapshot

## Status

Complete

`tracewise context build` writes a local snapshot manifest for Git-tracked
files, recording paths, SHA-256 hashes, and byte counts. It excludes `.env`
and `.tracewise` paths, writes the manifest beneath `.tracewise/context`, and
updates the current-snapshot reference. Semantic graph extraction is deferred.

## Verification

- `uv run pytest tests/test_cli.py` — 7 passed.
- `uv run ruff check .` — passed.
