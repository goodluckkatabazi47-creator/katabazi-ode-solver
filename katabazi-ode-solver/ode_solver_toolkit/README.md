# ODE Solver Toolkit

ODE Solver Toolkit is a Streamlit application for solving ordinary differential equations in an academic engineering context. It includes symbolic first- and second-order solvers, Laplace transforms, practical dynamics models, custom Euler and RK4 implementations, verification tools, plotting, test cases, and documentation.

The platform also supports Supabase email/password sign-in, administrator-approved access, Supabase-backed account management, and usage analytics. Solver access is denied until a email/password account is approved.

For the full Supabase Auth, database, and Streamlit Community Cloud sequence, see [DEPLOYMENT.md](./DEPLOYMENT.md).

## Features

- First-order differential equations: general and initial-value solutions, classification, residual verification, and graphs
- First-order inputs accept implicit multiplication (`2x`, `xy`, `2(x+1)`) and either `^` or `**` for powers
- Supported mathematical functions include `sin`, `cos`, `exp`, and `ln`; the interpreted equation is previewed before solving
- Second-order constant-coefficient equations: characteristic equation, roots, root classification, and symbolic solution
- Practical models: cooling, mixtures, logistic population dynamics, and mass-spring-damper vibration
- Custom Euler and fourth-order Runge-Kutta numerical methods
- Laplace assignment problem and general Laplace interface
- Safe expression parsing and understandable validation errors
- Built-in test case module and pytest unit tests
- Downloadable solution text and numerical comparison tables
- Email/password sign-in with email confirmation and pending, approved, suspended, blocked, and expired account states
- Server-enforced super-admin dashboard, user management, and audit history
- Usage trends and account analytics stored in Supabase without equation inputs
- Database-backed per-account rate limits for solve, graph, verification, and test operations

## Requirements

- Python 3.10 or later
- Windows, macOS, or Linux
- Packages listed in `requirements.txt`
- A Supabase project with Email provider enabled

## Configure Supabase

1. Create a **new Supabase project** and wait for it to finish provisioning.
2. Open **SQL Editor → New query** in the Supabase dashboard.
3. Open [`supabase/migrations/0001_platform_schema.sql`](./supabase/migrations/0001_platform_schema.sql), copy the entire file into the query, and run it once.
4. Open [`supabase/migrations/0002_default_function_privileges.sql`](./supabase/migrations/0002_default_function_privileges.sql), copy it into a new query, and run it as `postgres` or a role authorized to change `postgres` defaults. It hardens default `EXECUTE` grants for future functions created by `postgres`; it does not change existing function privileges and does not grant future functions to `service_role`. Grant `EXECUTE` explicitly to `service_role` for each intended RPC. If another role will create application functions, apply the equivalent default-privilege change for that role too.
5. Confirm the `users`, `user_roles`, `access_requests`, `user_sessions`, `login_activity`, `usage_events`, `audit_logs`, `system_settings`, and `rate_limit_buckets` tables exist, along with the RPC functions from the migration.
6. In **Project Settings → API**, copy the project URL and the server-side `service_role` key. Do not use the public `anon` key for the application server. Never paste either key into chat, source code, or a browser component.

To confirm table RLS is enabled in the SQL Editor, run:

```sql
select tablename, rowsecurity
from pg_tables
where schemaname = 'public'
  and tablename in (
    'users', 'user_roles', 'access_requests', 'user_sessions',
    'login_activity', 'usage_events', 'audit_logs',
    'system_settings', 'rate_limit_buckets'
  )
order by tablename;
```

Every listed row should have `rowsecurity = true`. The following query should return no client policies; that is intentional because only the trusted Streamlit server calls the RPC functions:

```sql
select tablename, policyname, roles
from pg_policies
where schemaname = 'public'
  and tablename in (
    'users', 'user_roles', 'access_requests', 'user_sessions',
    'login_activity', 'usage_events', 'audit_logs',
    'system_settings', 'rate_limit_buckets'
  );
```

The migration enables RLS on each application table, defines no direct `anon` or `authenticated` table policies, revokes their table access, and grants the server role access. Admin RPCs additionally check that the supplied actor is the currently approved, unexpired `super_admin`. This application uses the service key only in its Python server process. The SQL has been syntax-parsed locally but has **not** been executed against your Supabase project; verify it in a new/staging project before production. Do not run it against an existing application schema without a backup and schema review.

## Configure Supabase Email/Password Authentication

1. In Supabase, open **Authentication → Providers → Email** and enable the Email provider. Keep email confirmation enabled so an account cannot enter the platform until its email address is confirmed.
2. In **Authentication → Email Templates → Confirm signup**, use `{{ .Token }}` so users receive a one-time email code. In **Authentication → URL Configuration**, add the Streamlit app URL. In **Project Settings → API**, copy the project URL, public `anon` key, and server-side `service_role` key. The anon key is used only for Supabase Auth; the service-role key stays in the Streamlit server secrets and must never be exposed in browser code or committed to Git.
3. Apply migrations `0001_platform_schema.sql`, `0002_default_function_privileges.sql`, and `0003_supabase_email_password_auth.sql` in that order. For an existing database, back it up first and apply only the new migration `0003` after confirming the earlier migrations are already installed.
4. Copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml` locally and set the Supabase URL, anon key, service-role key, and the owner's email as `super_admin_email`.
5. The first confirmed Supabase Auth account whose email matches `super_admin_email` is made the single super-admin, but only if no super-admin already exists. Other new accounts are created as `pending` and cannot use solver pages until approved. Keep the owner email stable; changing it later does not transfer an existing admin role.
6. In Supabase **Authentication → URL Configuration**, configure your application's Site URL and allowed redirect URLs for the Streamlit app so email confirmation links return to the correct app.

The app never asks for a Google Client ID, Google Client Secret, OAuth callback, or cookie secret. Passwords are handled by Supabase Auth and are not stored in the application's own tables. Account status and expiry continue to be checked against Supabase, and protected operations continue to use the server-side service role through RPC functions.

## Installation

Open a terminal in the project directory:

```powershell
python -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
Copy-Item .streamlit\secrets.toml.example .streamlit\secrets.toml
```

Edit `.streamlit/secrets.toml` with your own Supabase values before running the app.

## Run the Application

In VS Code, open the project directory and run:

```powershell
streamlit run app.py
```

The application will open in the default browser, normally at `http://localhost:8501`.

## Deploy to Streamlit Community Cloud

1. Push the reviewed project files to [`goodluckkatabazi47-creator/katabazi-ode-solver`](https://github.com/goodluckkatabazi47-creator/katabazi-ode-solver). The Streamlit entry point is `ode_solver_toolkit/app.py`; the matching `requirements.txt` is in the same directory.
2. In Streamlit Community Cloud, create an app from that GitHub repository and branch, and set **Main file path** to `ode_solver_toolkit/app.py`.
3. In the app's **Settings → Secrets**, add the complete TOML configuration from `.streamlit/secrets.toml.example`, replacing all placeholders with production values. Do not upload a local secrets file to GitHub.
4. Configure Supabase Auth email confirmation and allowed redirect URLs for the final Streamlit Cloud URL, then deploy/restart the app.
5. Create the owner account using the configured email, confirm the email address, and verify the admin dashboard. Test a second account through pending, approval, suspension, blocking, reactivation, and expiry before sharing the public URL.

The admin dashboard is a protected page within the same Streamlit app, not a separate URL. The public URL is assigned by Streamlit Community Cloud after deployment; no URL can be supplied before the app is deployed and configured. No credentials or live deployment are included here.

## Example Inputs

### First order

- `y' = y`
- `y' = y + x`
- `y' = x*y`

### Second order

- Coefficients: `a = 1`, `b = 3`, `c = 2`
- Forcing: `2`
- Initial conditions: `y(0) = 0`, `y'(0) = 0`

### Laplace assignment

The built-in Assignment Equation tab automatically solves:

`y'' + 3y' + 2y = 2`, with `y(0) = 0` and `y'(0) = 0`.

## Testing

Run automated tests:

```powershell
pytest -q
```

The authorization and configuration unit tests do not connect to a live Supabase project. Validate database policies, Supabase email confirmation, account approval, and admin actions in a configured staging project before production use.

## Manual pre-deployment checklist

- [ ] Create a Supabase staging project and apply migrations `0001_platform_schema.sql` and `0002_default_function_privileges.sql` in order, as described in [DEPLOYMENT.md](./DEPLOYMENT.md).
- [ ] Verify the application tables have RLS enabled and no direct public/authenticated access.
- [ ] Enable Supabase Auth Email provider and configure email confirmation/redirect URLs.
- [ ] Configure `[supabase]` and `[platform]` secrets in local development and Community Cloud.
- [ ] Set `super_admin_email` to the owner's confirmed Supabase Auth email.
- [ ] Confirm `.streamlit/secrets.toml` is not committed; keep the service-role key server-only.
- [ ] Configure Supabase backups and restrict project membership to trusted administrators.
- [ ] Push the reviewed files to GitHub and select `ode_solver_toolkit/app.py` in Community Cloud.
- [ ] Test owner bootstrap, pending user denial, admin approval, suspension, blocking, reactivation, expiry, user deletion, and admin-route denial.
- [ ] Confirm solver calculations, graphs, downloads, theme switching, and analytics in the deployed staging app.
- [ ] Confirm oversized expressions and Python syntax are rejected, and run `pytest -q`.
- [ ] Only after those checks pass, share the deployed Streamlit URL.

Run all test cases from the app:

1. Open the `8. Test Cases` page.
2. Select `Run test cases`.
3. Review Pass/Fail and verification results.

Tests should be interpreted honestly. A test is marked Pass only if the measured condition or symbolic residual satisfies its expected result.

## Academic Use

SymPy performs symbolic computation and, where available, solves differential equations automatically. Human-readable derivations may require the method-specific explanations shown in the interface. The toolkit does not claim to derive every supported equation manually.

The project acknowledges:

- SymPy for symbolic mathematics
- NumPy and SciPy for numerical support
- Matplotlib for plotting
- Streamlit for the graphical interface
- AI-assisted software development
