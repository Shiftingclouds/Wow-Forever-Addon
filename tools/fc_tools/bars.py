"""Draws the button shapes of the action bars and writes them as TGA files.

    python -m fc_tools.bars           writes into ForeverCompendium/Art/Bars

For each shape: `fill` (cuts the picture of the spell, and is the shade of a cooldown), `thin` and
`bold` (the edge). All are white and take their colour in the game. Each shape is a distance: how far
a point is outside of it, below nought inside. Nothing here is hand-made; change a number and run it
again.
"""
import math
import sys
from pathlib import Path

from fc_tools import art

OUT = art.ART_DIR / "Bars"
SIZE = 128
HALF = SIZE / 2 - 2             # two empty pixels round it: a mask must end in nothing
EDGES = {"thin": 4.2, "bold": 8}


def _polygon(sides, turn, corner):
    """A regular polygon with rounded corners; turn: the direction of its first side, in degrees."""
    reach = (HALF - corner) * math.cos(math.pi / sides)
    normals = [(math.cos(math.radians(turn + 360 * i / sides)), math.sin(math.radians(turn + 360 * i / sides))) for i in range(sides)]
    ends = []
    for i in range(sides):
        at = math.radians(turn + 360 * (i + .5) / sides)
        ends.append(((HALF - corner) * math.cos(at), (HALF - corner) * math.sin(at)))

    def distance(x, y):
        inside = max(nx * x + ny * y - reach for nx, ny in normals)
        if inside <= 0:
            return inside - corner
        best = 1e9
        for i in range(sides):
            (ax, ay), (bx, by) = ends[i - 1], ends[i]
            px, py, ex, ey = x - ax, y - ay, bx - ax, by - ay
            t = min(max((px * ex + py * ey) / (ex * ex + ey * ey), 0), 1)
            best = min(best, math.hypot(px - t * ex, py - t * ey))
        return best - corner
    return distance


def _box(corner):
    def distance(x, y):
        dx, dy = abs(x) - HALF + corner, abs(y) - HALF + corner
        return math.hypot(max(dx, 0), max(dy, 0)) + min(max(dx, dy), 0) - corner
    return distance


SHAPES = {
    "diamond": _polygon(4, 45, 5),
    "round": lambda x, y: math.hypot(x, y) - HALF,
    "hexagon": _polygon(6, 0, 6),
    "octagon": lambda x, y: _octagon(x, y),
    "soft": _box(26),
}


def _octagon(x, y):
    """A square with its corners cut: it fills the button's sides, as a regular one would not."""
    return max(abs(x) - HALF, abs(y) - HALF, (abs(x) + abs(y)) / math.sqrt(2) - HALF * 1.12)


def _alpha(distance):
    return round(255 * min(max(.5 - distance, 0), 1))


def _image(alpha_at):
    return art._tga(SIZE, SIZE, lambda x, y: (255, 255, 255, alpha_at(x + .5 - SIZE / 2, y + .5 - SIZE / 2)))


def images():
    out = {}
    for name, distance in SHAPES.items():
        out[f"{name}-fill"] = _image(lambda x, y: _alpha(distance(x, y)))
        for edge, thick in EDGES.items():
            out[f"{name}-{edge}"] = _image(lambda x, y: max(0, _alpha(distance(x, y)) - _alpha(distance(x, y) + thick)))
    # light from above, on the upper half: strong at the top, gone by the middle; cut by the shape
    out["shine"] = art._tga(SIZE, SIZE, lambda x, y: (255, 255, 255, round(150 * max(0, 1 - (y + 10 * math.cos(math.pi * (x / SIZE - .5))) / (SIZE * .55)) ** 1.6)))
    return out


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
