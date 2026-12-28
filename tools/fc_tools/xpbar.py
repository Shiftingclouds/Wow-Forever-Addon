"""Draws the colours of the experience bar and writes them as TGA files.

    python -m fc_tools.xpbar          writes into ForeverCompendium/Art/Xp

Each is a strip that begins again where it ends, so it can run for ever. "light" is white, with soft waves of
light in it, and takes its one colour in the game. The rainbow and the nebula are those of the edges and of
the cast bar. "shade" lies behind the words. Nothing here is hand-made; change a number and run it again.
"""
import math
import sys
from pathlib import Path

from fc_tools import art
from fc_tools.night import rainbow_at

OUT = art.ART_DIR / "Xp"
WIDE, HIGH = 256, 8


def _rgb(text):
    return [tuple(int(c[i:i + 2], 16) / 255 for i in (0, 2, 4)) for c in text.split()]


STRIPS = {
    "aurora": "1fb89a 45e0a0 7af0b8 4cc4e8 6a78f0 9a5cf0 6a78f0 35b8d0",
    "fire": "7a1408 c02a0c f06a18 ffb038 ffd870 ffb038 f06a18 b82410",
    "frost": "2a5cc0 4a90e8 8accff d8f2ff 8accff 5aa0f0 3a70d0 2f62c4",
    "gold": "8a5a14 c88a22 f0bc48 ffe69a f0bc48 d09428 a06a18 90601a",
    "purple": "3c1a8a 6a30d0 9a58f8 c896ff 9a58f8 7a3ce0 5226b0 421e96",
    "pink": "a02a78 d84a9c ff80c0 ffc4e0 ff8ad0 d860c8 b040a8 a03088",
    "forest": "1a6a34 2f9a44 6ccc50 b8ec70 6ccc50 38a858 208048 1c7038",
    "light": "a8a8a8 c4c4c4 ececec ffffff ececec c4c4c4 a8a8a8 a0a0a0",
}


def _strip(colours):
    def pixel(x, y):
        shade = 1.06 - .3 * abs((y + .5) / HIGH - .36)          # a little light on its upper half
        wave = 1 + .06 * math.sin(6 * math.pi * x / WIDE)
        return (*(round(255 * min(1, c * shade * wave)) for c in rainbow_at(colours, (x + .5) / WIDE)), 255)
    return art._tga(WIDE, HIGH, pixel)


def _shade():
    """Behind the words: whole in the middle, gone at both ends."""
    def pixel(x, y):
        t = min(1, min(x + .5, WIDE - x - .5) / (WIDE * .22))
        return (255, 255, 255, round(255 * t * t * (3 - 2 * t)))
    return art._tga(WIDE, HIGH, pixel)


def images():
    return {**{name: _strip(_rgb(colours)) for name, colours in STRIPS.items()}, "shade": _shade()}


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
