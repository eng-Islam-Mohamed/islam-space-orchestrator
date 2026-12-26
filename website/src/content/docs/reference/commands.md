---
title: Commands
description: Every command and option of Islam Space Orchestrator, generated from the code.
tableOfContents:
  maxHeadingLevel: 3
---

Every command starts with `islam`. All but the short commands are part of `islam space orchestrator`. Add `--help` to any of them to read the same information in the terminal.

Words in capitals, such as `PROJECT_ID`, stand for your own values. `projects` lists the project IDs, and `history` lists the run IDs.

## Short commands

These are enough for most people.

### islam start

Open the app. The same as islam space orchestrator.

```text
islam start [FOLDER] [OPTIONS]
```

| Option | What it does |
|---|---|
| `FOLDER` | Project to open: a folder, file, ZIP or HTTPS Git URL. |
| `--web` | Open the app in the browser instead of this window. |
| `--no-motion` | Skip the terminal intro and animations. |

```sh
islam start
islam start ./my-project
islam start --web
```

### islam status

Show your account, whether it can use AI now, whether the dashboard runs in the background, and whether there is a newer version.

```text
islam status
```

### islam login

Sign in to use AI. Asks for the token you were given, and keeps it in this computer's password store.

```text
islam login
```

### islam logout

Sign out on this computer. The account and its projects stay.

```text
islam logout
```

### islam stop

Stop the dashboard that runs in the background, if there is one.

```text
islam stop
```

### islam intro

Play the opening scene again. Press Enter to close it.

```text
islam intro
```

### islam

Islam Space finds and fixes problems in your code. Type islam start to open it.

```text
islam [OPTIONS]
```

| Option | What it does |
|---|---|
| `--version` | Show the installed version. |

## Open the app

### islam space orchestrator

Open the app, or run one command on a project.

```text
islam space orchestrator [OPTIONS]
```

| Option | What it does |
|---|---|
| `--web` | Open the dashboard in the browser instead of the console. |
| `--no-browser` | With --web, print the dashboard address without opening a browser. |
| `--port` | Port for the dashboard on this computer, or 0 to choose one automatically. Default: `0`. |
| `--import` | Open this folder, file, ZIP or HTTPS Git URL at startup. |
| `--text-art` | Use text in place of pictures in the console. |
| `--result` | Open a saved run by ID in the terminal or web dashboard. |
| `--no-motion` | Skip the terminal intro and animations. |

```sh
islam space orchestrator
islam space orchestrator --web
islam space orchestrator --import ./my-project
```

## Check and fix

### run

Run an analysis from the command line.

```text
islam space orchestrator run [OPTIONS]
```

| Option | What it does |
|---|---|
| `--repo`, `-r` | Local folder, source file, ZIP, or HTTPS Git URL. |
| `--project` | ID of an existing workspace project. |
| `--ref` | Branch or tag for an HTTPS Git URL. |
| `--workflow` | What to do: repair, review, security, performance, tests or architecture. Default: repair. |
| `--all` | Run every agent. This is the full repair. AI still needs --model. |
| `--agents` | Only these agents, separated by commas: review, security, performance, architecture, repair, tests, judge. |
| `--pipeline` | JSON plan file that sets the agents and their order. |
| `--dry-run` | Check and print the plan without running anything. |
| `--goal` | What the agents should pay attention to, in one sentence. |
| `--full` | Also run the project's own tests in Docker. |
| `--model` | Use AI. Sends your source code to the AI service and uses your budget. |
| `--gate` | Return exit code 2 when the result does not pass. |
| `--min-score` | Lowest grade that passes with --gate. Default: `80`. |
| `--json` | Print the full result as JSON. |

```sh
islam space orchestrator run --repo ./my-project
islam space orchestrator run --project PROJECT_ID --model --goal "Fix the checkout total"
islam space orchestrator run --repo . --gate --min-score 80
```

### status

Show checks and results for a run.

```text
islam space orchestrator status [RUN_ID]
```

| Option | What it does |
|---|---|
| `RUN_ID` | Run ID or unique prefix. Defaults to the latest run. |

### history

List previous workflow runs.

```text
islam space orchestrator history [OPTIONS]
```

| Option | What it does |
|---|---|
| `--limit`, `-n` | Number of runs to show. Default: `10`. |

### projects

List snapshots in the workspace.

```text
islam space orchestrator projects
```

### patch

Export the proposed unified diff.

```text
islam space orchestrator patch [RUN_ID] [OPTIONS]
```

| Option | What it does |
|---|---|
| `RUN_ID` | Run ID or unique prefix. Defaults to the latest run. |
| `--output`, `-o` | Write the diff to a new file. |

```sh
islam space orchestrator patch -o fix.patch
```

### report

Write a standalone HTML report, including the proposed source diff.

```text
islam space orchestrator report [OPTIONS]
```

| Option | What it does |
|---|---|
| `--run-id` | Run ID or unique prefix. Defaults to the latest run. |
| `--html` | HTML is the only format, so this option is not needed. |
| `--output`, `-o` | New file to write. Defaults to report-RUN_ID.html. |

```sh
islam space orchestrator report --run-id RUN_ID -o review.html
```

### gate

Show whether a saved run passes. Exit code 2 means HOLD.

```text
islam space orchestrator gate [OPTIONS]
```

| Option | What it does |
|---|---|
| `--run-id` | Run ID or unique prefix. Defaults to the latest run. |
| `--min-score` | Lowest grade that passes. Default: `80`. |

```sh
islam space orchestrator gate --run-id RUN_ID --min-score 90
```

## Save to your folder

These commands work on a linked folder. See [Save fixes to your folder](/guides/save-fixes/).

### workspace link

Create a fresh linked snapshot of a local folder after confirmation.

```text
islam space orchestrator workspace link FOLDER
```

| Option | What it does |
|---|---|
| `FOLDER` | Absolute path of an existing local project folder. |

```sh
islam space orchestrator workspace link "D:\Projects\shop"
```

### workspace status

Show whether the project is linked and in sync with its folder.

```text
islam space orchestrator workspace status PROJECT_ID [OPTIONS]
```

| Option | What it does |
|---|---|
| `PROJECT_ID` | Project ID. Run projects to see it. |
| `--json` | Print JSON instead of text. |

### workspace preview

Read-only. Verify the run in isolation and print the exact disk operations.

```text
islam space orchestrator workspace preview RUN_ID [OPTIONS]
```

| Option | What it does |
|---|---|
| `RUN_ID` | Run ID or unique prefix. |
| `--json` | Print JSON instead of text. |

### workspace apply

Write a previewed, verified run to the linked folder after a typed confirmation.

```text
islam space orchestrator workspace apply RUN_ID [OPTIONS]
```

| Option | What it does |
|---|---|
| `RUN_ID` | Run ID or unique prefix. |
| `--preview` | ID printed by workspace preview. Required. |

### workspace history

List disk transactions for a linked project.

```text
islam space orchestrator workspace history PROJECT_ID [OPTIONS]
```

| Option | What it does |
|---|---|
| `PROJECT_ID` | Project ID. Run projects to see it. |
| `--json` | Print JSON instead of text. |

### workspace rollback

Undo the latest disk write. Refused if any target changed afterwards.

```text
islam space orchestrator workspace rollback TRANSACTION_ID [OPTIONS]
```

| Option | What it does |
|---|---|
| `TRANSACTION_ID` | Transaction ID printed by the write, or by history. |
| `--dry-run` | Create and print a rollback preview only. |
| `--preview` | ID printed by --dry-run. |

```sh
islam space orchestrator workspace rollback TRANSACTION_ID --dry-run
```

### workspace refresh

Rescan the folder after outside changes. Earlier runs and evidence are kept.

```text
islam space orchestrator workspace refresh PROJECT_ID [OPTIONS]
```

| Option | What it does |
|---|---|
| `PROJECT_ID` | Project ID. Run projects to see it. |
| `--replace-snapshot` | Discard snapshot edits not on disk. |

### workspace recover

Undo an interrupted disk change. Files changed by other programs are kept and reported.

```text
islam space orchestrator workspace recover PROJECT_ID [OPTIONS]
```

| Option | What it does |
|---|---|
| `PROJECT_ID` | Project ID. Run projects to see it. |
| `--resolve` | Accept reviewed files that another program changed. |

### workspace unlink

Stop disk actions for this project. Files, snapshots and restore points are kept.

```text
islam space orchestrator workspace unlink PROJECT_ID
```

| Option | What it does |
|---|---|
| `PROJECT_ID` | Project ID. Run projects to see it. |

### workspace pair

Print a one-time code that unlocks disk actions in the local web dashboard for 15 minutes.

```text
islam space orchestrator workspace pair
```

### workspace deps

Show or build the Docker test environment for requirements.txt. Nothing installs on this computer.

```text
islam space orchestrator workspace deps PROJECT_ID [OPTIONS]
```

| Option | What it does |
|---|---|
| `PROJECT_ID` | Project ID. Run projects to see it. |
| `--build` | Approve and build the test image. |

## Build and plan

### create

Describe a change. Plan, approve, verify, then confirm the disk write. Three separate decisions.

```text
islam space orchestrator create GOAL [OPTIONS]
```

| Option | What it does |
|---|---|
| `GOAL` | The change you want, in one sentence. |
| `--folder` | Existing local project folder to link and write to. Required. |
| `--model` | Use AI. Sends your source code to the AI service and uses your budget. |
| `--calls` | Highest number of AI requests. The lowest value is 5. |
| `--seconds` | Optional active time limit in seconds. |

```sh
islam space orchestrator create "Add a tax function with tests" --folder "D:\Projects\shop" --model
```

### mission

Create, list, edit, approve, reject, resume, discard or replan. --recipe autonomous --model uses paid planning batches on create. Use --key for mission ID.

```text
islam space orchestrator mission PROJECT_ID [OPTIONS]
```

| Option | What it does |
|---|---|
| `PROJECT_ID` | Project ID. Run projects to see it. |
| `--action` | create, list, edit, approve, reject, resume, discard, or replan. Default: `list`. |
| `--key` | Mission ID. Needed for every action except create and list. |
| `--goal` | What to build or check, up to 1,200 characters. |
| `--recipe` | analysis, autonomous, notifications, or inventory. Default: `analysis`. |
| `--model` | Use hosted AI. Required by autonomous, which pays for planning on create. |
| `--full` | Run the project's tests in Docker. |
| `--pause` | Stop before verification, so you can look first. Local missions only. |
| `--pipeline` | JSON plan that replaces the proposed one, for edit. |
| `--seconds` | Active time limit in seconds. No limit by default. |
| `--calls` | Highest number of AI requests. No limit by default. |

```sh
islam space orchestrator mission PROJECT_ID --action create --recipe autonomous --model --goal "Add a tax function"
islam space orchestrator mission PROJECT_ID --action approve --key MISSION_ID
```

### plan

Plan only. Optionally write an editable pipeline JSON.

```text
islam space orchestrator plan PROJECT_ID GOAL [OPTIONS]
```

| Option | What it does |
|---|---|
| `PROJECT_ID` | Project ID. Run projects to see it. |
| `GOAL` | What you want to achieve, in one sentence. |
| `--model` | Prepare the plan for a run with hosted AI. |
| `--output` | New file for the plan, to edit and reuse with run --pipeline. |

```sh
islam space orchestrator plan PROJECT_ID "Make the search faster" --output plan.json
```

## Project

### graph

Inspect symbols and reverse impact. Optional offline Graphify JSON.

```text
islam space orchestrator graph PROJECT_ID [OPTIONS]
```

| Option | What it does |
|---|---|
| `PROJECT_ID` | Project ID. Run projects to see it. |
| `--focus` | File or symbol to put in the middle. |
| `--query` | Search files, symbols and languages. |
| `--depth` | How many links to follow from the focus. Default: `2`. |
| `--offset` | Skip this many results, to read the next page. Default: `0`. |
| `--graphify` | Graphify JSON file to combine with the map. |

```sh
islam space orchestrator graph PROJECT_ID --focus shop/orders.py
```

### memory

Project rules: list, add, edit, pin, forget. Kinds: rule, protect, note, suggestion.

```text
islam space orchestrator memory PROJECT_ID [OPTIONS]
```

| Option | What it does |
|---|---|
| `PROJECT_ID` | Project ID. Run projects to see it. |
| `--action` | list, add, edit, pin, or forget. Default: `list`. |
| `--text` | The rule or note, up to 400 characters. For protect: a file or folder path. |
| `--key` | ID of an existing entry, for edit, pin and forget. |
| `--kind` | rule, protect, note, or suggestion. Default: `rule`. |
| `--expires` | Optional last day, for example 2030-12-31. The rule ends at midnight (UTC). |

```sh
islam space orchestrator memory PROJECT_ID --action add --kind protect --text payments/
```

### apply

Apply the complete verified diff to the local snapshot only.

```text
islam space orchestrator apply RUN_ID
```

| Option | What it does |
|---|---|
| `RUN_ID` | Run ID or unique prefix. |

### rollback

Revert the most recent applied snapshot revision.

```text
islam space orchestrator rollback RUN_ID
```

| Option | What it does |
|---|---|
| `RUN_ID` | Run ID or unique prefix. |

## Account

### login

Sign in to use AI. Asks for the token you were given, and keeps it in this computer's password store.

```text
islam space orchestrator login
```

### logout

Sign out on this computer. The account and its projects stay.

```text
islam space orchestrator logout
```

### usage

Show whether your account is active, and today's AI runs and spending.

```text
islam space orchestrator usage
```

## Background dashboard

### islam server start

Start the dashboard in the background.

```text
islam server start [OPTIONS]
```

| Option | What it does |
|---|---|
| `--port` | Port on this computer. Default: `9000`. |

### islam server status

Show whether the dashboard is running, and its address.

```text
islam server status
```

### islam server logs

Show the latest messages of the background dashboard.

```text
islam server logs [OPTIONS]
```

| Option | What it does |
|---|---|
| `--lines` | Number of lines to show. Default: `30`. |

### islam server restart

Stop, then start again on the same port.

```text
islam server restart
```

### islam server stop

Stop the background dashboard.

```text
islam server stop
```

## For editors

### editor

Local JSON v1 bridge for an editor. Read one snapshot from standard input.

```text
islam space orchestrator editor
```
