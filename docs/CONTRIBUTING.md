# Contributing: our social coding workflow

## Branching strategy (GitHub Flow)

- `main` is always deployable. It is **protected**: no direct pushes, every change needs a Pull Request and at least **1 approving review**. Run the tests locally before asking for review; Jenkins re-tests every merge into `main`.
- Work happens on short-lived branches named after the backlog item:
  - `feature/<name>`, for example `feature/batch-lookup`
  - `fix/<name>`, for example `fix/ipapi-rate-limit`
  - `docs/<name>`, `ci/<name>`, `test/<name>`
- One backlog item means one branch and one Pull Request.

## Commit messages (Conventional Commits)

The Webex announcer reads these, so the format matters:

```
feat(batch): add CSV export for batch lookups
fix(ip_api): show a friendly message on HTTP 429
test(netconf): cover single-interface replies
docs: add Jenkins setup steps to README
ci: archive build artifact on main
```

A `feat` change that passes on `main` is announced as **"successfully deployed a new working feature"**. A `fix` is announced as "shipped a fix", and so on.

**The PR title must use the same format.** When a PR is merged with GitHub's default *Create a merge commit* button, the notifier reads the PR title (not your individual commits) to name the feature, and credits the PR's author, not the person who clicked Merge. Don't use *Rebase and merge*.

## Day-to-day flow

```bash
git checkout main && git pull
git checkout -b feature/my-feature
# ...code + tests...
python -m pytest && flake8 app notifier tests
git add app/features/my_feature.py tests/test_my_feature.py
git commit -m "feat(my_feature): short description"
git push -u origin feature/my-feature
# open a Pull Request on GitHub with a Conventional Commits title, request your reviewer
# after approval: Scrum Leader merges with "Create a merge commit", one PR at a time
```

## Code review checklist

- [ ] Tests added or updated, and `python -m pytest` passes locally
- [ ] `flake8` is clean
- [ ] No secrets, tokens, or passwords in the diff (use `.env`)
- [ ] All APIs are called over **HTTPS** with a timeout
- [ ] Errors raise `AppError` subclasses (no raw tracebacks shown to users)
- [ ] The feature file has a `FEATURE` dict with the correct author

## Resolving merge conflicts

Conflicts usually happen in shared files (`requirements.txt`, `README.md`, `team.json`).

```bash
git checkout feature/my-feature
git fetch origin
git merge origin/main          # or: git rebase origin/main
# edit the files with <<<<<<< ======= >>>>>>> markers and keep both sides' intent
git add <file> && git commit   # (rebase: git rebase --continue)
python -m pytest               # re-test before pushing
git push
```

Write down every conflict and how it was resolved in the sprint log (Recorder). It goes into the final report.
