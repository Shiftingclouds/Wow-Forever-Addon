"""The game's menu buttons, bags, bar trim and minimap in our colours (owner's wish, 2026-12-28). The
stand-ins have the names and parts of Blizzard's own interface code for this game, build 1.60.1.71619."""
import pytest

from test_settings import printed
from fc_tools import hud

GAME = """
    hooksecurefunc = function(t, name, fn)
        if type(t) == "string" then t, name, fn = _G, t, name end
        local was = t[name]
        t[name] = function(...) was(...); fn(...) end
    end
    local function art(f, atlas, layer, sub) local t = f:CreateTexture(nil, layer or "BACKGROUND", nil, sub or -3); t:SetAtlas(atlas); t:SetAllPoints(f); return t end
    local function pictures(b, names)
        for _, n in ipairs(names) do local t = art(b, n, "ARTWORK", 0); b["Get" .. n .. "Texture"] = function() return t end end
        b.GetButtonState = function(self) return self.state or "NORMAL" end
        b.IsEnabled = function(self) return not self.off end
    end
    function LoadMicroButtonTextures(self, name, color)
        self:GetNormalTexture():SetAtlas("UI-HUD-MicroMenu-" .. name .. "-Up")
        if color then self:GetNormalTexture():SetVertexColor(color.r, color.g, color.b) end
    end
    MicroMenu = CreateFrame("Frame", "MicroMenu", UIParent)
    MicroMenu:SetSize(300, 40) MicroMenu:SetPoint("BOTTOMLEFT", UIParent, "BOTTOMLEFT", 500, 0)
    MicroMenu.BorderArt = art(MicroMenu, "UI-HUD-ActionBar-Frame")
    for i, n in ipairs({ "Character", "Profession", "Spellbook", "Guild", "MainMenu" }) do
        local b = CreateFrame("Button", n .. "MicroButton", MicroMenu)
        b:SetSize(32, 40) b:SetPoint("LEFT", MicroMenu, "LEFT", (i - 1) * 30, 0)
        pictures(b, { "Normal", "Pushed", "Disabled", "Highlight" })
        _G[n .. "MicroButton"] = b
        LoadMicroButtonTextures(b, n)
    end
    LoadMicroButtonTextures(GuildMicroButton, "Guild", { r = .2, g = .4, b = .6 })
    HelpMicroButton = CreateFrame("Button", nil, MicroMenu) HelpMicroButton:Hide()
    pictures(HelpMicroButton, { "Normal", "Pushed", "Disabled", "Highlight" })

    local function bar(name)
        local f = CreateFrame("Frame", name, UIParent)
        f.BorderArt = art(f, "UI-HUD-ActionBar-Frame")
        local posts = {}
        f.HorizontalDividersPool = { EnumerateActive = function() return next, posts end }
        f.UpdateDividers = function(self)
            local p = CreateFrame("Frame", nil, self)
            p.t = art(p, "divider") p.GetRegions = function() return p.t end
            posts[p], self.post = true, p
        end
        f:UpdateDividers()
        _G[name] = f
        return f
    end
    BagsBar = bar("BagsBar")
    local main = bar("MainActionBar")
    main.EndCaps = { LeftEndCap = CreateFrame("Frame", nil, main), RightEndCap = CreateFrame("Frame", nil, main) }
    for _, c in pairs(main.EndCaps) do c.Texture = art(c, "gryphon", "OVERLAY", 5) end
    for _, n in ipairs({ "KeyRingButton", "CharacterReagentBag0Slot", "CharacterBag3Slot", "CharacterBag2Slot", "CharacterBag1Slot", "CharacterBag0Slot", "MainMenuBarBackpackButton" }) do
        local b = CreateFrame("Button", n, BagsBar)
        b:SetSize(45, 45)
        b.icon, b.SlotHighlightTexture, b.IconBorder = b:CreateTexture(nil, "BORDER"), b:CreateTexture(), b:CreateTexture()
        b.icon:SetTexture("bag of " .. n)
        b.SquareMask = b:CreateMaskTexture() b.icon:AddMaskTexture(b.SquareMask)
        pictures(b, { "Normal", "Pushed", "Highlight" })
        b.UpdateTextures = function(self) self:GetHighlightTexture():SetAlpha(.4) self:GetHighlightTexture():SetTexture("theirs") end
        _G[n] = b
    end
    MinimapBackdrop = CreateFrame("Frame", nil, Minimap) MinimapBackdrop:SetAllPoints(Minimap)
    MinimapCompassTexture = art(MinimapBackdrop, "ui-hud-minimap-frame", "OVERLAY", 2)
    MinimapCompassTextureUnderlay = art(MinimapBackdrop, "circle", "OVERLAY", 1)
    MinimapCluster = CreateFrame("Frame", nil, UIParent)
    MinimapCluster.UpdateMinimapConfig = function() Minimap:SetMaskTexture("theirs") end
    local icon = CreateFrame("Button", nil, Minimap) icon.border = art(icon, nil, "OVERLAY") icon.border:SetTexture(136430)
    Refreshed = 0
    LibStub = setmetatable({}, { __call = function(_, name) return name == "LibDBIcon-1.0" and {
        GetButtonList = function() return { "One" } end, GetMinimapButton = function() return icon end, Refresh = function() Refreshed = Refreshed + 1 end } or nil end })
    AddonIcon = icon
    CHAT_FRAMES = {}
    NORMAL_FONT_COLOR = { r = 1, g = .82, b = 0 }
    TabFont = CreateFont("TheirTabFont") TabFont:SetFont("theirs", 10, "")
    function MakeChat(i)
        local n = "ChatFrame" .. i
        local f, buttons = CreateFrame("Frame", n, UIParent), CreateFrame("Frame", nil, UIParent)
        f:SetSize(430, 120) f:SetPoint("BOTTOMLEFT", UIParent, "BOTTOMLEFT", 32, 95)
        for _, p in ipairs({ "Background", "TopLeftTexture", "BottomLeftTexture", "TopRightTexture", "BottomRightTexture", "LeftTexture", "RightTexture", "BottomTexture", "TopTexture" }) do
            _G[n .. p], _G[n .. "ButtonFrame" .. p] = art(f, p), art(buttons, p)
        end
        local box, tab = CreateFrame("EditBox", n .. "EditBox", f), CreateFrame("Button", n .. "Tab", UIParent)
        for _, p in ipairs({ "Left", "Mid", "Right", "FocusLeft", "FocusMid", "FocusRight" }) do _G[n .. "EditBox" .. p] = art(box, p) end
        for _, p in ipairs({ "Left", "Middle", "Right", "ActiveLeft", "ActiveMiddle", "ActiveRight" }) do tab[p] = art(tab, p) end
        f.SetFont = function(self, a, b, c) self.font = { a, b, c } end f.GetFont = function(self) return unpack(self.font) end
        f:SetFont("theirs", 18, "") box:SetFont("theirs", 14, "")
        tab:SetSize(80, 32) tab.words = tab:CreateFontString() tab.words:SetFont("theirs", 10, "")
        tab.GetFontString = function(self) return self.words end
        tab.normal = TabFont tab.GetNormalFontObject = function(self) return self.normal end tab.SetNormalFontObject = function(self, o) self.normal = o end
        tab.noMouseAlpha = .2 tab:SetAlpha(.2)
        _G[n], _G[n .. "EditBox"], _G[n .. "Tab"] = f, box, tab
        CHAT_FRAMES[#CHAT_FRAMES + 1] = n
        FCFTab_UpdateColors(tab, i == 1)
    end
    function FCFTab_UpdateColors(tab, selected) tab.ActiveLeft:SetShown(selected) tab.words:SetTextColor(1, .82, 0) end
    function FCF_OpenTemporaryWindow() MakeChat(#CHAT_FRAMES + 1) end
    MakeChat(1) MakeChat(2)
    ChatFrameMenuButton = CreateFrame("Button", nil, ChatFrame1) pictures(ChatFrameMenuButton, { "Normal" })
"""


@pytest.fixture
def hud_(fc):
    fc.load_all()
    fc.lua.execute(GAME)
    fc.G = fc.lua.globals()
    fc.G.WowStub.Fire("PLAYER_LOGIN")
    fc.G.WowStub.RunTimers()
    fc.set = lambda key, value: (fc.ns.Options.Set(key, value), fc.ns.UI.BarSkin.Refresh(), fc.ns.UI.Hud.Refresh())
    fc.rgb = lambda t: tuple(list(t.color.values())[:3])
    fc.twin = lambda t: next((o for o in t.parent.stubChildren.values() if o.kind == "Texture" and o.ignoreInLayout and o.points[1][2] and fc.lua.eval("rawequal")(o.points[1][2], t)), None)
    return fc


def normal(b):
    return b.GetNormalTexture(b)


def test_every_menu_button_has_its_own_colour_of_the_rainbow(hud_):
    G = hud_.G
    buttons = [G[n + "MicroButton"] for n in ("Character", "Profession", "Spellbook", "Guild", "MainMenu")]
    assert all(normal(b).desaturated for b in buttons)
    assert len({hud_.rgb(normal(b)) for b in buttons}) == 5
    was = hud_.rgb(normal(buttons[0]))
    G.UIStub.Tick(.1, 20)
    assert hud_.rgb(normal(buttons[0])) != was, "and it moves on"


def test_the_light_on_a_button_follows_what_the_game_shows(hud_):
    b = hud_.G.ProfessionMicroButton
    twin = hud_.twin(normal(b))
    assert twin.shown and twin.atlas == "UI-HUD-MicroMenu-Profession-Up" and twin.blend == "ADD"
    normal(b).SetAlpha(normal(b), 0)                      # what the game does under the mouse
    b.GetScript(b, "OnEnter")(b)
    assert twin.alpha == 0
    normal(b).SetAlpha(normal(b), 1)
    b.state = "PUSHED"
    b.GetScript(b, "OnMouseDown")(b)
    assert not twin.shown
    b.state = None
    hud_.G.LoadMicroButtonTextures(b, "Other")
    assert twin.shown and twin.atlas == "UI-HUD-MicroMenu-Other-Up"


def test_one_colour_and_the_games_own_again(hud_):
    G = hud_.G
    hud_.set("hudMenu", "pink")
    assert len({hud_.rgb(normal(G[n])) for n in ("CharacterMicroButton", "GuildMicroButton")}) == 1
    hud_.set("hudMenu", "game")
    assert not normal(G.CharacterMicroButton).desaturated and hud_.rgb(normal(G.CharacterMicroButton)) == (1, 1, 1)
    assert hud_.rgb(normal(G.GuildMicroButton)) == pytest.approx((.2, .4, .6)), "the colour of the guild's tabard"
    assert not hud_.twin(normal(G.GuildMicroButton)).shown


def test_bags_take_shape_and_colour_and_keep_both(hud_):
    b = hud_.G.CharacterBag1Slot
    assert [m.texture.rsplit("\\", 1)[1] for m in b.icon.masks.values()] == ["diamond-fill.tga"]
    assert b.icon.desaturated and b.icon.texture == "bag of CharacterBag1Slot"
    twin = hud_.twin(b.icon)
    assert twin.texture == b.icon.texture and [m.texture for m in twin.masks.values()] == [m.texture for m in b.icon.masks.values()]
    b.UpdateTextures(b)
    assert b.GetHighlightTexture(b).texture.endswith("diamond-fill.tga")
    b.icon.SetTexture(b.icon, "a new bag")
    hud_.G.UIStub.Tick(.1, 5)
    assert twin.texture == "a new bag"


def test_the_metal_and_its_new_posts(hud_):
    G = hud_.G
    metal = [G.MainActionBar.BorderArt, G.MicroMenu.BorderArt, G.BagsBar.BorderArt, G.MainActionBar.EndCaps.LeftEndCap.Texture, G.MainActionBar.post.t,
             G.AddonIcon.border]
    assert all(t.desaturated for t in metal) and len({hud_.rgb(t) for t in metal}) == 1
    G.BagsBar.UpdateDividers(G.BagsBar)
    assert G.BagsBar.post.t.desaturated, "the one the game has just made"


def test_the_ring_round_the_minimap_goes_by_one_setting(hud_):
    metal, bar = hud_.G.MinimapCompassTexture, hud_.G.MainActionBar.BorderArt
    assert metal.desaturated and hud_.twin(metal) is None, "nothing of it on it but the ring of light"
    for key in ("mapTrim", "mapIcons", "hudTrim"):
        was, light = hud_.rgb(metal), hud_.rgb(ring(hud_))
        hud_.set(key, "gold")
        assert (hud_.rgb(metal), hud_.rgb(ring(hud_))) == (was, light), key
    hud_.set("hudMap", "gold")
    r, g, b = hud_.rgb(metal)
    assert r > g > b and hud_.rgb(ring(hud_)) == (1, .8, .32)
    hud_.set("hudMap", "game")
    assert not metal.desaturated and hud_.rgb(metal) == (1, 1, 1) and not ring(hud_).shown
    assert bar.desaturated


def test_the_rings_of_the_icons_have_their_own_colour(hud_):
    bar, icon = hud_.G.MainActionBar.BorderArt, hud_.G.AddonIcon.border
    hud_.set("mapIcons", "ice")
    assert hud_.rgb(icon) != hud_.rgb(bar) and hud_.twin(icon).shown
    hud_.set("mapIcons", "game")
    assert not icon.desaturated and hud_.rgb(icon) == (1, 1, 1) and not hud_.twin(icon).shown, "at once"
    hud_.G.UIStub.Tick(.1, 5)
    assert hud_.rgb(icon) == (1, 1, 1)


OWN = """
    Own = {}
    function OwnIcon(file)
        local b = CreateFrame("Button", nil, Minimap)
        local back, ring = b:CreateTexture(), b:CreateTexture()
        back:SetTexture("Interface\\\\Minimap\\\\UI-Minimap-Background") ring:SetTexture(file)
        b.GetRegions = function() return back, ring end
        b.back, b.edge = back, ring
        Own[#Own + 1] = b
        return b
    end
    function Minimap:GetChildren() return unpack(Own) end
"""


def test_an_addon_that_makes_its_own_button_is_found(hud_):
    G = hud_.G
    hud_.lua.execute(OWN)
    a, b = G.OwnIcon("Interface\\Minimap\\MiniMap-TrackingBorder"), G.OwnIcon(136430)
    pin = G.OwnIcon("a pin of a quest")
    hud_.set("mapIcons", "ice")
    for x in (a, b):
        assert x.edge.desaturated and not x.back.desaturated, "its ring, not its ground"
    assert not pin.edge.desaturated
    late = G.OwnIcon(136430)
    G.Minimap.GetScript(G.Minimap, "OnEnter")(G.Minimap)
    assert late.edge.desaturated and hud_.rgb(late.edge) == hud_.rgb(a.edge)
    hud_.set("mapIcons", "game")
    assert not any(x.edge.desaturated for x in (a, b, late))


@pytest.mark.parametrize("old,frame,icons", [({"hudTrim": "gold"}, "gold", "gold"), ({"mapButtons": False}, "purple", "game"), ({}, "purple", "purple")])
def test_what_was_chosen_before_they_had_their_own_stays(fc, old, frame, icons):
    fc.load_all()
    db = fc.ns.DB()
    db.mapEdges, db.options = None, fc.lua.table_from(old)
    assert (fc.ns.Option("mapTrim"), fc.ns.Option("mapIcons")) == (frame, icons)
    fc.ns.Options.Set("hudTrim", "pink")
    assert (fc.ns.Option("mapTrim"), fc.ns.Option("mapIcons")) == (frame, icons), "only once"


def test_the_light_on_a_bag_has_the_shape_of_the_bag(hud_):
    b = hud_.G.MainMenuBarBackpackButton
    mask = lambda: [m.texture for m in hud_.twin(b.icon).masks.values()]
    assert "diamond-fill" in mask()[0]
    hud_.ns.Options.Set("barBags", False)
    hud_.ns.UI.BarSkin.Refresh()
    hud_.ns.UI.Hud.Refresh()
    assert len(mask()) == 1 and "Compendium" not in str(mask()[0])


def ring(h):
    return next(t for t in h.G.MinimapBackdrop.stubChildren.values() if "Hud" in str(t.texture))


def test_the_ring_turns_and_takes_a_colour(hud_):
    r = ring(hud_)
    assert r.shown and r.texture.endswith("ring-rainbow.tga")
    was = r.rotation
    hud_.G.UIStub.Tick(.1, 10)
    assert r.rotation != was
    hud_.set("hudMap", "blue")
    assert r.texture.endswith("ring.tga") and r.rotation == 0
    hud_.set("hudMap", "game")
    assert not r.shown


def test_a_square_map_and_back(hud_):
    G = hud_.G
    assert G.Minimap.maskTexture is None and G.GetMinimapShape is None, "untouched until asked"
    hud_.set("mapShape", "square")
    assert "WHITE8X8" in G.Minimap.maskTexture and G.GetMinimapShape() == "SQUARE" and G.Refreshed == 1
    assert G.MinimapCompassTexture.alpha == 0 and not ring(hud_).shown
    G.MinimapCluster.UpdateMinimapConfig()
    assert "WHITE8X8" in G.Minimap.maskTexture, "it stays when the game sets it up again"
    b = hud_.ns.UI.minimapButton
    x, y = b.points[1][4], b.points[1][5]
    assert abs(x) == pytest.approx(abs(y)), "in the corner, at 225 degrees"
    hud_.set("mapShape", "round")
    assert "round" not in G.Minimap.maskTexture and "generic-mask" in G.Minimap.maskTexture and G.GetMinimapShape() == "ROUND"
    assert G.MinimapCompassTexture.alpha == 1 and ring(hud_).shown


def ours(h, frame):
    flat = h.ns.Theme.texture.flat
    return [t for t in frame.stubChildren.values() if t.kind == "Texture" and t.texture == flat]


def test_the_chat_box(hud_):
    G = hud_.G
    chat = ours(hud_, G.ChatFrame1)
    assert len(chat) == 5 and all(t.shown for t in chat)
    assert chat[0].alpha == pytest.approx(.55) and chat[1].alpha == pytest.approx(.7)
    assert not G.ChatFrame1Background.shown and not G.ChatFrame1ButtonFrameTopTexture.shown
    assert G.ChatFrame1EditBoxFocusMid.alpha == 0 and all(t.shown for t in ours(hud_, G.ChatFrame1EditBox))
    assert normal(G.ChatFrameMenuButton).desaturated
    was = hud_.rgb(chat[3])
    G.UIStub.Tick(.1, 10)
    assert hud_.rgb(chat[3]) != was, "the edge moves"
    hud_.set("chatGround", .2)
    assert chat[0].alpha == pytest.approx(.2)
    hud_.set("chatColour", "game")
    assert not any(t.shown for t in chat) and G.ChatFrame1Background.shown and G.ChatFrame1EditBoxFocusMid.alpha == 1
    assert G.ChatFrame1Tab.Left.alpha == 1 and not any(t.shown for t in ours(hud_, G.ChatFrame1Tab))


def test_the_line_under_the_tab_you_read(hud_):
    G = hud_.G
    line = lambda i: ours(hud_, G[f"ChatFrame{i}Tab"])[2].height == 3  # noqa: E731
    assert line(1) and not line(2) and G.ChatFrame2Tab.Left.alpha == 0
    G.FCFTab_UpdateColors(G.ChatFrame1Tab, False)
    G.FCFTab_UpdateColors(G.ChatFrame2Tab, True)
    assert line(2) and not line(1)
    hud_.set("chatTabs", False)
    assert not any(t.shown for t in ours(hud_, G.ChatFrame2Tab)) and G.ChatFrame2Tab.Left.alpha == 1


def test_the_tabs_can_be_seen_and_have_light_words(hud_):
    G = hud_.G
    one, two = G.ChatFrame1Tab, G.ChatFrame2Tab
    gold = [1, .82, 0]
    words = lambda t: list(t.words.textColor.values())[:3]  # noqa: E731
    assert one.alpha == pytest.approx(.85) and two.alpha == pytest.approx(.68), "the game leaves .4 and .2"
    one.SetAlpha(one, .4)
    assert one.alpha == pytest.approx(.85)
    one.SetAlpha(one, 1)
    assert one.alpha == 1
    one.SetAlpha(one, 0)
    assert one.alpha == 0, "hidden stays hidden"
    one.SetAlpha(one, .4)
    assert words(one) != gold and words(two) != gold and words(one) != words(two)
    G.FCFTab_UpdateColors(two, True)
    assert words(two) != gold, "the game paints them gold each time"
    assert one.normal.GetFont(one.normal)[0].endswith("Philosopher-Bold.ttf") and one.normal.GetFont(one.normal)[1] == 11
    edge = lambda t: ours(hud_, t)[1].alpha  # noqa: E731
    G.FCFTab_UpdateColors(one, False)
    assert edge(two) > 2 * edge(one)
    hud_.set("chatTabSeen", 0)
    one.SetAlpha(one, .2)
    assert one.alpha == pytest.approx(.2)
    hud_.set("chatColour", "game")
    assert words(one) == words(two) == gold and one.normal.name == "TheirTabFont" and one.alpha == pytest.approx(.2)
    hud_.ns.Widgets.Repaint()
    assert words(one) == gold, "given back for good"


def test_the_letters_of_the_chat(hud_):
    G = hud_.G
    chat, box = G.ChatFrame1, G.ChatFrame1EditBox
    font = lambda f: list(f.font.values())  # noqa: E731
    assert font(chat)[0].endswith("Philosopher-Bold.ttf") and font(chat)[1] == 18 and font(box)[1] == 14
    chat.SetFont(chat, font(chat)[0], 20, "")               # the game's own menu for the size
    hud_.set("chatFont", "story")
    assert font(chat)[0].endswith("Philosopher-Regular.ttf") and font(chat)[1] == 20
    hud_.set("chatOutline", True)
    assert font(chat)[2] == "OUTLINE"
    hud_.set("chatColour", "game")
    assert "Philosopher" in font(chat)[0], "the letters have a setting of their own"
    hud_.set("chatFont", "game")
    hud_.set("chatOutline", False)
    assert font(chat) == ["theirs", 20, ""] and font(box) == ["theirs", 14, ""]


def test_a_language_with_other_signs_keeps_the_games_letters(hud_):
    hud_.G.GetLocale = lambda: "koKR"
    hud_.ns.UI.Hud.Refresh()
    assert list(hud_.G.ChatFrame1.font.values())[0] == "theirs"


def test_a_whisper_window_of_its_own_is_dressed_too(hud_):
    hud_.G.FCF_OpenTemporaryWindow()
    assert len(ours(hud_, hud_.G.ChatFrame3)) == 5 and not hud_.G.ChatFrame3Background.shown


def test_nothing_moves_without_the_rainbow(hud_):
    for key in ("hudMenu", "hudBags", "hudMap", "chatColour"):
        hud_.set(key, "ice")
    looks = lambda: (hud_.rgb(normal(hud_.G.CharacterMicroButton)), ring(hud_).rotation)
    was = looks()
    hud_.G.UIStub.Tick(.1, 10)
    assert looks() == was and not printed(hud_)


def test_all_off_leaves_the_game_alone(fc):
    fc.load_all()
    fc.lua.execute(GAME)
    for key in ("hudMenu", "hudBags", "hudTrim", "mapTrim", "mapIcons", "hudMap", "chatColour"):
        fc.ns.Options.Set(key, "game")
    G = fc.lua.globals()
    G.WowStub.Fire("PLAYER_LOGIN")
    G.WowStub.RunTimers()
    assert all(fc.ns.UI.Hud.Count(g) == 0 for g in ("hudMenu", "hudBags", "hudTrim", "mapTrim", "mapIcons"))
    assert G.ChatFrame1Background.shown
    assert not G.MainActionBar.BorderArt.desaturated and not normal(G.CharacterMicroButton).desaturated


def test_a_client_without_them(fc):
    fc.load_all()
    fc.lua.globals().WowStub.Fire("PLAYER_LOGIN")
    fc.lua.globals().WowStub.RunTimers()
    assert not printed(fc)


def test_the_files_are_the_ones_the_tool_draws():
    drawn = hud.images()
    assert {p.stem for p in hud.OUT.glob("*.tga")} == set(drawn)
    assert all((hud.OUT / f"{n}.tga").read_bytes() == data for n, data in drawn.items())
