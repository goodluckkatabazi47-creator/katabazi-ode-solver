from datetime import datetime, timezone


class AccessDeniedError(PermissionError):
    """Raised when an authenticated identity is not allowed into the solver."""


def _parse_expiry(value):
    if not value:
        return None
    if isinstance(value, datetime):
        expiry = value
    else:
        expiry = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    if expiry.tzinfo is None:
        expiry = expiry.replace(tzinfo=timezone.utc)
    return expiry


def access_denial(user, now=None):
    """Return a user-facing denial reason, or None for an approved account."""
    status = user.get("status")
    if status == "pending":
        return "Your access request is pending administrator approval."
    if status == "rejected":
        return "Your access request was not approved."
    if status == "suspended":
        return "Your account is suspended. Contact the administrator."
    if status == "blocked":
        return "Your account is blocked. Contact the administrator."
    if status != "approved":
        return "Your account is not authorized to use the solver."

    expiry = _parse_expiry(user.get("expires_at"))
    if expiry and expiry <= (now or datetime.now(timezone.utc)):
        return "Your access has expired. Contact the administrator."

    if user.get("role") not in {"super_admin", "approved_user"}:
        return "Your account does not have a permitted application role."
    return None


def require_super_admin(user):
    denial = access_denial(user)
    if denial:
        raise AccessDeniedError(denial)
    if user.get("role") != "super_admin":
        raise AccessDeniedError("Administrator access is required.")
