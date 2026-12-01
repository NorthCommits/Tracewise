# Tracewise Operational Flow

## Primary flow

```text
Initialize project
  → Build or refresh context snapshot
  → Import and normalize traces
  → Detect and triage failure evidence
  → Diagnose against the pinned snapshot
  → Human diagnosis review
  → Generate a bounded candidate
  → Evaluate trigger and regression cases
  → Human candidate review
  → Approve or reject
  → Explicitly apply/export approved artifact
  → Refresh context after the accepted change
```

Every arrow represents a recorded operation with an actor, timestamps, input
references, result, and applicable redaction policy.

## Initialization and context refresh

```text
tracewise init
  → discover Git root and configuration
  → validate non-secret settings
  → create safe .tracewise/ layout
  → optionally verify configured remote services

tracewise context build|refresh
  → enumerate policy-eligible files
  → parse deterministic entities and relationships
  → resolve stable identities and source provenance
  → validate coverage, parse failures, and confidence
  → create immutable snapshot manifest and graph artifact
  → point current.json at the valid snapshot
```

An incomplete refresh remains explicitly partial. It never replaces a known
good current snapshot without an explicit, validated decision.

## Trace ingestion and finding triage

```text
JSONL or framework adapter
  → validate input and deduplicate source/run IDs
  → apply redaction before local retention, persistence, or model use
  → normalize Run, Span, ModelCall, ToolEvent, Feedback, and Outcome
  → pin each imported record to the current context snapshot or stop safely
  → write a redacted local ingestion report with invalid and duplicate counts
  → run deterministic detectors
  → attach feedback and optional evaluator evidence
  → group similar examples and create/update a FailureCase
```

Deterministic evidence can confirm a failure under configured policy. A
model-based evaluator provides evidence with an authority and confidence; it is
not ground truth by default.

## Diagnosis and repair workflow

```text
FailureCase + pinned Snapshot
  → load case and authorization context
  → reconstruct event order and causal candidates
  → retrieve graph neighborhood and source provenance
  → generate competing hypotheses
  → verify hypotheses with deterministic checks and targeted evidence
  → identify earliest plausible cause and downstream symptoms
  → classify repair surface and validation plan
  → interrupt for human diagnosis review
  → produce candidate in the declared mutation scope
```

The workflow preserves competing hypotheses and unresolved uncertainty rather
than converting absence of evidence into certainty.

## Candidate and evaluation flow

```text
Candidate draft
  → pin baseline, candidate, datasets, snapshot, and evaluator versions
  → execute triggering example(s)
  → execute regression and configured property checks
  → run allowed project checks in isolation
  → compare metrics and required acceptance thresholds
  → passed | failed | inconclusive
  → human approves | rejects | requests revision
  → explicit apply/export only after approval
```

GEPA and DSPy operate only within their declared optimizer contracts. Their
output enters this same independent evaluation and approval flow.

## State transitions

```text
Failure case
  observed → suspected → confirmed → diagnosed → closed
                 └────→ dismissed
                             diagnosed → needs_more_evidence
                             closed → reopened

Candidate
  draft → evaluating → passed | failed | inconclusive
                          passed → approved | rejected
                          approved → applied → superseded | rolled_back
```

Only a human or explicitly configured approval policy can produce `approved`.
No state transition deploys a change.

## Failure and recovery rules

| Condition | Required result |
| --- | --- |
| Invalid trace record | Quarantine it with validation detail; continue valid records. |
| Model provider outage | Bounded retry, durable workflow state, recoverable error. |
| Supabase outage | Retain local artifacts or queue sync; make sync status visible. |
| Context parse failure | Preserve the last valid snapshot and expose partial coverage. |
| Evaluator crash or timeout | Mark the candidate `inconclusive`. |
| Relevant context or evaluator version changes | Mark the candidate stale and require reevaluation. |

## Approval boundary

Before application, the review surface must show the source snapshot, evidence,
affected files or configuration, complete diff, baseline comparison, evaluator
results, costs where available, and known limitations. A user may export a
patch or explicitly apply an approved local artifact. Their existing Git and CI
workflow owns merge, rollback of source code, and deployment.
