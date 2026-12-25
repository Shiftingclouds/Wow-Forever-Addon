"""Draws the small images the addon's look needs and writes them as TGA files.

    python -m fc_tools.art            writes into ForeverCompendium/Art

Every image is white (tinted in the game from the theme's colours) except the
rim, whose steel gradient is baked in. Shapes are 32 by 32 and are stretched
in the game as nine-slice textures: the corners keep their size, the edges
and the middle stretch. Nothing here is hand-made; change a number and run
the command again.
"""
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ART_DIR = ROOT / "ForeverCompendium" / "Art"

SIZE = 32
SAMPLES = 4                      # 4 x 4 samples per pixel smooth the curves
SIDE = 11 / 26                   # a card's side and bottom line against its bright top edge
RIM = ((0.0, (0xB4, 0xBE, 0xC9)), (0.3, (0x3C, 0x42, 0x4A)), (0.5, (0x11, 0x13, 0x17)),
       (0.7, (0x47, 0x4E, 0x57)), (1.0, (0xC6, 0xCF, 0xD9)))
HAIRLINE_END = 6 / 42            # the line under the title bar: faint ends, bright middle


def _inside(x, y, radius, inset, part, size=SIZE):
    """Is the point in a rounded square inset by `inset`? part "top" has no
    bottom (it runs on downward), "bottom" has no top."""
    x0, x1 = inset, size - inset
    y0 = -1e9 if part == "bottom" else inset
    y1 = 1e9 if part == "top" else size - inset
    if not (x0 <= x <= x1 and y0 <= y <= y1):
        return False
    r = max(radius - inset, 0)
    cx = min(max(x, x0 + r), x1 - r)
    cy = min(max(y, y0 + r), y1 - r)
    return (x - cx) ** 2 + (y - cy) ** 2 <= r * r


def _coverage(px, py, test):
    hit = 0
    for sy in range(SAMPLES):
        for sx in range(SAMPLES):
            if test(px + (sx + 0.5) / SAMPLES, py + (sy + 0.5) / SAMPLES):
                hit += 1
    return hit / (SAMPLES * SAMPLES)


def _tga(width, height, pixel):
    """pixel(x, y) -> (r, g, b, a) with y from the top; 32-bit, uncompressed, bottom-left origin."""
    out = bytearray(struct.pack("<BBBHHBHHHHBB", 0, 0, 2, 0, 0, 0, 0, 0, width, height, 32, 8))
    for y in range(height - 1, -1, -1):
        for x in range(width):
            r, g, b, a = pixel(x, y)
            out += bytes((b, g, r, a))
    return bytes(out)


def _shape(radius, kind, part="full", top_bright=False, size=SIZE):
    def test(x, y):
        if not _inside(x, y, radius, 0, part, size):
            return False
        return kind == "fill" or not _inside(x, y, radius, 1, part, size)

    def pixel(x, y):
        alpha = _coverage(x, y, test)
        if top_bright:
            # full strength on the top edge, easing to SIDE by the end of the corner curve
            lift = min(max(1 - (y + 0.5 - 1) / radius, 0), 1) if part != "bottom" else 0
            alpha *= SIDE + (1 - SIDE) * lift
        return 255, 255, 255, round(alpha * 255)
    return _tga(size, size, pixel)


def _gradient(t):
    for (t0, c0), (t1, c1) in zip(RIM, RIM[1:]):
        if t <= t1:
            f = (t - t0) / (t1 - t0)
            return tuple(round(c0[i] + (c1[i] - c0[i]) * f) for i in range(3))
    return RIM[-1][1]


def _rim(radius):
    def test(x, y):
        return _inside(x, y, radius, 0, "full") and not _inside(x, y, radius, 1, "full")

    def pixel(x, y):
        r, g, b = _gradient((x + 0.5 + y + 0.5) / (2 * SIZE))
        return r, g, b, round(_coverage(x, y, test) * 255)
    return _tga(SIZE, SIZE, pixel)


def _hairline():
    width = 64

    def pixel(x, y):
        t = 1 - abs((x + 0.5) / width * 2 - 1)
        alpha = HAIRLINE_END + (1 - HAIRLINE_END) * min(1, t * 1.1)
        return 255, 255, 255, round(alpha * 255)
    return _tga(width, 4, pixel)


def images():
    """name -> the bytes of its .tga file."""
    return {
        "fill11": _shape(11, "fill"),                      # window, helper, hover card
        "rim11": _rim(11),
        "fill8": _shape(8, "fill"),                        # a card
        "line8": _shape(8, "line", top_bright=True),
        "top8fill": _shape(8, "fill", "top"),              # a card drawn row by row in a list
        "top8line": _shape(8, "line", "top", top_bright=True),
        "bottom8fill": _shape(8, "fill", "bottom"),
        "bottom8line": _shape(8, "line", "bottom", top_bright=True),
        "fill9": _shape(9, "fill"),                        # tags, small buttons, search box
        "line9": _shape(9, "line"),
        "fill5": _shape(5, "fill"),                        # plain buttons
        "line5": _shape(5, "line"),
        "hairline": _hairline(),
    }


def build(folder=ART_DIR):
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
    names = build()
    print(f"wrote {len(names)} images to {ART_DIR}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
