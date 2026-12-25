from uuid import uuid4

import streamlit as st

from platform_security.access import access_denial
from platform_security.repository import PlatformServiceError


def _identity_value(identity, name, default=None):
    if isinstance(identity, dict):
        return identity.get(name, default)
    return getattr(identity, name, default)


def _clear_pending_confirmation():
    st.session_state.pop("pending_confirmation_email", None)


def _render_auth_screen(auth_client):
    _clear_pending_confirmation()

    st.title("Katabazi Cybertech")
    st.subheader("ODE Solver Toolkit")
    st.write("Create an account or sign in using your email address and password.")

    notice = st.session_state.pop("auth_notice", None)
    if notice:
        st.success(notice)

    modes = ["Sign in", "Create account"]
    desired_mode = st.session_state.get("auth_mode", "Sign in")
    default_index = modes.index(desired_mode) if desired_mode in modes else 0
    mode = st.radio("Account", modes, index=default_index, horizontal=True)
    st.session_state["auth_mode"] = mode

    prefill_email = st.session_state.pop("auth_prefill_email", "")

    with st.form("email_password_auth"):
        email = st.text_input(
            "Email address",
            value=prefill_email,
            placeholder="you@example.com",
        ).strip().lower()
        display_name = ""
        if mode == "Create account":
            display_name = st.text_input("Full name", max_chars=120).strip()
        password = st.text_input("Password", type="password")
        if mode == "Create account":
            confirm = st.text_input("Confirm password", type="password")
        else:
            confirm = password
        submitted = st.form_submit_button(
            "Create account" if mode == "Create account" else "Sign in",
            type="primary",
            use_container_width=True,
        )

    if not submitted:
        st.stop()
    if not email or "@" not in email:
        st.error("Enter a valid email address.")
        st.stop()
    if len(password) < 8:
        st.error("Password must contain at least 8 characters.")
        st.stop()
    if mode == "Create account" and not display_name:
        st.error("Enter your full name.")
        st.stop()
    if mode == "Create account" and password != confirm:
        st.error("The passwords do not match.")
        st.stop()

    try:
        if mode == "Create account":
            response = auth_client.auth.sign_up({
                "email": email,
                "password": password,
                "options": {"data": {"full_name": display_name}},
            })
            session = _identity_value(response, "session")
            access_token = _identity_value(session, "access_token") if session else None
            if access_token:
                st.session_state["supabase_access_token"] = access_token
                st.session_state["supabase_refresh_token"] = _identity_value(session, "refresh_token")
                st.session_state.pop("auth_mode", None)
                st.rerun()

            st.session_state["auth_mode"] = "Sign in"
            st.session_state["auth_prefill_email"] = email
            st.session_state["auth_notice"] = (
                "Account created. Sign in with your email and password."
            )
            st.rerun()

        response = auth_client.auth.sign_in_with_password({"email": email, "password": password})
        session = _identity_value(response, "session")
        access_token = _identity_value(session, "access_token") if session else None
        if not access_token:
            st.error("Sign-in did not return an active session. Check your credentials and try again.")
            st.stop()
        st.session_state["supabase_access_token"] = access_token
        st.session_state["supabase_refresh_token"] = _identity_value(session, "refresh_token")
        st.session_state.pop("auth_mode", None)
        st.rerun()
    except Exception as exc:
        msg = str(exc).lower()
        if mode == "Create account" and (
            "already registered" in msg
            or "already exists" in msg
            or "repeated signup" in msg
            or "user already" in msg
        ):
            st.session_state["auth_mode"] = "Sign in"
            st.session_state["auth_prefill_email"] = email
            st.session_state["auth_notice"] = (
                "This email already has an account. Sign in with your password."
            )
            st.rerun()
        st.error(f"Authentication failed: {exc}")
        st.stop()


def sign_out(repository, user):
    session_id = st.session_state.get("platform_session_id")
    if session_id:
        repository.end_session(user["id"], session_id)
    for key in (
        "supabase_access_token",
        "supabase_refresh_token",
        "platform_session_id",
        "platform_session_user_id",
        "platform_visit_recorded",
        "platform_last_page",
        "pending_confirmation_email",
        "auth_mode",
        "auth_prefill_email",
        "auth_notice",
    ):
        st.session_state.pop(key, None)


def current_user(repository, auth_client, super_admin_email):
    access_token = st.session_state.get("supabase_access_token")
    if not access_token:
        _render_auth_screen(auth_client)

    try:
        response = auth_client.auth.get_user(access_token)
        identity = _identity_value(response, "user")
    except Exception:
        st.session_state.pop("supabase_access_token", None)
        st.session_state.pop("supabase_refresh_token", None)
        st.warning("Your sign-in session has expired. Please sign in again.")
        _render_auth_screen(auth_client)

    auth_user_id = _identity_value(identity, "id")
    email = _identity_value(identity, "email")
    metadata = _identity_value(identity, "user_metadata", {}) or {}
    display_name = metadata.get("full_name", "") if isinstance(metadata, dict) else ""
    if not auth_user_id or not email:
        st.error("A valid Supabase email account is required.")
        st.stop()

    user = repository.register_auth_identity(
        str(auth_user_id),
        str(email).strip().lower(),
        str(display_name),
        super_admin_email,
    )
    if not isinstance(user, dict) or not user.get("id"):
        st.error("The platform could not load your account. Contact the administrator.")
        st.stop()

    session_id = st.session_state.get("platform_session_id")
    previous_user_id = st.session_state.get("platform_session_user_id")
    if previous_user_id != user["id"] or not session_id:
        if previous_user_id and session_id:
            repository.end_session(previous_user_id, session_id)
        session_id = str(uuid4())
        st.session_state["platform_session_id"] = session_id
        st.session_state["platform_session_user_id"] = user["id"]
        st.session_state.pop("platform_visit_recorded", None)
        st.session_state.pop("platform_last_page", None)
    repository.start_session(user["id"], session_id)

    denial = access_denial(user)
    if denial:
        st.warning(denial)
        if st.button("Sign out"):
            try:
                sign_out(repository, user)
            except PlatformServiceError as exc:
                st.error(f"Sign-out activity could not be saved: {exc}")
            st.rerun()
        st.stop()

    if not st.session_state.get("platform_visit_recorded"):
        repository.record_event(user["id"], session_id, "visit")
        st.session_state["platform_visit_recorded"] = True
    return user


def track_page_access(repository, user, page):
    if st.session_state.get("platform_last_page") == page:
        return
    session_id = st.session_state["platform_session_id"]
    repository.record_event(user["id"], session_id, "solver_access", page=page)
    st.session_state["platform_last_page"] = page


def record_solver_success(repository, user, page):
    repository.record_event(
        user["id"], st.session_state["platform_session_id"], "solve_success", page=page
    )


def record_graph_generation(repository, user, page):
    repository.record_event(
        user["id"], st.session_state["platform_session_id"], "graph_generated", page=page
    )


def enforce_solver_quota(repository, user, action):
    if not repository.consume_solver_quota(user["id"], action):
        st.warning("You have reached the operation limit. Please wait a minute and try again.")
        st.stop()
