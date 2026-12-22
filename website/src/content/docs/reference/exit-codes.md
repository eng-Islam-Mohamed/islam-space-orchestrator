---
title: Exit codes
description: The number each command returns when it ends, for scripts and CI.
---

A command returns a number when it ends. `0` means success.

## Most commands

| Code | Meaning |
|---|---|
| `0` | Success |
| `1` | An error, or a run that did not finish cleanly |
| `2` | The result is **HOLD**, or an option is wrong |
| `130` | You stopped it with <kbd>Ctrl</kbd> <kbd>C</kbd> |

## `workspace` commands

These commands work on your folder, so they say more about why something was refused.

| Code | Meaning |
|---|---|
| `0` | Success |
| `3` | Something you typed is not valid |
| `4` | The folder, the project or the preview changed |
| `5` | A check or test failed |
| `6` | Not allowed, or you did not confirm |
| `7` | An earlier save was interrupted. [Recover it first](/guides/undo-save/#after-an-interruption). |

## Read the code

In PowerShell:

```powershell
islam space orchestrator gate
$LASTEXITCODE
```

On Linux or macOS:

```sh
islam space orchestrator gate
echo $?
```
