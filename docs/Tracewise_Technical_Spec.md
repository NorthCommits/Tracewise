# Tracewise — Technical Specification

## 1. Technical direction

- **Runtime:** Python 3.12+.
- **Packaging/environment:** `uv`, `pyproject.toml`, lockfile, typed Python.
- **Product form:** installable CLI plus Textual terminal UI.
- **Agent orchestration:** LangGraph from the start for durable, explicit diagnosis/repair/evaluation workflows with checkpoints and human-interrupt nodes.
- **Database/backend:** Supabase PostgreSQL with Auth/RLS as appropriate; Supabase Storage optional for user-selected large artifacts.
- **Project context:** local `.tracewise/` directory inside the customer project; source files and graph payload remain local by default.
- **Model policy:** BYO-LLM; provider keys supplied by the user and never stored in application tables.
- **Optimizer integration:** GEPA and DSPy behind independent adapter interfaces.

## 2. Proposed component layout

```text
tracewise/
  cli/                 Typer commands and command output
  tui/                 Textual screens, widgets, key bindings
  config/              Config loading, validation, secret references
  project/             Git discovery, scanning, ignore rules, snapshots
  context/             Parsers, entity extraction, graph store, incremental refresh
  traces/              Input schemas, JSONL import, normalization, adapters
  detection/           Deterministic checks, evaluator integration, clustering
  diagnosis/           LangGraph workflow nodes and evidence assembly
  repair/              Candidate schemas, prompt/config generation, patch handling
  optimizers/          Common interface, GEPA adapter, DSPy adapter
  evaluation/          Replay harness, regression sets, metrics, sandbox runner
  providers/           BYO model-provider abstraction and usage metadata
  supabase/            Client, migrations, repositories, RLS-aware queries
  security/            Redaction, path policy, subprocess restrictions
  audit/               Local/Supabase operation and approval records
```

This is a logical module layout; implementation may begin as a single Python package with strict module boundaries.

## 3. CLI and TUI

- Typer command groups: `init`, `project`, `context`, `traces`, `failures`, `diagnose`, `candidate`, `evaluate`, `approve`, `refresh`, `rollback`, `supabase`, `doctor`.
- Textual provides interactive navigation, tables, trace detail, graph neighborhood inspection, and candidate diff/evaluation review.
- All core actions must also support non-interactive execution for CI and automation.
- Use structured JSON output for scriptable commands and concise human-readable output by default.
- Commands that modify files require clear preview/confirmation options; CI mode uses explicit flags/policies.

## 4. LangGraph design

### 4.1 Why LangGraph

Tracewise requires a multi-stage workflow with persistent state, retries, conditional branches, traceable decisions, and explicit human review. LangGraph models the workflow as a state graph rather than hiding control flow in autonomous agent loops. Agent nodes can be added where language reasoning is useful, while deterministic retrieval, validation, and policy checks remain ordinary functions.

### 4.2 Graph state

State should include typed references rather than duplicating large payloads:

- `project_id`, `snapshot_id`, `failure_case_id`, `run_ids`.
- `trace_summary`, `evidence_refs`, `context_entity_ids`.
- `hypotheses`, `diagnosis`, `repair_surface`, `validation_plan`.
- `candidate_id`, `evaluation_id`, `approval_decision`.
- `errors`, `retry_count`, `workflow_status`, `audit_ids`.

Large traces, graph data, and patches live in local artifact storage or configured Supabase records; checkpoint state points to them.

### 4.3 Node responsibilities

- `load_case`: authorization and record loading.
- `resolve_snapshot`: pin and verify project context version.
- `reconstruct_trace`: normalize event order and relationships.
- `retrieve_context`: graph neighborhood plus source excerpts with provenance.
- `generate_hypotheses`: provider-backed structured diagnosis candidates.
- `verify_hypotheses`: deterministic checks and targeted evidence retrieval.
- `classify_and_plan`: cause category, confidence, repair/test plan.
- `human_review`: pause/resume checkpoint.
- `generate_candidate`: optimizer/repair strategy dispatch.
- `run_evaluation`: isolated replay and regression checks.
- `candidate_review`: present outcomes and record decision.
- `refresh_context`: incremental graph update after accepted change.

### 4.4 Checkpointing and resumability

- Use a development/local checkpointer for local runs and a production-compatible checkpoint backend selected during implementation.
- Supabase may store workflow metadata/checkpoint references, but do not assume it is a LangGraph checkpointer without a validated adapter.
- Make retries idempotent; use workflow/run IDs and unique operation keys.
- Human approval is an interrupt/resume event, not a prompt instruction to the model.

## 5. Project context graph

### 5.1 Local artifacts

```text
.tracewise/
  config.toml
  context/
    snapshots/<snapshot-id>/manifest.json
    snapshots/<snapshot-id>/graph.jsonl
    current.json
  traces/                 optional local raw/normalized cache, retention-configured
  cases/                  case and evaluation fixtures, redacted
  candidates/             prompts, patches, reports
  cache/                  disposable parse/index cache
```

All generated paths should be added to a Tracewise-managed `.gitignore` section where appropriate. User-owned config and fixtures can be committed if the user chooses. Never write credentials into these paths.

### 5.2 Graph entities

- `Project`, `Snapshot`, `File`, `Symbol`, `Agent`, `Prompt`, `ModelCall`, `Tool`, `BusinessRule`, `Schema`, `Test`, `Evaluator`, `Config`, `TraceRun`, `FailureCase`, `Candidate`, `Evaluation`.

### 5.3 Relationships

- `contains`, `imports`, `calls`, `uses_prompt`, `uses_tool`, `configured_by`, `constrained_by`, `validates_with`, `covered_by_test`, `observed_in`, `caused_candidate`, `evaluated_by`, `supersedes`.

### 5.4 Extraction strategy

- Prefer deterministic parsers and language tooling for syntax, imports, symbols, decorators, configuration, and test references.
- Use model-assisted extraction only for semantic relationships that static analysis cannot establish; store model ID, prompt/version, confidence, and supporting source spans.
- Every edge/entity must include provenance (file, line/range or trace/span reference) and extraction method.
- Represent unknown and low-confidence relationships explicitly; do not convert missing data to asserted facts.
- Incremental refresh computes changed file hashes and affected dependents; full rebuild remains available.

### 5.5 Search

- First implementation: exact identifiers, file paths, symbol names, graph traversal, and lexical search.
- Optional semantic search may use user-configured embeddings or a configured provider; no embedded API/model service is bundled.
- Supabase `pgvector` may store embeddings only if enabled, consented, and migration/configuration supports it. Keep local graph as the source of truth for source context.

## 6. Data model and Supabase

### 6.1 Supabase responsibilities

- PostgreSQL: projects, memberships, snapshots metadata, trace/run metadata, findings, diagnoses, candidates, evaluations, workflow status, approvals, audit events.
- Supabase Auth: user identity and project membership if multi-user operation is enabled.
- Supabase Storage: optional redacted large artifacts; local storage remains default.
- Realtime: optional later feature for shared review updates; not required for initial implementation.

### 6.2 Initial logical tables

- `organizations` (optional until multi-tenant requirement is finalized).
- `projects`: owner/workspace, name, repository identifier, local project UUID, settings metadata.
- `project_members`: user/project role mapping.
- `context_snapshots`: snapshot ID, project ID, git commit, manifest hash, extractor version, status, timestamps.
- `trace_runs`: project/snapshot reference, source, external run ID, status, timestamps, redacted summary, retention state.
- `trace_spans`: run ID, parent span ID, event type, timing, redacted payload/reference, metadata.
- `feedback_events`: run/span reference, source, label/outcome, evidence, timestamp.
- `failure_cases`: status, category, confidence, references to runs/snapshot, summary.
- `diagnoses`: failure case, hypotheses, evidence references, selected cause, model/workflow metadata.
- `candidates`: diagnosis, candidate type, artifact reference, baseline reference, status.
- `evaluations`: candidate, dataset/version, metrics, checks, status, runtime metadata.
- `approvals`: candidate, actor, decision, comments, timestamp.
- `workflow_runs`: graph/workflow version, checkpoint reference, status, errors, timestamps.
- `audit_events`: actor/action/resource, metadata, timestamp.

Schema is subject to migration review before implementation. Large source excerpts and credentials should not be stored in Supabase by default.

### 6.3 Security and access

- Enable RLS on every customer-owned table before inserting production data.
- Scope every row by project and enforce membership/ownership in policies.
- Client-side CLI uses only an appropriately scoped user token for normal operations; service-role credentials must never be embedded in the CLI or distributed to end users.
- Use Supabase CLI migrations as the schema source of truth; separate local development, staging, and production projects.
- `SUPABASE_URL` is not secret, but keys/tokens are. Never display `.env` contents in logs or diagnostics.
- Initialization must validate presence of required variables without echoing values. Do not assume `supabase init` connects to an existing hosted project; linking and migration push are distinct operations and require authentication/target verification.

### 6.4 Initial authorization migration

The first applied migration establishes the `projects` and `project_members`
tables before trace, finding, or candidate data is introduced. A project has an
authenticated owner and explicit `owner`, `admin`, `editor`, or `viewer`
memberships. RLS policies are restricted to `authenticated` and call private,
security-definer membership helpers to avoid recursive policy evaluation.
Direct client membership updates and deletion are deliberately excluded from
this baseline; they require a later audited lifecycle design.

### 6.5 Trace-ingestion migration

The trace-ingestion migration adds `context_snapshots`, `trace_runs`,
`trace_spans`, and `feedback_events`. Each table has a project identifier,
RLS, member read access, and owner/admin/editor write access. It grants no
client delete privilege. Composite foreign keys prevent a run, span, or
feedback reference from crossing project boundaries. Only redacted metadata or
payloads belong in these tables; source files and raw JSONL input remain local
by default.

## 7. BYO-LLM provider layer

- Define a `ModelProvider` interface for structured completion, supported model metadata, retry behavior, timeout, and usage reporting.
- Provider implementations are isolated; customers select provider/model and supply their own credentials.
- Avoid storing raw keys in Supabase, graph files, traces, command history, or audit payloads.
- Prefer environment variables or OS keychain integrations; `.env` is development-only and ignored by Git.
- Include request preview/redaction and configurable data minimization.
- Use deterministic low-temperature settings for classification/structured extraction where appropriate; retain provider output and version metadata for audit.
- No hard dependency on a single provider or on LiteLLM; provider abstraction can use LiteLLM if its current API and license fit after verification.

## 8. GEPA and DSPy integrations

### 8.1 Shared optimizer contract

Inputs: baseline artifact, task/program description, labeled or scored examples, metric/evaluator, budget, allowed mutation scope.
Outputs: ranked candidates, run metadata, per-example scores, cost/usage, and reproducibility metadata.

The core Tracewise workflow owns dataset selection, failure confirmation, evaluation gates, candidate review, versioning, and approval. Optimizer libraries only produce candidate improvements.

### 8.2 GEPA

- Invoke after a confirmed issue is mapped to an editable prompt/instruction or supported program surface.
- Supply representative train/dev examples, structured execution feedback, and a task metric.
- Use bounded token/call/iteration budgets and candidate caps.
- Evaluate selected candidates independently against held-out regression cases; optimizer scores alone do not authorize approval.
- Persist GEPA version/configuration, seed if available, metric, exampleset version, and candidate hashes.
- Do not use GEPA for generic root-cause attribution or unrestricted source-code modification.

### 8.3 DSPy

- Offer two modes: (1) ingest/observe an existing DSPy program, and (2) optimize a customer-designated DSPy module when they have signatures, examples, and metrics.
- Do not require a non-DSPy backend to be rewritten.
- Compile/optimize only within declared modules and mutation scope; keep compiled artifacts as candidates.
- Run Tracewise’s independent regression/evaluation gate after DSPy optimization.
- Pin DSPy version and optimizer settings because library APIs evolve.

## 9. Trace schema

Normalized entities should include:

- **Run:** `run_id`, `project_id`, `snapshot_id`, start/end, status, input/output references, source, labels, provider/model metadata.
- **Span/event:** `span_id`, `parent_span_id`, sequence/time, event type, component/agent, input/output references, status/error.
- **Model call:** provider/model, prompt/template ID and version, parameters, token/cost/latency fields when available.
- **Tool event:** tool name/version, arguments/result references, error, external request correlation ID.
- **Feedback/outcome:** source, label, expected result or outcome reference, confidence/authority, timestamp.
- **Provenance:** ingestion adapter/version, redaction policy, source record reference, snapshot association method.

Payload fields must support redaction and local references so sensitive data need not be uploaded.

## 10. Evaluation and sandboxing

- Evaluator interface supports deterministic assertions, user tests, model judges, and task-specific metrics.
- Always report each evaluator’s identity/version and distinguish deterministic from probabilistic results.
- Re-run original failure examples and regression fixtures; test perturbations when defined.
- Do not execute untrusted project code without explicit user configuration and isolation.
- Run commands with allowlisted executables, working-directory restrictions, timeouts, output caps, and environment filtering.
- Candidate evaluation must be isolated from production credentials and live side-effecting tools by default.
- `failed` and `inconclusive` are different outcomes; only passing required gates makes a candidate eligible for human review.

## 11. Configuration

Use `.tracewise/config.toml` for non-secret project settings, including:

- Project UUID and display name.
- Include/exclude paths and redaction rules.
- Trace sources/adapters and retention.
- Supabase project reference and environment-variable names for URL/key (never literal credentials in committed config).
- Model provider/model ID and credential variable name.
- Business rules, evaluator definitions, dataset paths, and thresholds.
- Allowed evaluation commands and limits.
- Approval policy, optimizer budgets, and local artifact paths.

Validate config with a versioned schema and provide `tracewise doctor` to report missing/mismatched settings without revealing secrets.

## 12. Reliability, observability, and errors

- Structured logs with correlation IDs and secret/payload filtering.
- Workflow status and checkpoint persistence for resumable work.
- Bounded retries with backoff for transient provider/Supabase failures.
- Idempotent imports and migration operations.
- Health checks for Supabase, model provider, local graph snapshot, and configured evaluators.
- Telemetry is opt-in; local audit history is available even if remote sync is disabled.

## 13. Testing and quality strategy

- Unit coverage for schemas, redaction, file filters, graph entities/edges, snapshot hashes, and state transitions.
- Integration checks for Supabase RLS/migrations, provider adapters, JSONL import, and LangGraph checkpoint/resume.
- Evaluation benchmark with labeled trace failures and known root causes; measure attribution and repair regression outcomes.
- Security checks for secret leakage, path traversal, unsafe subprocess execution, and cross-project row access.
- Contract tests for optimizer adapters and framework trace adapters.

## 14. Build sequence

1. Repo scaffolding, configuration, local artifacts, CLI shell, Supabase migrations, and RLS baseline.
2. Project scanner, deterministic context graph, snapshot manifest, and refresh.
3. Trace schema and JSONL import; Supabase repositories.
4. LangGraph diagnosis with evidence retrieval and human checkpoint.
5. Evaluation harness and candidate lifecycle.
6. GEPA adapter for prompt candidates.
7. Textual review experience and patch export.
8. DSPy adapter and selected telemetry/framework integrations.

Each stage should keep interfaces stable and avoid implying automatic self-deployment.
