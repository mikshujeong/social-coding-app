"""Shared test helpers: fake HTTP responses so tests never hit the real APIs."""
from unittest.mock import MagicMock

SAMPLE_GOOGLE = {
    "ip": "8.8.8.8",
    "version": "IPv4",
    "city": "Mountain View",
    "region": "California",
    "country_name": "United States",
    "country_code": "US",
    "postal": "94043",
    "latitude": 37.42301,
    "longitude": -122.083352,
    "timezone": "America/Los_Angeles",
    "utc_offset": "-0800",
    "asn": "AS15169",
    "org": "GOOGLE",
    "currency": "USD",
}


def fake_response(status=200, payload=None, bad_json=False):
    response = MagicMock()
    response.status_code = status
    if bad_json:
        response.json.side_effect = ValueError("no json")
    else:
        response.json.return_value = payload if payload is not None else {}
    return response
