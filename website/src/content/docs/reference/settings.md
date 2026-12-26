---
title: Settings and environment variables
description: What you can change in the app, and the variables for advanced use.
---

## Settings in the app

Open **Settings**, or press <kbd>6</kbd> in the console. The console and the browser share these choices.

| Setting | Choices |
|---|---|
| **AI agents** | On or off. On by default when you are signed in. |
| **Your project's tests** | **When Docker is ready** (default), **Always** or **Never** |
| **New versions** | On (default) or off. Once a day, the app looks for a newer version and tells you. It never updates by itself. In the console: **Tell me about new versions**. |

![The Settings page with the AI agents, project tests and new versions choices](../../../assets/shots/settings.jpg)

The console has two more choices when you start it: `--no-motion` turns off animations, and `--text-art` uses text in place of pictures. The browser has a light and a dark look.

## Environment variables

You do not need these for normal use.

| Variable | What it does | Default |
|---|---|---|
| `ISLAM_ORCHESTRATOR_HOME` | The folder where the app keeps its data | [See storage](/how-it-works/storage/) |
| `ISLAM_REVIEW_BATCHES` | How many parts of a large project each review agent reads. `0` means all of it. | `12` |
| `ISLAM_DISABLE_DISK_WRITES` | Set to `1` to forbid saving to folders | Not set |
| `ISLAM_NO_MOTION` | Set to `1` to turn off all animations, during the installation too | Not set |
| `ISLAM_PYTHON_TEST_IMAGE` | Docker image for Python tests | `python:3.12-slim` |
| `ISLAM_NODE_TEST_IMAGE` | Docker image for JavaScript tests | `node:22-slim` |
| `ISLAM_JAVA_TEST_IMAGE` | Docker image for Java tests | `maven:3-eclipse-temurin-21` |
| `ISLAM_C_TEST_IMAGE` | Docker image for C tests | `gcc:14` |

### Set one

In PowerShell, for every new window:

```powershell
setx ISLAM_ORCHESTRATOR_HOME "D:\IslamSpace"
```

On Linux or macOS, for the current window:

```sh
export ISLAM_ORCHESTRATOR_HOME="$HOME/islam-space"
```

:::caution
A higher `ISLAM_REVIEW_BATCHES` makes AI runs longer and more expensive.
:::
