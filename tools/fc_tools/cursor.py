"""Draws the pictures of the ribbon behind the mouse and writes them as TGA files.

    python -m fc_tools.cursor         writes into ForeverCompendium/Art/Cursor

All are white and take their colour in the game. Nothing here is hand-made; change a number and run it
again.
"""
import math
import sys
from pathlib import Path

from fc_tools import art
from fc_tools.night import Clouds

OUT = art.ART_DIR / "Cursor"
SIZE = 64
exp, hypot, pi = math.exp, math.hypot, math.pi


def _soft(d, blur=.03):
    """1 inside (d below nought), 0 outside, with an edge a little blurred."""
    return min(1, max(0, .5 - d / blur))


def _glowing(d, blur=.05, reach=.22, light=.45):
    return max(_soft(d, blur), light * exp(-(max(d, 0) / reach) ** 2 * 2.2))


def soft(x, y):
    r = hypot(x, y)
    return max(0, 1 - r) ** 2 * (1 + 2 * r)


def sparkle(x, y):
    r = hypot(x, y)
    rays = sum(max(0, 1 - abs(a)) ** 1.6 * exp(-(b / .05) ** 2) for a, b in ((x, y), (y, x)))
    return exp(-(r / .12) ** 2) + .35 * exp(-(r / .3) ** 2) + rays


def star(x, y):
    """A round-cornered star with five points."""
    x, y = x * 1.25, y * 1.25 + .05
    a = math.atan2(x, y) % (2 * pi / 5) - pi / 5
    r = hypot(x, y)
    px, py = r * math.cos(a), abs(r * math.sin(a))
    # the side runs from an inner corner (.3 out, in the middle) to a point (.72 out, a tenth round further)
    ax, ay, bx, by = .34, 0, .74 * math.cos(pi / 5), .74 * math.sin(pi / 5)
    ex, ey = bx - ax, by - ay
    side = ((px - ax) * ey - (py - ay) * ex) / hypot(ex, ey)
    return _glowing(side - .05)


def heart(x, y):
    x, y = abs(x) / 1.02, y / 1.02
    if x + y > 1:
        d = hypot(x - .25, y - .75) - math.sqrt(2) / 4
    else:
        k = max(x + y, 0) / 2
        d = min(hypot(x, y - 1), hypot(x - k, y - k)) * (1 if x > y else -1)
    return _glowing(d)


def _heart_up(x, y):
    return heart(x, y + .56)


def bubble(x, y):
    r = hypot(x, y)
    ring = exp(-((r - .72) / .06) ** 2) * (.65 + .35 * y)
    light = exp(-(hypot(x + .3, y - .32) / .13) ** 2) + .4 * exp(-(hypot(x - .33, y + .38) / .08) ** 2)
    return ring + light + (.13 if r < .72 else 0)


def flake(x, y):
    r, a = hypot(x, y), math.atan2(y, x)
    a = abs((a + pi / 6) % (pi / 3) - pi / 6)
    px, py = r * math.cos(a), r * math.sin(a)
    d = max(py, px - .82, -px)
    for at, long in ((.36, .2), (.58, .22)):
        t = min(max(((px - at) * .5 + py * .866), 0), long)
        d = min(d, hypot(px - at - t * .5, py - t * .866))
    return exp(-(d / .045) ** 2) + .25 * exp(-(r / .5) ** 2)


def flame(x, y):
    """A drop that narrows upward and leans a little."""
    t = (y + .8) / 1.6
    if not 0 < t < 1:
        return 0
    wide = (.5 * math.sqrt(max(0, 1 - ((t - .3) / .3) ** 2)) if t < .3 else .5 * (1 - (t - .3) / .7) ** 1.25) + .001
    v = (x - .12 * math.sin(t * 4)) / wide
    return exp(-abs(v) ** 2.6 * 1.6) * (1 - t) ** .25 * (.75 + .25 * min(1, abs(t - .25) * 3))


_clouds = Clouds(63, 1)


def puff(x, y):
    r = hypot(x, y)
    n = _clouds.at((x + 1) / 4 % 1, (y + 1) / 2)
    return max(0, 1 - r ** 1.6) ** 1.4 * min(1, max(0, .15 + 1.5 * (n - .25)))


def curtain(x, y):
    """A strip of northern light: sharp below, gone above, with folds in it."""
    t = (y + .92) / 1.84
    if not 0 < t < 1:
        return 0
    rays = .65 + .35 * math.cos(x * 19 + 2 * math.sin(x * 7))
    return min(1, t * 9) * (1 - t) ** 1.7 * max(0, 1 - x * x) ** 2 * rays


def spiral(x, y):
    """A small galaxy from above: two arms round a bright heart."""
    r, a = hypot(x, y), math.atan2(y, x)
    arm = (.5 + .5 * math.cos(2 * (a - 5.2 * math.sqrt(r + .02)))) ** 2.2
    return max(0, 1 - r) ** .9 * (.12 + .88 * arm) * .85 + .9 * exp(-(r / .13) ** 2)


def petal(x, y):
    t = (y + .75) / 1.5
    if not 0 < t < 1:
        return 0
    wide = .46 * math.sin(pi * t ** .8) ** .8
    notch = max(0, (t - .84) / .16) * exp(-(x / .1) ** 2)
    return _soft(abs(x) - wide, .1) * (1 - notch) * (.6 + .4 * t) * (1 - .3 * exp(-(x / .03) ** 2))


def leaf(x, y):
    t = (y + .8) / 1.6
    if not 0 < t < 1:
        return 0
    vein = max(exp(-(x / .025) ** 2), .7 * exp(-(((t * 5 - abs(x) * 3) % 1 - .5) / .09) ** 2))
    return _soft(abs(x) - .36 * math.sin(pi * t), .08) * (.62 + .38 * vein)


def rune(x, y):
    """A circle of signs for the arcane: two rings, twelve strokes, a star of two triangles."""
    r, a = hypot(x, y), math.atan2(y, x)
    line = max(exp(-((r - .9) / .025) ** 2), exp(-((r - .7) / .02) ** 2))
    part = (a / (2 * pi) * 12) % 1
    if .73 < r < .87:
        k = int(a / (2 * pi) * 12 + 12) % 12
        line = max(line, exp(-((part - .5 + (r - .8) * (2.4 if k % 2 else -2.4)) / .07) ** 2), exp(-((part - .28) / .05) ** 2) if k % 3 == 0 else 0)
    for turn in (0, pi):
        d = max(math.cos(a - turn - 2 * pi * i / 3) * r for i in range(3)) - .35
        line = max(line, exp(-(d / .022) ** 2) if r < .72 else 0)
    return line + .12 * exp(-(r / .5) ** 2)


def ring(x, y):
    d = abs(hypot(x, y) - .74)
    return exp(-(d / .045) ** 2) + .3 * exp(-(d / .15) ** 2)


def rings(x, y):
    """Two rings; the outer one is in three pieces, so that it can be seen to turn."""
    r, a = hypot(x, y), math.atan2(y, x)
    gap = min(1, max(0, (math.cos(3 * a) + .82) * 4))
    outer, inner = abs(r - .82), abs(r - .56)
    return (exp(-(outer / .035) ** 2) + .25 * exp(-(outer / .1) ** 2)) * gap + .8 * exp(-(inner / .03) ** 2) + .15 * exp(-(inner / .1) ** 2)


def flower(x, y):
    """Six petals, light at their edge."""
    r, a = hypot(x, y), math.atan2(y, x)
    edge = .5 + .32 * abs(math.cos(3 * a))
    d = r - edge
    return exp(-(d / .05) ** 2) + (.28 * (r / edge) ** 2 if d < 0 else .3 * exp(-(d / .12) ** 2)) + .6 * exp(-(r / .12) ** 2)


def moon(x, y):
    x, y = x * 1.1, y * 1.1
    return _glowing(max(hypot(x, y) - .72, .62 - hypot(x - .34, y - .14)))


PICTURES = {"flame": flame, "puff": puff, "curtain": curtain, "spiral": spiral,
            "ring": ring, "rings": rings, "flower": flower, "moon": moon,
            "soft": soft, "sparkle": sparkle, "star": star, "heart": _heart_up, "bubble": bubble, "flake": flake, 
            "petal": petal, "leaf": leaf, "rune": rune}


def _image(shape, size):
    def pixel(px, py):
        x, y = (px + .5) / size * 2 - 1, 1 - (py + .5) / size * 2
        rim = min(1, (1 - max(abs(x), abs(y))) * size / 6)          # nothing on the last pixels: it is turned round
        return 255, 255, 255, round(255 * min(1, max(0, shape(x, y))) * max(0, rim))
    return art._tga(size, size, pixel)


def _ribbon(width=8, height=32):
    """A piece of the ribbon: the same all along, soft at both sides, a little light in the middle."""
    def pixel(px, py):
        y = abs((py + .5) / height * 2 - 1)
        return 255, 255, 255, round(255 * max(0, 1 - (y / .94) ** 2.4))
    return art._tga(width, height, pixel)


def images():
    drawn = {name: _image(shape, 128 if name in ("rune", "ring", "rings", "flower", "spiral", "puff", "curtain") else SIZE) for name, shape in PICTURES.items()}
    return {**drawn, "ribbon": _ribbon()}


def build(folder=OUT):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    drawn = images()
    for old in folder.glob("*.tga"):            # the folder is all ours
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
