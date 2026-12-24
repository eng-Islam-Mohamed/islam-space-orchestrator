"""The documentation must describe the commands that really exist, for the version that is released."""

import importlib.util
import json
from collections import Counter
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


DOCS = ROOT / "website/src/content/docs"
TRANSLATIONS = ["ar", "fr"]
SITE = sorted(DOCS.rglob("*.md*"))
ENGLISH = [page for page in SITE if page.relative_to(DOCS).parts[0] not in TRANSLATIONS]


def test_every_command_and_option_has_a_description():
    missing = []
    for name, command in reference.commands().items():
        if not (command.help or "").strip():
            missing.append(name)
        missing += [f"{name} {item.opts[0]}" for item in reference.options(command) if not (item.help or "").strip()]
    assert not missing


@pytest.mark.parametrize("language", reference.PAGES)
def test_the_commands_page_matches_the_code(language):
    assert reference.PAGES[language].read_text(encoding="utf-8") == reference.page(language), "Run: python tools/command_reference.py"


def test_the_site_shows_the_released_version():
    package = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]["version"]
    assert json.loads((ROOT / "website/package.json").read_text(encoding="utf-8"))["version"] == package
    for language in ["", *TRANSLATIONS]:
        assert f"## {package}\n" in (DOCS / language / "project/whats-new.md").read_text(encoding="utf-8")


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
# The wording of the English page is checked in the app. Translated pages must keep the same names, which the last test checks.
ELSEWHERE = {"Finds", "Extensions: Install from VSIX", "Report a vulnerability", "Edit page", "5 files were fixed", "Write 5 files to my-shop"}


def headline(label, text):
    """A bold sentence at the start of a line, or a bold word in lower case, is not a name in the app."""
    return bool(re.search(rf"^\s*(?:- |\d\. )?\*\*{re.escape(label)}\*\*", text, re.M)) and (label[-1] in ".:" or label[0].islower())


def test_every_name_in_bold_exists_in_the_app():
    """Buttons, titles and messages are bold in the site."""
    files = [*ROOT.glob("islam_space_orchestrator/**/*.py"), *ROOT.glob("islam_space_orchestrator/web/*.js"),
             *ROOT.glob("islam_space_orchestrator/web/*.html"), ROOT / "extensions/vscode/package.json"]
    source = re.sub(r"\s+", " ", " ".join(path.read_text(encoding="utf-8") for path in files)).casefold()
    wrong = []
    for page in ENGLISH:
        text = re.sub(r"```.*?```", "", page.read_text(encoding="utf-8"), flags=re.S)
        for label in re.findall(r"\*\*(.+?)\*\*", text):
            if headline(label, text):
                continue
            name = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", label).replace("`", "")
            parts = [part.strip(" .:!?").casefold() for part in re.split(r"…|\bN\b|\d[\d,]*", name)]
            if name not in ELSEWHERE and not all(part in source for part in parts):
                wrong.append(f"{page.name}: {label}")
    assert not wrong, "\n".join(wrong)


def test_every_address_of_a_page_is_in_the_menu():
    menu = (ROOT / "website/astro.config.mjs").read_text(encoding="utf-8")
    assert not [page.stem for page in ENGLISH if page.stem != "index" and f"'{page.stem}'" not in menu]


# Pages whose bold words are ordinary words, and names that a translated page writes in its own language.
ORDINARY = {"start/what-is-it.mdx": {"Reads", "Checks", "Fixes", "Tests", "Shows", "Saves", "Project", "Run", "Agent", "Finding", "Linked folder"},
            "start/ai-or-free.mdx": {"Finds", "Fixes", "Your code", "Cost", "Token", "Time"},
            "guides/save-fixes.mdx": {"Run an analysis"}, "project/help.md": {"Edit page"}}


def shape(page):
    """Everything on a page that must not change with the language."""
    text = page.read_text(encoding="utf-8")
    code = re.findall(r"^ *```.*?^ *```$", text, re.M | re.S)
    text = re.sub(r"^ *```.*?^ *```$", "", text, flags=re.M | re.S)
    return text, {
        "code": code,
        "headings": [len(level) for level in re.findall(r"^(#+) ", text, re.M)],
        "words in code": Counter(re.findall(r"`([^`\n]+)`", text)),
        "links": Counter(re.findall(r"(?<!!)\[[^\]]*\]\(([^)\s]+)\)", text)),
        "pictures": [Path(address).name for address in re.findall(r"!\[[^\]]+\]\(([^)\s]+)\)", text)],
        "keys": Counter(re.findall(r"<kbd>(.*?)</kbd>", text)),
        "notes": re.findall(r"^:::(\w*)", text, re.M),
        "parts": re.findall(r"</?(?:Steps|Tabs|TabItem|RealRun|Image)\b", text),
        "table rows": len(re.findall(r"^\s*\|", text, re.M)),
        "list items": len(re.findall(r"^\s*(?:- |\d\. )", text, re.M)),
    }


@pytest.mark.parametrize("language", TRANSLATIONS)
def test_every_translation_has_the_same_pages(language):
    assert {path.relative_to(DOCS / language) for path in (DOCS / language).rglob("*.md*")} == {path.relative_to(DOCS) for path in ENGLISH}


@pytest.mark.parametrize("language", TRANSLATIONS)
def test_every_translated_page_says_the_same_as_the_english_page(language):
    """Commands, links, pictures and the names in the app stay as they are. Only the sentences are translated."""
    wrong = []
    for page in ENGLISH:
        name = page.relative_to(DOCS).as_posix()
        if name == "reference/commands.md" or not (DOCS / language / name).is_file():
            continue
        (text, english), (other, translated) = shape(page), shape(DOCS / language / name)
        wrong += [f"{language}/{name}: {part}: {english[part]} became {translated[part]}" for part in english if english[part] != translated[part]]
        kept = {label for label in re.findall(r"\*\*(.+?)\*\*", text) if not headline(label, text)} - ORDINARY.get(name, set())
        wrong += [f"{language}/{name}: the name {label} is missing" for label in sorted(kept - set(re.findall(r"\*\*(.+?)\*\*", other)))]
    assert not wrong, "\n".join(wrong)


def test_the_install_command_is_the_same_everywhere_and_its_script_exists():
    pages = [ROOT / "README.md", *(DOCS / language / name for language in ["", *TRANSLATIONS] for name in ["index.mdx", "start/install.mdx"])]
    for script, start in {"/install.ps1": 'powershell -ExecutionPolicy ByPass -c "irm ', "/uninstall.ps1": 'powershell -ExecutionPolicy ByPass -c "irm ',
                          "/install.sh": "curl -LsSf "}.items():
        source = (ROOT / f"website/public{script}").read_bytes()
        # Windows PowerShell 5.1 reads other characters wrongly, and a Unix shell stops at a carriage return.
        assert source.isascii() and b"\r" not in source, script
        written = {line.strip() for page in pages for line in page.read_text(encoding="utf-8").splitlines() if line.strip().startswith(start) and script in line}
        assert len(written) == 1, written
        command = written.pop()
        assert f"/islam-space-orchestrator{script} " in command and command in source.decode()
        assert all(command in page.read_text(encoding="utf-8") for page in pages if script != "/uninstall.ps1" or page.name == "install.mdx"), script
