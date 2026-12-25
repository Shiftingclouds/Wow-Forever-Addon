"""Draws the pictures of the Night Sky look and writes them as TGA files.

    python -m fc_tools.night          writes into ForeverCompendium/Art/Night

Two star skies, the running rainbow, the corners it turns, rounded shapes, the
stars that say "have" and "missing", the shine of the main button and the soft
glows. All but the skies and the rainbow are white and take their colour in the
game. The skies are the ones of the chosen design: the same sums, in the same
order, as design/mockups/suggested/art/make-sky.mjs, so they come out the same
to the last pixel. Nothing here is hand-made; change a number and run the
command again. The skies take a few seconds.
"""
import json
import math
import sys
from array import array
from pathlib import Path

from fc_tools import art

ROOT = art.ROOT
OUT = art.ART_DIR / "Night"
PAINTED = art.ART_DIR / "Painted"
TOKENS = ROOT / "design" / "tokens.json"

# The two skies ---------------------------------------------------------------------

STAR_COLOURS = ((214, 220, 255), (190, 170, 255), (255, 236, 196))
# ramp: the dark between the clouds, then the two cloud colours. The bright sky
# is behind one card at a time and is drawn at full size; the dim one is behind
# lists and menu bars and is half as large, to keep the folder small.
SKIES = {
    "sky-lit": {"seed": 7, "ramp": ((12, 8, 38), (64, 42, 190), (36, 74, 196)),
                "lo": .40, "hi": .68, "stars": 420, "big": 9, "size": (1024, 512)},
    "sky-dim": {"seed": 23, "ramp": ((8, 6, 22), (38, 27, 108), (24, 42, 112)),
                "lo": .42, "hi": .72, "stars": 340, "big": 5, "size": (512, 256)},
}
OCTAVES = (1, 2, 4, 8, 16)


def _random(seed, n):
    """The n-th number (from 0) of the design's random sequence for this seed."""
    s = (seed + (n + 1) * 0x6D2B79F5) & 0xFFFFFFFF
    t = ((s ^ s >> 15) * (1 | s)) & 0xFFFFFFFF
    t = (t + (t ^ t >> 7) * (61 | t) & 0xFFFFFFFF) ^ t
    return (t ^ t >> 14) / 4294967296


def _ease(t):
    return t * t * (3 - 2 * t)


class Clouds:
    """Five layers of smooth noise that repeat at the picture's edges."""

    def __init__(self, seed, cells):
        self.layers = []
        for i, k in enumerate(OCTAVES):
            across, down = cells * 2 * k, cells * k
            grid = array("f", (_random(seed + i * 17, n) for n in range(across * down)))
            rows = [list(grid[j * across:(j + 1) * across]) for j in range(down)]
            self.layers.append((rows, across, down, .5 ** (i + 1)))

    def at(self, u, v):
        total = 0
        for rows, across, down, weight in self.layers:
            x, y = u * across, v * down
            a, b = math.floor(x), math.floor(y)
            q, w = x - a, y - b
            q, w = q * q * (3 - 2 * q), w * w * (3 - 2 * w)
            top, low = rows[b % down], rows[(b + 1) % down]
            a, c = a % across, (a + 1) % across
            total += ((top[a] * (1 - q) + top[c] * q) * (1 - w)
                      + (low[a] * (1 - q) + low[c] * q) * w) * weight
        return total / .97

    def along(self, width, v):
        """at(x / width, v) for a whole line of the picture, which is quicker."""
        out = [0] * width
        for rows, across, down, weight in self.layers:
            y = v * down
            b = math.floor(y)
            w = _ease(y - b)
            top, low = rows[b % down], rows[(b + 1) % down]
            for px in range(width):
                x = px / width * across
                a = math.floor(x)
                q = x - a
                q = q * q * (3 - 2 * q)
                c = (a + 1) % across
                out[px] += ((top[a] * (1 - q) + top[c] * q) * (1 - w)
                            + (low[a] * (1 - q) + low[c] * q) * w) * weight
        return [t / .97 for t in out]


class Sky:
    """One of SKIES; row(y) draws any one line of it on its own."""

    def __init__(self, name, size=None):
        spec = SKIES[name]
        self.width, self.height = size or spec["size"]
        self.spec, seed = spec, spec["seed"]
        self.shape, self.bend = Clouds(seed, 3), Clouds(seed + 101, 2)
        self.lift, self.tone = Clouds(seed + 203, 2), Clouds(seed + 307, 2)
        self._stars(seed + 9)

    def _stars(self, seed):
        self.seed, self.dots = seed, {}
        faint = min(1, self.width * 1.4 / 1024)      # a star is one pixel: larger, so weaker, in a small sky
        n = 0

        def draw():
            nonlocal n
            n += 1
            return _random(seed, n - 1)

        def dot(x, y, strength, colour):
            self.dots.setdefault(y % self.height, []).append((x % self.width, strength * faint, colour))

        for _ in range(self.spec["stars"]):
            x, y = int(draw() * self.width), int(draw() * self.height)
            strength = .15 + .6 * draw() ** 2
            colour = STAR_COLOURS[int(draw() * 3)]
            dot(x, y, strength, colour)
            if strength > .5:
                for q, z in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    dot(x + q, y + z, strength * .35, colour)
        for _ in range(self.spec["big"]):
            x, y = int(draw() * self.width), int(draw() * self.height)
            colour = STAR_COLOURS[int(draw() * 3)]
            dot(x, y, 1, colour)
            for k in range(1, 5):
                for q, z in ((k, 0), (-k, 0), (0, k), (0, -k)):
                    dot(x + q, y + z, .75 / (k * k * .7 + .3), colour)
        self.drawn = n                       # the grain goes on from here in the same sequence

    def row(self, y):
        """The line's colours, r g b r g b ..., as bytes."""
        spec, width, v = self.spec, self.width, y / self.height
        dark, one, two = spec["ramp"]
        lo, span = spec["lo"], spec["hi"] - spec["lo"]
        bend, lift, tone = (c.along(width, v) for c in (self.bend, self.lift, self.tone))
        light = array("f", bytes(width * 12))
        at = self.shape.at
        for x in range(width):
            d = at(x / width + .22 * (bend[x] - .5), v + .4 * (lift[x] - .5))
            t = _ease(min(1, max(0, (d - lo) / span)))
            m = min(1, max(0, (tone[x] - .35) / .3))
            for c in range(3):
                cloud = one[c] * (1 - m) + two[c] * m
                light[x * 3 + c] = dark[c] * (1 - t) + cloud * t
        for x, strength, colour in self.dots.get(y, ()):
            for c in range(3):
                light[x * 3 + c] += (colour[c] - light[x * 3 + c]) * strength
        first = self.drawn + y * width * 3
        return bytes(int(max(0, min(255, value + (_random(self.seed, first + i) - .5) * 1.6)))
                     for i, value in enumerate(light))

    def file(self):
        rows = [self.row(y) for y in range(self.height)]
        return art._tga(self.width, self.height, lambda x, y: (*rows[y][x * 3:x * 3 + 3], 255))


# The running rainbow -----------------------------------------------------------------

LAPS = 8                 # the strip holds the rainbow this many times over (Theme.motion.laps)
LAP = 64                 # pixels for one rainbow


def rainbow_at(colours, at):
    """The colour at a place (0 to 1, round and round) of an even rainbow."""
    place = at % 1 * len(colours)
    i = int(place)
    a, b, f = colours[i % len(colours)], colours[(i + 1) % len(colours)], place - i
    return [a[c] + (b[c] - a[c]) * f for c in range(3)]


BAND = 4                 # rows of the strip; the bold edge is drawn over all of them (Theme.layout.trimBand)


def _rainbow(thick=BAND):
    """The edge's rainbow, over and over. A side of a card always finds an unbroken
    piece of it, wherever the colours have run to, so nothing has to wrap round.
    With a thickness its rows are as strong as those of a corner of that thickness,
    so that a quarter of a pixel looks the same on the sides as in the corners."""
    colours = json.loads(TOKENS.read_text(encoding="utf-8"))["rainbow"]["edge"]

    def pixel(x, y):
        strength = min(1, max(0, thick - y))
        return (*(round(v * 255) for v in rainbow_at(colours, (x + .5) / LAP)), round(strength * 255))
    return art._tga(LAP * LAPS, BAND, pixel)


# Corners -----------------------------------------------------------------------------

CORNER = 16
# The running edge: 2 pixels, or 2.25 for a tile that is pointed at; and 1 while the
# edge of a chosen switch stands still. The key is how the pictures are named.
THICK = {"1": 1, "2": 2, "225": 2.25}
RIMS = (5, 9, 11, 13, 17)      # corners that only ever have the thin edge


def _corner(test, size=CORNER):
    """A top left corner; the game turns it for the other three."""
    return art._tga(size, size, lambda x, y: (255, 255, 255, round(art._coverage(x, y, test) * 255)))


def _cut(radius):
    """What a square picture has to lose to fit a rounded corner."""
    return _corner(lambda x, y: x <= radius and y <= radius and not art._inside(x, y, radius, 0, "full"))


def _arc(radius, thick):
    """The piece of a running edge that goes round the corner. The game shows it up to
    the radius only; the line runs on past that, so that the smoothing at the cut finds
    more line there and not an empty column."""
    return _corner(lambda x, y: art._inside(x, y, radius, 0, "full") and not art._inside(x, y, radius, thick, "full"),
                   2 * CORNER if radius > CORNER else CORNER)


# Stars -------------------------------------------------------------------------------

STAR = 32
# one side of the four-pointed star of the design, on its 24-unit square, tip to tip
SIDE = ((12, 1.5), (13, 8), (16, 11), (22.5, 12))
# The hollow star's line, as parts of a side: one dash goes round each point and
# reaches this far along both its sides, and a shorter one sits in the middle.
POINT_DASH, SIDE_DASH = .27, .24


def _star_outline(steps=24):
    """Points along the outline with how far along its side each is, 0 to 1."""
    pts = []
    for i in range(steps + 1):
        t = i / steps
        k = ((1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t * t * (1 - t), t ** 3)
        pts.append((sum(k[j] * SIDE[j][0] for j in range(4)), sum(k[j] * SIDE[j][1] for j in range(4))))
    far = [0]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        far.append(far[-1] + math.sqrt((x1 - x0) ** 2 + (y1 - y0) ** 2))
    out = []
    for _turn in range(4):
        out += [(x, y, f / far[-1]) for (x, y), f in zip(pts[:-1], far)]
        pts = [(24 - y, x) for x, y in pts]                      # a quarter turn, clockwise
    return out


def _star(filled):
    outline = _star_outline()
    lines = list(zip(outline, outline[1:] + outline[:1]))
    reach = 1.7 / 2 if filled else 2.2 / 2

    def near(x, y):
        """Is the point on the line, and on a dash of it?"""
        closest, along = reach * reach, None
        for (x0, y0, at0), (x1, y1, at1) in lines:
            u, v = x1 - x0, y1 - y0
            t = min(1, max(0, ((x - x0) * u + (y - y0) * v) / (u * u + v * v)))
            far = (x - x0 - u * t) ** 2 + (y - y0 - v * t) ** 2
            if far <= closest:
                closest, along = far, at0 + ((at1 or 1) - at0) * t
        if along is None or filled:
            return along is not None
        return min(along, 1 - along) <= POINT_DASH or abs(along - .5) <= SIDE_DASH / 2

    def within(x, y):
        odd = False
        for (x0, y0, _), (x1, y1, _) in zip(outline, outline[1:] + outline[:1]):
            if (y0 > y) != (y1 > y) and x < x0 + (y - y0) / (y1 - y0) * (x1 - x0):
                odd = not odd
        return odd

    def test(x, y):
        x, y = x * 24 / STAR, y * 24 / STAR
        return filled and within(x, y) or near(x, y)
    return art._tga(STAR, STAR, lambda x, y: (255, 255, 255, round(art._coverage(x, y, test) * 255)))


# The main button's shine ---------------------------------------------------------------

BUTTON_HEIGHT = 38       # Theme.layout.mainButton
BUTTON_RADIUS = 10


def _button():
    """The upper colour of the main button, fading out over the lower one. Stretched as
    a nine-slice only the middle grows, so the fade is drawn as it will be at full height."""
    size, r = art.SIZE, BUTTON_RADIUS
    grow = (BUTTON_HEIGHT - 2 * r) / (size - 2 * r)

    def pixel(x, y):
        row = y + .5
        if row > r:
            row = r + (min(row, size - r) - r) * grow + max(0, row - (size - r))
        cover = art._coverage(x, y, lambda px, py: art._inside(px, py, r, 0, "full"))
        return 255, 255, 255, round(cover * (1 - row / BUTTON_HEIGHT) * 255)
    return art._tga(size, size, pixel)


# The light round a button, the shadow under a pop-up, and what makes a button look raised.
# All three are stretched as nine-slices, so everything that changes lies in their corners.
HALO = {"size": 64, "out": 8, "cut": 18, "radius": 8}         # Theme.layout.haloOut, haloCut
SHADOW = {"size": 64, "out": 18, "cut": 30, "radius": 10}     # Theme.layout.shadowOut, shadowCut


def _outside(x, y, size, out, radius):
    """How far a place is outside a rounded square that begins `out` pixels in; negative inside."""
    half = size / 2
    dx, dy = abs(x - half) - (half - out - radius), abs(y - half) - (half - out - radius)
    away = (max(dx, 0) ** 2 + max(dy, 0) ** 2) ** .5 + min(max(dx, dy), 0)
    return away - radius


def _halo():
    """Strongest at the button's edge; gone after 8 pixels outside and 6 inside."""
    def pixel(x, y):
        d = _outside(x + .5, y + .5, HALO["size"], HALO["out"], HALO["radius"])
        strength = 1 - d / HALO["out"] if d > 0 else 1 + d / 6
        return 255, 255, 255, round(255 * max(0, strength) ** 1.7)
    return art._tga(HALO["size"], HALO["size"], pixel)


def _shadow():
    def pixel(x, y):
        d = _outside(x + .5, y + .5, SHADOW["size"], SHADOW["out"], SHADOW["radius"])
        return 0, 0, 0, round(210 * max(0, min(1, 1 - d / SHADOW["out"])) ** 1.6)
    return art._tga(SHADOW["size"], SHADOW["size"], pixel)


def _bevel(radius, size=art.SIZE):
    """Light on the upper edge and shade on the lower one, each gone within the corner."""
    def pixel(x, y):
        cover = art._coverage(x, y, lambda px, py: art._inside(px, py, radius, 0, "full", size))
        light, shade = max(0, 1 - (y + .5) / radius), max(0, 1 - (size - y - .5) / radius)
        if light > 0:
            return 255, 255, 255, round(255 * .26 * light * cover)
        return 0, 0, 0, round(255 * .5 * shade * cover)
    return art._tga(size, size, pixel)


# Glows -------------------------------------------------------------------------------

GLOW = 32
SPREAD = 1.4             # a glow is drawn this much larger than its icon (Theme.layout.iconGlow)


def _read_alpha(path):
    raw = path.read_bytes()
    width, height = raw[12] | raw[13] << 8, raw[14] | raw[15] << 8
    rows = [raw[18 + y * width * 4 + 3:18 + (y + 1) * width * 4:4] for y in range(height)]
    return width, height, rows[::-1]


def _blur(rows, times):
    size = len(rows)
    for _ in range(times):
        for _pass in range(2):
            rows = [[(row[x - 1] if x else 0) / 4 + row[x] / 2 + (row[x + 1] if x < size - 1 else 0) / 4
                     for x in range(size)] for row in rows]
            rows = [list(column) for column in zip(*rows)]
    return rows


def _glow(alpha_at):
    """A soft light in the shape of alpha_at(u, v), which is asked over the icon's square."""
    n = art.SAMPLES

    def spot(px, py):
        total = 0
        for sy in range(n):
            for sx in range(n):
                u = ((px + (sx + .5) / n) / GLOW - .5) * SPREAD + .5
                v = ((py + (sy + .5) / n) / GLOW - .5) * SPREAD + .5
                if 0 <= u < 1 and 0 <= v < 1:
                    total += alpha_at(u, v)
        return total / (n * n)
    rows = _blur([[spot(x, y) for x in range(GLOW)] for y in range(GLOW)], 5)

    def pixel(x, y):
        edge = min(x, y, GLOW - 1 - x, GLOW - 1 - y)              # gone before the picture ends
        return 255, 255, 255, round(min(1, rows[y][x] * 1.5) * min(1, edge / 3) * 255)
    return art._tga(GLOW, GLOW, pixel)


def _painted_glow(path):
    width, height, rows = _read_alpha(path)
    return _glow(lambda u, v: rows[int(v * height)][int(u * width)] / 255)


# The light behind a landscape painting: SCENE pixels, and how far it reaches past the
# painting, as a part of its width and height (Theme.layout.sceneGlow on 384 by 192).
SCENE = (128, 64)
REACH = 24
LANDSCAPES = ("gate", "valley")


def _scene_glow(path):
    width, height, rows = _read_alpha(path)
    across, down = SCENE
    wide, high = 384 + 2 * REACH, 192 + 2 * REACH

    def spot(px, py):
        u = ((px + .5) / across * wide - REACH) / 384
        v = ((py + .5) / down * high - REACH) / 192
        return rows[int(v * height)][int(u * width)] / 255 if 0 <= u < 1 and 0 <= v < 1 else 0
    light = [[spot(x, y) for x in range(across)] for y in range(down)]
    for _ in range(6):
        for _pass in range(2):
            light = [[(row[x - 1] if x else 0) / 4 + row[x] / 2 + (row[x + 1] if x < len(row) - 1 else 0) / 4
                      for x in range(len(row))] for row in light]
            light = [list(column) for column in zip(*light)]

    def pixel(x, y):
        edge = min(x, y, across - 1 - x, down - 1 - y)
        return 255, 255, 255, round(min(1, light[y][x] * 1.6) * min(1, edge / 3) * 255)
    return art._tga(across, down, pixel)


# All of them ---------------------------------------------------------------------------

def images():
    """name -> the bytes of its .tga file, for all but the skies (which take a while)."""
    out = {
        "rainbow": _rainbow(), "rainbow225": _rainbow(THICK["225"]),
        "star": _star(True), "star-hollow": _star(False),
        "button": _button(), "halo": _halo(), "shadow": _shadow(),
        "glow": _glow(lambda u, v: 1),
    }
    for radius in (10, 12):
        out[f"fill{radius}"] = art._shape(radius, "fill")
        out[f"line{radius}"] = art._shape(radius, "line")
        out[f"cut{radius}"] = _cut(radius)
    for radius, size in ((13, art.SIZE), (17, 64)):              # buttons and fields with round ends
        out[f"fill{radius}"] = art._shape(radius, "fill", size=size)
        out[f"line{radius}"] = art._shape(radius, "line", size=size)
    for radius in (8, 10, 12):
        for name, thick in THICK.items():
            out[f"arc{radius}x{name}"] = _arc(radius, thick)
    for radius in RIMS:
        out[f"arc{radius}x1"] = _arc(radius, 1)
    for radius in (5, 9, 10, 13, 17):
        out[f"bevel{radius}"] = _bevel(radius, 64 if radius == 17 else art.SIZE)
    for path in sorted(PAINTED.glob("*.tga")):
        out[f"glow-{path.stem}"] = (_scene_glow if path.stem in LANDSCAPES else _painted_glow)(path)
    return out


def build(folder=OUT):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    drawn = images()
    for name in SKIES:
        drawn[name] = Sky(name).file()
    for old in folder.glob("*.tga"):
        if old.stem not in drawn:
            old.unlink()
    for name, data in drawn.items():
        (folder / f"{name}.tga").write_bytes(data)
    return sorted(drawn)


def main(argv=None):
    names = build()
    print(f"wrote {len(names)} images to {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
