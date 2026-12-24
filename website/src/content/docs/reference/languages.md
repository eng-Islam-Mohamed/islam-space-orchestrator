---
title: Supported languages
description: What the app can do in each programming language.
---

| Language | AI review and fixes | Checks that the code can be read | Runs your tests |
|---|---|---|---|
| Python | Yes | Yes | Yes: `unittest`, `pytest` |
| JavaScript, JSX | Yes | Yes | Yes: `node --test` |
| TypeScript, TSX | Yes | Yes | No |
| Java | Yes | No | Yes: Maven |
| C | Yes | No | Yes: `make test` |
| C++, C#, Dart, Go, Kotlin, PHP, Ruby, Rust, Scala, Swift | Yes | No | No |
| Vue, Svelte, HTML, CSS | Yes | No | No |

JSON files are also checked for mistakes in how they are written.

In the languages with "No" under "Checks that the code can be read", the AI agents still review and fix the code, but nothing checks how the result is written. The app then says **No automatic check could read this code**. Read the changes before you save them.

## With the free local check

Without AI, the [known risky patterns](/guides/check-security/#what-the-free-check-finds) are searched in every language above. The only automatic fix is for a missing colon in Python.

## Settings and documents

Files such as `.json`, `.toml`, `.yml`, `.xml`, `.md` and `.txt` are part of the working copy, because your tests may need them. They are not sent to the AI, and the app does not save changes to them.
