---
title: Messages and errors
description: What each message means and how to fix it. Search this page for the words you see.
tableOfContents:
  maxHeadingLevel: 2
---

Use <kbd>Ctrl</kbd> <kbd>F</kbd> to find the words you see on your screen.

## Sign-in and token

| Message | What to do |
|---|---|
| **Run Islam space orchestrator login first.** | Sign in with your token: `islam space orchestrator login`. |
| **This token is not valid.** | Copy the whole token again, without spaces. If it still fails, ask for a new one. |
| **This token is already used on another computer.** | A token works on one computer. Ask the person who gave it to you to disconnect the old one. |
| **This account is waiting for the operator's approval.** | Wait for the approval, then sign in again. |
| **This token has expired.** | Ask for a new token. |
| **This is an operator token.** | You pasted a token for managing accounts. Paste a user token. |
| **Sign in again on this computer.** | Your session ended. Sign in with the same token. |
| **Enable an OS credential store to use hosted access.** | The system has no password store, which is common on Linux servers. Install one, such as GNOME Keyring, or use the free check. |
| **Wait for the current analysis to finish, then sign in.** | You cannot change account during a run. |

## AI runs

| Message | What to do |
|---|---|
| **Daily AI budget reached** | Wait until midnight UTC, or ask for a higher budget. Free checks still work. |
| **Daily run quota reached**, **Monthly run quota reached** | The same: wait, or ask for a higher limit. |
| **Hosted AI is paused by the operator** | The service is stopped for everyone. Try later. |
| **Another AI request from this account is still running** | Wait about two minutes and try again. |
| **Hosted input contains a potential secret.** | Your goal looks like it holds a password or key. Take it out. |
| **No eligible source in the approved scope.** | Every file was left out, for example because each one looks like it holds a secret. Check that the project has source files. |
| **AI provider temporarily unavailable** | The AI service had a problem. The other results are kept. Run it again later. |
| **Gateway unreachable or invalid response.** | Check your internet connection, then try again. |
| **invalid JSON response**, **empty response** | The AI answered badly twice for one part of the project. The rest is kept. Run it again if that part matters. |

## Opening a project

| Message | What to do |
|---|---|
| **Choose a supported source file or project folder.** | The folder has no file that the app can read. See the [supported languages](/reference/languages/). |
| **This file type cannot be imported.** | Same as above, for one file. |
| **Choose a ZIP smaller than 8 MB.** | Leave out folders such as `node_modules`, or open the folder itself. |
| **Choose an unencrypted ZIP with UTF-8 source files.** | The ZIP has a password, or a file in it is not saved as UTF-8 text. |
| **Git could not clone this repository.** | Check the link and the branch name. For a private repository, clone it yourself and open the folder. |
| **Git is unavailable or the repository clone timed out.** | Install Git, or check your connection. |
| **Enter an HTTPS Git URL without credentials, query, or fragment.** | Use a simple link such as `https://github.com/org/app.git`. |

## Tests and Docker

| Message | What to do |
|---|---|
| **Install Docker Desktop to run this project's tests.** | Optional. Everything else works without it. See [Run your tests](/guides/run-tests/). |
| **Docker is not running.** | Open Docker Desktop and wait until it is ready. |
| **Tests need one download first.** | Copy the `docker pull` command from the message and run it once. |
| **No supported test runner detected.** | The project has no tests that the app knows how to run. |
| **Unsupported requirement** | `requirements.txt` has a line that is not a simple package name with a version, such as a link or a path. |
| **Approve at most 60 packages per environment.** | The list is too long for the app. Prepare your own image and set `ISLAM_PYTHON_TEST_IMAGE`. |

## Linking a folder

| Message | What to do |
|---|---|
| **Use an absolute folder path** | Give the full path, for example `D:\Projects\shop`. |
| **Folder not found** | Check the spelling. |
| **A drive or filesystem root cannot be linked.** | Choose the project's own folder, not a whole drive. |
| **Choose a project folder, not your home folder** | Same as above. |
| **Network shares cannot be linked.** | Copy the project to a folder on this computer. |
| **Link the real folder, not a junction or symbolic link.** | Use the path that the message shows. |
| **This folder overlaps linked project** | A folder inside or around this one is already linked. Unlink that one first. |

## Saving and undoing

| Message | What to do |
|---|---|
| **This project is a snapshot only.** | It was opened as a copy. [Open the folder with saving](/guides/save-fixes/). |
| **The linked folder was moved or replaced. Link it again.** | Open the folder again from its new place. |
| **Only a completed, verified run can be written to disk.** | The run did not finish, or a check failed. Open **Checks** to see why. |
| **appeared on disk after the preview**, **no longer exists on disk** | The folder changed. Read it again and run again. |
| **is not an eligible source or test file.** | The app [does not write this kind of file](/guides/save-fixes/#files-that-are-never-written). Export a patch and apply it yourself. |
| **Protected path: …** | You protected this file. See [Project rules](/guides/project-rules/#protect-a-file). |
| **The rules of one project can hold 3,000 characters together.** | Remove or shorten a rule, then add the new one. |
| **Project decisions or the link changed. Create a new preview.** | Press **Preview changes** again. |
| **An earlier disk change was interrupted.** | Use [Recover](/guides/undo-save/#after-an-interruption). |
| **Pair this dashboard for disk actions.** | Get a code with `islam space orchestrator workspace pair` and type it in the page. |
| **That pairing code is invalid, used or expired.** | Ask for a new code with the same command. |
| **Too many attempts.** | Wait five minutes, then ask for a new code. |

## Runs and other commands

| Message | What to do |
|---|---|
| **No runs yet.** | Start one with `islam space orchestrator run --repo ./my-project`. |
| **That run ID prefix matches multiple runs.** | Type more characters of the ID. |
| **This run has no proposed changes.** | There is nothing to export. The agents changed nothing. |
| **Could not start dashboard.** | Another program may use the port. Try `islam server start --port 9100`, or read `islam server logs`. |
| **Snapshot changed. Create a new mission.** | The project changed after the plan was made. Make a new plan. |

Your message is not here? [Ask for help](/project/help/).
