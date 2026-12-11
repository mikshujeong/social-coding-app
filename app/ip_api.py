"""Base REST API script: IP geolocation over HTTPS.

Sprint 1 deliverable. Uses two public REST APIs:
  * ipapi.co  - GET https://ipapi.co/<ip>/json/  -> location of an IPv4/IPv6 address
  * ipify     - GET https://api.ipify.org?format=json -> caller's public IP
Both return JSON, which is parsed into a plain Python dict.
"""
import ipaddress

import requests

from app.config import Settings, require_https
from app.errors import IPLookupError

# Fields we keep from the ipapi.co JSON response (it returns many more).
FIELDS = (
    "ip",
    "version",
    "city",
    "region",
    "country_name",
    "country_code",
    "postal",
    "latitude",
    "longitude",
    "timezone",
    "utc_offset",
    "asn",
    "org",
)


def validate_ip(value: str) -> str:
    """Return the normalised IP string, or raise IPLookupError if invalid."""
    try:
        return str(ipaddress.ip_address(value.strip()))
    except ValueError as exc:
        raise IPLookupError(f"'{value}' is not a valid IPv4 or IPv6 address") from exc


def get_json(url: str, settings: Settings) -> dict:
    """GET a URL over HTTPS and return the decoded JSON body."""
    require_https(url)
    try:
        response = requests.get(
            url,
            timeout=settings.http_timeout,
            headers={"User-Agent": settings.user_agent, "Accept": "application/json"},
        )
    except requests.RequestException as exc:
        raise IPLookupError(f"Network error calling {url}: {exc}") from exc

    if response.status_code == 429:
        raise IPLookupError("Rate limit reached on the IP API - wait a minute and retry")
    if response.status_code != 200:
        raise IPLookupError(f"{url} returned HTTP {response.status_code}")
    try:
        return response.json()
    except ValueError as exc:
        raise IPLookupError(f"{url} did not return valid JSON") from exc


def lookup_ip(ip: str = None, settings: Settings = None) -> dict:
    """Geolocate an IP address. With no IP, ipapi.co geolocates the caller."""
    settings = settings or Settings.from_env()
    if ip:
        url = f"{settings.ipapi_base_url}/{validate_ip(ip)}/json/"
    else:
        url = f"{settings.ipapi_base_url}/json/"

    data = get_json(url, settings)
    if data.get("error"):
        reason = data.get("reason") or data.get("message") or "unknown error"
        raise IPLookupError(f"IP API error: {reason}")
    return {field: data.get(field) for field in FIELDS}
