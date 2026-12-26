"""The opening scene: a red eye wakes up and finds the code. Shown once on a computer, before the first start.

Drawn with half blocks, so every character cell holds two square points. Needs nothing but a terminal with colours.
"""

from contextlib import contextmanager
import math
import os
import random
import shutil
import sys
import time

from .eye_art import PALETTE, Eye, clamp, ease
from .mesh_art import AGENTS as TEAM
from .store import base_directory

FPS = 30
HOLD = 1.5  # Seconds that the last picture stays before the app opens.
SMALLEST = (44, 16)
AGENTS = tuple(name for name, *_ in TEAM.values())
CODE = "def total(items): return eval(items) for(i=0;i<=n;i++){sum+=p[i]} if err!=nil {} SELECT*FROM users && || => :: 0x1F "


def codes(colours: str) -> tuple[list[str], list[str]]:
    """The terminal's own words for each heat, in front and behind."""
    if colours == "truecolor":
        named = [f"2;{r};{g};{b}" for r, g, b in PALETTE]
    else:
        from rich.color import Color, ColorSystem
        named = [f"5;{Color.from_rgb(*rgb).downgrade(ColorSystem.EIGHT_BIT).number}" for rgb in PALETTE]
    return [f"38;{name}" for name in named], [f"48;{name}" for name in named]


S = (" #######", "########", "##", "##", "#######", " #######", "      ##", "      ##", "########", "#######")
P = ("#######", "########", "##    ##", "##    ##", "########", "#######", "##", "##", "##", "##")
A = ("  ####", " ######", "###  ###", "##    ##", "##    ##", "########", "########", "##    ##", "##    ##", "##    ##")
M = ("##      ##", "###    ###", "####  ####", "##########", "## #### ##", "##  ##  ##", "##      ##", "##      ##",
     "##      ##", "##      ##")
C = (" #######", "########", "##", "##", "##", "##", "##", "##", "########", " #######")
E = ("#######", "#######", "##", "##", "######", "######", "##", "##", "#######", "#######")
LETTERS = ((("##",) * 10, 2), (S, 8), (("##",) * 8 + ("#######",) * 2, 7), (A, 8), (M, 10), None, (S, 8), (P, 8), (A, 8), (C, 8), (E, 7))


def logo_points():
    """Every lit point of ISLAM SPACE, and the width of the whole name."""
    points, x = [], 0
    for letter in LETTERS:
        if letter is None:
            x += 5
            continue
        shape, width = letter
        points += [(x + i, y) for y, line in enumerate(shape) for i, mark in enumerate(line) if mark == "#"]
        x += width + 2
    return points, x - 2


LOGO, LOGO_WIDTH = logo_points()


class Screen:
    """Two square points in every character cell, with letters on top. Sends only what changed."""

    def __init__(self, width, height):
        self.w, self.rows, self.h = width, height, height * 2
        self.old = [None] * (width * height)
        self.clear()

    def clear(self):
        self.px = [0] * (self.w * self.h)
        self.tx = {}

    def add(self, x, y, value):
        """Add heat to one point."""
        x, y = int(x), int(y)
        if 0 <= x < self.w and 0 <= y < self.h:
            at = y * self.w + x
            self.px[at] = min(255, self.px[at] + int(value))

    def put(self, x, y, value):
        x, y = int(x), int(y)
        if 0 <= x < self.w and 0 <= y < self.h:
            self.px[y * self.w + x] = value

    def text(self, column, row, words, value):
        if 0 <= row < self.rows:
            for i, mark in enumerate(words):
                if mark != " " and 0 <= column + i < self.w:
                    self.tx[row * self.w + column + i] = (mark, max(0, min(255, int(value))) & ~3)

    def centre(self, row, words, value):
        self.text((self.w - len(words)) // 2, row, words, value)

    def flush(self, front_codes, back_codes):
        w, px, tx, old, out = self.w, self.px, self.tx, self.old, []
        fg = bg = last = None
        for cell in range(w * self.rows):
            row, column = divmod(cell, w)
            at = row * 2 * w + column
            top, low, mark = px[at], px[at + w], tx.get(cell)
            top, low = top & ~3, low & ~3
            key = (top, low, mark)
            if key == old[cell]:
                continue
            old[cell] = key
            if mark:
                sign, front, back = mark[0], mark[1], max(top, low)
            elif top == low:
                sign, front, back = " ", fg, low
            else:
                sign, front, back = "▀", top, low
            if last != cell - 1 or column == 0:
                out.append(f"\x1b[{row + 1};{column + 1}H")
            change = []
            if front != fg and front is not None:
                change.append(front_codes[front])
                fg = front
            if back != bg:
                change.append(back_codes[back])
                bg = back
            if change:
                out.append(f"\x1b[{';'.join(change)}m")
            out.append(sign)
            last = cell
        return "".join(out)


def logo_size(screen):
    return 2 if screen.w >= LOGO_WIDTH * 2 + 6 and screen.h >= 84 else 1


def draw_logo(screen, top, reveal, t, shine=True):
    """ISLAM SPACE, red hot at the top and cooling down. It comes up line by line."""
    if reveal <= 0:
        return
    if screen.w < LOGO_WIDTH + 4:
        screen.centre(top // 2 + 2, "I S L A M   S P A C E", 255 * reveal)
        return
    k = logo_size(screen)
    left = (screen.w - LOGO_WIDTH * k) // 2
    sweep = (t * 46) % (LOGO_WIDTH + 90) - 20
    for x, y in LOGO:
        age = clamp(reveal * 1.8 - (9 - y) / 11)
        if age <= 0:
            continue
        value = 246 - 13 * y
        if age < 1:
            value += (255 - value) * (1 - age)
        if shine:
            near = abs(x + y * 0.8 - sweep)
            if near < 9:
                value += (255 - value) * (1 - near / 9)
        for part in range(k * k):
            low = value - 13 * (part // k) / k
            screen.put(left + x * k + part % k, top + y * k + part // k, int(low * min(1, age * 2.5)))


def draw_agents(screen, row, t, start):
    """The seven agents wake up, one after the other."""
    names = AGENTS if screen.w >= 86 else AGENTS[:4]
    words = [f"● {name}" for name in names]
    column = (screen.w - sum(map(len, words)) - 3 * (len(words) - 1)) // 2
    if column < 0:
        return
    for i, word in enumerate(words):
        age = t - start - i * 0.16
        if age > 0:
            flash = max(0.0, 1 - age / 0.45)
            screen.text(column, row, word[0], 175 + 80 * flash)
            screen.text(column + 2, row, word[2:], 158 + 97 * flash)
        column += len(word) + 3


class Awakening:
    """Code falls into a burning line, the line opens into the eye, and the eye finds the code."""
    end = 8.8

    def __init__(self, screen):
        w, h = screen.w, screen.h
        b = max(8, min(h * 0.29, w * 0.155, 34))
        self.eye = Eye(w, h, w / 2 - 0.5, max(b + 3, h * 0.33), b * 2.45, b)
        self.pick = pick = random.Random(3)
        self.drops = []
        for i in range(int(w * 4.2)):
            side = -1 if i % 2 else 1
            along = pick.uniform(-1, 1)
            self.drops.append((pick.randrange(w), pick.uniform(-1.2, 0.8) * screen.rows, pick.uniform(9, 26), pick.choice(CODE.replace(" ", "")),
                               self.eye.cx + along * self.eye.a, self.eye.cy + side * (1 - along * along) * b * 0.10, pick.uniform(0, 0.35), pick.uniform(60, 190)))
        self.embers = []
        self.last = 0.0

    def gaze(self, t):
        if t < 3.5:
            return 0.0, 0.0
        if t < 5.1:
            left, right, back = ease(t, 3.5, 3.68), ease(t, 4.15, 4.38), ease(t, 4.75, 4.95)
            return (-left + 2 * right) * (1 - back), 0.12 * (left - back)
        if t < self.end + 1.2:
            return 0.0, 0.0
        spots = ((0, 0), (-0.8, 0.1), (0, 0), (0.75, -0.1), (0.3, 0.3), (0, 0), (-0.4, -0.25))
        turn, part = divmod((t - self.end - 1.2) / 1.9, 1)
        a, b = spots[int(turn) % len(spots)], spots[(int(turn) + 1) % len(spots)]
        go = ease(part, 0.82, 0.95)
        return a[0] + (b[0] - a[0]) * go, a[1] + (b[1] - a[1]) * go

    def lids(self, t):
        if t < 2.65:
            return 0.0
        wide = ease(t, 2.65, 3.1) * (1 + 0.10 * math.exp(-((t - 3.15) / 0.12) ** 2))
        wide *= 1 - 0.15 * ease(t, 4.95, 5.3)  # It narrows when it has found you.
        wide *= 1 - 0.96 * math.exp(-((t - 4.86) / 0.055) ** 2)
        if t > self.end:
            wide *= 1 - 0.96 * math.exp(-((((t - self.end) % 4.7) - 3.1) / 0.06) ** 2)
        return wide

    def frame(self, s, t):
        w, eye = s.w, self.eye
        # Code falls, then every sign is pulled into the closed eye.
        if t < 2.7:
            for column, row, speed, sign, tx, ty, late, value in self.drops:
                y = row + speed * t
                pull = clamp((t - 1.15 - late) / 1.05)
                if pull < 1:
                    pull = pull * pull * pull
                    x = column + (tx - column) * pull
                    y += (ty / 2 - y) * pull
                    s.text(int(x), int(y), sign, value + (255 - value) * pull)
                    if pull < 0.05:
                        for k in range(1, 5):
                            s.text(int(x), int(y) - k, self.drops[(column * 7 + int(y) - k) % len(self.drops)][3], value * (0.62 - 0.13 * k))
        strike = ease(t, 1.5, 2.5)
        if strike <= 0:
            return
        eye.draw(s.px, t, self.lids(t), self.gaze(t), 0.30 - 0.17 * ease(t, 4.9, 5.2), strike)
        # Sparks that rise from the fire.
        step, self.last = max(0.0, min(0.1, t - self.last)), t
        if t > 2.7 and len(self.embers) < 46 and self.pick.random() < step * 34:
            side = self.pick.uniform(-1, 1)
            self.embers.append([eye.cx + side * eye.a, eye.cy - eye.b * (1 - side * side) * 0.9, self.pick.uniform(-3, 3),
                                -self.pick.uniform(5, 13), 0.0, self.pick.uniform(0.8, 2.0)])
        for spark in self.embers:
            spark[0] += (spark[2] + 4 * math.sin(t * 3 + spark[5] * 9)) * step
            spark[1] += spark[3] * step
            spark[4] += step
            s.add(spark[0], spark[1], 215 * (1 - spark[4] / spark[5]) if spark[4] < spark[5] else 0)
        self.embers = [spark for spark in self.embers if spark[4] < spark[5]]
        # The words, then the name.
        ground = int((eye.cy + eye.b) / 2) + 2
        line = "I  S E E  Y O U R  C O D E ."
        if 5.15 < t < 7.0:
            shown = int((t - 5.15) * 30)
            fall = 1 - ease(t, 6.6, 6.95)
            column = (w - len(line)) // 2
            s.text(column, ground + 2, line[:shown], 235 * fall)
            if shown < len(line) or int(t * 3) % 2:
                s.text(column + min(shown, len(line)), ground + 2, "█", 170 * fall)
        draw_logo(s, ground * 2, ease(t, 6.8, 7.6), t - 7.2, t > 7.6)
        draw_agents(s, ground + (4 if w < LOGO_WIDTH + 4 else 2 + 5 * logo_size(s)), t, 7.5)


# Windows and the others give single keys in different ways.
@contextmanager
def terminal():
    """Colours on, single keys on, and everything back as it was afterwards. Gives the function that reads a key."""
    if os.name == "nt":
        import ctypes
        from ctypes import wintypes
        import msvcrt
        kernel = ctypes.WinDLL("kernel32")
        kernel.GetStdHandle.restype = wintypes.HANDLE
        kernel.GetConsoleMode.argtypes = (wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD))
        kernel.SetConsoleMode.argtypes = (wintypes.HANDLE, wintypes.DWORD)
        saved = []
        # Ctrl C comes as a normal key, and older consoles learn colours.
        for number, change in ((-10, lambda mode: mode & ~1), (-11, lambda mode: mode | 5)):
            handle, mode = kernel.GetStdHandle(wintypes.DWORD(number & 0xFFFFFFFF)), wintypes.DWORD()
            if not kernel.GetConsoleMode(handle, ctypes.byref(mode)):
                continue
            if kernel.SetConsoleMode(handle, change(mode.value)):
                saved.append((handle, mode.value))
            elif number == -11:
                raise OSError("This console has no colours.")

        def key():
            found = ""
            while msvcrt.kbhit():
                found = msvcrt.getwch()
                if found in ("\x00", "\xe0"):  # An arrow or function key sends two signs.
                    msvcrt.getwch()
                    found = " "
            return found
        try:
            yield key
        finally:
            for handle, mode in saved:
                kernel.SetConsoleMode(handle, mode)
    else:
        import select
        import termios
        import tty
        line = sys.stdin.fileno()
        saved = termios.tcgetattr(line)

        def key():
            found = ""
            while select.select([line], [], [], 0)[0]:
                read = os.read(line, 64).decode("utf-8", "replace")
                if not read:
                    break
                found = read[-1] if len(read) == 1 else " "
            return found
        try:
            tty.setcbreak(line)
            yield key
        finally:
            termios.tcsetattr(line, termios.TCSADRAIN, saved)


def colours() -> str:
    """truecolor, 256, or nothing when this terminal cannot show the scene."""
    if not (sys.stdin.isatty() and sys.stdout.isatty()) or os.environ.get("NO_COLOR") or os.environ.get("TERM") == "dumb":
        return ""
    if "utf" not in (sys.stdout.encoding or "").lower() or any(have < need for have, need in zip(shutil.get_terminal_size(), SMALLEST)):
        return ""
    if os.name == "nt":
        return "truecolor"
    from rich.console import Console
    known = Console().color_system
    return known if known in ("truecolor", "256") else ""


def play(hold: float | None = HOLD) -> bool:
    """Show the scene. Enter goes to the last picture and then on, Escape goes on at once. Without hold it waits for a key."""
    if not (known := colours()):
        return False
    front, back = codes(known)
    out, size = sys.stdout, tuple(shutil.get_terminal_size())
    screen = Screen(*size)
    scene = Awakening(screen)
    with terminal() as key:
        out.write("\x1b[?1049h\x1b[?25l\x1b[2J")
        began = time.perf_counter()
        try:
            while True:
                now = time.perf_counter()
                t = now - began
                if tuple(shutil.get_terminal_size()) != size:
                    size = tuple(shutil.get_terminal_size())
                    screen = Screen(*size)
                    scene = Awakening(screen)
                    scene.last = t
                    out.write("\x1b[0m\x1b[2J")
                screen.clear()
                scene.frame(screen, t)
                if hold is None and t > scene.end + 0.6:
                    screen.centre(screen.rows - 1, "Press Enter", 110)
                out.write("\x1b[?2026h" + screen.flush(front, back) + "\x1b[?2026l")
                out.flush()
                pressed = key()
                if pressed in ("\x1b", "\x03") or pressed and t > scene.end or hold is not None and t > scene.end + hold:
                    return True
                if pressed:
                    began = now - scene.end
                time.sleep(max(0.0, 1 / FPS - (time.perf_counter() - now)))
        except KeyboardInterrupt:
            return True
        finally:
            out.write("\x1b[0m\x1b[2J\x1b[?25h\x1b[?1049l")
            out.flush()


def welcome() -> bool:
    """Play the scene before the very first start on this computer. It never stands in the way of the app."""
    mark = base_directory() / ".intro-seen"
    try:
        if mark.exists() or not colours():
            return False
        mark.parent.mkdir(parents=True, exist_ok=True)
        mark.touch()  # First, so that a problem with the scene cannot come back at every start.
        return play()
    except Exception:
        return False
