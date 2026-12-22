---
title: The grade
description: How the grade out of 100 is calculated, and when a run passes.
---

Every run starts at 100 points.

| For each | Points taken |
|---|---|
| High-level finding | 20 |
| Medium-level finding | 7 |
| Low-level finding | 2 |
| Failed check | 15 |

The grade never goes below 0.

## Example

A small shop has two security findings and one file with a missing colon. The missing colon is a high-level finding, and it also makes a check fail:

100 − (3 × 20) − (1 × 15) = **25**

## When a run passes

The result is **PASS** when all of these are true:

- The run finished.
- The grade is 80 or more.
- No high-level finding (a *serious problem*) is left.
- No check failed or was blocked, and at least one check passed.
- If you asked for your project's tests, they passed.
- If you ran a check without repair, the AI agents described no problem.

If not, the result is **HOLD**, with the reasons.

To use another minimum for one command:

```sh
islam space orchestrator gate --min-score 90
```

## What counts

The grade uses the findings of the local rules and the checks. It does not use the problems that the AI describes in its notes. This keeps the grade the same each time for the same code, but it also means that a project can have a good grade and still have a problem that the AI wrote about. Always read the notes.

A good grade does not certify that your code is secure.

## Where the levels come from

| Level | Examples |
|---|---|
| High | A file that cannot be read, `eval`, a command run through a shell, a password in the code |
| Medium | A slow search inside a loop, files that import each other in a circle |
| Low | A forgotten debug line, a `TODO`, an `except` that hides every error |
