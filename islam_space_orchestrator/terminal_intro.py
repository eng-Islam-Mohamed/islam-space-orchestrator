"""The quick start: the red eye opens, the name lights up, and the app is there."""

from functools import lru_cache
from math import exp
from time import monotonic

from rich.segment import Segment
from rich.style import Style
from textual.app import ComposeResult
from textual.binding import Binding
from textual.screen import ModalScreen
from textual.strip import Strip
from textual.widget import Widget

from .awakening import Screen, draw_logo
from .eye_art import HEX, Eye, ease

INTRO_DURATION = 1.5
INTRO_FRAME_INTERVAL = 1 / 24


@lru_cache(maxsize=4096)
def paint(front: int, back: int) -> Style:
    return Style(color=HEX[front], bgcolor=HEX[back])


class Wake(Widget):
    """The eye at the moment t."""

    scene: Screen | None = None

    def show(self, t: float) -> None:
        width, rows = self.size
        if width < 1 or rows < 1:
            return
        if self.scene is None or (self.scene.w, self.scene.rows) != (width, rows):
            self.scene = Screen(width, rows)
            b = max(5, min(rows * 0.52, width * 0.14, 30))
            self.eye = Eye(width, rows * 2, width / 2 - 0.5, max(b + 2, rows * 0.72), b * 2.45, b)
        scene, eye = self.scene, self.eye
        scene.clear()
        wide = ease(t, 0.08, 0.38) * (1 + 0.1 * exp(-((t - 0.42) / 0.09) ** 2)) * (1 - 0.12 * ease(t, 0.6, 0.8))
        eye.draw(scene.px, t + 20, wide, slit=0.3 - 0.17 * ease(t, 0.55, 0.8), power=ease(t, -0.1, 0.12))
        ground = int((eye.cy + eye.b) / 2) + 2
        draw_logo(scene, ground * 2, ease(t, 0.4, 0.95), (t - 0.5) * 2.2)
        self.refresh()

    def render_line(self, y: int) -> Strip:
        scene = self.scene
        if scene is None or y >= scene.rows:
            return Strip.blank(self.size.width, paint(0, 0))
        above, below = y * 2 * scene.w, (y * 2 + 1) * scene.w
        line = []
        for x in range(scene.w):
            top, low = scene.px[above + x] & ~3, scene.px[below + x] & ~3
            mark = scene.tx.get(y * scene.w + x)
            line.append(Segment(mark[0], paint(mark[1], low)) if mark else Segment("▀", paint(top, low)))
        return Strip(line, scene.w).simplify()


class LaunchScreen(ModalScreen):
    BINDINGS = [Binding("enter,escape", "skip", "Skip intro", show=False, priority=True)]

    def compose(self) -> ComposeResult:
        yield Wake(id="launch-art")

    def on_mount(self) -> None:
        self.started = monotonic()
        self.set_interval(INTRO_FRAME_INTERVAL, self.draw_frame)

    def action_skip(self) -> None:
        if self.is_active:
            self.dismiss()

    def draw_frame(self) -> None:
        t = monotonic() - self.started
        if t >= INTRO_DURATION:
            self.action_skip()
        else:
            self.query_one(Wake).show(t)
