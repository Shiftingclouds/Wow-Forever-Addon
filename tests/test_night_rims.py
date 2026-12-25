"""The really thin outlines of moving rainbow light, the glow and the raised look of the buttons, and
the shadow under the pop-ups (owner's requests, 2026-12-24)."""
import json
from functools import lru_cache
from pathlib import Path

import pytest

from fc_tools import night
from test_art import read_tga
from test_night import clock, point_at, rgba, run, theme, tick, ui  # noqa: F401  (ui is a fixture)

TOKENS = json.loads((Path(__file__).resolve().parent.parent / "design" / "tokens.json").read_text(encoding="utf-8"))
drawn = lru_cache(maxsize=None)(night.images)
RADII = (5, 8, 9, 10, 11, 12, 13, 17)


def framed(ui, width=200, height=60, radius=10):
    return run(ui, """
        local f = CreateFrame("Frame", nil, UIParent)
        f:SetPoint("TOPLEFT", UIParent, "TOPLEFT", 50, -50)
        f:SetSize(%d, %d)
        W.Rim(f, %d)
        return f""" % (width, height, radius))


def seen(rim):
    return rim.frame.IsVisible(rim.frame)


def places(rim):
    return {name: list(t.texCoord.values()) for name, t in rim.sides.items()}


def rims(ui):
    return clock(ui).Rims()


# The edge ------------------------------------------------------------------------------------------

def test_it_is_one_pixel_thin_and_runs_by_itself(ui):
    f = framed(ui)
    rim = f.rim
    assert seen(rim) and rims(ui) == 1 and clock(ui).Count() == 0, "beside the bold edges, not one of them"
    s = rim.sides
    assert (s.top.GetHeight(s.top), s.left.GetWidth(s.left)) == (1, 1)
    assert {t.texture for t in rim.corners.values()} == {ui.ns.Theme.texture.arc10x1}
    before = places(rim)
    tick(ui, .1, 5)
    assert places(rim) != before


def test_it_runs_slowly_and_fewer_times_a_second_than_the_bold_ones(ui):
    motion = TOKENS["motion"]
    assert motion["thin"] < motion["slow"] / 2 and motion["rims"] < motion["steps"]
    rim = framed(ui).rim
    lap, before = rim.lap, rim.phase
    tick(ui, .1, 10)
    assert (rim.phase - before) % 1 * lap == pytest.approx(motion["thin"], abs=motion["thin"] * .11)


def test_two_edges_do_not_show_the_same_colours_at_the_same_place(ui):
    assert places(framed(ui).rim) != places(framed(ui).rim)


@pytest.mark.parametrize("radius", RADII)
def test_every_shape_of_the_addon_has_its_corners(ui, radius):
    """Round ends too: there the two corners meet, and there is no side between them."""
    rim = framed(ui, 100, 2 * radius, radius).rim
    assert seen(rim) and rim.fits
    assert not rim.sides.left.IsShown(rim.sides.left) and rim.sides.top.IsShown(rim.sides.top)
    assert {t.texture for t in rim.corners.values()} == {ui.ns.Theme.texture[f"arc{radius}x1"]}
    corner = rim.corners.topleft
    size = 32 if radius > 16 else 16
    assert corner.GetWidth(corner) == radius and max(corner.texCoord.values()) == pytest.approx(radius / size)


@pytest.mark.parametrize("radius", RADII)
def test_the_corners_are_drawn(radius):
    width, height, px = read_tga(drawn()[f"arc{radius}x1"])
    assert width == height == (32 if radius > 16 else 16)
    assert px(0, 0)[3] == 0 and px(radius - 1, 0)[3] > 200 and px(radius - 1, 4)[3] == 0


def test_hidden_or_switched_off_nothing_runs(ui):
    f = framed(ui)
    f.Hide(f)
    assert rims(ui) == 0 and clock(ui).frame.GetScript(clock(ui).frame, "OnUpdate") is None
    f.Show(f)
    assert rims(ui) == 1
    ui.ns.Widgets.SetMotion(False)
    assert rims(ui) == 0 and seen(f.rim), "still colours"
    ui.ns.Widgets.SetMotion(True)
    assert rims(ui) == 1
    ui.ns.Widgets.SetTheme("slate")
    assert rims(ui) == 0 and not seen(f.rim), "the other themes keep their plain outline"
    ui.ns.Widgets.SetTheme("night")
    assert rims(ui) == 1 and seen(f.rim)


def test_under_a_bold_edge_it_makes_room_and_comes_back(ui):
    f = framed(ui)
    ui.ns.Widgets.Trim(f, 2, False, 10)
    assert f.rim.frame.alpha > 0
    point_at(f)
    assert f.rim.frame.alpha == 0 and clock(ui).Count() == 1
    assert f.rim.halo.IsShown(f.rim.halo), "and the card glows"
    point_at(f, False)
    assert f.rim.frame.alpha > 0 and not f.rim.halo.IsShown(f.rim.halo)


def test_the_chosen_one_is_brighter_and_glows(ui):
    rim = framed(ui).rim
    soft = rim.frame.alpha
    rim.Strong(rim, True)
    assert rim.frame.alpha == 1 > soft and rim.halo.IsShown(rim.halo)
    rim.Strong(rim, False)
    assert rim.frame.alpha == soft and not rim.halo.IsShown(rim.halo)


def test_one_that_fails_stands_still_and_the_others_run_on(ui):
    a, b = framed(ui), framed(ui)
    a.rim.Paint = ui.lua.eval('function() error("no") end')
    tick(ui, .1, 3)
    assert rims(ui) == 1 and a.rim.broken and not b.rim.broken
    printed = ui.lua.globals().WowStub.printed
    assert len(printed) == 1
    printed[1] = None


# Buttons -------------------------------------------------------------------------------------------

KINDS = {"Button": 'W.Button(UIParent, "Refresh", print)', "Chip": 'W.Chip(UIParent, "Save", print)',
         "close": 'W.PopButton(UIParent, "x", "close", print)', "pill": 'W.PopButton(UIParent, "Close", "pill", print)',
         "quiet": 'W.PopButton(UIParent, "View plan", "quiet", print)', "main": 'W.MainButton(UIParent, "Craft", print)'}


def button(ui, kind):
    return run(ui, """
        local b = %s
        b:SetPoint("CENTER", UIParent, "CENTER", 0, 0)
        return b""" % KINDS[kind])


@pytest.mark.parametrize("kind", KINDS)
def test_a_button_is_raised_has_the_thin_edge_and_glows_under_the_mouse(ui, kind):
    b = button(ui, kind)
    halo = b.rim.halo
    assert seen(b.rim) and b.bevel.IsShown(b.bevel)
    rest = halo.color[4] if halo is not None and halo.IsShown(halo) else 0
    point_at(b)
    halo = b.rim.halo
    assert halo.IsShown(halo) and halo.color[4] > rest
    assert halo.GetWidth(halo) > b.GetWidth(b), "the light is around it"
    colour = list(halo.color.values())[:3]
    tick(ui, .1, 8)
    assert list(halo.color.values())[:3] != colour, "and moves through the colours"
    point_at(b, False)
    assert (halo.color[4] if halo.IsShown(halo) else 0) == pytest.approx(rest)


@pytest.mark.parametrize("kind", KINDS)
def test_pressed_it_goes_down_and_let_go_it_comes_up(ui, kind):
    b = button(ui, kind)
    at = b.label.GetTop(b.label)
    b.GetScript(b, "OnMouseDown")(b)
    assert not b.bevel.IsShown(b.bevel) and b.label.GetTop(b.label) == at - 1
    b.GetScript(b, "OnMouseUp")(b)
    assert b.bevel.IsShown(b.bevel) and b.label.GetTop(b.label) == at


def test_a_chosen_chip_glows_and_the_others_do_not(ui):
    a, b = button(ui, "Chip"), button(ui, "Chip")
    a.MarkSelected(a, True)
    assert a.rim.halo.IsShown(a.rim.halo)
    assert b.rim.halo is None or not b.rim.halo.IsShown(b.rim.halo)
    a.MarkSelected(a, False)
    assert not a.rim.halo.IsShown(a.rim.halo)


def test_a_main_button_that_is_off_does_not_shine(ui):
    b = button(ui, "main")
    b.SetEnabled(b, False)
    assert not b.rim.halo.IsShown(b.rim.halo) and not b.bevel.IsShown(b.bevel)
    b.SetEnabled(b, True)
    assert b.rim.halo.IsShown(b.rim.halo) and b.bevel.IsShown(b.bevel)


@pytest.mark.parametrize("kind", KINDS)
def test_in_the_other_themes_buttons_stay_plain(ui, kind):
    b = button(ui, kind)
    ui.ns.Widgets.SetTheme("slate")
    point_at(b)
    assert not seen(b.rim) and not b.bevel.IsShown(b.bevel)
    assert b.rim.halo is None or not b.rim.halo.IsShown(b.rim.halo)


# Shadows, and the pictures -------------------------------------------------------------------------

def test_a_pop_up_throws_a_shadow_on_the_game(ui):
    f = run(ui, 'local f = W.PopUp("ShadowTest"); f:SetSize(300, 200); f:SetPoint("CENTER", UIParent, "CENTER"); return f')
    s = f.shadow
    assert s.IsShown(s) and s.GetWidth(s) > 300
    assert s.GetTop(s) - f.GetTop(f) < f.GetBottom(f) - s.GetBottom(s), "it falls downward"
    assert seen(f.rim)
    ui.ns.Widgets.SetTheme("slate")
    assert not s.IsShown(s)


@pytest.mark.parametrize("name,dark", [("halo", False), ("shadow", True)])
def test_light_and_shadow_are_soft_and_gone_at_the_rim_of_the_picture(name, dark):
    width, height, px = read_tga(drawn()[name])
    cut = TOKENS["layout"][name + "Cut"]
    assert width == height == 64 and 2 * cut < 64
    assert max(max(px(i, 0)[3], px(0, i)[3], px(i, 63)[3], px(63, i)[3]) for i in range(64)) <= 8
    out = TOKENS["layout"][name + "Out"]
    line = [px(32, y)[3] for y in range(out)]
    assert line == sorted(line) and line[-1] > 100, "stronger toward the edge"
    assert (px(32, out)[0] < 10) is dark
    # what is stretched is the same all along
    for y in range(64):
        assert len({px(x, y) for x in range(cut, 64 - cut)}) == 1, y
    if name == "halo":
        assert px(32, 32)[3] == 0, "hollow: some buttons can be seen through"


@pytest.mark.parametrize("radius", (5, 9, 10, 13, 17))
def test_a_raised_button_is_light_above_and_dark_below(radius):
    size = 64 if radius == 17 else 32
    width, _, px = read_tga(drawn()[f"bevel{radius}"])
    assert width == size
    top, bottom = px(size // 2, 1), px(size // 2, size - 2)
    assert top[0] == 255 and bottom[0] == 0 and top[3] > 20 and bottom[3] > 20
    assert px(size // 2, size // 2)[3] == 0 and px(0, 0)[3] == 0
