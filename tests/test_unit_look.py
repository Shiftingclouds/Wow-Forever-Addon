"""Player and target frames in the rainbow, their bars in our colours (owner's wish, 2026-12-28)."""
import pytest

from test_settings import printed

GAME = """
    local function art(f, name) local t = f:CreateTexture(nil, "BACKGROUND", nil, 2) t:SetTexture(name) t:SetAllPoints(f) return t end
    local function frame(parent) local f = CreateFrame("Frame", nil, parent) f:SetSize(124, 16) f:SetPoint("CENTER", UIParent, "CENTER", 0, 0) return f end
    local function bar(parent, maskName)
        local b = CreateFrame("StatusBar", nil, parent) b:SetSize(124, 16) b:SetPoint("CENTER", UIParent, "CENTER", 0, 0) b:SetStatusBarTexture("theirs")
        if maskName then b[maskName] = b:CreateMaskTexture() end
        return b
    end
    local function container(parent)
        local c = frame(parent) c.HealthBar = bar(c) c.HealthBarMask = c:CreateMaskTexture() return c
    end
    PlayerFrame = frame(UIParent)
    PlayerFrame.PlayerFrameContainer = frame(PlayerFrame)
    PlayerFrame.PlayerFrameContainer.FrameTexture = art(PlayerFrame.PlayerFrameContainer, "metal")
    local content = frame(PlayerFrame) local main = frame(content)
    PlayerFrame.PlayerFrameContent, content.PlayerFrameContentMain = content, main
    main.HealthBarsContainer = container(main)
    main.ManaBarArea = frame(main) main.ManaBarArea.ManaBar = bar(main.ManaBarArea, "ManaBarMask")
    main.LevelBackgroundCircle = art(main, "circle")
    TargetFrame = frame(UIParent)
    TargetFrame.TargetFrameContainer = frame(TargetFrame)
    TargetFrame.TargetFrameContainer.FrameTexture = art(TargetFrame.TargetFrameContainer, "metal")
    TargetFrame.TargetFrameContainer.BossPortraitFrameTexture = art(TargetFrame.TargetFrameContainer, "dragon")
    TargetFrame.TargetFrameContent = frame(TargetFrame)
    main = frame(TargetFrame.TargetFrameContent) TargetFrame.TargetFrameContent.TargetFrameContentMain = main
    main.HealthBarsContainer, main.ManaBar = container(main), bar(main, "ManaBarMask")
    TargetFrame.totFrame = frame(TargetFrame)
    TargetFrame.totFrame.FrameTexture = art(TargetFrame.totFrame, "metal")
    TargetFrame.totFrame.HealthBar, TargetFrame.totFrame.ManaBar = bar(TargetFrame.totFrame, "HealthBarMask"), bar(TargetFrame.totFrame, "ManaBarMask")
    Mine, Theirs = PlayerFrame.PlayerFrameContent.PlayerFrameContentMain, main
    Who = { target = { reaction = 2, max = 100, token = "RAGE" }, player = { class = "MAGE", max = 100, token = "MANA" }, targettarget = { max = 0 } }
    UnitIsPlayer = function(u) return Who[u].class ~= nil end
    UnitClass = function(u) return "x", Who[u].class end
    UnitReaction = function(u) return Who[u].reaction end
    UnitPowerType = function(u) return 0, Who[u].token end
    UnitPowerMax = function(u) return Who[u].max end
    UnitIsDeadOrGhost = function(u) return Who[u].dead or false end
    RAID_CLASS_COLORS = { MAGE = { r = .2, g = .8, b = .9 } }
    FACTION_BAR_COLORS = { [2] = { r = .9, g = .1, b = .1 } }
    PowerBarColor = { MANA = { r = 0, g = 0, b = 1 }, RAGE = { r = 1, g = 0, b = 0 } }
"""


@pytest.fixture
def u(fc):
    fc.load_all()
    fc.lua.execute(GAME)
    fc.G = fc.lua.globals()
    fc.G.WowStub.Fire("PLAYER_LOGIN")
    fc.G.WowStub.RunTimers()
    look = fc.ns.UI.UnitLook
    fc.mine, fc.my_mana = look.Bar(fc.G.Mine.HealthBarsContainer.HealthBar), look.Bar(fc.G.Mine.ManaBarArea.ManaBar)
    fc.his, fc.his_mana = look.Bar(fc.G.Theirs.HealthBarsContainer.HealthBar), look.Bar(fc.G.Theirs.ManaBar)
    fc.set = lambda key, value: (fc.ns.Options.Set(key, value), look.Refresh(), fc.ns.UI.Hud.Refresh())
    fc.rgb = lambda t: tuple(list(t.color.values())[:3])
    fc.coord = lambda t: list(t.texCoord.values())
    fc.tick = lambda n=10: fc.G.UIStub.Tick(.1, n)
    return fc


def test_every_bar_is_found_and_the_colours_run(u):
    assert u.ns.UI.UnitLook.Count() == 6
    assert u.mine.colours.texture.endswith("aurora.tga") and u.my_mana.colours.texture.endswith("nebula.tga")
    was = u.coord(u.mine.colours), u.coord(u.my_mana.colours), u.coord(u.my_mana.dust)
    u.tick()
    now = u.coord(u.mine.colours), u.coord(u.my_mana.colours), u.coord(u.my_mana.dust)
    assert all(a != b for a, b in zip(was, now)) and not printed(u)


def test_what_flies_is_cut_by_the_fill_and_by_the_shape(u):
    fill = u.G.Mine.HealthBarsContainer.HealthBar.fill
    for t in [u.mine.dust, u.mine.band] + [f.t for f in u.mine.flyers.values()]:
        assert len(t.masks) == 2 and [m.texture for m in t.masks.values()][1] == u.ns.Theme.texture.flat
    assert len(u.mine.colours.masks) == 1 and fill.texture == "theirs", "the game's own fill is still there"


@pytest.mark.parametrize("fx", ["none", "meteor", "dust", "shimmer"])
def test_the_effects(u, fx):
    u.set("healthFx", fx)
    seen = set()
    for _ in range(80):
        u.tick(1)
        seen |= {n for n, on in (("dust", u.his.dust.shown), ("shimmer", u.his.band.shown), ("meteor", any(f.t.shown for f in u.his.flyers.values()))) if on}
    assert seen == ({fx} - {"none"})


def test_the_colour_of_who_it_is(u):
    u.set("healthLook", "class")
    u.set("manaLook", "kind")
    assert u.rgb(u.mine.colours) == (.2, .8, .9) and u.rgb(u.his.colours) == (.9, .1, .1)
    assert u.rgb(u.my_mana.colours) == (0, 0, 1) and u.rgb(u.his_mana.colours) == (1, 0, 0)
    u.lua.execute('Who.target = { class = "MAGE", max = 100, token = "MANA" }')
    u.G.WowStub.Fire("PLAYER_TARGET_CHANGED")
    assert u.rgb(u.his.colours) == (.2, .8, .9) and u.rgb(u.his_mana.colours) == (0, 0, 1)


def test_what_the_game_keeps_secret_is_not_looked_at(u):
    u.lua.execute("issecretvalue = function() return true end")
    u.set("healthLook", "class")
    u.set("manaLook", "kind")
    u.tick()
    assert not printed(u) and u.mine.colours.shown


def test_the_dead_and_those_without_mana_have_no_stars(u):
    small = u.ns.UI.UnitLook.Bar(u.G.TargetFrame.totFrame.ManaBar)
    assert not small.star.shown and not small.dust.shown and u.his.star.shown
    u.lua.execute("Who.target.dead = true")
    u.tick()
    assert not u.his.star.shown and not any(f.t.shown for f in u.his.flyers.values())


def test_the_metal_but_not_the_dragon(u):
    metal = u.G.TargetFrame.TargetFrameContainer
    assert metal.FrameTexture.desaturated or metal.FrameTexture.desaturation
    assert not (metal.BossPortraitFrameTexture.desaturated or metal.BossPortraitFrameTexture.desaturation)


def test_one_frame_can_stay_the_games_own(u):
    u.set("unitTarget", False)
    assert not u.his.colours.shown and not u.his.star.shown and u.mine.colours.shown
    metal = u.G.TargetFrame.TargetFrameContainer.FrameTexture
    assert not metal.desaturated and not (metal.desaturation or 0)
    u.tick()
    assert not any(f.t.shown for f in u.his.flyers.values())
    u.set("unitTarget", True)
    assert u.his.colours.shown


def test_all_off_is_the_game_again(u):
    for key in ("healthLook", "manaLook", "unitColour"):
        u.set(key, "game")
    u.tick()
    for own in (u.mine, u.my_mana, u.his, u.his_mana):
        assert not any(t.shown for t in (own.ground, own.colours, own.dust, own.band, own.star))
    assert not u.G.PlayerFrame.PlayerFrameContainer.FrameTexture.desaturated


def test_a_client_without_these_frames(fc):
    fc.load_all()
    fc.lua.globals().WowStub.Fire("PLAYER_LOGIN")
    assert fc.ns.UI.UnitLook.Count() == 0 and not printed(fc)
