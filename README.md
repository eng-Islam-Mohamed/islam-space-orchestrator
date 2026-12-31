# Islam Space Orchestrator

**Seven AI agents review your code, repair it and check the result. Nothing is written to your folder until you say yes.** It runs in the terminal and in the browser.

[![Verify](https://github.com/eng-Islam-Mohamed/islam-space-orchestrator/actions/workflows/ci.yml/badge.svg)](https://github.com/eng-Islam-Mohamed/islam-space-orchestrator/actions/workflows/ci.yml)
[![PyPI](https://img.shields.io/pypi/v/islam-space-orchestrator)](https://pypi.org/project/islam-space-orchestrator/)

**[Read the documentation](https://eng-islam-mohamed.github.io/islam-space-orchestrator/)** · [العربية](https://eng-islam-mohamed.github.io/islam-space-orchestrator/ar/) · [Français](https://eng-islam-mohamed.github.io/islam-space-orchestrator/fr/)

## Results

| Test | Result |
|---|---|
| A small shop with 19 planted bugs, two runs | All 19 found, 18 and 19 fixed. Its own tests: from 1 of 13 to 12 and 13 of 13 |
| 112 planted errors in 19 languages | 111 fixed |
| Repaired files in 25 languages and formats, built and run | 25 of 25 right, 0 of 25 before the repair |
| Cost of one run of the shop | $0.003, less than two minutes |

![A repair before it is saved: the old lines are red, the new lines are green](https://raw.githubusercontent.com/eng-Islam-Mohamed/islam-space-orchestrator/main/website/src/assets/shots/changes.jpg)

## How the tests improved it

| Problem | Change | Before | After |
|---|---|---|---|
| The agent that repairs saw only the start of each review | It gets every line, and what the last agent still finds goes back to it | 6 of 11 behaviours right | 11 of 11 |
| It forgot files when 14 of them were faulty | It repairs at most 6 files at a time | 8 of 14 files right | 13 of 14 |

We planted these errors ourselves, so this is not an independent exam. The [evals](https://github.com/eng-Islam-Mohamed/islam-space-orchestrator/tree/main/evals) hold the code, the repairs, the limits, and a script that counts the results again for free: `python evals/run.py`.

## Install

One command installs the app and opens it. Python is not needed first. On Windows, in PowerShell or the Command Prompt:

```sh
powershell -ExecutionPolicy ByPass -c "irm https://eng-islam-mohamed.github.io/islam-space-orchestrator/install.ps1 | iex"
```

On Linux or macOS:

```sh
curl -LsSf https://eng-islam-mohamed.github.io/islam-space-orchestrator/install.sh | sh
```

The next time, type `islam start`. With Python 3.12 to 3.15, `python -m pip install --upgrade islam-space-orchestrator` works too.

## How it works

1. Four agents read the project at the same time. Each one looks for something else: logic mistakes, security holes, slow code, unhealthy dependencies.
2. A fifth agent repairs what they found, and a sixth one writes tests.
3. The app itself, not an AI, checks the code before and after. With Docker, it also runs the tests in a closed container.
4. The last agent judges the result. What it still finds goes back to the repair, up to two times.
5. You read every changed line and decide. A saved repair can be undone.

It reads about 70 languages. Without AI, a free check with fixed rules works on your computer. Read more about [the agents](https://eng-islam-mohamed.github.io/islam-space-orchestrator/how-it-works/agents/), [what is sent to the AI](https://eng-islam-mohamed.github.io/islam-space-orchestrator/how-it-works/privacy/) and [the limits](https://eng-islam-mohamed.github.io/islam-space-orchestrator/reference/limits/).

This independent edition grew out of a school team project. The original team repository and its history remain separate.

## Engineering Studio 0.8.1

Link a local folder, preview changes, apply them with explicit approval and roll them back from the CLI, terminal or web dashboard. See the [workspace guide](https://github.com/eng-Islam-Mohamed/islam-space-orchestrator/blob/v0.8.1/docs/direct-workspace-editing.md).

Studio includes a shared pipeline compiler, bounded local review workers, impact search, decisions, an isolated operator UI, and approved missions. See [Arabic manual](docs/manual.ar.md), [architecture](docs/architecture.md) and [limits](docs/access-contract.md). The VS Code extension in extensions/vscode is packaged separately.

```sh
python -m pip install .
islam space orchestrator run --all --dry-run
islam space orchestrator run --repo ./examples/shop --pipeline examples/focused-review.json
islam space orchestrator projects
islam space orchestrator --web
```

Start the private panel with `islam admin web` only on an authorized operator device. The pairing code expires after 15 minutes. The previous shared database stays in the original directory. Sign in again after upgrading to select your profile. Separate local operating-system accounts are required for confidentiality on shared machines. Hosted access is optional. The notifications recipe is a standalone Python template. Hosted limits include monthly and lifetime quotas, expiry, session disconnect and registered devices. Use `islam admin policy --help` for the CLI equivalent.

### AI planning and implementation

Leave the mission duration blank or omit `--seconds` to run without an overall deadline. The client polls a private background job and retries transient poll failures without resubmitting source. Closing the client does not cancel an already submitted job. The gateway temporarily queues the payload and authorization credential until pickup and retains results for about 30–40 minutes. Network, account, sandbox and service availability constraints still apply.

Large projects are reviewed in priority order: files with local warnings, then widely imported files, then entry points. Each review agent sends at most 12 batches by default; set `ISLAM_REVIEW_BATCHES=0` to review every file, or another number to change the cap. Repair, tests and the judge work only on the files the reviews named and the files the repair changed. A review batch that returns an incomplete reply is recorded as a gap and the remaining batches continue.

Opt in with a user token. Hosted runs send eligible source files in paid batches. Large files are split into fragments. Independent reviews can overlap. Each batch and at most one retry per incomplete edit batch count toward the account budget. Set --calls on a mission to add a request ceiling. Approving its plan permits additional calls within the same UTC day. Review each proposed output and the reported cost before approving. Use a disposable copy, trusted preloaded Docker images and a working Docker engine for `--full`. A syntax check alone does not verify runtime behavior.

```sh
islam space orchestrator login
islam space orchestrator run --repo ./my-project --workflow review
islam space orchestrator projects
islam space orchestrator mission PROJECT_ID --action create --recipe autonomous --model --full --goal "Implement a shipping total and add tests/test_shipping.py using unittest"
islam space orchestrator mission PROJECT_ID --action approve --key MISSION_ID
islam space orchestrator patch RUN_ID
islam space orchestrator apply RUN_ID
islam space orchestrator rollback RUN_ID
```

In the desktop web dashboard choose **Build a feature**, describe it and press **Make a plan**. Review the plan before approving the run. Applying the result changes the stored snapshot only. The application never publishes changes on its own.

## Install the published branch with Python 3.12 to 3.15 and Git

```sh
pipx install git+https://github.com/eng-Islam-Mohamed/islam-space-orchestrator.git
islam space orchestrator --web
```

## Reports and quality gates

```sh
islam space orchestrator run --repo ./example.py --gate --min-score 80
islam space orchestrator gate --min-score 90
islam space orchestrator report --html -o review.html
```

The standalone report includes code and may include sensitive content. Review before sharing. Open it offline and choose Print / PDF. It starts with the result in plain words, then lists what the agents said, which problems are fixed or still there, the changes and the checks. A gate returns 2 on hold. It checks the proposed snapshot and requires a successful check, no high severity findings, no failed or blocked checks, and a passing suite if requested. A run that only checks is also on hold when the AI agents describe problems. The grade deducts 20/7/2 per high/medium/low finding and 15 per failed check. A CLI threshold override applies only to that invocation. Historical runs without full snapshots require another scan. The default threshold is 80. The gate is advisory in the UI.

## Local dashboard service

```sh
islam server start --port 9000
islam server status
islam server logs
islam server restart
islam server stop
```

Open http://127.0.0.1:9000 on the same computer. The service runs in the background for the current operator. It is not a shared network server or an OS boot service. Keep the loopback binding. Hosted tokens control inference, not access to your local files.

Alternatively use `docker compose up -d --build` in the repository and `docker compose down` to stop. The container uses a separate volume. Use Files, ZIP, Git or Write code. Local host paths, hosted AI and nested Docker execution require the desktop installation.

## Launch

```powershell
islam start
```

While a run is active, the **Agent mesh** shows the agents at work and the messages they pass: reviewers report findings through the orchestrator to the fixer, the fixer hands changes to the tester, and the tester reports to the judge. It appears in the console (press **M** to show or hide it), above the plain `run` output in large terminals, and on the web Overview as a live canvas.

The command opens the full-screen console. The first screen shows three steps: choose your project, check that AI is on, start. Press **1** to start an analysis, **3** to open a project, **4** for results, **5** for past runs, **6** for settings, **8** to save fixes to your folder, and **B** for the web dashboard. Use `islam start --web` to start directly in the browser. The layout adapts from 80×24 up to full screen, and pictures keep their shape.

AI is on for everyone who is signed in. A badge always shows **AI ON** or **AI OFF**, or why the account cannot use AI. In that case the free local check runs in place of AI. The first AI run explains what is sent and asks once. Your choice is saved for the console and the web. The `run` command stays explicit for scripts: it uses AI only with `--model`.

For a fresh clone on Windows:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
.\.venv\Scripts\Islam.exe space orchestrator
```

## Command-line runs

```powershell
islam space orchestrator run --repo ./my-app --full
islam space orchestrator run --repo ./src --workflow review --json
islam space orchestrator projects
islam space orchestrator history --limit 5
islam space orchestrator status
islam space orchestrator --result RUN_ID
islam space orchestrator --web --result RUN_ID
islam space orchestrator patch --output proposed.patch
```

The run command also accepts a source file, ZIP archive, or HTTPS Git URL. Use `--project ID` to reuse a saved snapshot. `--full` requests isolated Docker checks when a test runner is detected. Model use is opt-in with `--model`.

The console uses [Textual](https://github.com/Textualize/textual), CLI reports use [Rich](https://github.com/Textualize/rich), and command routing uses [Typer](https://github.com/fastapi/typer). Each launch starts at Ready after a short intro. Press Enter or Esc to skip it, or use `--no-motion` to disable animations. Press `1` to analyze a project, `5` to open a saved run, or `7` to open Code Studio. Type or paste code, set the filename extension, and press F5 to run it as a workspace snapshot. The banner and pipeline use terminal graphics in Sixel-capable terminals such as Windows Terminal. Use `--text-art` for the text version.

## Workflows and evidence

- Import a local file or directory, several uploaded files, a ZIP, or an HTTPS Git repository with an optional branch or tag. Write code creates and edits multi-file workspace snapshots.
- Static review reads about 70 languages, among them Python, Java, JavaScript, TypeScript, C, C++, C#, Dart, Go, Kotlin, PHP, Ruby, Rust, Scala, Swift, SQL, Shell, PowerShell, Lua, R, Vue, Svelte, HTML and CSS. The [full list](https://eng-islam-mohamed.github.io/islam-space-orchestrator/reference/languages/) is on the site. Syntax checks cover Python, JavaScript, TypeScript and JSON. Reported security and performance findings are heuristic review leads. Project map resolves supported local imports and includes dependency-cycle checks.
- Local repair can iterate on a narrow, mechanically identifiable Python missing-colon syntax error. The offline test generator creates a Python syntax smoke suite. The optional hosted model can propose broader code and test changes.
- The engine records before/after syntax and isolated suite results. Review, export a unified patch, apply it to the workspace snapshot, or roll back the latest applied revision. Imported originals are read-only.
- Browser and terminal views share a local SQLite ledger. The app binds to loopback.

## Project rules

Rules are sent to every agent of an AI run. Protected files are read but never changed: a proposal for one is dropped, and the other fixes are kept.

```powershell
islam space orchestrator memory PROJECT_ID --action add --text "Keep every price in EUR"
islam space orchestrator memory PROJECT_ID --action add --kind protect --text payments/
```

## Direct workspace editing

Snapshots never touch your files. To write a verified result back to a real folder, link it explicitly, preview, and confirm separately:

```powershell
islam space orchestrator workspace link "D:\My Shop"
islam space orchestrator run --project PROJECT_ID
islam space orchestrator workspace preview RUN_ID
islam space orchestrator workspace apply RUN_ID --preview PREVIEW_ID
islam space orchestrator workspace rollback TRANSACTION_ID --dry-run
islam space orchestrator create "add an invoice function with tests" --folder "D:\My Shop" --model
```

Each write backs up every target, verifies every final hash, and can be undone byte-for-byte while the files are unchanged. In the terminal press `8`; in the web dashboard use **Save to my folder** after pairing with `workspace pair`. `workspace deps PROJECT_ID --build` builds an approved Docker test image from `requirements.txt` without installing anything on the host. See [docs/direct-workspace-editing.md](docs/direct-workspace-editing.md) and [examples/disk-edit](examples/disk-edit/README.md).

## Optional isolated verification

**Run the project's own tests** turns on by itself when Docker and the needed image are ready, and says what is missing when they are not. Preload trusted base images for the relevant language. Example defaults are `python:3.12-slim`, `node:22-slim`, `gcc:14`, and `maven:3-eclipse-temurin-21`. A custom preloaded image can be selected with `ISLAM_PYTHON_TEST_IMAGE`, `ISLAM_NODE_TEST_IMAGE`, `ISLAM_C_TEST_IMAGE`, or `ISLAM_JAVA_TEST_IMAGE`. Package dependencies required by tests must already be in that image. The runner disables networking and automatic pulls, limits resources, and marks unavailable runners as blocked.

## Token access

Local analysis runs without credentials. Hosted AI requires a personal access token issued by the operator. Paste it in the welcome window of the console or the web dashboard, or use `islam login`. It is kept in the OS credential store. `islam status` says whether the account is active or blocked. **Continue free without AI** skips it.

```powershell
islam login
islam status
islam space orchestrator run --repo ./example --model
islam logout
```

Turn AI off or on in Settings (press 6 in the terminal). When it is on, selected source, file names, goals, project rules, review notes and verification feedback are sent through the Supabase gateway to external AI services. Review inputs for secrets first. Automatic filters are incomplete. Local run history includes model output. Treat patches as untrusted and review before applying.

## Operator controls

```powershell
islam admin
islam admin --watch
islam admin invite ahmed --budget 0.02
islam admin pending
islam admin approve ahmed --limit 20
islam admin limit ahmed 30
islam admin usage ahmed
islam admin limit ahmed 3
islam admin budget ahmed 0.01
islam admin ban ahmed
islam admin unban ahmed
islam admin rotate ahmed
islam admin revoke ahmed
islam admin online
islam admin logs
islam admin global-budget 0.05
islam admin shutdown
islam admin resume
```

Use a private terminal for invite, create-user and rotate. The create-user command grants access immediately. Copy the token once and share it privately. Rotate replaces an old token. Revocation invalidates it even after unban. Logout closes this device session when online and clears the local credential. Use the operator panel to close orphan sessions. Admin access requires the separately provisioned operator credential, never a username flag. Online means activity within 120 seconds, including app heartbeats. Shutdown blocks new AI calls. It does not interrupt in-flight work.

### Service design

- The Edge Function validates high-entropy bearer tokens against SHA-256 fingerprints via a service-only invoker RPC. No provider or database service key belongs in the package. The private schema denies direct client access. The admin fingerprint is provisioned separately from migrations. Retain the local Windows credential store or re-provision a new fingerprint through the project owner.
- Jobs run locally. A repair uses up to seven roles and two verification retries. Each stage has one slot per job. Review notes are advisory. The test generator proposes new files only. Docker execution is separate. Routing stays on the private server.
- A short database lock serializes admissions and settlement for this small deployment. Each accepted job counts once per UTC day, even on provider failure. A stage reserves USD 0.0055 before inference. Price limits per million tokens are USD 0.04 input and USD 0.22 output and the output of a call is capped so that it never costs more than its reservation. Invalid or missing receipts leave the full hold against that day's allowance. A held call blocks another call by that user for 150 seconds. Prices or provider availability may change. Set a separate hard limit on the provider key.
- Budget and quota changes apply on the next admission. Existing jobs can finish within the budget when a positive quota is lowered. Set quota zero or ban to block new calls. The ledger records actions, request stages, costs and timestamps, not prompts. Inspect held requests before manually reconciling with the provider.

## Verify locally

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

CI is defined for offline tests. Git integration currently imports repositories and exports patches for review.


## Interface assets

The browser orbit view uses [Fractured Crater](https://science.nasa.gov/resource/fractured-crater/) imagery credited to NASA, GSFC, and Arizona State University. The bundled Space Grotesk font is distributed with its SIL Open Font License. The terminal banner is rendered from the artwork supplied with the terminal design reference.

