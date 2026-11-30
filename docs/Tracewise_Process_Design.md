# Tracewise — Process Design Document

## 1. Purpose

This document defines how Tracewise moves from project setup through trace-based diagnosis and controlled improvement. The workflow is designed to be repeatable, inspectable, and safe for production projects.

## 2. Operating principles

- A diagnosis always uses a pinned project-context snapshot.
- Observed output, inferred failure, and confirmed failure are separate states.
- The customer’s business rules and test oracles define correctness where available.
- An LLM may interpret evidence or propose changes, but cannot approve its own candidate.
- Candidate changes are evaluated before application; production deployment remains outside Tracewise’s automatic workflow.
- Project files remain local by default. External model calls use only selected, redacted context.
- Supabase is the persistence/control plane for configured records; `.tracewise/` is the local project workspace and source-context store.

## 3. Actors

- **Developer/operator:** configures project, imports traces, reviews findings, approves or rejects candidates.
- **Tracewise CLI/TUI:** orchestrates jobs, displays evidence, manages context and local artifacts.
- **LangGraph workflow:** executes durable, stateful diagnosis and repair stages with explicit transitions.
- **Configured model provider:** performs language-model tasks using customer credentials.
- **Supabase:** stores authenticated project data and workflow records under RLS.
- **Project environment:** supplies source files, tests, evaluation commands, and optionally a sandbox for replay.

## 4. End-to-end process

### 4.1 Initialize project

1. User runs `tracewise init` from the target repository.
2. CLI verifies Git root, checks existing configuration, and creates `.tracewise/` artifacts only when safe.
3. User selects project paths, excluded paths, trace format, model provider, Supabase project, and privacy policy.
4. CLI validates configuration without printing secrets.
5. CLI creates or verifies Supabase schema/migrations only when authenticated access is configured.

**Output:** project configuration, local context workspace, Supabase project registration, initialization report.

### 4.2 Build project context graph

1. Scanner enumerates eligible project files, respecting Git ignore and Tracewise exclusions.
2. Parsers extract code symbols, prompt templates, tool definitions, rules, schemas, tests, and configuration references.
3. Entity resolver assigns stable identifiers and file/line provenance.
4. Relationship builder links entities using imports/calls/config references and optional model-assisted extraction for ambiguous semantic links.
5. Graph validator identifies unresolved references, parse errors, unsupported files, and low-confidence edges.
6. Snapshot builder records Git commit, content hashes, extractor versions, and graph checksum under `.tracewise/context/`.

**Output:** versioned local project graph and a summary of coverage/gaps. Semantic extraction is labeled with confidence and provenance.

### 4.3 Ingest and normalize traces

1. Trace source supplies JSONL or adapter events.
2. Ingestion validates schema, deduplicates by source/run identifiers, and applies configured redaction.
3. Normalizer maps events into Tracewise Run, Span, ToolEvent, ModelCall, Feedback, and Outcome records.
4. Ingestion associates run with the closest known project snapshot and runtime versions; unresolved association is explicit.
5. Persist configured trace fields to Supabase and keep raw input locally only under configured retention.

**Output:** normalized trace and ingestion report, including dropped/invalid records.

### 4.4 Detect and triage a failure

1. Deterministic detectors run first: exception, timeout, schema mismatch, failed assertion, tool error, and configured business-rule checks.
2. Feedback/outcome events attach to the run.
3. Optional evaluators score relevant dimensions and return evidence, confidence, and evaluator version.
4. Triage groups similar events and sets state to `suspected` or `confirmed` based on the evidence source and configured policy.
5. User can confirm, dismiss, annotate, or mark as needs-more-evidence.

**Output:** FailureCase record linked to trace(s), evidence, rules, and snapshot.

### 4.5 Diagnose root cause (LangGraph)

1. **Load case:** fetch trace, feedback, candidate snapshot, and relevant project graph neighborhood.
2. **Trace reconstruction:** order events and derive dependency/causal candidates; preserve original event references.
3. **Evidence gathering:** retrieve related prompts, code symbols, rules, schemas, tools, tests, and previous accepted cases from the pinned snapshot.
4. **Hypothesis generation:** produce a small set of possible causes with evidence and confidence.
5. **Hypothesis verification:** use deterministic checks, source references, replayable tool results, or targeted evaluator calls to challenge hypotheses.
6. **Attribution:** identify the earliest plausible causal event, distinguish downstream symptoms, and state unresolved uncertainty.
7. **Repair planning:** recommend a repair surface and a minimal validation plan.
8. **Human review checkpoint:** user may accept diagnosis, request another investigation, or close it.

**Output:** DiagnosisReport containing cause candidates, evidence pointers, uncertainty, classification, and proposed next action.

### 4.6 Generate a repair candidate

1. Router selects a repair strategy based on diagnosis type.
2. Prompt/config repair creates a candidate artifact with baseline and candidate versions.
3. GEPA may generate/evolve prompt candidates only if an explicit metric and suitable examples are configured.
4. DSPy optimizer may be invoked only for a DSPy program/adapter and its declared signatures/metrics.
5. Code repair creates a patch in a temporary branch/worktree or emits a patch file; it does not edit the protected working tree automatically.
6. Candidate includes rationale, files changed, source case, snapshot, generator/model/optimizer versions, and intended effect.

**Output:** CandidateChange in `proposed` state.

### 4.7 Evaluate candidate

1. Pin baseline and candidate artifacts.
2. Run the triggering failure examples, then regression fixtures and configured property/metamorphic checks.
3. Run project commands (tests, lint, type checks) in a controlled process with configured time/resource limits.
4. Score correctness, business-rule adherence, schema validity, safety, and operational cost/latency where available.
5. Compare candidate scores with baseline and enforce configured acceptance thresholds.
6. Mark candidate `passed`, `failed`, or `inconclusive`; preserve full evaluator evidence.

**Output:** EvaluationReport and candidate status. Passing means eligible for review, not automatically approved.

### 4.8 Review, apply, and refresh

1. TUI shows diagnosis, evidence, diff, evaluation, costs, and context snapshot.
2. User approves, rejects, or requests revision.
3. Approved prompt/config changes may be applied to the configured local target after a final diff check. Code patch is exported/applied only through explicit user action.
4. User merges/deploys through their normal Git/CI process.
5. On explicit refresh or detected accepted commit, Tracewise scans changed files and dependencies, updates the graph, and creates a new snapshot.
6. Tracewise links the new snapshot to the accepted candidate and reruns relevant regression cases if configured.
7. Rollback restores a previous owned prompt/config artifact or exports the inverse/revert patch; source-control rollback remains user-controlled.

## 5. Workflow state model

### Failure case states

`observed → suspected → confirmed → diagnosed → closed`

Alternative transitions: `suspected → dismissed`; `diagnosed → needs_more_evidence`; `closed → reopened`.

### Candidate states

`draft → evaluating → passed | failed | inconclusive → approved | rejected → applied → superseded | rolled_back`

Only a human or configured approval policy may transition a candidate into `approved`. No automated transition may deploy a candidate.

## 6. TUI flow

- **Home:** project/snapshot status, pending cases, last ingestion, Supabase/model configuration health.
- **Project graph:** entity search, relationships, provenance, coverage gaps, refresh status.
- **Runs:** filter and inspect normalized traces.
- **Failures:** triage, evidence, diagnosis reports, labels.
- **Candidate review:** patch/prompt diff, baseline comparison, evaluator output, approve/reject.
- **Settings:** providers, Supabase connection state, privacy, exclusions, eval commands, thresholds.
- **Activity:** audit timeline of scans, model calls, optimizer runs, evaluations, approvals, and refreshes.

## 7. Failure handling

- Invalid traces are quarantined with validation details; valid records continue processing.
- Supabase outage: local scan/import artifacts may be queued locally; no silent data loss; sync state is visible.
- Model provider outage: retry according to bounded policy, then save resumable workflow state and present a recoverable error.
- Context parse failure: retain previous valid snapshot and mark new snapshot partial; never silently replace a known-good graph with an incomplete one.
- Evaluator timeout/crash: candidate status becomes `inconclusive`, not passed.
- Stale candidate: invalidate or require reevaluation when relevant source files, rules, model settings, or evaluator versions changed.

## 8. Audit and privacy lifecycle

- Record who/what initiated each operation, the pinned snapshot, model/optimizer identifiers, data references sent externally, decisions, and outcomes.
- Redact before persistence and before model calls according to configured rules.
- Offer retention policies for raw traces, normalized traces, graph artifacts, and evaluation artifacts.
- Make deletion and export project-scoped and auditable.
