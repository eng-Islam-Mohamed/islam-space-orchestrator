"""Packet sizing is a transport detail, never a project selection rule."""
import json


def encode(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"))


def wire_size(value):
    return len(encode(encode(value)).encode())


def batches(items, context, edit=False, most=None):
    # Count both JSON layers, including escaping in the gateway envelope.
    # The gateway also limits the decoded request to 32,000 bytes. A full context leaves less room for source.
    available = min(30000, 34600 - wire_size(context), 31600 - len(encode(context).encode()))
    if edit:
        available = min(available, 10500)
    if available < 2048:
        raise ValueError("Task metadata leaves no space for source. Shorten the goal or approved outputs.")
    group, used = {}, 0
    for path, text in items:
        overhead = wire_size(path) + 32
        room = available - overhead
        if room < 16:
            raise ValueError("Source path cannot fit the transport envelope.")
        offset = 0
        while offset < len(text):
            count = min(room, len(text) - offset)
            part = text[offset:offset+count]
            while wire_size(part) > room:
                count = max(1, count // 2)
                part = text[offset:offset+count]
            if offset + count < len(text):
                nl = part.rfind("\n")
                if nl >= count // 2:
                    part = part[:nl+1]
            size = overhead + wire_size(part)
            if group and (used + size > available or path in group or len(group) == most):
                yield group
                group, used = {}, 0
            group[path] = part
            used += size
            offset += len(part)
    if group:
        yield group


def place(text, old, new):
    """Where one edit belongs, as (start, end, new text), or None.

    An agent sometimes copies whole lines with other spaces, or with one closing bracket too many. These lines
    are still found when they are the only ones like that in the file. Every other difference is refused.
    """
    start = text.find(old)
    if start >= 0:
        return (start, start + len(old), new) if text.find(old, start + 1) < 0 else None

    def core(line):
        return " ".join(line.split()).rstrip(")]};, ")
    wanted = [core(line) for line in old.strip("\n").split("\n")]
    if sum(map(len, wanted)) < 8:
        return None
    lines = text.splitlines(keepends=True)
    found = [i for i in range(len(lines) - len(wanted) + 1) if [core(line) for line in lines[i:i+len(wanted)]] == wanted]
    if len(found) != 1:
        return None
    first, last = found[0], found[0] + len(wanted)
    start, end = len("".join(lines[:first])), len("".join(lines[:last]).rstrip("\r\n"))
    new = new.strip("\n")
    if not old.strip("\n")[:1].isspace():  # The indentation of the first line was not copied, so it stays.
        start += len(lines[first]) - len(lines[first].lstrip())
    return start, end, new


def apply_edits(edits, files, selected, ranges):
    """Validate exact anchors against the original, before applying any hunk."""
    if not isinstance(edits, list):
        raise ValueError("Invalid edit list.")
    for edit in edits:
        if not isinstance(edit, dict):
            raise ValueError("Invalid edit.")
        path, old, new = (edit.get(k) for k in ("path", "old", "new"))
        if not all(isinstance(s, str) for s in (path, old, new)) or path not in selected or not old:
            raise ValueError("Edit outside source scope.")
        if old == new:
            continue
        found = place(files[path], old, new)
        if not found or files[path][found[0]:found[1]] not in selected[path]:
            raise ValueError("Edit must match exactly once.")
        start, end, new = found
        previous = ranges.setdefault(path, [])
        if any(start < b and a < end for a, b, _ in previous):
            raise ValueError("Conflicting edits.")
        previous.append((start, end, new))


def assemble(text, spans):
    parts, cursor = [], 0
    for start, end, replacement in sorted(spans):
        parts.extend((text[cursor:start], replacement))
        cursor = end
    parts.append(text[cursor:])
    return "".join(parts)
