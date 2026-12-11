"""Runtime settings, read from environment variables (or a local .env file).

Nothing secret is hard-coded: tokens and device passwords come from the
environment so they never end up in the GitHub repository.
"""
import os
from dataclasses import dataclass

try:  # python-dotenv is optional at runtime
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:  # pragma: no cover
    pass


@dataclass(frozen=True)
class Settings:
    ipapi_base_url: str = "https://ipapi.co"
    ipify_v4_url: str = "https://api.ipify.org?format=json"
    ipify_v64_url: str = "https://api64.ipify.org?format=json"
    http_timeout: float = 10.0
    user_agent: str = "codehuddle/1.0 (IT26210 DEVASC project)"
    netconf_host: str = "192.168.56.101"
    netconf_port: int = 830
    netconf_user: str = "cisco"
    netconf_password: str = ""

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            ipapi_base_url=os.getenv("IPAPI_BASE_URL", cls.ipapi_base_url).rstrip("/"),
            http_timeout=float(os.getenv("HTTP_TIMEOUT", cls.http_timeout)),
            netconf_host=os.getenv("NETCONF_HOST", cls.netconf_host),
            netconf_port=int(os.getenv("NETCONF_PORT", cls.netconf_port)),
            netconf_user=os.getenv("NETCONF_USER", cls.netconf_user),
            netconf_password=os.getenv("NETCONF_PASSWORD", cls.netconf_password),
        )


def require_https(url: str) -> str:
    """Refuse to call any API over plain HTTP."""
    if not url.lower().startswith("https://"):
        raise ValueError(f"Insecure URL refused (HTTPS required): {url}")
    return url
