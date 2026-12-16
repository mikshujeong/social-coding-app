"""Unit tests for the Jenkins -> Webex notifier (notifier/webex_notify.py)."""
import os
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from notifier import webex_notify as wn

TEAM = {
    "team": "Ethicalm Hackers",
    "members": [
        {"name": "Luis Kyle Chong", "role": "Lead Python Developer", "github": "kylechong",
         "emails": ["kyle@example.com"], "aliases": ["Kyle Chong"]},
        {"name": "Christamyr M. Lee", "role": "QA Engineer", "github": "tamlee", "emails": []},
    ],
}

JUNIT = """<?xml version="1.0" encoding="utf-8"?>
<testsuites><testsuite name="pytest" errors="0" failures="1" skipped="1" tests="20"></testsuite></testsuites>"""


def commit(subject="feat(batch): add CSV export", name="Kyle Chong", email="kyle@example.com", login=""):
    return wn.CommitInfo(sha="abc1234", author_name=name, author_email=email, subject=subject, github_login=login)


class CommitParsingTests(unittest.TestCase):
    def test_conventional_feat_with_scope(self):
        self.assertEqual(
            wn.parse_commit_subject("feat(batch): add CSV export"),
            {"type": "feat", "scope": "batch", "description": "add CSV export"},
        )

    def test_non_conventional_subject(self):
        self.assertEqual(wn.parse_commit_subject("updated stuff")["type"], "update")


class TeamMatchingTests(unittest.TestCase):
    def test_match_by_github_login(self):
        self.assertEqual(wn.find_member(commit(email="x@y.z", name="?", login="tamlee"), TEAM)["name"],
                         "Christamyr M. Lee")

    def test_match_by_email(self):
        self.assertEqual(wn.find_member(commit(name="kc"), TEAM)["role"], "Lead Python Developer")

    def test_match_by_alias_name(self):
        self.assertEqual(wn.find_member(commit(email=""), TEAM)["name"], "Luis Kyle Chong")

    def test_unknown_author_falls_back_to_git_name(self):
        member = wn.find_member(commit(name="Guest Dev", email="g@x.com"), TEAM)
        self.assertEqual(member, {"name": "Guest Dev", "role": "Contributor"})


class JunitTests(unittest.TestCase):
    def test_counts(self):
        with tempfile.NamedTemporaryFile("w", suffix=".xml", delete=False) as handle:
            handle.write(JUNIT)
        try:
            counts = wn.parse_junit(handle.name)
        finally:
            os.unlink(handle.name)
        self.assertEqual((counts["tests"], counts["failures"], counts["passed"]), (20, 1, 18))

    def test_missing_report_gives_zeros(self):
        self.assertEqual(wn.parse_junit("/no/such/file.xml")["tests"], 0)


class MessageTests(unittest.TestCase):
    member = TEAM["members"][0]
    tests = {"tests": 20, "passed": 20, "failures": 0, "errors": 0, "skipped": 0}

    def test_feature_deployed_to_main(self):
        msg = wn.build_message("success", commit(), self.member, self.tests, "14", "http://j/14", "origin/main")
        self.assertIn("New feature deployed to `main`", msg)
        self.assertIn("**Luis Kyle Chong**", msg)
        self.assertIn("add CSV export", msg)
        self.assertIn("20/20 unit tests passed", msg)
        self.assertIn("[Build #14](http://j/14)", msg)

    def test_fix_on_main(self):
        msg = wn.build_message("success", commit("fix: handle 429"), self.member, self.tests, branch="main")
        self.assertIn("shipped a fix", msg)
        self.assertNotIn("New feature", msg)

    def test_feature_branch_is_not_called_deployed(self):
        msg = wn.build_message("success", commit(), self.member, self.tests, branch="feature/batch")
        self.assertIn("passed CI on branch `feature/batch`", msg)
        self.assertNotIn("deployed", msg)

    def test_failure_message(self):
        failed = {"tests": 20, "passed": 18, "failures": 2, "errors": 0, "skipped": 0}
        msg = wn.build_message("failure", commit(), self.member, failed, "15")
        self.assertIn("Build FAILURE", msg)
        self.assertIn("2 of 20 unit tests failed", msg)
        self.assertIn("**not** deployed", msg)

    def test_pr_link_when_repo_known(self):
        c = commit()
        c.pr_number = "7"
        msg = wn.build_message("success", c, self.member, self.tests, branch="main", repo="team/codehuddle")
        self.assertIn("[PR #7](https://github.com/team/codehuddle/pull/7)", msg)


class WebexApiTests(unittest.TestCase):
    @patch("notifier.webex_notify.http_json", return_value={"id": "MSG1"})
    def test_send_posts_markdown_with_bearer_token(self, mock_http):
        wn.send_webex_message("TOKEN", "ROOM", "hello")
        method, url, headers, payload = mock_http.call_args.args
        self.assertEqual((method, url), ("POST", "https://webexapis.com/v1/messages"))
        self.assertEqual(headers["Authorization"], "Bearer TOKEN")
        self.assertEqual(payload, {"roomId": "ROOM", "markdown": "hello"})

    def test_http_json_refuses_plain_http(self):
        with self.assertRaises(ValueError):
            wn.http_json("GET", "http://webexapis.com/v1/messages")

    @patch("notifier.webex_notify.http_json")
    def test_github_enrichment_finds_pr_and_its_author(self, mock_http):
        mock_http.side_effect = [[{"number": 9}], {"number": 9, "user": {"login": "kylechong"}}]
        c = commit()
        wn.enrich_from_github(c, "team/codehuddle", "abc1234full")
        self.assertEqual((c.github_login, c.pr_number), ("kylechong", "9"))
        self.assertTrue(mock_http.call_args_list[1].args[1].endswith("/repos/team/codehuddle/pulls/9"))

    @patch("notifier.webex_notify.http_json")
    def test_merge_commit_credits_pr_author_not_merger(self, mock_http):
        # The merge commit itself belongs to the merger; the PR belongs to the author.
        mock_http.side_effect = [{"number": 12, "user": {"login": "tamlee"}}]
        c = commit(name="Scrum Leader", email="lead@example.com")
        c.pr_number = "12"  # already known from "Merge pull request #12 ..."
        wn.enrich_from_github(c, "team/codehuddle", "mergesha")
        self.assertEqual(c.github_login, "tamlee")
        self.assertEqual(wn.find_member(c, TEAM)["name"], "Christamyr M. Lee")

    @patch("notifier.webex_notify.http_json")
    def test_direct_push_uses_commit_author_login(self, mock_http):
        mock_http.side_effect = [[], {"author": {"login": "kylechong"}}]
        c = commit()
        wn.enrich_from_github(c, "team/codehuddle", "abc")
        self.assertEqual((c.github_login, c.pr_number), ("kylechong", ""))

    @patch("notifier.webex_notify.http_json", side_effect=RuntimeError("rate limited"))
    def test_github_failure_is_not_fatal(self, _mock):
        c = commit()
        wn.enrich_from_github(c, "team/codehuddle", "abc")
        self.assertEqual(c.github_login, "")


class GitIntegrationTests(unittest.TestCase):
    """Builds a throw-away git repo to check how authors are credited."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = self.tmp.name
        self.git("init", "-q")
        self.git("symbolic-ref", "HEAD", "refs/heads/main")  # works on old Git (no "init -b")
        self.commit_as("Scrum Leader", "lead@example.com", "base.txt", "feat: base REST script")

    def tearDown(self):
        self.tmp.cleanup()

    def git(self, *args, env=None):
        full_env = {**os.environ, "GIT_CONFIG_NOSYSTEM": "1", "HOME": self.dir, **(env or {})}
        subprocess.run(["git", *args], cwd=self.dir, check=True, capture_output=True, env=full_env)

    def commit_as(self, name, email, filename, message):
        with open(os.path.join(self.dir, filename), "w") as handle:
            handle.write(message)
        who = {"GIT_AUTHOR_NAME": name, "GIT_AUTHOR_EMAIL": email,
               "GIT_COMMITTER_NAME": name, "GIT_COMMITTER_EMAIL": email}
        self.git("add", filename, env=who)
        self.git("commit", "-q", "-m", message, env=who)

    def test_direct_commit(self):
        info = wn.get_commit_info(self.dir)
        self.assertEqual((info.author_name, info.subject), ("Scrum Leader", "feat: base REST script"))

    def test_squash_merge_strips_pr_number(self):
        self.commit_as("Kyle Chong", "kyle@example.com", "b.txt", "feat(batch): add CSV export (#12)")
        info = wn.get_commit_info(self.dir)
        self.assertEqual((info.subject, info.pr_number), ("feat(batch): add CSV export", "12"))

    def test_merge_commit_credits_pr_author_not_merger(self):
        self.git("checkout", "-q", "-b", "feature/batch")
        self.commit_as("Kyle Chong", "kyle@example.com", "b.txt", "feat(batch): add CSV export")
        self.git("checkout", "-q", "main")
        merger = {"GIT_AUTHOR_NAME": "Scrum Leader", "GIT_AUTHOR_EMAIL": "lead@example.com",
                  "GIT_COMMITTER_NAME": "Scrum Leader", "GIT_COMMITTER_EMAIL": "lead@example.com"}
        self.git("merge", "-q", "--no-ff", "feature/batch",
                 "-m", "Merge pull request #12 from kylechong/feature/batch",
                 "-m", "feat(batch): add CSV export", env=merger)
        info = wn.get_commit_info(self.dir)
        self.assertEqual(info.author_name, "Kyle Chong")
        self.assertEqual(info.subject, "feat(batch): add CSV export")
        self.assertEqual(info.pr_number, "12")


if __name__ == "__main__":
    unittest.main()
