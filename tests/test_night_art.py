"""The Night Sky pictures are drawn by fc_tools.night, never by hand."""
import json
import struct
import zlib
from pathlib import Path

import pytest

from fc_tools import art, night
from test_art import read_tga

ROOT = Path(__file__).resolve().parent.parent
NIGHT = ROOT / "ForeverCompendium" / "Art" / "Night"
TOKENS = json.loads((ROOT / "design" / "tokens.json").read_text(encoding="utf-8"))
BIG = ("sky-lit", "sky-dim")


@pytest.fixture(scope="module")
def drawn():
    return night.images()


def test_the_folder_holds_exactly_what_the_script_draws(drawn):
    shipped = {p.stem: p for p in NIGHT.iterdir()}
    assert set(shipped) == set(drawn) | set(BIG)
    for name, data in drawn.items():
        assert shipped[name].read_bytes() == data, f"{name}.tga is stale: run python -m fc_tools.night"


def test_every_night_picture_the_theme_names_is_there():
    for name, path in TOKENS["texture"].items():
        if "\\Night\\" in str(path):
            assert (NIGHT / path.rsplit("\\", 1)[1]).is_file(), name


def test_pictures_are_power_of_two_and_the_folder_stays_small():
    total = 0
    for path in NIGHT.glob("*.tga"):
        width, height, _ = read_tga(path.read_bytes())
        assert width & (width - 1) == 0 and height & (height - 1) == 0, path.name
        total += path.stat().st_size
    assert total < 3_000_000


# The skies -------------------------------------------------------------------------------

@pytest.mark.parametrize("name", BIG)
def test_a_sky_is_the_one_the_script_draws(name):
    """Every line is drawn on its own, so a few of them stand for all."""
    sky = night.Sky(name)
    width, height, _ = read_tga((NIGHT / f"{name}.tga").read_bytes())
    assert (width, height) == night.SKIES[name]["size"] == (sky.width, sky.height)
    raw = (NIGHT / f"{name}.tga").read_bytes()[18:]
    for y in (0, 77, height // 2, height - 1):
        line = raw[(height - 1 - y) * width * 4:(height - y) * width * 4]
        assert set(line[3::4]) == {255}, "never see-through"
        rgb = bytes(line[x * 4 + c] for x in range(width) for c in (2, 1, 0))
        assert rgb == sky.row(y), f"line {y} is stale: run python -m fc_tools.night"


def _png_rows(path):
    data, at, body = path.read_bytes(), 8, b""
    while at < len(data):
        size, kind = struct.unpack(">I4s", data[at:at + 8])
        if kind == b"IHDR":
            width, height = struct.unpack(">II", data[at + 8:at + 16])
        if kind == b"IDAT":
            body += data[at + 8:at + 8 + size]
        at += 12 + size
    raw, step = zlib.decompress(body), width * 3 + 1
    return width, height, lambda y: raw[y * step + 1:(y + 1) * step]


@pytest.mark.parametrize("name", BIG)
def test_the_skies_are_the_ones_in_the_chosen_design(name):
    width, height, row = _png_rows(ROOT / "design" / "mockups" / "suggested" / "art" / f"{name}.png")
    sky = night.Sky(name, (width, height))
    for y in (3, 200, 431):
        assert sky.row(y) == row(y), "the same sums as make-sky.mjs, to the last pixel"


def test_a_sky_meets_itself_at_its_edges():
    sky = night.Sky("sky-dim")
    for x in (0, 111, 400):
        a, b = sky.shape.at(x / 512, 0), sky.shape.at(x / 512, 1)
        assert a == pytest.approx(b)
        assert sky.shape.at(0, x / 512) == pytest.approx(sky.shape.at(1, x / 512))


# The rainbow -----------------------------------------------------------------------------

def test_the_rainbow_repeats_without_a_seam_in_the_themes_colours(drawn):
    width, height, px = read_tga(drawn["rainbow"])
    lap = night.LAP
    assert width == lap * night.LAPS and night.LAPS == TOKENS["motion"]["laps"]
    assert all(px(x, y)[3] == 255 for x in range(width) for y in range(height))
    _, _, bold = read_tga(drawn["rainbow225"])
    assert [bold(x, 0) for x in range(width)] == [px(x, 0) for x in range(width)], "the same colours on both edges"
    assert [px(x, 0) for x in range(lap)] * night.LAPS == [px(x, 0) for x in range(width)]
    steps = [max(abs(a - b) for a, b in zip(px(x, 0), px((x + 1) % width, 0))) for x in range(width)]
    assert steps[-1] <= max(steps[:-1]) and max(steps) < 20, "no jump, not even from the end to the start"
    colours = TOKENS["rainbow"]["edge"]
    for i, colour in enumerate(colours):
        at = night.rainbow_at(colours, i / len(colours))
        assert at == pytest.approx(colour)
        near = px(round(i * lap / len(colours)), 0)
        assert all(abs(v / 255 - c) < .06 for v, c in zip(near, colour))


# Corners -----------------------------------------------------------------------------------

@pytest.mark.parametrize("radius", (10, 12))
def test_a_corner_cover_is_exactly_what_the_rounded_shape_leaves_out(drawn, radius):
    _, _, cut = read_tga(drawn[f"cut{radius}"])
    _, _, fill = read_tga(drawn[f"fill{radius}"])
    for y in range(night.CORNER):
        for x in range(night.CORNER):
            assert abs(cut(x, y)[3] + fill(x, y)[3] - 255) <= 1, (x, y)
    assert cut(0, 0)[3] == 255 and cut(radius, radius)[3] == 0


@pytest.mark.parametrize("radius, size, name", [(13, 32, "round"), (17, 64, "pill")])
def test_round_buttons_end_in_half_circles(drawn, radius, size, name):
    """26 and 34 high buttons: what is kept of each side meets in the middle, and is a half circle."""
    width, height, fill = read_tga(drawn[f"fill{radius}"])
    _, _, line = read_tga(drawn[f"line{radius}"])
    assert (width, height) == (size, size) and TOKENS["shape"][name]["slice"] == radius and size > 2 * radius
    for y in range(radius):
        for x in range(radius):
            away = ((x + .5 - radius) ** 2 + (y + .5 - radius) ** 2) ** .5
            if away < radius - 1:
                assert fill(x, y)[3] == 255 and (away > radius - 2 or line(x, y)[3] == 0)
            elif away > radius + 1:
                assert fill(x, y)[3] == line(x, y)[3] == 0
    assert line(size // 2, 0)[3] == line(0, size // 2)[3] == 255 and line(size // 2, 1)[3] == 0


# The edges there are: 2 pixels, 2.25 for a tile that is pointed at, and 1 for the thin one everywhere.
THICK = {"1": 1, "2": 2, "225": 2.25}


def strength(thick):
    """How strong each row of an edge is, from the outside in: whole pixels, then what is left."""
    return [round(255 * min(1, max(0, thick - y))) for y in range(night.CORNER)]


def test_there_are_these_edges_and_no_other():
    arcs = {name for name in TOKENS["texture"] if name.startswith("arc")}
    assert arcs == {f"arc{radius}x{thick}" for radius in (8, 10, 12) for thick in THICK} \
        | {f"arc{radius}x1" for radius in night.RIMS}


@pytest.mark.parametrize("radius", (8, 10, 12))
@pytest.mark.parametrize("name", THICK)
def test_a_corner_of_the_running_edge_meets_its_sides(drawn, radius, name):
    thick = THICK[name]
    _, _, px = read_tga(drawn[f"arc{radius}x{name}"])
    column = [px(radius - 1, y)[3] for y in range(night.CORNER)]
    assert min(column[:int(thick)]) > 200 and max(column[4:]) == 0
    assert sum(column) / 255 == pytest.approx(thick, abs=.15)
    assert [px(y, radius - 1)[3] for y in range(night.CORNER)] == column, "the same both ways"
    assert px(0, 0)[3] == 0
    # The game cuts the corner out of the picture at its radius, and smooths across
    # the cut: past it the line has to go on, or the join is a dim pixel.
    for x in range(radius, night.CORNER):
        line = [px(x, y)[3] for y in range(night.CORNER)]
        assert line == strength(thick), x
        assert [px(y, x)[3] for y in range(night.CORNER)] == line


def enlarged(picture):
    """shown(u, v): how strong a picture is at a place, enlarged with ordinary smoothing as the game does it."""
    width, height, px = read_tga(picture)

    def at(a, b):
        return px(min(max(a, 0), width - 1), min(max(b, 0), height - 1))[3] / 255

    def shown(u, v):
        x, y = u - .5, v - .5
        i, j = int(x // 1), int(y // 1)
        f, g = x - i, y - j
        return (at(i, j) * (1 - f) + at(i + 1, j) * f) * (1 - g) + (at(i, j + 1) * (1 - f) + at(i + 1, j + 1) * f) * g
    return shown


SCALES = (1, 1.2, 1.25, 1.4, 1.5, 1.758, 1.875, 2, 2.8125)


@pytest.mark.parametrize("radius", (8, 10, 12))
@pytest.mark.parametrize("name", THICK)
def test_no_size_on_screen_leaves_a_dim_pixel_at_the_join(drawn, radius, name):
    """The corner as the game shows it, up to the side it meets. (Enlarged, the line of a single
    pixel is a little soft on its inner side.)"""
    shown = enlarged(drawn[f"arc{radius}x{name}"])
    for scale in SCALES:
        last = max(p for p in range(64) if (p + .5) / scale < radius)
        middle = (int(THICK[name] * scale / 2) + .5) / scale
        assert shown((last + .5) / scale, middle) > (.7 if name == "1" else .9), scale


@pytest.mark.parametrize("radius", (8, 10, 12))
def test_the_sides_of_the_bold_edge_are_as_strong_as_its_corners_at_every_size(drawn, radius):
    """A quarter of a pixel cannot be drawn as a narrower strip: the game would draw 2 or 3 whole
    pixels beside a corner of 2.25. The strip fades out as the corner does, so each pixel of a side
    is as strong as its neighbour on the corner."""
    width, height, px = read_tga(drawn["rainbow225"])
    assert height == TOKENS["layout"]["trimBand"] == 4
    assert [px(9, y)[3] for y in range(height)] == strength(2.25)[:4]
    corner, side = enlarged(drawn[f"arc{radius}x225"]), enlarged(drawn["rainbow225"])
    for scale in SCALES:
        last = (max(p for p in range(64) if (p + .5) / scale < radius) + .5) / scale
        across = [(p + .5) / scale for p in range(int(height * scale))]
        for v in across:
            assert corner(last, v) == pytest.approx(side(width / 2, v), abs=.1), (scale, v)
        assert sum(side(width / 2, v) for v in across) / scale == pytest.approx(2.25, abs=.2), scale


# Stars, button, glows -----------------------------------------------------------------------

def test_one_star_is_filled_and_the_other_is_a_broken_outline(drawn):
    _, _, full = read_tga(drawn["star"])
    _, _, hollow = read_tga(drawn["star-hollow"])
    assert full(16, 16)[3] == 255 and hollow(16, 16)[3] == 0
    tips = ((16, 2), (29, 16), (16, 29), (2, 16))
    assert all(full(*p)[3] > 100 and hollow(*p)[3] > 100 for p in tips)
    # Walk the outline. As in the design it is broken twice on each side: a long dash
    # goes round every point, and a short one sits in the middle of the side.
    outline = night._star_outline(60)
    along = [hollow(int(x * 32 / 24), int(y * 32 / 24))[3] > 128 for x, y, _far in outline]
    gaps = sum(1 for a, b in zip(along, along[1:] + along[:1]) if a and not b)
    assert gaps == 8
    for solid, (_x, _y, far) in zip(along, outline):
        if min(far, 1 - far) < .18 or abs(far - .5) < .05:
            assert solid, far
        if .31 < min(far, 1 - far) < .34:
            assert not solid, far


def test_the_buttons_shine_is_an_even_fade_at_its_full_height(drawn):
    """Stretched from 32 to 38 high only the middle grows; the fade has to come out straight."""
    assert night.BUTTON_HEIGHT == TOKENS["layout"]["mainButton"]
    _, _, px = read_tga(drawn["button"])
    shown = [px(16, y)[3] for y in range(10)] + \
            [px(16, 10 + int((i + .5) * 12 / 18))[3] for i in range(18)] + [px(16, y)[3] for y in range(22, 32)]
    assert len(shown) == 38
    for i, alpha in enumerate(shown):
        assert abs(alpha - 255 * (1 - (i + .5) / 38)) < 6, i
    assert px(0, 0)[3] == 0 and px(31, 0)[3] == 0, "rounded"


def test_a_glow_is_soft_and_is_gone_before_the_picture_ends(drawn):
    assert night.SPREAD == TOKENS["layout"]["iconGlow"]
    painted = {p.stem for p in night.PAINTED.glob("*.tga")}
    glows = {name for name in drawn if name.startswith("glow")}
    assert glows == {"glow"} | {f"glow-{name}" for name in painted}
    for name in glows:
        width, height, px = read_tga(drawn[name])
        edge = [px(x, y)[3] for x in range(width) for y in (0, height - 1)] + \
               [px(x, y)[3] for x in (0, width - 1) for y in range(height)]
        assert max(edge) == 0, name
        values = [px(x, y)[3] for x in range(width) for y in range(height)]
        assert max(values) > 200 and len(set(values)) > 20, name


def test_the_light_behind_a_landscape_has_its_shape_and_reaches_past_it(drawn):
    assert night.REACH == TOKENS["layout"]["sceneGlow"]
    for name in ("glow-valley", "glow-gate"):
        width, height, _ = read_tga(drawn[name])
        assert (width, height) == (128, 64), name


# Keeping out of each other's way ----------------------------------------------------------------

def test_the_other_art_script_leaves_the_night_pictures_alone(tmp_path):
    (tmp_path / "Night").mkdir()
    (tmp_path / "Night" / "star.tga").write_bytes(b"x")
    (tmp_path / "old.tga").write_bytes(b"x")
    art.build(tmp_path)
    assert (tmp_path / "Night" / "star.tga").is_file() and not (tmp_path / "old.tga").exists()
