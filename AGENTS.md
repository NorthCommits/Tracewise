# AGENTS.md — Tracewise Project Instructions

## Project purpose

Tracewise is a Python terminal application that builds a project-local graph of an AI agent codebase, analyzes agent traces against that versioned context, and proposes changes that are evaluated and explicitly approved. Users bring their own LLM credentials. Supabase is used for configured persistence and shared backend services. Project source context stays in the target project root by default.

## Collaboration rules

- Read the PRD, Process Design Document, and Technical Specification before making architectural changes.
- Do not start implementation or modify files unless the user asks for implementation. When asked, inspect the existing code and preserve established patterns.
- Do not run tests unless the user asks to test or verify implementation. If verification is requested, run the narrowest relevant checks and report exact outcomes.
- Ask before destructive, irreversible, production, remote, or externally visible actions. Do not deploy, merge, push, or change hosted Supabase data unless explicitly requested for that action.
- Do not expose `.env`, provider credentials, Supabase keys, tokens, or sensitive trace payloads in output, logs, generated context, or documentation.
- Do not make assumptions about repository paths or Supabase project linkage; inspect configuration safely first.

## Architecture constraints

- Use Python 3.12+ and `uv` for environment and dependency management.
- Keep core functionality modular and typed. Keep I/O, provider calls, database access, parsing, and workflow orchestration behind clear interfaces.
- Use LangGraph for the multi-step diagnosis/repair/evaluation workflow, with explicit state, bounded retries, checkpoints, and human approval interrupts. Prefer deterministic functions for policy, validation, and evidence checks.
- Keep agent framework adapters separate from the core trace and diagnosis schemas.
- Keep GEPA and DSPy behind a common optimizer interface. GEPA may propose prompt/program candidates when metrics and examples exist; DSPy is optional for DSPy-based programs. Neither optimizer may approve, apply, or deploy its own candidate.
- Keep Textual presentation separate from CLI commands and application services.
- Treat `.tracewise/` as the local project context/artifact root. Never ingest `.env` or secrets. Respect `.gitignore`, `.tracewiseignore`, configured path boundaries, and retention settings.
- Supabase schema changes must be versioned migrations. Enable and review RLS for customer data. Never ship or embed a Supabase service-role key in the CLI.
- Never upload source files or raw traces by default. Send only the minimum redacted context needed for a user-configured model request.

## Failure and repair safety

- Distinguish observed, suspected, and confirmed failures. An LLM judge is evidence, not ground truth, unless the user explicitly configures and accepts that policy.
- Pin every diagnosis and candidate to a project-context snapshot and trace/evaluation version.
- Cite provenance for extracted graph entities, relationships, diagnoses, and recommendations.
- Preserve uncertainty and competing root-cause hypotheses when evidence is incomplete.
- Evaluate a candidate against the triggering case and regression suite before it is eligible for review.
- A passing evaluation makes a candidate reviewable; it does not mean approved or production-ready.
- Do not silently edit user code, invoke live side-effecting tools, or deploy changes. Show diffs and require explicit user approval before applying local changes.
- Treat evaluator crashes/timeouts as inconclusive, not passing.

## Code and dependency standards

- Use current stable dependency APIs and verify library-specific behavior against official/current documentation when implementing.
- Pin dependencies using the project’s `uv` lockfile workflow; avoid unnecessary dependencies.
- Add type annotations to public interfaces and use structured models for persisted/workflow data.
- Keep secrets out of exception strings and telemetry. Redact user-controlled payloads before logging.
- Make imports, migrations, workflow steps, and refresh operations idempotent where practical.
- Add or change tests only when requested by the user; when tests are requested, cover both expected behavior and relevant failure paths.

## Documentation and changes

- Update the relevant technical/process documentation when implementation changes architecture, schemas, commands, privacy behavior, or approval flow.
- Prefer small, reviewable changes and explain what changed, why, and any limitations in the final response.
- Do not claim a Supabase project is connected or initialized unless the CLI confirms the target and authentication state without exposing secrets.
