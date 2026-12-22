---
title: What is new
description: The changes in the latest version of Islam Space Orchestrator.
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

All downloads, and the notes of earlier versions, are on [GitHub](https://github.com/eng-Islam-Mohamed/islam-space-orchestrator/releases).
