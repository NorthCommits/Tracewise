# Milestone 0006: Git-Pinned Context Snapshots

## Status

Complete

Context manifests now record the repository `HEAD` commit when available. A
repository without an initial commit records `null` explicitly, preserving the
fact that no immutable Git revision was available.

## Verification

- `uv run pytest tests/test_cli.py` — 10 passed.
- `uv run ruff check .` — passed.
