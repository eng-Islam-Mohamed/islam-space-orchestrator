"""Staged, verified file replacement inside a linked folder."""

import os
from pathlib import Path
import tempfile
import time

from .manifest import digest

WINDOWS = os.name == "nt"
PATIENCE = 3  # Seconds.


def patiently(action, target: Path):
    """Windows refuses while another program, such as an antivirus or an editor, has the file open.

    That is usually over in a moment. If the file changes meanwhile, it belongs to that program and stays.
    """
    before, end = current_hash(target), time.monotonic() + PATIENCE
    while True:
        try:
            return action()
        except PermissionError as error:
            if not WINDOWS:
                raise
            if time.monotonic() > end:
                raise OSError(f"{target.name} is open in another program, or the app may not change it. "
                              "Close it there, then save again.") from error
        time.sleep(.05)
        try:
            changed = current_hash(target) != before
        except PermissionError:
            continue
        if changed:
            raise OSError(f"{target.name} changed on disk during the write.")


def current_hash(path: Path) -> str | None:
    """Hash of the file now on disk, or None when it is absent."""
    try:
        with path.open("rb") as handle:
            return digest(handle.read())
    except FileNotFoundError:
        return None


def sync_directory(path: Path):
    if os.name != "posix":
        return
    handle = os.open(path, os.O_RDONLY)
    try:
        os.fsync(handle)
    finally:
        os.close(handle)


def stage(target: Path, data: bytes, mode: int | None) -> Path:
    """Write exclusive temporary bytes beside the target and verify them."""
    handle, name = tempfile.mkstemp(dir=target.parent, prefix=".islam-stage-", suffix=".tmp")
    staged = Path(name)
    try:
        with os.fdopen(handle, "wb") as file:
            file.write(data)
            file.flush()
            os.fsync(file.fileno())
        if mode is not None and os.name == "posix":
            os.chmod(staged, mode)
        if current_hash(staged) != digest(data):
            raise OSError("Staged bytes did not verify.")
        return staged
    except BaseException:
        staged.unlink(missing_ok=True)
        raise


def replace(target: Path, data: bytes, mode: int | None):
    """Replace one existing file with the platform's atomic rename."""
    staged = stage(target, data, mode)
    try:
        patiently(lambda: os.replace(staged, target), target)
    except BaseException:
        staged.unlink(missing_ok=True)
        raise
    sync_directory(target.parent)


def create(target: Path, data: bytes, mode: int | None = None):
    """Create a new file without clobbering anything that appeared concurrently."""
    staged = stage(target, data, mode)
    try:
        if WINDOWS:
            patiently(lambda: os.rename(staged, target), target)  # Fails when the destination exists.
        else:
            os.link(staged, target)  # Fails when the destination exists.
            staged.unlink()
    except BaseException:
        staged.unlink(missing_ok=True)
        raise
    sync_directory(target.parent)


def remove(target: Path):
    patiently(target.unlink, target)


def make_parents(root: Path, target: Path) -> list[str]:
    """Create missing parent folders one level at a time. Return those this call created."""
    created = []
    current = root
    for part in target.relative_to(root).parts[:-1]:
        current = current / part
        try:
            os.mkdir(current)
            created.append(current.relative_to(root).as_posix())
        except FileExistsError:
            if not current.is_dir() or current.is_symlink():
                raise OSError(f"{current.name} is not a folder.") from None
    return created


def remove_empty(root: Path, folders: list[str]) -> list[str]:
    """Remove only empty folders this transaction created, deepest first."""
    kept = []
    for folder in sorted(folders, key=lambda item: item.count("/"), reverse=True):
        try:
            os.rmdir(root / folder)
        except FileNotFoundError:
            continue
        except OSError:
            kept.append(folder)
    return kept


def write_private(path: Path, data: bytes):
    """Write a restore point with user-only access where the platform supports it."""
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0)
    handle = os.open(path, flags, 0o600)
    with os.fdopen(handle, "wb") as file:
        file.write(data)
        file.flush()
        os.fsync(file.fileno())
    if current_hash(path) != digest(data):
        raise OSError("Restore point did not verify.")
