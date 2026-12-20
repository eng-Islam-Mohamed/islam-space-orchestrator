"""High-contrast terminal typography and reference astronaut artwork."""

from functools import lru_cache
from pathlib import Path
from zlib import decompress

from rich.text import Text

BACKGROUND = "#04080c"
ART_PATH = Path(__file__).with_name("terminal-art.dat")
QUADRANTS = " ▘▝▀▖▌▞▛▗▚▐▜▄▙▟█"
FONT = {
    "A": ("0110", "1001", "1001", "1111", "1001", "1001"),
    "C": ("0111", "1000", "1000", "1000", "1000", "0111"),
    "E": ("1111", "1000", "1110", "1000", "1000", "1111"),
    "H": ("1001", "1001", "1111", "1001", "1001", "1001"),
    "I": ("111", "010", "010", "010", "010", "111"),
    "L": ("1000", "1000", "1000", "1000", "1000", "1111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001"),
    "O": ("0110", "1001", "1001", "1001", "1001", "0110"),
    "P": ("1110", "1001", "1110", "1000", "1000", "1000"),
    "R": ("1110", "1001", "1110", "1010", "1001", "1001"),
    "S": ("0111", "1000", "0110", "0001", "0001", "1110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100"),
}


def quadrants(pixels, columns: int, rows: int) -> Text:
    result = Text(no_wrap=True, overflow="crop")
    for line in range(rows):
        if line:
            result.append("\n")
        for column in range(columns):
            colors = [pixels(column * 2 + x, line * 2 + y) for y in range(2) for x in range(2)]
            mask = sum((1 << bit) for bit, color in enumerate(colors) if color)
            result.append(QUADRANTS[mask], next((color for color in colors if color), ""))
    return result


@lru_cache(maxsize=1)
def astronaut() -> Text:
    width, height = 256, 126
    data = decompress(ART_PATH.read_bytes())

    def sample(column: int, row: int) -> str:
        x0, x1 = column * width // 52, (column + 1) * width // 52
        y0, y1 = row * height // 14, (row + 1) * height // 14
        pixels = [data[(y * width + x) * 3:(y * width + x) * 3 + 3]
                  for y in range(y0, y1) for x in range(x0, x1)]
        lit = [rgb for rgb in pixels if max(rgb) > 42]
        if not lit or len(lit) * 4 < len(pixels):
            return ""
        values = [min(255, round(sum(rgb[channel] for rgb in lit) / len(lit) * 1.25 / 8) * 8)
                  for channel in range(3)]
        return "#{:02x}{:02x}{:02x}".format(*values)

    return quadrants(sample, 26, 7)


@lru_cache(maxsize=10)
def lettering(width: int = 79) -> Text:
    """Use cell-aligned strokes so the lettering stays readable at terminal resolution."""
    pixels = {}
    cursor = 0
    stride = 2 if width >= 75 else 1
    for word, tint in (("ISLAM SPACE", "#f3f6f3"), ("ORCHESTRATOR", "#ffbb4f")):
        for letter in word:
            if letter == " ":
                cursor += 4
                continue
            glyph = FONT[letter]
            for row, stroke in enumerate(glyph):
                for column, bit in enumerate(stroke):
                    if bit == "1":
                        pixels[cursor + column + (5 - row) // 2, row] = tint
            cursor += len(glyph[0]) + stride
        cursor += 4
    if cursor + 12 < width * 2:
        for x, y in [(1, 4), (2, 2), (3, 1), (4, 3), (5, 1), (6, 0), (7, 4),
                     (8, 3), (9, 2), (10, 1), (10, 0), (3, 5), (5, 4), (6, 2)]:
            pixels[cursor + x, y] = "#ffbb4f"
        cursor += 12
    return quadrants(lambda x, y: pixels.get((x, y), ""), min(width, max(1, (cursor + 1) // 2)), 3)

