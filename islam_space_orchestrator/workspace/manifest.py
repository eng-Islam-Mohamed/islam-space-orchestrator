"""Raw-byte manifests. Text and hashes come from the same stable read."""

from collections import Counter
from difflib import SequenceMatcher
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import time

from ..sources import MARKS, MAX_EXPANDED, MAX_FILE, MAX_SECONDS, MAX_SEEN, SKIP_DIRS, TOO_BIG, allowed, checked_files, decode, safe_name

REPARSE = 0x400


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def describe(raw: bytes) -> tuple[dict, str] | None:
    """Return encoding metadata and the snapshot text, or None for data that is not text."""
    found = decode(raw)
    if found is None:
        return None
    text, encoding = found
    bom = any(raw.startswith(mark) for mark, _ in MARKS)
    crlf = text.count("\r\n")
    lf = text.count("\n") - crlf
    cr = text.count("\r") - crlf
    newline = "mixed" if (crlf and lf) or cr else "crlf" if crlf else "lf"
    # Match the universal-newline text that ordinary imports store.
    normal = text.replace("\r\n", "\n").replace("\r", "\n")
    return {"sha": digest(raw), "size": len(raw), "bom": bom, "encoding": encoding, "newline": newline,
            "final_newline": normal.endswith("\n") or not normal}, normal


def keep_endings(text: str, old: str) -> str:
    """For a file with mixed line endings: every old line keeps its own, and a new line takes the most common one."""
    ends = re.findall(r"\r\n|\r|\n", old)
    before, after = re.split(r"\r\n|\r|\n", old), text.split("\n")
    usual = Counter(ends).most_common(1)[0][0]
    start = 0
    while start < min(len(before), len(after)) and before[start] == after[start]:
        start += 1
    stop = 0
    while stop < min(len(before), len(after)) - start and before[-1 - stop] == after[-1 - stop]:
        stop += 1
    origin = {line: line for line in range(start)}
    origin |= {len(after) - 1 - line: len(before) - 1 - line for line in range(stop)}
    middle, other = before[start:len(before) - stop], after[start:len(after) - stop]
    blocks = (SequenceMatcher(None, middle, other, autojunk=False).get_opcodes() if len(middle) * len(other) < 10_000_000
              else [("replace", 0, len(middle), 0, len(other))])  # Comparing would take minutes.
    for _, i, i_end, j, j_end in blocks:
        origin |= {start + j + step: start + i + step for step in range(min(i_end - i, j_end - j))}
    return "".join(line + (ends[origin[number]] if origin.get(number, len(ends)) < len(ends) else usual)
                   for number, line in enumerate(after[:-1])) + after[-1]


def encode(text: str, meta: dict, old: bytes | None = None) -> bytes:
    """Encode snapshot text with the file's own encoding, BOM and line endings. Mixed endings need the old bytes."""
    if "\r" in text:
        raise ValueError("Proposed text contains carriage returns. Regenerate the proposal.")
    encoding = meta.get("encoding", "utf-8")
    if meta["newline"] == "mixed":
        text = keep_endings(text, decode(old)[0])
    elif meta["newline"] == "crlf":
        text = text.replace("\n", "\r\n")
    try:
        body = text.encode(encoding)
    except UnicodeEncodeError as error:
        raise ValueError(f"The new text has {error.object[error.start]!r}, which a file saved as {encoding} cannot hold. "
                         "Save the file as UTF-8 in your editor, then start again.") from None
    return (next(mark for mark, name in MARKS if name == encoding) if meta["bom"] else b"") + body


def new_file_meta(entries: dict) -> dict:
    """New files follow the folder's dominant line ending, without a BOM."""
    styles = [item["newline"] for item in entries.values()]
    crlf = styles.count("crlf") > styles.count("lf")
    return {"bom": False, "encoding": "utf-8", "newline": "crlf" if crlf else "lf", "mode": None}


def identity(info: os.stat_result) -> str:
    return f"{info.st_dev}:{info.st_ino}"


def linked(info: os.stat_result) -> bool:
    return stat.S_ISLNK(info.st_mode) or bool(getattr(info, "st_file_attributes", 0) & REPARSE)


def read_stable(path: Path) -> tuple[bytes, os.stat_result]:
    """Read once and confirm the handle did not change underneath the read."""
    for _ in range(2):
        with path.open("rb") as handle:
            before = os.fstat(handle.fileno())
            data = handle.read()
            after = os.fstat(handle.fileno())
        if (before.st_size, before.st_mtime_ns) == (after.st_size, after.st_mtime_ns) == (len(data), after.st_mtime_ns):
            return data, after
    raise ValueError(f"{path.name} changed while it was being read. Try again.")


def scan(root: Path) -> tuple[dict, dict, list]:
    """Scan with the ordinary import policy. Return manifest, snapshot text and skipped inputs."""
    entries, files, skipped, used = {}, {}, [], set()
    seen, total, started = 0, 0, time.monotonic()

    def leave(path: str, reason: str):
        skipped.append({"path": path, "reason": reason})

    for directory, subdirs, names in os.walk(root, followlinks=False):
        base = Path(directory)
        kept = []
        for name in sorted(subdirs):
            if name.lower() in SKIP_DIRS:
                continue
            try:
                aside = "link or junction" if linked(os.lstat(base / name)) else ""
            except OSError:
                aside = "may not be opened"
            if aside:
                leave((base / name).relative_to(root).as_posix(), aside)
                continue
            kept.append(name)
        subdirs[:] = kept
        seen += len(kept) + len(names)
        if seen > MAX_SEEN or time.monotonic() - started > MAX_SECONDS:
            raise ValueError(TOO_BIG)
        for name in sorted(names):
            path = base / name
            relative = path.relative_to(root).as_posix()
            if not allowed(relative):
                continue
            try:
                safe_name(relative)
            except ValueError:
                leave(relative, "unusual name")
                continue
            if relative.casefold() in used:
                leave(relative, "same name as another file")
                continue
            try:
                info = os.lstat(path)
                if linked(info) or not stat.S_ISREG(info.st_mode):
                    leave(relative, "link or special file")
                    continue
                if info.st_size > MAX_FILE:
                    leave(relative, "larger than 4 MB")
                    continue
                raw, info = read_stable(path)
            except OSError:  # Not allowed, a path that is too long, or gone in this moment.
                leave(relative, "may not be opened")
                continue
            total += len(raw)
            if total > MAX_EXPANDED:
                raise ValueError(TOO_BIG)
            described = describe(raw)
            if described is None:
                leave(relative, "not text")
                continue
            used.add(relative.casefold())
            meta, text = described
            meta.update(mode=stat.S_IMODE(info.st_mode), identity=identity(info), links=info.st_nlink)
            entries[relative] = meta
            files[relative] = text
    files = checked_files(files)
    return {path: entries[path] for path in files}, files, skipped


def manifest_digest(entries: dict) -> str:
    return digest(json.dumps(sorted((path, item["sha"]) for path, item in entries.items())).encode())
