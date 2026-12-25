---
title: What is new
description: The changes in the latest version of Islam Space Orchestrator.
---

To update, close the app and run the [install command](/start/install/#install) again.

## 0.7.8

25 December 2026

- The agents read about 70 languages, for example SQL, Shell, PowerShell, Lua, R, Perl, Elixir, Sass and Jupyter notebooks. Before, they read 19. See [supported languages](/reference/languages/).
- You can save fixes in every language. The preview says what could not be checked, and you decide. Before, the app refused to save when it had no check for the language, or when Docker was closed. Changes that break something are still refused. See [Save fixes to your folder](/guides/save-fixes/#if-the-save-is-refused).
- FIXER now gets every problem that the reviewers found, also in a long list. JUDGE reads the result, and what it still finds goes back to FIXER, up to two times. When many files are faulty, FIXER repairs them in small groups.
- The app counts the brackets in about 40 languages for which it has no other check. An open bracket goes to FIXER, and the result says it if it is still open.
- New Python and JavaScript tests from the AI run at once when Docker is ready. A test that fails on the corrected code is left out. See [Run your tests](/guides/run-tests/#tests-that-the-ai-writes).
- The results say for each problem whether it is **Fixed** or **Still there**.
- Files in older encodings, files that mix line endings, and settings files with comments are read and saved correctly. When you open a project, the app says which files it left out and why.
- If a project is too large for one run, the app says how much of it the agents read.
- After you sign in from **Settings**, the console comes back to the same window. If you turn AI off in the browser, the open console follows.
- A project from a drive, a very large folder, a path between quotes or a damaged ZIP gives a clear answer at once.
- `islam status` says when AI is turned off.

All downloads, and the notes of earlier versions, are on [GitHub](https://github.com/eng-Islam-Mohamed/islam-space-orchestrator/releases).
