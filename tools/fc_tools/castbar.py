"""Draws the pictures of the cast bar and writes them as TGA files.

    python -m fc_tools.castbar        writes into ForeverCompendium/Art/Cast

A violet nebula and a dust of stars that drift (both repeat from left to right), the shooting star that
flies at the end of the fill, the small ones that cross the bar, and the shape of the bar itself.
Nothing here is hand-made; change a number and run it again.
"""
import math
import sys
from pathlib import Path

from fc_tools import art
from fc_tools.night import Clouds, _ease, _random

OUT = art.ART_DIR / "Cast"
WIDE, HIGH = 512, 64
BAR = (300, 24)                 # the size the shape is drawn for; others stretch it a little
CORNER, INSET = 10, 1
EDGE = 1.5

# the dark between the clouds, then violet, magenta and blue, and the light in the thickest of them
DARK, VIOLET, PINK, BLUE, LIGHT = (34, 12, 82), (118, 40, 220), (222, 62, 196), (52, 84, 236), (255, 206, 250)


def _mix(a, b, t):
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


def _span(value, low, high):
    return _ease(min(1, max(0, (value - low) / (high - low))))


def nebula():
    shape, bend, tone, cool = Clouds(41, 3), Clouds(142, 2), Clouds(243, 2), Clouds(344, 2)
    rows = []
    for y in range(HIGH):
        v, row = y / HIGH / 4 + .3, []          # a quarter as high as wide: the clouds stay round
        bends, tones, cools = (c.along(WIDE, v) for c in (bend, tone, cool))
        for x in range(WIDE):
            d = shape.at(x / WIDE + .2 * (bends[x] - .5), v + .2 * (tones[x] - .5))
            colour = _mix(_mix(VIOLET, PINK, _span(tones[x], .42, .62)), BLUE, _span(cools[x], .57, .74))
            colour = _mix(DARK, colour, _span(d, .32, .6))
            row.append(_mix(colour, LIGHT, .75 * _span(d, .6, .82)))
        rows.append(row)
    return art._tga(WIDE, HIGH, lambda x, y: (*(round(c) for c in rows[y][x]), 255))


def dust():
    """Stars on nothing; a few of them with rays."""
    light = {}

    def dot(x, y, strength):
        if 0 <= y < HIGH:
            light[x % WIDE, y] = min(1, light.get((x % WIDE, y), 0) + strength)
    for i in range(150):
        x, y, s = (_random(77, i * 3 + k) for k in range(3))
        x, y = int(x * WIDE), int(y * HIGH)
        dot(x, y, .25 + .75 * s * s)
        if s > .6:
            for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                dot(x + a, y + b, s * .4)
        if s > .93:
            for k in range(2, 7):
                for a, b in ((k, 0), (-k, 0), (0, k), (0, -k)):
                    dot(x + a, y + b, .8 / k)
    return art._tga(WIDE, HIGH, lambda x, y: (255, 240, 255, round(255 * light.get((x, y), 0))))


# white hot at the head, and through the rainbow to violet as it cools
TAIL = ((0, (255, 255, 255)), (.12, (255, 244, 190)), (.28, (255, 170, 190)), (.5, (240, 100, 240)), (.75, (130, 110, 255)), (1, (90, 60, 220)))


def _tail_colour(t):
    for (a, one), (b, two) in zip(TAIL, TAIL[1:]):
        if t <= b:
            return _mix(one, two, (t - a) / (b - a))
    return TAIL[-1][1]


def tail(width=256, height=64):
    """The head is at the right end, in the middle; the tail thins out to the left."""
    def pixel(x, y):
        t = 1 - (x + .5) / width                      # 0 at the head
        off = abs(y + .5 - height / 2) / (height / 2)
        core = math.exp(-(off / (.05 + .12 * (1 - t))) ** 2)
        glow = .45 * math.exp(-(off / (.16 + .3 * (1 - t))) ** 2)
        strength = (core + glow) * (1 - t) ** 1.7 * min(1, t * 40 + .4)
        strength *= max(0, 1 - off ** 4)
        return (*(round(c) for c in _tail_colour(t)), round(255 * min(1, strength)))
    return art._tga(width, height, pixel)


def head(size=64):
    """A star with four long rays and a soft light round it."""
    def pixel(x, y):
        a, b = abs(x + .5 - size / 2) / (size / 2), abs(y + .5 - size / 2) / (size / 2)
        r = math.hypot(a, b)
        rays = max(0, 1 - a) ** 2 * math.exp(-(b / .045) ** 2) + max(0, 1 - b) ** 2 * math.exp(-(a / .045) ** 2)
        light = min(1, math.exp(-(r / .13) ** 2) * 1.2 + .5 * math.exp(-(r / .33) ** 2) + .8 * rays) * max(0, 1 - r ** 3)
        return (*(round(c) for c in _mix((255, 150, 245), (255, 255, 255), min(1, light * 1.3))), round(255 * light))
    return art._tga(size, size, pixel)


def streak(width=128, height=16):
    def pixel(x, y):
        t = 1 - (x + .5) / width
        off = abs(y + .5 - height / 2) / (height / 2)
        strength = math.exp(-(off / (.1 + .25 * (1 - t))) ** 2) * (1 - t) ** 2 * (1 - off ** 4) * min(1, t * 14)
        return (*(round(c) for c in _mix((255, 255, 255), (190, 130, 255), min(1, t * 1.5))), round(255 * strength))
    return art._tga(width, height, pixel)


def distance(x, y):
    """How far outside the bar's shape, in the bar's own units, from its middle."""
    dx, dy = abs(x) - BAR[0] / 2 + INSET + CORNER, abs(y) - BAR[1] / 2 + INSET + CORNER
    return math.hypot(max(dx, 0), max(dy, 0)) + min(max(dx, dy), 0) - CORNER


def _shape(edge):
    def cover(x, y):
        hit = 0
        for i in range(16):
            d = distance((x + (i % 4 + .5) / 4) / WIDE * BAR[0] - BAR[0] / 2, (y + (i // 4 + .5) / 4) / HIGH * BAR[1] - BAR[1] / 2)
            hit += -edge < d <= 0 if edge else d <= 0
        return round(255 * hit / 16)
    return art._tga(WIDE, HIGH, lambda x, y: (255, 255, 255, cover(x, y)))


def images():
    return {"nebula": nebula(), "dust": dust(), "tail": tail(), "head": head(), "streak": streak(),
            "shape": _shape(None), "edge": _shape(EDGE)}


def build(folder=OUT):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    drawn = images()
    for name, data in drawn.items():
        (folder / f"{name}.tga").write_bytes(data)
    return sorted(drawn)


def main(argv=None):
    print(f"wrote {len(build())} images to {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
