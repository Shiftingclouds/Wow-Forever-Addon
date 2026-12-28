"""Draws the pictures of the cast bar and writes them as TGA files.

    python -m fc_tools.castbar        writes into ForeverCompendium/Art/Cast

A violet nebula and a dust of stars that drift (both repeat from left to right), the comet that flies at the
end of the fill and the meteors that chase it (eight pictures each, so they burn), and the bar's shape
with round ends (a rectangle needs no picture).
Nothing here is hand-made; change a number and run it again.
"""
import math
import sys
from pathlib import Path

from fc_tools import art
from fc_tools.night import Clouds, _ease, _random

OUT = art.ART_DIR / "Cast"
WIDE, HIGH = 512, 64
BAR = (400, 32)                 # the size the shape is drawn for; others stretch it a little
CORNER, INSET = 13, 1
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
TAIL = ((0, (255, 255, 255)), (.08, (255, 240, 170)), (.22, (255, 150, 150)), (.42, (255, 90, 220)), (.7, (150, 90, 255)), (1, (70, 90, 255)))
FRAMES = 8                       # of the comet and the meteor: two beside each other, four below


def _tail_colour(t):
    for (a, one), (b, two) in zip(TAIL, TAIL[1:]):
        if t <= b:
            return _mix(one, two, (t - a) / (b - a))
    return TAIL[-1][1]


def _sheet(width, height, frame):
    """frame(k) gives pixel(x, y) of the k-th picture; they lie two by two, the first at the top left."""
    drawn = []
    for k in range(FRAMES):
        pixel = frame(k)
        drawn.append([[pixel(x, y) for x in range(width)] for y in range(height)])
    return art._tga(width * 2, height * FRAMES // 2, lambda x, y: drawn[y // height * 2 + x // width][y % height][x % width])


COMET_HEAD = .84                 # where its head is, from the left of the picture


def comet():
    """A round head with a bow of light before it, and a burning tail of three strands that flows back."""
    width, height, hx = 256, 64, 256 * COMET_HEAD
    fire = Clouds(911, 1)

    def frame(k):
        flow = k / FRAMES

        def pixel(x, y):
            dx, dy = x + .5 - hx, y + .5 - height / 2
            r, s, v = math.hypot(dx, dy), max(0, -dx / hx), dy / (height / 2)
            colour, strength = (255, 255, 255), 0
            if dx < 4:
                flame = fire.at((s * 1.5 - flow) % 1, v * .22 + .5)
                wide = .24 + .52 * s + .5 * (flame - .5) * min(1, s * 3)
                body = math.exp(-(v / wide) ** 4) * (1 - s) ** .9 * (.4 + .9 * _span(flame, .3, .65))
                strands = 0
                for n in range(3):
                    way = (n - 1) * (.08 + .5 * s) + .12 * s * math.sin(math.tau * (s * 2 - flow) + n * 2.1)
                    strands = max(strands, math.exp(-((v - way) / (.05 + .04 * s)) ** 2) * (1 - s) ** 1.6)
                strength = min(1, body * .85 + strands * .8) * min(1, (4 - dx) / 8)
                colour = _mix(_tail_colour(min(1, s * 1.1 + .25 * abs(v))), (255, 255, 255), min(1, strands * .75))
            light = .8 * math.exp(-(r / 15) ** 2)                       # round the head
            bow = .75 * math.exp(-((math.hypot(dx * 1.1, dy) - 19) / 2.8) ** 2) * max(0, dx / (r + .01)) ** .8
            for add, tint in ((light, (255, 196, 240)), (bow, (190, 150, 255))):
                total = strength + add * (1 - strength)
                colour = _mix(colour, tint, add * (1 - strength) / total) if total > .001 else colour
                strength = total
            solid = min(1, max(0, 10 - r))                             # the head itself, lit from the front
            if solid:
                shade = min(1, max(0, .55 + (dx - dy * .4) / 14))
                colour = _mix(colour, _mix((255, 176, 120), (255, 255, 255), shade), solid)
                strength = max(strength, solid)
            rim = max(0, 1 - max(abs(v), 1 - (x + .5) / 8) ** 8) if x < 8 else max(0, 1 - v ** 8)
            return (*(round(c) for c in colour), round(255 * min(1, strength * rim)))
        return pixel
    return _sheet(width, height, frame)


def meteor():
    """A small one: a drop with a tail that flickers. Pale, so that it takes a colour in the game."""
    width, height, hx = 128, 32, 110
    fire = Clouds(515, 1)

    def frame(k):
        def pixel(x, y):
            dx, dy = x + .5 - hx, y + .5 - height / 2
            r, s, v = math.hypot(dx, dy), max(0, -dx / hx), dy / (height / 2)
            strength = 0
            if dx < 2:
                flame = fire.at((s * 1.5 - k / FRAMES) % 1, v * .2 + .5)
                wide = .3 * (1 - s) ** .7 + .04 + .16 * (flame - .5) * min(1, s * 4)
                strength = math.exp(-(v / max(.04, wide)) ** 2) * (1 - s) ** 1.3 * (.55 + .8 * flame) * min(1, (2 - dx) / 4)
            strength = max(strength, min(1, max(0, 5.2 - r)), .55 * math.exp(-(r / 9) ** 2))
            white = min(1, max(0, 1 - r / 26) + .25)
            return (*(round(c) for c in _mix((196, 186, 214), (255, 255, 255), white)), round(255 * min(1, strength) * max(0, 1 - v ** 8)))
        return pixel
    return _sheet(width, height, frame)


def head(size=64):
    """A star with four long rays and a soft light round it."""
    def pixel(x, y):
        a, b = abs(x + .5 - size / 2) / (size / 2), abs(y + .5 - size / 2) / (size / 2)
        r = math.hypot(a, b)
        rays = max(0, 1 - a) ** 2 * math.exp(-(b / .045) ** 2) + max(0, 1 - b) ** 2 * math.exp(-(a / .045) ** 2)
        light = min(1, math.exp(-(r / .13) ** 2) * 1.2 + .5 * math.exp(-(r / .33) ** 2) + .8 * rays) * max(0, 1 - r ** 3)
        return (*(round(c) for c in _mix((255, 150, 245), (255, 255, 255), min(1, light * 1.3))), round(255 * light))
    return art._tga(size, size, pixel)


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
    return {"nebula": nebula(), "dust": dust(), "comet": comet(), "meteor": meteor(), "head": head(),
            "shape": _shape(None), "edge": _shape(EDGE)}


def build(folder=OUT):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    drawn = images()
    for old in folder.glob("*.tga"):
        if old.stem not in drawn:
            old.unlink()
    for name, data in drawn.items():
        (folder / f"{name}.tga").write_bytes(data)
    return sorted(drawn)


def main(argv=None):
    print(f"wrote {len(build())} images to {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
