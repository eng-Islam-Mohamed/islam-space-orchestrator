---
title: Where your data is stored
description: The folder that holds your projects, results and restore points, how to move it and how to delete it.
---

Everything the app keeps is in one folder on your computer.

| System | Folder |
|---|---|
| Windows | `%LOCALAPPDATA%\IslamSpaceOrchestrator` |
| Linux and macOS | `~/.local/state/IslamSpaceOrchestrator` |

## What is inside

| Name | What it holds |
|---|---|
| `workspace.sqlite3` | Your projects' working copies, runs, findings and changes |
| `workspace-backups` | Restore points: the original of each file you saved over |
| `choices.json` | Your settings |
| `updates.json` | The newest version number, and when the app last looked for it |
| `profiles` | A separate folder like this one for each account that signed in |

Your access token is not here. It is in the password store of your system.

:::caution
These files are not encrypted, and they contain your source code. Protect your computer account as you would protect the code itself.
:::

## Move it to another drive

Close the app and move the folder yourself. Then tell the app where it is. In PowerShell:

```powershell
setx ISLAM_ORCHESTRATOR_HOME "D:\IslamSpace"
```

Open a new terminal, and the app uses the new place.

## Delete it

1. Sign out: `islam logout`.
2. Close the app.
3. Delete the folder.

This removes all projects, past runs and restore points. After that, you cannot undo earlier saves with the app. Your real project folders are not touched.
