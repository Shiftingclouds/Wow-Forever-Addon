"""Themes: six colour sets for the same look, switched without a reload.

Every colour the addon draws goes through one painter (Widgets.TextColor,
VertexColor, LineColor), which remembers the colour's name; changing theme
paints everything again under its remembered name. Whether the game draws it
well is the owner's in-game check."""
import json
import re

import pytest

from conftest import FC, ROOT

IDS = ["night", "glass", "warcraft", "slate", "arcane", "contrast"]
NAMES = ["Night Sky", "Black Glass", "Warcraft Dark", "Slate", "Arcane", "High Contrast"]


@pytest.fixture
def ui(fc):
    fc.load_all()
    yield fc
    assert list(fc.lua.globals().WowStub.printed.values()) == []


def g(fc):
    return fc.lua.globals()


def rgba(c):
    return [round(v, 3) for v in c.values()]


def theme_colour(fc, theme, name):
    over = fc.ns.Themes[theme].color[name]
    return rgba(over) if over is not None else rgba(fc.ns.Themes.base[name])


# The themes themselves -----------------------------------------------------------------

def test_there_are_six_themes_and_night_sky_is_first(fc):
    fc.load("ForeverCompendium/Core/Init.lua", "ForeverCompendium/Core/Options.lua", "ForeverCompendium/UI/Theme.lua")
    T = fc.ns.Themes
    assert list(T.order.values()) == IDS
    assert [T[i].name for i in IDS] == NAMES
    assert all(isinstance(T[i].note, str) and T[i].note for i in IDS)
    assert list(T.glass.color.keys()) == [], "black glass is the base: it changes nothing"
    assert T.default == "night"
    assert [T[i].sky for i in IDS] == [True] + [None] * 5, "stars and running rainbows are for Night Sky alone"


def test_themes_match_the_tokens_file(fc):
    fc.load("ForeverCompendium/Core/Init.lua", "ForeverCompendium/Core/Options.lua", "ForeverCompendium/UI/Theme.lua")
    with open(ROOT / "design" / "tokens.json", encoding="utf-8") as f:
        tokens = json.load(f)["themes"]
    assert list(tokens) == IDS
    for theme, spec in tokens.items():
        got = fc.ns.Themes[theme]
        assert (got.name, got.note, got.sky) == (spec["name"], spec["note"], spec.get("sky"))
        assert sorted(got.color.keys()) == sorted(spec["color"]), theme
        for name, value in spec["color"].items():
            assert rgba(got.color[name]) == [round(v, 3) for v in value], (theme, name)


def test_a_theme_only_changes_colours_the_look_already_has(fc):
    fc.load("ForeverCompendium/Core/Init.lua", "ForeverCompendium/Core/Options.lua", "ForeverCompendium/UI/Theme.lua")
    base = set(fc.ns.Themes.base.keys())
    for theme in IDS:
        for name, c in fc.ns.Themes[theme].color.items():
            assert name in base, (theme, name)
            assert len(list(c.values())) == 4 and all(0 <= v <= 1 for v in c.values()), (theme, name)
    # the meaning colours stay what players know: skill colours, enough and short
    for theme in IDS:
        for name in ("orange", "yellow", "green", "grey", "good", "bad", "warn"):
            assert fc.ns.Themes[theme].color[name] is None, (theme, name)


def luminance(c):
    def lin(v):
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    return 0.2126 * lin(c[0]) + 0.7152 * lin(c[1]) + 0.0722 * lin(c[2])


def contrast(a, b):
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


@pytest.mark.parametrize("theme", IDS)
def test_every_theme_is_readable(fc, theme):
    fc.load("ForeverCompendium/Core/Init.lua", "ForeverCompendium/Core/Options.lua", "ForeverCompendium/UI/Theme.lua")
    fc.ns.Themes.Apply(theme)
    c = {k: list(v.values()) for k, v in fc.ns.Theme.color.items()}
    bg = c["bg"]
    assert bg[3] == 1, "a window is never see-through"
    assert contrast(c["text"], bg) >= 12, "body text"
    for name in ("textDim", "accent", "good", "warn", "bad", "orange", "yellow", "green", "grey"):
        assert contrast(c[name], bg) >= 4.5, (name, round(contrast(c[name], bg), 2))
    if theme == "contrast":
        assert contrast(c["textDim"], bg) >= 10 and contrast(c["accent"], bg) >= 10
        assert c["border"][3] >= 0.3, "lines you can see"
    assert contrast(bg, c["accent"]) >= 4.5, "dark text on an accent marker (the dungeon map)"


def test_applying_a_theme_changes_the_colours_in_place_and_glass_puts_them_back(fc):
    fc.load("ForeverCompendium/Core/Init.lua", "ForeverCompendium/Core/Options.lua", "ForeverCompendium/UI/Theme.lua")
    before = {k: rgba(v) for k, v in fc.ns.Theme.color.items()}
    bg = fc.ns.Theme.color.bg
    assert fc.ns.Themes.Apply("warcraft") == "warcraft"
    assert fc.lua.eval("rawequal")(fc.ns.Theme.color.bg, bg), "the same table: nothing holds a stale copy"
    assert rgba(fc.ns.Theme.color.bg) == theme_colour(fc, "warcraft", "bg") != before["bg"]
    assert fc.ns.Theme.current == "warcraft"
    assert fc.ns.Themes.Apply("glass") == "glass"
    assert {k: rgba(v) for k, v in fc.ns.Theme.color.items()} == before


def test_a_theme_that_does_not_exist_is_night_sky(fc):
    fc.load("ForeverCompendium/Core/Init.lua", "ForeverCompendium/Core/Options.lua", "ForeverCompendium/UI/Theme.lua")
    fc.ns.Themes.Apply("slate")
    for bad in ("nonsense", None, 7, "order", "base", "Apply"):
        assert fc.ns.Themes.Apply(bad) == "night", bad
    assert fc.ns.Theme.current == "night"


# Switching ---------------------------------------------------------------------------

def test_switching_theme_repaints_what_is_already_on_screen_and_is_remembered(ui):
    G = g(ui)
    G.SlashCmdList.FOREVERCOMPENDIUM("")
    UI = ui.ns.UI
    assert rgba(UI.frame.shape.fill.color) == theme_colour(ui, "night", "bg")
    assert ui.ns.Widgets.SetTheme("warcraft") == "warcraft"
    assert rgba(UI.frame.shape.fill.color) == theme_colour(ui, "warcraft", "bg")
    assert rgba(UI.frame.shape.backing.color) == theme_colour(ui, "warcraft", "bg")
    assert rgba(UI.title.textColor) == theme_colour(ui, "warcraft", "text")
    assert rgba(UI.wowheadHint.textColor) == theme_colour(ui, "warcraft", "textDim")
    assert rgba(UI.searchBox.textColor) == theme_colour(ui, "warcraft", "text")
    assert ui.ns.DB().theme == "warcraft"


def test_a_button_under_the_mouse_keeps_its_hover_look_in_the_new_theme(ui):
    g(ui).SlashCmdList.FOREVERCOMPENDIUM("")
    close = ui.ns.UI.closeButton
    close.scripts.OnEnter(close)
    ui.ns.Widgets.SetTheme("slate")
    assert rgba(close.shape.fill.color) == theme_colour(ui, "slate", "btnHover")
    close.scripts.OnLeave(close)
    assert rgba(close.shape.fill.color) == theme_colour(ui, "slate", "btn")


def test_the_window_rim_takes_a_tint_from_the_theme(ui):
    g(ui).SlashCmdList.FOREVERCOMPENDIUM("")
    rim = ui.ns.UI.frame.shape.line
    assert rgba(rim.color) == theme_colour(ui, "night", "rim")
    ui.ns.Widgets.SetTheme("glass")
    assert rgba(rim.color) == [1, 1, 1, 1], "black glass: the steel as it was drawn"
    ui.ns.Widgets.SetTheme("warcraft")
    assert rgba(rim.color) == theme_colour(ui, "warcraft", "rim") != [1, 1, 1, 1]


DUMP = """
local ns = ...
local out = {}
local function c(t) if not t then return "-" end return ("%.3f,%.3f,%.3f,%.3f"):format(t[1], t[2], t[3], t[4] or 1) end
local function walk(w)
    for _, child in ipairs(w.stubChildren or {}) do
        if child:IsVisible() then
            local text = type(child.text) == "string" and child.text or ""
            out[#out + 1] = child.kind .. "|" .. text .. "|" .. c(child.textColor) .. "|" .. c(child.color)
            walk(child)
        end
    end
end
walk(ns.UI.frame)
return table.concat(out, "\\n")
"""


def picture(fc):
    return fc.lua.execute(DUMP, fc.ns).split("\n")


def walk_through(fc):
    G = g(fc)
    G.WowStub.Fire("PLAYER_LOGIN")
    G.SlashCmdList.FOREVERCOMPENDIUM("")
    for page in ("crafting", "professions", "dungeons", "home"):
        fc.ns.UI.Open(page)
    fc.ns.UI.Open("profession", 197)


@pytest.mark.parametrize("theme", IDS[1:])
def test_switching_gives_the_same_picture_as_starting_with_the_theme(theme):
    switched = FC()
    switched.load_all()
    walk_through(switched)
    switched.ns.Widgets.SetTheme(theme)

    started = FC()
    started.load_all()
    started.ns.DB().theme = theme          # as the saved settings would have it
    walk_through(started)

    a, b = picture(switched), picture(started)
    assert len(a) > 60
    assert a == b


def test_the_saved_theme_is_used_from_login(ui):
    ui.ns.DB().theme = "arcane"
    g(ui).WowStub.Fire("PLAYER_LOGIN")
    assert ui.ns.Theme.current == "arcane"
    g(ui).SlashCmdList.FOREVERCOMPENDIUM("")
    assert rgba(ui.ns.UI.frame.shape.fill.color) == theme_colour(ui, "arcane", "bg")


def test_a_saved_theme_that_no_longer_exists_falls_back_quietly(ui):
    ui.ns.DB().theme = "retired"
    g(ui).WowStub.Fire("PLAYER_LOGIN")
    g(ui).SlashCmdList.FOREVERCOMPENDIUM("")
    assert ui.ns.Theme.current == "night"


# Nothing is coloured behind the painter's back --------------------------------------------

def test_every_colour_goes_through_the_painter():
    """A colour set directly would keep the old theme's colour after a switch."""
    direct = re.compile(r":Set(TextColor|VertexColor|ColorTexture)\(")
    found = {}
    for path in sorted((ROOT / "ForeverCompendium" / "UI").rglob("*.lua")):
        lines = [n for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1)
                 if direct.search(line) and not line.lstrip().startswith("--")]
        if lines:
            found[path.name] = lines
    assert list(found) == ["Widgets.lua"], found
    assert len(found["Widgets.lua"]) == 4, "the four painter functions, and nothing else"
