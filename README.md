# CodeHuddle: "Social Coding" Collaboration App

**IT26210 System Integration and Architecture (DEVASC), Alternative Assessment, Topic #10**
Team **Ethicalm Hackers** · 4ITB

CodeHuddle is a social coding workflow built around a basic **Python REST API script**. Each team member pushes feature enhancements to GitHub. Every push goes through a **Jenkins CI/CD pipeline** that lints and unit-tests the code. When a feature passes and lands on `main`, the pipeline uses the **Webex Teams REST API** to announce **which team member deployed which working feature**.

```
🚀 New feature deployed to `main`!
Christamyr M. Lee (Recorder & QA/Testing Engineer) successfully deployed a new working feature: `batch` add CSV export
✅ 61/61 unit tests passed
Build #14 · commit 7493632 · PR #4 · branch origin/main
```

---

## Features

| Command | What it does | Technology | Built by |
|---|---|---|---|
| `lookup [ip]` | Geolocates an IPv4/IPv6 address, or your own public IP | REST API `ipapi.co` over HTTPS, JSON | Team (Sprint 1 base) |
| `features` | Lists installed feature plug-ins and who built each one | Plug-in loader | Team (Sprint 1 base) |
| `myip [--geo]` | Detects your public IPv4 **and** IPv6 address | REST API `ipify` (v4 + v64 endpoints) | Michael Josh M. Madrid |
| `batch ... [--csv]` | Looks up many IPs/hostnames, shows a colored table, exports to CSV | REST + DNS + `rich` | Christamyr M. Lee |
| `distance A B [--units km\|mi]` | Calculates the great-circle distance between two IP locations | REST + haversine formula | Mikaelah Chelzie F. Ablaza |
| `device [--host]` | Reads a router's hostname and interfaces | **NETCONF** (`ncclient`), YANG: `Cisco-IOS-XE-native`, `ietf-interfaces` | Luis Kyle Chong |
| CI/CD notifier | Posts build results to Webex and credits the PR author | Jenkins, Webex REST API, GitHub REST API | Michael Josh M. Madrid |

## Architecture

```mermaid
flowchart LR
    subgraph Devs["Team members (feature branches)"]
        A[Ablaza]
        B[Chong]
        C[Lee]
        D[Madrid]
    end
    Devs -- "git push / Pull Request" --> GH[(GitHub repo<br/>main protected)]
    GH -- "webhook (push)" --> J[Jenkins pipeline]
    J --> S1[Install deps] --> S2[flake8 lint] --> S3[Python unit tests<br/>pytest + JUnit] --> S4[Smoke test] --> S5{main branch?}
    S5 -- yes --> S6[Deploy: build artifact]
    S6 --> N[notifier/webex_notify.py]
    S5 -- no --> N
    N -- "GET commit/PR author<br/>HTTPS" --> GHAPI[GitHub REST API]
    N -- "POST /v1/messages<br/>HTTPS + Bearer token" --> WX[Webex Teams space]

    subgraph App["CodeHuddle CLI (python -m app.main)"]
        CLI[main.py + plug-in loader] --> IP[ip_api.py]
        CLI --> F[features/*.py]
    end
    IP -- "HTTPS JSON" --> IPAPI[ipapi.co / ipify]
    F -- "NETCONF over SSH :830" --> R[Cisco IOS XE router<br/>CSR1000v]
```

**Plug-in design:** the CLI finds every module in `app/features/` automatically. A team member adds a feature by adding **one new file** plus its test file. Because no shared file has to be edited, parallel feature branches rarely conflict.

## Project structure

```
app/
  main.py              CLI entry point + automatic plug-in discovery
  ip_api.py            Base REST API script (ipapi.co, HTTPS-only, JSON parsing)
  config.py            Settings from environment / .env (no secrets in git)
  display.py, errors.py
  features/            One file per team member's feature
    dualstack.py  batch.py  distance.py  netconf_device.py
notifier/
  webex_notify.py      Jenkins -> Webex announcer (standard library only)
tests/                 Python unit tests (unittest, run with pytest), all APIs mocked
Jenkinsfile            CI/CD pipeline definition
jenkins/               Dockerfile + docker-compose for a local Jenkins with Python
team.json              Members, roles, GitHub usernames (used to credit deployers)
docs/                  Contributing guide, sprint plan, live demo runbook
```

## Quick start

```bash
git clone https://github.com/mikshujeong/social-coding-app.git
cd codehuddle
python3 -m venv .venv && source .venv/bin/activate     # Windows: python -m venv .venv  then  .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                                   # Windows: copy .env.example .env ; set NETCONF_PASSWORD for `device`

python -m app.main lookup 8.8.8.8
python -m app.main myip --geo
python -m app.main batch 8.8.8.8 1.1.1.1 google.com --csv results.csv
python -m app.main distance 8.8.8.8 1.1.1.1 --units mi
python -m app.main device                              # needs the CSR1000v VM running
python -m app.main features

python -m pytest                                       # run the unit tests
```

## CI/CD setup (Jenkins + Webex)

You need Docker Desktop, a free ngrok account, and a Webex account. One person (the DevOps member) does this on their laptop. That laptop must be on, with Jenkins and ngrok running, whenever the team merges or records the demo.

**Before opening the `ci/jenkins-webex` pull request**

1. **Fill in `team.json`.** For each member, replace `CHANGE-ME-*` with their real GitHub username. Add the email they commit with (`git config user.email`) to `emails`.
2. **Set the repo name in the `Jenkinsfile`.** Change `GITHUB_REPO = 'CHANGE-ME-owner/codehuddle'` to the real `owner/repo`.

**After that PR is merged**

3. **Create the Webex bot.** Sign in at developer.webex.com, go to *My Webex Apps*, then *Create a New App*, then *Create a Bot*. Copy the **bot access token** right away, because it is shown only once.
4. **Create the Webex space and add the bot.** In the Webex app, create a space (e.g. "Ethicalm Hackers - CodeHuddle"), add all four members, and add the bot by its bot username (`...@webex.bot`).
5. **Get the space's `roomId`.** Run this with the bot token and copy the `id` of your space:
   ```bash
   curl -H "Authorization: Bearer <BOT_TOKEN>" https://webexapis.com/v1/rooms
   ```
   On Windows PowerShell, use `curl.exe` with the same arguments. You can also use the *Try it* panel on the "List Rooms" page at developer.webex.com.
6. **Start Jenkins.** Run `docker compose -f jenkins/docker-compose.yml up -d --build`, then open http://localhost:8080. Unlock it with the password from `docker exec codehuddle-jenkins cat /var/jenkins_home/secrets/initialAdminPassword`, choose *Install suggested plugins*, and create an admin user.
7. **Add two credentials.** Go to *Manage Jenkins*, then *Credentials*, then *System*, then *Global credentials*, then *Add Credentials*. Add two items of kind *Secret text*, with IDs typed **exactly** as shown:
   - ID `webex-bot-token`, secret = the bot token
   - ID `webex-room-id`, secret = the roomId
8. **Create the job.** Click *New Item*, name it `codehuddle`, and choose *Pipeline*. Under *Triggers*, tick *GitHub hook trigger for GITScm polling*. Under *Pipeline*, choose *Pipeline script from SCM*: SCM *Git*, the repo's HTTPS URL, branch `*/main`, script path `Jenkinsfile`. Save.
9. **Click Build Now once.** The first run registers the triggers in the `Jenkinsfile` and should post a "✅ ... updated the pipeline" message in Webex. If no message appears, read the build's *Console Output*.
10. **Expose Jenkins to GitHub.** Install ngrok, then run `ngrok config add-authtoken <your-token>` once. In the ngrok dashboard, open *Domains* and copy your free static domain. Run `ngrok http --url=<your-domain>.ngrok-free.app 8080` (older versions use `--domain=`) and leave it running. The static domain never changes, so the webhook only has to be set once.
11. **Add the GitHub webhook (repo owner only).** Only the repo owner can open *Settings*, so the DevOps member sends the URL to the owner. The owner goes to *Settings*, then *Webhooks*, then *Add webhook*. Set the payload URL to `https://<your-domain>.ngrok-free.app/github-webhook/` (keep the final slash), the content type to `application/json`, and choose *Just the push event*. A green check under *Recent Deliveries* means it works. If GitHub can't reach Jenkins, the `pollSCM` trigger still checks GitHub every ~2 minutes.

Test the announcement locally without posting anything:

```bash
python -m pytest --junitxml=reports/junit.xml
python -m notifier.webex_notify --status success --dry-run
```

## Team and Scrum roles

| Member | Scrum / technical role | Main contribution |
|---|---|---|
| Mikaelah Chelzie F. Ablaza | Scrum Leader · API Integration Specialist | Base REST script (`ip_api.py`), `distance` feature, sprint planning |
| Luis Kyle Chong | Lead Python Developer · Network Automation | CLI plug-in loader (`main.py`), `device` NETCONF feature |
| Christamyr M. Lee | Recorder · QA/Testing Engineer | Unit test strategy and suite, `batch` feature, meeting minutes |
| Michael Josh M. Madrid | DevOps · Webex Integration | `Jenkinsfile`, Jenkins Docker setup, Webex notifier, `myip` feature |

See [docs/CONTRIBUTING.md](docs/CONTRIBUTING.md) for the branching strategy and [docs/SPRINT_PLAN.md](docs/SPRINT_PLAN.md) for the backlog.

## Limitations

- The IP geolocation APIs are free tiers, so requests are rate-limited. `batch` waits 1 s between calls by default.
- The NETCONF feature is read-only. It targets the DEVASC lab CSR1000v (IOS XE) and does not change the configuration.
- `hostkey_verify=False` and a local Jenkins exposed through ngrok are fine for a lab but not for production.
- Deployment means a versioned build artifact archived in Jenkins. There is no cloud hosting.

## License

MIT. Educational project for IT26210.
