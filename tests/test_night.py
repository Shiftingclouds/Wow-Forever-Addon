"""The Night Sky pieces in UI/Night.lua: skies, running edges, rolling icons, the
violet button, the stars, the one clock behind them, and the switch in Settings.

Driven through tests/lua/uistub.lua. The stub proves what is asked of the game and
that a missing game function is survived; how it looks in motion is the owner's
in-game check."""
import json
import re
import struct

import pytest

from conftest import ROOT
from test_art import read_tga
from test_themes import IDS, contrast, luminance

TOKENS = json.loads((ROOT / "design" / "tokens.json").read_text(encoding="utf-8"))
OLDER = [i for i in IDS if i != "night"]


@pytest.fixture
def ui(fc):
    fc.load_all()
    fc.g = fc.lua.globals()
    fc.g.WowStub.Fire("PLAYER_LOGIN")
    yield fc
    assert list(fc.g.WowStub.printed.values()) == []


def run(fc, code, *args):
    return fc.lua.execute("local ns, W = ..., (...).Widgets\n" + code, fc.ns, *args)


def rgba(c):
    return [round(v, 3) for v in c.values()]


def theme(fc, name):
    return rgba(fc.ns.Theme.color[name])


def rainbow(name, at):
    """What the addon should show at a place in one of the rainbows."""
    colours = TOKENS["rainbow"][name]
    place = at % 1 * len(colours)
    i = int(place)
    a, b = colours[i % len(colours)], colours[(i + 1) % len(colours)]
    return [a[c] + (b[c] - a[c]) * (place - i) for c in range(3)]


def tick(fc, seconds, times=1):
    fc.g.UIStub.Tick(seconds, times)


def clock(fc):
    return fc.ns.Widgets.Clock


def point_at(frame, on=True):
    fn = frame.GetScript(frame, "OnEnter" if on else "OnLeave")
    fn(frame)


# Whose theme it is ----------------------------------------------------------------------

def test_a_new_player_gets_night_sky(ui):
    assert ui.ns.Theme.current == "night" and ui.ns.DB().theme == "night"


def start(fc, saved):
    """Log in with settings saved by an earlier version."""
    fc.load_all()
    fc.lua.globals().ForeverCompendiumDB = fc.lua.table_from(
        {"version": 1, "favourites": fc.lua.table(), "recents": fc.lua.table(), "window": fc.lua.table(), **saved})
    fc.lua.globals().WowStub.Fire("PLAYER_LOGIN")
    return fc.ns


@pytest.mark.parametrize("before", (None, "glass", "warcraft", "contrast"))
def test_an_existing_player_is_moved_to_night_sky_once(fc, before):
    ns = start(fc, {"theme": before} if before else {})
    assert ns.Theme.current == "night"
    ns.Widgets.SetTheme("glass")
    fc.lua.globals().WowStub.Fire("PLAYER_LOGIN")          # the next session finds what was saved
    assert ns.Theme.current == "glass" and ns.DB().theme == "glass"


@pytest.mark.parametrize("saved", ({}, {"theme": "retired"}, {"theme": 7}))
def test_settings_without_a_theme_that_exists_give_night_sky(fc, saved):
    ns = start(fc, {"nightSky": True, **saved})
    assert ns.Theme.current == "night" and ns.DB().theme == "night"


def test_a_theme_chosen_after_the_move_is_kept_at_the_next_login(fc):
    ns = start(fc, {"theme": "glass", "nightSky": True})
    assert ns.Theme.current == "glass" and ns.DB().theme == "glass"


# Reading it --------------------------------------------------------------------------------

def over(fill, under):
    """A colour with strength, laid over a solid one."""
    return [f * fill[3] + u * (1 - fill[3]) for f, u in zip(fill[:3], under)]


@pytest.mark.parametrize("theme_id", IDS)
def test_text_is_readable_on_everything_it_stands_on(fc, theme_id):
    fc.load("ForeverCompendium/UI/Theme.lua")
    fc.ns.Themes.Apply(theme_id)
    c = {k: list(v.values()) for k, v in fc.ns.Theme.color.items()}
    bg = c["bg"][:3]
    for ground in ("panel", "panelAlt", "well", "btn", "btnHover", "selected", "missFill"):
        fill = over(c[ground], bg)
        for text in ("text", "textDim", "accent", "link", "missText", "missName", "starHave", "starLack",
                     "good", "warn", "bad"):
            got = contrast(over(c[text], fill), fill)
            assert got >= 4.5, (text, "on", ground, round(got, 2))
    for ground in ("mainTop", "mainBottom", "mainTopHover", "mainBottomHover", "mainDown"):
        assert contrast(c["mainText"], c[ground]) >= 4.5, ground


@pytest.mark.parametrize("theme_id", IDS)
def test_the_four_skill_numbers_can_be_read_on_a_card(ui, theme_id):
    ui.ns.Widgets.SetTheme(theme_id)
    ruler = run(ui, """
        local r = W.SkillRuler(UIParent)
        r:Set({ orange = 1, yellow = 20, green = 40, grey = 60 }, 30)
        return r""")
    color = ui.ns.Theme.color
    card_colour = over(list(color.panel.values()), list(color.bg.values())[:3])
    for i, name in enumerate(("orange", "yellow", "green", "grey"), 1):
        got = contrast(list(ruler.numbers[i].textColor.values()), card_colour)
        assert got >= 4.5, (name, round(got, 2))
        assert rgba(ruler.segments[i].color) == theme(ui, name), "the bar keeps the colours players know"


@pytest.mark.parametrize("theme_id", IDS)
def test_the_empty_part_of_a_progress_bar_shows_on_every_card(ui, theme_id):
    ui.ns.Widgets.SetTheme(theme_id)
    track = rgba(run(ui, "return W.Progress(UIParent)").track.color)
    bg = theme(ui, "bg")[:3]
    for ground in ("bg", "panel", "panelAlt"):
        under = over(theme(ui, ground), bg)
        assert contrast(over(track, under), under) >= 1.09, ground
    if theme_id != "night":
        assert track == theme(ui, "panelAlt"), "as it was"


@pytest.mark.parametrize("kind", ("lit", "dim"))
def test_text_is_readable_anywhere_on_either_sky(fc, kind):
    """The brightest cloud decides; a single star behind a letter does not."""
    fc.load("ForeverCompendium/UI/Theme.lua")
    fc.ns.Themes.Apply("night")
    c = {k: list(v.values()) for k, v in fc.ns.Theme.color.items()}
    tint = c["skyLit"][0] if kind == "lit" else 1
    width, height, px = read_tga((ROOT / "ForeverCompendium" / "Art" / "Night" / f"sky-{kind}.tga").read_bytes())
    step, brightest = 4, 0
    for y in range(0, height, step):
        for x in range(0, width, step):
            spot = min(luminance([v / 255 * tint for v in px(x + d, y + d)[:3]]) for d in (0, 1, 2))
            brightest = max(brightest, spot)
    words = ["text", "textDim", "link", "missName", "missText", "starHave", "good", "warn", "yellow", "white"]
    if kind == "dim":
        words += ["accent", "starLack", "bad", "orange", "green"]
    for text in words:
        assert (luminance(c[text]) + .05) / (brightest + .05) >= 4.5, text
    # and the note for whoever puts words on a sky names these colours, and no other
    note = (ROOT / "ForeverCompendium" / "UI" / "Night.lua").read_text(encoding="utf-8")
    note = re.search(r"Words on the lit sky: ([^.]*)\.", note.replace("\n-- ", " "))[1]
    if kind == "lit":
        assert note.replace(" and ", ", ").split(", ") == words


def test_links_in_the_older_themes_keep_the_colour_they_had(fc):
    fc.load("ForeverCompendium/UI/Theme.lua")
    for theme_id in OLDER:
        fc.ns.Themes.Apply(theme_id)
        assert theme(fc, "link") == theme(fc, "accent"), theme_id


def test_names_are_drawn_in_the_link_colour(ui):
    line = run(ui, """return W.LinkText(UIParent, { { text = "Linen Cloth", page = "item", id = 2589 } })""")
    piece = line.pieces[1]
    assert rgba(piece.label.textColor) == theme(ui, "link") != theme(ui, "accent")
    piece.GetScript(piece, "OnEnter")(piece)
    piece.GetScript(piece, "OnLeave")(piece)
    assert rgba(piece.label.textColor) == theme(ui, "link")
    b = run(ui, "return W.ItemButton(UIParent, 2589)")
    assert rgba(b.name.textColor) == theme(ui, "link")


# Letters -----------------------------------------------------------------------------------

def letters_in(path):
    """The characters a .ttf has a shape for, read from its own table."""
    data = path.read_bytes()
    tables = {}
    for i in range(struct.unpack(">H", data[4:6])[0]):
        tag, _sum, at, size = struct.unpack(">4sIII", data[12 + i * 16:28 + i * 16])
        tables[tag] = (at, size)
    cmap = tables[b"cmap"][0]
    found = set()
    for i in range(struct.unpack(">H", data[cmap + 2:cmap + 4])[0]):
        sub = cmap + struct.unpack(">I", data[cmap + 8 + i * 8:cmap + 12 + i * 8])[0]
        if struct.unpack(">H", data[sub:sub + 2])[0] != 4:
            continue
        count = struct.unpack(">H", data[sub + 6:sub + 8])[0] // 2

        def column(n):
            at = sub + 14 + n * count * 2 + (2 if n else 0)
            return struct.unpack(f">{count}H", data[at:at + count * 2]), at
        (last, _), (first, _), (delta, _), (offset, offset_at) = (column(n) for n in range(4))
        for s in range(count):
            for char in range(first[s], min(last[s], 0xFFFE) + 1):
                if offset[s]:
                    at = offset_at + s * 2 + offset[s] + (char - first[s]) * 2
                    glyph = struct.unpack(">H", data[at:at + 2])[0]
                    glyph = (glyph + delta[s]) & 0xFFFF if glyph else 0
                else:
                    glyph = (char + delta[s]) & 0xFFFF
                if glyph:
                    found.add(chr(char))
    return found


LATIN = set("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789 .,:;!?'\"()+-/%&"
            "ÄÖÜäöüßÀÂÇÉÈÊËÎÏÔÙÛàâçéèêëîïôùûœŒÁÍÓÚÑáíóúñ¿¡ÃÕãõªºÌÒìò")
RUSSIAN = set("АБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯабвгдеёжзийклмнопрстуфхцчшщъыьэюя")


def test_each_font_has_the_letters_it_is_used_for():
    files = {name: ROOT / "ForeverCompendium" / "Fonts" / path.rsplit("\\", 1)[1]
             for name, path in TOKENS["font"].items() if name in ("story", "calm", "calmStrong")}
    assert len(files) == 3
    for name, path in files.items():
        has = letters_in(path)
        assert LATIN <= has, (name, sorted(LATIN - has))
        assert (RUSSIAN <= has) == (name != "story"), name


GAME_FONT = "Fonts\\2002.TTF"


@pytest.mark.parametrize("locale,story,calm", [
    ("enUS", True, True), ("deDE", True, True), ("ptBR", True, True),
    ("ruRU", False, True), ("koKR", False, False), ("zhCN", False, False), ("zhTW", False, False),
])
def test_a_language_uses_each_font_that_covers_it(ui, locale, story, calm):
    ui.lua.execute(f'GetLocale = function() return "{locale}" end; STANDARD_TEXT_FONT = [[{GAME_FONT}]]')
    fonts = ui.ns.Theme.font
    for name, own in (("story", story), ("calm", calm), ("calmStrong", calm), ("body", locale[:2] not in ("ru", "ko", "zh"))):
        fs = run(ui, f'return W.Label(UIParent, "x", "{name}", "popBody", "text")')
        assert fs.font[1] == (fonts[name] if own else GAME_FONT), name
        assert fs.font[2] == 15


def test_the_pop_up_sizes_are_those_of_the_draft(ui):
    size = ui.ns.Theme.size
    assert {n: v for n, v in size.items() if n.startswith("pop")} == {
        "popSmall": 14, "popBody": 15, "popPair": 16, "popButton": 17, "popHead": 22, "popItem": 21, "popName": 23,
        "popBox": 24, "popTitle": 26}


# The clock ------------------------------------------------------------------------------------

EFFECT = """
    local effect = { steps = 0, seconds = 0 }
    function effect:Step(dt) self.steps, self.seconds = self.steps + 1, self.seconds + dt end
    W.Clock.Start(effect)
    return effect"""


def test_the_clock_steps_at_most_thirty_times_a_second_and_loses_no_time(ui):
    for fps in (240, 144, 60, 20):
        e = run(ui, EFFECT)
        tick(ui, 1 / fps, fps * 2)
        assert e.steps <= 60 and e.steps >= min(fps, 27) * 2 - 4, (fps, e.steps)
        assert e.seconds == pytest.approx(2, abs=.05)
        clock(ui).Stop(e)


def test_the_clock_is_stopped_when_nothing_moves(ui):
    ticking = clock(ui).frame
    assert ticking.scripts.OnUpdate is None, "a fresh start: nothing moves"
    a, b = run(ui, EFFECT), run(ui, EFFECT)
    clock(ui).Start(a)
    assert clock(ui).Count() == 2, "started twice, counted once"
    assert ticking.scripts.OnUpdate is not None
    clock(ui).Stop(a)
    assert ticking.scripts.OnUpdate is not None
    clock(ui).Stop(b)
    assert ticking.scripts.OnUpdate is None and clock(ui).Count() == 0
    clock(ui).Stop(b)


def test_one_frame_drives_everything(ui):
    run(ui, """
        for i = 1, 5 do
            local f = CreateFrame("Frame", nil, UIParent)
            f:SetSize(300, 100)
            W.Trim(f, 2, true)
        end""")
    ticking = [f for f in ui.g.WowStub.frames.values() if f.scripts and f.scripts.OnUpdate]
    assert len(ticking) == 1 and clock(ui).Count() == 5


def test_an_effect_that_fails_is_taken_off_the_clock_and_said_once(ui):
    e = run(ui, """
        local effect = { still = 0 }
        function effect:Step() error("no such thing") end
        function effect:Still() self.still = self.still + 1 end
        W.Clock.Start(effect)
        return effect""")
    ok = run(ui, EFFECT)
    tick(ui, .05, 10)
    assert clock(ui).Count() == 1 and e.still == 1 and ok.steps >= 9
    clock(ui).Start(e)
    assert clock(ui).Count() == 1, "it does not get another turn"
    printed = list(ui.g.WowStub.printed.values())
    assert len(printed) == 1 and "moving colours" in printed[0]
    ui.g.WowStub.printed = ui.lua.table()


def test_a_step_can_stop_other_effects(ui):
    """A pop-up that has faded out hides, and takes its own moving edges with it."""
    for fade_first in ("true", "false"):
        fade = run(ui, f"""
            local pop = CreateFrame("Frame", nil, UIParent)
            pop:SetSize(600, 400)
            local fade = {{ left = .1, steps = 0 }}
            function fade:Step(seconds)
                self.left, self.steps = self.left - seconds, self.steps + 1
                if self.left <= 0 then
                    W.Clock.Stop(self)
                    pop:Hide()
                end
            end
            if {fade_first} then W.Clock.Start(fade) end
            for i = 1, 3 do
                local card = CreateFrame("Frame", nil, pop)
                card:SetSize(300, 100)
                W.Trim(card, 2, true)
            end
            W.Clock.Start(fade)
            return fade""")
        assert clock(ui).Count() == 4
        tick(ui, .05, 6)
        assert clock(ui).Count() == 0 and fade.steps == 2
        assert clock(ui).frame.scripts.OnUpdate is None


def test_no_effect_gets_two_turns_in_one_step(ui):
    a, b = run(ui, EFFECT), run(ui, EFFECT)
    ui.lua.execute("""
        local clock, a, b = ...
        local step = b.Step
        function b:Step(seconds) step(self, seconds) clock.Stop(a) end""", clock(ui), a, b)
    tick(ui, .05)
    assert (b.steps, b.seconds) == (1, .05)
    assert a.steps <= 1 and clock(ui).Count() == 1


def test_an_effect_stopped_by_another_gets_no_turn_after_it(ui):
    first = run(ui, EFFECT)
    second = run(ui, EFFECT)
    ui.lua.execute("""
        local clock, a, b = ...
        function a:Step() clock.Stop(b) end""", clock(ui), first, second)
    tick(ui, .05)
    before = second.steps
    tick(ui, .05, 4)
    assert second.steps == before <= 1


def test_the_switch_and_the_theme_reach_every_effect(ui):
    """Off means off, also for an effect that was not written to look at the switch."""
    careful = run(ui, """
        local effect = { steps = 0, updates = 0 }
        function effect:Step() self.steps = self.steps + 1 end
        function effect:Update()
            self.updates = self.updates + 1
            if W.Motion() then W.Clock.Start(self) else W.Clock.Stop(self) end
        end
        W.Clock.Start(effect)
        return effect""")
    plain = run(ui, EFFECT)
    plain.still = 0
    ui.lua.execute("local e = ...; function e:Still() self.still = self.still + 1 end", plain)
    ui.ns.Widgets.SetMotion(False)
    assert clock(ui).Count() == 0 and clock(ui).frame.scripts.OnUpdate is None
    assert careful.updates == 1 and plain.still == 1
    clock(ui).Start(plain)
    tick(ui, .05, 5)
    assert clock(ui).Count() == 0 and plain.steps == careful.steps == 0, "and nothing starts while it is off"
    ui.ns.Widgets.SetTheme("glass")
    assert careful.updates == 2
    ui.ns.Widgets.SetMotion(True)
    assert clock(ui).Count() == 1, "one that looks at the switch goes on by itself"


# What the game refuses -----------------------------------------------------------------------------

EVERYTHING = """
    UIStub.icons[1] = 5
    local function card(w, h)
        local c = CreateFrame("Button", nil, UIParent)
        c:SetSize(w, h)
        return c
    end
    local c, d = card(300, 120), card(300, 100)
    W.Sky(c, "lit", 5, 5)
    c.trim, d.trim = W.Trim(c, 2), W.Trim(d, 2.25, true)
    c.icon = W.GlowIcon(c, 40)
    c.icon:SetItem(1)
    c.icon:Follow(c)
    c.button = W.MainButton(c, "Craft")
    W.NeedTag(c):Set(2)
    W.Star(c):Set("lack")
    local enter, leave = c:GetScript("OnEnter"), c:GetScript("OnLeave")
    enter(c)
    UIStub.Tick(.05, 5)
    d:SetSize(320, 100)
    d:Hide()
    d:Show()
    c.button:GetScript("OnEnter")(c.button)
    c.button:SetEnabled(false)
    c.button:SetEnabled(true)
    W.SetTheme("glass")
    W.SetTheme("night")
    W.SetMotion(false)
    W.SetMotion(true)
    UIStub.Tick(.05, 5)
    c.other = d
    c.leave = function() leave(c) UIStub.Tick(.05, 10) end
    return c"""


@pytest.mark.parametrize("name", ("SetGradient", "SetSnapToPixelGrid", "SetTexelSnappingBias", "SetTextureSliceMargins",
                                  "SetBlendMode", "SetDesaturated", "eight places", "SetRGBA"))
@pytest.mark.parametrize("how", ("missing", "refuses"))
def test_a_game_function_that_fails_never_reaches_the_player_as_an_error(ui, name, how):
    if name == "eight places":
        ui.lua.execute("""
            local real = UIStub.TextureMethods.SetTexCoord
            UIStub.TextureMethods.SetTexCoord = function(self, ...)
                if select("#", ...) == 8 then error("no such thing") end
                real(self, ...)
            end""")
    elif name == "SetRGBA":
        ui.lua.execute("""
            local real, how = CreateColor, ...
            CreateColor = function(...)
                local c = real(...)
                c.SetRGBA = how == "refuses" and function() error("no such thing") end or nil
                return c
            end""", how)
    else:
        ui.g.UIStub.TextureMethods[name] = None if how == "missing" else ui.lua.eval('function() error("no such thing") end')
    c = run(ui, EVERYTHING)
    assert c.icon.texture.IsVisible(c.icon.texture), "the picture itself is there"
    assert c.button.shape.fill.IsVisible(c.button.shape.fill)
    if name == "eight places":
        assert shown(c.other.trim) and rgba(c.other.trim.sides.left.color) == theme(ui, "tileLine"), "one plain colour"
        assert shown(c.trim) and rgba(c.trim.sides.left.color) == theme(ui, "accent")
        assert len(coords(c.trim.sides.left)) == 4
    c.leave()
    assert not shown(c.trim) and not c.icon.on
    printed = list(ui.g.WowStub.printed.values())
    assert all("moving colours" in line for line in printed) and len(printed) <= 1, printed
    ui.g.WowStub.printed = ui.lua.table()


def test_an_edge_that_can_not_be_drawn_at_all_is_left_out(ui):
    c = card(ui)
    ui.g.UIStub.TextureMethods.SetTexCoord = ui.lua.eval('function() error("no such thing") end')
    tick(ui, .05, 3)
    assert not shown(c.trim) and clock(ui).Count() == 0
    c.SetSize(c, 320, 100)
    c.Hide(c)
    c.Show(c)
    ui.ns.Widgets.SetTheme("glass")
    ui.ns.Widgets.SetMotion(False)
    assert not shown(c.trim)
    assert len(list(ui.g.WowStub.printed.values())) == 1, "said once"
    ui.g.WowStub.printed = ui.lua.table()


def test_one_effect_that_fails_does_not_keep_the_others_from_a_new_theme(ui):
    cards = [card(ui) for _ in range(6)]
    cards[2].trim.Update = ui.lua.eval('function() error("no such thing") end')
    ui.ns.Widgets.SetTheme("glass")
    assert clock(ui).Count() == 0
    assert all(rgba(c.trim.sides.top.color) == theme(ui, "tileLine") for c in cards[3:])
    ui.g.WowStub.printed = ui.lua.table()


# The running edge ---------------------------------------------------------------------------------

TRIM = """
    local card = CreateFrame("Frame", nil, UIParent)
    card:SetSize(%d, %d)
    card.trim = W.Trim(card, %s, %s)
    return card"""


def card(fc, width=316, height=145, thickness=2, always=True):
    return run(fc, TRIM % (width, height, thickness, "true" if always else "false"))


def shown(trim):
    return trim.frame.IsVisible(trim.frame)


def coords(tex):
    return list(tex.texCoord.values())


def side_places(trim):
    """Where in the strip each side starts and ends, going round clockwise."""
    s, laps = trim.sides, TOKENS["motion"]["laps"]
    top, right, bottom, left = (coords(s[n]) for n in ("top", "right", "bottom", "left"))
    assert len(top) == len(bottom) == 4 and len(right) == len(left) == 8
    # eight values: upper left, lower left, upper right, lower right, each across then down
    return [tuple(v * laps for v in pair) for pair in
            ((top[0], top[1]), (right[0], right[2]), (bottom[1], bottom[0]), (left[2], left[0]))]


@pytest.mark.parametrize("width,height", [(316, 145), (738, 160), (300, 32), (1800, 900)])
def test_the_edge_is_one_unbroken_rainbow_all_the_way_round(ui, width, height):
    trim = card(ui, width, height).trim
    tick(ui, .37, 3)
    places = side_places(trim)
    lap = trim.lap
    assert (2 * (width + height)) / lap == pytest.approx(round(2 * (width + height) / lap)), "a whole number of rainbows"
    for (a, b), length in zip(places, (width, height, width, height)):
        assert 0 <= a < b <= TOKENS["motion"]["laps"], "always inside the picture, so nothing has to wrap round"
        assert (b - a) * lap == pytest.approx(length - 20)
    for (_, b), (a, _) in zip(places, places[1:] + places[:1]):
        gap = (a - b) % 1
        assert gap * lap == pytest.approx(20), "the corner between two sides is one corner long"
    # the corner has the colour halfway between the sides it joins
    corners = trim.corners
    for name, (_, b) in zip(("topright", "bottomright", "bottomleft", "topleft"), places):
        want = rainbow("edge", b + 10 / lap)
        assert list(corners[name].color.values())[:3] == pytest.approx(want), name


def test_the_colours_run_clockwise_at_the_speed_of_the_design(ui):
    trim = card(ui).trim
    before = side_places(trim)
    tick(ui, .1)
    after = side_places(trim)
    for (a, _), (b, _) in zip(before, after):
        # a fixed place on the edge shows what was a little further back
        assert (a - b) % 1 * trim.lap == pytest.approx(TOKENS["motion"]["slow"] * .1)
    quick = card(ui, always=False)
    point_at(quick)
    before = side_places(quick.trim)
    tick(ui, .1)
    assert (before[0][0] - side_places(quick.trim)[0][0]) % 1 * quick.trim.lap == \
        pytest.approx(TOKENS["motion"]["run"] * .1)


def test_an_edge_that_always_runs_stops_while_its_card_is_hidden(ui):
    c = card(ui)
    assert shown(c.trim) and clock(ui).Count() == 1
    c.Hide(c)
    assert clock(ui).Count() == 0
    c.Show(c)
    assert clock(ui).Count() == 1


def test_an_edge_runs_only_while_its_card_is_pointed_at(ui):
    c = card(ui, always=False)
    assert not shown(c.trim) and clock(ui).Count() == 0
    point_at(c)
    assert shown(c.trim) and clock(ui).Count() == 1
    point_at(c, False)
    assert not shown(c.trim) and clock(ui).Count() == 0


def test_a_chosen_switch_has_a_thin_edge_that_runs_only_when_pointed_at(ui):
    """So that the one card for now is the only thing that moves by itself."""
    T, c = ui.ns.Theme, card(ui, 154, 32, always=False)
    c.trim.Rest(c.trim, True)
    assert shown(c.trim) and clock(ui).Count() == 0
    assert across(c.trim) == ({1}, {T.texture.arc10x1}, {T.texture.rainbow})
    still = side_places(c.trim)
    tick(ui, .1, 3)
    assert side_places(c.trim) == still
    point_at(c)
    assert clock(ui).Count() == 1 and across(c.trim) == ({2}, {T.texture.arc10x2}, {T.texture.rainbow})
    tick(ui, .1)
    assert side_places(c.trim) != still
    point_at(c, False)
    assert shown(c.trim) and clock(ui).Count() == 0 and across(c.trim)[0] == {1}
    point_at(c)
    c.Hide(c)
    c.Show(c)
    assert shown(c.trim) and clock(ui).Count() == 0 and across(c.trim)[0] == {1}, "there again, and at rest"
    ui.ns.Widgets.SetMotion(False)
    assert shown(c.trim), "it does not move, so it stays"
    ui.ns.Widgets.SetTheme("glass")
    assert not shown(c.trim), "there its own outline says that it is chosen"
    ui.ns.Widgets.SetTheme("night")
    assert shown(c.trim)
    c.trim.Rest(c.trim, False)
    assert not shown(c.trim) and clock(ui).Count() == 0


def across(trim):
    """How thick the four sides are drawn, and the pictures of the corners and the strip."""
    s = trim.sides
    sides = {s.top.GetHeight(s.top), s.bottom.GetHeight(s.bottom), s.left.GetWidth(s.left), s.right.GetWidth(s.right)}
    return sides, {t.texture for t in trim.corners.values()}, {t.texture for t in s.values()}


@pytest.mark.parametrize("asked,thick,name", [(None, 2, "2"), (2, 2, "2"), (2.25, 2.25, "225"), (3, 2.25, "225")])
def test_an_edge_is_two_pixels_or_two_and_a_quarter(ui, asked, thick, name):
    """The owner's choice (2026-12-21): the bold edge of 3 pixels was a little too thick."""
    T = ui.ns.Theme
    trim = run(ui, TRIM % (300, 100, "nil" if asked is None else asked, "true")).trim
    assert trim.thickness == thick
    strip = "rainbow" if thick == 2 else "rainbow225"
    drawn = 2 if thick == 2 else TOKENS["layout"]["trimBand"]      # the bold strip fades out over its four rows
    assert across(trim) == ({drawn}, {T.texture[f"arc10x{name}"]}, {T.texture[strip]})
    ui.ns.Widgets.SetTheme("glass")
    assert across(trim) == ({thick}, {T.texture[f"arc10x{name}"]}, {T.texture.flat})
    ui.ns.Widgets.SetTheme("night")
    assert across(trim)[0] == {drawn}


def test_the_mouse_over_something_inside_the_card_has_not_left_it(ui):
    c = card(ui, always=False)
    point_at(c)
    onto_a_button(ui, c)
    tick(ui, .05, 3)
    assert shown(c.trim)
    away(ui)
    tick(ui, .05)
    assert not shown(c.trim) and clock(ui).Count() == 0


def onto_a_button(fc, c):
    """The mouse goes from the card to a button on it: over the card still, but the card is told that it left."""
    fc.g.UIStub.mouseOver = c
    fc.g.UIStub.mouseFocus = run(fc, """
        local parent = ...
        local group = CreateFrame("Frame", nil, select(2, ...))
        return CreateFrame("Button", nil, group)""", c)
    point_at(c, False)


def away(fc):
    fc.g.UIStub.mouseOver = fc.g.UIStub.mouseFocus = None


def lit_card(fc):
    """A card with an edge and an icon that follows it, pointed at."""
    fc.g.UIStub.icons[LINEN] = ICON
    c = card(fc, always=False)
    c.icon = run(fc, f"""
        local icon = W.GlowIcon(select(2, ...), 40)
        icon:SetItem({LINEN})
        icon:Follow(select(2, ...))
        return icon""", c)
    point_at(c)
    tick(fc, .05, 5)
    assert shown(c.trim) and rolling(c.icon)
    return c


def test_the_mouse_on_a_window_in_front_of_the_card_has_left_it(ui):
    c = lit_card(ui)
    ui.g.UIStub.mouseOver = c                # its place is still over the card
    ui.g.UIStub.mouseFocus = run(ui, 'return CreateFrame("Frame", nil, UIParent)')
    point_at(c, False)
    tick(ui, .05, 10)
    assert not shown(c.trim) and not rolling(c.icon) and clock(ui).Count() == 0


def test_a_frame_the_addon_may_not_ask_about_is_not_part_of_the_card(ui):
    c = lit_card(ui)
    onto_a_button(ui, c)
    ui.g.UIStub.mouseFocus = run(ui, """
        local f = CreateFrame("Frame", nil, UIParent)
        f.GetParent = function() error("forbidden") end
        return f""")
    tick(ui, .05, 10)
    assert not shown(c.trim) and clock(ui).Count() == 0


def test_a_game_that_can_not_name_the_frame_under_the_mouse_compares_places(ui):
    ui.g.GetMouseFoci = None
    c = lit_card(ui)
    onto_a_button(ui, c)
    tick(ui, .05, 3)
    assert shown(c.trim)
    away(ui)
    tick(ui, .05, 10)
    assert not shown(c.trim) and clock(ui).Count() == 0


@pytest.mark.parametrize("change", ("the switch", "another theme"))
def test_nothing_stays_lit_when_the_clock_stops_while_the_mouse_is_on_a_button_of_the_card(ui, change):
    """Only the clock notices the mouse leaving from there, so without it the mouse counts as gone."""
    c = lit_card(ui)
    onto_a_button(ui, c)
    tick(ui, .05, 2)
    if change == "the switch":
        ui.ns.Widgets.SetMotion(False)
    else:
        ui.ns.Widgets.SetTheme("glass")
    assert clock(ui).Count() == 0
    assert not shown(c.trim) and not rolling(c.icon)
    assert rgba(c.icon.edges.top.color) == theme(ui, "iconLine")
    away(ui)
    point_at(c)
    assert shown(c.trim) and rgba(c.icon.edges.top.color) == theme(ui, "accent"), "pointed at again"


def test_the_mouse_on_the_card_itself_survives_the_switch(ui):
    c = lit_card(ui)
    ui.ns.Widgets.SetMotion(False)
    assert shown(c.trim) and rolling(c.icon), "still colours"


@pytest.mark.parametrize("theme_id", ("night", "glass"))
def test_a_card_too_small_for_its_corners_has_no_edge_at_all(ui, theme_id):
    ui.ns.Widgets.SetTheme(theme_id)
    low, small = card(ui, 300, 20), card(ui, 300, 20, always=False)
    point_at(small)
    for c in (low, small):
        parts = list(c.trim.sides.values()) + list(c.trim.corners.values())
        assert not any(p.IsVisible(p) for p in parts), "no loose corners"
    assert clock(ui).Count() == 0
    low.SetSize(low, 300, 21)
    assert all(p.IsVisible(p) for p in list(low.trim.sides.values()) + list(low.trim.corners.values()))
    assert clock(ui).Count() == (1 if theme_id == "night" else 0)


def test_a_card_that_shrinks_takes_its_edge_with_it(ui):
    c = card(ui, 300, 100)
    c.SetSize(c, 300, 20)
    parts = list(c.trim.sides.values()) + list(c.trim.corners.values())
    assert not any(p.IsVisible(p) for p in parts) and clock(ui).Count() == 0
    c.SetSize(c, 300, 60)
    assert all(p.IsVisible(p) for p in parts) and clock(ui).Count() == 1
    assert c.trim.sides.left.GetHeight(c.trim.sides.left) == 40


def test_a_card_hidden_under_the_mouse_comes_back_without_its_edge(ui):
    c = card(ui, always=False)
    point_at(c)
    c.Hide(c)
    c.Show(c)
    assert not shown(c.trim) and clock(ui).Count() == 0


def test_the_edge_keeps_the_scripts_the_card_had(ui):
    c = run(ui, """
        local card = CreateFrame("Button", nil, UIParent)
        card:SetSize(100, 40)
        card.seen = 0
        card:SetScript("OnEnter", function(self) self.seen = self.seen + 1 end)
        card.trim = W.Trim(card, 2)
        return card""")
    point_at(c)
    assert c.seen == 1 and shown(c.trim)


def test_the_edge_follows_the_size_of_its_card(ui):
    c = card(ui)
    c.SetSize(c, 500, 100)
    places = side_places(c.trim)
    assert (places[0][1] - places[0][0]) * c.trim.lap == pytest.approx(480)


@pytest.mark.parametrize("theme_id", OLDER)
def test_in_another_theme_the_edge_is_plain_and_still(ui, theme_id):
    always, pointed = card(ui), card(ui, always=False)
    ui.ns.Widgets.SetTheme(theme_id)
    point_at(pointed)
    assert clock(ui).Count() == 0
    for c, colour in ((always, "tileLine"), (pointed, "accent")):
        assert shown(c.trim)
        parts = list(c.trim.sides.values()) + list(c.trim.corners.values())
        assert all(rgba(p.color) == theme(ui, colour) for p in parts), theme_id
        assert c.trim.sides.top.texture == ui.ns.Theme.texture.flat
    ui.ns.Widgets.SetTheme("night")
    assert clock(ui).Count() == 2 and always.trim.sides.top.texture == ui.ns.Theme.texture.rainbow


def test_without_its_strip_the_edge_is_plain(ui):
    ui.g.UIStub.missingTextures[ui.ns.Theme.texture.rainbow] = True
    c = card(ui)
    assert shown(c.trim) and clock(ui).Count() == 0
    assert rgba(c.trim.sides.left.color) == theme(ui, "tileLine")


def test_without_its_corners_the_sides_run_right_into_them(ui):
    ui.g.UIStub.missingTextures[ui.ns.Theme.texture.arc10x2] = True
    c = card(ui)
    t = c.trim
    assert not any(p.IsShown(p) for p in t.corners.values())
    assert t.sides.top.GetWidth(t.sides.top) == 316
    assert clock(ui).Count() == 1


# The rolling icon ------------------------------------------------------------------------------------

LINEN, ICON = 2589, 132889


@pytest.fixture
def icon(ui):
    ui.g.UIStub.icons[LINEN] = ICON
    return run(ui, f"""
        local icon = W.GlowIcon(UIParent, 50)
        icon:SetItem({LINEN})
        return icon""")


def pieces(icon):
    return list(icon.wave.values()) if icon.wave else []


def rolling(icon):
    return any(p.IsVisible(p) for p in pieces(icon))


def test_an_icon_is_in_full_colour_at_rest_and_builds_nothing_more(ui, icon):
    assert icon.texture.IsVisible(icon.texture) and icon.texture.texture == ICON
    assert (icon.GetWidth(icon), icon.GetHeight(icon)) == (50, 50)
    assert not icon.texture.desaturated and icon.wave is None
    assert clock(ui).Count() == 0


def test_pointed_at_a_rainbow_rolls_across_it_in_slices(ui, icon):
    icon.Hover(icon, True)
    assert clock(ui).Count() == 1
    tick(ui, .05, 10)
    wave = pieces(icon)
    assert len(wave) == 12 and rolling(icon)
    lap = 50 * TOKENS["motion"]["roll"]
    left = 1
    for piece in wave:
        assert piece.texture == ICON and piece.desaturated is True
        assert piece.GetLeft(piece) - icon.GetLeft(icon) == pytest.approx(left), "side by side, no gaps"
        width = piece.GetWidth(piece)
        way, a, b = piece.gradient.values()
        assert way == "HORIZONTAL"
        for colour, x in ((a, left), (b, left + width)):
            assert list(colour.values())[:3] == pytest.approx(rainbow("icon", x / lap - icon.phase))
            assert colour[4] == pytest.approx(.8), "over the full colour, not instead of it"
        left += width
    assert left == pytest.approx(49)
    cut = [coords(p) for p in wave]
    assert all(a[1] == pytest.approx(b[0]) for a, b in zip(cut, cut[1:])), "each slice shows its own part"
    assert (cut[0][0], cut[-1][1]) == (cut[0][2], cut[0][3]), "together the whole picture, as at rest"


def test_a_wave_crosses_in_the_beat_it_was_given(ui):
    ui.g.UIStub.icons[LINEN] = ICON
    for beat in (1.1, None):
        icon = run(ui, f"""
            local icon = W.GlowIcon(UIParent, 32, {beat or 'nil'})
            icon:SetItem({LINEN})
            icon:Hover(true)
            return icon""")
        before = icon.phase
        tick(ui, .11)
        assert (icon.phase - before) % 1 == pytest.approx(.11 / (beat or 1.5))
        icon.Hover(icon, False)


def test_the_wave_fades_in_and_out_and_then_the_clock_stops(ui, icon):
    icon.Hover(icon, True)
    tick(ui, .05)
    first = pieces(icon)[0].gradient[2][4]
    assert 0 < first < .8
    tick(ui, .05, 5)
    assert pieces(icon)[0].gradient[2][4] == pytest.approx(.8)
    icon.Hover(icon, False)
    tick(ui, .05)
    assert rolling(icon) and pieces(icon)[0].gradient[2][4] < .8
    tick(ui, .05, 5)
    assert not rolling(icon) and clock(ui).Count() == 0


def test_a_soft_glow_in_the_same_colours_stands_behind(ui, icon):
    icon.Hover(icon, True)
    tick(ui, .05, 10)
    glow = list(icon.glow.values())
    assert glow and all(p.IsVisible(p) and p.texture == ui.ns.Theme.texture.glow for p in glow)
    assert all(p.layer == "BACKGROUND" for p in glow), "behind the picture"
    wide = 50 * TOKENS["layout"]["iconGlow"]
    assert sum(p.GetWidth(p) for p in glow) == pytest.approx(wide)
    assert icon.GetLeft(icon) - glow[0].GetLeft(glow[0]) == pytest.approx((wide - 50) / 2)


def test_a_painted_picture_glows_in_its_own_shape(ui):
    icon = run(ui, """
        local icon = W.GlowIcon(UIParent, 48)
        icon:SetPainted("tailoring")
        icon:Hover(true)
        return icon""")
    tick(ui, .05, 10)
    assert icon.picture.texture.endswith(r"Painted\tailoring.tga")
    assert all(p.texture == icon.picture.texture for p in pieces(icon))
    assert all(p.texture.endswith(r"Night\glow-tailoring.tga") for p in icon.glow.values())
    assert not any(e.IsShown(e) for e in icon.edges.values()), "a painted picture stands free: only items have a frame"
    icon.SetPainted(icon, "gold")
    assert all(p.texture.endswith(r"Painted\gold.tga") for p in pieces(icon)), "reused for another picture"


def test_every_painted_name_has_its_glow(ui):
    folder = ROOT / "ForeverCompendium" / "Art"
    for path in (folder / "Painted").glob("*.tga"):
        if path.stem in ("valley", "gate"):
            continue
        icon = run(ui, f"""
            local icon = W.GlowIcon(UIParent, 48)
            icon:SetPainted("{path.stem}")
            icon:Hover(true)
            return icon""")
        assert icon.picture.texture.endswith("Painted\\" + path.name), path.stem
        glow = icon.glow[1].texture.rsplit("\\", 1)[1]
        assert (folder / "Night" / glow).is_file(), glow
        icon.Hover(icon, False)


def test_a_picture_still_on_its_way_does_not_glow(ui):
    icon = run(ui, """
        local icon = W.GlowIcon(UIParent, 50)
        icon:SetItem(9999)
        icon:Hover(true)
        return icon""")
    assert icon.blank.IsVisible(icon.blank) and not rolling(icon) and clock(ui).Count() == 0
    ui.g.UIStub.icons[9999] = 777
    ui.g.WowStub.Fire("GET_ITEM_INFO_RECEIVED", 9999)
    tick(ui, .05, 5)
    assert icon.texture.texture == 777 and rolling(icon), "it starts when the picture arrives under the mouse"
    assert all(p.texture == 777 for p in pieces(icon))


def test_an_icon_can_be_given_any_picture_and_be_emptied(ui, icon):
    icon.SetTexture(icon, 135990)
    assert icon.texture.texture == 135990 and icon.itemID is None
    icon.SetPainted(icon, "gold")
    assert icon.picture.IsVisible(icon.picture) and not icon.texture.IsVisible(icon.texture)
    icon.SetItem(icon, LINEN)
    assert not icon.picture.IsVisible(icon.picture) and icon.texture.texture == ICON
    icon.SetItem(icon, None)
    assert icon.blank.IsVisible(icon.blank) and not icon.texture.IsVisible(icon.texture)


@pytest.mark.parametrize("path", (r"Interface\Icons\gone", r"Interface\AddOns\x\gone.tga"))
def test_a_picture_that_does_not_load_leaves_the_plain_symbol(ui, icon, path):
    ui.g.UIStub.missingTextures[path] = True
    icon.SetTexture(icon, path)
    icon.Hover(icon, True)
    assert icon.blank.IsVisible(icon.blank) and not icon.texture.IsVisible(icon.texture)
    assert not any(e.IsShown(e) for e in icon.edges.values()) and clock(ui).Count() == 0
    icon.SetTexture(icon, 135990)
    assert icon.texture.texture == 135990 and not icon.blank.IsVisible(icon.blank) and clock(ui).Count() == 1


def test_a_late_item_does_not_replace_a_newer_picture(ui):
    icon = run(ui, """
        local icon = W.GlowIcon(UIParent, 50)
        icon:SetItem(9999)
        icon:SetPainted("gold")
        return icon""")
    ui.g.UIStub.icons[9999] = 777
    ui.g.WowStub.Fire("GET_ITEM_INFO_RECEIVED", 9999)
    assert icon.picture.IsVisible(icon.picture) and not icon.texture.IsVisible(icon.texture)


def test_an_icon_stops_when_it_is_hidden(ui, icon):
    icon.Hover(icon, True)
    tick(ui, .05, 10)
    icon.Hide(icon)
    assert clock(ui).Count() == 0
    icon.Show(icon)
    assert not rolling(icon) and clock(ui).Count() == 0


def test_an_icon_can_follow_the_card_it_is_on(ui, icon):
    c = run(ui, """
        local card = CreateFrame("Button", nil, UIParent)
        card:SetSize(300, 80)
        return card""")
    icon.Follow(icon, c)
    point_at(c)
    assert clock(ui).Count() == 1
    point_at(c, False)
    tick(ui, .05, 5)
    assert clock(ui).Count() == 0


@pytest.mark.parametrize("missing", ("no function", "no colours", "older form"))
def test_where_the_game_cannot_draw_the_wave_the_icon_is_tinted_softly(ui, icon, missing):
    if missing == "no function":
        ui.g.UIStub.TextureMethods.SetGradient = None
    elif missing == "no colours":
        ui.g.CreateColor = None
    else:
        ui.lua.execute('UIStub.TextureMethods.SetGradient = function() error("bad argument") end')
    icon.Hover(icon, True)
    seen = []
    for _ in range(80):
        tick(ui, .05)
        assert not rolling(icon)
        up = [icon.whole] if icon.whole.IsVisible(icon.whole) else []
        assert len(up) == 1 and up[0].desaturated is True, "the whole icon in one piece"
        seen.append(list(up[0].color.values()))
    assert up[0].GetWidth(up[0]) == 48 and seen[-1][3] < .8
    jump = max(abs(a - b) for one, two in zip(seen[4:], seen[5:]) for a, b in zip(one, two))
    assert jump < .15, "through the rainbow without a flash"
    assert len({tuple(round(v, 1) for v in c) for c in seen}) > 8
    icon.Hover(icon, False)
    tick(ui, .05, 5)
    assert not icon.whole.IsVisible(icon.whole) and clock(ui).Count() == 0


@pytest.mark.parametrize("theme_id", OLDER)
def test_in_another_theme_an_icon_only_gets_a_brighter_edge(ui, icon, theme_id):
    icon.Hover(icon, True)
    tick(ui, .05, 10)
    ui.ns.Widgets.SetTheme(theme_id)
    assert not rolling(icon) and clock(ui).Count() == 0
    assert rgba(icon.edges.top.color) == theme(ui, "accent")
    icon.Hover(icon, False)
    assert rgba(icon.edges.top.color) == theme(ui, "iconLine")
    icon.Hover(icon, True)
    ui.ns.Widgets.SetTheme("night")
    assert clock(ui).Count() == 1, "still pointed at: the wave is back"


# The sky ----------------------------------------------------------------------------------------------

SKY = """
    local card = CreateFrame("Frame", nil, UIParent)
    card:SetSize(%d, %d)
    card.sky = W.Sky(card, "%s", %d, %d)
    return card"""


def sky_card(fc, width=316, height=145, kind="lit", x=0, y=0):
    return run(fc, SKY % (width, height, kind, x, y))


def test_a_card_shows_its_part_of_the_sky_at_the_designs_size(ui):
    c = sky_card(ui, x=60, y=96)
    tex = c.sky.picture
    assert tex.IsVisible(tex) and tex.texture == ui.ns.Theme.texture.skyLit
    assert coords(tex) == pytest.approx([60 / 820, (60 + 316) / 820, 96 / 410, (96 + 145) / 410])
    assert rgba(tex.color) == theme(ui, "skyLit"), "held back a little, so that text on it can be read"
    d = sky_card(ui, kind="dim", x=300, y=100)
    assert d.sky.picture.texture == ui.ns.Theme.texture.skyDim
    assert coords(d.sky.picture) == pytest.approx([300 / 760, 616 / 760, 100 / 380, 245 / 380])
    assert rgba(d.sky.picture.color) == [1, 1, 1, 1]


@pytest.mark.parametrize("width,height,x,y", [(316, 145, 700, 390), (316, 145, -40, -900), (1500, 200, 60, 0), (300, 900, 10, 10)])
def test_any_place_and_size_stays_inside_the_picture(ui, width, height, x, y):
    c = sky_card(ui, width, height, "dim", x, y)
    left, right, top, bottom = coords(c.sky.picture)
    assert 0 <= left < right <= 1.0001 and 0 <= top < bottom <= 1.0001
    assert (right - left) / width * 2 == pytest.approx((bottom - top) / height), "not stretched out of shape"


def test_the_sky_moves_with_the_size_of_its_card(ui):
    c = sky_card(ui)
    c.SetSize(c, 410, 205)
    assert coords(c.sky.picture) == pytest.approx([0, .5, 0, .5])


def test_a_card_that_is_used_again_keeps_its_one_sky(ui):
    c = sky_card(ui)
    before = len(list(c.stubChildren.values()))
    again = ui.ns.Widgets.Sky(c, "dim", 41, 20)
    assert ui.lua.eval("rawequal")(again, c.sky) and len(list(c.stubChildren.values())) == before
    assert c.sky.picture.texture == ui.ns.Theme.texture.skyDim
    assert coords(c.sky.picture)[0] == pytest.approx(41 / 760)


def test_the_corners_of_the_sky_are_covered_in_the_colour_behind_the_card(ui):
    c = sky_card(ui)
    corners = c.sky.corners
    assert len(list(corners.values())) == 4
    for name, p in corners.items():
        assert p.IsVisible(p) and p.texture == ui.ns.Theme.texture.cut10
        assert rgba(p.color) == theme(ui, "bg")
        assert p.layer == "BACKGROUND" and p.sublevel > c.sky.picture.sublevel, "over the sky, under everything else"
    l, r, t, b = coords(corners.bottomright)
    assert l > r and t > b, "turned round for the opposite corner"
    c.sky.Behind(c.sky, "panel")
    assert rgba(corners.topleft.color) == theme(ui, "panel")
    assert c.sky.shape.line.texture == ui.ns.Theme.texture.line10
    assert rgba(c.sky.shape.line.color) == theme(ui, "listLine")


@pytest.mark.parametrize("theme_id", OLDER)
def test_the_other_themes_get_their_panel_colour_and_no_picture_behind_text(ui, theme_id):
    c = sky_card(ui)
    ui.ns.Widgets.SetTheme(theme_id)
    fresh = sky_card(ui, kind="dim")
    for each in (c, fresh):
        assert not each.sky.picture.IsVisible(each.sky.picture)
        assert not any(p.IsVisible(p) for p in each.sky.corners.values())
        assert rgba(each.sky.shape.fill.color) == theme(ui, "panel")
    ui.ns.Widgets.SetTheme("night")
    assert c.sky.picture.IsVisible(c.sky.picture) and fresh.sky.picture.IsVisible(fresh.sky.picture)


def test_a_sky_that_does_not_load_leaves_the_panel(ui):
    ui.g.UIStub.missingTextures[ui.ns.Theme.texture.skyLit] = True
    c = sky_card(ui)
    assert not c.sky.picture.IsVisible(c.sky.picture)
    assert rgba(c.sky.shape.fill.color) == theme(ui, "panel") and theme(ui, "panel")[3] == 1


def test_without_rounded_shapes_the_card_and_its_sky_are_square(ui):
    ui.g.UIStub.TextureMethods.SetTextureSliceMargins = None
    c = sky_card(ui)
    assert c.sky.picture.IsVisible(c.sky.picture) and not any(p.IsVisible(p) for p in c.sky.corners.values())


# The main button -----------------------------------------------------------------------------------------

@pytest.fixture
def main(ui):
    return run(ui, """
        Clicked = 0
        return W.MainButton(UIParent, "Craft 10", function() Clicked = Clicked + 1 end)""")


def test_the_main_button_is_violet_with_white_letters(ui, main):
    T = ui.ns.Theme
    assert main.GetHeight(main) == 38
    assert main.label.text == "Craft 10" and main.label.font[1] == T.font.calmStrong and main.label.font[2] == 17
    assert rgba(main.label.textColor) == [1, 1, 1, 1]
    assert rgba(main.shape.fill.color) == theme(ui, "mainBottom") and rgba(main.shape.line.color) == theme(ui, "mainEdge")
    assert main.shine.texture == T.texture.shine and rgba(main.shine.color) == theme(ui, "mainTop")
    assert main.shine.sublevel > 0 and main.shine.IsVisible(main.shine), "the upper colour fades out over the lower one"


def test_the_main_button_has_the_methods_of_the_red_one(ui, main):
    main.SetLabel(main, "Find Red Dye")
    assert main.label.text == "Find Red Dye"
    assert main.GetWidth(main) == 12 * 7 + 2 * ui.ns.Theme.space.l
    main.minWidth = 200
    main.SetLabel(main, "Craft 4")
    assert main.GetWidth(main) == 200
    main.Click(main)
    assert ui.g.Clicked == 1


def test_the_main_button_answers_to_the_mouse(ui, main):
    point_at(main)
    assert rgba(main.shape.fill.color) == theme(ui, "mainBottomHover") and rgba(main.shine.color) == theme(ui, "mainTopHover")
    assert shown(main.trim) and clock(ui).Count() == 1
    main.GetScript(main, "OnMouseDown")(main)
    assert not main.shine.IsVisible(main.shine) and rgba(main.shape.fill.color) == theme(ui, "mainDown"), "pushed in"
    main.GetScript(main, "OnMouseUp")(main)
    assert main.shine.IsVisible(main.shine)
    point_at(main, False)
    assert rgba(main.shine.color) == theme(ui, "mainTop") and not shown(main.trim) and clock(ui).Count() == 0


def test_a_main_button_that_is_switched_off_looks_it(ui, main):
    point_at(main)
    main.SetEnabled(main, False)
    assert not main.IsEnabled(main)
    assert not main.shine.IsVisible(main.shine) and not shown(main.trim), "flat, with no light on it"
    assert rgba(main.shape.fill.color) == theme(ui, "panel") and rgba(main.shape.line.color) == theme(ui, "border")
    assert rgba(main.label.textColor) == theme(ui, "textDim")
    point_at(main)
    assert rgba(main.shape.fill.color) == theme(ui, "panel") and not shown(main.trim)
    main.Click(main)
    assert ui.g.Clicked == 0
    main.Enable(main)
    assert main.IsEnabled(main) and main.shine.IsVisible(main.shine)
    main.Disable(main)
    assert not main.shine.IsVisible(main.shine)


@pytest.mark.parametrize("theme_id", IDS)
def test_switched_off_it_does_not_look_like_an_ordinary_button_that_works(ui, main, theme_id):
    ui.ns.Widgets.SetTheme(theme_id)
    main.SetEnabled(main, False)
    other = run(ui, 'return W.Button(UIParent, "View plan")')
    for a, b in ((main.shape.fill.color, other.shape.fill.color), (main.shape.line.color, other.shape.line.color),
                 (main.label.textColor, other.label.textColor)):
        assert rgba(a) != rgba(b)


@pytest.mark.parametrize("theme_id", IDS)
def test_a_pressed_main_button_is_never_lighter_than_at_rest(ui, theme_id):
    ui.ns.Widgets.SetTheme(theme_id)
    pressed, low, high = (luminance(theme(ui, n)) for n in ("mainDown", "mainBottom", "mainTop"))
    assert pressed <= low <= high and pressed < high


def test_the_white_letters_have_their_shadow_in_night_sky_alone(ui, main):
    assert list(main.label.shadowOffset.values()) == [0, -1]
    assert rgba(main.label.shadowColor) == theme(ui, "mainShade") == [.114, .039, .369, 1]
    for theme_id in OLDER:
        ui.ns.Widgets.SetTheme(theme_id)
        assert rgba(main.label.shadowColor)[3] == 0, theme_id
        assert rgba(main.label.textColor) == theme(ui, "mainText")
    ui.ns.Widgets.SetTheme("night")
    assert rgba(main.label.shadowColor)[3] == 1


def test_a_button_switched_on_out_of_sight_is_not_lit(ui):
    """Hidden, or under another window, it can be at the mouse's place without having the mouse."""
    pop = run(ui, """
        local pop = CreateFrame("Frame", nil, UIParent)
        pop:SetSize(400, 300)
        pop.button = W.MainButton(pop, "Craft 10")
        pop.button:SetEnabled(false)
        pop:Hide()
        return pop""")
    b = pop.button
    ui.g.UIStub.mouseOver = b
    b.SetEnabled(b, True)
    away(ui)
    pop.Show(pop)
    assert not b.over and not shown(b.trim) and clock(ui).Count() == 0
    b.SetEnabled(b, False)
    ui.g.UIStub.mouseOver = b
    ui.g.UIStub.mouseFocus = run(ui, 'return CreateFrame("Frame", nil, UIParent)')
    b.SetEnabled(b, True)
    assert not b.over and not shown(b.trim) and clock(ui).Count() == 0


def test_a_button_lit_without_being_told_of_the_mouse_looks_whether_it_is_still_there(ui, main):
    ui.g.GetMouseFoci = None                 # a game that only compares places
    main.SetEnabled(main, False)
    ui.g.UIStub.mouseOver = main
    main.SetEnabled(main, True)
    tick(ui, .05, 3)
    assert shown(main.trim)
    away(ui)
    tick(ui, .05, 2)
    assert not main.over and not shown(main.trim) and clock(ui).Count() == 0
    assert rgba(main.shine.color) == theme(ui, "mainTop")


def test_switching_on_a_button_that_is_on_changes_nothing(ui, main):
    """A pop-up says so again at every refresh, also while the button is held down."""
    point_at(main)
    main.GetScript(main, "OnMouseDown")(main)
    main.SetEnabled(main, True)
    assert main.over and main.down and shown(main.trim)


def test_a_button_pointed_at_has_its_edge_again_after_another_theme(ui, main):
    point_at(main)
    ui.ns.Widgets.SetTheme("glass")
    assert not shown(main.trim) and clock(ui).Count() == 0
    ui.ns.Widgets.SetTheme("night")
    assert main.over and shown(main.trim) and clock(ui).Count() == 1
    ui.ns.Widgets.SetTheme("glass")
    point_at(main, False)
    ui.ns.Widgets.SetTheme("night")
    assert not shown(main.trim) and clock(ui).Count() == 0


def test_a_button_the_mouse_left_while_it_was_off_does_not_come_back_lit(ui, main):
    point_at(main)
    main.SetEnabled(main, False)            # the game tells a switched-off button nothing about the mouse
    main.SetEnabled(main, True)
    assert not shown(main.trim) and rgba(main.shine.color) == theme(ui, "mainTop")
    main.SetEnabled(main, False)
    ui.g.UIStub.mouseOver = main
    main.SetEnabled(main, True)
    assert shown(main.trim) and rgba(main.shine.color) == theme(ui, "mainTopHover")


@pytest.mark.parametrize("theme_id", OLDER)
def test_the_main_button_takes_the_colours_of_every_theme(ui, main, theme_id):
    ui.ns.Widgets.SetTheme(theme_id)
    assert rgba(main.shape.fill.color) == theme(ui, "mainBottom") and rgba(main.label.textColor) == theme(ui, "mainText")
    point_at(main)
    assert not shown(main.trim) and clock(ui).Count() == 0


def test_the_main_button_without_its_pictures_is_flat_and_readable(ui):
    ui.g.UIStub.TextureMethods.SetTextureSliceMargins = None
    b = run(ui, """return W.MainButton(UIParent, "Craft 10")""")
    assert not b.shine.IsVisible(b.shine) and rgba(b.shape.fill.color) == theme(ui, "mainBottom")
    b.Click(b)


# Stars and the need tag -------------------------------------------------------------------------------------

def test_have_and_missing_are_two_shapes_and_two_colours(ui):
    s = run(ui, "return W.Star(UIParent, 18)")
    T = ui.ns.Theme.texture
    assert (s.GetWidth(s), s.GetHeight(s)) == (18, 18)
    s.Set(s, "have")
    assert s.texture == T.star and rgba(s.color) == theme(ui, "starHave")
    s.Set(s, "lack")
    assert s.texture == T.starHollow and rgba(s.color) == theme(ui, "starLack")
    s.Set(s, "orange")
    assert s.texture == T.star and rgba(s.color) == theme(ui, "orange")
    ui.ns.Widgets.SetTheme("glass")
    assert rgba(s.color) == theme(ui, "orange")


def test_a_star_without_its_picture_is_the_plain_one(ui):
    ui.g.UIStub.missingTextures[ui.ns.Theme.texture.star] = True
    s = run(ui, """local s = W.Star(UIParent); s:Set("have"); return s""")
    assert s.texture.endswith(r"Symbols\favourites.tga")


@pytest.mark.parametrize("missing,stars", [(1, 1), (2, 2), (3, 3), (40, 3)])
def test_the_need_tag_says_it_in_words_and_hollow_stars(ui, missing, stars):
    t = run(ui, f"local t = W.NeedTag(UIParent); t:Set({missing}); return t")
    assert t.IsShown(t) and t.label.text == f"Need {missing} more"
    up = [s for s in t.stars.values() if s.IsShown(s)]
    assert len(up) == stars and all(s.texture == ui.ns.Theme.texture.starHollow for s in up)
    assert rgba(t.label.textColor) == theme(ui, "missText")
    assert rgba(t.shape.fill.color) == theme(ui, "missFill") and rgba(t.shape.line.color) == theme(ui, "missLine")
    assert t.label.font[2] == 15 and t.GetHeight(t) == 25
    assert up[-1].GetRight(up[-1]) < t.label.GetLeft(t.label)
    assert t.GetLeft(t) < up[0].GetLeft(up[0]) and t.label.GetRight(t.label) < t.GetRight(t), "all of it inside"


@pytest.mark.parametrize("missing", (1, 2, 40))
def test_the_small_need_tag_has_one_hollow_star_and_the_same_words(ui, missing):
    """In the pop-ups three stars would leave no room for the name beside the tag."""
    t = run(ui, f"local t = W.NeedTag(UIParent, true); t:Set({missing}); return t")
    assert t.label.text == f"Need {missing} more"
    assert len(list(t.stars.values())) == 1 and t.stars[1].IsShown(t.stars[1])
    assert t.stars[1].texture == ui.ns.Theme.texture.starHollow
    assert t.label.font[2] == 14 and t.GetHeight(t) == 24
    slice_ = TOKENS["shape"]["card12"]["slice"]
    assert t.shape.fill.texture == ui.ns.Theme.texture.fill12 and t.GetHeight(t) == 2 * slice_, "half circles at its ends"
    assert t.stars[1].GetRight(t.stars[1]) < t.label.GetLeft(t.label)
    assert t.GetLeft(t) < t.stars[1].GetLeft(t.stars[1]) and t.label.GetRight(t.label) < t.GetRight(t)


def test_the_need_tag_goes_when_nothing_is_missing(ui):
    t = run(ui, "local t = W.NeedTag(UIParent); t:Set(2); t:Set(0); return t")
    assert not t.IsShown(t)
    t.Set(t, None)
    assert not t.IsShown(t)
    t.Set(t, 2)
    assert t.IsShown(t)


# The switch in Settings ----------------------------------------------------------------------------------------

def options(fc):
    fc.ns.UI.Open("settings")
    return fc.ns.UI.PageFrame("settings")


def test_moving_colours_can_be_switched_off_and_everything_stands_still(ui, icon):
    edge = card(ui)
    pointed = card(ui, always=False)
    point_at(pointed)
    icon.Hover(icon, True)
    tick(ui, .05, 10)
    assert clock(ui).Count() == 3
    page = options(ui)
    b = ui.g.UIStub.FindButton(page, "Moving colours: on")
    assert b.selected is True
    b.Click(b)
    assert ui.ns.DB().motion is False and clock(ui).Count() == 0
    assert clock(ui).frame.scripts.OnUpdate is None
    assert shown(edge.trim) and edge.trim.sides.top.texture == ui.ns.Theme.texture.rainbow, "a still rainbow"
    assert shown(pointed.trim) and rolling(icon), "still colours on what is pointed at"
    before = side_places(edge.trim)
    tick(ui, .05, 20)
    assert side_places(edge.trim) == before
    point_at(pointed, False)
    icon.Hover(icon, False)
    assert not shown(pointed.trim) and not rolling(icon)
    icon.Hover(icon, True)
    assert rolling(icon) and clock(ui).Count() == 0
    b = ui.g.UIStub.FindButton(page, "Moving colours: off")
    assert b.selected is False
    b.Click(b)
    # the two above and the two headings of the menu
    assert ui.ns.DB().motion is True and clock(ui).Count() == 4


def test_the_switch_is_kept(fc):
    ns = start(fc, {"motion": False, "nightSky": True, "theme": "night"})
    fc.g = fc.lua.globals()
    assert shown(card(fc).trim) and ns.Widgets.Clock.Count() == 0


def test_the_settings_page_still_fits_the_window(ui):
    page = options(ui)
    lowest = min(w.GetBottom(w) for w in page.stubChildren.values() if w.IsVisible(w))
    content = ui.ns.UI.content
    assert lowest >= content.GetBottom(content)
    last = page.themes[6]
    assert last.GetRight(last) <= content.GetRight(content), "six themes in one row"


# Rules of the house ----------------------------------------------------------------------------------------------

def test_nothing_but_the_painters_sets_a_gradient_and_nothing_leaks_into_the_game(ui):
    found = [p.name for p in (ROOT / "ForeverCompendium").rglob("*.lua")
             if re.search(r"[.:]SetGradient\b", p.read_text(encoding="utf-8"))]
    assert found == ["Widgets.lua"]
    shadows = [p.name for p in (ROOT / "ForeverCompendium").rglob("*.lua")
               if "SetShadowColor(" in p.read_text(encoding="utf-8")]
    assert shadows == ["Widgets.lua"]
    source = (ROOT / "ForeverCompendium" / "UI" / "Night.lua").read_text(encoding="utf-8")
    assert "C_Timer" not in source, "one clock, no timers"
    for name in ("Clock", "Trim", "GlowIcon", "Sky", "Star", "NeedTag", "MainButton"):
        assert ui.g[name] is None, name


def test_no_new_size_is_under_thirteen(ui):
    for name, size in TOKENS["size"].items():
        if name.startswith("pop"):
            assert size >= 13
