"""The game's red and gold buttons in our look (owner's wish, 2026-12-28). The stand-ins have the parts of
Blizzard's own templates for this game (build 1.60.1.71619)."""
import pytest

import test_hud
from test_frame_look import GAME as FRAMES, dressed, lines
from test_settings import printed

GAME = """
    All, Clicked = {}, 0
    local function tex(b, atlas, file)
        local t = b:CreateTexture(nil, "BACKGROUND")
        if atlas then t:SetAtlas(atlas) elseif file then t:SetTexture(file) end
        return t
    end
    local function common(b, normal)
        b:SetSize(100, 22)
        b.enabled = true
        b.font = normal
        b.GetNormalFontObject = function(self) return self.font end
        b.SetNormalFontObject = function(self, f) self.font = f end
        b.GetNormalTexture = function(self) return self.stateTexture end
        b.GetPushedTexture, b.GetDisabledTexture = function() end, function() end
        b.light = b:CreateTexture(nil, "HIGHLIGHT")
        b.GetHighlightTexture = function(self) return self.light end
        b.GetChildren = function() end
        b:SetScript("OnClick", function() Clicked = Clicked + 1 end)
        All[#All + 1] = b
        return b
    end
    GoldFont = CreateFont("GoldFont")
    GoldFont:SetTextColor(1, .82, 0)
    function OldButton(parent, name)
        local b = common(CreateFrame("Button", name, parent or UIParent), GoldFont)
        for _, key in ipairs({ "Left", "Right", "Middle" }) do b[key] = tex(b, nil, "Interface\\\\Buttons\\\\UI-Panel-Button-Up") end
        return b
    end
    ThreeSliceButtonMixin = { UpdateButton = function(self) self.Left:SetAtlas("128-RedButton-Left") end }
    function NewButton(parent)
        local b = common(CreateFrame("Button", nil, parent or UIParent), GoldFont)
        b.atlasName, b.Left, b.Right, b.Center = "128-RedButton", tex(b), tex(b), tex(b)
        b.UpdateButton = ThreeSliceButtonMixin.UpdateButton
        return b
    end
    function Cross(parent)
        local b = common(CreateFrame("Button", nil, parent or UIParent))
        b:SetSize(24, 24)
        b.stateTexture = tex(b, "RedButton-Exit")
        return b
    end
    function Other()                                    -- a tab: three pieces, but not red
        local b = common(CreateFrame("Button", nil, UIParent), GoldFont)
        b.Left, b.Right, b.Middle = tex(b, nil, "Tab"), tex(b, nil, "Tab"), tex(b, nil, "Tab")
        return b
    end
    function EnumerateFrames(f)
        if not f then return All[1] end
        for i, b in ipairs(All) do if b == f then return All[i + 1] end end
    end
    function ShowUIPanel(f) f:Show() end
    function StaticPopup_Show() StaticPopup1:Show() end
    StaticPopup1 = CreateFrame("Frame", "StaticPopup1", UIParent)
    StaticPopup1:Hide()
    Accept = OldButton()
    Gold, Close, Tab = NewButton(), Cross(), Other()
"""


@pytest.fixture
def g(fc):
    fc.load_all()
    fc.lua.execute(test_hud.GAME)
    fc.lua.execute(FRAMES)
    fc.lua.execute(GAME)
    G = fc.G = fc.lua.globals()
    G.WowStub.HoldTimers()                              # the search for new buttons never ends
    fc.start = lambda: (G.WowStub.Fire("PLAYER_LOGIN"), fc.run())
    fc.run = lambda n=4: [G.WowStub.StepTimers() for _ in range(n)]
    fc.set = lambda key, value: (fc.ns.Options.Set(key, value), fc.ns.UI.Hud.Refresh(), fc.run())
    yield fc
    assert not [x for x in printed(fc) if "error" in x]


def alpha(t):
    return t.GetAlpha(t)


def same(g, a, b):
    return g.G.rawequal(a, b)


def fire(b, script):
    b.GetScript(b, script)(b)


def signs(b):
    return [c for c in b.stubChildren.values() if c.kind == "Line"]


def test_red_buttons_are_dressed_and_a_tab_is_not(g):
    g.start()
    G = g.G
    for b in (G.Accept, G.Gold):
        assert dressed(b) and alpha(b.Left) == alpha(b.Right) == alpha(b.light) == 0
        assert not same(g, b.font, G.GoldFont) and tuple(b.font.textColor.values())[:3] != (1, .82, 0)
    assert dressed(G.Close) and len(signs(G.Close)) == 2 and alpha(G.Close.stateTexture) == 0
    assert not lines(G.Tab) and alpha(G.Tab.Left) == 1
    G.Accept.Click(G.Accept)
    assert G.Clicked == 1, "it does what it did"


def test_switched_off_the_games_own_is_back_at_once(g):
    g.start()
    G = g.G
    g.set("btnColour", "game")
    for b in (G.Accept, G.Gold, G.Close):
        assert not dressed(b) and alpha(b.light) == 1
    assert alpha(G.Accept.Left) == 1 and alpha(G.Close.stateTexture) == 1 and same(g, G.Accept.font, G.GoldFont)
    assert not any(l.shown for l in signs(G.Close))
    g.set("btnColour", "pink")
    assert dressed(G.Accept) and dressed(G.Close)


def test_the_parts_have_switches_of_their_own(g):
    g.start()
    G = g.G
    g.set("btnWords", False)
    assert same(g, G.Accept.font, G.GoldFont) and dressed(G.Accept)
    g.set("btnCross", False)
    assert not dressed(G.Close) and alpha(G.Close.stateTexture) == 1 and dressed(G.Accept)


def test_pointed_at_it_is_brighter_and_one_that_cannot_be_pressed_is_dim(g):
    g.start()
    b = g.G.Accept
    edge = lambda: alpha(lines(b)[0])
    rest = edge()
    fire(b, "OnEnter")
    assert edge() == 1 > rest
    fire(b, "OnLeave")
    assert edge() == rest
    b.enabled = False
    fire(b, "OnDisable")
    assert edge() < rest / 2


def test_buttons_made_later_are_found(g):
    g.start()
    G = g.G
    late = G.OldButton()
    g.run()
    assert dressed(late), "by looking again"
    window = G.CreateFrame("Frame", None, G.UIParent)
    inside = G.OldButton(window)
    g.lua.execute("local w, b = ...; w.GetChildren = function() return b end; w:Hide()", window, inside)
    G.ShowUIPanel(window)
    assert dressed(inside), "at once, before it is seen red"
    new = G.NewButton()
    new.UpdateButton(new)
    assert dressed(new)


def test_a_protected_button_waits_until_the_fight_is_over(g):
    G = g.G
    G.Accept.protected = True
    G.InCombatLockdown = lambda: True
    g.start()
    assert not lines(G.Accept) and dressed(G.Gold)
    G.InCombatLockdown = lambda: False
    G.WowStub.Fire("PLAYER_REGEN_ENABLED")
    g.run()
    assert dressed(G.Accept)


def test_only_what_is_seen_moves(g):
    g.start()
    Look = g.ns.UI.ButtonLook
    assert Look.Moves()
    for b in (g.G.Accept, g.G.Gold, g.G.Close):
        b.Hide(b)
    assert not Look.Moves()


def test_off_from_the_start_touches_nothing(g):
    g.ns.Options.Set("btnColour", "game")
    g.start()
    assert not lines(g.G.Accept) and same(g, g.G.Accept.font, g.G.GoldFont) and g.ns.UI.ButtonLook.Count() == 0
