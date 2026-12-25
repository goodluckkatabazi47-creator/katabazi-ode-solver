from datetime import datetime, time, timezone

import pandas as pd
import streamlit as st

from platform_security.access import require_super_admin


_RANGES = {
    "Today": 1,
    "Last 7 days": 7,
    "Last 30 days": 30,
    "Last 90 days": 90,
    "All time": None,
}


def _render_overview(repository, user):
    st.subheader("Platform overview")
    selected_range = st.selectbox("Analytics period", list(_RANGES))
    days = _RANGES[selected_range]
    metrics = repository.admin_dashboard(user["id"])
    series = repository.admin_usage_series(user["id"], days)
    modules = repository.admin_module_usage(user["id"], days)

    metrics_cols = st.columns(4)
    metrics_cols[0].metric("Registered users", metrics["total_registered_users"])
    metrics_cols[1].metric("Active accounts", metrics["active_users"])
    metrics_cols[2].metric("Pending approval", metrics["pending_users"])
    metrics_cols[3].metric("Online now", metrics["online_users"])

    activity_cols = st.columns(4)
    activity_cols[0].metric("Unique visitors", metrics["unique_visitors"])
    activity_cols[1].metric("Visits today", metrics["visits_today"])
    activity_cols[2].metric("Visits this week", metrics["visits_this_week"])
    activity_cols[3].metric("Visits this month", metrics["visits_this_month"])

    account_cols = st.columns(4)
    account_cols[0].metric("Suspended users", metrics["suspended_users"])
    account_cols[1].metric("Blocked users", metrics["blocked_users"])
    account_cols[2].metric("Solver operations", metrics["solver_operations"])
    account_cols[3].metric(
        "Average session (min)", metrics["average_session_minutes"]
    )
    st.caption(f"Most accessed solver module: {metrics.get('popular_module') or 'No activity yet'}")

    if series:
        activity = pd.DataFrame(series).rename(columns={"day": "Date"})
        activity["Date"] = pd.to_datetime(activity["Date"])
        activity = activity.set_index("Date")
        st.subheader("Usage and registration trends")
        st.line_chart(
            activity[["visits", "unique_visitors", "solver_operations", "new_users"]]
        )
    else:
        st.info("No usage activity has been recorded for this period.")

    if modules:
        st.subheader("Solver module usage")
        st.bar_chart(pd.DataFrame(modules).set_index("page"))

    st.subheader("Recent login activity")
    st.dataframe(
        pd.DataFrame(metrics["recent_logins"]),
        use_container_width=True,
        hide_index=True,
    )
    st.caption("An account is considered online when it checked in within the last five minutes.")

def _render_user_management(repository, user):
    st.subheader("User management")
    notice = st.session_state.pop("admin_action_notice", None)
    if notice:
        st.success(notice)
    with st.form("preapprove_user_form", clear_on_submit=True):
        st.markdown("**Pre-approve an email/password account**")
        email = st.text_input("User email")
        display_name = st.text_input("Display name (optional)")
        invite = st.form_submit_button("Pre-approve account")
    if invite:
        repository.admin_invite_user(user["id"], email.strip().lower(), display_name.strip())
        st.success("The email is approved. The user can create or sign in with that confirmed email address.")

    query = st.text_input("Search by name, email, or user ID", key="admin_user_search")
    page_number = st.number_input(
        "User list page", min_value=1, value=1, step=1, key="admin_user_page"
    )
    offset = (int(page_number) - 1) * 200
    users = repository.admin_list_users(
        user["id"], query, limit=200, offset=offset
    )
    if not users:
        st.info("No users match this search.")
        return

    st.dataframe(pd.DataFrame(users), use_container_width=True, hide_index=True)
    labels = {
        row["user_id"]: f'{row["email"]} — {row["status"]}'
        for row in users
    }
    target_id = st.selectbox(
        "Select a user for details or account actions",
        list(labels),
        format_func=lambda value: labels[value],
    )
    selected = next(row for row in users if row["user_id"] == target_id)
    activity = repository.admin_user_activity(user["id"], target_id)
    detail_cols = st.columns(4)
    detail_cols[0].metric("Logins", activity["login_count"])
    detail_cols[1].metric("Solver operations", activity["solver_operations"])
    detail_cols[2].metric("Graphs generated", activity["graphs_generated"])
    detail_cols[3].metric("Session minutes", activity["session_minutes"])
    st.write("Most-used modules")
    st.dataframe(pd.DataFrame(activity["module_usage"]), use_container_width=True, hide_index=True)
    st.write("Recent login history")
    st.dataframe(pd.DataFrame(activity["recent_logins"]), use_container_width=True, hide_index=True)

    if selected["role"] == "super_admin":
        st.info("The super-admin account cannot be modified or deleted from this screen.")
        return

    statuses = ["pending", "approved", "rejected", "suspended", "blocked"]
    with st.form(f"edit_user_{target_id}"):
        status = st.selectbox(
            "Account status",
            statuses,
            index=statuses.index(selected["status"]),
        )
        current_expiry = selected.get("expires_at")
        if current_expiry:
            expiry_date = datetime.fromisoformat(
                current_expiry.replace("Z", "+00:00")
            ).date()
        else:
            expiry_date = None
        expiry = st.date_input("Access expiry date (optional)", value=expiry_date)
        confirm_change = st.checkbox("Confirm this account status/expiry change")
        update = st.form_submit_button(
            "Save account changes",
            disabled=not confirm_change,
        )
    if update:
        expires_at = (
            datetime.combine(expiry, time.max, tzinfo=timezone.utc).isoformat()
            if expiry
            else None
        )
        repository.admin_set_user_state(user["id"], target_id, status, expires_at)
        st.session_state["admin_action_notice"] = (
            "Account status and expiry were updated."
        )
        st.rerun()

    confirm_delete = st.checkbox(
        f"Confirm permanent deletion of {selected['email']}",
        key=f"confirm_delete_{target_id}",
    )
    if st.button(
        "Delete user account",
        type="secondary",
        disabled=not confirm_delete,
        key=f"delete_user_{target_id}",
    ):
        repository.admin_delete_user(user["id"], target_id)
        st.session_state["admin_action_notice"] = "The user account was deleted."
        st.rerun()


def render_admin_dashboard(repository, user):
    require_super_admin(user)
    st.header("Administrator Dashboard")
    st.caption("Restricted platform administration for Katabazi Cybertech.")
    overview, management = st.tabs(["Overview", "User management"])
    with overview:
        _render_overview(repository, user)
    with management:
        _render_user_management(repository, user)
