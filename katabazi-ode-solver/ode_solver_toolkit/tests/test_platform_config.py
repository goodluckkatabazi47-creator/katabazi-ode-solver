import pytest

from platform_security.config import PlatformConfigurationError, load_platform_config


def _secrets():
    return {
        "supabase": {
            "url": "https://example.supabase.co/",
            "anon_key": "test-anon-key",
            "service_role_key": "test-service-key",
        },
        "platform": {"super_admin_email": "Owner@Example.test"},
    }


def test_platform_config_normalizes_url_and_owner_email():
    config = load_platform_config(_secrets())
    assert config.supabase_url == "https://example.supabase.co"
    assert config.super_admin_email == "owner@example.test"
    assert config.supabase_anon_key == "test-anon-key"
    assert config.supabase_service_role_key == "test-service-key"


def test_platform_config_fails_closed_when_supabase_is_missing():
    secrets = _secrets()
    del secrets["supabase"]
    with pytest.raises(PlatformConfigurationError, match="supabase"):
        load_platform_config(secrets)


def test_platform_config_requires_anon_key():
    secrets = _secrets()
    del secrets["supabase"]["anon_key"]
    with pytest.raises(PlatformConfigurationError, match="anon_key"):
        load_platform_config(secrets)


def test_platform_config_rejects_example_credentials():
    secrets = _secrets()
    secrets["supabase"]["url"] = "https://your-project-id.supabase.co"
    with pytest.raises(PlatformConfigurationError, match="example credentials"):
        load_platform_config(secrets)


def test_platform_config_requires_https():
    secrets = _secrets()
    secrets["supabase"]["url"] = "http://example.supabase.co"
    with pytest.raises(PlatformConfigurationError, match="HTTPS"):
        load_platform_config(secrets)


def test_platform_config_requires_valid_owner_email():
    secrets = _secrets()
    secrets["platform"]["super_admin_email"] = "not-an-email"
    with pytest.raises(PlatformConfigurationError, match="valid email"):
        load_platform_config(secrets)
