---
title: Limits
description: Sizes, times and other limits of the app.
---

## Projects

| What | Limit |
|---|---|
| Folder or Git repository | No fixed number of files. Very large projects take more memory and time. |
| ZIP file | 8 MB, and 128 MB when opened |
| Length of a file path inside a project | 260 characters |

## AI

| What | Limit |
|---|---|
| Goal or feature description | 1,200 characters for a plan |
| Parts of the project that each review agent reads | 12 by default, about 32 KB each. [Change it](/reference/settings/#environment-variables). |
| Computers for one new token | 1 |
| Runs and spending | Set for your account. See them with `islam space orchestrator usage`. |

When a project is larger than the review limit, the most important files are read first, and the result says how many files were reviewed.

## Tests in Docker

| What | Limit |
|---|---|
| Time | 90 seconds for each test command |
| Memory | 512 MB |
| Processor | 1 core |
| Internet | None |
| Python packages from `requirements.txt` | 60 |

## Saving to your folder

| What | Limit |
|---|---|
| A preview | Valid for 10 minutes, used once |
| A pairing code | Valid for 15 minutes, used once |
| Wrong pairing codes | After 5, wait 5 minutes |
| Deleting and renaming files | Not possible |

## Other

| What | Limit |
|---|---|
| One project rule, protected path or note | 400 characters |
| All rules of one project together | 3,000 characters |
| Runs at the same time | 2 |
