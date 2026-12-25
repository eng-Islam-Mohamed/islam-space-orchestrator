---
title: The agents
description: What each agent does, in what order they work, and how they check each other.
---

An agent is one worker with one job. Several agents see more than one, because each looks at your code with a different question.

![The agents after a finished run, with the last messages they passed](../../../assets/shots/mesh-web-done.jpg)

| Agent | Its question |
|---|---|
| **AUDITOR** | Does this code do what it should? Looks for logic mistakes. |
| **SENTINEL** | How could someone break in? Looks for security holes. |
| **PROFILER** | What will be slow with more data? |
| **ARCHITECT** | Do the files depend on each other in a healthy way? |
| **FIXER** | How do I repair what the others found, with the smallest change? |
| **TESTER** | Which tests prove that it works? |
| **JUDGE** | Is the result really better? Gives a last opinion. |

Each of them also gets your [project rules](/guides/project-rules/).

## The order of the work

1. **Read.** The app makes the working copy and lists the files.
2. **Review.** The four reviewers work at the same time and do not change anything.
3. **Fix.** FIXER gets their notes and writes exact changes.
4. **Write tests.** TESTER adds tests for the changed files.
5. **Check.** The app itself, not an AI, checks the code before and after. With Docker, it also runs your tests.
6. **Correct.** If the fix broke something, it goes back with the error message, up to two more times.
7. **Judge.** JUDGE reads the changes and the test results. What it still finds goes back to FIXER, up to two times.

The last word is yours. No agent can write to your folder.

## With and without AI

With AI on, each agent asks an AI model. In the free local check, the same steps run with fixed rules: they are fast and always give the same answer, but they do not understand what your code means. JUDGE works only with AI.

## Large projects

The project is cut into parts of about 32 KB, and each reviewer reads up to 12 of them. Files with warnings go first, then files that many others use, then starting points such as `main`. The result says how many files were reviewed, so you know what was not read.

## When an agent fails

An AI service can be slow or give a broken answer. The app asks once more. If that also fails, it writes down which part is missing, keeps everything else, and marks the run **Needs your review**. A run never says "completed" when a part is missing.

## Can they be wrong?

Yes. In one of our own tests, a run fixed 12 of 13 planted bugs, not all of them. An agent can also change something that was right. That is why you see every line before anything is saved, and why your own tests are worth running.
