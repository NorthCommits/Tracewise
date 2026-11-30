begin;

create schema if not exists private;

create table public.projects (
    id uuid primary key default gen_random_uuid(),
    owner_id uuid not null references auth.users (id) on delete restrict,
    slug text not null unique check (slug ~ '^[a-z0-9]+(?:-[a-z0-9]+)*$'),
    display_name text not null check (char_length(display_name) between 1 and 200),
    repository_identifier text,
    settings jsonb not null default '{}'::jsonb check (jsonb_typeof(settings) = 'object'),
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

create table public.project_members (
    project_id uuid not null references public.projects (id) on delete cascade,
    user_id uuid not null references auth.users (id) on delete cascade,
    role text not null check (role in ('owner', 'admin', 'editor', 'viewer')),
    created_at timestamptz not null default now(),
    primary key (project_id, user_id)
);

create index projects_owner_id_idx on public.projects (owner_id);
create index project_members_user_id_idx on public.project_members (user_id);

create function private.set_updated_at()
returns trigger
language plpgsql
security definer
set search_path = ''
as $$
begin
    new.updated_at = now();
    return new;
end;
$$;

create function private.has_project_role(
    target_project_id uuid,
    allowed_roles text[] default null
)
returns boolean
language sql
stable
security definer
set search_path = ''
as $$
    select exists (
        select 1
        from public.project_members as member
        where member.project_id = target_project_id
          and member.user_id = (select auth.uid())
          and (allowed_roles is null or member.role = any (allowed_roles))
    );
$$;

create function private.can_create_owner_membership(
    target_project_id uuid,
    target_user_id uuid,
    target_role text
)
returns boolean
language sql
stable
security definer
set search_path = ''
as $$
    select exists (
        select 1
        from public.projects as project
        where project.id = target_project_id
          and project.owner_id = (select auth.uid())
          and target_user_id = (select auth.uid())
          and target_role = 'owner'
          and not exists (
              select 1
              from public.project_members as member
              where member.project_id = target_project_id
          )
    );
$$;

revoke all on schema private from public;
grant usage on schema private to authenticated;
revoke all on function private.set_updated_at() from public;
revoke all on function private.has_project_role(uuid, text[]) from public;
revoke all on function private.can_create_owner_membership(uuid, uuid, text) from public;
grant execute on function private.has_project_role(uuid, text[]) to authenticated;
grant execute on function private.can_create_owner_membership(uuid, uuid, text) to authenticated;

alter table public.projects enable row level security;
alter table public.project_members enable row level security;

create trigger projects_set_updated_at
before update on public.projects
for each row
execute function private.set_updated_at();

revoke all on table public.projects from anon;
revoke all on table public.project_members from anon;
grant select, insert, update, delete on table public.projects to authenticated;
grant select, insert on table public.project_members to authenticated;

create policy projects_select_for_members
on public.projects
for select
to authenticated
using (
    owner_id = (select auth.uid())
    or (select private.has_project_role(id))
);

create policy projects_insert_by_owner
on public.projects
for insert
to authenticated
with check (owner_id = (select auth.uid()));

create policy projects_update_by_owner
on public.projects
for update
to authenticated
using (owner_id = (select auth.uid()))
with check (owner_id = (select auth.uid()));

create policy projects_delete_by_owner
on public.projects
for delete
to authenticated
using (owner_id = (select auth.uid()));

create policy project_members_select_for_members
on public.project_members
for select
to authenticated
using (
    user_id = (select auth.uid())
    or (select private.has_project_role(project_id))
);

create policy project_members_insert_by_owner_or_admin
on public.project_members
for insert
to authenticated
with check (
    (select private.can_create_owner_membership(project_id, user_id, role))
    or (
        (select private.has_project_role(project_id, array['owner']::text[]))
        or (
            (select private.has_project_role(project_id, array['owner', 'admin']::text[]))
            and role in ('admin', 'editor', 'viewer')
        )
    )
);

commit;
