"""Root containment, writable paths and safe path resolution."""

import os
from pathlib import Path, PurePosixPath
import stat
import unicodedata

from ..sources import SKIP_DIRS, language, safe_name, unquoted
from ..store import base_directory
from .manifest import linked

# Readable is not writable: configuration, automation and tooling stay out of reach.
BLOCKED_DIRS = SKIP_DIRS | {".github", ".gitlab", ".circleci", ".vscode", ".devcontainer", ".husky",
                            "migrations", "site-packages", "dist-packages"}
BLOCKED_NAMES = {"setup.py", "noxfile.py", "fabfile.py", "conftest.py", "manage.py",
                 "gradlew.bat", "mvnw.cmd"}


def writable(path: str) -> str:
    """Return the canonical relative path if v1 may create or modify it."""
    path = safe_name(path)
    if unicodedata.normalize("NFC", path) != path:
        raise ValueError(f"The app cannot write {path}, because its name is stored in an unusual form. Rename the file, then run again.")
    parts = PurePosixPath(path).parts
    if any(part.startswith(".") or part.casefold() in BLOCKED_DIRS for part in parts[:-1]):
        raise ValueError(f"The app never writes in the folder of {path}. Copy the change yourself, or export it as a patch.")
    name = parts[-1]
    if name.startswith(".") or name.casefold() in BLOCKED_NAMES or not language(path):
        raise ValueError(f"The app never writes this kind of file: {path}. Copy the change yourself, or export it as a patch.")
    return path


def system_roots() -> list[Path]:
    if os.name == "nt":
        names = ("SystemRoot", "ProgramFiles", "ProgramFiles(x86)", "ProgramData", "ProgramW6432")
        return [Path(os.environ[name]) for name in names if os.environ.get(name)]
    return [Path(p) for p in ("/bin", "/boot", "/dev", "/etc", "/lib", "/lib64", "/proc", "/sbin",
                              "/sys", "/usr", "/var", "/opt", "/private/etc", "/System", "/Library")]


def inside(child: Path, parent: Path) -> bool:
    child, parent = os.path.normcase(str(child)), os.path.normcase(str(parent))
    return child == parent or child.startswith(parent.rstrip("\\/") + os.sep)


def remote_drive(path: Path) -> bool:
    if os.name != "nt":
        return False
    import ctypes

    return ctypes.windll.kernel32.GetDriveTypeW(path.anchor) in (4, 5)  # remote, CD-ROM


def validate_root(value: str) -> Path:
    """Resolve a folder for linking and refuse broad, shared or aliased locations."""
    value = unquoted(value or "")
    if not value:
        raise ValueError("Enter a local folder path.")
    if value.startswith(("\\\\", "//")):
        raise ValueError("Network shares cannot be linked. Copy the project to a local folder.")
    given = Path(value).expanduser()
    if not given.is_absolute():
        raise ValueError("Use an absolute folder path, for example D:\\Projects\\shop.")
    try:
        root = given.resolve(strict=True)
    except OSError:
        raise ValueError(f"Folder not found: {given}") from None
    if not root.is_dir():
        raise ValueError("Link a folder. Single files are imported as snapshots only.")
    if os.path.normcase(os.path.normpath(str(given))) != os.path.normcase(str(root)):
        raise ValueError(f"Link the real folder, not a link or alias. Resolved path: {root}")
    if linked(os.lstat(root)):
        raise ValueError("Link the real folder, not a junction or symbolic link.")
    if root.parent == root:
        raise ValueError("A drive or filesystem root cannot be linked.")
    home = Path.home().resolve()
    if inside(home, root):
        raise ValueError("Choose a project folder, not your home folder or one that contains it.")
    if any(inside(root, item) for item in system_roots()):
        raise ValueError("System folders cannot be linked.")
    state = base_directory().expanduser().resolve()
    if inside(root, state) or inside(state, root):
        raise ValueError("This folder overlaps the application's own state directory.")
    if remote_drive(root):
        raise ValueError("Network and removable read-only drives cannot be linked.")
    return root


def resolve_target(root: Path, path: str, *, exists: bool | None) -> Path:
    """Walk every component without following links. Return the target path inside root."""
    current = root
    parts = PurePosixPath(path).parts
    for index, part in enumerate(parts):
        try:
            names = os.listdir(current)
        except FileNotFoundError:
            if exists:
                raise ValueError(f"{path} no longer exists on disk.") from None
            return root.joinpath(*parts)
        if part not in names and any(name.casefold() == part.casefold() for name in names):
            raise ValueError(f"{path} differs only by letter case from an existing entry.")
        current = current / part
        try:
            info = os.lstat(current)
        except FileNotFoundError:
            if exists:
                raise ValueError(f"{path} no longer exists on disk.") from None
            return root.joinpath(*parts)
        if linked(info) or getattr(current, "is_junction", lambda: False)():
            raise ValueError(f"{path} passes through a link or junction.")
        last = index == len(parts) - 1
        if not last and not stat.S_ISDIR(info.st_mode):
            raise ValueError(f"{path} has a parent that is not a folder.")
        if last:
            if exists is False:
                raise ValueError(f"{path} appeared on disk after the preview. Nothing was overwritten.")
            if not stat.S_ISREG(info.st_mode):
                raise ValueError(f"{path} is not a regular file.")
            if info.st_nlink != 1:
                raise ValueError(f"{path} is hard-linked elsewhere and cannot be replaced safely.")
    return current
