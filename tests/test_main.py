"""Unit tests for the CLI and plug-in loader (app/main.py)."""
import io
import json
import os
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

import app.features as features_pkg
from app import main
from app.errors import IPLookupError
from tests.helpers import SAMPLE_GOOGLE


class PluginLoaderTests(unittest.TestCase):
    def test_every_feature_file_is_discovered(self):
        folder = os.path.dirname(features_pkg.__file__)
        files = {f[:-3] for f in os.listdir(folder) if f.endswith(".py") and not f.startswith("_")}
        loaded = {m.__name__.rsplit(".", 1)[-1] for m in main.load_features()}
        self.assertEqual(files, loaded)

    def test_every_feature_has_required_metadata(self):
        for module in main.load_features():
            for key in ("command", "title", "author"):
                self.assertTrue(module.FEATURE.get(key), f"{module.__name__} missing {key}")

    def test_feature_commands_are_unique(self):
        commands = [m.FEATURE["command"] for m in main.load_features()]
        self.assertEqual(len(commands), len(set(commands)))

    def test_parser_has_base_and_feature_commands(self):
        parser = main.build_parser()
        args = parser.parse_args(["lookup", "1.1.1.1"])
        self.assertEqual(args.ip, "1.1.1.1")
        for module in main.load_features():
            command = module.FEATURE["command"]
            self.assertIn(command, parser._subparsers._group_actions[0].choices)


class CommandTests(unittest.TestCase):
    @patch("app.main.ip_api.lookup_ip", return_value=dict(SAMPLE_GOOGLE))
    def test_lookup_json_output(self, _mock):
        buffer = io.StringIO()
        with redirect_stdout(buffer):
            code = main.main(["lookup", "8.8.8.8", "--json"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(buffer.getvalue())["city"], "Mountain View")

    @patch("app.main.ip_api.lookup_ip", side_effect=IPLookupError("boom"))
    def test_errors_return_exit_code_1(self, _mock):
        self.assertEqual(main.main(["lookup", "8.8.8.8"]), 1)

    def test_features_command_runs(self):
        self.assertEqual(main.main(["features"]), 0)


if __name__ == "__main__":
    unittest.main()
