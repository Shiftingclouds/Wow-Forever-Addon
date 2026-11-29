"""The small images the look needs are drawn by fc_tools.art, never by hand."""
import struct
from pathlib import Path

from fc_tools import art

ROOT = Path(__file__).resolve().parent.parent
ART = ROOT / "ForeverCompendium" / "Art"


def read_tga(data):
    """-> (width, height, pixel(x, y) -> (r, g, b, a)) with y counted from the top."""
    (idlen, cmap, kind, _c1, _c2, _c3, _x, _y, width, height, bpp, desc) = struct.unpack("<BBBHHBHHHHBB", data[:18])
    assert (idlen, cmap, kind, bpp) == (0, 0, 2, 32), "uncompressed 32-bit true colour"
    assert desc == 8, "bottom-left origin, 8 alpha bits"
    assert len(data) == 18 + width * height * 4

    def pixel(x, y):
        row = height - 1 - y
        b, g, r, a = data[18 + (row * width + x) * 4: 18 + (row * width + x) * 4 + 4]
        return r, g, b, a
    return width, height, pixel


def images():
    return art.images()


def test_every_image_the_theme_names_is_drawn():
    names = set(images())
    assert names == {"fill11", "rim11", "fill8", "line8", "top8fill", "top8line", "bottom8fill", "bottom8line",
                     "fill9", "line9", "fill5", "line5", "hairline"}


def test_images_are_power_of_two_tga():
    for name, data in images().items():
        width, height, _ = read_tga(data)
        assert (width, height) == ((64, 4) if name == "hairline" else (32, 32)), name


def test_a_fill_is_solid_white_with_see_through_corners():
    _, _, px = read_tga(images()["fill8"])
    assert px(16, 16) == (255, 255, 255, 255)
    for x, y in ((0, 0), (31, 0), (0, 31), (31, 31)):
        assert px(x, y)[3] == 0, (x, y)
    assert 0 < px(1, 3)[3] < 255 or 0 < px(2, 2)[3] < 255, "the corner curve is smoothed"


def test_a_line_is_hollow_and_brightest_along_the_top():
    _, _, px = read_tga(images()["line8"])
    assert px(16, 16)[3] == 0, "hollow"
    top, side, bottom = px(16, 0)[3], px(0, 16)[3], px(16, 31)[3]
    assert top == 255
    assert 90 <= side <= 120 and 90 <= bottom <= 120, "sides and bottom at 11/26 of the top"
    assert px(0, 0)[3] == 0


def test_top_and_bottom_halves_are_open_on_the_joining_side():
    _, _, top_fill = read_tga(images()["top8fill"])
    assert top_fill(0, 0)[3] == 0 and top_fill(0, 31)[3] == 255 and top_fill(31, 31)[3] == 255
    _, _, top_line = read_tga(images()["top8line"])
    assert top_line(16, 0)[3] == 255 and top_line(0, 31)[3] > 0 and top_line(16, 31)[3] == 0
    _, _, bottom_fill = read_tga(images()["bottom8fill"])
    assert bottom_fill(0, 31)[3] == 0 and bottom_fill(0, 0)[3] == 255
    _, _, bottom_line = read_tga(images()["bottom8line"])
    assert bottom_line(16, 31)[3] > 0 and bottom_line(0, 0)[3] > 0 and bottom_line(16, 0)[3] == 0


def test_the_rim_is_bright_at_two_corners_and_dark_between():
    _, _, px = read_tga(images()["rim11"])
    assert px(16, 16)[3] == 0, "hollow"
    for p in (px(16, 0), px(31, 16), px(16, 31), px(0, 16)):
        assert p[3] == 255
    # on the corner curves: top-left and bottom-right are light steel, the other two near black
    tl, br, tr, bl = px(3, 3), px(28, 28), px(28, 3), px(3, 28)
    assert all(p[3] > 0 for p in (tl, br, tr, bl))
    assert tl[0] > 110 and br[0] > 110
    assert tr[0] < 50 and bl[0] < 50


def test_the_hairline_is_bright_in_the_middle_and_faint_at_the_ends():
    _, _, px = read_tga(images()["hairline"])
    middle, end = px(32, 1)[3], px(0, 1)[3]
    assert middle == 255 and 25 <= end <= 45, "ends at 6/42 of the middle"


def test_the_addon_ships_exactly_what_the_generator_draws():
    drawn = images()
    shipped = {p.stem: p.read_bytes() for p in ART.glob("*.tga")}
    assert set(shipped) == set(drawn)
    for name, data in drawn.items():
        assert shipped[name] == data, f"{name}.tga is stale: run python -m fc_tools.art"
