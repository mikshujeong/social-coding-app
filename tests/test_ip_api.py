"""Unit tests for the base REST API script (app/ip_api.py)."""
import unittest
from unittest.mock import patch

import requests

from app import ip_api
from app.config import Settings, require_https
from app.errors import IPLookupError
from tests.helpers import SAMPLE_GOOGLE, fake_response


class ValidateIPTests(unittest.TestCase):
    def test_accepts_ipv4(self):
        self.assertEqual(ip_api.validate_ip(" 8.8.8.8 "), "8.8.8.8")

    def test_accepts_and_normalises_ipv6(self):
        self.assertEqual(ip_api.validate_ip("2001:4860:4860:0:0:0:0:8888"), "2001:4860:4860::8888")

    def test_rejects_garbage(self):
        with self.assertRaises(IPLookupError):
            ip_api.validate_ip("999.1.1.1")


class LookupIPTests(unittest.TestCase):
    @patch("app.ip_api.requests.get")
    def test_success_parses_json_fields(self, mock_get):
        mock_get.return_value = fake_response(payload=SAMPLE_GOOGLE)
        data = ip_api.lookup_ip("8.8.8.8", Settings())

        called_url = mock_get.call_args.args[0]
        self.assertEqual(called_url, "https://ipapi.co/8.8.8.8/json/")
        self.assertEqual(data["city"], "Mountain View")
        self.assertEqual(data["org"], "GOOGLE")
        self.assertNotIn("currency", data)  # only whitelisted fields are kept

    @patch("app.ip_api.requests.get")
    def test_no_ip_geolocates_caller(self, mock_get):
        mock_get.return_value = fake_response(payload=SAMPLE_GOOGLE)
        ip_api.lookup_ip(None, Settings())
        self.assertEqual(mock_get.call_args.args[0], "https://ipapi.co/json/")

    @patch("app.ip_api.requests.get")
    def test_sends_user_agent_and_timeout(self, mock_get):
        mock_get.return_value = fake_response(payload=SAMPLE_GOOGLE)
        ip_api.lookup_ip("8.8.8.8", Settings())
        kwargs = mock_get.call_args.kwargs
        self.assertIn("User-Agent", kwargs["headers"])
        self.assertEqual(kwargs["timeout"], 10.0)

    @patch("app.ip_api.requests.get")
    def test_api_error_body_raises(self, mock_get):
        mock_get.return_value = fake_response(payload={"error": True, "reason": "Reserved IP Address"})
        with self.assertRaisesRegex(IPLookupError, "Reserved IP Address"):
            ip_api.lookup_ip("10.0.0.1", Settings())

    @patch("app.ip_api.requests.get")
    def test_rate_limit_raises_friendly_error(self, mock_get):
        mock_get.return_value = fake_response(status=429)
        with self.assertRaisesRegex(IPLookupError, "Rate limit"):
            ip_api.lookup_ip("8.8.8.8", Settings())

    @patch("app.ip_api.requests.get")
    def test_http_error_raises(self, mock_get):
        mock_get.return_value = fake_response(status=503)
        with self.assertRaisesRegex(IPLookupError, "503"):
            ip_api.lookup_ip("8.8.8.8", Settings())

    @patch("app.ip_api.requests.get")
    def test_network_error_raises(self, mock_get):
        mock_get.side_effect = requests.ConnectionError("down")
        with self.assertRaisesRegex(IPLookupError, "Network error"):
            ip_api.lookup_ip("8.8.8.8", Settings())

    @patch("app.ip_api.requests.get")
    def test_invalid_json_raises(self, mock_get):
        mock_get.return_value = fake_response(bad_json=True)
        with self.assertRaisesRegex(IPLookupError, "valid JSON"):
            ip_api.lookup_ip("8.8.8.8", Settings())


class HttpsTests(unittest.TestCase):
    def test_plain_http_is_refused(self):
        with self.assertRaises(ValueError):
            require_https("http://ipapi.co/json/")

    def test_https_is_allowed(self):
        self.assertEqual(require_https("https://ipapi.co/json/"), "https://ipapi.co/json/")


if __name__ == "__main__":
    unittest.main()
