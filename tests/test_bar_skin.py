"""The game's action buttons in our shapes (owner's request, 2026-12-28). How it looks is the owner's
to judge in the game; here: which pictures are used, that it comes back after the game's own changes,
and that a client with other buttons does no harm."""
import pytest

from test_art import read_tga
from test_settings import printed, tab
from fc_tools import bars

BUTTONS = """
    hooksecurefunc = function(t, name, fn)
        local was = t[name]
        t[name] = function(...) was(...); fn(...) end
    end
    local function own(b, name) local t = b:CreateTexture(); b["Get" .. name] = function() return t end; return t end
    function MakeButton(name)
        local b = CreateFrame("Button", name, UIParent)
        b:SetSize(36, 36)
        b.icon, b.Flash, b.Border, b.SlotArt, b.SlotBackground = b:CreateTexture(), b:CreateTexture(), b:CreateTexture(), b:CreateTexture(), b:CreateTexture()
        b.IconMask = b:CreateMaskTexture()
        b.icon:AddMaskTexture(b.IconMask)
        for _, n in ipairs({ "NormalTexture", "HighlightTexture", "PushedTexture", "CheckedTexture" }) do
            local t = own(b, n)
            t:SetAtlas("game-" .. n)
            t:SetSize(46, 45)
            t:SetPoint("TOPLEFT", b, "TOPLEFT", 0, 0)
        end
        b:GetCheckedTexture():SetBlendMode("ADD")
        b.Border:SetAtlas("game-Border")
        b.Border:SetPoint("TOPLEFT", b, "TOPLEFT", 0, 0)
        b.cooldown = CreateFrame("Frame", nil, b)
        b.cooldown:SetPoint("TOPLEFT", b.icon, "TOPLEFT", 3, -3)
        b.cooldown:SetPoint("BOTTOMRIGHT", b.icon, "BOTTOMRIGHT", -3, 3)
        b.cooldown.SetUseCircularEdge = function(self, on) self.circular = on end
        b.cooldown.SetSwipeTexture = function(self, t) self.swipe = t end
        b.cooldown.SetSwipeColor = function(self, r, g, b, a) self.shade = a end
        b.UpdateButtonArt = function(self) self:GetNormalTexture():SetAlpha(1) end
        _G[name] = b
        return b
    end
    for i = 1, 12 do MakeButton("ActionButton" .. i); MakeButton("MultiBarRightButton" .. i) end
    for i = 1, 10 do MakeButton("StanceButton" .. i) end
"""


@pytest.fixture
def bar(fc):
    fc.load_all()
    fc.lua.execute(BUTTONS)
    fc.lua.globals().WowStub.Fire("PLAYER_LOGIN")
    fc.lua.globals().WowStub.RunTimers()
    fc.button = fc.lua.globals().ActionButton1
    fc.set = lambda key, value: (fc.ns.Options.Set(key, value), fc.ns.UI.BarSkin.Refresh())
    fc.edge = lambda b=None: next(t for t in regions(fc, b or fc.button) if t.texture and ("-thin" in t.texture or "-bold" in t.texture) and t.sublevel == 1)
    return fc


def regions(fc, frame):
    return [t for t in frame.stubChildren.values() if t.kind == "Texture"]


def test_every_button_gets_the_diamond(bar):
    b = bar.button
    assert bar.ns.UI.BarSkin.Count() == 34
    masks = list(b.icon.masks.values())
    assert [m.texture.rsplit("\\", 1)[1] for m in masks] == ["diamond-fill.tga"], "and the game's own mask is off"
    assert list(masks[0].wrap.values()) == ["CLAMPTOBLACKADDITIVE"] * 2
    assert b.cooldown.swipe.endswith("diamond-fill.tga")
    assert [t.alpha for t in (b.GetNormalTexture(b), b.SlotArt, b.SlotBackground)] == [0, 0, 0]
    assert b.Border.texture.endswith("diamond-bold.tga")


def test_the_games_own_change_is_answered(bar):
    b = bar.button
    b.UpdateButtonArt(b)
    assert b.GetNormalTexture(b).alpha == 0
    assert len(list(b.icon.masks.values())) == 1, "dressed again, not twice"


def test_another_shape_and_edge(bar):
    bar.set("barShape", "round")
    bar.set("barEdge", "bold")
    assert bar.edge().texture.endswith("round-bold.tga")
    assert bar.button.cooldown.swipe.endswith("round-fill.tga")
    assert bar.ns.UI.BarSkin.Count() == 34


def test_the_rainbow_runs_and_stands(bar):
    look = lambda: [list(c.values()) for c in list(bar.edge().gradient.values())[1:]]
    was = look()
    bar.lua.globals().UIStub.Tick(.1, 5)
    assert look() != was
    bar.set("barColour", "silver")
    assert bar.edge().gradient is None
    now = list(bar.edge().color.values())
    bar.lua.globals().UIStub.Tick(.1, 5)
    assert list(bar.edge().color.values()) == now


def test_an_empty_place_is_faint(bar):
    bar.set("barColour", "silver")
    assert bar.edge().color[4] == 1
    bar.button.icon.Hide(bar.button.icon)
    bar.ns.UI.BarSkin.Refresh()
    assert bar.edge().color[4] < .5


def test_the_colour_of_the_class_stays_through_a_change_of_theme(bar):
    bar.lua.execute("RAID_CLASS_COLORS = {MAGE = {r=.25, g=.78, b=.92}}")
    bar.game(Class=lambda: "MAGE")
    bar.set("barColour", "class")
    assert list(bar.edge().color.values()) == [.25, .78, .92, 1]
    bar.ns.Widgets.SetTheme("slate")
    assert list(bar.edge().color.values()) == [.25, .78, .92, 1]


def test_off_leaves_the_buttons_alone(fc):
    fc.load_all()
    fc.lua.execute(BUTTONS)
    fc.ns.Options.Set("barLook", False)
    fc.lua.globals().WowStub.Fire("PLAYER_LOGIN")
    fc.lua.globals().WowStub.RunTimers()
    assert fc.ns.UI.BarSkin.Count() == 0


def as_the_game_made_it(bar, b):
    ours = [t for t in regions(bar, b) if t.texture and "Compendium" in t.texture and t.shown]
    assert not ours, "nothing of ours is seen"
    assert [m.kind for m in b.icon.masks.values()] == ["MaskTexture"] and bar.lua.globals().rawequal(b.icon.masks[1], b.IconMask)
    assert not (b.Flash.masks and list(b.Flash.masks.values()))
    assert [t.GetAlpha(t) for t in (b.GetNormalTexture(b), b.SlotArt, b.SlotBackground)] == [1, 1, 1]
    for name in ("HighlightTexture", "PushedTexture", "CheckedTexture"):
        t = b["Get" + name](b)
        assert t.atlas == "game-" + name and t.texture is None
        assert [p[1] for p in t.points.values()] == ["TOPLEFT"] and (t.width, t.height) == (46, 45)
        assert list(t.GetVertexColor(t)) == [1, 1, 1, 1]
        assert t.GetBlendMode(t) == ("ADD" if name == "CheckedTexture" else "BLEND")
    assert b.Border.atlas == "game-Border"
    c = b.cooldown
    assert [(p[1], p[4], p[5]) for p in c.points.values()] == [("TOPLEFT", 3, -3), ("BOTTOMRIGHT", -3, 3)]
    assert "Compendium" not in c.swipe and c.shade == .64 and not c.circular


def test_switched_off_the_games_own_buttons_are_back_at_once(bar):
    """'when you turn off shaped buttons it just locks whatever option you had into place, it doesnt bring
    back the base classic look of WoW' (owner, 2026-12-28)"""
    bar.set("barShape", "round")
    bar.set("barLook", False)
    for name in ("ActionButton1", "MultiBarRightButton12", "StanceButton3"):
        as_the_game_made_it(bar, bar.lua.globals()[name])
    assert not printed(bar), "nothing to type"
    bar.button.UpdateButtonArt(bar.button)
    bar.lua.globals().UIStub.Tick(.1, 5)
    bar.lua.globals().WowStub.Fire("ACTIONBAR_SLOT_CHANGED")
    as_the_game_made_it(bar, bar.button)


def test_on_again_and_off_again(bar):
    for _ in range(3):
        bar.set("barLook", False)
        as_the_game_made_it(bar, bar.button)
        bar.set("barLook", True)
        assert len(list(bar.button.icon.masks.values())) == 1 and bar.edge().shown
        assert bar.button.cooldown.swipe.endswith("diamond-fill.tga")
        assert bar.ns.UI.BarSkin.Count() == 34


def test_only_the_stance_buttons_go_back(bar):
    bar.set("barSmall", False)
    as_the_game_made_it(bar, bar.lua.globals().StanceButton1)
    assert bar.edge().shown and bar.ns.UI.BarSkin.Count() == 24


def test_what_the_game_changed_meanwhile_is_what_comes_back(bar):
    pushed = bar.button.GetPushedTexture(bar.button)
    pushed.SetAtlas(pushed, "game-full-bag")
    bar.button.UpdateButtonArt(bar.button)
    bar.set("barLook", False)
    assert pushed.atlas == "game-full-bag"


def test_in_a_fight_it_waits(bar):
    bar.game(InCombat=lambda: True)
    bar.set("barLook", False)
    assert bar.edge().shown and "fight" in printed(bar)[-1]
    bar.game(InCombat=lambda: False)
    bar.lua.globals().WowStub.Fire("PLAYER_REGEN_ENABLED")
    as_the_game_made_it(bar, bar.button)
    bar.lua.execute("WowStub.printed = {}")


def test_without_such_buttons_nothing_runs(fc):
    fc.load_all()
    fc.lua.globals().WowStub.Fire("PLAYER_LOGIN")
    fc.lua.globals().WowStub.RunTimers()
    assert fc.ns.UI.BarSkin.Count() == 0 and not printed(fc)


@pytest.mark.parametrize("shape", bars.SHAPES)
def test_the_pictures(shape):
    folder = bars.OUT
    alpha = {}
    for part in ("fill", "thin", "bold"):
        w, h, px = read_tga((folder / f"{shape}-{part}.tga").read_bytes())
        assert (w, h) == (bars.SIZE, bars.SIZE)
        alpha[part] = lambda x, y, px=px: px(x, y)[3]
    mid, last = bars.SIZE // 2, bars.SIZE - 1
    assert alpha["fill"](mid, mid) == 255 and alpha["thin"](mid, mid) == 0 == alpha["bold"](mid, mid)
    for i in range(bars.SIZE):          # nothing on the rim of the picture, or a mask would run on
        assert alpha["fill"](i, 0) == alpha["fill"](i, last) == alpha["fill"](0, i) == alpha["fill"](last, i) == 0


def test_the_files_are_the_ones_the_tool_draws():
    drawn = bars.images()
    assert {p.stem for p in bars.OUT.glob("*.tga")} == set(drawn)
    assert all((bars.OUT / f"{n}.tga").read_bytes() == data for n, data in drawn.items())
