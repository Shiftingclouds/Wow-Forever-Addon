"""The experience bar in a rainbow (owner's wish, 2026-12-28): our pictures lie on the game's own bar."""
import pytest

from test_settings import printed

BARS = """
    local function make(home, name, rest)
        local bar = CreateFrame("Frame", nil, home)
        bar.StatusBar = CreateFrame("StatusBar", nil, bar)
        bar.StatusBar:SetSize(500, 12)
        bar.StatusBar:SetStatusBarTexture("theirs")
        if rest then bar.ExhaustionLevelFillBar = bar:CreateTexture() end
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
