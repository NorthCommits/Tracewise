# Tracewise

Tracewise is a local-first reliability and controlled-improvement system for AI-agent projects.

## Development

Use Python 3.12+ and `uv`:

```sh
uv sync
uv run tracewise init
uv run tracewise doctor
uv run tracewise context build
uv run tracewise traces import-jsonl path/to/trace.jsonl
```

`tracewise init` must run inside a Git repository. It creates a project-local
`.tracewise/` workspace containing non-secret configuration and local artifact
directories. It adds a Tracewise-managed `.gitignore` rule and refuses to
modify an existing workspace.

`tracewise doctor` validates the project-local configuration without revealing
its contents or contacting Supabase or model providers.

`tracewise context build` creates a local, versioned manifest of Git-tracked
files while excluding `.env` files and Tracewise artifacts.

`tracewise traces import-jsonl` requires a current context snapshot. It
normalizes valid JSONL records, redacts configured fields before writing the
local import report, deduplicates equivalent normalized events, and records
invalid and duplicate line numbers without retaining raw input.

The generated configuration includes non-secret include/exclude paths, trace
redaction fields, and the names of the Supabase environment variables. It never
writes credential values.

## Current scope

The implemented foundation includes local project initialization, deterministic
context extraction, JSONL trace ingestion, and Supabase ownership and
trace-ingestion migrations. Diagnosis, evaluation, and candidate lifecycle
commands are still pending. Trace imports remain local until a future,
explicitly configured sync operation is introduced.
