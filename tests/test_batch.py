"""Unit tests for the batch lookup feature (app/features/batch.py)."""
import csv
import os
import socket
import tempfile
import unittest
from unittest.mock import patch

from app.errors import IPLookupError
from app.features import batch
from tests.helpers import SAMPLE_GOOGLE


def fake_lookup(ip):
    if ip == "10.0.0.1":
        raise IPLookupError("Reserved IP Address")
    return dict(SAMPLE_GOOGLE, ip=ip)


class ResolveTests(unittest.TestCase):
    def test_ip_passes_through(self):
        self.assertEqual(batch.resolve_target("8.8.8.8"), "8.8.8.8")

    @patch("app.features.batch.socket.getaddrinfo")
    def test_hostname_is_resolved(self, mock_dns):
        mock_dns.return_value = [(2, 1, 6, "", ("142.250.66.78", 0))]
        self.assertEqual(batch.resolve_target("google.com"), "142.250.66.78")

    @patch("app.features.batch.socket.getaddrinfo", side_effect=socket.gaierror)
    def test_unresolvable_hostname_raises(self, _mock):
        with self.assertRaises(IPLookupError):
            batch.resolve_target("no-such-host.invalid")


class BatchLookupTests(unittest.TestCase):
    def test_mixed_results_keep_going_after_errors(self):
        rows = batch.batch_lookup(["8.8.8.8", "10.0.0.1", "1.1.1.1"], delay=0, lookup=fake_lookup)
        self.assertEqual([r["status"] for r in rows][0], "ok")
        self.assertTrue(rows[1]["status"].startswith("error"))
        self.assertEqual(rows[2]["ip"], "1.1.1.1")

    def test_csv_export_and_read_targets(self):
        rows = batch.batch_lookup(["8.8.8.8"], delay=0, lookup=fake_lookup)
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "out.csv")
            batch.export_csv(rows, out)
            with open(out, encoding="utf-8") as handle:
                records = list(csv.DictReader(handle))
            self.assertEqual(records[0]["city"], "Mountain View")
            self.assertEqual(list(records[0].keys()), list(batch.COLUMNS))

            targets = os.path.join(tmp, "targets.txt")
            with open(targets, "w", encoding="utf-8") as handle:
                handle.write("# comment\n8.8.8.8\n\n1.1.1.1\n")
            self.assertEqual(batch.read_targets(targets), ["8.8.8.8", "1.1.1.1"])

    def test_asn_column_is_kept(self):
        rows = batch.batch_lookup(["8.8.8.8"], delay=0, lookup=fake_lookup)
        self.assertEqual(rows[0]["asn"], "AS15169")


if __name__ == "__main__":
    unittest.main()
