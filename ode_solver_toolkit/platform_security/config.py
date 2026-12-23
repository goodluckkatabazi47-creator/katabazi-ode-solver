from dataclasses import dataclass
from urllib.parse import urlsplit

from streamlit.errors import StreamlitSecretNotFoundError


class PlatformConfigurationError(RuntimeError):
    """Raised when a required production credential is not configured."""


@dataclass(frozen=True)
class PlatformConfig:
    supabase_url: str
    supabase_service_role_key: str
    super_admin_email: str


def load_platform_config(secrets):
    try:
        auth = secrets["auth"]
        supabase = secrets["supabase"]
        platform = secrets["platform"]
        auth_values = {}
        for key in (
            "redirect_uri",
            "cookie_secret",
            "client_id",
            "client_secret",
            "server_metadata_url",
        ):
            if not isinstance(auth[key], str) or not auth[key].strip():
                raise KeyError(key)
            auth_values[key] = auth[key].strip()
        values = (
            supabase["url"],
            supabase["service_role_key"],
            platform["super_admin_email"],
        )
    except (KeyError, TypeError, StreamlitSecretNotFoundError) as exc:
        raise PlatformConfigurationError(
            "Configure Google [auth], [supabase] url/service_role_key, and "
            "[platform] super_admin_email in Streamlit secrets before starting."
        ) from exc

    if not all(isinstance(value, str) and value.strip() for value in values):
        raise PlatformConfigurationError(
            "Supabase URL, service-role key, and super-admin email must be non-empty strings."
        )
    supabase_url = values[0].strip().rstrip("/")
    if urlsplit(supabase_url).scheme != "https" or not urlsplit(supabase_url).netloc:
        raise PlatformConfigurationError("The Supabase project URL must use HTTPS.")
    if (
        len(auth_values["cookie_secret"]) < 32
        or auth_values["cookie_secret"].lower().startswith("replace-with")
    ):
        raise PlatformConfigurationError(
            "The Streamlit cookie_secret must be a non-example random value "
            "of at least 32 characters."
        )
    redirect = urlsplit(auth_values["redirect_uri"])
    local_http = redirect.scheme == "http" and redirect.hostname in {
        "localhost",
        "127.0.0.1",
    }
    if (
        not redirect.netloc
        or redirect.path.rstrip("/") != "/oauth2callback"
        or (redirect.scheme != "https" and not local_http)
    ):
        raise PlatformConfigurationError(
            "redirect_uri must use HTTPS and end in /oauth2callback "
            "(HTTP is allowed only for localhost development)."
        )
    if (
        auth_values["server_metadata_url"]
        != "https://accounts.google.com/.well-known/openid-configuration"
    ):
        raise PlatformConfigurationError(
            "server_metadata_url must point to Google's OpenID Connect discovery document."
        )
    placeholders = {
        "google-oauth-client-id",
        "google-oauth-client-secret",
        "replace-with-a-long-random-secret",
        "https://your-project-id.supabase.co",
        "server-side-service-role-key",
        "owner@example.com",
    }
    configured = {
        auth_values["client_id"],
        auth_values["client_secret"],
        supabase_url,
        values[1].strip(),
        values[2].strip().lower(),
    }
    if configured & placeholders:
        raise PlatformConfigurationError(
            "Replace all example credentials in Streamlit secrets before starting."
        )
    if "@" not in values[2]:
        raise PlatformConfigurationError("super_admin_email must be a valid email address.")
    return PlatformConfig(
        supabase_url=supabase_url,
        supabase_service_role_key=values[1].strip(),
        super_admin_email=values[2].strip().lower(),
    )
