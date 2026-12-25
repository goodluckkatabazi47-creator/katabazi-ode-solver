# Security Audit Report

> **Historical note:** This report describes the original Google OIDC implementation and is retained as historical audit material. The application authentication implementation has since been changed to Supabase Auth Email/Password. Re-run the security review against the current code and migration `0003_supabase_email_password_auth.sql` before production deployment.


**Audit scope:** Repository files in this project, including the Streamlit application, `platform_security` modules, Supabase migrations, configuration examples, tests, and deployment documentation.

**Date:** 2026-12-23  
**Database access:** None. No SQL was executed against Supabase, and no live credentials were inspected. No secret values are included in this report.

## Executive summary

The repository uses a server-mediated database access model. Row-level security is enabled on all nine application tables, direct table access is revoked from `PUBLIC`, `anon`, and `authenticated`, and database RPC execution is granted to the server-side `service_role`. The absence of rows in `pg_policies` is expected in this model: the migrations intentionally define no direct-client RLS policies.

The prior audit missed a serious expression-parsing issue: user-entered strings were passed to `sympy.sympify` in multiple solver routes. Because this API is not suitable for untrusted input, an approved user could potentially execute Python in the Streamlit server process. The affected routes now use the project's restricted AST parser with input complexity bounds. Regression tests reject Python calls and attribute access. These changes have only been tested locally.

One low-severity hardening issue was also identified in the original `0002_default_function_privileges.sql`: its default-privilege change applied only to the role that happened to execute it. The local migration was updated to explicitly target `postgres`. This does not change the live database; the updated migration must be reviewed and applied by the project owner.

## Findings

| # | Severity | Affected file/object | Vulnerability and risk | Recommended fix | Status |
|---|---|---|---|---|---|
| 1 | 🔴 CRITICAL | `app.py:571, 618, 641`; `modules/second_order.py:9-15`; `modules/laplace.py:52-55`; `modules/dynamics.py:53`; `modules/plotting.py:11` | User-controlled expressions were passed to `sympy.sympify`. An approved normal user could potentially execute Python with the Streamlit server's privileges, compromising server secrets and database access. No exploit was run. | Parse all user-supplied math with the restricted AST parser, enforce expression complexity limits, and add adversarial regression tests. | Fixed locally by replacing user-input `sympify` calls; regression tests pass. No hostile code was executed. |
| 2 | ⚪ LOW | `supabase/migrations/0002_default_function_privileges.sql`, lines 1-6 | The original default-privilege statement applied only to the migration executor role. If application functions were created by another role, the restriction might not apply to them. Default privileges also do not retroactively alter existing functions. | Explicitly scope the default revoke to each known function-creator role. Do not grant `service_role` blanket execution by default; add explicit grants per intended RPC. | Fixed locally by targeting `postgres`. Other function-creator roles and live role ownership remain unverified. No live SQL executed. |

### Severity summary

- **Critical:** One confirmed unsafe user-expression parsing issue, fixed locally.
- **High:** None confirmed.
- **Medium:** None confirmed.
- **Low:** One role-scoping hardening issue, fixed in the local migration.

The critical rating reflects server-side arbitrary-code-execution potential from a normal approved account. The behavior was inferred from the use of an unsafe parser on user input; it was not exploited or tested by executing a payload.

## RLS and table access

The migration enables RLS on all nine application tables and creates no `CREATE POLICY` statements. It revokes direct table privileges from `PUBLIC`, `anon`, and `authenticated`, and grants table access to `service_role`.

| Table | RLS in migration | Direct client access in migration |
|---|---:|---|
| `public.users` | Enabled | Revoked |
| `public.user_roles` | Enabled | Revoked |
| `public.access_requests` | Enabled | Revoked |
| `public.user_sessions` | Enabled | Revoked |
| `public.login_activity` | Enabled | Revoked |
| `public.usage_events` | Enabled | Revoked |
| `public.audit_logs` | Enabled | Revoked |
| `public.system_settings` | Enabled | Revoked |
| `public.rate_limit_buckets` | Enabled | Revoked |

With RLS enabled and no policies, direct table access is denied even if a client role were later given a table grant. In the current design, normal users access permitted operations through the Streamlit server. Adding broad client policies just to make `pg_policies` non-empty would weaken this boundary.

The application authenticates users through Google OIDC rather than Supabase Auth. Therefore, a direct-client policy based on `auth.uid()` is not currently an identity mapping for these Google users. If direct browser-to-Supabase access is introduced later, it requires a deliberate, verified identity bridge and narrowly scoped policies; user-supplied UUIDs must not be treated as proof of identity.

## Functions and authorization

The migration defines 15 functions. Application RPCs are granted to `service_role`; execution is revoked from `PUBLIC`, `anon`, and `authenticated`. The functions use `SECURITY DEFINER` with a fixed `search_path` (`pg_catalog, public, pg_temp`). Internal assertion helpers are not directly exposed to client roles.

The RPC surface includes:

- Identity and session operations: `register_oidc_identity`, `start_user_session`, `end_user_session`
- Analytics and quota operations: `record_app_event`, `consume_solver_quota`
- Admin operations: `admin_dashboard`, `admin_usage_series`, `admin_module_usage`, `admin_list_users`, `admin_user_activity`, `admin_invite_user`, `admin_set_user_state`, `admin_delete_user`
- Internal authorization helpers: `assert_active_user`, `assert_super_admin`

Admin RPCs check the supplied actor against an approved, unexpired `super_admin`. The schema enforces a single super-admin, and admin state/deletion operations protect the super-admin account. Ordinary user roles are not granted direct RPC execution.

**Trust boundary:** These RPCs are called by the Streamlit server using its service-role key. The database receives server-role calls, not the end-user's Google identity token; therefore the server is responsible for supplying the correct authenticated user and actor IDs. Protect the service-role key and preserve the server-side identity and authorization checks.

## Authentication, authorization, and data access

- Google OIDC identity registration requires verified identity claims in the application.
- New accounts default to pending, except the configured owner email during first super-admin bootstrap.
- Approved status, role, and expiry are checked before protected access; suspended, blocked, pending, and expired users are denied.
- Admin functions require an active super-admin actor. The application does not provide normal users with admin UI or direct database privileges.
- Direct client table access is denied by grants and RLS.
- The repository review found no route or client-side path that intentionally exposes the service-role key.
- No confirmed way for an ordinary browser user to self-assign the super-admin role or directly update another account was found in the repository implementation.

Live OAuth claims, deployed route behavior, the actual database grants, and runtime access controls were not exercised in this audit.

## Input handling, SQL injection, and rate limiting

- The shared equation parser uses a restricted AST rather than Python `eval` or `exec`; the public solver routes now consistently use it for user-controlled expressions.
- Expression text is bounded by a maximum length and AST size, and numeric exponents are limited to reduce resource-exhaustion risk.
- The migrations use static SQL definitions; application data operations use Supabase RPC calls rather than constructing arbitrary SQL from equation text.
- No SQL injection, shell execution, unsafe deserialization, or SSRF sink was confirmed in the reviewed repository. The `sympify` code-execution risk described above was fixed locally; this is not live-deployment validation.
- Database-backed per-account quotas are part of the application design for expensive solver actions. Their live enforcement, thresholds, and behavior under concurrent requests were not tested against a database.
- Inputs and database constraints provide validation, but production behavior should still be exercised with malformed, boundary, and unauthorized requests in a disposable staging project.

## Secrets and configuration

- Google client credentials, the cookie secret, and Supabase service-role key are configured through Streamlit secrets, not hardcoded application values.
- `.streamlit/secrets.toml` is excluded by `.gitignore`; the example secrets file contains placeholders.
- No secret values are reproduced or inspected as part of this audit.
- Repository inspection cannot establish whether a real credential was previously committed, whether deployed secrets are correct, or whether the service-role key has been rotated. Check repository history and rotate credentials if exposure is suspected.

## Migration `0002` safety and scope

The migration changes PostgreSQL default privileges only. It does not update or delete application records, disable RLS, or retroactively change existing function grants. The local version now explicitly revokes default function execution for `postgres`:

```sql
ALTER DEFAULT PRIVILEGES FOR ROLE postgres IN SCHEMA public
REVOKE EXECUTE ON FUNCTIONS FROM PUBLIC, anon, authenticated;
```

The change is scoped to future functions created by `postgres`. It does not grant new functions to `service_role`; intended RPCs should receive explicit per-function grants. If another role creates application functions, apply an equivalent default-privilege rule for that role. The actual Supabase migration executor and future function owners have not been verified.

## Validation status and recommended staging checks

- Repository unit tests before local audit changes: 26 passed.
- Repository unit tests after local audit and production-readiness changes: 41 passed.
- Streamlit AppTest without local secrets: passed; the app displayed the expected configuration error and stopped before database initialization.
- Python compilation: passed.
- Dependency consistency (`pip check`): no broken requirements.
- Static search of the app, modules, and utilities: no `sympify`, `parse_expr`, `eval`, or `exec` calls remain in the user-expression paths.
- SQL syntax and migration application against Supabase: not tested.
- Live RLS, grants, function owners, Google OAuth, service-role isolation, and deployed authorization: not verified.
- No production SQL was run and no application data was modified.

Before deployment, use a disposable staging project to:

1. Apply migrations as the intended migration role and record that role.
2. Verify all nine tables have RLS enabled and direct client grants are absent.
3. Verify `anon` and `authenticated` cannot access tables or execute RPCs.
4. Verify each intended RPC is executable by `service_role` only, with admin RPCs rejecting non-admin, suspended, blocked, and expired actors.
5. Create a test function under each application function-creator role and verify its default privileges; explicitly grant only intended RPCs to `service_role`.
6. Exercise account status transitions, account expiry, cross-user identifiers, quota boundaries, and super-admin protections.
7. Verify no real secrets appear in repository history and rotate keys if needed.
