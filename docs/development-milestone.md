# Development Milestones

## Purpose

This document defines how Tracewise major milestones are planned, implemented,
verified, documented, and delivered. A major milestone is complete only when
its intended behavior is implemented, the agreed verification has passed, the
relevant documentation is accurate, and the verified work is committed and
pushed to `main`.

## Branch and delivery policy

- All Tracewise development happens directly on the `main` branch.
- Do not create, switch to, or push feature, release, fix, or agent branches.
- Do not open a pull request as a substitute for milestone delivery.
- Implement internal slices with focused tests, but keep them uncommitted until
  their enclosing major milestone is complete.
- Commit only coherent, reviewable work that belongs to the completed major
  milestone. Do not bundle unrelated workspace changes.
- After the major milestone's required checks pass, commit the work on `main` and
  push it to the remote `main` branch.
- If verification fails or is inconclusive, do not push the milestone. Fix the
  issue or record the blocked state before continuing.
- Remote pushes remain an explicit, externally visible action. Confirm the
  target remote and `main` branch before performing one and report the pushed
  commit after it succeeds.

## Major milestone lifecycle

```text
Define scope
  → Record acceptance criteria and affected contracts
  → Implement the smallest complete vertical slice on main
  → Review safety, privacy, provenance, and approval boundaries
  → Run milestone-appropriate verification
  → Update all affected documentation
  → Review the final diff and repository status
  → Commit on main
  → Push main
  → Record delivery outcome
```

## Required milestone inputs

Before implementation, define:

- The user-visible outcome and non-goals.
- Acceptance criteria, including expected failures and safety behavior.
- Affected commands, schemas, workflow states, local artifacts, and external
  integrations.
- Required verification: focused unit tests, integration tests, migration/RLS
  checks, manual smoke checks, or a documented reason a check does not apply.
- Documentation expected to change.

## Implementation rules

- Work in thin, independently useful vertical slices. Do not begin the next
  milestone before the current one has a known delivery state.
- Preserve the local-first boundary: source and raw traces stay local unless a
  configured, redacted operation explicitly permits disclosure.
- Maintain typed interfaces, explicit error outcomes, immutable snapshot
  references, and idempotent retried operations.
- Keep model, optimizer, database, filesystem, and subprocess calls behind
  narrow adapters.
- A passing evaluation makes a candidate reviewable; it does not authorize
  applying or deploying a customer change.

## Verification gate

Run the narrowest checks that demonstrate the milestone’s acceptance criteria,
plus any required security or integration checks for its boundary. At minimum,
verify new or changed behavior and a relevant failure path.

| Milestone area | Required verification examples |
| --- | --- |
| Configuration or CLI | Schema validation, safe error output, command smoke test. |
| Context graph | Ignore/path policy, provenance, snapshot stability, incremental refresh. |
| Trace ingestion | Input validation, redaction, deduplication, unresolved snapshot association. |
| Workflow | State transition, checkpoint/resume, retry idempotency, human interrupt. |
| Supabase | Migration application, RLS access behavior, no secret exposure. |
| Evaluation | Command allowlist, timeout/crash becomes `inconclusive`, regression comparison. |
| Provider or optimizer adapter | Contract tests, bounded retry/budget, redacted request construction. |

Record the exact commands or checks, their outcome, and any intentionally
deferred verification in the milestone handoff. Never describe an unrun check
as passing.

## Documentation gate

When an implementation decision changes a documented contract or operating
assumption, update every affected document in the same milestone. At minimum,
review the documents below before committing:

| Decision or change | Documentation to review and update |
| --- | --- |
| Component boundary, data ownership, persistence, or dependency direction | `docs/architecture.md` and technical specification. |
| Command behavior, lifecycle state, approval, error recovery, or operator flow | `docs/flow.md` and process design document. |
| Coding policy, dependency choice, testing, privacy, or delivery practice | `docs/engineering_standards.md`. |
| Product capability, user workflow, scope, or non-goal | PRD. |
| Milestone scope, acceptance criteria, or delivery evidence | This document and the milestone handoff. |

If a decision has no documentation impact, state that assessment in the change
handoff. Do not leave docs stale because the implementation is small.

## Completion checklist

- Acceptance criteria are met or an explicit exception is approved.
- The relevant verification has passed; failures and inconclusive results are
  resolved or recorded.
- Relevant documentation has been reviewed and updated.
- The diff contains only milestone-scoped changes and has no sensitive data.
- The work is committed on `main` with a concise, descriptive message.
- The verified commit is pushed to the remote `main` branch.
- The handoff records commit ID, verification outcomes, documentation updates,
  known limitations, and the next milestone.
