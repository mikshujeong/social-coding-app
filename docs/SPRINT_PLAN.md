# Sprint plan and product backlog

**Product goal:** a collaborative workflow where team members push feature enhancements of a basic REST API script to GitHub. Jenkins tests every push, and Webex announces which member successfully deployed a new working feature to `main`.

**Cadence:** two short sprints plus a hardening sprint. Daily stand-ups run asynchronously in the Webex space (yesterday / today / blockers). Sprint planning and review happen over Webex meetings. The Recorder keeps the minutes. The backlog lives on a **GitHub Projects** Kanban board (To do → In progress → In review → Done).

> Fill in the actual dates and update the status column as you go. The Recorder's log is evidence for the report and the video.

## Product backlog

| ID | User story | Owner | Sprint | Points | Status |
|---|---|---|---|---|---|
| PB-01 | As a team, we need a GitHub repo with a protected `main`, a PR template, and a Kanban board | Ablaza | 1 | 1 | To do |
| PB-02 | As a user, I can geolocate an IP over HTTPS and see the JSON fields in a table (`lookup`) | Ablaza | 1 | 3 | To do |
| PB-03 | As a developer, I can add a feature by dropping one file into `app/features/` (plug-in loader, `features` command) | Chong | 1 | 3 | To do |
| PB-04 | As QA, I have mocked unit tests for the base script so CI never calls real APIs | Lee | 1 | 3 | To do |
| PB-05 | As the team, every push runs Jenkins (install → lint → test → smoke → deploy) | Madrid | 1 | 5 | To do |
| PB-06 | As the team, Webex announces who deployed which feature, with test counts and a build link | Madrid | 1 | 5 | To do |
| PB-07 | As a user, I can see my public IPv4 **and** IPv6 (`myip`) | Madrid | 2 | 2 | To do |
| PB-08 | As a user, I can look up many IPs/hostnames and export them to CSV (`batch`) | Lee | 2 | 3 | To do |
| PB-09 | As a user, I can measure the distance between two IP locations in km or miles (`distance`) | Ablaza | 2 | 2 | To do |
| PB-10 | As a network engineer, I can read a router's hostname and interfaces over NETCONF (`device`) | Chong | 2 | 5 | To do |
| PB-11 | As a reviewer, the notifier credits the PR author on merge commits and links the PR (GitHub REST API) | Madrid | 1 | 3 | To do |
| PB-12 | Demo runbook, architecture diagram, final README check, report and video | All (Lee commits) | 3 | 2 | To do |
| *Backlog* | Webex bot that accepts commands (`/lookup 8.8.8.8`) in the space | | future | 5 | Backlog |
| *Backlog* | NETCONF `edit-config` (for example, set an interface description) with rollback | | future | 8 | Backlog |
| *Backlog* | Run the pipeline on every PR branch with GitHub status checks (multibranch) | | future | 3 | Backlog |
| *Backlog* | Cache lookups to save API quota | | future | 2 | Backlog |

## Rollout order (so the Git history is authentic)

Each member commits **their own** files from **their own** GitHub account. This produces real proof of collaboration: commit authors, PRs, reviews, and Webex announcements. Every file in the repo has exactly one owner below.

**Rules for every pull request**

- Start each branch from the latest `main` (`git checkout main && git pull` first).
- The **PR title** must follow Conventional Commits (`feat(batch): add CSV export for batch lookups`). The PR title becomes the Webex announcement.
- Merge with GitHub's default **"Create a merge commit"** button, not "Rebase and merge".
- Merge **one PR at a time**. Wait for its Jenkins build and Webex message before merging the next one, or Jenkins may build two merges together and announce only the last.

**Sprint 1 (base + pipeline) - merge in this order**

| Step | Member | Branch | Files | Reviewer |
|---|---|---|---|---|
| 1 | Ablaza | (first push to `main`, before protection is on) | `app/__init__.py`, `app/config.py`, `app/errors.py`, `app/ip_api.py`, `app/display.py`, `requirements.txt`, `setup.cfg`, `.gitignore`, `.env.example`, `README.md`, `LICENSE`, `.github/pull_request_template.md`, `docs/CONTRIBUTING.md`, `docs/SPRINT_PLAN.md` | - |
| 2 | Chong | `feature/plugin-loader` | `app/main.py`, `app/features/__init__.py` | Lee |
| 3 | Lee | `test/base-suite` | `tests/__init__.py`, `tests/helpers.py`, `tests/test_ip_api.py`, `tests/test_main.py` | Chong |
| 4 | Madrid | `ci/jenkins-webex` | `Jenkinsfile`, `jenkins/Dockerfile`, `jenkins/docker-compose.yml`, `notifier/__init__.py`, `notifier/webex_notify.py`, `tests/test_webex_notify.py`, `team.json` | Ablaza |

After step 1, Ablaza adds the other three as collaborators and turns on branch protection for `main` (require a pull request, 1 approval). Step 4 must merge **after** step 3, because the pipeline lints and runs the `tests/` folder. After step 4, Madrid sets up Jenkins, the credentials, ngrok and the webhook (README, "CI/CD setup"), then clicks **Build Now** once.

**Sprint 2 (one feature each; each merge triggers a Webex announcement)**

| Member | Branch | PR title | Files | Reviewer |
|---|---|---|---|---|
| Madrid | `feature/dualstack` | `feat(myip): detect public IPv4 and IPv6` | `app/features/dualstack.py`, `tests/test_dualstack.py` | Lee |
| Lee | `feature/batch-lookup` | `feat(batch): add batch lookup with CSV export` | `app/features/batch.py`, `tests/test_batch.py` | Ablaza |
| Ablaza | `feature/ip-distance` | `feat(distance): measure distance between two IPs` | `app/features/distance.py`, `tests/test_distance.py` | Chong |
| Chong | `feature/netconf-device` | `feat(device): read router hostname and interfaces via NETCONF` | `app/features/netconf_device.py`, `tests/test_netconf_device.py` | Madrid |

**Sprint 3 (docs + demo)**

| Member | Branch | Files | Reviewer |
|---|---|---|---|
| Lee | `docs/demo-runbook` | `docs/DEMO_RUNBOOK.md`, `docs/architecture.png` | Ablaza |

Then record the video. During it, do the live feature push and the deliberately failing build described in `docs/DEMO_RUNBOOK.md`.

## Sprint log (Recorder)

| Date | Event | Notes / decisions / blockers |
|---|---|---|
| | Sprint 1 planning | |
| | Stand-up | |
| | Merge conflict | file, cause, how it was resolved |
| | Sprint 1 review & retro | |
