"""Read project snapshots without executing or modifying the imported project."""

import base64
import binascii
import io
import os
from pathlib import Path, PurePosixPath
import re
import subprocess
import tempfile
from urllib.parse import urlsplit
import zipfile

MAX_FILES = 300
MAX_FILE = 240_000
MAX_TOTAL = 4_000_000
MAX_ARCHIVE = 8_000_000

LANGUAGES = {
    ".py": "Python",
    ".java": "Java",
    ".js": "JavaScript",
    ".mjs": "JavaScript",
    ".cjs": "JavaScript",
    ".jsx": "JavaScript",
    ".ts": "TypeScript",
    ".tsx": "TypeScript",
    ".c": "C",
    ".h": "C",
}
SUPPORT = {".json", ".toml", ".yaml", ".yml", ".md", ".txt", ".xml", ".gradle", ".lock"}
BUILD_FILES = {"makefile", "dockerfile", "cmakelists.txt", "pytest.ini", "setup.cfg", "tox.ini"}
SKIP_DIRS = {
    ".git", ".hg", ".svn", ".venv", "venv", "node_modules", "__pycache__",
    ".pytest_cache", ".orchestrator", "graphify-out", "dist", "build", "target",
    "vendor", ".gradle", ".idea", ".next",
}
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
    } or SECRET_FILE.match(name):
        return False
    return bool(language(path) or PurePosixPath(path).suffix.lower() in SUPPORT or name in BUILD_FILES)


def checked_files(items: dict[str, str]) -> dict[str, str]:
    result: dict[str, str] = {}
    used: set[str] = set()
    total = 0
    for raw, data in items.items():
        path = safe_name(raw)
        if not allowed(path):
            continue
        key = path.casefold()
        if key in used:
            raise ValueError(f"Two files use the same workspace path: {path}")
        size = len(data.encode("utf-8"))
        if size > MAX_FILE:
            raise ValueError(f"{path} exceeds the {MAX_FILE:,}-byte text limit.")
        total += size
        if len(result) >= MAX_FILES or total > MAX_TOTAL:
            raise ValueError("This snapshot is too large. Import a smaller project folder or archive.")
        used.add(key)
        result[path] = data
    if not result:
        raise ValueError("Choose a supported source file or project folder.")
    for name in used:
        parents = PurePosixPath(name).parents
        if any(str(parent) in used for parent in parents if str(parent) != "."):
            raise ValueError(f"A workspace path is both a file and a directory: {name}")
    return dict(sorted(result.items()))


def folder_files(value: str) -> tuple[str, dict[str, str]]:
    if not value.strip():
        raise ValueError("Enter a local file or folder path.")
    root = Path(value).expanduser().resolve(strict=True)
    if root.is_file():
        if not allowed(root.name):
            raise ValueError("This file type cannot be imported.")
        if root.stat().st_size > MAX_FILE:
            raise ValueError(f"{root.name} exceeds the text file limit.")
        return root.stem, checked_files({root.name: root.read_text(encoding="utf-8-sig")})
    if not root.is_dir():
        raise ValueError("Choose a project folder or a text source file.")
    items = {}
    total = 0
    for directory, subdirs, names in os.walk(root, followlinks=False):
        base = Path(directory)
        subdirs[:] = sorted(name for name in subdirs if name.lower() not in SKIP_DIRS
                            and not (base / name).is_symlink()
                            and not getattr(base / name, "is_junction", lambda: False)())
        for name in sorted(names):
            path = base / name
            relative = path.relative_to(root).as_posix()
            if not allowed(relative) or path.is_symlink() or not path.is_file():
                continue
            size = path.stat().st_size
            if size > MAX_FILE:
                continue
            total += size
            if total > MAX_TOTAL or len(items) >= MAX_FILES:
                raise ValueError("This folder exceeds the snapshot limit. Choose a smaller folder.")
            try:
                items[relative] = path.read_text(encoding="utf-8-sig")
            except UnicodeDecodeError:
                continue
    return root.name or "Local project", checked_files(items)


def archive_files(encoded: str) -> dict[str, str]:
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
                name = safe_name(entry.filename)
                if not allowed(name):
                    continue
                if entry.file_size > MAX_FILE or total + entry.file_size > MAX_TOTAL or len(items) >= MAX_FILES:
                    raise ValueError("This ZIP exceeds the source snapshot limit.")
                if name in items:
                    raise ValueError(f"The ZIP contains a duplicate entry: {name}")
                total += entry.file_size
                with archive.open(entry) as file:
                    items[name] = file.read(MAX_FILE + 1).decode("utf-8-sig")
    except (binascii.Error, zipfile.BadZipFile, UnicodeError, RuntimeError) as error:
        raise ValueError("Choose an unencrypted ZIP with UTF-8 source files.") from error
    return checked_files(items)


def repository_files(url: str, context: str = "") -> tuple[str, dict[str, str]]:
    parsed = urlsplit(url)
    if (parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password
            or parsed.query or parsed.fragment or not parsed.path.strip("/")):
        raise ValueError("Enter an HTTPS Git URL without credentials, query, or fragment.")
    branch = context.strip()
    if branch and not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._/-]{0,99}", branch):
        raise ValueError("Enter a branch or tag name using letters, numbers, dots, slashes, or dashes.")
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
            raise ValueError("Git is unavailable or the repository clone timed out.") from error
        if result.returncode:
            raise ValueError("Git could not clone this repository. Check the URL, ref, and access.")
        _, files = folder_files(str(destination))
    return PurePosixPath(parsed.path.rstrip("/")).name.removesuffix(".git"), files

