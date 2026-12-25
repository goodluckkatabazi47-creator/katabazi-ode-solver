from dataclasses import dataclass
from urllib.parse import urlsplit

from streamlit.errors import StreamlitSecretNotFoundError


class PlatformConfigurationError(RuntimeError):
    """Raised when a required production credential is not configured."""


@dataclass(frozen=True)
class PlatformConfig:
    supabase_url: str
    supabase_anon_key: str
    supabase_service_role_key: str
    super_admin_email: str


def load_platform_config(secrets):
    try:
        supabase = secrets["supabase"]
        platform = secrets["platform"]
        values = (
            supabase["url"],
            supabase["anon_key"],
            supabase["service_role_key"],
            platform["super_admin_email"],
        )
    except (KeyError, TypeError, StreamlitSecretNotFoundError) as exc:
        raise PlatformConfigurationError(
            "Configure [supabase] url, anon_key, service_role_key, and "
            "[platform] super_admin_email in Streamlit secrets before starting."
        ) from exc

    if not all(isinstance(value, str) and value.strip() for value in values):
        raise PlatformConfigurationError(
            "Supabase URL, anon key, service-role key, and super-admin email "
            "must be non-empty strings."
        )

    supabase_url = values[0].strip().rstrip("/")
    parsed = urlsplit(supabase_url)
    if parsed.scheme != "https" or not parsed.netloc:
        raise PlatformConfigurationError("The Supabase project URL must use HTTPS.")

    placeholders = {
        "https://your-project-id.supabase.co",
        "your-supabase-anon-key",
        "server-side-service-role-key",
        "owner@example.com",
    }
    configured = {
        supabase_url,
        values[1].strip(),
        values[2].strip(),
        values[3].strip().lower(),
    }
    if configured & placeholders:
        raise PlatformConfigurationError(
            "Replace all example credentials in Streamlit secrets before starting."
        )
    if "@" not in values[3] or values[3].strip().startswith("@"):
        raise PlatformConfigurationError("super_admin_email must be a valid email address.")

    return PlatformConfig(
        supabase_url=supabase_url,
        supabase_anon_key=values[1].strip(),
        supabase_service_role_key=values[2].strip(),
        super_admin_email=values[3].strip().lower(),
    )
