# Milestone 0002: Configuration Doctor

## Status

Complete

## Scope

Provide safe validation for the local `.tracewise/config.toml` file.

## Delivered behavior

- `tracewise doctor` finds the enclosing Git project and loads its local
  configuration through the typed Pydantic v2 schema.
- A valid configuration reports success without printing configuration values.
- Missing workspaces, invalid TOML, and invalid schema values produce concise
  error output and a non-zero exit code.
- The command performs no provider, Supabase, or network operation.

## Verification

- `uv run pytest tests/test_cli.py` — 6 passed.
- `uv run ruff check .` — passed.
- `git diff --check` — passed.

## Limits

Supabase connectivity, provider credentials, evaluator commands, and project
context coverage checks will be added in later milestones.
