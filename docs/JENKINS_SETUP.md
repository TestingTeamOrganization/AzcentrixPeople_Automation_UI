# Jenkins setup - Azcentrix People UI Automation

The pipeline is defined in the `Jenkinsfile` at the root of the repository. This guide covers the one-time setup, then how to run it.

## 1. One-time setup (DevOps)

### 1a. Windows agent
The Jenkins agent must:
- have the label **`windows`** (or change `agent { label ... }` in the Jenkinsfile),
- have **Python 3.12** installed (the `py` launcher must work),
- have **Git** and **OpenSSH client** installed,
- have Google Chrome and Microsoft Edge installed (needed for `chrome` and `edge` browsers).

### 1b. Credential 1 - GitHub SSH key (ID: `github-ssh-key`)
1. Generate a key pair on the agent or any machine: `ssh-keygen -t ed25519 -C "jenkins-azcentrix"`
2. Add the **public** key (`.pub`) to the GitHub repository: *Settings → Deploy keys* (read-only is enough).
3. In Jenkins: *Manage Jenkins → Credentials → Add Credentials*
   - Kind: **SSH Username with private key**
   - ID: `github-ssh-key`
   - Username: `git`
   - Private key: paste the **private** key
4. Make sure the agent trusts GitHub's host key (`ssh -T git@github.com` succeeds once on the agent).

### 1c. Credential 2 - `.env` file (ID: `azcentrix-env-file`)
1. In Jenkins: *Manage Jenkins → Credentials → Add Credentials*
   - Kind: **Secret file**
   - ID: `azcentrix-env-file`
   - File: upload the team's `.env` file (copy of `.env.example` with real values)
2. The file is copied into the workspace only during the build and deleted at the end. It is never printed in the log.
3. To change logins or URLs later, upload a new file to this same credential. No pipeline change is needed.

### 1d. Create the pipeline job
1. *New Item → name `Azcentrix-UI-Tests` → Pipeline → OK*
2. *Pipeline → Definition: Pipeline script from SCM*
   - SCM: **Git**
   - Repository URL: `git@github.com:TestingTeamOrganization/AzcentrixPeople_Automation_UI.git`
   - Credentials: `github-ssh-key`
   - Branch: `*/main`
   - Script Path: `Jenkinsfile`
3. Save. Run **Build with Parameters** once so Jenkins reads the choice parameters.

Auto-trigger: the job polls GitHub every 5 minutes and starts a build when new code is pushed. For instant triggers, add a GitHub webhook (*repo Settings → Webhooks → `https://<jenkins>/github-webhook/`*) and the GitHub plugin.

### Plugins needed
- Pipeline, Git, SSH Agent / Credentials Binding (usually installed already)
- JUnit (test results and trend graph)

## 2. Running the tests (QA / DevOps)

Click **Build with Parameters** and choose:

| Parameter | Choices | Default | Meaning |
|---|---|---|---|
| `ENVIRONMENT` | `testing`, `dev` | `testing` | Server to test against |
| `MARKER` | `smoke`, `regression`, `all` | `smoke` | Test tag: smoke = quick critical checks, regression = full suite, all = every test |
| `BROWSER` | `chrome`, `edge`, `firefox`, `webkit` | `chrome` | Browser to run in |
| `PARALLEL` | `no`, `auto` | `no` | `auto` runs tests in parallel; use only when the tests are marked safe |
| `BRANCH` | any branch name | `main` | Git branch to test |

Test tags are set in the test code with `@pytest.mark.smoke`, `@pytest.mark.regression` and `@pytest.mark.parallel`.

## 3. Reading the results

On the build page:
- **Test Result** - pass/fail table and trend graph (from JUnit).
- **Build Artifacts** - `reports/` folder. Download and open the `.html` report (self-contained, works offline).
- **Console Output** - full log. Use the stage names `1.` to `4.` to see where a failure happened.

## 4. Troubleshooting

| Symptom | Likely cause and fix |
|---|---|
| `Permission denied (publickey)` at checkout | Deploy key missing on GitHub, or wrong key in `github-ssh-key`. |
| `Credentials 'azcentrix-env-file' not found` | Secret file credential has a different ID. Must be exactly `azcentrix-env-file`. |
| `Missing values in .env: ...` | The uploaded `.env` is missing a key. Compare with `.env.example`. |
| `py` is not recognized | Python 3.12 not installed on the agent, or the launcher is not on PATH. |
| Browser fails to launch (`chrome`/`edge`) | Chrome or Edge not installed on the agent. Use `firefox` or `webkit` instead. |
| Build never starts on push | Check *Scan Repository Log*; polling runs every 5 minutes. |

## 5. Notes for the QA team
- Tell DevOps if you need a new test tag, a new browser, or a different environment name. Each one is a small change to the `choice(...)` lists in the `Jenkinsfile`.
- Test logins are read from the `.env` file in the Jenkins credential only. Do not commit `.env` to Git.
- Only one build runs at a time, so the test logins are not used by two runs at once.
