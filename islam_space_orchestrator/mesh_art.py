"""The agent mesh: a live drawing of the agents at work and the messages they pass.

Pure rendering. Everything is derived from the run record and a clock, so the terminal console,
the plain CLI and tests draw the same frame for the same moment.
"""

import math
import re
from datetime import datetime
from functools import lru_cache
from pathlib import PurePosixPath

from rich.text import Text

from .eye_art import Eye, cells as lit, ease

BLOOD, EMBER, ASH, BONE, VOID, GOLD = "#ff2a3d", "#ff7a45", "#5e2c34", "#efe6d8", "#070409", "#ffcd62"
WIRE, STAR = "#3d1219", "#2a1219"
REVIEWERS = (("review", "AUDITOR", "◉", "AUDIT"), ("security", "SENTINEL", "◇", "HUNT"),
             ("performance", "PROFILER", "⌁", "PROBE"), ("architecture", "ARCHITECT", "≡", "MAP"))
BUILDERS = (("repair", "FIXER", "⋇", "FORGE"), ("tests", "TESTER", "△", "TEST"), ("judge", "JUDGE", "Ω", "JUDGE"))
AGENTS = {key: (name, glyph, verb) for key, name, glyph, verb in REVIEWERS + BUILDERS}
REVIEW_KEYS = {key for key, *_ in REVIEWERS}
NAMES = {**{key: value[0] for key, value in AGENTS.items()}, "core": "ORCHESTRATOR"}
SPIN = "⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏"
NOISE = "▓▒░#%&@$¥§"
BOX = 17
MARGIN = 4  # Cells around the eye for its fire.
CORNER = {(1, 0, 0, 1): "╮", (1, 0, 0, -1): "╯", (0, 1, 1, 0): "╰", (0, -1, 1, 0): "╭",
          (-1, 0, 0, 1): "╭", (-1, 0, 0, -1): "╰", (0, 1, -1, 0): "╯", (0, -1, -1, 0): "╮"}
BATCH = re.compile(r"batch (\d+)/(\d+)", re.I)
CITE = re.compile(r"([\w./\[\]-]+\.[a-z]\w{0,9}):(\d+)", re.I)
STATE_WORD = {"completed": "DONE ✓", "blocked": "BLOCKED", "failed": "FAILED", "skipped": "SKIPPED",
              "cancelled": "HALTED", "pending": "WAITING", "queued": "WAITING"}


def status(run, key):
    """Agent state from the run record. Tests and judge live in plan nodes."""
    if not run:
        return "pending"
    if key in ("tests", "judge"):
        return run.get("nodes", {}).get(key) or ("skipped" if run.get("finished") else "pending")
    return run.get("stages", {}).get(key) or run.get("nodes", {}).get(key) or "pending"


def moment(value):
    try:
        return datetime.fromisoformat(value).timestamp()
    except (TypeError, ValueError):
        return 0.0


def transmissions(run):
    """Messages the agents passed, oldest first: (time, source, target, label)."""
    result = []
    for event in (run or {}).get("events", []):
        stage, state, message = event["stage"], event["status"], str(event["message"])
        at = moment(event.get("at"))
        batch = BATCH.search(message)
        if stage in AGENTS and state == "running" and batch:
            result.append((at, "core", stage, f"batch {batch.group(1)}/{batch.group(2)}"))
        elif stage in REVIEW_KEYS and state == "completed":
            if re.match(r"(Read \d+|\d+ source files|Reviewed the)", message):
                continue
            cite = CITE.search(message)
            if cite:
                label = f"{PurePosixPath(cite.group(1)).name}:{cite.group(2)} " + message[cite.end():].strip(" `*:—-")[:40]
            else:
                label = "clear: no verified issues" if "no verified" in message.lower()[:60] else message[:44]
            result.append((at, stage, "repair", " ".join(label.split())))
        elif stage == "repair" and state == "completed" and message.startswith("Prepared"):
            result.append((at, "repair", "tests", message.replace("Prepared ", "").replace("proposed ", "")[:40]))
        elif stage == "tests" and state in {"completed", "skipped"} and message.startswith("Proposed"):
            result.append((at, "tests", "judge", message[:40]))
        elif stage == "verify" and state in {"completed", "failed", "blocked"} and "passed" in message:
            result.append((at, "tests", "judge", message.split(".")[0][:40]))
        elif stage == "judge" and state in {"completed", "blocked"}:
            result.append((at, "judge", "core", "verdict: " + " ".join(re.sub(r"\W*REMAINING\W*:.*$", "", message, flags=re.S).split())[:36]))
    return result


def trace(a, b, bus):
    """A circuit trace from a to b: across to the bus column, along it, then across. Endpoints excluded."""
    points = [a, (bus, a[1]), (bus, b[1]), b]
    cells = []
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        dx, dy = (x1 > x0) - (x1 < x0), (y1 > y0) - (y1 < y0)
        x, y = x0, y0
        while (x, y) != (x1, y1):
            x, y = x + dx, y + dy
            cells.append([x, y, "─" if dx else "│", (dx, dy)])
    for index in range(len(cells) - 1):
        turn = cells[index][3] + cells[index + 1][3]
        if cells[index][3] != cells[index + 1][3]:
            cells[index][2] = CORNER.get(turn, cells[index][2])
    return [(x, y, glyph) for x, y, glyph, _ in cells[:-1]]


class Canvas:
    def __init__(self, width, height):
        self.width, self.height = width, height
        self.cells = [[[" ", ""] for _ in range(width)] for _ in range(height)]

    def put(self, x, y, char, style):
        if 0 <= x < self.width and 0 <= y < self.height:
            self.cells[y][x] = [char, style]

    def write(self, x, y, value, style):
        for offset, char in enumerate(value):
            self.put(x + offset, y, char, style)

    def free(self, x, y):
        return 0 <= x < self.width and 0 <= y < self.height and self.cells[y][x][0] in " ·˙"

    def text(self):
        out = Text(no_wrap=True, overflow="crop")
        for row, cells in enumerate(self.cells):
            run, style = [], None
            for char, tone in cells:
                if tone != style and run:
                    out.append("".join(run), style or "")
                    run = []
                style = tone
                run.append(char)
            out.append("".join(run), style or "")
            if row < self.height - 1:
                out.append("\n")
        return out


def pulse(t, fast=4.0):
    return (math.sin(t * fast) + 1) / 2


def blood(level):
    """Crimson that breathes between deep and bright."""
    return f"#{int(120 + 135 * level):02x}{int(10 + 32 * level):02x}{int(22 + 39 * level):02x}"


def node(canvas, x, y, key, run, t):
    name, glyph, verb = AGENTS[key]
    state = status(run, key)
    info = (run or {}).get("coverage", {}).get(key, {})
    done, total = info.get("completed", 0), info.get("batches", 0)
    if state == "running":
        tone, word = blood(pulse(t + x * 0.13, 5)), f"{verb} {SPIN[int(t * 12) % len(SPIN)]}"
    else:
        tone = {"completed": BONE, "blocked": GOLD, "failed": BLOOD, "skipped": "#2e2226",
                "cancelled": BLOOD}.get(state, ASH)
        word = STATE_WORD.get(state, state.upper()[:7])
    if state == "failed" and int(t * 9) % 3 == 0:
        x += 1  # A failed agent twitches.
    title = f" {name} "
    canvas.write(x, y, "╭─" + title + "─" * (BOX - 3 - len(title)) + "╮", tone)
    canvas.write(x + 2, y, title, f"bold {tone}")
    progress = f"{done:02}/{total:02}" if total else ""
    canvas.write(x, y + 1, "│", tone)
    canvas.write(x + 1, y + 1, f"{glyph} {word:<7.7} {progress:>5}", f"bold {tone}" if state == "running" else tone)
    canvas.write(x + BOX - 1, y + 1, "│", tone)
    bar = round((BOX - 2) * done / total) if total else 0
    canvas.write(x, y + 2, "╰" + "─" * (BOX - 2) + "╯", tone)
    if state == "running" and total:
        canvas.write(x + 1, y + 2, "━" * bar, f"bold {BLOOD}")
        canvas.put(x + 1 + bar, y + 2, "╸", EMBER if int(t * 8) % 2 else BLOOD)


@lru_cache(maxsize=4)
def drawn_eye(half, rise):
    """The eye for this much room, with space around it for its fire."""
    width, height = half * 2 + 1 + 2 * MARGIN, (rise * 2 + 1 + 2 * MARGIN) * 2
    return Eye(width, height, width / 2 - 0.5, height / 2 - 0.5, half + 0.5, rise * 2 + 0.6), width, height


def eye(canvas, cx, cy, run, t, gaze, half, rise):
    """The orchestrator: an eye whose slit pupil follows the agents at work, and which blinks."""
    active = run and not run.get("finished")
    level = pulse(t, 3.2) if active else 0.25
    blink = active and t > 0 and (t % 6.3) < 0.16  # A still frame (no motion, t == 0) keeps the eye open.
    drawing, width, height = drawn_eye(half, rise)
    points = [-1] * (width * height)
    drawing.draw(points, t % 3600, 0.04 if blink else 1.0 if active else 0.8, gaze, 0.13 if active else 0.2,
                 0.88 + 0.12 * level if active else 0.62, 16)
    left, top = cx - half - MARGIN, cy - rise - MARGIN
    for column, row, char, style in lit(points, width, height):
        x, y = left + column, top + row
        # The fire around the eye never hides a wire or a name.
        if canvas.free(x, y) or abs(x - cx) < half and abs(y - cy) <= rise:
            canvas.put(x, y, char, style)
    label = "◢ ORCHESTRATOR ◣"
    if cy + rise + 1 < canvas.height - 2:
        canvas.write(cx - len(label) // 2, cy + rise + 1, label, f"bold {blood(0.4 + 0.6 * level)}")


def looking(points, cx, cy, width, height, t):
    """Where the eye looks: at each of these places in turn, with a quick jump between them."""
    if not points:
        return 0.0, 0.0
    turn, part = divmod(t / 1.7, 1)
    here, there = points[int(turn) % len(points)], points[(int(turn) + 1) % len(points)]
    go = ease(part, 0.86, 1.0) if len(points) > 1 else 0.0
    x, y = here[0] + (there[0] - here[0]) * go, here[1] + (there[1] - here[1]) * go
    return max(-1.0, min(1.0, (x - cx) / (width * 0.32))), max(-1.0, min(1.0, (y - cy) / (height * 0.5)))


def render(run, width, height, now, motion=True):
    """One frame of the mesh as Rich text, sized to width x height cells."""
    t = now if motion else 0.0
    if width < 60 or height < 15:
        return compact(run, width, now if motion else 0.0)
    canvas = Canvas(width, height)
    seed = 7
    for _ in range(width * height // 18):
        seed = (seed * 48271) % 2147483647
        x, y = seed % width, (seed // width) % max(1, height - 3) + 1
        canvas.put(x, y, "·" if (seed + int(t * 2)) % 7 else "˙", STAR)
    top, usable = 1, height - 3
    lefts = {key: top + round(i * (usable - 3) / 3) for i, (key, *_) in enumerate(REVIEWERS)}
    rights = {key: top + round(i * (usable - 3) / 2) for i, (key, *_) in enumerate(BUILDERS)}
    lx, rx = 1, width - BOX - 1
    cx, cy = width // 2, top + usable // 2
    # As large as the room between the agents allows, and never taller than the drawing.
    room = cx - lx - BOX
    half = min(46, max(7, room - max(5, min(9, room - 17))))
    rise = max(2, min((usable - 3) // 2, round(half / 3.4) if half < 18 else round(half / 4.4)))
    anchors = {key: (lx + BOX, y + 1) for key, y in lefts.items()} | {key: (rx - 1, y + 1) for key, y in rights.items()}
    left_port, right_port = cx - half - 1, cx + half + 1
    gap = left_port - (lx + BOX)
    outer, inner = lx + BOX + max(2, gap * 2 // 3), lx + BOX + max(1, gap // 3)
    routes = zip((k for k, *_ in REVIEWERS), (cy - 2, cy - 1, cy + 1, cy + 2), (outer, inner, inner, outer))
    edges = {(key, "core"): trace(anchors[key], (left_port, row), bus) for key, row, bus in routes}
    bus = right_port + max(2, (rx - 1 - right_port) // 2)
    edges[("core", "repair")] = trace((right_port, cy - 1), anchors["repair"], bus)
    edges[("judge", "core")] = trace(anchors["judge"], (right_port, cy + 1), bus)
    middle = rx + BOX // 2
    edges[("repair", "tests")] = [(middle, y, "│") for y in range(rights["repair"] + 3, rights["tests"])]
    edges[("tests", "judge")] = [(middle, y, "│") for y in range(rights["tests"] + 3, rights["judge"])]
    running = {key for key in AGENTS if status(run, key) == "running"}
    # Wires: idle ones are dim; a wire to a working agent carries a moving current.
    for (a, b), cells in edges.items():
        live = a in running or b in running
        for index, (x, y, char) in enumerate(cells):
            if live and motion:
                phase = (index - int(t * 14)) % 6 if b in running or b == "core" else (index + int(t * 14)) % 6
                heavy = {"─": "━", "│": "┃", "╮": "┓", "╯": "┛", "╰": "┗", "╭": "┏"}
                canvas.put(x, y, heavy.get(char, char), f"bold {BLOOD}" if phase < 2 else blood(0.35))
            else:
                canvas.put(x, y, char, BLOOD if live else WIRE)
    # Requests leave the core and answers return while an agent thinks.
    for key in running:
        cells = edges.get((key, "core")) or edges.get(("core", key)) or []
        if cells and motion:
            out = cells if (("core", key) in edges) else cells[::-1]
            for phase, glyph, tone in ((0.0, "◆", EMBER), (0.5, "●", BONE)):
                p = (t * 0.45 + phase + len(key) * 0.07) % 1
                path = out if glyph == "◆" else out[::-1]
                x, y, _ = path[min(len(path) - 1, int(p * len(path)))]
                canvas.put(x, y, glyph, f"bold {tone}")
    # Orbiting sentinels around the core.
    radius_x, radius_y = half + 5, rise + 1.6
    for step in range(36):
        angle = step / 36 * math.tau
        x, y = cx + round(radius_x * math.cos(angle)), cy + round(radius_y * math.sin(angle))
        if canvas.free(x, y):
            canvas.put(x, y, "·", "#5a1620")
    for k in range(3):
        angle = t * 0.9 + k * math.tau / 3
        x, y = cx + round(radius_x * math.cos(angle)), cy + round(radius_y * math.sin(angle))
        if canvas.free(x, y):
            canvas.put(x, y, "◆", f"bold {EMBER}" if run and not run.get("finished") else ASH)
    gaze = looking([anchors[key] for key in AGENTS if key in running], cx, cy, width, usable, t)
    if not running and motion and run and not run.get("finished"):
        gaze = math.sin(t * 0.7), 0.0
    eye(canvas, cx, cy, run, t, gaze, half, rise)
    for key, y in lefts.items():
        node(canvas, lx, y, key, run, t)
    for key, y in rights.items():
        node(canvas, rx, y, key, run, t)
    # Recent messages travel their route: reviewer → core → fixer, fixer → tester, tester → judge, judge → core.
    messages = transmissions(run)
    for at, source, target, label in messages[-12:]:
        age = now - at
        if not motion or not 0 <= age <= 3.0:
            continue
        if target == "repair" and source in lefts:
            route = edges[(source, "core")] + edges[("core", "repair")]
        else:
            route = edges.get((source, target)) or list(reversed(edges.get((target, source), [])))
        if route:
            x, y, _ = route[min(len(route) - 1, int(age / 2.4 * len(route)))]
            canvas.put(x, y, "◈", f"bold {GOLD}")
    hud(canvas, run, t, now, messages, motion)
    if motion and run and not run.get("finished") and (t % 3.7) < 0.12:
        row = 1 + int(t * 7) % (height - 3)
        canvas.cells[row] = [[" ", ""]] * 2 + canvas.cells[row][:-2]
        for x in range(int(t * 31) % width, min(width, int(t * 31) % width + 6)):
            canvas.put(x, row, NOISE[(x + int(t * 50)) % len(NOISE)], BLOOD)
    return canvas.text()


def hud(canvas, run, t, now, messages, motion):
    width, height = canvas.width, canvas.height
    live = run and not run.get("finished")
    canvas.write(0, 0, "◈ AGENT MESH", f"bold {BLOOD}")
    state = (" // LIVE " if live else " // " + (run or {}).get("status", "idle").replace("_", " ").upper() + " ")
    canvas.write(12, 0, state, BONE)
    if live and (not motion or int(t * 2) % 2):
        canvas.write(12 + len(state), 0, "● REC", f"bold {BLOOD}")
    if run and "ai_cost" in run:
        meter = f"CALLS {run.get('model_calls', 0)} · TOKENS {run.get('ai_tokens', 0)} · USD {run.get('ai_cost', 0):.4f}"
        canvas.write(max(0, width - len(meter)), 0, meter, ASH if not live else EMBER)
    recent = messages[-2:][::-1]
    if not recent:
        canvas.write(0, height - 1, "  awaiting transmissions…" if live else "  no transmissions", ASH)
        return
    for row, (at, source, target, label) in enumerate(recent):
        head = f" {NAMES.get(source, source)} ⟶ {NAMES.get(target, target)} "
        body = label[: max(0, width - len(head) - 3)]
        age = now - at
        if motion and row == 0 and 0 <= age < 1.2:  # A skewed clock must never produce a negative length.
            shown = max(0, min(len(body), int(len(body) * age / 1.2)))
            body = body[:shown] + "".join(NOISE[(i * 7 + int(t * 40)) % len(NOISE)] for i in range(len(body) - shown))
        y = height - 2 + row
        canvas.write(0, y, "▌", BLOOD if row == 0 else ASH)
        canvas.write(1, y, head, f"bold {GOLD if row == 0 else ASH}")
        canvas.write(1 + len(head), y, body, BONE if row == 0 else ASH)


def compact(run, width, t):
    """Narrow terminals: one line per agent with its state and batch progress."""
    out = Text(no_wrap=True, overflow="crop")
    out.append("◈ AGENT MESH\n", f"bold {BLOOD}")
    for key, (name, glyph, verb) in AGENTS.items():
        state = status(run, key)
        info = (run or {}).get("coverage", {}).get(key, {})
        done, total = info.get("completed", 0), info.get("batches", 0)
        size = max(4, min(16, width - 30))
        bar = round(size * done / total) if total else (size if state == "completed" else 0)
        tone = blood(pulse(t, 5)) if state == "running" else {"completed": BONE, "blocked": GOLD, "failed": BLOOD}.get(state, ASH)
        word = f"{verb} {SPIN[int(t * 12) % len(SPIN)]}" if state == "running" else STATE_WORD.get(state, state.upper())
        out.append(f"{glyph} {name:<11}", f"bold {tone}")
        out.append("█" * bar + "░" * (size - bar), tone)
        out.append(f" {word}\n", tone)
    return out
