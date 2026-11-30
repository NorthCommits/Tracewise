# Tracewise — Product Requirements Document

**Status:** Draft  
**Product type:** Local-first Python terminal application with Supabase persistence  
**Product name:** Tracewise

## 1. Product summary

Tracewise is a project-aware reliability and improvement system for production AI agents. It connects to an existing agent project, builds a structured graph of its prompts, code, tools, business rules, schemas, tests, and dependencies, and relates that project context to execution traces. When a failure is detected or reported, Tracewise helps diagnose the likely cause and proposes a repair. Candidate changes are evaluated against replayable cases and regression checks before a person approves them.

Customers bring their own LLM credentials. Tracewise does not bundle or subsidize an inference model. Supabase provides hosted PostgreSQL persistence and related backend services. Project source context remains in the target project root by default; only explicitly selected, policy-allowed information is sent to the configured model provider.

## 2. Problem

Agent failures are difficult to fix because teams often have fragmented traces, prompts, rules, source code, and tests. The visible bad answer may be a downstream symptom of an earlier bad retrieval, tool result, policy interpretation, or orchestration decision. Existing logging helps show what happened, but teams still need to connect evidence to project implementation, determine what should have happened, and validate a proposed change.

## 3. Target users

- AI/ML engineers maintaining agent-backed services.
- Backend engineers responsible for production integrations and tools.
- Technical leads who need evidence-backed failure analysis and controlled remediation.
- Small teams that need a consistent improvement workflow without adopting a heavyweight observability platform.

## 4. Product goals

- Make it straightforward to connect a Python agent project and import or capture execution traces.
- Build a project-specific, refreshable graph of relevant implementation context.
- Tie every finding and repair candidate to the exact project snapshot and trace evidence used.
- Support diagnosis, repair planning, evaluation, approval, and rollback in one terminal workflow.
- Support BYO-LLM configuration and minimize unnecessary source or trace disclosure.
- Use an explicit agent workflow from the start, with controlled state transitions and human approval gates.

## 5. Non-goals

- Automatically deploying code or prompt changes to production.
- Replacing a team’s source control, CI, observability stack, or incident management system.
- Guaranteeing correctness when the project provides no tests, business rules, feedback, or other correctness signals.
- Requiring customers to rewrite their agent in DSPy or a particular runtime framework.
- Training or hosting a foundation model on the customer’s behalf.

## 6. Core user workflow

1. Initialize Tracewise in an existing project.
2. Configure Supabase and a user-supplied model provider.
3. Select project paths, secrets exclusions, trace sources, business rules, and evaluation commands.
4. Build the initial project context graph in the project root.
5. Import traces or enable an instrumented adapter.
6. Review detected or reported failures and their evidence.
7. Run root-cause analysis against the matching project snapshot.
8. Generate prompt/configuration proposals or a code patch.
9. Evaluate candidates against the triggering case and regression set.
10. Approve, export, or reject the candidate; refresh context after accepted changes.

## 7. Functional requirements

### 7.1 Project initialization and context

- Provide a `tracewise init` workflow that creates a project-local `.tracewise/` directory and starter configuration without overwriting existing files.
- Discover Git-tracked files and respect `.gitignore`, `.tracewiseignore`, and explicit exclusions.
- Extract project entities including agents, prompt templates, model calls, tools, business rules, schemas, tests, configuration, and key code symbols.
- Build a graph of entities and relationships such as `calls`, `uses_prompt`, `uses_tool`, `constrained_by`, `validated_by`, and `depends_on`.
- Store graph artifacts and snapshot metadata under `.tracewise/` in the target project root. Do not upload source files to Supabase by default.
- Detect changed files and refresh only affected entities/relationships when possible; support full rebuild.
- Version each context snapshot with Git commit, file hashes, indexing version, and timestamp.
- Allow users to inspect sources and relationships supporting any diagnosis.

### 7.2 Trace ingestion and normalization

- Accept JSONL traces as the first general-purpose import format.
- Define an adapter contract for OpenTelemetry and popular agent frameworks; adapters must normalize to the same trace event schema.
- Preserve run and span IDs, timestamps, model/provider metadata, prompt identifiers, tool calls/results, errors, outputs, token/cost metadata when available, and feedback/outcome signals.
- Support redaction rules and field-level exclusion before persistence or model submission.
- Associate every trace with the project snapshot and runtime/config version when known.

### 7.3 Failure detection and evidence

- Detect deterministic failures such as exceptions, timeouts, schema violations, failed assertions, and tool errors.
- Ingest human labels, user corrections, explicit ratings, downstream outcomes, and evaluator results.
- Support optional model-based evaluators as hypotheses, with confidence and evidence; do not label them as ground truth by default.
- Distinguish `confirmed`, `suspected`, and `dismissed` failures.
- Group similar failures while preserving the original examples and trace IDs.

### 7.4 Diagnosis and repair planning

- Analyze the full trace plus relevant project graph context and snapshot.
- Identify likely causal event(s), downstream symptoms, supporting evidence, uncertainty, and competing hypotheses.
- Classify likely repair surface as prompt/context, retrieval, tool/API, orchestration, business rule, schema/validation, application code, or unknown.
- Recommend a next investigation or repair plan before generating a change.
- Produce prompt/config candidates or code diffs; clearly identify the exact files/configuration affected.
- Never silently modify application source or deploy a change.

### 7.5 Optimization and evaluation

- Provide an optimizer interface independent of any particular research library.
- Integrate GEPA as an optional prompt/program optimizer for cases with a usable metric and evaluation examples.
- Integrate DSPy as an optional optimizer/runtime adapter for teams using DSPy modules or willing to define an explicit DSPy program. Do not make DSPy mandatory.
- Run candidate evaluations in an isolated process/environment using customer-defined commands and configured datasets.
- Compare candidate against baseline on the triggering examples and regression suite.
- Report correctness, business-rule compliance, schema validity, safety checks, latency, token usage, and cost when available.
- Require configurable acceptance thresholds; block candidates that fail required checks.

### 7.6 Approval and lifecycle

- Show candidate diffs, evidence, evaluation deltas, context snapshot, and model/optimizer metadata.
- Support explicit approve/reject, patch export, and local application of an approved patch.
- Refresh project context after an approved/merged change; preserve prior snapshots.
- Support rollback to a previously accepted prompt/configuration or patch where Tracewise owns the artifact.
- Keep an auditable lifecycle record for each finding and candidate.

### 7.7 Terminal interface

- Provide a command interface for automation and a Textual TUI for interactive review.
- Offer clear navigation for project status, traces, failures, diagnosis, candidates, evaluations, and settings.
- Provide non-interactive output modes suitable for CI and scripts, including JSON output.
- Show what data will be sent to the configured model before high-sensitivity operations.
- Keep every action available through a documented command or keyboard-accessible TUI operation.

## 8. Data and privacy requirements

- BYO-LLM credentials must be loaded from environment variables or a local secrets mechanism and never written into project graph artifacts, logs, traces, or Supabase rows.
- `.env` files are excluded from context discovery by default.
- Supabase stores application metadata, normalized traces/failure records as configured, snapshots metadata, evaluations, and audit records. Source context is local by default.
- Provide retention/deletion controls and tenant/project ownership boundaries.
- Apply row-level security (RLS) to every customer-owned Supabase table.
- Make outbound model calls inspectable and redactable.

## 9. Success measures

- Time from a reported failure to an evidence-backed diagnosis.
- Percentage of findings with a reviewable trace and source evidence.
- Root-cause attribution precision on a labeled benchmark.
- Candidate pass rate on triggering and regression cases.
- Regression rate after accepted changes.
- Setup completion rate and time to first imported trace.
- Model cost per diagnosis/evaluation and local processing time.

## 10. Risks and dependencies

- Correctness depends on signals supplied by the customer; model self-judgment alone is insufficient.
- Generic source analysis may miss runtime behavior, dynamic configuration, or external service state.
- Trace and source content may contain secrets or regulated data; redaction and data-boundary controls are required before model submission.
- Agent frameworks and model-provider APIs change; adapters must be versioned and isolated.
- Supabase credentials and project URL alone may not be sufficient for administrative setup; database migrations require a suitable key or linked CLI project and explicit project access.

## 11. Initial product scope

- Python CLI plus Textual TUI.
- Project-local context graph and versioned refresh.
- JSONL trace import and normalized event schema.
- Supabase-backed metadata, trace, finding, and evaluation persistence.
- BYO-LLM provider configuration.
- LangGraph-orchestrated diagnosis/repair/evaluation workflow.
- Evidence-backed diagnosis and prompt/config candidate generation.
- GEPA integration behind the optimizer interface; DSPy integration designed as an optional adapter.
- Local regression evaluation, human approval, patch export, and context refresh.
