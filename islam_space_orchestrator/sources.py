"""Read project snapshots without executing or modifying the imported project."""

import base64
import binascii
import io
import locale
import os
from pathlib import Path, PurePosixPath
import re
import subprocess
import tempfile
from urllib.parse import urlsplit
import zipfile
import zlib

MAX_EXPANDED = 128 * 1024 * 1024
MAX_ARCHIVE = 8_000_000
MAX_FILE = 4_000_000  # A longer text is generated or data, not something a person reviews.
MAX_SEEN, MAX_SECONDS = 50_000, 30  # Entries of a folder, and the time to read them.
TOO_BIG = "This folder holds too much to be one project. Choose the folder of one project inside it."
MARKS = ((b"\xef\xbb\xbf", "utf-8"), (b"\xff\xfe", "utf-16-le"), (b"\xfe\xff", "utf-16-be"))

# The agents read all of these. A file with another ending is not sent to them.
LANGUAGES = {"." + ending: name for name, endings in (line.split(": ") for line in """\
Python: py pyw pyi pyx
JavaScript: js mjs cjs jsx
TypeScript: ts tsx mts cts
HTML: html htm xhtml
CSS: css
Sass: scss sass
Less: less
Vue: vue
Svelte: svelte
Astro: astro
Web template: ejs erb hbs handlebars mustache twig jinja jinja2 j2 liquid pug njk
JSP: jsp jspx
ASP.NET: aspx ascx cshtml vbhtml razor
Java: java
Kotlin: kt kts
Scala: scala sc
Groovy: groovy
Clojure: clj cljs cljc
C: c h
C++: cpp cc cxx hpp hh hxx ino
Objective-C or MATLAB: m
Objective-C++: mm
C#: cs
F#: fs fsx
Visual Basic: vb bas vbs
Go: go
Rust: rs
Zig: zig
Nim: nim
D: d
Swift: swift
Dart: dart
PHP: php phtml
Ruby: rb rake gemspec
Crystal: cr
Perl: pl pm
Lua: lua
R: r
Julia: jl
Haskell: hs
Elm: elm
OCaml: ml mli
Elixir: ex exs
Erlang: erl hrl
Lisp: lisp lsp el
Scheme: scm rkt
Prolog: prolog
Pascal: pas dpr
Fortran: f f77 f90 f95 f03 for
COBOL: cob cbl
Ada: adb ads
Assembly: asm s
Verilog: v sv svh
VHDL: vhd vhdl
Solidity: sol
GDScript: gd
Haxe: hx
QML: qml
Shader: glsl vert frag hlsl wgsl
CoffeeScript: coffee
Tcl: tcl
AWK: awk
SQL: sql
Shell: sh bash zsh ksh fish
PowerShell: ps1 psm1
Batch: bat cmd
GraphQL: graphql gql
Protocol Buffers: proto
Terraform: tf hcl
Nix: nix
Jupyter Notebook: ipynb""".splitlines()) for ending in endings.split()}
SUPPORT = {".json", ".jsonc", ".toml", ".yaml", ".yml", ".md", ".rst", ".txt", ".xml", ".gradle", ".lock", ".ini", ".properties",
           ".cmake", ".mod", ".csproj", ".fsproj", ".vbproj", ".sln", ".cabal", ".rockspec"}
BUILD_FILES = {"makefile", "dockerfile", "cmakelists.txt", "pytest.ini", "setup.cfg", "tox.ini",
               "gemfile", "rakefile", "procfile", "jenkinsfile"}
SKIP_DIRS = {
    ".git", ".hg", ".svn", ".venv", "venv", "node_modules", "__pycache__",
    ".pytest_cache", ".orchestrator", "graphify-out", "dist", "build", "target",
    "vendor", ".gradle", ".idea", ".next", ".dart_tool",
}
# Minified bundles are third-party output, not reviewable source.
MINIFIED = re.compile(r"\.min\.(?:js|mjs|cjs|css)$", re.I)
DEVICE = re.compile(r"^(con|prn|aux|nul|com[1-9]|lpt[1-9])(?:\.|$)", re.I)
# OAuth tokens, client secrets and service-account keys never enter a snapshot.
SECRET_FILE = re.compile(r"^(?:client_secret.*|credentials.*|token(?:\..*)?|.*service[-_]?account.*)\.json$", re.I)


def test_file(path: str) -> bool:
    """A test file inside any tests folder, so monorepos keep their own layout."""
    parts = PurePosixPath(path).parts
    name = parts[-1]
    return "tests" in parts[:-1] and (name.startswith("test_") or ".test." in name) and bool(language(path))
HIDE_WINDOW = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0


def safe_name(value: str) -> str:
    value = value.replace("\\", "/")
    parts = value.split("/")
    if len(value) > 260 or value.startswith("/") or any(
        not part or part in {".", ".."} or part.endswith((".", " "))
        or any(character in part for character in ':*?"<>|\0')
        or any(ord(character) < 32 for character in part)
        or DEVICE.match(part)
        for part in parts
    ):
        raise ValueError(f"Invalid workspace path: {value!r}")
    return value


def language(path: str) -> str | None:
    return LANGUAGES.get(PurePosixPath(path).suffix.lower())


def allowed(path: str) -> bool:
    parts = PurePosixPath(path).parts
    name = parts[-1].lower()
    if any(part.lower() in SKIP_DIRS for part in parts[:-1]):
        return False
    if name.startswith(".env") or name in {
        "credentials.json", "secrets.json", "secrets.yaml", "secrets.yml",
        "id_rsa", "id_ed25519",
    } or SECRET_FILE.match(name) or MINIFIED.search(name):
        return False
    return bool(language(path) or PurePosixPath(path).suffix.lower() in SUPPORT or name in BUILD_FILES)


def checked_files(items: dict[str, str]) -> dict[str, str]:
    result: dict[str, str] = {}
    used: set[str] = set()
    for raw, data in items.items():
        path = safe_name(raw)
        if not allowed(path):
            continue
        key = path.casefold()
        if key in used:
            raise ValueError(f"Two files use the same workspace path: {path}")
        used.add(key)
        result[path] = data
    if not result:
        raise ValueError("There is no code here that the app can read. A code file has an ending such as .py, .js, .java or .html.")
    for name in used:
        parents = PurePosixPath(name).parents
        if any(str(parent) in used for parent in parents if str(parent) != "."):
            raise ValueError(f"A workspace path is both a file and a directory: {name}")
    return dict(sorted(result.items()))


def unquoted(value: str) -> str:
    """Copy as path in Windows puts the path between quotes."""
    value = value.strip()
    return value[1:-1].strip() if len(value) > 1 and value[0] == value[-1] == '"' else value


def decode(raw: bytes) -> tuple[str, str] | None:
    """The text and its encoding, or None for data that is not text. Encoding the text again gives the same bytes."""
    for mark, name in MARKS:
        if raw.startswith(mark):
            try:
                return raw[len(mark):].decode(name), name
            except UnicodeDecodeError:
                return None
    if b"\0" in raw:
        return None
    try:
        return raw.decode("utf-8"), "utf-8"
    except UnicodeDecodeError:
        pass
    if any(byte < 9 or 13 < byte < 32 and byte != 27 for byte in raw[:8192]):
        return None
    # An older editor saves in the encoding of the computer. The last one accepts every byte.
    for name in (locale.getencoding(), "cp1252", "latin-1"):
        try:
            text = raw.decode(name)
            if text.encode(name) == raw:
                return text, name
        except (UnicodeError, LookupError):
            continue
    return None


def read_text(raw: bytes) -> str:
    found = decode(raw)
    if found is None:
        raise ValueError("This file is not text, so there is no code to read in it.")
    return found[0].replace("\r\n", "\n").replace("\r", "\n")


def left_out(skipped: list[dict]) -> str:
    """One sentence about the files that were not read, or nothing."""
    if not skipped:
        return ""
    names = ", ".join(f"{item['path']} ({item['reason']})" for item in skipped[:3])
    more = f" and {len(skipped) - 3} more" if len(skipped) > 3 else ""
    return f"{len(skipped)} {'file was' if len(skipped) == 1 else 'files were'} left out: {names}{more}."


def folder_files(value: str, skipped: list | None = None) -> tuple[str, dict[str, str]]:
    """The name and the texts of a folder, a file or a ZIP. Adds what was left out to skipped."""
    value = unquoted(value)
    if not value:
        raise ValueError("Enter a local file or folder path.")
    root = Path(value).expanduser().resolve(strict=True)
    skipped = [] if skipped is None else skipped
    if root.is_file():
        if root.suffix.casefold() == ".zip":
            if root.stat().st_size > MAX_ARCHIVE:
                raise ValueError("Choose a ZIP smaller than 8 MB.")
            return root.stem, archive_files(base64.b64encode(root.read_bytes()).decode("ascii"), skipped)
        if not allowed(root.name):
            raise ValueError(f"The app does not read this kind of file: {root.name}")
        if root.stat().st_size > MAX_FILE:
            raise ValueError("Choose a file smaller than 4 MB.")
        return root.stem, checked_files({root.name: read_text(root.read_bytes())})
    if not root.is_dir():
        raise ValueError("Choose a project folder or a text source file.")
    if root.parent == root:
        raise ValueError("This is a whole drive. Choose the folder of one project inside it.")
    from .workspace.manifest import scan
    _, files, found = scan(root)
    skipped.extend(found)
    return root.name or "Local project", files


def archive_files(encoded: str, skipped: list | None = None) -> dict[str, str]:
    skipped = [] if skipped is None else skipped
    if len(encoded) > MAX_ARCHIVE * 4 // 3 + 8:
        raise ValueError("Choose a ZIP smaller than 8 MB.")
    try:
        payload = base64.b64decode(encoded, validate=True)
        with zipfile.ZipFile(io.BytesIO(payload)) as archive:
            items = {}
            total = 0
            for entry in archive.infolist():
                if entry.is_dir():
                    continue
                parts = entry.filename.replace("\\", "/").split("/")
                if ".." in parts or not parts[0] or ":" in parts[0]:
                    raise ValueError(f"Invalid workspace path: {entry.filename!r}")
                if not allowed(entry.filename.replace("\\", "/")):
                    continue
                try:
                    name = safe_name(entry.filename)
                except ValueError:
                    skipped.append({"path": entry.filename, "reason": "unusual name"})
                    continue
                if entry.file_size > MAX_FILE:
                    skipped.append({"path": name, "reason": "larger than 4 MB"})
                    continue
                if total + entry.file_size > MAX_EXPANDED:
                    raise ValueError("The files in this ZIP are too large together. Open the folder of the project.")
                if name in items:
                    raise ValueError(f"The ZIP contains a duplicate entry: {name}")
                total += entry.file_size
                with archive.open(entry) as file:
                    found = decode(file.read(entry.file_size + 1))
                if found is None:
                    skipped.append({"path": name, "reason": "not text"})
                    continue
                items[name] = found[0].replace("\r\n", "\n").replace("\r", "\n")
    except (binascii.Error, zipfile.BadZipFile, UnicodeError, RuntimeError, NotImplementedError, zlib.error, EOFError) as error:
        raise ValueError("This ZIP cannot be opened. Choose one that is not damaged and has no password.") from error
    return checked_files(items)


def open_source(location: str, branch: str = "", skipped: list | None = None) -> tuple[str, str, dict[str, str], str]:
    """Read a folder, a file, a ZIP or an HTTPS Git URL: its name, kind, texts and place."""
    location = unquoted(location)
    if re.match(r"[a-z]+://|git@", location, re.I):  # Every other link than HTTPS is refused with its reason.
        name, files = repository_files(location, branch, skipped)
        return name, "repository", files, location
    if branch:
        raise ValueError("A branch belongs to a Git link. For a folder or a ZIP, leave it out.")
    name, files = folder_files(location, skipped)
    path = Path(location).expanduser().resolve()
    return name, "archive" if path.is_file() and path.suffix.casefold() == ".zip" else "local", files, str(path)


def repository_files(url: str, context: str = "", skipped: list | None = None) -> tuple[str, dict[str, str]]:
    parsed = urlsplit(url)
    if (parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password
            or parsed.query or parsed.fragment or not parsed.path.strip("/")):
        raise ValueError("Use a simple link that starts with https://, without a password in it, such as https://github.com/org/app.git.")
    branch = context.strip()
    if branch and not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._/-]{0,99}", branch):
        raise ValueError("Write the name of a branch or a tag, such as main or v1.2.")
    with tempfile.TemporaryDirectory(prefix="islam-repo-") as scratch:
        destination = Path(scratch) / "source"
        command = ["git", "-c", "core.hooksPath=/dev/null", "-c", "protocol.file.allow=never",
                   "clone", "--quiet", "--depth", "1"]
        if branch:
            command.extend(["--branch", branch])
        command.extend(["--", url, str(destination)])
        try:
            result = subprocess.run(command, capture_output=True, text=True, encoding="utf-8",
                                    errors="replace", timeout=75, creationflags=HIDE_WINDOW,
                                    env={**os.environ, "GIT_TERMINAL_PROMPT": "0"})
        except (FileNotFoundError, subprocess.TimeoutExpired) as error:
            raise ValueError("Git is not installed, or the repository took too long to arrive.") from error
        if result.returncode:
            raise ValueError("Git could not clone this repository. Check the link and the branch name. If the repository is private, clone it yourself and open the folder.")
        _, files = folder_files(str(destination), skipped)
    return PurePosixPath(parsed.path.rstrip("/")).name.removesuffix(".git"), files

