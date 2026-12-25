---
title: How saving stays safe
description: What the app checks before, during and after it writes to your folder.
---

Writing to your real files is the most sensitive thing the app does. These are the rules it follows.

## Before

- **You choose the folder.** Whole drives, your home folder, system folders, network folders and shortcuts to other folders are refused.
- **You see the exact result.** The preview shows the final content of each file, not a guess. Its checks run on those same files.
- **It must not make things worse.** A check or test that the changes break, a new serious problem, or a grade that gets worse and ends under 80 stops the save. Problems that were already there do not. If something could not be checked, the preview says so.
- **You confirm once more.** A preview can be used once and expires after 10 minutes.
- **The browser needs a code.** The code comes from your own terminal, so another website cannot press the button for you.

## During

- **It compares first.** If any file changed since it was read, the whole save stops and nothing is written.
- **It copies first.** Each file that will change is copied to a restore point, and the copy is verified.
- **It replaces whole files.** A new version is written next to the old one, verified, then swapped. You never get half a file.
- **It keeps the format.** Line endings and encoding stay as they were, also in files that mix two kinds of line endings.

## If something fails

If one file cannot be written, the files already written are put back. If the computer stops in the middle, the app knows it at the next start and asks you to [recover](/guides/undo-save/#after-an-interruption). Until then, it refuses new saves in that folder.

## After

You get a reference number and an **Undo** button. Undo checks first that you have not edited those files since, so it never erases newer work.

## What the app never does

- Delete or rename your files. Undo removes only files that the save itself created.
- Write settings, hidden folders, database migrations, or files that run by themselves, such as `setup.py`.
- Write a file you [protected](/guides/project-rules/#protect-a-file).
- Use Git for you. It does not commit or push.

## Turn saving off

To forbid it completely, set `ISLAM_DISABLE_DISK_WRITES` to `1`. See [environment variables](/reference/settings/#environment-variables).

:::note
Several files cannot be replaced in one single instant on a normal disk. For a moment during a save, some files are new and others are old. Stop a running server before you save to its folder.
:::

The full technical description is in the [repository](https://github.com/eng-Islam-Mohamed/islam-space-orchestrator/blob/main/docs/direct-workspace-editing.md).
