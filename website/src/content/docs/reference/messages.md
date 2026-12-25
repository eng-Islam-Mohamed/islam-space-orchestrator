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
| **Sign in first. Run: islam login** | Sign in with the token you were given: `islam login`. |
| **This account is blocked.** | The person who gave you the token has blocked the account. Ask them to unblock it, then sign in again with the same token. The free check still works. |
| **This token is not valid.** | Copy the whole token again, without spaces. If it still fails, ask for a new one. |
| **This token does not work any more.** | The account was removed, or it has a new token. Ask for the new token. The free check still works, and your files stay on your computer. |
| **This token is already used on another computer.** | A token works on one computer. Ask the person who gave it to you to disconnect the old one. |
| **This account is waiting for the operator's approval.** | Wait for the approval, then sign in again. |
| **This token has expired.** | Ask for a new token. |
| **This is an operator token.** | You pasted a token for managing accounts. Paste a user token. |
| **Sign in again on this computer.** | Your session ended. Sign in with the same token. |
| **This computer has no password store, so it cannot keep a token.** | The system has no password store, which is common on Linux servers. Install one, such as GNOME Keyring, or use the free check. |
| **Wait for the current analysis to finish, then sign in.** | You cannot change account during a run. |
| **The account was changed in another window.** | The other windows move to the new account by themselves. If the message says to wait, let the analysis finish first. |

## AI runs

| Message | What to do |
|---|---|
| **AI was not used.** | The app ran the free local check in place of AI. The words after it say why, and `islam status` shows your account. |
| **AI could not finish.** | Your account lost its access while the AI was working. The words after it say why. The free local check did the work. |
| **Today's AI budget is used up.** | Wait until midnight UTC, or ask for a higher budget. Free checks still work. |
| **You have used all your AI runs for today.** | The same: wait, or ask for a higher limit. |
| **You have used all your AI runs for this month.** | Wait for the next month, or ask for a higher limit. |
| **You have used all the AI runs of this account.** | Ask for a higher limit. |
| **This account has no AI runs.** | Ask the person who gave you the token to raise the limit. |
| **This account has no AI budget.** | Ask the person who gave you the token to raise the budget. |
| **The operator has paused AI for everyone.** | The service is stopped for everyone. Try later. |
| **Another AI request from this account is still running.** | Wait about two minutes and try again. |
| **The AI service did not answer.** | Check your internet connection, then try again. |
| **The AI service has a problem.** | Try again in a few minutes. If it stays, ask the person who gave you the token. |
| **the AI service is not available for the moment** | The AI service had a problem. The other results are kept. Run it again later. |
| **the AI gave an answer that cannot be used**, **the AI answer was empty or cut short** | The AI answered badly twice for one part of the project. The rest is kept. Run it again if that part matters. |
| **the AI suggested changes that do not fit your code** | Those changes were left out. Your code is safe. Run it again if that part matters. |
| **Nothing was sent to the AI, because the text looks like it holds a password or a key.** | Take the password or key out of your goal or your file. |
| **There is no code file here that can be sent to the AI.** | Every file was left out, for example because each one looks like it holds a secret. Check that the project has source files. |

## Opening a project

| Message | What to do |
|---|---|
| **There is no code here that the app can read. A code file has an ending such as .py, .js, .java or .html.** | The folder has no file that the app can read. See the [supported languages](/reference/languages/). |
| **The app does not read this kind of file** | Same as above, for one file. |
| **This is a whole drive.** | Choose the folder of one project, not `C:\` or `D:\`. |
| **This folder holds too much to be one project.** | Choose a folder inside it that holds one project. |
| **This file is not text, so there is no code to read in it.** | The file has a code ending, but it holds other data. Open the right file. |
| **left out** | The app says which files it did not read and why, for example **larger than 4 MB**, **not text** or **unusual name**. The other files are open. |
| **Choose a ZIP smaller than 8 MB.** | Leave out folders such as `node_modules`, or open the folder itself. |
| **This ZIP cannot be opened.** | The ZIP is damaged or has a password. Make it again without a password. |
| **Git could not clone this repository.** | Check the link and the branch name. For a private repository, clone it yourself and open the folder. |
| **Git is not installed, or the repository took too long to arrive.** | Install Git, or check your connection. |
| **Use a simple link that starts with https://** | Use a simple link such as `https://github.com/org/app.git`. |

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
| **Only a finished analysis can be saved.** | The run stopped before its end. Start a new analysis. |
| **These changes break a check that passed before** | The changes would make your code worse, so the app does not save them. Start a new analysis. |
| **The app never writes this kind of file** | That file is left out and the others are saved. See [files that are never written](/guides/save-fixes/#files-that-are-never-written). |
| **appeared on disk after the preview**, **no longer exists on disk** | The folder changed. Read it again and run again. |
| **is open in another program, or the app may not change it** | Close the file in the other program, then save again. Your file was not changed. |
| **The app never writes in the folder of …**, **is stored in an unusual form** | Copy the change yourself, or export it as a patch. In the second case, rename the file. |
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
| **Islam Space is not running** | The page is open, but the app is closed. Open it again: `islam start`. |
| **No runs yet.** | Start one with `islam space orchestrator run --repo ./my-project`. |
| **That run ID prefix matches multiple runs.** | Type more characters of the ID. |
| **This run has no proposed changes.** | There is nothing to export. The agents changed nothing. |
| **A bracket may be missing in …** | The app counted the brackets of this file and one has no partner. Look at the line. The count can be wrong when a language has unusual strings. |
| **The AI corrected … after its final review** | JUDGE found a problem, FIXER corrected it, and no agent has read this last correction. Read it yourself before you save. |
| **No automatic check could read this code** | The app has no check for this language, so the result says **HOLD** even when the AI fixed it well. Read the changes. You can save them if they are right. See [supported languages](/reference/languages/). |
| **The dashboard could not start.** | Another program may use the port. Try `islam server start --port 9100`, or read `islam server logs`. |
| **The saved data was damaged** | A file of the app was broken, for example by a power cut. The app starts again with an empty list and keeps the old file. The message says where. Your own projects are not touched. |
| **The disk is full.** | Free some space, then start the analysis again. |
| **The app may not write in the folder where it keeps its data.** | Check the permissions of that folder. See [where the app keeps its data](/how-it-works/storage/). |
| **The project changed after this plan was made. Make a new plan.** | Your files are safe. The old plan does not fit them any more. |
| **This project is large. The AI agents read** | The project has more code than the agents read in one run. They read the most important files first. Set [`ISLAM_REVIEW_BATCHES`](/reference/settings/#environment-variables) to `0` to read all of it. |
| **not run yet** | The AI wrote a new test, but Docker was not ready to run it. See [Run your tests](/guides/run-tests/). |

Your message is not here? [Ask for help](/project/help/).
