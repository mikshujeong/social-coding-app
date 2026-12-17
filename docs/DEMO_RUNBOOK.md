# Live demo runbook (video, Part 4)

The rubric gives top marks only for **undeniable proof**: a live GitHub commit triggering Jenkins, and the result appearing in Webex. Record the demo as **one continuous take** with the system clock visible. Don't cut the moment between the push and the Webex message. Rehearse once before recording.

## Before recording (Jenkins runs in the DEVASC VM)

- [ ] Jenkins is running (`docker start codehuddle-jenkins` in the DEVASC VM) and the last build is green
- [ ] ngrok is running on the static domain, and the repo owner confirms a green check under *Settings → Webhooks → Recent Deliveries*
- [ ] The Webex space is open, with the bot in it
- [ ] No live router: `device` is shown with `--help`, its clean NETCONF error, and its mocked tests
- [ ] Lee has `feature/batch-asn` ready **locally** but **not pushed** (see step 2)
- [ ] Screen layout: GitHub | Jenkins | Webex | terminal. Terminal font at least 16 pt

## Demo flow (~3-4 minutes)

**1. The app works** (any member, terminal):

```bash
python -m app.main lookup 8.8.8.8
python -m app.main myip --geo
python -m app.main batch 8.8.8.8 1.1.1.1 google.com
python -m app.main distance 8.8.8.8 1.1.1.1 --units km
python -m app.main device --help     # Chong: no live router; then run it without --help to show the clean error
python -m app.main features          # shows who built what
```

**2. Live feature push, end to end.** Lee prepares this change before recording and pushes it on camera. It adds an ASN column to the batch table.

In `app/features/batch.py`:

```python
COLUMNS = ("target", "ip", "city", "country_name", "org", "asn", "status")          # add "asn"
...
    for col in ("Target", "IP", "City", "Country", "Organization", "ASN", "Status"):  # add "ASN"
...
            str(row.get("org") or "-"),
            str(row.get("asn") or "-"),                                               # add this line
```

In `tests/test_batch.py`, inside `class BatchLookupTests`:

```python
    def test_asn_column_is_kept(self):
        rows = batch.batch_lookup(["8.8.8.8"], delay=0, lookup=fake_lookup)
        self.assertEqual(rows[0]["asn"], "AS15169")
```

On camera:

```bash
git checkout main && git pull
git checkout -b feature/batch-asn
# (changes already made)
python -m pytest -q                       # 62 passed
git add app/features/batch.py tests/test_batch.py
git commit -m "feat(batch): show ASN column in batch results"
git push -u origin feature/batch-asn
```

Open the PR with the title `feat(batch): show ASN column in batch results`. Ablaza approves it and merges it with **Create a merge commit**.

**3. Jenkins (Madrid):** show the build starting by itself from the webhook. Open it to show the stages, then *Test Result* (62 tests).

**4. Webex (Madrid):** show the 🚀 message naming **Christamyr M. Lee** (not Ablaza, who clicked Merge), the feature, "62/62 unit tests passed", and the build and PR links. Run `python -m app.main batch 8.8.8.8 1.1.1.1` to show the new ASN column.

**5. Optional: a failure is caught.** `main` is protected, so this also goes through a PR. Open `test: demo failing build`, which changes `distance.convert(100, "km"), 100` to `101` in `tests/test_distance.py`. Approve and merge it. Jenkins goes red and Webex shows 🔴 *not deployed*. Then click **Revert** on that PR and merge the revert; the next build goes green. If time is short, record this before the main take and show the Webex history instead.

**6. Code glimpse** (each member shows their own snippet; see the member guide):

- Ablaza: `lookup_ip()` and `get_json()`: HTTPS GET, JSON parsing, error handling (`app/ip_api.py`)
- Chong: `fetch_device_info()` and `parse_interfaces()`: NETCONF `get_config` with YANG filters, `xmltodict` (`app/features/netconf_device.py`)
- Lee: a mocked test with `@patch("app.ip_api.requests.get")` (`tests/test_ip_api.py`) and `batch_lookup()` (`app/features/batch.py`)
- Madrid: `get_commit_info()` + `enrich_from_github()` crediting the PR author, and `send_webex_message()` (`notifier/webex_notify.py`)

## If something breaks live

- **ipapi.co rate-limited (HTTP 429):** wait 60 s, or demo with fewer targets. The app prints a friendly error instead of crashing, which is worth pointing out.
- **Webhook didn't fire:** check that ngrok is still running on the static domain. Otherwise click *Build Now*, or wait for `pollSCM` (about 2 min) and say it's the fallback.
- **VM unreachable:** show `python -m pytest tests/test_netconf_device.py -v` passing with the mocked NETCONF reply, then explain.
- **Wrong person credited:** `team.json` is missing that member's GitHub username, or `GITHUB_REPO` in the `Jenkinsfile` is still `CHANGE-ME`.
