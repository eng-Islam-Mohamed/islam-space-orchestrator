"""Write the Commands page of the documentation from the command definitions.

Run it after changing a command: python tools/command_reference.py
A test fails when a page is out of date or when a command or option has no description.

The Arabic and French pages use the sentences in command_reference.ar.json and command_reference.fr.json. The English
sentence is the key, so changing a description in the code asks for its two translations before the pages can be written.
"""

import inspect
import json
from pathlib import Path
import re

import typer.main

from islam_space_orchestrator.cli import app

DOCS = Path(__file__).parents[1] / "website/src/content/docs"
PAGES = {"": DOCS / "reference/commands.md", "ar": DOCS / "ar/reference/commands.md", "fr": DOCS / "fr/reference/commands.md"}
ROOT = "islam space orchestrator"
GROUPS = [
    ("Short commands", "These are enough for most people.", ["islam start", "islam status", "islam login", "islam logout", "islam stop", "islam intro", "islam"]),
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
    "islam start": ["islam start", "islam start ./my-project", "islam start --web"],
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
TITLE = "Commands"
DESCRIPTION = "Every command and option of Islam Space Orchestrator, generated from the code."
INTRO = [
    "Every command starts with `islam`. All but the short commands are part of `islam space orchestrator`. Add `--help` to any of them to read the same information in the terminal.",
    "Words in capitals, such as `PROJECT_ID`, stand for your own values. `projects` lists the project IDs, and `history` lists the run IDs.",
]


class Words(dict):
    """The sentences of one language. English needs no table."""

    def __init__(self, language):
        super().__init__(json.loads(Path(__file__).with_name(f"command_reference.{language}.json").read_text(encoding="utf-8")) if language else {})
        self.language, self.used = language, set()

    def __call__(self, text):
        self.used.add(text)
        if self.language and text and text not in self:
            raise SystemExit(f"Add this sentence to command_reference.{self.language}.json: {text}")
        return self.get(text, text)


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


def default(item, words):
    value = item.default
    if item.required or value is None or value == "" or isinstance(value, bool) or callable(value):
        return ""
    return f" {words('Default:')} `{value}`."


def section(name, command, words):
    short = name if name == ROOT else name.removeprefix(ROOT + " ")
    usage = [name]
    rows = []
    for item in options(command):
        if item.param_type_name == "argument":
            label = item.name.upper().replace("PROJECT", "PROJECT_ID")
            usage.append(label if item.required else f"[{label}]")
            rows.append((f"`{label}`", words(tidy(item.help)) + default(item, words)))
        else:
            required = f" {words('Required.')}" if item.required else ""
            rows.append((", ".join(f"`{flag}`" for flag in sorted(item.opts, key=len, reverse=True)),
                         words(tidy(item.help)) + required + default(item, words)))
    if any(item.param_type_name != "argument" for item in options(command)):
        usage.append("[OPTIONS]")
    text = [f"### {short}", words(tidy(command.help)), "```text\n" + " ".join(usage) + "\n```"]
    if rows:
        text.append(f"| {words('Option')} | {words('What it does')} |\n|---|---|\n" + "\n".join(f"| {a} | {b} |" for a, b in rows))
    if short in EXAMPLES:
        text.append("```sh\n" + "\n".join(EXAMPLES[short]) + "\n```")
    return "\n\n".join(text)


def page(language=""):
    words = Words(language)
    known = commands()
    parts = [f"---\ntitle: {words(TITLE)}\ndescription: {words(DESCRIPTION)}\ntableOfContents:\n  maxHeadingLevel: 3\n---", *map(words, INTRO)]
    used = set()
    for title, note, names in GROUPS:
        parts.append(f"## {words(title)}")
        if note:
            parts.append(words(note))
        for name in names:
            full = name if name.split()[0] == "islam" else f"{ROOT} {name}"
            used.add(full)
            parts.append(section(full, known[full], words))
    if missing := set(known) - used:
        raise SystemExit("Add these commands to GROUPS: " + ", ".join(sorted(missing)))
    words("Required.")  # No option needs it today.
    if unused := set(words) - words.used:
        raise SystemExit(f"Remove these sentences from command_reference.{language}.json: " + " | ".join(sorted(unused)))
    return "\n\n".join(parts) + "\n"


if __name__ == "__main__":
    for language, path in PAGES.items():
        path.write_text(page(language), encoding="utf-8", newline="\n")
        print(path)
