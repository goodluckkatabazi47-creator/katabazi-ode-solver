-- Link application accounts to Supabase Auth identities for email/password login.
-- Apply after 0001_platform_schema.sql and 0002_default_function_privileges.sql.
alter table public.users
    add column if not exists auth_user_id uuid unique;

create or replace function public.register_supabase_identity(
    p_auth_user_id uuid,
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
    if p_auth_user_id is null
       or v_email is null
       or position('@' in v_email) < 2 then
        raise exception 'A valid confirmed Supabase Auth identity is required'
            using errcode = '22023';
    end if;

    select * into v_user
      from public.users
     where auth_user_id = p_auth_user_id
     for update;

    if not found then
        select * into v_user
          from public.users
         where email = v_email
         for update;

        if found then
            if v_user.auth_user_id is not null
               and v_user.auth_user_id <> p_auth_user_id then
                raise exception 'Email is already linked to another login identity'
                    using errcode = '23505';
            end if;
            update public.users
               set auth_user_id = p_auth_user_id,
                   display_name = coalesce(p_display_name, ''),
                   last_seen_at = now()
             where id = v_user.id
             returning * into v_user;
        else
            insert into public.users (
                auth_user_id, email, display_name, status, last_login_at, last_seen_at
            )
            values (
                p_auth_user_id,
                v_email,
                coalesce(p_display_name, ''),
                case when v_email = v_admin_email then 'approved' else 'pending' end,
                now(),
                now()
            )
            returning * into v_user;
        end if;
    else
        -- Do not allow an Auth identity to take over an email already owned by
        -- a different application account.
        if exists (
            select 1 from public.users
             where email = v_email and id <> v_user.id
        ) then
            raise exception 'Email is already assigned to another application account'
                using errcode = '23505';
        end if;
        update public.users
           set email = v_email,
               display_name = coalesce(p_display_name, ''),
               last_seen_at = now()
         where id = v_user.id
         returning * into v_user;
    end if;

    if v_email = v_admin_email
       and not exists (select 1 from public.user_roles where role = 'super_admin') then
        update public.users
           set status = 'approved'
         where id = v_user.id
         returning * into v_user;
        insert into public.user_roles(user_id, role)
        values (v_user.id, 'super_admin')
        on conflict (user_id) do update
            set role = excluded.role, assigned_at = now();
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
        'auth_user_id', v_user.auth_user_id,
        'email', v_user.email,
        'display_name', v_user.display_name,
        'status', v_user.status,
        'expires_at', v_user.expires_at,
        'created_at', v_user.created_at,
        'role', v_role
    );
end;
$$;

revoke execute on function public.register_supabase_identity(uuid, text, text, text)
    from public, anon, authenticated;
grant execute on function public.register_supabase_identity(uuid, text, text, text)
    to service_role;
