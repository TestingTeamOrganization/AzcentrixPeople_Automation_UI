# WS-SPRINT CI readiness check

As of 2026-12-02. Prepared by: saranraj (Azcentrix UI automation).

This check ran on AED-ERD-032, not on WS-SPRINT. The results cover this machine only.

## Checklist results

Four of seven items pass or partly pass on this machine. Python 3.12 is missing, which blocks the agent setup.

| # | Item | Result | Evidence |
| --- | --- | --- | --- |
| 1 | Python 3.12, Git, OpenSSH | Fail for Python | Git 2.55.0 and OpenSSH 9.5p2 present. Only Python 3.15.2 found; `py -3.12` finds nothing. |
| 2 | Chrome and Microsoft Edge | Pass | Both installed under Program Files. |
| 3 | Playwright browsers | Pass locally | `playwright==1.65.0` installed in `.venv`; Chromium 158.0.8127.18 launches headless. Chromium, Firefox and WebKit are in the Playwright cache. Not yet verified on the Jenkins agent. |
| 4 | Jenkins agent account permissions | Open | Cannot be checked from this machine. |
| 5 | WS-SPRINT stays available | Open | This check ran on AED-ERD-032, not WS-SPRINT. |
| 6 | Test and dev URLs reachable | Not tested | No request was sent to either URL. |
| 7 | .env, test command, report paths | Partly | `.env` exists locally and is git-ignored; its contents were not read. Command uses `--junitxml=reports\junit.xml`. No HTML report path is set (see below). |

HTML report gap: `pytest.ini` sets `--self-contained-html` but no `--html=<path>`, so no HTML file is written. The Jenkinsfile archives `reports/**`, so the HTML report will be missing unless `--html=reports\report.html` is added.

## Jenkinsfile readiness

Not ready for the first run. The file is well structured but unverified and uncommitted.

- [ ] Commit `Jenkinsfile` and `docs/JENKINS_SETUP.md`. Both are untracked on branch `saran_Ui`.
- [ ] Confirm the repository path. `GIT_URL` points to `TestingTeamOrganization/AzcentrixPeople_Automation_UI`, but `origin` is `software665/AzcentrixPeople_Automation_UI`.
- [ ] Install Python 3.12 on the Jenkins Windows agent. Stage 3 runs `py -3.12 -m venv`, which fails without it.
- [ ] Create the two Jenkins credentials: `github-ssh-key` and `azcentrix-env-file`.
- [ ] Add an HTML report path. Without `--html=reports\report.html` the archived `reports/**` holds only the JUnit XML.
- [ ] Run one smoke build with the `ENVIRONMENT=testing`, `MARKER=smoke`, `BROWSER=chrome` defaults before any full run.

The structure is sound: `disableConcurrentBuilds`, `.env` deleted in `post { always }`, and JUnit results published on every run.

## Open items before credentials

DevOps needs to confirm these on WS-SPRINT itself. This machine cannot answer them.

| # | Owner | Item | Status |
| --- | --- | --- | --- |
| 1 | DevOps | Install Python 3.12 on the Jenkins agent | Open |
| 2 | DevOps | Confirm WS-SPRINT is the labelled `windows` agent and stays on during scheduled runs | Open |
| 3 | DevOps | Confirm the Jenkins agent account can run Python, pytest and Playwright | Open |
| 4 | DevOps | Confirm test and dev URLs are reachable from WS-SPRINT | Open |
| 5 | Team | Confirm the GitHub org path in `GIT_URL` | Open |
| 6 | Team | Commit the Jenkinsfile and add the HTML report path | Open |

Hold the credential setup until items 1 to 3 are closed.
