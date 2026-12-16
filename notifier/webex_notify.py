"""Announce Jenkins build results to a Webex Teams space.

Run by the Jenkinsfile `post` block after every build:

    python3 -m notifier.webex_notify --status success --junit reports/junit.xml

It works out WHO pushed the change and WHAT feature it was (from the git
commit and, if GITHUB_REPO is set, the GitHub REST API), counts the unit
tests from the JUnit report, and posts a Markdown message through the Webex
REST API (POST https://webexapis.com/v1/messages).

Standard library only, so the announcement still goes out even when the
build failed before `pip install` finished.

Environment variables
    WEBEX_BOT_TOKEN   Webex bot access token (Jenkins credential)
    WEBEX_ROOM_ID     target Webex space ID      (Jenkins credential)
    GITHUB_REPO       optional "owner/repo" to look up the GitHub login and PR
    BUILD_NUMBER, BUILD_URL, GIT_BRANCH, BRANCH_NAME, JOB_NAME  set by Jenkins
"""
import argparse
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from pathlib import Path

WEBEX_MESSAGES_URL = "https://webexapis.com/v1/messages"
GITHUB_API_URL = "https://api.github.com"
TEAM_FILE = Path(__file__).resolve().parent.parent / "team.json"

# Conventional Commits: "feat(batch): add CSV export"
COMMIT_RE = re.compile(
    r"^(?P<type>feat|fix|docs|style|refactor|perf|test|build|ci|chore|revert)"
    r"(?:\((?P<scope>[^)]+)\))?!?:\s*(?P<desc>.+)$",
    re.IGNORECASE,
)
MERGE_PR_RE = re.compile(r"^Merge pull request #(?P<pr>\d+) from (?P<branch>\S+)")
SQUASH_PR_RE = re.compile(r"\s*\(#(?P<pr>\d+)\)\s*$")


@dataclass
class CommitInfo:
    sha: str
    author_name: str
    author_email: str
    subject: str
    pr_number: str = ""
    github_login: str = ""
    extra: dict = field(default_factory=dict)


# ----------------------------------------------------------------- git ----
def _git(*args, cwd=".") -> str:
    return subprocess.run(
        ["git", *args], cwd=cwd, check=True, capture_output=True, text=True
    ).stdout.strip()


def get_commit_info(cwd=".") -> CommitInfo:
    """Describe HEAD. For a GitHub merge commit, credit the PR's author, not the merger."""
    parents = _git("rev-list", "--parents", "-n", "1", "HEAD", cwd=cwd).split()
    head_subject = _git("log", "-1", "--pretty=%s", "HEAD", cwd=cwd)
    target = "HEAD"
    pr_number = ""
    subject = head_subject

    merge = MERGE_PR_RE.match(head_subject)
    if len(parents) > 2:  # merge commit: parents[0] is HEAD itself
        target = "HEAD^2"
        body = _git("log", "-1", "--pretty=%b", "HEAD", cwd=cwd).strip()
        subject = body.splitlines()[0] if body else _git("log", "-1", "--pretty=%s", target, cwd=cwd)
        if merge:
            pr_number = merge.group("pr")

    squash = SQUASH_PR_RE.search(subject)
    if squash:
        pr_number = pr_number or squash.group("pr")
        subject = SQUASH_PR_RE.sub("", subject)

    name, email = _git("log", "-1", "--pretty=%an%x1f%ae", target, cwd=cwd).split("\x1f")
    sha = _git("rev-parse", "--short", "HEAD", cwd=cwd)
    return CommitInfo(sha=sha, author_name=name, author_email=email, subject=subject, pr_number=pr_number)


def parse_commit_subject(subject: str) -> dict:
    """Split a Conventional Commit subject into type / scope / description."""
    match = COMMIT_RE.match(subject.strip())
    if not match:
        return {"type": "update", "scope": "", "description": subject.strip()}
    return {
        "type": match.group("type").lower(),
        "scope": match.group("scope") or "",
        "description": match.group("desc").strip(),
    }


# ----------------------------------------------------------------- team ---
def load_team(path=TEAM_FILE) -> dict:
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"team": "", "members": []}


def find_member(commit: CommitInfo, team: dict) -> dict:
    """Match the commit author to a team member by GitHub login, email, then name."""
    members = team.get("members", [])
    login = commit.github_login.lower()
    email = commit.author_email.lower()
    name = commit.author_name.lower()
    for member in members:
        if login and member.get("github", "").lower() == login:
            return member
    for member in members:
        if email and email in [e.lower() for e in member.get("emails", [])]:
            return member
    for member in members:
        aliases = [member.get("name", "")] + member.get("aliases", [])
        if name and any(name == a.lower() for a in aliases if a):
            return member
    return {"name": commit.author_name, "role": "Contributor"}


# --------------------------------------------------------------- junit ----
def parse_junit(path) -> dict:
    """Return test counts from a pytest/JUnit XML report (zeros if missing)."""
    counts = {"tests": 0, "failures": 0, "errors": 0, "skipped": 0}
    try:
        root = ET.parse(path).getroot()
    except (OSError, ET.ParseError):
        return counts
    suites = [root] if root.tag == "testsuite" else root.findall("testsuite")
    for suite in suites:
        for key in counts:
            counts[key] += int(suite.get(key, 0) or 0)
    counts["passed"] = counts["tests"] - counts["failures"] - counts["errors"] - counts["skipped"]
    return counts


# --------------------------------------------------------------- HTTP -----
def http_json(method: str, url: str, headers=None, payload=None, timeout=10) -> dict:
    """Minimal HTTPS JSON client (stdlib). Raises RuntimeError on failure."""
    if not url.startswith("https://"):
        raise ValueError("HTTPS required")
    data = json.dumps(payload).encode() if payload is not None else None
    request = urllib.request.Request(url, data=data, method=method, headers=headers or {})
    if data is not None:
        request.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            body = response.read().decode() or "{}"
            return json.loads(body)
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode(errors="replace")[:300]
        raise RuntimeError(f"{method} {url} -> HTTP {exc.code}: {detail}") from exc
    except (urllib.error.URLError, TimeoutError) as exc:
        raise RuntimeError(f"{method} {url} failed: {exc}") from exc


def enrich_from_github(commit: CommitInfo, repo: str, full_sha: str, token: str = "") -> None:
    """Fill in the GitHub login (and PR number) of the person who WROTE the change.

    If the commit came from a pull request, the PR's author is credited - never the
    commit author of a merge commit, who is just whoever clicked "Merge".
    Best effort: on any error the git author name/email is used instead.
    """
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "codehuddle-notifier"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    base = f"{GITHUB_API_URL}/repos/{repo}"
    try:
        if not commit.pr_number:
            pulls = http_json("GET", f"{base}/commits/{full_sha}/pulls", headers)
            if isinstance(pulls, list) and pulls:
                commit.pr_number = str(pulls[0].get("number", ""))
        if commit.pr_number:
            pull = http_json("GET", f"{base}/pulls/{commit.pr_number}", headers)
            login = (pull.get("user") or {}).get("login", "")
        else:
            data = http_json("GET", f"{base}/commits/{full_sha}", headers)
            login = (data.get("author") or {}).get("login", "")
        commit.github_login = login or commit.github_login
    except (RuntimeError, ValueError, AttributeError) as exc:
        print(f"[notifier] GitHub lookup skipped: {exc}", file=sys.stderr)


def send_webex_message(token: str, room_id: str, markdown: str) -> dict:
    headers = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
    return http_json("POST", WEBEX_MESSAGES_URL, headers, {"roomId": room_id, "markdown": markdown})


# ------------------------------------------------------------- message ----
def is_main_branch(branch: str) -> bool:
    return branch in ("main", "origin/main") or branch.endswith("/main")


def build_message(status, commit, member, tests, build_number="", build_url="", branch="main", repo="") -> str:
    """Compose the Markdown announcement posted to the Webex space."""
    parsed = parse_commit_subject(commit.subject)
    who = f"**{member['name']}**"
    role = member.get("role", "")
    who_line = f"{who} ({role})" if role else who
    feature = parsed["description"]
    scope = f" `{parsed['scope']}`" if parsed["scope"] else ""
    test_line = (
        f"{tests.get('passed', 0)}/{tests['tests']} unit tests passed" if tests.get("tests") else "no test report"
    )
    build = f"[Build #{build_number}]({build_url})" if build_url else f"Build #{build_number or '?'}"
    pr = ""
    if commit.pr_number:
        pr = f" · [PR #{commit.pr_number}](https://github.com/{repo}/pull/{commit.pr_number})" if repo \
            else f" · PR #{commit.pr_number}"
    footer = f"{build} · commit `{commit.sha}`{pr} · branch `{branch}`"

    if status == "success" and is_main_branch(branch) and parsed["type"] == "feat":
        lines = [
            "🚀 **New feature deployed to `main`!**",
            f"{who_line} successfully deployed a new working feature:{scope} **{feature}**",
            f"✅ {test_line}",
        ]
    elif status == "success" and is_main_branch(branch):
        verb = {"fix": "shipped a fix", "test": "added tests", "docs": "updated the docs",
                "ci": "updated the pipeline", "refactor": "refactored code"}.get(parsed["type"], "deployed an update")
        lines = [f"✅ {who_line} {verb} on `main`:{scope} {feature}", f"✅ {test_line}"]
    elif status == "success":
        lines = [f"🧪 {who_line} passed CI on branch `{branch}`:{scope} {feature}",
                 f"✅ {test_line} · ready for code review / merge"]
    else:
        failed = tests.get("failures", 0) + tests.get("errors", 0)
        if tests.get("tests"):
            detail = f"{failed} of {tests['tests']} unit tests failed"
        else:
            detail = "build stopped before tests finished"
        lines = [
            f"🔴 **Build {status.upper()}** - change by {who_line} was **not** deployed",
            f"Commit:{scope} {feature}",
            f"❌ {detail}. Please check the console log and push a fix.",
        ]
    return "\n\n".join(lines + [footer])


# ---------------------------------------------------------------- main ----
def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Post a Jenkins build result to Webex Teams")
    parser.add_argument("--status", required=True, choices=("success", "failure", "unstable", "aborted"))
    parser.add_argument("--junit", default="reports/junit.xml")
    parser.add_argument("--team", default=str(TEAM_FILE))
    parser.add_argument("--dry-run", action="store_true", help="print the message instead of posting it")
    args = parser.parse_args(argv)

    env = os.environ
    commit = get_commit_info()
    repo = env.get("GITHUB_REPO", "")
    if repo:
        enrich_from_github(commit, repo, _git("rev-parse", "HEAD"), env.get("GITHUB_TOKEN", ""))

    member = find_member(commit, load_team(args.team))
    branch = env.get("BRANCH_NAME") or env.get("GIT_BRANCH") or _git("rev-parse", "--abbrev-ref", "HEAD")
    message = build_message(
        args.status, commit, member, parse_junit(args.junit),
        build_number=env.get("BUILD_NUMBER", ""), build_url=env.get("BUILD_URL", ""),
        branch=branch, repo=repo,
    )

    token, room = env.get("WEBEX_BOT_TOKEN"), env.get("WEBEX_ROOM_ID")
    if args.dry_run or not (token and room):
        if not args.dry_run:
            print("[notifier] WEBEX_BOT_TOKEN / WEBEX_ROOM_ID not set - printing instead", file=sys.stderr)
        print(message)
        return 0
    try:
        sent = send_webex_message(token, room, message)
    except RuntimeError as exc:
        print(f"[notifier] Webex post failed: {exc}", file=sys.stderr)
        return 1
    print(f"[notifier] Posted to Webex (message id {sent.get('id', '?')})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
