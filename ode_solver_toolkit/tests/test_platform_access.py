from datetime import datetime, timedelta, timezone

import pytest

from platform_security.access import (
    AccessDeniedError,
    access_denial,
    require_super_admin,
)


@pytest.mark.parametrize(
    ("status", "expected"),
    [
        ("pending", "pending administrator approval"),
        ("rejected", "not approved"),
        ("suspended", "suspended"),
        ("blocked", "blocked"),
    ],
)
def test_non_approved_account_statuses_are_denied(status, expected):
    assert expected in access_denial({"status": status, "role": "approved_user"})


def test_approved_user_without_expiry_is_allowed():
    assert access_denial({"status": "approved", "role": "approved_user"}) is None


def test_expired_account_is_denied():
    expired = datetime.now(timezone.utc) - timedelta(seconds=1)
    user = {
        "status": "approved",
        "role": "approved_user",
        "expires_at": expired.isoformat(),
    }

    assert "expired" in access_denial(user)


def test_unknown_role_is_denied():
    assert "permitted application role" in access_denial(
        {"status": "approved", "role": "visitor"}
    )


def test_only_super_admin_passes_admin_gate():
    with pytest.raises(AccessDeniedError, match="Administrator access"):
        require_super_admin({"status": "approved", "role": "approved_user"})

    require_super_admin({"status": "approved", "role": "super_admin"})


def test_expired_super_admin_is_denied():
    with pytest.raises(AccessDeniedError, match="expired"):
        require_super_admin({
            "status": "approved",
            "role": "super_admin",
            "expires_at": "2000-01-01T00:00:00+00:00",
        })


@pytest.mark.parametrize("status", ["pending", "suspended", "blocked", "rejected"])
def test_non_active_super_admin_status_is_denied(status):
    with pytest.raises(AccessDeniedError):
        require_super_admin({"status": status, "role": "super_admin"})
