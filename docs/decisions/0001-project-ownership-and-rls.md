# ADR-0001: Project Ownership and Row-Level Security Baseline

## Status

Accepted

## Date

2026-11-30

## Context

Tracewise persists customer-owned project metadata and will later add traces,
diagnoses, candidates, evaluations, and audit records. Those records must be
isolated by project before the first customer data is stored. Application-side
filtering alone is insufficient because CLI and future shared-review clients
can query Supabase directly with scoped user credentials.

## Decision

The initial Supabase migration creates `projects` and `project_members`. Each
project has an `owner_id` that references `auth.users`; memberships use the
roles `owner`, `admin`, `editor`, and `viewer`.

Both tables enable RLS. Policies apply only to `authenticated` users. Private,
security-definer functions evaluate membership outside the protected table's
own RLS policy, preventing policy recursion. The project owner may create the
first `owner` membership, then owners and admins can add permitted members.

This baseline does not permit direct client-side membership updates or
deletion. Future role-management and removal workflows must include their
state transitions, audit events, and safeguards against removing the final
owner.

## Alternatives considered

### Application-side authorization only

Rejected because a missed application filter can expose cross-project data and
does not secure direct Supabase access.

### JWT role claims without a membership table

Rejected because project memberships change independently of token issuance and
would make project-scoped authorization and auditing less direct.

### Recursive membership subqueries in policies

Rejected because querying `project_members` from its own RLS policy risks
recursive evaluation. A tightly scoped private helper avoids that failure mode.

## Consequences

- All later customer-owned tables will carry a project reference and use the
  same membership authorization foundation.
- The CLI uses scoped user credentials for normal operations; service-role
  credentials remain prohibited from distribution.
- Membership lifecycle features require a dedicated follow-up migration and
  tests rather than weakening this baseline.
