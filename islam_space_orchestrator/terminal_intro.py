"""An interruptible launch screen drawn with terminal cells."""

from math import cos, pi, sin
from time import monotonic

from rich.text import Text
from textual.app import ComposeResult
from textual.binding import Binding
from textual.screen import ModalScreen
from textual.widgets import Static

from .banner import lettering
from .pipeline_display import CYAN, GOLD, GOLD_LIGHT, MUTED

INTRO_DURATION = 1.25
INTRO_FRAME_INTERVAL = 1 / 24
ORBIT_HEIGHT = 7


class LaunchScreen(ModalScreen):
    BINDINGS = [Binding("enter,escape", "skip", "Skip intro", show=False, priority=True)]

    def compose(self) -> ComposeResult:
        yield Static("", id="launch-art")

    def on_mount(self) -> None:
        self.started = monotonic()
        self.set_interval(INTRO_FRAME_INTERVAL, self.draw_frame)
        self.draw_frame()

    def action_skip(self) -> None:
        if self.is_active:
            self.dismiss()

    def draw_frame(self) -> None:
        fraction = min(1.0, (monotonic() - self.started) / INTRO_DURATION)
        if fraction >= 1:
            self.action_skip()
            return
        width = min(67, max(16, self.size.width - 4))
        cells = [[(" ", "") for _ in range(width)] for _ in range(ORBIT_HEIGHT)]
        center = width // 2
        radius = min(20, center - 2)
        for index in range(15):
            x = (index * 31 + 7) % width
            y = (index * 13) % ORBIT_HEIGHT
            cells[y][x] = ("·", MUTED)
        for index in range(100):
            angle = 2 * pi * index / 100
            x = round(center + radius * cos(angle))
            y = round(3 + 2.7 * sin(angle))
            cells[y][x] = ("·", CYAN)
        for index in range(7):
            angle = 2 * pi * fraction - index * 0.085
            x = round(center + radius * cos(angle))
            y = round(3 + 2.7 * sin(angle))
            cells[y][x] = ("◆" if index == 0 else "•", GOLD_LIGHT if index < 3 else GOLD)

        frame = Text(no_wrap=True)
        for row in cells:
            for character, style in row:
                frame.append(character, style)
            frame.append("\n")
        if width >= 58:
            for line in lettering(width).split():
                frame.append(" " * ((width - len(line)) // 2))
                lit = round(len(line) * min(1, 0.25 + fraction))
                line.stylize(MUTED, lit)
                frame.append_text(line)
                frame.append("\n")
        else:
            name = "ISLAM SPACE ORCHESTRATOR" if width >= 24 else "ISLAM SPACE"
            frame.append(name.center(width), f"bold {GOLD}")
            frame.append("\n")
        frame.append("\n")
        track = min(32, width)
        filled = round(track * (1 - (1 - fraction) ** 2))
        frame.append(" " * ((width - track) // 2))
        frame.append("━" * filled, GOLD)
        frame.append("─" * (track - filled), MUTED)
        frame.append("\n")
        frame.append("Enter / Esc to skip".center(width), MUTED)
        self.query_one("#launch-art", Static).update(frame)
