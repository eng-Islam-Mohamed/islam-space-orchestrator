"""The documentation must describe the commands that really exist, for the version that is released."""

import importlib.util
import json
from pathlib import Path
import re
import shlex
import tomllib

import pytest
import typer.main

from islam_space_orchestrator.cli import app

ROOT = Path(__file__).parents[1]
if not (ROOT / "website").is_dir():
    pytest.skip("The documentation is not part of this copy.", allow_module_level=True)

spec = importlib.util.spec_from_file_location("command_reference", ROOT / "tools/command_reference.py")
reference = importlib.util.module_from_spec(spec)
spec.loader.exec_module(reference)


def test_every_command_and_option_has_a_description():
    missing = []
    for name, command in reference.commands().items():
        if not (command.help or "").strip():
            missing.append(name)
        missing += [f"{name} {item.opts[0]}" for item in reference.options(command) if not (item.help or "").strip()]
    assert not missing


def test_the_commands_page_matches_the_code():
    assert reference.PAGE.read_text(encoding="utf-8") == reference.page(), "Run: python tools/command_reference.py"


def test_the_site_shows_the_released_version():
    package = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]["version"]
    assert json.loads((ROOT / "website/package.json").read_text(encoding="utf-8"))["version"] == package
    assert f"## {package}" in (ROOT / "website/src/content/docs/project/whats-new.md").read_text(encoding="utf-8")


SITE = sorted((ROOT / "website/src/content/docs").rglob("*.md*"))
MANUALS = [ROOT / "README.md", *sorted((ROOT / "docs").glob("*.md"))]


def every_command(command, name="islam"):
    """The whole command tree. The administrator's commands are in the manuals, not in the site."""
    found = {name: command}
    for key, child in getattr(command, "commands", {}).items():
        found |= every_command(child, f"{name} {key}")
    return found


def test_every_command_in_the_documentation_exists():
    known = every_command(typer.main.get_command(app))
    wrong = []
    for page in [*SITE, *MANUALS]:
        text = page.read_text(encoding="utf-8")
        blocks = "\n".join(re.findall(r"```\w*\n(.*?)```", text, re.S)).replace("\\\n", " ").replace("`\n", " ")
        lines = re.findall(r"(?:^|run: |[\\/])(?:islam)(?:\.exe)?( .+)$", blocks, re.M | re.I) + re.findall(r"`islam( [^`]+)`", text)
        for line in lines:
            words = shlex.split(re.split(r"\s+[>|#]\s", line.replace("\\", "/"))[0], posix=True)
            size = next(n for n in range(len(words), -1, -1) if " ".join(["islam", *words[:n]]) in known)
            command = known[" ".join(["islam", *words[:size]])]
            if getattr(command, "commands", None) and len(words) > size and words[size][0] not in "-[":
                wrong.append(f"{page.name}: islam{line}")
                continue
            names = {name for item in command.params for name in [*item.opts, *item.secondary_opts]} | {"--help"}
            wrong += [f"{page.name}: islam{line} ({word})" for word in words[size:]
                      if word.startswith("-") and len(word) > 1 and word.split("=")[0] not in names]
    assert not wrong, "\n".join(wrong)


# Names that belong to another program, or that the app completes with a number while it runs.
ELSEWHERE = {"Finds", "Extensions: Install from VSIX", "Report a vulnerability", "Edit page", "5 files were fixed", "Write 5 files to my-shop"}


def test_every_name_in_bold_exists_in_the_app():
    """Buttons, titles and messages are bold in the site. A bold sentence at the start of a line is a heading."""
    files = [*ROOT.glob("islam_space_orchestrator/**/*.py"), *ROOT.glob("islam_space_orchestrator/web/*.js"),
             *ROOT.glob("islam_space_orchestrator/web/*.html"), ROOT / "extensions/vscode/package.json"]
    source = re.sub(r"\s+", " ", " ".join(path.read_text(encoding="utf-8") for path in files)).casefold()
    wrong = []
    for page in SITE:
        text = re.sub(r"```.*?```", "", page.read_text(encoding="utf-8"), flags=re.S)
        for start, label in re.findall(r"(^\s*(?:- |\d\. )?)?\*\*(.+?)\*\*", text, re.M):
            if (start or text.find(f"\n**{label}") >= 0) and (label[-1] in ".:" or label[0].islower()):
                continue
            name = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", label).replace("`", "")
            parts = [part.strip(" .:!?").casefold() for part in re.split(r"…|\bN\b|\d[\d,]*", name)]
            if name not in ELSEWHERE and not all(part in source for part in parts):
                wrong.append(f"{page.name}: {label}")
    assert not wrong, "\n".join(wrong)


def test_every_address_of_a_page_is_in_the_menu():
    menu = (ROOT / "website/astro.config.mjs").read_text(encoding="utf-8")
    assert not [page.stem for page in SITE if page.stem != "index" and f"'{page.stem}'" not in menu]
