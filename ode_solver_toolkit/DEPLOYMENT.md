# Katabazi ODE Solver Deployment Guide

This guide prepares the existing Streamlit application for GitHub and Streamlit Community Cloud. It does not deploy the app or run SQL against a live Supabase project. First validate the migrations and authentication in a disposable Supabase staging project.

## 1. Confirm the application structure

The GitHub repository should contain the project under `ode_solver_toolkit/`, including:

- `ode_solver_toolkit/app.py`
- `ode_solver_toolkit/requirements.txt`
- `ode_solver_toolkit/platform_security/`
- `ode_solver_toolkit/supabase/migrations/`
- `ode_solver_toolkit/.streamlit/secrets.toml.example`

Do not upload `.venv/`, `.streamlit/secrets.toml`, `.env` files, or credentials. The local `.gitignore` excludes these secret/configuration files.

## 2. Create and configure Supabase

1. Create a new Supabase project for staging. Do not test the first migration against a production database.
2. In **SQL Editor**, run `supabase/migrations/0001_platform_schema.sql` once.
3. Run `supabase/migrations/0002_default_function_privileges.sql` as `postgres`, or as a role authorized to alter `postgres` defaults. It applies only to functions subsequently created by `postgres`. If another database role creates application functions, apply an equivalent default-privilege revoke for that role.
4. The migrations intentionally create no direct-client RLS policies. Verify all nine tables have RLS enabled and that `anon`/`authenticated` cannot access the tables or execute application RPCs. Existing functions granted to `service_role` are explicitly managed in migration 0001; future RPCs should also receive explicit per-function grants.
5. Test the privileges in staging with `anon`, `authenticated`, and `service_role`. Verify that only intended server RPCs are callable with the service key and that each admin RPC rejects a non-admin, pending, suspended, blocked, or expired account.
6. Configure Supabase backups and restrict project membership to trusted maintainers.
7. Copy the project URL and server-only `service_role` key for the Streamlit secrets configuration. Never put the key in application source, a public client, this guide, or a chat message.

The service-role key bypasses ordinary RLS enforcement. Its secrecy and the Streamlit server's authorization checks are essential to this architecture.

## 3. Configure Google OpenID Connect

1. In Google Cloud Console, create/select a project and configure the OAuth consent screen with the application/support details and `openid`, `email`, and `profile` scopes.
2. While the consent screen is in testing mode, add the owner and test accounts to its test-user list. Publish the consent screen when ready for the intended audience.
3. Create an OAuth client ID with application type **Web application**.
4. Add exact callback URLs to **Authorized redirect URIs**:
   - Local default: `http://localhost:8501/oauth2callback`
   - Cloud: `https://YOUR-APP-NAME.streamlit.app/oauth2callback`
5. Store the client ID and client secret only in local Streamlit secrets or Community Cloud secrets. Google handles account passwords and recovery; this app does not collect Google passwords.

## 4. Configure local secrets and test locally

From PowerShell in the project directory:

```powershell
Copy-Item .streamlit\secrets.toml.example .streamlit\secrets.toml
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

Edit `.streamlit\secrets.toml` and replace every example value. Set:

- `[auth]`: the local callback, generated cookie secret, Google client ID/secret, and the Google discovery URL from the example.
- `[supabase]`: the HTTPS project URL and private service-role key.
- `[platform]`: the owner's exact verified Google email as `super_admin_email`.

The first verified sign-in matching `super_admin_email` bootstraps the single super-admin only when no super-admin exists yet. Keep the owner email stable. Do not commit the local secrets file.

Install dependencies and run checks:

```powershell
python -m pip install -r requirements.txt
python -m pytest -q
streamlit run app.py
```

Confirm that the owner can sign in and access the dashboard. Sign in with a separate Google account and confirm it is pending and cannot access solver modules until the owner approves it. Test suspension, blocking, expiry, reactivation, and deletion only with disposable test accounts.

## 5. Push reviewed project changes to GitHub

The working project folder may not itself be a Git checkout. Do not initialize a new remote or overwrite repository history blindly. Use the existing repository and branch:

1. Clone `https://github.com/goodluckkatabazi47-creator/katabazi-ode-solver.git` to a separate working directory if needed.
2. Copy the reviewed application changes into its `ode_solver_toolkit/` project directory, preserving existing solver modules and repository history.
3. Check `git status` and review the diff. Confirm `.streamlit/secrets.toml`, `.env`, `.venv/`, and generated caches are not included.
4. Run `python -m pytest -q` from `ode_solver_toolkit/`.
5. Commit and push the reviewed changes to the chosen branch using your GitHub account. Do not include secrets in commits, issues, or pull requests.

## 6. Deploy with Streamlit Community Cloud

1. Sign in to Streamlit Community Cloud and connect the GitHub account/repository.
2. Create an app from the intended repository and branch.
3. Set **Main file path** to `ode_solver_toolkit/app.py`.
4. In the app settings, select a supported Python version compatible with the project's `requirements.txt`.
5. Under **Settings → Secrets**, paste TOML configuration using the same sections and keys as `.streamlit/secrets.toml.example`. Use production values, a separate strong cookie secret, the final Cloud redirect URI, and the private Supabase service-role key.
6. Add the final Cloud callback URL to the Google OAuth client's authorized redirect URIs. Check that the configured OAuth consent screen allows the intended users.
7. Deploy/restart the app and check its logs for configuration or dependency errors. The service-role key must not appear in client-side code or user-visible error messages.

The dashboard is a protected page within the Streamlit app; there is no separate admin URL. Community Cloud assigns the public URL after deployment.

## 7. Production acceptance checklist

Test these in a staging deployment before distributing the URL:

- [ ] Owner Google sign-in succeeds and the configured owner is the only super-admin.
- [ ] Unapproved accounts are denied solver access.
- [ ] Approved users can use the existing solver modules, graphs, downloads, and theme controls.
- [ ] Approved users cannot open the admin dashboard or call admin RPCs as themselves.
- [ ] Admin actions work for test users: pre-approval, approval, suspension, blocking, reactivation, expiry, and deletion; destructive actions require confirmation.
- [ ] A user cannot read or modify another user's database records directly.
- [ ] All nine application tables retain RLS; direct `anon`/`authenticated` access remains denied.
- [ ] Only intended RPCs are executable by `service_role`; admin RPCs enforce active super-admin status.
- [ ] Solver quotas and analytics work without storing equation input in usage events.
- [ ] Dark/light themes, navigation, responsive layouts, and graph plotting work on desktop and mobile.
- [ ] Test malformed and oversized expressions; they are rejected without evaluation or server errors.
- [ ] Google callback, account approval, and status changes are verified against the deployed URL.
- [ ] Secrets are configured in Community Cloud only and are absent from GitHub history.

## 8. Manual work still required

The project is not deployed by this guide. The owner must create/configure the Supabase and Google projects, apply the migrations in staging, push reviewed files to GitHub, configure Community Cloud secrets and OAuth callbacks, run the staging acceptance checks, and then promote the deployment. No live database, Google account, GitHub push, or Community Cloud deployment has been tested from this workspace.
