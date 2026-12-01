# Major Milestone 2: Deterministic Context Graph

## Status

Complete

Context builds now scan eligible Git-tracked files, apply configured include and
exclude rules plus `.tracewiseignore`, and create content-addressed snapshots.
Unchanged builds reuse the current snapshot; changed eligible content creates a
new one. Python extraction records symbols, imports, direct calls, file/line
provenance, checksums, Git revision, and explicit parse failures.

## Verification

- `uv run pytest` — full suite passed.
- `uv run ruff check .` — passed.
- `git diff --check` — passed.
