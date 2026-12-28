"""The experience bar in a rainbow (owner's wish, 2026-12-28): our pictures lie on the game's own bar."""
import pytest

from letters import use_real_widths
from test_settings import printed
from fc_tools import xpbar

BARS = """
    hooksecurefunc = function(t, name, fn)
        local was = t[name]
        t[name] = function(...) was(...); fn(...) end
    end
    local function make(home, name, rest)
        local bar = CreateFrame("Frame", nil, home)
        bar.StatusBar = CreateFrame("StatusBar", nil, bar)
        bar.StatusBar:SetSize(500, 12)
        bar.StatusBar:SetStatusBarTexture("theirs")
        if rest then
            bar.ExhaustionLevelFillBar = bar:CreateTexture()
            bar.OverlayFrame = CreateFrame("Frame", nil, bar)
            bar.OverlayFrame:SetSize(500, 12)
            bar.OverlayFrame.Text = bar.OverlayFrame:CreateFontString()
            bar.OverlayFrame.Text:Hide()
            bar.UpdateTextVisibility = function() end
        end
        home.bars[name] = bar
        return bar.StatusBar
    end
    MainStatusTrackingBarContainer = CreateFrame("Frame", nil, UIParent)
    MainStatusTrackingBarContainer.bars = {}
    rep, xp = make(MainStatusTrackingBarContainer, 1), make(MainStatusTrackingBarContainer, 4, true)
"""


@pytest.fixture
def bar(fc):
    fc.load_all()
    fc.lua.execute(BARS)
    fc.G = fc.lua.globals()
    fc.G.WowStub.Fire("PLAYER_LOGIN")
    fc.ours = lambda b: [t for t in b.stubChildren.values() if t.kind == "Texture" and "Compendium" in str(t.texture)]
    fc.set = lambda v: (fc.ns.Options.Set("xpLook", v), fc.ns.UI.XpBar.Refresh())
    return fc


def test_only_the_experience_bar(bar):
    assert bar.ns.UI.XpBar.Count() == 1 and not bar.ours(bar.G.rep)
    assert len(bar.ours(bar.G.xp)) == 3 and bar.G.xp.fill.texture == "theirs"


def test_the_colours_run(bar):
    colours = bar.ours(bar.G.xp)[0]
    was = list(colours.texCoord.values())
    bar.G.UIStub.Tick(.1, 5)
    now = list(colours.texCoord.values())
    assert now != was and 0 <= now[0] < now[1] <= 1


def test_nebula_and_off(bar):
    bar.set("nebula")
    assert bar.ours(bar.G.xp)[0].texture.endswith("nebula.tga")
    bar.set("game")
    assert not any(t.shown for t in bar.ours(bar.G.xp))
    bar.set("rainbow")
    assert all(t.shown for t in bar.ours(bar.G.xp)) and not printed(bar)


def pick(bar, key, value):
    bar.ns.Options.Set(key, value)
    bar.ns.UI.XpBar.Refresh()


def shown(bar, name):
    return [t for t in bar.ours(bar.G.xp) if t.texture.endswith(name) and t.shown]


def test_more_colours(bar):
    """'would like more options for the XP bar' (owner, 2026-12-28)"""
    offered = {v[1] for v in bar.ns.Options.Choices("xpLook").values()}
    assert offered == set(bar.ns.UI.XpBar.LOOKS) | {"game"} and len(offered) == 11
    colours, seen = bar.ours(bar.G.xp)[0], set()
    for name in sorted(offered - {"game"}):
        bar.set(name)
        assert colours.shown
        file = colours.texture.split("Art\\")[1].replace("\\", "/")
        assert (xpbar.OUT.parent / file).is_file()
        seen.add(file)
        was = list(colours.texCoord.values())
        bar.G.UIStub.Tick(.1, 5)
        assert list(colours.texCoord.values()) != was, name
    assert len(seen) == 10


def test_the_colour_of_the_class_and_white_after_it(bar):
    bar.lua.execute("RAID_CLASS_COLORS = {MAGE = {r=.25, g=.78, b=.92}}")
    bar.game(Class=lambda: "MAGE")
    colours = bar.ours(bar.G.xp)[0]
    bar.set("class")
    assert list(colours.color.values())[:3] == [.25, .78, .92]
    bar.set("fire")
    assert list(colours.color.values())[:3] == [1, 1, 1], "its own colours"


def test_star_and_dust_have_switches(bar):
    assert shown(bar, "head.tga") and shown(bar, "dust.tga")
    size = shown(bar, "head.tga")[0].width
    pick(bar, "xpStarSize", 1.6)
    assert shown(bar, "head.tga")[0].width == pytest.approx(size * 1.6)
    pick(bar, "xpStar", False)
    pick(bar, "xpDust", False)
    assert not shown(bar, "head.tga") and not shown(bar, "dust.tga") and shown(bar, "rainbow.tga")


def test_it_can_stand_still(bar):
    pick(bar, "xpSpeed", 0)
    was = list(bar.ours(bar.G.xp)[0].texCoord.values())
    bar.G.UIStub.Tick(.1, 5)
    assert list(bar.ours(bar.G.xp)[0].texCoord.values()) == was
    pick(bar, "xpSpeed", 1)
    bar.G.UIStub.Tick(.1, 5)
    assert list(bar.ours(bar.G.xp)[0].texCoord.values()) != was


def test_the_rested_part(bar):
    home = bar.G.MainStatusTrackingBarContainer.bars[4]
    ours = lambda: [t for t in home.stubChildren.values() if t.kind == "Texture" and "Compendium" in str(t.texture) and t.shown]
    assert not ours()
    pick(bar, "xpRest", True)
    assert len(ours()) == 1 and ours()[0].alpha < .5
    home.ExhaustionLevelFillBar.Hide(home.ExhaustionLevelFillBar)
    bar.G.UIStub.Tick(.1, 2)
    assert not ours(), "no rested experience"
    home.ExhaustionLevelFillBar.Show(home.ExhaustionLevelFillBar)
    bar.set("game")
    assert not ours()


def test_the_words(bar):
    home = bar.G.MainStatusTrackingBarContainer.bars[4]
    over = home.OverlayFrame
    said = lambda: [t.text for t in over.stubChildren.values() if t.kind == "FontString" and t.shown and t.text]
    bar.game(Experience=lambda: (4200, 10000, 1500))
    assert not said()
    pick(bar, "xpText", "percent")
    assert said() == ["42%"]
    pick(bar, "xpText", "left")
    assert said() == ["5,800 XP to go"]
    pick(bar, "xpText", "all")
    assert said() == ["42%  ·  5,800 to go  ·  rested 1,500"]
    bar.game(Experience=lambda: (5000, 10000, 0))
    bar.G.WowStub.Fire("PLAYER_XP_UPDATE")
    assert said() == ["50%  ·  5,000 to go"]
    over.Text.Show(over.Text)
    home.UpdateTextVisibility(home)
    assert not said(), "the game shows its own under the mouse"
    over.Text.Hide(over.Text)
    home.UpdateTextVisibility(home)
    assert said()
    bar.game(Experience=lambda: (0, 0, 0))
    bar.G.WowStub.Fire("PLAYER_XP_UPDATE")
    assert not said(), "at the top level"


def test_the_words_fit_the_bar_and_stand_out(bar):
    over = bar.G.MainStatusTrackingBarContainer.bars[4].OverlayFrame
    bar.game(Experience=lambda: (4200, 10000, 1500))
    pick(bar, "xpText", "all")
    text = next(t for t in over.stubChildren.values() if t.kind == "FontString" and t.text)
    shade = next(t for t in over.stubChildren.values() if t.kind == "Texture" and "shade" in str(t.texture))
    assert text.font[2] <= 12 * .9 and text.font[3] == "OUTLINE", "the bar is 12 high"
    assert shade.IsVisible(shade) and shade.GetHeight(shade) == 12 and shade.alpha == .6
    small = text.font[2]
    bar.ns.Options.Set("textSize", 1.25)
    bar.ns.Widgets.Restyle()
    assert text.font[2] == small and text.font[3] == "OUTLINE", "larger letters elsewhere leave them inside the bar"
    pick(bar, "xpTextSize", 1.3)
    assert text.font[2] > small
    pick(bar, "xpShade", 0)
    assert not shade.IsShown(shade)
    pick(bar, "xpShade", .85)
    assert shade.IsShown(shade) and shade.alpha == .85
    pick(bar, "xpText", "off")
    assert not shade.IsShown(shade) and not text.IsShown(text)


def test_the_files_are_the_ones_the_tool_draws():
    drawn = xpbar.images()
    assert {p.stem for p in xpbar.OUT.glob("*.tga")} == set(drawn)
    assert all((xpbar.OUT / f"{n}.tga").read_bytes() == data for n, data in drawn.items())


def test_a_client_without_it(fc):
    fc.load_all()
    fc.lua.globals().WowStub.Fire("PLAYER_LOGIN")
    assert fc.ns.UI.XpBar.Count() == 0 and not printed(fc)


def test_the_town_checklist_from_the_main_page(fc):
    fc.load_all()
    fc.lua.globals().WowStub.Fire("PLAYER_LOGIN")
    UI = fc.ns.UI
    UI.Open("home")
    b = UI.townButton
    assert b.IsVisible(b) and b.label.text == "Before you leave: on" and b.selected
    b.Click(b)
    assert b.label.text == "Before you leave: off" and not b.selected and fc.ns.DB().townOff
    b.Click(b)
    assert not fc.ns.DB().townOff
    UI.Open("farms")
    assert not b.IsVisible(b)


def test_the_painting_does_not_cover_that_button(fc):
    """The owner could not click it (2026-12-28): it stood behind the mountains."""
    fc.load_all()
    use_real_widths(fc.lua)
    fc.lua.globals().WowStub.Fire("PLAYER_LOGIN")
    UI = fc.ns.UI
    UI.Open("home")
    b, title = UI.townButton, UI.title
    scenes = [f for f in fc.lua.globals().WowStub.frames.values() if f.SetScene]
    assert scenes, "the page has its painting"
    for scene in scenes:
        assert b.GetRight(b) < scene.GetLeft(scene), "beside it"
        assert b.GetFrameLevel(b) > scene.GetFrameLevel(scene), "and in front, whatever the size"
    assert b.GetLeft(b) > title.GetLeft(title) + fc.ns.Widgets.TextWidth(title)
