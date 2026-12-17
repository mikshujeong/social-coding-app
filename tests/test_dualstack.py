"""Unit tests for the dual-stack public IP feature (app/features/dualstack.py)."""
import unittest
from unittest.mock import patch

from app.config import Settings
from app.features import dualstack


class DualStackTests(unittest.TestCase):
    @patch("app.features.dualstack.ip_api.get_json")
    def test_ipv4_only_network(self, mock_get_json):
        mock_get_json.side_effect = [{"ip": "203.177.1.10"}, {"ip": "203.177.1.10"}]
        self.assertEqual(dualstack.get_public_ips(Settings()), {"ipv4": "203.177.1.10", "ipv6": None})

    @patch("app.features.dualstack.ip_api.get_json")
    def test_dual_stack_network(self, mock_get_json):
        mock_get_json.side_effect = [{"ip": "203.177.1.10"}, {"ip": "2001:db8::42"}]
        result = dualstack.get_public_ips(Settings())
        self.assertEqual(result["ipv6"], "2001:db8::42")

    @patch("app.features.dualstack.ip_api.get_json")
    def test_calls_both_ipify_endpoints_over_https(self, mock_get_json):
        mock_get_json.side_effect = [{"ip": "1.2.3.4"}, {"ip": "1.2.3.4"}]
        dualstack.get_public_ips(Settings())
        urls = [call.args[0] for call in mock_get_json.call_args_list]
        self.assertEqual(len(urls), 2)
        self.assertTrue(all(u.startswith("https://") for u in urls))


if __name__ == "__main__":
    unittest.main()
