"""Buff icons, tooltips, the quest list and the bag windows in our look (owner's wish, 2026-12-28). The
stand-ins have the names and parts of the game's own code (build 1.60.1.71619), of Questie's tracker frame
and of what Baganator offers for looks."""
import pytest

import test_hud
from test_settings import printed

GAME = """
    local function art(f, layer) local t = f:CreateTexture(nil, layer or "BACKGROUND"); t:SetAllPoints(f); return t end
    function MakeTip(name)
        local t = CreateFrame("Frame", nil, UIParent)
        t:SetSize(200, 90) t:SetPoint("CENTER", UIParent, "CENTER", 0, 0) t:Hide()
        t.NineSlice = CreateFrame("Frame", nil, t) t.NineSlice:SetAllPoints(t)
        t.NineSlice.SetBorderColor = function(self, r, g, b) self.border = { r, g, b } end
        if name then _G[name] = t end
        return t
    end
    function SharedTooltip_SetBackdropStyle(tip) end
    MakeTip("ShoppingTooltip1")
    local old = GameTooltip
    MakeTip("ItemRefTooltip")

    local function aura(kind)
        local b = CreateFrame("Button", nil, UIParent)
        b:SetSize(30, 40) b.auraType = kind
        b.Icon = b:CreateTexture() b.Icon:SetSize(30, 30) b.Icon:SetPoint("TOP", b, "TOP", 0, 0)
        b.DebuffBorder, b.TempEnchantBorder = b:CreateTexture(), b:CreateTexture()
        return b
    end
    BuffFrame = { auraFrames = { aura("Buff"), aura("Buff"), aura("TempEnchant"), { isAuraAnchor = true, Icon = CreateFrame("Frame") } } }
    DebuffFrame = { auraFrames = { aura("Debuff") } }

    Ready = {}
    Questie = { API = { RegisterOnReady = function(fn) Ready[#Ready + 1] = fn end } }
    function StartQuestie()
        local f = CreateFrame("Frame", "Questie_BaseFrame", UIParent)
        f:SetSize(240, 300) f:SetPoint("RIGHT", UIParent, "RIGHT", 0, 0)
        f.Center, f.TopEdge = art(f), art(f, "BORDER")
        _G.Questie_BaseFrame = f
        for _, fn in ipairs(Ready) do fn() end
    end
    ObjectiveTrackerFrame = CreateFrame("Frame", nil, UIParent)
    ObjectiveTrackerFrame.Header = CreateFrame("Frame", nil, ObjectiveTrackerFrame)
    ObjectiveTrackerFrame.Header.Background = art(ObjectiveTrackerFrame.Header)

    Listeners, Frames = {}, {}
    Baganator = { API = { Skins = { RegisterListener = function(fn) Listeners[#Listeners + 1] = fn end, GetAllFrames = function() return Frames end } } }
    function MakeWindow(kind)
        local f = CreateFrame("Frame", nil, UIParent)
        f:SetSize(500, 400) f:SetPoint("CENTER", UIParent, "CENTER", 0, 0)
        f.NineSlice, f.Bg = CreateFrame("Frame", nil, f), CreateFrame("Frame", nil, f)
        f.TopTileStreaks = art(f)
        local details = { regionType = kind or "ButtonFrame", region = f }
        Frames[#Frames + 1] = details
        for _, fn in ipairs(Listeners) do fn(details) end
        return f
    end
    First = MakeWindow()
"""


@pytest.fixture
def h(fc, monkeypatch):
    fc.load_all()
    fc.lua.execute(test_hud.GAME)
    fc.lua.execute(GAME)
    fc.G = fc.lua.globals()
    fc.G.WowStub.Fire("PLAYER_LOGIN")
    fc.G.WowStub.RunTimers()
    fc.set = lambda key, value: (fc.ns.Options.Set(key, value), fc.ns.UI.Hud.Refresh())
    fc.rgb = lambda t: tuple(list(t.color.values())[:3])
    return fc


def lines(f):
    """The four lines of ours on a frame."""
    return [t for t in f.stubChildren.values() if t.kind == "Texture" and t.layer == "BORDER" and t.sublevel == 7]


def ground(f):
    return next((t for t in f.stubChildren.values() if t.kind == "Texture" and t.layer == "BACKGROUND" and t.sublevel == -8), None)


def dressed(f):
    return len(lines(f)) == 4 and all(t.shown for t in lines(f)) and ground(f).shown


def test_a_tooltip_is_dressed_when_it_comes(h):
    tip = h.G.ItemRefTooltip
    assert not lines(tip), "costs nothing before"
    tip.Show(tip)
    assert dressed(tip) and tip.NineSlice.GetAlpha(tip.NineSlice) == 0
    tip.Hide(tip), tip.Show(tip)
    assert len(lines(tip)) == 4, "only once"
    h.set("tipColour", "game")
    assert not dressed(tip) and tip.NineSlice.GetAlpha(tip.NineSlice) == 1
    h.set("tipColour", "gold")
    assert dressed(tip) and len({h.rgb(t) for t in lines(tip)}) == 1


def test_a_tooltip_of_another_addon_made_later(h):
    tip = h.G.MakeTip()
    h.G.SharedTooltip_SetBackdropStyle(tip)
    tip.Show(tip)
    assert dressed(tip)
    inside = h.G.MakeTip()
    inside.IsEmbedded = True
    h.G.SharedTooltip_SetBackdropStyle(inside)
    inside.Show(inside)
    assert not lines(inside), "one that lies in another has no edge in the game either"


def test_the_colour_pawn_gives_a_tooltip_still_shows(h):
    tip = h.G.ItemRefTooltip
    tip.Show(tip)
    tip.NineSlice.SetBorderColor(tip.NineSlice, 0, 1, 0)
    assert {h.rgb(t) for t in lines(tip)} == {(0, 1, 0)}
    h.G.UIStub.Tick(.1, 20)
    assert {h.rgb(t) for t in lines(tip)} == {(0, 1, 0)}
    tip.NineSlice.SetBorderColor(tip.NineSlice, 1, 1, 1)
    h.G.UIStub.Tick(.1, 20)
    assert {h.rgb(t) for t in lines(tip)} != {(0, 1, 0)}


def test_questies_list_is_dressed_when_questie_is_ready(h):
    h.G.StartQuestie()
    f = h.G.Questie_BaseFrame
    assert dressed(f)
    assert f.Center.GetAlpha(f.Center) == 0 and f.TopEdge.GetAlpha(f.TopEdge) == 0, "not two grounds"
    f.Center.SetAlpha(f.Center, .5)                    # Questie sets its own again
    assert f.Center.GetAlpha(f.Center) == 0
    h.set("trackGround", .75)
    assert ground(f).GetAlpha(ground(f)) == .75
    h.set("trackColour", "game")
    assert not dressed(f) and f.Center.GetAlpha(f.Center) == .5, "as Questie had it"


def test_the_headings_of_the_games_own_list(h):
    t = h.G.ObjectiveTrackerFrame.Header.Background
    assert t.desaturated
    h.set("trackColour", "game")
    assert not t.desaturated


def test_the_bag_windows(h):
    first, later = h.G.First, h.G.MakeWindow()
    other = h.G.MakeWindow("Dialog")
    for f in (first, later):
        assert dressed(f)
        assert all(f[k].GetAlpha(f[k]) == 0 for k in ("NineSlice", "Bg", "TopTileStreaks"))
    assert not lines(other)
    first.Bg.SetAlpha(first.Bg, .7)                     # Baganator's own slider
    assert first.Bg.GetAlpha(first.Bg) == 0
    stars = next(t for t in first.stubChildren.values() if t.kind == "Texture" and t.sublevel == -7)
    assert stars.shown and "sky-dim" in stars.texture
    h.set("bagSky", 0)
    assert not stars.shown
    h.set("bagSky", .8)
    h.set("bagColour", "game")
    assert not dressed(first) and not stars.shown and first.Bg.GetAlpha(first.Bg) == .7


def test_buffs_take_the_shape_and_debuffs_do_not(h):
    a, b, enchant, _ = h.G.BuffFrame.auraFrames.values()
    edge = lambda x: next((t for t in x.stubChildren.values() if t.kind == "Texture" and t.layer == "OVERLAY" and t.sublevel == 1), None)
    assert "diamond-thin" in edge(a).texture and len(list(a.Icon.masks.values())) == 1
    assert enchant.TempEnchantBorder.GetAlpha(enchant.TempEnchantBorder) == 0
    debuff = h.G.DebuffFrame.auraFrames[1]
    assert edge(debuff) is None
    h.set("buffShape", "round")
    assert "round-thin" in edge(a).texture
    h.set("buffColour", "game")
    assert not edge(a).shown and not list(a.Icon.masks.values())
    assert enchant.TempEnchantBorder.GetAlpha(enchant.TempEnchantBorder) == 1


def test_all_of_it_off_touches_nothing(fc):
    fc.load_all()
    fc.lua.execute(test_hud.GAME)
    fc.lua.execute(GAME)
    G = fc.lua.globals()
    for key in ("tipColour", "trackColour", "bagColour", "buffColour"):
        fc.ns.Options.Set(key, "game")
    G.WowStub.Fire("PLAYER_LOGIN")
    G.WowStub.RunTimers()
    G.StartQuestie()
    tip = G.ItemRefTooltip
    tip.Show(tip)
    later = G.MakeWindow()
    assert not lines(tip) and not lines(G.Questie_BaseFrame) and not lines(later) and not lines(G.First)
    assert later.Bg.GetAlpha(later.Bg) == 1


def test_without_questie_and_baganator(fc):
    fc.load_all()
    fc.lua.globals().WowStub.Fire("PLAYER_LOGIN")
    fc.lua.globals().WowStub.RunTimers()
    fc.ns.UI.Hud.Refresh()
    assert not printed(fc)


TABS = """
    function MakeTab(kind, open)
        local b = CreateFrame("Button", nil, First) b:SetSize(90, 32) b:SetPoint("TOP", First, "BOTTOM", 0, 0)
        for _, k in ipairs({ "Left", "Middle", "Right", "LeftActive", "MiddleActive", "RightActive", "LeftHighlight", "Background", "SelectedTexture" }) do
            b[k] = b:CreateTexture() b[k]:SetTexture("theirs")
        end
        b.SelectedTexture:SetShown(open)
        b.IsEnabled = function(self) return not self.off end b.off = open
        b.normal = TabFont b.GetNormalFontObject = function(self) return self.normal end b.SetNormalFontObject = function(self, o) self.normal = o end
        local details = { regionType = kind, region = b }
        Frames[#Frames + 1] = details
        for _, fn in ipairs(Listeners) do fn(details) end
        return b
    end
"""


@pytest.mark.parametrize("kind", ["TabButton", "TopTabButton", "SideTabButton"])
def test_the_tabs_of_the_bank_go_with_the_window(h, kind):
    h.lua.execute(TABS)
    one, two = h.G.MakeTab(kind, True), h.G.MakeTab(kind, False)
    side = kind == "SideTabButton"
    theirs = lambda b: b.Background.alpha if side else b.LeftActive.alpha  # noqa: E731
    assert [t.shown for t in lines(one)] == [True] * 4 and theirs(one) == theirs(two) == 0
    assert lines(one)[0].alpha > 2 * lines(two)[0].alpha and lines(one)[1].height == 3
    h.set("bagColour", "ice")
    assert h.rgb(lines(one)[0]) == h.rgb(lines(h.G.First)[0]), "the colour of the window"
    if side:
        two.SelectedTexture.Show(two.SelectedTexture)
    else:
        two.off = True
        two.scripts.OnDisable(two)
    assert lines(two)[1].height == 3, "the one you press is marked at once"
    assert side or two.normal.name != "TheirTabFont"
    h.set("bagTabs", False)
    assert not any(t.shown for t in lines(one)) and theirs(one) == 1 and two.normal.name == "TheirTabFont"
    assert all(t.shown for t in lines(h.G.First))
    h.set("bagTabs", True)
    h.set("bagColour", "game")
    assert not any(t.shown for t in lines(one)) and theirs(one) == 1 and not printed(h)
