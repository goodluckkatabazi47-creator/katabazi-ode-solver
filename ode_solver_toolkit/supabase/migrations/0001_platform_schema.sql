create extension if not exists pgcrypto;

create table if not exists public.users (
    id uuid primary key default gen_random_uuid(),
    google_subject text unique,
    email text not null unique,
    display_name text not null default '',
    status text not null default 'pending'
        check (status in ('pending', 'approved', 'rejected', 'suspended', 'blocked')),
    expires_at timestamptz,
    created_at timestamptz not null default now(),
    last_login_at timestamptz,
    last_seen_at timestamptz
);

create table if not exists public.user_roles (
    user_id uuid primary key references public.users(id) on delete cascade,
    role text not null check (role in ('super_admin', 'approved_user')),
    assigned_at timestamptz not null default now()
);

create table if not exists public.access_requests (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null unique references public.users(id) on delete cascade,
    status text not null default 'pending'
        check (status in ('pending', 'approved', 'rejected', 'suspended', 'blocked')),
    requested_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

create table if not exists public.user_sessions (
    session_id uuid primary key,
    user_id uuid not null references public.users(id) on delete cascade,
    started_at timestamptz not null default now(),
    last_seen_at timestamptz not null default now(),
    ended_at timestamptz
);

create table if not exists public.login_activity (
    id uuid primary key default gen_random_uuid(),
    session_id uuid not null references public.user_sessions(session_id) on delete cascade,
    user_id uuid references public.users(id) on delete set null,
    event_type text not null check (event_type in ('login', 'logout')),
    created_at timestamptz not null default now(),
    unique (session_id, event_type)
);

create table if not exists public.usage_events (
    id uuid primary key default gen_random_uuid(),
    user_id uuid references public.users(id) on delete set null,
    session_id uuid,
    event_type text not null
        check (event_type in ('visit', 'solver_access', 'solve_success', 'graph_generated')),
    page text,
    created_at timestamptz not null default now()
);

create table if not exists public.audit_logs (
    id uuid primary key default gen_random_uuid(),
    actor_user_id uuid references public.users(id) on delete set null,
    target_user_id uuid references public.users(id) on delete set null,
    action text not null,
    details jsonb not null default '{}'::jsonb,
    created_at timestamptz not null default now()
);

create table if not exists public.system_settings (
    setting_key text primary key,
    setting_value jsonb not null default '{}'::jsonb,
    updated_at timestamptz not null default now(),
    updated_by uuid references public.users(id) on delete set null
);

create table if not exists public.rate_limit_buckets (
    user_id uuid not null references public.users(id) on delete cascade,
    action text not null,
    window_start timestamptz not null,
    hits integer not null default 0,
    primary key (user_id, action, window_start)
);

create index if not exists users_status_created_idx
    on public.users(status, created_at desc);
create unique index if not exists user_roles_single_super_admin_idx
    on public.user_roles(role) where role = 'super_admin';
create index if not exists user_sessions_seen_idx
    on public.user_sessions(last_seen_at desc) where ended_at is null;
create index if not exists login_activity_user_time_idx
    on public.login_activity(user_id, created_at desc);
create index if not exists usage_events_type_time_idx
    on public.usage_events(event_type, created_at desc);
create index if not exists usage_events_user_time_idx
    on public.usage_events(user_id, created_at desc);
create index if not exists audit_logs_target_time_idx
    on public.audit_logs(target_user_id, created_at desc);
create index if not exists rate_limit_window_idx
    on public.rate_limit_buckets(window_start);

-- No client policies are intentional; application access is mediated by server RPCs.
alter table public.users enable row level security;
alter table public.user_roles enable row level security;
alter table public.access_requests enable row level security;
alter table public.user_sessions enable row level security;
alter table public.login_activity enable row level security;
alter table public.usage_events enable row level security;
alter table public.audit_logs enable row level security;
alter table public.system_settings enable row level security;
alter table public.rate_limit_buckets enable row level security;

revoke all on public.users, public.user_roles, public.access_requests,
    public.user_sessions, public.login_activity, public.usage_events,
    public.audit_logs, public.system_settings, public.rate_limit_buckets
    from public, anon, authenticated;
grant all on public.users, public.user_roles, public.access_requests,
    public.user_sessions, public.login_activity, public.usage_events,
    public.audit_logs, public.system_settings, public.rate_limit_buckets to service_role;

create or replace function public.assert_active_user(p_user_id uuid)
returns void
language plpgsql
security definer
set search_path = pg_catalog, public, pg_temp
as $$
begin
    if not exists (
        select 1
        from public.users u
        join public.user_roles r on r.user_id = u.id
        where u.id = p_user_id
          and u.status = 'approved'
          and (u.expires_at is null or u.expires_at > now())
          and r.role in ('super_admin', 'approved_user')
    ) then
        raise exception 'Active approved account required' using errcode = '42501';
    end if;
end;
$$;

create or replace function public.assert_super_admin(p_user_id uuid)
returns void
language plpgsql
security definer
set search_path = pg_catalog, public, pg_temp
as $$
begin
    if not exists (
        select 1
        from public.users u
        join public.user_roles r on r.user_id = u.id
        where u.id = p_user_id
          and u.status = 'approved'
          and (u.expires_at is null or u.expires_at > now())
          and r.role = 'super_admin'
    ) then
        raise exception 'Active super-admin account required' using errcode = '42501';
    end if;
end;
$$;

create or replace function public.register_oidc_identity(
    p_google_subject text,
    p_email text,
    p_display_name text,
    p_super_admin_email text
)
returns jsonb
language plpgsql
security definer
set search_path = pg_catalog, public, pg_temp
as $$
declare
    v_user public.users%rowtype;
    v_email text := lower(trim(p_email));
    v_admin_email text := lower(trim(coalesce(p_super_admin_email, '')));
    v_role text;
begin
    if coalesce(trim(p_google_subject), '') = ''
       or v_email is null
       or position('@' in v_email) < 2 then
        raise exception 'A valid verified Google identity is required' using errcode = '22023';
    end if;

    select * into v_user
      from public.users
     where google_subject = trim(p_google_subject)
     for update;

    if not found then
        select * into v_user
          from public.users
         where email = v_email
         for update;

        if found then
            if v_user.google_subject is not null
               and v_user.google_subject <> trim(p_google_subject) then
                raise exception 'Email is already linked to another Google account'
                    using errcode = '23505';
            end if;
            update public.users
               set google_subject = trim(p_google_subject),
                   display_name = coalesce(p_display_name, ''),
                   last_seen_at = now()
             where id = v_user.id
             returning * into v_user;
        else
            insert into public.users (
                google_subject, email, display_name, status, last_login_at, last_seen_at
            )
            values (
                trim(p_google_subject),
                v_email,
                coalesce(p_display_name, ''),
                case when v_email = v_admin_email then 'approved' else 'pending' end,
                now(),
                now()
            )
            returning * into v_user;
        end if;
    else
        update public.users
           set email = v_email,
               display_name = coalesce(p_display_name, ''),
               last_seen_at = now()
         where id = v_user.id
         returning * into v_user;
    end if;

    if v_email = v_admin_email
       and not exists (select 1 from public.user_roles where role = 'super_admin') then
        update public.users set status = 'approved' where id = v_user.id returning * into v_user;
        insert into public.user_roles(user_id, role)
        values (v_user.id, 'super_admin')
        on conflict (user_id) do update set role = excluded.role, assigned_at = now();
    else
        insert into public.user_roles(user_id, role)
        values (v_user.id, 'approved_user')
        on conflict (user_id) do nothing;
    end if;

    if v_user.status = 'pending' then
        insert into public.access_requests(user_id, status)
        values (v_user.id, 'pending')
        on conflict (user_id) do nothing;
    end if;

    select role into v_role from public.user_roles where user_id = v_user.id;
    return jsonb_build_object(
        'id', v_user.id,
        'google_subject', v_user.google_subject,
        'email', v_user.email,
        'display_name', v_user.display_name,
        'status', v_user.status,
        'expires_at', v_user.expires_at,
        'created_at', v_user.created_at,
        'role', v_role
    );
end;
$$;

create or replace function public.start_user_session(p_user_id uuid, p_session_id uuid)
returns void
language plpgsql
security definer
set search_path = pg_catalog, public, pg_temp
as $$
declare
    v_inserted integer;
begin
    if not exists (select 1 from public.users where id = p_user_id) then
        raise exception 'Authenticated account is not registered' using errcode = '42501';
    end if;
    insert into public.user_sessions(session_id, user_id)
    values (p_session_id, p_user_id)
    on conflict (session_id) do nothing;
    get diagnostics v_inserted = row_count;

    if v_inserted = 0 and not exists (
        select 1 from public.user_sessions
         where session_id = p_session_id and user_id = p_user_id
    ) then
        raise exception 'Session does not belong to this account' using errcode = '42501';
    end if;

    update public.user_sessions
       set last_seen_at = now(), ended_at = null
     where session_id = p_session_id and user_id = p_user_id;
    update public.users set last_seen_at = now() where id = p_user_id;

    if v_inserted = 1 then
        update public.users set last_login_at = now() where id = p_user_id;
        insert into public.login_activity(session_id, user_id, event_type)
        values (p_session_id, p_user_id, 'login')
        on conflict (session_id, event_type) do nothing;
    end if;
end;
$$;

create or replace function public.end_user_session(p_user_id uuid, p_session_id uuid)
returns void
language plpgsql
security definer
set search_path = pg_catalog, public, pg_temp
as $$
begin
    update public.user_sessions
       set ended_at = coalesce(ended_at, now()), last_seen_at = now()
     where session_id = p_session_id and user_id = p_user_id;
    insert into public.login_activity(session_id, user_id, event_type)
    select p_session_id, p_user_id, 'logout'
     where exists (
         select 1 from public.user_sessions
          where session_id = p_session_id and user_id = p_user_id
     )
    on conflict (session_id, event_type) do nothing;
end;
$$;

create or replace function public.record_app_event(
    p_user_id uuid,
    p_session_id uuid,
    p_event_type text,
    p_page text default null
)
returns void
language plpgsql
security definer
set search_path = pg_catalog, public, pg_temp
as $$
begin
    perform public.assert_active_user(p_user_id);
    if p_event_type not in ('visit', 'solver_access', 'solve_success', 'graph_generated') then
        raise exception 'Unsupported activity event' using errcode = '22023';
    end if;
    if p_page is not null and length(p_page) > 100 then
        raise exception 'Page label is too long' using errcode = '22023';
    end if;
    insert into public.usage_events(user_id, session_id, event_type, page)
    values (p_user_id, p_session_id, p_event_type, p_page);
end;
$$;

create or replace function public.consume_solver_quota(p_user_id uuid, p_action text)
returns boolean
language plpgsql
security definer
set search_path = pg_catalog, public, pg_temp
as $$
declare
    v_limit integer;
    v_window_seconds constant integer := 60;
    v_window_start timestamptz;
    v_hits integer;
begin
    perform public.assert_active_user(p_user_id);
    v_limit := case p_action
        when 'solve' then 12
        when 'graph' then 20
        when 'verify' then 20
        when 'test_cases' then 3
        else null
    end;
    if v_limit is null then
        raise exception 'Unsupported operation quota' using errcode = '22023';
    end if;
    v_window_start := to_timestamp(
        floor(extract(epoch from now()) / v_window_seconds) * v_window_seconds
    );
    insert into public.rate_limit_buckets(user_id, action, window_start, hits)
    values (p_user_id, p_action, v_window_start, 1)
    on conflict (user_id, action, window_start)
    do update set hits = public.rate_limit_buckets.hits + 1
    returning hits into v_hits;
    delete from public.rate_limit_buckets
     where window_start < now() - interval '2 days';
    return v_hits <= v_limit;
end;
$$;

create or replace function public.admin_dashboard(p_actor_id uuid)
returns jsonb
language plpgsql
security definer
set search_path = pg_catalog, public, pg_temp
as $$
declare
    v_result jsonb;
begin
    perform public.assert_super_admin(p_actor_id);
    select jsonb_build_object(
        'total_registered_users',
            (select count(*) from public.users),
        'active_users',
            (select count(*) from public.users
              where status = 'approved' and (expires_at is null or expires_at > now())),
        'pending_users',
            (select count(*) from public.users where status = 'pending'),
        'suspended_users',
            (select count(*) from public.users where status = 'suspended'),
        'blocked_users',
            (select count(*) from public.users where status = 'blocked'),
        'unique_visitors',
            (select count(distinct user_id) from public.usage_events
              where event_type = 'visit' and user_id is not null),
        'visits_today',
            (select count(*) from public.usage_events
              where event_type = 'visit' and created_at >= date_trunc('day', now())),
        'visits_this_week',
            (select count(*) from public.usage_events
              where event_type = 'visit' and created_at >= date_trunc('week', now())),
        'visits_this_month',
            (select count(*) from public.usage_events
              where event_type = 'visit' and created_at >= date_trunc('month', now())),
        'solver_operations',
            (select count(*) from public.usage_events where event_type = 'solve_success'),
        'online_users',
            (select count(distinct user_id) from public.user_sessions
              where ended_at is null and last_seen_at >= now() - interval '5 minutes'
                and user_id in (select id from public.users
                                 where status = 'approved'
                                   and (expires_at is null or expires_at > now()))),
        'average_session_minutes',
            (select coalesce(round(avg(extract(epoch from
                (coalesce(ended_at, last_seen_at) - started_at)) / 60)::numeric, 1), 0)
               from public.user_sessions),
        'popular_module',
            (select page from public.usage_events
              where event_type = 'solver_access' and page is not null
              group by page order by count(*) desc, page limit 1),
        'recent_logins',
            coalesce((
                select jsonb_agg(
                    jsonb_build_object(
                        'email', recent.email,
                        'display_name', recent.display_name,
                        'event_type', recent.event_type,
                        'created_at', recent.created_at
                    ) order by recent.created_at desc
                )
                  from (
                    select u.email, u.display_name, l.event_type, l.created_at
                      from public.login_activity l
                      join public.users u on u.id = l.user_id
                     order by l.created_at desc limit 20
                  ) recent
            ), '[]'::jsonb)
    ) into v_result;
    return v_result;
end;
$$;

create or replace function public.admin_usage_series(p_actor_id uuid, p_days integer default 30)
returns table(
    day date, visits bigint, unique_visitors bigint,
    solver_operations bigint, new_users bigint
)
language plpgsql
security definer
set search_path = pg_catalog, public, pg_temp
as $$
begin
    perform public.assert_super_admin(p_actor_id);
    if p_days is not null and p_days not in (1, 7, 30, 90) then
        raise exception 'Unsupported analytics range' using errcode = '22023';
    end if;
    return query
    with bounds as (
        select case when p_days is null
                    then coalesce((
                        select min(activity_date)
                          from (
                            select created_at::date as activity_date
                              from public.usage_events
                            union all
                            select created_at::date as activity_date
                              from public.users
                          ) all_activity
                    ), current_date)
                    else current_date - (p_days - 1)
               end as first_day
    ), days as (
        select generate_series((select first_day from bounds), current_date, interval '1 day')::date as date_value
    )
    select d.date_value,
           count(e.id) filter (where e.event_type = 'visit'),
           count(distinct e.user_id) filter (where e.event_type = 'visit'),
           count(e.id) filter (where e.event_type = 'solve_success'),
           (select count(*) from public.users u
             where u.created_at::date = d.date_value)
      from days d
      left join public.usage_events e on e.created_at::date = d.date_value
     group by d.date_value
     order by d.date_value;
end;
$$;

create or replace function public.admin_module_usage(p_actor_id uuid, p_days integer default 30)
returns table(page text, operations bigint)
language plpgsql
security definer
set search_path = pg_catalog, public, pg_temp
as $$
begin
    perform public.assert_super_admin(p_actor_id);
    if p_days is not null and p_days not in (1, 7, 30, 90) then
        raise exception 'Unsupported analytics range' using errcode = '22023';
    end if;
    return query
    select e.page, count(*)
      from public.usage_events e
     where e.event_type in ('solver_access', 'solve_success', 'graph_generated')
       and e.page is not null
       and (p_days is null or e.created_at >= now() - make_interval(days => p_days))
     group by e.page
     order by count(*) desc, e.page;
end;
$$;

create or replace function public.admin_list_users(
    p_actor_id uuid,
    p_query text default '',
    p_limit integer default 100,
    p_offset integer default 0
)
returns table(
    user_id uuid, email text, display_name text, role text, status text,
    created_at timestamptz, last_login_at timestamptz, expires_at timestamptz,
    solver_operations bigint, most_used_module text
)
language plpgsql
security definer
set search_path = pg_catalog, public, pg_temp
as $$
begin
    perform public.assert_super_admin(p_actor_id);
    if p_limit < 1 or p_limit > 200 or p_offset < 0 then
        raise exception 'Invalid user-list pagination' using errcode = '22023';
    end if;
    if length(coalesce(p_query, '')) > 200 then
        raise exception 'Search text is too long' using errcode = '22023';
    end if;
    return query
    select u.id, u.email, u.display_name, r.role, u.status, u.created_at,
           u.last_login_at, u.expires_at,
           count(e.id) filter (where e.event_type = 'solve_success'),
           (select e2.page from public.usage_events e2
             where e2.user_id = u.id and e2.event_type = 'solver_access'
               and e2.page is not null
             group by e2.page order by count(*) desc, e2.page limit 1)
      from public.users u
      left join public.user_roles r on r.user_id = u.id
      left join public.usage_events e on e.user_id = u.id
     where coalesce(p_query, '') = ''
        or u.email ilike '%' || p_query || '%'
        or u.display_name ilike '%' || p_query || '%'
        or u.id::text ilike '%' || p_query || '%'
     group by u.id, u.email, u.display_name, r.role, u.status, u.created_at,
              u.last_login_at, u.expires_at
     order by u.created_at desc
     limit p_limit offset p_offset;
end;
$$;

create or replace function public.admin_user_activity(p_actor_id uuid, p_target_id uuid)
returns jsonb
language plpgsql
security definer
set search_path = pg_catalog, public, pg_temp
as $$
declare
    v_result jsonb;
begin
    perform public.assert_super_admin(p_actor_id);
    if not exists (select 1 from public.users where id = p_target_id) then
        raise exception 'User does not exist' using errcode = 'P0002';
    end if;
    select jsonb_build_object(
        'login_count',
            (select count(*) from public.login_activity
              where user_id = p_target_id and event_type = 'login'),
        'last_login_at',
            (select max(created_at) from public.login_activity
              where user_id = p_target_id and event_type = 'login'),
        'solver_operations',
            (select count(*) from public.usage_events
              where user_id = p_target_id and event_type = 'solve_success'),
        'graphs_generated',
            (select count(*) from public.usage_events
              where user_id = p_target_id and event_type = 'graph_generated'),
        'session_minutes',
            (select coalesce(round(sum(extract(epoch from
                (coalesce(ended_at, last_seen_at) - started_at)) / 60)::numeric, 1), 0)
               from public.user_sessions where user_id = p_target_id),
        'module_usage',
            coalesce((
                select jsonb_agg(jsonb_build_object('page', module_page, 'count', module_count))
                  from (
                    select page as module_page, count(*) as module_count
                      from public.usage_events
                     where user_id = p_target_id and event_type = 'solver_access'
                     group by page order by count(*) desc, page
                  ) module_rows
            ), '[]'::jsonb),
        'recent_logins',
            coalesce((
                select jsonb_agg(jsonb_build_object('event_type', event_type, 'created_at', created_at)
                                 order by created_at desc)
                  from (
                    select event_type, created_at from public.login_activity
                     where user_id = p_target_id order by created_at desc limit 20
                  ) recent
            ), '[]'::jsonb)
    ) into v_result;
    return v_result;
end;
$$;

create or replace function public.admin_invite_user(
    p_actor_id uuid, p_email text, p_display_name text default ''
)
returns uuid
language plpgsql
security definer
set search_path = pg_catalog, public, pg_temp
as $$
declare
    v_user_id uuid;
    v_email text := lower(trim(p_email));
begin
    perform public.assert_super_admin(p_actor_id);
    if v_email is null
       or v_email !~ '^[^[:space:]@]+@[^[:space:]@]+\.[^[:space:]@]+$' then
        raise exception 'A valid email address is required' using errcode = '22023';
    end if;
    insert into public.users(email, display_name, status)
    values (v_email, coalesce(p_display_name, ''), 'approved')
    returning id into v_user_id;
    insert into public.user_roles(user_id, role) values (v_user_id, 'approved_user');
    insert into public.audit_logs(actor_user_id, target_user_id, action, details)
    values (p_actor_id, v_user_id, 'preapprove_email',
            jsonb_build_object('email', v_email));
    return v_user_id;
end;
$$;

create or replace function public.admin_set_user_state(
    p_actor_id uuid, p_target_id uuid, p_status text, p_expires_at timestamptz default null
)
returns void
language plpgsql
security definer
set search_path = pg_catalog, public, pg_temp
as $$
declare
    v_old_status text;
    v_email text;
begin
    perform public.assert_super_admin(p_actor_id);
    if p_status is null
       or p_status not in ('pending', 'approved', 'rejected', 'suspended', 'blocked') then
        raise exception 'Unsupported account status' using errcode = '22023';
    end if;
    if not exists (
        select 1 from public.users u
        left join public.user_roles r on r.user_id = u.id
        where u.id = p_target_id and coalesce(r.role, '') <> 'super_admin'
    ) then
        raise exception 'Cannot change the super-admin account or unknown user'
            using errcode = '42501';
    end if;
    select status, email into v_old_status, v_email
      from public.users where id = p_target_id for update;
    update public.users
       set status = p_status, expires_at = p_expires_at
     where id = p_target_id;
    insert into public.access_requests(user_id, status)
    values (p_target_id, p_status)
    on conflict (user_id) do update set status = excluded.status, updated_at = now();
    insert into public.audit_logs(actor_user_id, target_user_id, action, details)
    values (p_actor_id, p_target_id, 'set_user_state',
            jsonb_build_object('email', v_email, 'from', v_old_status,
                               'to', p_status, 'expires_at', p_expires_at));
end;
$$;

create or replace function public.admin_delete_user(p_actor_id uuid, p_target_id uuid)
returns void
language plpgsql
security definer
set search_path = pg_catalog, public, pg_temp
as $$
declare
    v_email text;
begin
    perform public.assert_super_admin(p_actor_id);
    select u.email into v_email
      from public.users u
      left join public.user_roles r on r.user_id = u.id
     where u.id = p_target_id and coalesce(r.role, '') <> 'super_admin'
     for update of u;
    if not found then
        raise exception 'Cannot delete the super-admin account or unknown user'
            using errcode = '42501';
    end if;
    insert into public.audit_logs(actor_user_id, target_user_id, action, details)
    values (p_actor_id, p_target_id, 'delete_user',
            jsonb_build_object('email', v_email));
    delete from public.users where id = p_target_id;
end;
$$;

revoke execute on function
    public.assert_active_user(uuid),
    public.assert_super_admin(uuid),
    public.register_oidc_identity(text, text, text, text),
    public.start_user_session(uuid, uuid),
    public.end_user_session(uuid, uuid),
    public.record_app_event(uuid, uuid, text, text),
    public.consume_solver_quota(uuid, text),
    public.admin_dashboard(uuid),
    public.admin_usage_series(uuid, integer),
    public.admin_module_usage(uuid, integer),
    public.admin_list_users(uuid, text, integer, integer),
    public.admin_user_activity(uuid, uuid),
    public.admin_invite_user(uuid, text, text),
    public.admin_set_user_state(uuid, uuid, text, timestamptz),
    public.admin_delete_user(uuid, uuid)
from public, anon, authenticated;
grant execute on function public.register_oidc_identity(text, text, text, text) to service_role;
grant execute on function public.start_user_session(uuid, uuid) to service_role;
grant execute on function public.end_user_session(uuid, uuid) to service_role;
grant execute on function public.record_app_event(uuid, uuid, text, text) to service_role;
grant execute on function public.consume_solver_quota(uuid, text) to service_role;
grant execute on function public.admin_dashboard(uuid) to service_role;
grant execute on function public.admin_usage_series(uuid, integer) to service_role;
grant execute on function public.admin_module_usage(uuid, integer) to service_role;
grant execute on function public.admin_list_users(uuid, text, integer, integer) to service_role;
grant execute on function public.admin_user_activity(uuid, uuid) to service_role;
grant execute on function public.admin_invite_user(uuid, text, text) to service_role;
grant execute on function public.admin_set_user_state(uuid, uuid, text, timestamptz) to service_role;
grant execute on function public.admin_delete_user(uuid, uuid) to service_role;
