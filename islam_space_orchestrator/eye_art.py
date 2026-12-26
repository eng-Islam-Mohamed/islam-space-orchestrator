"""The red eye: the opening scene, the quick start and the agents screen all draw this one.

It is drawn in heat, from 0 (black) to 255 (white), on square points. A terminal cell holds two of them, one above the other.
"""

import math
import random

# Heat from 0 to 255: black, blood red, ember, fire, white.
STOPS = ((0, (3, 1, 3)), (45, (44, 2, 8)), (95, (118, 4, 12)), (150, (208, 18, 14)), (195, (255, 92, 22)),
         (228, (255, 186, 74)), (255, (255, 246, 220)))


def heat_colour(value):
    for (a, low), (b, high) in zip(STOPS, STOPS[1:]):
        if value <= b:
            part = (value - a) / (b - a)
            return tuple(round(x + (y - x) * part) for x, y in zip(low, high))
    return STOPS[-1][1]


PALETTE = [heat_colour(value) for value in range(256)]
HEX = ["#%02x%02x%02x" % colour for colour in PALETTE]


def clamp(x, low=0.0, high=1.0):
    return low if x < low else high if x > high else x


def ease(t, start, end):
    """From 0 to 1 between two moments, soft at both ends."""
    x = clamp((t - start) / (end - start))
    return x * x * (3 - 2 * x)


def noise(size, steps, seed):
    """A closed ring of smooth random values from 0 to 1."""
    pick = random.Random(seed)
    ring = [0.0] * size
    total = 0.0
    for step, weight in steps:
        knots = [pick.random() for _ in range(step)]
        for i in range(size):
            at = i * step / size
            k = int(at)
            f = at - k
            f = f * f * (3 - 2 * f)
            ring[i] += weight * (knots[k % step] * (1 - f) + knots[(k + 1) % step] * f)
        total += weight
    return [v / total for v in ring]


def cells(px, width, height):
    """Column, row, sign and style of every cell that holds heat. Points below zero are empty and stay see-through."""
    for row in range(height // 2):
        for column in range(width):
            top, low = px[row * 2 * width + column], px[(row * 2 + 1) * width + column]
            if top < 0 and low < 0:
                continue
            top, low = top & ~3, low & ~3  # Fewer different colours, so fewer changes to send.
            if low < 0:
                yield column, row, "▀", HEX[top]
            elif top < 0:
                yield column, row, "▄", HEX[low]
            elif top == low:
                yield column, row, "█", HEX[top]
            else:
                yield column, row, "▀", f"{HEX[top]} on {HEX[low]}"


class Eye:
    """An eye in a field of width x height points. a and b are half its width and half its height when it is open."""

    def __init__(self, width, height, cx, cy, a, b):
        self.width, self.cx, self.cy, self.a, self.b = width, cx, cy, a, b
        self.r = b * 0.98  # The iris.
        self.fibres = noise(512, ((11, 1), (37, 1.2), (90, 1.4)), 5)
        self.flames = [clamp((v - 0.30) / 0.42) ** 1.3 for v in noise(256, ((9, 1), (23, 0.9), (51, 0.7)), 8)]
        self.veins = noise(512, ((40, 1), (97, 1.3), (171, 0.8)), 31)
        self.glow = [math.exp(-d / 4 / (b * 0.21)) for d in range(400)]
        self.rim = [math.exp(-d / 4 / 0.95) for d in range(60)] + [0.0] * 340
        reach = int(b * 0.95)
        self.box = (max(0, int(cx - a - reach)), min(width, int(cx + a + reach) + 1),
                    max(0, int(cy - b - reach)), min(height, int(cy + b + reach) + 1))
        x0, x1, y0, y1 = self.box
        self.angle = {y: [int((math.atan2((y - cy) * 2, x - cx) / math.tau + 0.5) * 255) for x in range(x0, x1)] for y in range(y0, y1)}

    def draw(self, px, t, wide, gaze=(0.0, 0.0), slit=0.13, power=1.0, faint=5):
        """Put the eye into px, a list of width x height points. wide: 0 closed, 1 open. gaze: -1 to 1, across and down.
        The fire around the eye is left out where it is weaker than faint."""
        ix, iy = self.cx + gaze[0] * self.a * 0.36, self.cy + gaze[1] * self.b * 0.4 + self.b * 0.02
        r, breath = self.r, 0.5 + 0.5 * math.sin(t * 1.7)
        slit, tall = r * (slit + 0.03 * breath), r * 0.9
        x0, x1, y0, y1 = self.box
        w, a, b, cx, cy = self.width, self.a, self.b, self.cx, self.cy
        fibres, flames, veins, glow, rim = self.fibres, self.flames, self.veins, self.glow, self.rim
        drift, drift2 = int(t * 34), int(t * -21)
        flare = 0.85 + 0.15 * breath
        for x in range(x0, x1):
            u = (x - cx) / a
            if abs(u) < 1:
                bow = (1 - u * u) ** 1.38
                up, down = cy - b * wide * bow - 0.4 * bow, cy + b * 0.90 * wide * bow + 0.4 * bow
                fade = flare
            else:
                up = down = cy
                fade = max(0.0, 1 - (abs(u) - 1) * a / (b * 0.7)) ** 2 * flare
            for y in range(y0, y1):
                if up < y < down:
                    dx, dy = x - ix, y - iy
                    far = dx * dx + dy * dy
                    if far < r * r:
                        far = math.sqrt(far)
                        part = far / r
                        turn = int((math.atan2(dy, dx) / math.tau + 0.5) * 511)
                        thread = fibres[(turn + int(part * 9)) & 511] * 0.65 + fibres[(turn * 2 + drift) & 511] * 0.35
                        value = 262 - 150 * part + (thread - 0.5) * 190 * (0.35 + part * (1 - part) * 3)
                        if part > 0.84:
                            value *= 0.16 + 0.84 * (1 - part) / 0.16
                        bend = 1 - (dy / tall) ** 2
                        if bend > 0:
                            edge = abs(dx) - slit * bend
                            if edge < 0:
                                value = 0
                            elif edge < 1.3:
                                value = value + (255 - value) * (1.3 - edge) / 1.3
                        lx, ly = dx + r * 0.36, dy + r * 0.42
                        if lx * lx + ly * ly * 1.6 < (r * 0.13) ** 2:
                            value = 255  # The light in the eye.
                    else:
                        far = math.sqrt(far)
                        thread = veins[(int((math.atan2(dy, dx) / math.tau + 0.5) * 511) + int(3 * math.sin(far * 0.35))) & 511]
                        value = 30 + 24 * (1 - abs(u)) + 260 * max(0.0, thread - 0.54) * (0.4 + abs(u))
                        if far < r + 2.5:
                            value *= (far - r) / 2.5
                    near = min(y - up, (down - y) * 1.6)
                    if near < b * 0.28:
                        value *= 0.25 + 0.75 * near / (b * 0.28)
                    value += (205 - 95 * abs(u)) * rim[int(min(y - up, down - y) * 4)]
                else:
                    d = up - y if y <= up else y - down
                    if abs(u) >= 1:
                        d = math.hypot(d, (abs(u) - 1) * a)
                    at = self.angle[y][x - x0]
                    burn = flames[(at + drift) & 255] * 0.55 + flames[(at * 3 + drift2) & 255] * 0.45
                    lick = (0.42 + 1.9 * burn * burn) * (1.2 if y < cy else 0.8)
                    value = ((92 + 90 * burn) * glow[min(399, int(d * 4 / lick))] + (225 - 80 * min(1, abs(u))) * rim[min(399, int(d * 4))]) * fade
                value *= power
                if value >= faint or up < y < down:
                    px[y * w + x] = min(255, max(0, int(value)))
