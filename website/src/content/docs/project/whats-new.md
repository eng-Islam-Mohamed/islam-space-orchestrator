---
title: What is new
description: The changes in each version of Islam Space Orchestrator.
---

To update, close the app and run `pip install --upgrade islam-space-orchestrator`.

## 0.7.1

22 December 2026

- The AI agents now get your [project rules](/guides/project-rules/) in every run. Before, they did not.
- A run leaves [protected files](/guides/project-rules/#protect-a-file) unchanged, so you can save the other fixes.
- Reports start with the result in plain words, and show which problems are fixed and which are still there.
- When the agents find problems, the result says **Problems found**. Before, some checks said that nothing had to be changed.
- Problems that were already in your code no longer stop you from saving a fix.
- Fewer false alarms: `pattern.exec(text)` in JavaScript is no longer taken for `eval`.
- Clearer Project rules page, one date format, and no more overlapping text in the agents view.

## 0.7.0

22 December 2026

- AI is on by default when you are signed in, and a badge always says **AI ON** or **AI OFF**.
- You can sign in inside the app, in the console and in the browser.
- The first screen guides you: choose a project, check AI, start.
- The console fits every window from 80 by 24 up to full screen.
- After each run, the app tells you what happened and what to do next.
- Your project's tests turn on by themselves when Docker is ready.

## 0.6.0

21 December 2026

- A live view shows the agents and the messages they pass.
- A run continues when one part fails, and says what is missing.
- You can link a folder from the browser.

## 0.5.0

21 December 2026

- Large projects are sent to the AI in parts, and the reviewers work at the same time.
- Folders no longer have a limit on the number of files.
- CSS and HTML files are supported.

## 0.4.1

21 December 2026

- Fixes a crash in the console when an agent wrote more than one line.
- Keeps the reviews when an AI answer is incomplete.

## 0.4.0

21 December 2026

- Save fixes to a real folder, with a preview, a confirmation and undo.
- Finds Python tests in more folders.

## 0.3.0

21 December 2026

- Build a feature from a description, with a plan that you approve.
- Project map, your own agent plans, and project notes.
- The VS Code extension.

## 0.2.0

20 December 2026

- Reports in one HTML file, the quality gate, the background dashboard and the Docker setup.

All downloads and full notes are on [GitHub](https://github.com/eng-Islam-Mohamed/islam-space-orchestrator/releases).
