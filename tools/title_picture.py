"""Draws "Forever Compendium" with letters cut out of a bright star field.

    python tools/title_picture.py      writes ForeverCompendium/Art/Title/title.tga

Needs Pillow (only this tool does; the picture is kept in the repository). The
letters are Almendra Bold and the stars are those of the chosen design,
design/mockups/suggested/art/title-stars.svg. The picture is drawn much larger
and made smaller, so that the letters come out smooth.
"""
import re
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "ForeverCompendium" / "Art" / "Title" / "title.tga"
STARS = ROOT / "design" / "mockups" / "suggested" / "art" / "title-stars.svg"
FONT = ROOT / "ForeverCompendium" / "Fonts" / "Almendra-Bold.ttf"
TEXT = "Forever Compendium"
WIDTH, HEIGHT = 512, 64          # the file; it is shown at Theme.layout.brand wide
UNITS = 320                      # what WIDTH stands for in the window
SIZE, EDGE = 33, .8              # letters and their pale edge, in the window's pixels
FINER = 6                        # drawn this many times larger first
EDGE_COLOUR = (220, 216, 255)


def stars(size, k):
    """The star field, k pixels to one of the design's."""
    svg = STARS.read_text(encoding="utf-8")
    stops = [(float(a), tuple(int(c[i:i + 2], 16) for i in (0, 2, 4)))
             for a, c in re.findall(r'<stop offset="([\d.]+)" stop-color="#(\w{6})"', svg)]
    img = Image.new("RGB", size)
    draw = ImageDraw.Draw(img)
    for x in range(size[0]):
        at = min(1, x / k / 420)
        (a, one), (b, two) = next((p, q) for p, q in zip(stops, stops[1:]) if at <= q[0])
        f = (at - a) / (b - a)
        draw.line((x, 0, x, size[1]), fill=tuple(round(o + (t - o) * f) for o, t in zip(one, two)))
    for x, y, r in re.findall(r'<circle cx="([-\d.]+)" cy="([-\d.]+)" r="([\d.]+)"', svg):
        x, y, r = float(x) * k, float(y) * k, float(r) * k
        draw.ellipse((x - r, y - r, x + r, y + r), fill="white")
    for path in re.findall(r'<path d="M([^"]+)z"', svg):
        n = [float(v) for v in re.findall(r"-?\d*\.?\d+", path)]
        x, y, pts = n[0], n[1], []
        for i in range(2, len(n) - 3, 4):                     # q: a bend towards the first point
            cx, cy, ex, ey = n[i:i + 4]
            for s in range(8):
                t = s / 8
                pts.append(((x + 2 * t * (1 - t) * cx + t * t * ex) * k, (y + 2 * t * (1 - t) * cy + t * t * ey) * k))
            x, y = x + ex, y + ey
        draw.polygon(pts, fill="white")
    return img


def build():
    k = WIDTH / UNITS * FINER
    size = (WIDTH * FINER, HEIGHT * FINER)
    font = ImageFont.truetype(str(FONT), round(SIZE * k))
    left, _, right, _ = font.getbbox(TEXT, anchor="ls")
    if (right - left) / k > UNITS - 4:
        raise SystemExit(f"the title is {(right - left) / k:.0f} wide: more than the picture has")
    at = (round(2 * k) - left, round(size[1] * .70))
    half = max(1, round(EDGE * k / 2))
    outer, inner = Image.new("L", size), Image.new("L", size)
    ImageDraw.Draw(outer).text(at, TEXT, font=font, fill=255, anchor="ls", stroke_width=half)
    ImageDraw.Draw(inner).text(at, TEXT, font=font, fill=255, anchor="ls")
    inner = inner.filter(ImageFilter.MinFilter(2 * half + 1))
    img = Image.new("RGB", size, EDGE_COLOUR)
    img.paste(stars(size, k), (0, 0), inner)
    img.putalpha(outer)
    small = Image.new("RGB", (WIDTH, HEIGHT), EDGE_COLOUR)     # no dark fringe where it is clear
    shrunk = img.resize((WIDTH, HEIGHT), Image.LANCZOS)
    small.paste(shrunk.convert("RGB"), (0, 0))
    small.putalpha(shrunk.split()[3])
    r, g, b, a = small.split()
    head = bytearray(18)
    head[2], head[16], head[17] = 2, 32, 8
    head[12:16] = WIDTH.to_bytes(2, "little") + HEIGHT.to_bytes(2, "little")
    pixels = Image.merge("RGBA", (b, g, r, a)).transpose(Image.FLIP_TOP_BOTTOM).tobytes()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_bytes(bytes(head) + pixels)
    print(f"wrote {OUT}, letters {(right - left) / k:.0f} wide")
    return small


if __name__ == "__main__":
    build()
