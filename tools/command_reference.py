"""Write the Commands page of the documentation from the command definitions.

Run it after changing a command: python tools/command_reference.py
A test fails when the page is out of date or when a command or option has no description.
"""

import inspect
from pathlib import Path
import re

import typer.main

from islam_space_orchestrator.cli import app

PAGE = Path(__file__).parents[1] / "website/src/content/docs/reference/commands.md"
ROOT = "islam space orchestrator"
GROUPS = [
    ("Open the app", "", [ROOT]),
    ("Check and fix", "", ["run", "status", "history", "projects", "patch", "report", "gate"]),
    ("Save to your folder", "These commands work on a linked folder. See [Save fixes to your folder](/guides/save-fixes/).",
     ["workspace link", "workspace status", "workspace preview", "workspace apply", "workspace history",
      "workspace rollback", "workspace refresh", "workspace recover", "workspace unlink", "workspace pair", "workspace deps"]),
    ("Build and plan", "", ["create", "mission", "plan"]),
    ("Project", "", ["graph", "memory", "apply", "rollback"]),
    ("Account", "", ["login", "logout", "usage"]),
    ("Background dashboard", "", ["islam server start", "islam server status", "islam server logs",
                                  "islam server restart", "islam server stop"]),
    ("For editors", "", ["editor"]),
]
EXAMPLES = {
    ROOT: ["islam space orchestrator", "islam space orchestrator --web", "islam space orchestrator --import ./my-project"],
    "run": ["islam space orchestrator run --repo ./my-project",
            'islam space orchestrator run --project PROJECT_ID --model --goal "Fix the checkout total"',
            "islam space orchestrator run --repo . --gate --min-score 80"],
    "patch": ["islam space orchestrator patch -o fix.patch"],
    "report": ["islam space orchestrator report --run-id RUN_ID -o review.html"],
    "gate": ["islam space orchestrator gate --run-id RUN_ID --min-score 90"],
    "create": ['islam space orchestrator create "Add a tax function with tests" --folder "D:\\Projects\\shop" --model'],
    "mission": ['islam space orchestrator mission PROJECT_ID --action create --recipe autonomous --model --goal "Add a tax function"',
                "islam space orchestrator mission PROJECT_ID --action approve --key MISSION_ID"],
    "plan": ['islam space orchestrator plan PROJECT_ID "Make the search faster" --output plan.json'],
    "graph": ["islam space orchestrator graph PROJECT_ID --focus shop/orders.py"],
    "memory": ["islam space orchestrator memory PROJECT_ID --action add --kind protect --text payments/"],
    "workspace link": ['islam space orchestrator workspace link "D:\\Projects\\shop"'],
    "workspace rollback": ["islam space orchestrator workspace rollback TRANSACTION_ID --dry-run"],
}
INTRO = """---
title: Commands
description: Every command and option of Islam Space Orchestrator, generated from the code.
tableOfContents:
  maxHeadingLevel: 3
---

Every command starts with `islam`. Most are part of `islam space orchestrator`. Add `--help` to any of them to read the same information in the terminal.

Words in capitals, such as `PROJECT_ID`, stand for your own values. `projects` lists the project IDs, and `history` lists the run IDs.

"""


def commands():
    """Every command a user can run, by its full name. Operator commands need a separate credential and are left out."""
    found = {}

    def walk(command, name):
        children = getattr(command, "commands", {})
        if not children or getattr(command, "invoke_without_command", False):
            found[name] = command
        for key, child in children.items():
            if key != "admin":
                walk(child, f"{name} {key}")
    walk(typer.main.get_command(app), "islam")
    return found


def options(command):
    return [item for item in command.params if item.name != "help"]


def tidy(text):
    return re.sub(r"\s+", " ", inspect.cleandoc(text or "")).replace("|", "\\|")


def default(item):
    value = item.default
    if item.required or value is None or value == "" or isinstance(value, bool) or callable(value):
        return ""
    return f" Default: `{value}`."


def section(name, command):
    short = name if name == ROOT or name.startswith("islam server") else name.removeprefix(ROOT + " ")
    usage = [name]
    rows = []
    for item in options(command):
        if item.param_type_name == "argument":
            label = item.name.upper().replace("PROJECT", "PROJECT_ID")
            usage.append(label if item.required else f"[{label}]")
            rows.append((f"`{label}`", tidy(item.help) + default(item)))
        else:
            required = " Required." if item.required else ""
            rows.append((", ".join(f"`{flag}`" for flag in sorted(item.opts, key=len, reverse=True)),
                         tidy(item.help) + required + default(item)))
    if any(item.param_type_name != "argument" for item in options(command)):
        usage.append("[OPTIONS]")
    text = [f"### {short}", tidy(command.help), "```text\n" + " ".join(usage) + "\n```"]
    if rows:
        text.append("| Option | What it does |\n|---|---|\n" + "\n".join(f"| {a} | {b} |" for a, b in rows))
    if short in EXAMPLES:
        text.append("```sh\n" + "\n".join(EXAMPLES[short]) + "\n```")
    return "\n\n".join(text)


def page():
    known = commands()
    parts, used = [], set()
    for title, note, names in GROUPS:
        parts.append(f"## {title}")
        if note:
            parts.append(note)
        for name in names:
            full = name if name.startswith("islam ") else f"{ROOT} {name}"
            used.add(full)
            parts.append(section(full, known[full]))
    if missing := set(known) - used:
        raise SystemExit("Add these commands to GROUPS: " + ", ".join(sorted(missing)))
    return INTRO + "\n\n".join(parts) + "\n"


if __name__ == "__main__":
    PAGE.write_text(page(), encoding="utf-8", newline="\n")
    print(PAGE)
