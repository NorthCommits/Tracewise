# Milestone 0001: Project Initialization

## Status

Complete

## Scope

Provide a Python 3.12+ `uv` project foundation and a safe `tracewise init`
command.

## Delivered behavior

- The installable `tracewise` command exposes `tracewise init` through Typer.
- Initialization finds the enclosing Git root from the supplied path.
- It creates `.tracewise/config.toml` and the `context`, `traces`, `cases`,
  `candidates`, and `cache` directories.
- The generated TOML contains only a schema version, generated project UUID,
  and display name; it contains no credentials.
- It appends a Tracewise-managed `.tracewise/` ignore rule without replacing
  existing user-owned `.gitignore` rules.
- It refuses to run outside a Git repository and refuses to overwrite an
  existing `.tracewise` directory.

## Verification

- `uv run pytest tests/test_cli.py` — 3 passed.
- `uv run ruff check .` — passed.
- `git diff --check` — passed.

## Limits

The command does not yet validate Supabase connectivity, scan project files,
import traces, or invoke a model provider. Those operations belong to later
milestones.
