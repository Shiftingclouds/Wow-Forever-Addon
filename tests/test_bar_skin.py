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
        for _, n in ipairs({ "NormalTexture", "HighlightTexture", "PushedTexture", "CheckedTexture" }) do own(b, n) end
        b.cooldown = CreateFrame("Frame", nil, b)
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


def test_switched_off_later_it_says_what_to_do(bar):
    bar.set("barLook", False)
    assert "/reload" in printed(bar)[-1]
    n = len(printed(bar))
    bar.ns.UI.BarSkin.Refresh()
    assert len(printed(bar)) == n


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
