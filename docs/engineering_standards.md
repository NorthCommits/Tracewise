# Tracewise Engineering Standards

## Scope and hierarchy

These standards apply to all implementation work. Repository instructions and
the product, process, and technical specifications take precedence. When a
requirement conflicts with an implementation shortcut, preserve the safety and
privacy requirement and record the decision.

## Development strategy

Build one thin vertical slice at a time:

1. Define the observable behavior, acceptance criteria, data contract, and
   failure behavior.
2. Identify the smallest module boundary and deterministic core that can
   satisfy it.
3. Implement adapters last and keep their dependencies at the edge.
4. Add focused tests for requested verification, including meaningful failure
   paths.
5. Review the diff for privacy, provenance, idempotency, and approval-boundary
   regressions before expanding the slice.

Do not create speculative abstractions, generalized frameworks, or dependencies
before a concrete use case requires them. Prefer a small explicit interface
over inheritance trees or untyped callback dictionaries.

## Python and type design

- Target Python 3.12+ and manage dependencies with `uv` and the project lockfile.
- Type all public functions, protocol boundaries, persisted records, and
  workflow state. Avoid `Any`; narrow external/untrusted values at the boundary.
- Use Pydantic v2 models for external input, configuration, persistence, and
  provider contracts. Use `model_validate` for validation and `model_dump` or
  `model_dump_json` for serialization.
- Use `Protocol` for swappable ports such as providers, repositories,
  optimizers, checkpointers, and evaluators. Keep adapters in their own
  packages.
- Prefer immutable value objects where they communicate intent. Mutate only
  owned workflow/application state through clear transitions.
- Raise domain-specific exceptions with safe metadata. Never include a secret,
  raw trace payload, prompt body, or unredacted provider response in an error.

## Module and API design

- Each module has one responsibility and a small public surface.
- Commands parse input, call an application service, render output, and map
  expected failures to exit codes; they do not contain domain policy.
- Repository and provider APIs return typed domain results rather than SDK
  response objects.
- Separate parsing, normalization, detection, diagnosis, candidate generation,
  evaluation, and presentation. Do not let framework adapters leak into core
  schemas.
- Keep state machines explicit. Invalid transitions must fail deterministically
  and leave an audit record where applicable.
- Make imports, snapshot writes, migrations, sync, and retried workflow nodes
  idempotent with stable operation keys where relevant.

## LangGraph and workflow rules

- Use a typed `StateGraph` for the multi-step diagnosis, repair, and evaluation
  workflow; do not replace it with an unconstrained agent loop.
- Store references in workflow state, not raw source, full traces, or patches.
- Use a supported checkpointer and a stable thread/run identifier for durable
  state. Configure human review as a durable interrupt/resume boundary.
- Keep authorization, source pinning, policy, validation, and evidence checks
  deterministic and outside model prompts.
- Bound retries and model/optimizer budgets. Retries must not duplicate remote
  writes or candidate artifacts.

## Security and privacy

- Exclude `.env`, credentials, and configured sensitive paths from discovery by
  default. Honor `.gitignore`, `.tracewiseignore`, path boundaries, and
  retention policies.
- Redact before persistence, logging, analytics, model submission, or evaluator
  invocation. Log references and safe summaries instead of payloads.
- Keep source and raw traces local by default. Preview and minimize every
  outbound model request.
- Use only scoped client credentials in the CLI. Never distribute or embed a
  Supabase service-role key.
- Make Supabase schema changes only through versioned migrations and enable RLS
  for each customer-owned table before production data is inserted.
- Run evaluation commands only from an explicit allowlist with controlled
  working directory, filtered environment, timeouts, and output caps.

## Quality and verification

- Prefer deterministic tests for schemas, redaction, path filtering, snapshots,
  graph provenance, state transitions, and evaluation status classification.
- Treat external tests, providers, databases, and subprocesses as integration
  boundaries with explicit fakes or fixtures for unit tests.
- Test both expected behavior and security/failure behavior when verification is
  in scope: secret leakage, invalid input, path traversal, timeout, retry, RLS,
  and stale-candidate handling.
- A failed evaluator and an inconclusive evaluator are distinct results; never
  collapse a crash or timeout into a pass.
- Run the narrowest relevant checks requested for the change and report their
  exact outcomes.

## Dependencies and current APIs

- Before adding, upgrading, or writing against a library, query its current
  official documentation through Context7 and record any version-sensitive
  decision in the relevant change or architecture document.
- Pin dependencies through the `uv` lockfile. Add a dependency only when the
  standard library or an existing dependency cannot satisfy a concrete need.
- Do not copy outdated snippets or use deprecated compatibility APIs. For
  Pydantic, new code uses v2 model methods rather than v1 `parse_obj`, `dict`,
  or `json` methods.
- Keep LangGraph persistence and interrupt handling on documented, supported
  APIs for the pinned version; do not assume a Supabase-specific checkpointer
  exists without validating an adapter.

## Documentation, comments, and naming

- Name modules, types, functions, and variables for the domain action they
  perform. Prefer `snapshot_manifest` to generic names such as `data` or `item`.
- Write docstrings only for public contracts, non-obvious invariants, or behavior
  that cannot be made evident by types and names. Do not restate a signature.
- Write comments only to explain a non-obvious decision, external constraint,
  or safety invariant. Delete comments that merely narrate the code.
- Keep Markdown documentation aligned whenever an implementation changes a
  command, schema, privacy boundary, architecture, or approval flow.
- Treat documentation as part of every material decision. When a decision
  changes product scope, architecture, process, security/privacy behavior,
  interfaces, dependencies, or delivery policy, identify and update every
  affected PRD, design, technical, flow, architecture, and standards document
  in the same change. Record an explicit no-impact assessment when no document
  requires an update.
- Do not expose sensitive values in examples, fixtures, error messages, docs,
  or generated artifacts.

## Change checklist

Before handing off a change, confirm:

- The behavior has a clear owner and module boundary.
- Types and persisted schemas are explicit and version-safe.
- Provenance, snapshot pinning, and uncertainty are preserved where applicable.
- Logs and outputs are redacted and safe.
- No candidate can bypass evaluation and explicit approval.
- The relevant documentation and focused verification are complete when requested.
