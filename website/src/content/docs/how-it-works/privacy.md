---
title: What is sent to the AI
description: What leaves your computer with AI on, what never does, and how to stay in control.
---

With AI off, your code does not leave your computer. The rest of this page is about AI on.

## What is sent

When you start a run with AI, the app sends:

- **your source code**, in parts of up to about 32 KB. On a large project, only the files that are reviewed.
- **your goal**, if you wrote one
- **your project rules**, and the names of the files you protected
- **the warnings and notes** from the other agents, and the errors of failed checks
- **the names** of the files

It goes to the AI service of the person who gave you the token, and from there to an outside AI provider.

## What is not sent

- Files whose name says they hold secrets, such as `.env`. They never enter the app.
- Files whose content looks like it holds a password, key or token. The whole file is left out.
- Settings and documents, such as `.json`, `.yml` and `.md` files.
- The address of your folder on the disk.
- Anything from a project you did not start a run on.

:::caution[Not a perfect filter]
The app finds secrets by their usual shape. An unusual password, a customer's name or a private address in the code will be sent. Look through your code before the first run.
:::

## What the service keeps

- The answers stay on the service for a short time, up to about 40 minutes, so that a lost connection does not lose your work.
- The service records your account name, how many runs you made, what they cost and when you were last active. It does not record your code or your goal in that list.
- The outside AI provider has its own rules. Ask the person who gave you the token which provider it is and what it keeps.

## What the app sends besides code

While you are signed in, the app tells the service every 45 seconds that you are active, with a random number that stands for your computer. It does not send your files, your projects' names or your computer's name for this.

Once a day, the app reads the newest version number from pypi.org, the public site that the app is installed from. It sends nothing about you or your code. Like every site you open, pypi.org sees your internet address. To stop this, turn off **New versions** in **Settings**.

Without a token, the app sends nothing else by itself. Apart from the version number, it uses the internet only when you open a Git link or download something for Docker.

## Stay in control

- The badge at the top says **AI ON** or **AI OFF**, or why your account cannot use AI.
- Before your first AI run, the app explains this and asks you to agree.
- The `run` command uses AI only with `--model`.
- Turn AI off in **Settings**, or sign out with `islam logout`.

If the code belongs to your employer or a client, ask them before you turn AI on.
