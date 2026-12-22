---
title: Plan file
description: Every field of the JSON file that decides which agents run, in what order and when.
---

A plan is a JSON file. Use it with `run --pipeline plan.json`, or open it in **Agent plan** in the browser. [How to make one](/guides/agent-plan/).

## Example

This plan checks the structure and the speed at the same time, and changes nothing:

```json
{
  "schema_version": 1,
  "name": "focused-review",
  "mode": "local",
  "max_parallel": 2,
  "nodes": [
    { "id": "scan", "stage": "intake", "needs": [] },
    { "id": "architecture", "stage": "architecture", "needs": ["scan"] },
    { "id": "performance", "stage": "performance", "needs": ["scan"] },
    { "id": "checks", "stage": "verify", "needs": ["architecture", "performance"] }
  ]
}
```

## Fields

| Field | Value | Default |
|---|---|---|
| `schema_version` | Always `1` | Required |
| `name` | 1 to 70 characters | Required |
| `mode` | `local`, or `hosted` for AI. With `hosted`, also add `--model`. | `local` |
| `max_parallel` | How many reviewers may work at the same time, 1 to 4 | `4` |
| `max_attempts` | How many times FIXER may try in total, 1 to 3 | `3` |
| `nodes` | 2 to 9 steps | Required |

## Each step

| Field | Value | Default |
|---|---|---|
| `id` | Your name for the step. Starts with a letter, up to 40 characters. | Required |
| `stage` | What the step does. See the next table. | Required |
| `needs` | The `id` of each step that must finish first | Required |
| `when` | When the step runs | `always` |
| `optional` | `true` lets the run continue if this reviewer fails | `false` |

## Stages

| Stage | What it does |
|---|---|
| `intake` | Reads the project. Required. |
| `review`, `security`, `performance`, `architecture` | The four reviewers |
| `repair` | Writes the fixes |
| `tests` | Writes tests |
| `verify` | Checks the code before and after. Required. |
| `judge` | Gives a last opinion. Needs AI. |

## Conditions

| `when` | The step runs | Allowed for |
|---|---|---|
| `always` | Every time | Every stage |
| `findings` | If a reviewer found something | `repair`, `tests` |
| `clean` | If no reviewer found anything | `repair`, `tests` |
| `tests_failed` | If a check failed | `judge` |
| `quality_below` | If the grade is under 80 | `judge` |

## Rules

- The order is always `intake`, reviewers, `repair`, `tests`, `verify`, `judge`. You can leave steps out, but you cannot change the order.
- A step must wait for every earlier step. Reviewers wait only for `intake`.
- Each stage can appear once.
- Only reviewers can be `optional`.
- An unknown field makes the plan invalid.

Check a plan without running it:

```sh
islam space orchestrator run --pipeline plan.json --dry-run
```
