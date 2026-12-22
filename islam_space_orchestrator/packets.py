"""Packet sizing is a transport detail, never a project selection rule."""
import json


def encode(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"))


def wire_size(value):
    return len(encode(encode(value)).encode())


def batches(items, context, edit=False):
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
            if group and (used + size > available or path in group):
                yield group
                group, used = {}, 0
            group[path] = part
            used += size
            offset += len(part)
    if group:
        yield group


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
        start = files[path].find(old)
        if old not in selected[path] or start < 0 or files[path].find(old, start+1) >= 0:
            raise ValueError("Edit must match exactly once.")
        end = start + len(old)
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
