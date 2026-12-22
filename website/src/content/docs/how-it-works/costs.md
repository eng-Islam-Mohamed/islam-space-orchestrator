---
title: Costs and budgets
description: What an AI run costs, how the daily budget works, and how to spend less.
---

The app and the free local check cost nothing. AI runs use a budget that the person who gave you the token has set for your account.

## How it is counted

1. Before each request, the service holds a small amount, about half a US cent.
2. When the answer arrives, only the real price is charged, and the rest is given back.
3. When your budget for the day is used up, AI requests are refused. You cannot go over it by accident.

The day starts again at midnight UTC.

## A real example

The run on the [home page](/) checked 7 small files. It used 7 AI requests and cost $0.0031, which is less than a third of a cent. Larger projects need more requests, so they cost more.

## See your spending

```sh
islam space orchestrator usage
```

Each result also shows how many AI requests it used and what they cost.

## Spend less

- Run the free check first and fix what it finds.
- Choose only the agents you need: `--agents security`.
- Use a [smaller check](/guides/fix-problems/#choose-something-smaller) instead of the full repair.
- Write a clear goal, so you do not have to run it twice.
- For a feature, set a limit with `--calls`.
