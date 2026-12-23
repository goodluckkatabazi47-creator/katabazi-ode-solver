from uuid import uuid4

import streamlit as st

from platform_security.access import access_denial
from platform_security.repository import PlatformServiceError


def _claim(identity, name):
    try:
        return identity.get(name)
    except (AttributeError, TypeError):
        return getattr(identity, name, None)


def current_user(repository, super_admin_email):
    if not st.user.is_logged_in:
        st.title("Katabazi Cybertech")
        st.subheader("ODE Solver Toolkit")
        st.write("Sign in with your Google account to request or use solver access.")
        if st.button("Continue with Google", type="primary"):
            st.login()
        st.stop()

    subject = _claim(st.user, "sub")
    email = _claim(st.user, "email")
    email_verified = _claim(st.user, "email_verified")
    display_name = _claim(st.user, "name") or ""
    if not isinstance(subject, str) or not subject.strip():
        st.error("Google did not provide a valid account identifier.")
        st.stop()
    if not isinstance(email, str) or not email.strip() or email_verified is not True:
        st.error("A verified Google email address is required.")
        st.stop()

    user = repository.register_identity(
        subject.strip(),
        email.strip().lower(),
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
                repository.end_session(user["id"], session_id)
            except PlatformServiceError as exc:
                st.error(f"Sign-out activity could not be saved: {exc}")
            st.logout()
            st.stop()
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
        user["id"],
        st.session_state["platform_session_id"],
        "solve_success",
        page=page,
    )


def record_graph_generation(repository, user, page):
    repository.record_event(
        user["id"],
        st.session_state["platform_session_id"],
        "graph_generated",
        page=page,
    )


def enforce_solver_quota(repository, user, action):
    if not repository.consume_solver_quota(user["id"], action):
        st.warning(
            "You have reached the operation limit. Please wait a minute and try again."
        )
        st.stop()
