# Tracewise Architecture

## Purpose

Tracewise is a local-first reliability and controlled-improvement system for
AI-agent projects. It turns project context and execution traces into
evidence-backed diagnoses and reviewable change candidates. It never treats a
model output, an optimizer result, or a passing evaluation as authorization to
modify or deploy customer code.

## Architectural principles

- Keep project source, raw traces, and credentials local by default.
- Pin every diagnosis, candidate, and evaluation to immutable context and
  trace versions.
- Prefer deterministic extraction, policy checks, and validation over model
  inference. Preserve uncertainty where evidence is incomplete.
- Put I/O at the edges. Domain models and decisions must be independently
  testable without a terminal, provider, database, or subprocess.
- Treat every external system as optional and failure-prone; local artifacts
  must remain useful while remote synchronization is unavailable.
- Require an explicit human approval transition before a candidate can be
  applied. Deployment remains outside Tracewise.

## System shape

```text
                         ┌──────────────────────────────┐
                         │ CLI / Textual presentation   │
                         └──────────────┬───────────────┘
                                        │ application commands
┌─────────────────┐     ┌───────────────▼────────────────┐     ┌─────────────────┐
│ Target project  │────▶│ Application services            │────▶│ Supabase        │
│ source + traces │     │ context · traces · cases        │     │ metadata + RLS  │
└────────┬────────┘     │ diagnosis · candidates · eval   │     └─────────────────┘
         │              └───────┬───────────────┬─────────┘
         │                      │               │
         ▼                      ▼               ▼
┌─────────────────┐   ┌────────────────┐  ┌───────────────────┐
│ .tracewise/     │   │ LangGraph      │  │ Model providers   │
│ snapshots and   │   │ durable, typed │  │ redacted, BYO     │
│ local artifacts │   │ workflow       │  │ credentials       │
└─────────────────┘   └────────────────┘  └───────────────────┘
```

The CLI and TUI invoke application services; neither owns business policy.
Application services coordinate ports, domain validation, and local artifacts.
Adapters implement those ports for filesystems, Git, model providers,
Supabase, trace formats, optimizers, and subprocess evaluation.

## Module boundaries

```text
tracewise/
  cli/          Typer commands, output formatting, exit codes
  tui/          Textual screens and view models
  config/       non-secret configuration loading and validation
  project/      repository discovery, path policy, snapshots
  context/      parsers, graph extraction, provenance, refresh
  traces/       JSONL input, normalization, framework adapters
  detection/    deterministic checks, evaluator adapters, grouping
  diagnosis/    LangGraph assembly, evidence, hypotheses, planning
  repair/       candidate artifacts, diff generation, patch export
  evaluation/   isolated replay, regression checks, result aggregation
  optimizers/   common optimizer port with GEPA and DSPy adapters
  providers/    structured-completion provider port and usage metadata
  supabase/     repositories, migrations, RLS-aware persistence
  security/     redaction, path controls, subprocess policy
  audit/        operation and approval records
```

Dependencies point inward: presentation and adapters depend on application and
domain contracts; domain contracts do not import presentation frameworks,
Supabase clients, or provider SDKs. Framework-specific trace adapters remain
outside the normalized trace schema.

## Core data ownership

| Data | System of record | Requirement |
| --- | --- | --- |
| Source context graph and snapshots | `.tracewise/context/` | Local by default; content-addressed manifest and provenance. |
| Raw or normalized trace cache | `.tracewise/traces/` when enabled | Retention- and redaction-controlled. |
| Candidate artifacts and reports | `.tracewise/candidates/` | Immutable baseline/candidate references and visible diffs. |
| Shared metadata and audit records | Supabase when configured | Project-scoped RLS and versioned migrations. |
| Provider credentials | Environment or OS secret store | Never persist in artifacts, logs, or Supabase rows. |

Supabase stores references and redacted metadata by default, not project source
or raw trace payloads. A source excerpt may leave the machine only when an
operation's policy permits it and the user can inspect the outbound request.

## Supabase authorization and trace-ingestion baseline

The first Supabase migration establishes `projects` and `project_members`.
Every project has an authenticated owner and explicit memberships with
`owner`, `admin`, `editor`, or `viewer` roles. Row-level-security policies are
limited to the `authenticated` role and use private, security-definer helper
functions for membership checks so policies do not recursively query a table
protected by its own RLS rules. The initial migration allows membership
creation but intentionally omits client-side membership updates and deletion;
role-management workflows will be added only with explicit lifecycle and audit
rules.

The trace-ingestion migration adds `context_snapshots`, `trace_runs`,
`trace_spans`, and `feedback_events`. Each row is project-scoped, every table
has RLS enabled, authenticated members may read, and owners, admins, and
editors may write. The migration does not grant client-side delete privileges.
Composite foreign keys keep snapshot, run, span, and feedback records in the
same project. The CLI currently writes redacted normalized import reports to
`.tracewise/traces/imports/` through a persistence port; it does not contact
Supabase or upload trace payloads during import.

## Domain model and provenance

Every persisted domain record has a stable identifier, schema version,
timestamps, and provenance. Graph entities and edges cite a source file range
or trace/span reference plus their extractor and confidence. A diagnosis cites
the snapshot, run IDs, evidence references, and unresolved alternatives. A
candidate cites its baseline, diagnosis, mutation scope, generator version, and
evaluation reports.

Use typed Pydantic v2 models at configuration, persistence, provider, and
workflow boundaries. Use `model_validate`, `model_dump`, and
`model_dump_json`; do not introduce Pydantic v1 compatibility APIs such as
`parse_obj`, `dict`, or `json` in new code.

## Workflow architecture

The diagnosis workflow uses a typed LangGraph `StateGraph` with small state
references rather than embedded source or raw trace payloads. Nodes load a
case, resolve its snapshot, reconstruct the trace, retrieve context, generate
and verify hypotheses, classify and plan, generate a candidate, evaluate it,
and stop for review. Deterministic policy and evidence checks remain ordinary
functions, not model nodes.

Workflow runs use a checkpointer selected by environment and a stable workflow
thread identifier. The local implementation uses a development-appropriate
saver; production checkpoint storage must be selected only after validating a
supported adapter. Approval is a durable interrupt/resume boundary, not an LLM
instruction. Retries require idempotency keys and bounded retry policy.

## Evaluation boundary

Evaluation runs in an isolated process with an allowlisted executable,
restricted working directory, filtered environment, time and output limits,
and no production credentials or live side-effecting tools by default. A crash
or timeout yields `inconclusive`, never `passed`.

## Delivery order

1. Typed package foundation, configuration schema, `.tracewise` layout, CLI
   shell, audit primitives, and migration/RLS baseline.
2. Deterministic project scanning, context graph, manifests, provenance, and
   incremental refresh.
3. Normalized trace schema, JSONL ingestion, redaction, and persistence ports.
4. LangGraph diagnosis with evidence retrieval and a human checkpoint.
5. Candidate lifecycle and isolated evaluation harness.
6. GEPA, TUI review, patch export, then optional DSPy and framework adapters.

Each milestone must leave a usable, safe interface and must not imply automatic
self-deployment.
