"""Raw-byte manifests. Text and hashes come from the same stable read."""

import hashlib
import json
import os
from pathlib import Path
import stat

from ..sources import MAX_FILE, MAX_FILES, MAX_TOTAL, SKIP_DIRS, allowed, checked_files

BOM = b"\xef\xbb\xbf"
REPARSE = 0x400


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def describe(raw: bytes) -> tuple[dict, str] | None:
    """Return encoding metadata and the snapshot text, or None for non-UTF-8 data."""
    bom = raw.startswith(BOM)
    body = raw[len(BOM):] if bom else raw
    try:
        text = body.decode("utf-8")
    except UnicodeDecodeError:
        return None
    crlf = body.count(b"\r\n")
    lf = body.count(b"\n") - crlf
    cr = body.count(b"\r") - crlf
    newline = "mixed" if (crlf and lf) or cr else "crlf" if crlf else "lf"
    # Match the universal-newline text that ordinary imports store.
    normal = text.replace("\r\n", "\n").replace("\r", "\n")
    return {"sha": digest(raw), "size": len(raw), "bom": bom, "newline": newline,
            "final_newline": normal.endswith("\n") or not normal}, normal


def encode(text: str, meta: dict) -> bytes:
    """Encode snapshot text with the file's own BOM and line endings."""
    if meta["newline"] == "mixed":
        raise ValueError("Mixed line endings cannot be preserved safely.")
    if "\r" in text:
        raise ValueError("Proposed text contains carriage returns. Regenerate the proposal.")
    body = text.replace("\n", "\r\n") if meta["newline"] == "crlf" else text
    return (BOM if meta["bom"] else b"") + body.encode("utf-8")


def new_file_meta(entries: dict) -> dict:
    """New files follow the folder's dominant line ending, without a BOM."""
    styles = [item["newline"] for item in entries.values()]
    crlf = styles.count("crlf") > styles.count("lf")
    return {"bom": False, "newline": "crlf" if crlf else "lf", "mode": None}


def identity(info: os.stat_result) -> str:
    return f"{info.st_dev}:{info.st_ino}"


def linked(info: os.stat_result) -> bool:
    return stat.S_ISLNK(info.st_mode) or bool(getattr(info, "st_file_attributes", 0) & REPARSE)


def read_stable(path: Path) -> tuple[bytes, os.stat_result]:
    """Read once and confirm the handle did not change underneath the read."""
    for _ in range(2):
        with path.open("rb") as handle:
            before = os.fstat(handle.fileno())
            data = handle.read(MAX_FILE + 1)
            after = os.fstat(handle.fileno())
        if (before.st_size, before.st_mtime_ns) == (after.st_size, after.st_mtime_ns) == (len(data), after.st_mtime_ns):
            return data, after
    raise ValueError(f"{path.name} changed while it was being read. Try again.")


def scan(root: Path) -> tuple[dict, dict, list]:
    """Scan with the ordinary import policy. Return manifest, snapshot text and skipped inputs."""
    entries, files, skipped = {}, {}, []
    total = 0
    for directory, subdirs, names in os.walk(root, followlinks=False):
        base = Path(directory)
        kept = []
        for name in sorted(subdirs):
            if name.lower() in SKIP_DIRS:
                continue
            if linked(os.lstat(base / name)):
                skipped.append({"path": (base / name).relative_to(root).as_posix(), "reason": "link or junction"})
                continue
            kept.append(name)
        subdirs[:] = kept
        for name in sorted(names):
            path = base / name
            relative = path.relative_to(root).as_posix()
            if not allowed(relative):
                continue
            info = os.lstat(path)
            if linked(info) or not stat.S_ISREG(info.st_mode):
                skipped.append({"path": relative, "reason": "link or special file"})
                continue
            if info.st_size > MAX_FILE:
                skipped.append({"path": relative, "reason": "larger than the text limit"})
                continue
            raw, info = read_stable(path)
            described = describe(raw)
            if described is None:
                skipped.append({"path": relative, "reason": "not UTF-8 text"})
                continue
            total += len(raw)
            if total > MAX_TOTAL or len(files) >= MAX_FILES:
                raise ValueError("This folder exceeds the snapshot limit. Choose a smaller folder.")
            meta, text = described
            meta.update(mode=stat.S_IMODE(info.st_mode), identity=identity(info), links=info.st_nlink)
            entries[relative] = meta
            files[relative] = text
    files = checked_files(files)
    return {path: entries[path] for path in files}, files, skipped


def manifest_digest(entries: dict) -> str:
    return digest(json.dumps(sorted((path, item["sha"]) for path, item in entries.items())).encode())
