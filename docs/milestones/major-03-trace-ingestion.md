# Major Milestone 3: Trace Ingestion

## Status

Complete

Tracewise now provides `tracewise traces import-jsonl PATH`. The command
requires a current context snapshot, normalizes valid JSONL object records,
redacts configured fields before local retention, and pins each accepted event
to that snapshot. It continues past invalid records, deduplicates equivalent
normalized events, and writes only a redacted normalized import report under
`.tracewise/traces/imports/`.

`TraceImportStore` separates the persistence contract from the local file
adapter. The accompanying Supabase migration defines project-scoped context,
run, span, and feedback tables with RLS and no client delete grants. The CLI
does not automatically contact Supabase or upload trace data.

## Verification

- `uv run pytest` — 25 passed.
- `uv run ruff check .` — passed.
- `git diff --check` — passed.
- Disposable local Supabase Postgres migration test — both migrations applied.
- Disposable local Supabase Postgres RLS test — member read/write allowed;
  non-member read denied.

## Deferred

Applying the migration to a hosted Supabase project and implementing an
explicitly configured remote synchronization operation remain separate,
approval-required work.
