import pytest

from platform_security.config import (
    PlatformConfigurationError,
    load_platform_config,
)


def _secrets():
    return {
        "auth": {
            "redirect_uri": "https://example.test/oauth2callback",
            "cookie_secret": "test-cookie-secret-long-enough-123456",
            "client_id": "test-client",
            "client_secret": "test-secret",
            "server_metadata_url": "https://accounts.google.com/.well-known/openid-configuration",
        },
        "supabase": {
            "url": "https://example.supabase.co/",
            "service_role_key": "test-service-key",
        },
        "platform": {"super_admin_email": "Owner@Example.test"},
    }


def test_platform_config_normalizes_url_and_owner_email():
    config = load_platform_config(_secrets())

    assert config.supabase_url == "https://example.supabase.co"
    assert config.super_admin_email == "owner@example.test"
    assert config.supabase_service_role_key == "test-service-key"


def test_platform_config_fails_closed_when_auth_is_missing():
    secrets = _secrets()
    del secrets["auth"]

    with pytest.raises(PlatformConfigurationError, match="Google"):
        load_platform_config(secrets)


def test_platform_config_rejects_example_credentials():
    secrets = _secrets()
    secrets["supabase"]["url"] = "https://your-project-id.supabase.co"

    with pytest.raises(PlatformConfigurationError, match="example credentials"):
        load_platform_config(secrets)


def test_platform_config_requires_https_and_a_strong_cookie_secret():
    secrets = _secrets()
    secrets["supabase"]["url"] = "http://example.supabase.co"

    with pytest.raises(PlatformConfigurationError, match="HTTPS"):
        load_platform_config(secrets)

    secrets = _secrets()
    secrets["auth"]["cookie_secret"] = "too-short"
    with pytest.raises(PlatformConfigurationError, match="32 characters"):
        load_platform_config(secrets)

    secrets = _secrets()
    secrets["auth"]["cookie_secret"] = "replace-with-a-long-random-secret"
    with pytest.raises(PlatformConfigurationError, match="32 characters"):
        load_platform_config(secrets)


def test_platform_config_requires_google_oidc_and_secure_callback():
    secrets = _secrets()
    secrets["auth"]["server_metadata_url"] = "https://issuer.example/.well-known/openid-configuration"

    with pytest.raises(PlatformConfigurationError, match="Google's OpenID"):
        load_platform_config(secrets)

    secrets = _secrets()
    secrets["auth"]["redirect_uri"] = "http://example.test/oauth2callback"
    with pytest.raises(PlatformConfigurationError, match="HTTPS"):
        load_platform_config(secrets)
