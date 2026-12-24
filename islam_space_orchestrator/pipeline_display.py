"""Reference-style live rendering for the terminal's execution panel."""

from dataclasses import dataclass
from datetime import datetime
from functools import lru_cache

try:
    from PIL import Image, ImageDraw, ImageFilter, ImageFont
except (ImportError, OSError):  # Windows can refuse to load it (Smart App Control). The console then uses text.
    Image = None

WIDTH, HEIGHT = 1010, 192
SCALE = 2

BACKGROUND = "#04080c"
SURFACE = "#060c11"
CARD = "#0a151e"
RULE = "#263f4c"
RIM = "#7aa1b3"
TEXT = "#eef4f5"
MUTED = "#9db9ca"
GOLD = "#ffc64d"
GOLD_LIGHT = "#fff38f"
AMBER = "#ffaf23"
AMBER_SHADOW = "#d57b0c"
CYAN = "#38d9f1"
GREEN = "#40f899"
RED = "#ff777c"
QUIET = "#789db6"
STATUS_COLORS = {"failed": RED, "cancelled": RED, "blocked": GOLD, "running": GOLD}
MIN_WIDTH, MAX_WIDTH = 820, 2600


@dataclass(frozen=True)
class PipelineReadout:
    stages: tuple[str, ...]
    status: str
    message: str
    percent: int
    files: int
    added: int
    removed: int
    elapsed: int


def readout(run: dict | None, stages: tuple[str, ...]) -> PipelineReadout:
    if not run:
        return PipelineReadout(stages, "ready", "Follow the steps below to start", 0, 0, 0, 0, 0)

    metrics = run["metrics"]
    if "elapsed_ms" in metrics:
        elapsed = metrics["elapsed_ms"] // 1000
    elif run["status"] == "running":
        start = datetime.fromisoformat(run["created"])
        elapsed = max(0, int((datetime.now(start.tzinfo) - start).total_seconds()))
    else:
        elapsed = 0

    state = run["stages"].values()
    percent = round(100 * sum(item not in {"pending", "running"} for item in state) / max(1, len(state)))
    patches = (line for change in run["changes"] for line in change["diff"].splitlines()[2:])
    added = removed = 0
    for line in patches:
        added += line.startswith("+")
        removed += line.startswith("-")
    event = run["events"][-1]["message"] if run["events"] else "Waiting for an available worker"
    return PipelineReadout(stages, run["status"], event, percent, metrics.get("files", 0), added, removed, elapsed)


@lru_cache(maxsize=12)
def font(size: int, bold: bool):
    candidates = (
        ("consolab.ttf", "DejaVuSansMono-Bold.ttf") if bold
        else ("consola.ttf", "DejaVuSansMono.ttf")
    )
    for name in candidates:
        try:
            return ImageFont.truetype(name, size * SCALE)
        except OSError:
            continue
    return ImageFont.load_default(size=size * SCALE)


def scaled(values):
    return tuple(round(value * SCALE) for value in values)


def width_for(columns: int, rows: int, cell: tuple[int, int]) -> int:
    """Drawing width whose shape matches a pane of terminal cells, so nothing is stretched."""
    return max(MIN_WIDTH, min(MAX_WIDTH, round(HEIGHT * columns * cell[0] / max(1, rows * cell[1]))))


def fit(ratio: float, columns: int, rows: int, cell: tuple[int, int]) -> tuple[int, int]:
    """Largest cell box within columns x rows that keeps an image's width-to-height ratio."""
    per_row = ratio * cell[1] / cell[0]
    rows = max(1, min(rows, round(columns / per_row)))
    return max(1, min(columns, round(rows * per_row))), rows


class Plate:
    def __init__(self, image=None, width=WIDTH):
        self.image = image if image is not None else Image.new("RGB", scaled((width, HEIGHT)), BACKGROUND)
        self.draw = ImageDraw.Draw(self.image)

    def path(self, points, color, width=1):
        self.draw.line([scaled(point) for point in points], fill=color, width=round(width * SCALE), joint="curve")

    def circle(self, x, y, radius, *, outline=None, fill=None, width=1):
        self.draw.ellipse(scaled((x - radius, y - radius, x + radius, y + radius)),
                          fill=fill, outline=outline, width=round(width * SCALE))

    def rounded(self, box, radius, *, outline=None, fill=None, width=1):
        self.draw.rounded_rectangle(scaled(box), radius=round(radius * SCALE),
                                    fill=fill, outline=outline, width=round(width * SCALE))

    def label(self, x, y, words, color=TEXT, *, size=14, bold=False, anchor="lm", limit=None):
        # Pillow measures single lines only. Keep the full event in the run log.
        words = " ".join(words.split())
        face = font(size, bold)
        if limit is not None and self.draw.textlength(words, font=face) > limit * SCALE:
            characters = int(limit * SCALE / self.draw.textlength("…", font=face))
            shortened = words[:characters]
            while shortened and self.draw.textlength(shortened + "…", font=face) > limit * SCALE:
                shortened = shortened[:-1]
            words = shortened + "…"
        self.draw.text(scaled((x, y)), words, font=face, fill=color, anchor=anchor)


def icon(plate: Plate, key: str, x: int, y: int, tone: str):
    def line(points, width=1.8):
        plate.path([(x + a, y + b) for a, b in points], tone, width)

    if key == "review":
        plate.circle(x - 3, y - 3, 6.5, outline=tone, width=2)
        line([(2, 2), (9, 9)], 2.5)
    elif key == "security":
        line([(0, -10), (9, -6), (8, 2), (4, 7), (0, 10),
              (-4, 7), (-8, 2), (-9, -6), (0, -10)], 2)
        line([(0, -5), (-3, 0), (2, 0), (0, 5)])
    elif key == "architecture":
        line([(-10, -5), (0, -10), (10, -5), (0, 0), (-10, -5)])
        line([(-10, 0), (0, 5), (10, 0)])
        line([(-10, 5), (0, 10), (10, 5)])
    elif key == "repair":
        line([(-8, 8), (3, -3)], 4.8)
        line([(3, -3), (0, -6), (2, -10), (6, -10)], 2.6)
        line([(3, -3), (6, -3), (10, -6), (10, -9)], 2.6)
        plate.circle(x - 8, y + 8, 2.4, fill=tone)
    elif key == "verify":
        line([(-5, -10), (5, -10)])
        line([(-3, -10), (-3, -3), (-9, 7), (-8, 10), (8, 10),
              (9, 7), (3, -3), (3, -10)])
        line([(-5, 4), (5, 4)])
        plate.circle(x + 2, y + 7, 1, fill=tone)
    elif key == "verdict":
        line([(-6, -5), (-11, 0), (-6, 5)])
        line([(6, -5), (11, 0), (6, 5)])
        line([(3, -8), (-3, 8)])
    elif key == "github":
        plate.circle(x, y, 10.5, fill=tone)
        silhouette = (
            (-3, 11), (-3, 7), (-6, 7), (-8, 3), (-5, 5), (-3, 5), (-2, 3),
            (-5, 2), (-7, 0), (-7, -3), (-6, -4), (-6, -8), (-2, -6),
            (2, -6), (6, -8), (6, -4), (7, -3), (7, 0), (5, 2), (2, 3),
            (3, 5), (3, 11),
        )
        plate.draw.polygon([scaled((x + a, y + b)) for a, b in silhouette], fill=CARD)
    elif key == "path":
        line([(-5, -6), (4, 1), (4, 5)], 1.4)
        plate.circle(x - 5, y - 6, 2.6, outline=tone, fill=SURFACE, width=1.4)
        plate.circle(x + 4, y + 5, 2.6, outline=tone, fill=SURFACE, width=1.4)
    elif key == "files":
        line([(-8, -5), (-8, 5), (8, 5), (8, -4), (1, -4), (-1, -7),
              (-7, -7), (-8, -5)], 1.4)
    elif key == "diff":
        line([(-4, -4), (-9, 0), (-4, 4)], 1.4)
        line([(4, -4), (9, 0), (4, 4)], 1.4)
        line([(2, -5), (-2, 5)], 1.4)
    elif key == "clock":
        plate.circle(x, y, 6, outline=tone, width=1.35)
        line([(0, -4), (0, 0), (3, 2)], 1.35)
    elif key == "arrow":
        line([(-7, 0), (7, 0)], 1.8)
        line([(2, -5), (7, 0), (2, 5)], 1.8)


def octagon(x: int):
    return ((x - 33, 45), (x + 33, 45), (x + 49, 61),
            (x + 49, 104), (x + 33, 119), (x - 33, 119),
            (x - 49, 104), (x - 49, 61), (x - 33, 45))


def stage(plate: Plate, key: str, title: str, phase: str, x: int):
    completed_edge = GREEN if key == "security" else CYAN
    edge = STATUS_COLORS.get(phase, completed_edge if phase == "completed" else QUIET)
    points = octagon(x)
    if phase == "running":
        glow = Plate(Image.new("RGBA", plate.image.size))
        glow.path(points, "#ff9a007f", 13)
        glow.path(points, "#ffac09e8", 5)
        layer = glow.image.filter(ImageFilter.GaussianBlur(3.4 * SCALE))
        plate.image.paste(layer, (0, 0), layer)

    plate.draw.polygon([scaled(point) for point in points], fill="#1b1009" if phase == "running" else CARD)
    plate.path(points, edge, 1.8 if phase == "running" else 1.15)
    if phase == "running":
        for y, left, right in ((42, -28, -10), (42, 8, 29), (122, -26, -13), (122, 11, 28)):
            plate.path([(x + left, y), (x + right, y)], GOLD_LIGHT, 1.3)
    icon(plate, key, x, 62, edge)
    plate.label(x, 86, title, size=14, anchor="mm")
    if phase == "completed":
        plate.circle(x, 108, 7.5, fill=GREEN)
        plate.path([(x - 3.5, 108), (x - 1, 111), (x + 4.1, 105)], "#103b32", 1.8)
    else:
        plate.circle(x, 108, 7.5, outline=edge, width=1.5)
        if phase == "skipped":
            plate.path([(x - 3, 108), (x + 3, 108)], QUIET, 1.4)
        elif phase in {"failed", "cancelled", "blocked"}:
            plate.path([(x - 2.5, 105.5), (x + 2.5, 110.5)], edge, 1.3)
            plate.path([(x + 2.5, 105.5), (x - 2.5, 110.5)], edge, 1.3)


def striped_progress(plate: Plate, percent: float, stripe_offset: int, right: int):
    left, top, bottom = 22, 164, 181
    plate.rounded((left, top, right, bottom), 8, outline=RIM, fill="#07121a")
    end = left + round((right - left) * max(0, min(percent, 100)) / 100)
    if end <= left:
        return
    # Clip the diagonal bands to the live fill and its rounded ends.
    width, height = scaled((end - left, bottom - top))
    stripe = Image.new("RGB", (width, height), AMBER)
    brush = ImageDraw.Draw(stripe)
    pitch = 24 * SCALE
    for x in range(-height + stripe_offset * SCALE - pitch, width, pitch):
        brush.polygon(((x + height, 0), (x + height + 9 * SCALE, 0),
                       (x + 9 * SCALE, height), (x, height)), fill=AMBER_SHADOW)
    brush.line((0, 1, width, 1), fill=GOLD_LIGHT, width=1)
    mask = Image.new("L", stripe.size)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, width - 1, height - 1), radius=8 * SCALE, fill=255)
    plate.image.paste(stripe, scaled((left, top)), mask)


def render(labels: tuple[tuple[str, str], ...], data: PipelineReadout,
           *, fill: float | None = None, stripe_offset: int = 0, width: int = WIDTH) -> "Image.Image":
    plate = Plate(width=width)
    right = width - 507  # The progress bar takes the room left by the fixed readouts beside it.
    plate.rounded((1, 1, width - 2, HEIGHT - 2), 13, outline="#365666", width=2)
    plate.rounded((2, 2, width - 3, HEIGHT - 3), 12, outline=RIM, fill=SURFACE)
    plate.path([(width - 3, 15), (width - 3, HEIGHT - 16)], "#80c9d8")
    plate.path([(15, 32), (width - 15, 32)], RULE)
    plate.path([(15, 133), (width - 15, 133)], RULE)
    icon(plate, "path", 27, 16, GOLD)
    plate.label(47, 16, "Pipeline Execution", GOLD_LIGHT, size=17, bold=True)
    word = {"running": "Running...", "needs_review": "Needs review"}.get(data.status, data.status.title())
    status_color = GREEN if data.status in {"completed", "running"} else STATUS_COLORS.get(data.status, MUTED)
    plate.label(width - 20, 16, f"[ {word} ]", status_color, size=16, anchor="rm")
    step = (width - 178) / max(1, len(labels) - 1)
    centers = [round(89 + step * index) for index in range(len(labels))]
    for index, (x, (key, description), phase) in enumerate(zip(centers, labels, data.stages)):
        stage(plate, key, description, phase, x)
        if index + 1 < len(centers):
            icon(plate, "arrow", (x + centers[index + 1]) // 2, 81, TEXT)

    icon(plate, "repair", 31, 149, MUTED)
    plate.label(49, 150, data.message, size=14, limit=right - 3)
    striped_progress(plate, data.percent if fill is None else fill, stripe_offset, right)
    plate.label(right + 17, 172, f"{data.percent}%", size=16, bold=True)
    plate.path([(right + 78, 142), (right + 78, 180)], RIM)
    plate.path([(right + 309, 142), (right + 309, 180)], RIM)
    icon(plate, "files", right + 109, 151, MUTED)
    plate.label(right + 128, 151, f"Files:  {data.files}")
    icon(plate, "diff", right + 109, 174, MUTED)
    plate.label(right + 128, 173, "Changes:")
    plate.label(right + 242, 173, f"+{data.added}", GREEN, anchor="rm")
    plate.label(right + 286, 173, f"−{data.removed}", RED, anchor="rm")
    icon(plate, "clock", right + 348, 156, MUTED)
    hours, seconds = divmod(data.elapsed, 3600)
    minutes, seconds = divmod(seconds, 60)
    plate.label(right + 367, 156, "Elapsed:", MUTED, size=13)
    plate.label(right + 483, 156, f"{hours:02d}:{minutes:02d}:{seconds:02d}", size=13, anchor="rm")
    return plate.image

