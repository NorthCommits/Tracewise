begin;

create table public.context_snapshots (
    id uuid primary key default gen_random_uuid(),
    project_id uuid not null references public.projects (id) on delete cascade,
    local_snapshot_id uuid not null,
    git_commit text,
    manifest_checksum text not null,
    extraction_status text not null check (extraction_status in ('complete', 'partial')),
    metadata jsonb not null default '{}'::jsonb check (jsonb_typeof(metadata) = 'object'),
    created_at timestamptz not null default now(),
    unique (id, project_id),
    unique (project_id, local_snapshot_id)
);

create table public.trace_runs (
    id uuid primary key default gen_random_uuid(),
    project_id uuid not null references public.projects (id) on delete cascade,
    context_snapshot_id uuid,
    source text not null check (char_length(source) between 1 and 200),
    external_run_id text not null check (char_length(external_run_id) between 1 and 500),
    status text not null default 'imported' check (status in ('imported', 'complete', 'partial', 'failed')),
    started_at timestamptz,
    ended_at timestamptz,
    redacted_summary jsonb not null default '{}'::jsonb check (jsonb_typeof(redacted_summary) = 'object'),
    retention_state text not null default 'local_only' check (retention_state in ('local_only', 'synced', 'expired')),
    created_at timestamptz not null default now(),
    foreign key (context_snapshot_id, project_id)
        references public.context_snapshots (id, project_id) on delete restrict,
    unique (id, project_id),
    unique (project_id, source, external_run_id)
);

create table public.trace_spans (
    id uuid primary key default gen_random_uuid(),
    project_id uuid not null references public.projects (id) on delete cascade,
    run_id uuid not null,
    external_span_id text,
    parent_external_span_id text,
    event_type text not null check (char_length(event_type) between 1 and 200),
    source_line integer check (source_line > 0),
    occurred_at timestamptz,
    redacted_payload jsonb not null default '{}'::jsonb check (jsonb_typeof(redacted_payload) = 'object'),
    metadata jsonb not null default '{}'::jsonb check (jsonb_typeof(metadata) = 'object'),
    created_at timestamptz not null default now(),
    foreign key (run_id, project_id)
        references public.trace_runs (id, project_id) on delete cascade,
    unique (id, project_id),
    unique nulls not distinct (run_id, external_span_id)
);

create table public.feedback_events (
    id uuid primary key default gen_random_uuid(),
    project_id uuid not null references public.projects (id) on delete cascade,
    run_id uuid,
    span_id uuid,
    source text not null check (char_length(source) between 1 and 200),
    label text,
    outcome text,
    evidence jsonb not null default '{}'::jsonb check (jsonb_typeof(evidence) = 'object'),
    occurred_at timestamptz not null default now(),
    created_at timestamptz not null default now(),
    check (span_id is null or run_id is not null),
    foreign key (run_id, project_id)
        references public.trace_runs (id, project_id) on delete cascade,
    foreign key (span_id, project_id)
        references public.trace_spans (id, project_id) on delete cascade
);

create index context_snapshots_project_created_at_idx
    on public.context_snapshots (project_id, created_at desc);
create index trace_runs_project_created_at_idx
    on public.trace_runs (project_id, created_at desc);
create index trace_spans_run_created_at_idx
    on public.trace_spans (run_id, created_at);
create index feedback_events_project_occurred_at_idx
    on public.feedback_events (project_id, occurred_at desc);

alter table public.context_snapshots enable row level security;
alter table public.trace_runs enable row level security;
alter table public.trace_spans enable row level security;
alter table public.feedback_events enable row level security;

revoke all on table public.context_snapshots from anon;
revoke all on table public.trace_runs from anon;
revoke all on table public.trace_spans from anon;
revoke all on table public.feedback_events from anon;

grant select, insert, update on table public.context_snapshots to authenticated;
grant select, insert, update on table public.trace_runs to authenticated;
grant select, insert, update on table public.trace_spans to authenticated;
grant select, insert, update on table public.feedback_events to authenticated;

create policy context_snapshots_select_for_members
on public.context_snapshots
for select
to authenticated
using ((select private.has_project_role(project_id)));

create policy context_snapshots_write_for_editors
on public.context_snapshots
for all
to authenticated
using ((select private.has_project_role(project_id, array['owner', 'admin', 'editor']::text[])))
with check ((select private.has_project_role(project_id, array['owner', 'admin', 'editor']::text[])));

create policy trace_runs_select_for_members
on public.trace_runs
for select
to authenticated
using ((select private.has_project_role(project_id)));

create policy trace_runs_write_for_editors
on public.trace_runs
for all
to authenticated
using ((select private.has_project_role(project_id, array['owner', 'admin', 'editor']::text[])))
with check ((select private.has_project_role(project_id, array['owner', 'admin', 'editor']::text[])));

create policy trace_spans_select_for_members
on public.trace_spans
for select
to authenticated
using ((select private.has_project_role(project_id)));

create policy trace_spans_write_for_editors
on public.trace_spans
for all
to authenticated
using ((select private.has_project_role(project_id, array['owner', 'admin', 'editor']::text[])))
with check ((select private.has_project_role(project_id, array['owner', 'admin', 'editor']::text[])));

create policy feedback_events_select_for_members
on public.feedback_events
for select
to authenticated
using ((select private.has_project_role(project_id)));

create policy feedback_events_write_for_editors
on public.feedback_events
for all
to authenticated
using ((select private.has_project_role(project_id, array['owner', 'admin', 'editor']::text[])))
with check ((select private.has_project_role(project_id, array['owner', 'admin', 'editor']::text[])));

commit;
