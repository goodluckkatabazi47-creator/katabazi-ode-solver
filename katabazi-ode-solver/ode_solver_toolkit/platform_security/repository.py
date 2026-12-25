import httpx
from postgrest.exceptions import APIError
from supabase import create_client


class PlatformServiceError(RuntimeError):
    """A safe, user-facing platform service failure without response details."""


class PlatformRepository:
    """Server-side access to Supabase; the service key must never reach the browser."""

    def __init__(self, url, service_role_key):
        self.client = create_client(url, service_role_key)

    def _rpc(self, function_name, parameters):
        try:
            response = self.client.rpc(function_name, parameters).execute()
        except APIError as exc:
            raise PlatformServiceError(
                f"Supabase rejected the {function_name} operation. "
                "Check the database migration and submitted values."
            ) from exc
        except httpx.RequestError as exc:
            raise PlatformServiceError(
                "The Supabase service could not be reached. Check the project URL "
                "and network connection."
            ) from exc
        return response.data

    def register_auth_identity(self, auth_user_id, email, display_name, super_admin_email):
        return self._rpc(
            "register_supabase_identity",
            {
                "p_auth_user_id": auth_user_id,
                "p_email": email,
                "p_display_name": display_name,
                "p_super_admin_email": super_admin_email,
            },
        )

    def start_session(self, user_id, session_id):
        self._rpc(
            "start_user_session",
            {"p_user_id": user_id, "p_session_id": session_id},
        )

    def end_session(self, user_id, session_id):
        self._rpc(
            "end_user_session",
            {"p_user_id": user_id, "p_session_id": session_id},
        )

    def record_event(self, user_id, session_id, event_type, page=None):
        self._rpc(
            "record_app_event",
            {
                "p_user_id": user_id,
                "p_session_id": session_id,
                "p_event_type": event_type,
                "p_page": page,
            },
        )

    def consume_solver_quota(self, user_id, action):
        response = self._rpc(
            "consume_solver_quota",
            {"p_user_id": user_id, "p_action": action},
        )
        return response is True

    def admin_dashboard(self, actor_id):
        return self._rpc(
            "admin_dashboard",
            {"p_actor_id": actor_id},
        )

    def admin_usage_series(self, actor_id, days):
        response = self._rpc(
            "admin_usage_series",
            {"p_actor_id": actor_id, "p_days": days},
        )
        return response or []

    def admin_module_usage(self, actor_id, days):
        response = self._rpc(
            "admin_module_usage",
            {"p_actor_id": actor_id, "p_days": days},
        )
        return response or []

    def admin_list_users(self, actor_id, query="", limit=100, offset=0):
        response = self._rpc(
            "admin_list_users",
            {
                "p_actor_id": actor_id,
                "p_query": query,
                "p_limit": limit,
                "p_offset": offset,
            },
        )
        return response or []

    def admin_user_activity(self, actor_id, target_id):
        return self._rpc(
            "admin_user_activity",
            {"p_actor_id": actor_id, "p_target_id": target_id},
        )

    def admin_invite_user(self, actor_id, email, display_name):
        self._rpc(
            "admin_invite_user",
            {
                "p_actor_id": actor_id,
                "p_email": email,
                "p_display_name": display_name,
            },
        )

    def admin_set_user_state(self, actor_id, target_id, status, expires_at):
        self._rpc(
            "admin_set_user_state",
            {
                "p_actor_id": actor_id,
                "p_target_id": target_id,
                "p_status": status,
                "p_expires_at": expires_at,
            },
        )

    def admin_delete_user(self, actor_id, target_id):
        self._rpc(
            "admin_delete_user",
            {"p_actor_id": actor_id, "p_target_id": target_id},
        )
