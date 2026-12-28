"""Draws the letters of "Forever Compendium" for the title bar.

    python tools/title_picture.py      writes letters.tga, edge.tga and star.tga into ForeverCompendium/Art/Title

letters.tga is the window through which the nebula and the falling stars are seen (UI/TitleArt.lua moves
them); edge.tga is the thin line round the letters, which the running rainbow shines through. Both are white
with the shape in the alpha. star.tga is one falling star, drawn on its slant. Needs Pillow (only this tool does; the pictures are kept in the repository). The
letters are Almendra Bold, drawn much larger and made smaller, so that they come out smooth.
"""
import math
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "ForeverCompendium" / "Art" / "Title"
FONT = ROOT / "ForeverCompendium" / "Fonts" / "Almendra-Bold.ttf"
TEXT = "Forever Compendium"
WIDTH, HEIGHT = 1024, 128        # the files; they are shown at Theme.layout.brand wide
UNITS = 320                      # what WIDTH stands for in the window
SIZE, EDGE = 33, 1.0             # letters and the line round them, in the window's pixels
FINER = 4                        # drawn this many times larger first


STAR, SLANT = 128, 38            # the falling star's picture, and how steep it falls, in degrees


def _write(path, alpha):
    head = bytearray(18)
    head[2], head[16], head[17] = 2, 32, 8
    head[12:16] = alpha.width.to_bytes(2, "little") + alpha.height.to_bytes(2, "little")
    white = Image.new("L", alpha.size, 255)
    path.write_bytes(bytes(head) + Image.merge("RGBA", (white, white, white, alpha)).transpose(Image.FLIP_TOP_BOTTOM).tobytes())


def draw():
    """The two shapes: letters and edge."""
    k = WIDTH / UNITS * FINER
    size = (WIDTH * FINER, HEIGHT * FINER)
    font = ImageFont.truetype(str(FONT), round(SIZE * k))
    left, _, right, _ = font.getbbox(TEXT, anchor="ls")
    if (right - left) / k > UNITS - 4:
        raise SystemExit(f"the title is {(right - left) / k:.0f} wide: more than the picture has")
    at = (round(2 * k) - left, round(size[1] * .70))
    half = max(1, round(EDGE * k / 2))

    def shape(more):
        img = Image.new("L", size)
        ImageDraw.Draw(img).text(at, TEXT, font=font, fill=255, anchor="ls", stroke_width=more)
        return img
    letters = shape(0)
    inner = letters.filter(ImageFilter.MinFilter(2 * half + 1))
    edge = ImageChops.subtract(shape(half), inner).filter(ImageFilter.GaussianBlur(k * .12))
    return [img.resize((WIDTH, HEIGHT), Image.LANCZOS) for img in (letters, edge)]


def star():
    """A bright head at the lower right and a tail that thins out behind it."""
    img, c, s = Image.new("L", (STAR, STAR)), math.cos(math.radians(SLANT)), math.sin(math.radians(SLANT))
    long, mid = STAR * .84, STAR / 2
    for y in range(STAR):
        for x in range(STAR):
            dx, dy = x + .5 - mid, y + .5 - mid
            along, off = (dx * c + dy * s) / long + .5, abs(dy * c - dx * s)
            tail = math.exp(-(off / (.8 + 4.2 * max(0, along))) ** 2) * max(0, along) ** 1.7 if along < .92 else 0
            head = math.exp(-(math.hypot((along - .9) * long, off) / 5.5) ** 2)
            img.putpixel((x, y), round(255 * min(1, max(tail * .9, head))))
    return img


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for name, img in zip(("letters", "edge", "star"), [*draw(), star()]):
        _write(OUT / f"{name}.tga", img)
        print("wrote", OUT / f"{name}.tga")
