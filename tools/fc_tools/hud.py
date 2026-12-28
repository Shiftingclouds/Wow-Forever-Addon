"""Draws the ring of light round the minimap and writes it as TGA files.

    python -m fc_tools.hud         writes into ForeverCompendium/Art/Hud

One ring has the rainbow in it and is turned in the game; the other is white and takes one colour.
"""
import math
import sys
from pathlib import Path

from fc_tools import art

OUT = art.ART_DIR / "Hud"
SIZE = 512
AT = .8                  # where the line is, from the middle to the side of the picture
RAINBOW = ((255, 107, 128), (255, 173, 97), (250, 230, 122), (122, 230, 148), (107, 194, 255), (153, 128, 255), (240, 128, 235))


def _colour(turn):
    k = turn % 1 * len(RAINBOW)
    a, b, f = RAINBOW[int(k) % len(RAINBOW)], RAINBOW[(int(k) + 1) % len(RAINBOW)], k % 1
    return tuple(round(p + (q - p) * f) for p, q in zip(a, b))


def _ring(rainbow, size=SIZE):
    def pixel(px, py):
        x, y = (px + .5) / size * 2 - 1, 1 - (py + .5) / size * 2
        d = math.hypot(x, y) - AT
        light = math.exp(-(d / .0085) ** 2) + .3 * math.exp(-(d / .038) ** 2) if abs(d) < .14 else 0
        return *(_colour(math.atan2(y, x) / (2 * math.pi)) if rainbow and light else (255, 255, 255)), round(255 * min(1, light))
    return art._tga(size, size, pixel)


def images():
    return {"ring": _ring(False), "ring-rainbow": _ring(True)}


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
