local ADDON, ns = ...

-- The game's menu buttons, bags, bar trim and minimap in our colours (owner's wish, 2026-12-28: "can you
-- change the colors of the buttons for character and stuff and the bag symbols? and the mini map?"). They
-- stay the game's own and do what they did: a picture loses its colours and takes ours, and because the
-- game's bronze is dark, a copy of it lies on top as light. The names are those of Blizzard's own
-- interface code for this game (MicroMenu, BagsBar, MainActionBar, MinimapCluster).
local UI, W = ns.UI, ns.Widgets
local Hud = {}
UI.Hud = Hud

local ART = "Interface\\AddOns\\ForeverCompendium\\Art\\Hud\\"
local MENU = { "Character", "Profession", "PlayerSpells", "Spellbook", "Talent", "Achievement", "Legacy", "QuestLog", "Housing", "Guild",
    "LFD", "Collections", "EJ", "Help", "Store", "MainMenu" }
local BAGS = { "KeyRingButton", "CharacterReagentBag0Slot", "CharacterBag3Slot", "CharacterBag2Slot", "CharacterBag1Slot", "CharacterBag0Slot",
    "MainMenuBarBackpackButton" }
local SPREAD = .85                      -- how much of the rainbow lies over one row of buttons
local FLAT = { purple = { .62, .38, 1 }, pink = { 1, .5, .82 }, blue = { .38, .55, 1 }, ice = { .62, .9, 1 }, green = { .4, .95, .6 },
    gold = { 1, .8, .32 }, silver = { .82, .85, .92 } }
local WHITE = { 1, 1, 1 }
local ROUND, SQUARE = "ui-hud-minimap-frame-generic-mask", "Interface\\Buttons\\WHITE8X8"
local EDGE = 3
local UNDER = { .4, .34, .58 }         -- the metal under the rainbow ring: the light on it has the colours

-- group -> its pictures: t, twin (the light on it), at (its place in the rainbow), wide (how much of the
-- rainbow it shows; nil: one colour), button (whose resting picture it is)
local groups = { hudMenu = {}, hudBags = {}, hudTrim = {}, hudMap = {}, mapTrim = {}, mapIcons = {}, chatColour = {}, trackColour = {}, unitColour = {} }
local known = {}                        -- picture -> its entry
local ring, sides, square               -- the light round the minimap; its four sides; is it a square now

local function region(t) return type(t) == "table" and type(t.SetVertexColor) == "function" and type(t.SetDesaturated) == "function" and t or nil end
local function child(t, ...)
    for _, key in ipairs({ ... }) do
        if type(t) ~= "table" then return nil end
        t = t[key]
    end
    return t
end

local function add(group, t, at, wide, button, mask, dull)
    if not region(t) then return end
    local had = known[t]
    if had then
        if had.mask ~= mask and had.twin and mask then            -- the bag has another shape now
            if had.mask then had.twin:RemoveMaskTexture(had.mask) end
            had.twin:AddMaskTexture(mask)
            had.mask = mask
        end
        return
    end
    local e = { t = t, at = at or 0, wide = wide, button = button }
    known[t] = e
    local list = groups[group]
    list[#list + 1] = e
    if dull or type(t.GetParent) ~= "function" then return e end
    local layer, sub = t:GetDrawLayer()
    e.twin = t:GetParent():CreateTexture(nil, layer or "ARTWORK", nil, math.min((sub or 0) + 1, 7))
    e.twin.ignoreInLayout = true                             -- the game measures its rows by what is in them
    e.twin:SetAllPoints(t)
    e.twin:SetBlendMode("ADD")
    if mask and e.twin.AddMaskTexture then
        e.twin:AddMaskTexture(mask)
        e.mask = mask
    end
    return e
end

-- The light shows what the picture under it shows now.
local function follow(e, on)
    local twin, t = e.twin, e.t
    if not twin then return end
    local b = e.button
    local seen = on and t:IsShown() and (not b or b:IsEnabled() and b:GetButtonState() == "NORMAL")
    twin:SetShown(seen and true or false)
    if not seen then return end
    local atlas = t:GetAtlas()
    local file = not atlas and t:GetTexture() or nil
    if atlas ~= e.atlas or file ~= e.file then
        e.atlas, e.file = atlas, file
        if atlas then twin:SetAtlas(atlas) else twin:SetTexture(file) end
        if t.GetScale and twin.SetScale then twin:SetScale(t:GetScale()) end
    end
    twin:SetAlpha(ns.Option("hudLift") * t:GetAlpha())
end

local effect = { thin = true, phase = 0 }

local function starry() return ns.Themes[ns.Theme.current].sky == true end

local function flat(how)
    if how == "class" then
        local class = ns.Game.Class()
        local c = type(RAID_CLASS_COLORS) == "table" and class and RAID_CLASS_COLORS[class]
        return c and { c.r, c.g, c.b } or FLAT.silver
    end
    return FLAT[how] or not starry() and "accent" or nil
end

-- Our colour, or less of it and more white: then the picture's own colours show through (SetDesaturation).
local function colour(e, one)
    if e.under and not one then return W.VertexColor(e.t, UNDER) end
    local at, deep = e.at - effect.phase, ns.Option("hudDeep")
    if e.wide and not one then
        W.Gradient(e.t, "edge", at, at + e.wide, 1)
        if e.twin then W.Gradient(e.twin, "edge", at, at + e.wide, 1) end
        return
    end
    local r, g, b
    if one then r, g, b = W.Color(one) else r, g, b = W.Color("edge", at) end
    e.mix = e.mix or {}
    e.mix[1], e.mix[2], e.mix[3] = 1 + (r - 1) * deep, 1 + (g - 1) * deep, 1 + (b - 1) * deep
    W.VertexColor(e.t, e.mix)
    if e.twin then W.VertexColor(e.twin, e.mix) end
end

local function drain(t)
    if t.SetDesaturation then t:SetDesaturation(ns.Option("hudDeep")) else t:SetDesaturated(true) end
end

-- As the game, or its addon, made it.
local function plain(e)
    e.t:SetDesaturated(false)
    if e.t.SetDesaturation then e.t:SetDesaturation(0) end
    W.VertexColor(e.t, e.was or WHITE)
    follow(e, false)
end

local function paint(group, moving)
    local how = ns.Option(group)
    local list = groups[group]
    if how == "game" then
        if not list.on then return end
        list.on = false
        for _, e in ipairs(list) do plain(e) end
        return
    end
    local one = flat(how)
    for _, e in ipairs(list) do
        local skip = e.skip and e.skip()                -- one frame of the group keeps the game's look
        if skip and e.dyed then plain(e) end
        e.dyed = not skip
        if not moving and not skip then
            if e.was == nil and e.t.GetVertexColor then
                local r, g, b = e.t:GetVertexColor()
                e.was = r and { r, g, b } or false
            end
            drain(e.t)
            if e.twin then drain(e.twin) end
        end
        if not skip then
            if not moving or not one then colour(e, one) end
            follow(e, true)
        end
    end
    list.on = true
end

local function ringPaint()
    if not ring then return end
    local how = ns.Option("hudMap")
    local one = flat(how)
    ring:SetShown(how ~= "game" and not square)
    for i, t in ipairs(sides) do
        t:SetShown(square)
        -- without a colour of ours the square still needs an edge
        local c = how == "game" and FLAT.silver or one
        if c then W.VertexColor(t, c)
        elseif i < 3 then W.Gradient(t, "edge", -effect.phase, .5 - effect.phase, 1)
        else W.VertexColor(t, "edge", (i - 3) * .5 - effect.phase) end
    end
    ring:SetAlpha(ns.Option("hudRing"))
    if how == "game" then return end
    W.VertexColor(ring, one or WHITE)
    ring:SetRotation(one and 0 or -effect.phase * 6.2832)
end

function effect:Paint(moving)
    for group in pairs(groups) do paint(group, moving) end
    ringPaint()
    UI.ChatLook.Paint(self.phase, flat(ns.Option("chatColour")), moving)
    UI.FrameLook.Paint(self.phase, flat, moving)
    UI.ButtonLook.Paint(self.phase, flat, moving)
end

function effect:Step(seconds)
    self.phase = (self.phase + seconds * ns.Theme.motion.thin / ns.Theme.motion.lap * .5) % 1
    self:Paint(true)
end

local function running()
    if not starry() then return false end
    for group, list in pairs(groups) do
        if #list > 0 and ns.Option(group) == "rainbow" then return true end
    end
    return ring and ns.Option("hudMap") == "rainbow" or UI.ChatLook.Any() and ns.Option("chatColour") == "rainbow" or UI.FrameLook.Moves() or UI.ButtonLook.Moves()
end

function effect:Update()
    self:Paint()
    if running() then W.Clock.Start(self) else W.Clock.Stop(self) end
end
function effect:Still() self:Paint() end

-- Finding them ---------------------------------------------------------------------------------------------

local function again() ns.Guarded("menu, bags and map", effect.Paint, effect) end
-- One group only: the game does this a dozen times in a row, once for each button.
local function only(group) ns.Guarded("menu, bags and map", paint, group) end
local function hook(t, method, fn)
    if type(t) == "table" and type(t[method]) == "function" then hooksecurefunc(t, method, fn) end
end

local function menu()
    local there = {}
    for _, name in ipairs(MENU) do
        local b = _G[name .. "MicroButton"]
        if type(b) == "table" and b.GetNormalTexture and b:IsShown() then there[#there + 1] = b end
    end
    table.sort(there, function(a, b) return (a:GetLeft() or 0) < (b:GetLeft() or 0) end)
    for i, b in ipairs(there) do
        local at = (i - 1) / #there * SPREAD
        local normal = b:GetNormalTexture()
        if normal and not known[normal] then
            for _, event in ipairs({ "OnEnter", "OnLeave", "OnMouseDown", "OnMouseUp" }) do
                b:HookScript(event, function() if known[normal] then follow(known[normal], ns.Option("hudMenu") ~= "game") end end)
            end
        end
        add("hudMenu", normal, at, nil, b)
        for _, method in ipairs({ "GetPushedTexture", "GetDisabledTexture", "GetHighlightTexture" }) do
            add("hudMenu", b[method] and b[method](b), at, nil, nil, nil, true)
        end
        for _, key in ipairs({ "Shadow", "PushedShadow" }) do add("hudMenu", b[key], at, nil, nil, nil, true) end      -- round the portrait
    end
end

local function bags()
    for i, name in ipairs(BAGS) do
        local b = _G[name]
        if type(b) == "table" then add("hudBags", b.icon, (i - 1) / #BAGS * SPREAD, nil, nil, UI.BarSkin.Mask(b) or b.SquareMask) end
    end
end

-- The thin posts between the buttons: the game makes them anew when a bar changes.
local function posts(bar)
    for _, key in ipairs({ "HorizontalDividersPool", "VerticalDividersPool" }) do
        local pool = child(bar, key)
        if pool and pool.EnumerateActive then
            for post in pool:EnumerateActive() do
                for _, t in ipairs({ post:GetRegions() }) do add("hudTrim", t, .5) end
            end
        end
    end
end

local function trim()
    local bar, micro, bagBar = _G.MainActionBar, _G.MicroMenu, _G.BagsBar
    add("hudTrim", child(bar, "EndCaps", "LeftEndCap", "Texture"), 0, .12)
    add("hudTrim", child(bar, "BorderArt"), .1, .4)
    add("hudTrim", child(micro, "BorderArt"), .5, .2)
    add("hudTrim", child(bagBar, "BorderArt"), .7, .2)
    add("hudTrim", child(bar, "EndCaps", "RightEndCap", "Texture"), .9, .12)
    for _, name in ipairs({ "MainStatusTrackingBarContainer", "SecondaryStatusTrackingBarContainer" }) do
        add("hudTrim", child(_G[name], "BarFrameTexture"), .1, .8)
    end
    for _, key in ipairs({ "UpButton", "DownButton" }) do
        local b = child(bar, "ActionBarPageNumber", key)
        if b and b.GetNormalTexture then add("hudTrim", b:GetNormalTexture(), 0, nil, nil, nil, true) end
    end
    posts(bar)
    posts(bagBar)
end

-- The game's metal ring round the minimap. Our light lies on it (ringPaint), so both go by one setting: with
-- one each they lay on top of each other in two colours.
local function mapRing()
    for _, t in ipairs({ _G.MinimapCompassTexture or false, _G.MinimapCompassTextureUnderlay or false }) do
        local e = add("hudMap", t, 0, nil, nil, nil, true)
        if e then e.under = true end
    end
end

-- Beside the minimap: the name of the area, the calendar and the number of addons.
local function mapTrim()
    add("mapTrim", child(_G.MinimapCluster, "ZoneTextButton", "StateTexture"), 0, .4)
    add("mapTrim", child(_G.GameTimeFrame, "StateTexture"), .4)
    add("mapTrim", child(_G.AddonCompartmentFrame, "StateTexture"), .5)
end

-- The buttons beside the chat; the rest of it is in ChatLook.lua.
local function chat()
    for i, name in ipairs({ "QuickJoinToastButton", "ChatFrameChannelButton", "ChatFrameToggleVoiceDeafenButton", "ChatFrameToggleVoiceMuteButton", "ChatFrameMenuButton" }) do
        local b = _G[name]
        if type(b) == "table" then
            add("chatColour", b.GetNormalTexture and b:GetNormalTexture(), i * .15, nil, b)
            add("chatColour", b.Icon or b.FriendsButton, i * .15)
        end
    end
end

-- The little rings of the buttons round the map. Many addons make theirs with one library, but others make
-- their own, so a ring is known by its picture: they all use the game's.
local ringFile
local function isRing(t)
    if not region(t) or not t.GetTexture then return false end
    if not ringFile then
        local probe = UIParent:CreateTexture()              -- the client answers with a number, not with the name
        probe:Hide()
        probe:SetTexture("Interface\\Minimap\\MiniMap-TrackingBorder")
        ringFile = probe:GetTexture() or 136430
        probe:SetTexture(nil)
    end
    local file = t:GetTexture()
    return file ~= nil and (file == ringFile or file == 136430)
end

-- Where a button stands round the map, as a place in the rainbow: so it goes round with them.
local function angle(b)
    local x, y = b:GetCenter()
    local mx, my = Minimap:GetCenter()
    if not (x and mx) then return 0 end
    local s, ms = b:GetEffectiveScale(), Minimap:GetEffectiveScale()
    return math.atan2(y * s - my * ms, x * s - mx * ms) / 6.2832 % 1
end

local function mapIcons()
    add("mapIcons", child(_G.MinimapCluster, "Tracking", "Background"), 0)
    add("mapIcons", child(_G.MinimapCluster, "ExternalEventURLButton", "Border"), 0)
    add("mapIcons", child(UI, "minimapButton", "ring"), 0, nil, nil, nil, true)
    local lib = type(LibStub) == "table" and LibStub("LibDBIcon-1.0", true)
    if lib and lib.GetButtonList and lib.GetMinimapButton then
        for _, name in ipairs(lib:GetButtonList()) do
            local b = lib:GetMinimapButton(name)
            if type(b) == "table" and b.border then add("mapIcons", b.border, angle(b)) end
        end
    end
    for _, parent in ipairs({ _G.Minimap or false, _G.MinimapBackdrop or false, _G.MinimapCluster or false }) do
        for _, b in ipairs(parent and parent.GetChildren and { parent:GetChildren() } or {}) do
            if not (b.IsForbidden and b:IsForbidden()) and b.IsObjectType and b:IsObjectType("Button") and b.GetRegions then
                for _, t in ipairs({ b:GetRegions() }) do
                    if not known[t] and isRing(t) then add("mapIcons", t, angle(b)) end
                end
            end
        end
    end
end

-- A button that came later: when the library says so, and when the mouse comes to the map.
local lookedAt = -9
local function newIcons()
    if ns.Option("mapIcons") == "game" then return end
    local before = #groups.mapIcons
    mapIcons()
    if #groups.mapIcons > before then again() end
end

local function map()
    local back = _G.MinimapBackdrop
    if ring or type(Minimap) ~= "table" or type(back) ~= "table" then return end
    ring = back:CreateTexture(nil, "OVERLAY", nil, 5)
    ring:SetPoint("CENTER", Minimap, "CENTER", 0, 0)
    ring:SetBlendMode("ADD")
    sides = {}
    for i, at in ipairs({ { "TOPLEFT", "TOPRIGHT" }, { "BOTTOMLEFT", "BOTTOMRIGHT" }, { "TOPLEFT", "BOTTOMLEFT" }, { "TOPRIGHT", "BOTTOMRIGHT" } }) do
        local t = back:CreateTexture(nil, "OVERLAY", nil, 5)
        t:SetTexture(ns.Theme.texture.flat)
        for _, point in ipairs(at) do t:SetPoint(point, Minimap, point, 0, 0) end
        if i < 3 then t:SetHeight(EDGE) else t:SetWidth(EDGE) end
        sides[i] = t
    end
end

-- Round, as the game has it, or a square.
local function shape()
    if not ring then return end
    local want = ns.Option("mapShape") == "square"
    if want or square then Minimap:SetMaskTexture(want and SQUARE or ROUND) end
    if want and not GetMinimapShape then                    -- what other addons ask before they place their buttons
        function GetMinimapShape() return square and "SQUARE" or "ROUND" end
    end
    local turned = square ~= nil and square ~= want or square == nil and want
    square = want
    for _, t in ipairs({ _G.MinimapCompassTexture, _G.MinimapCompassTextureUnderlay }) do
        if region(t) then t:SetAlpha(want and 0 or 1) end
    end
    local size = Minimap:GetWidth() * 1.28
    ring:SetSize(size, size)
    ring:SetTexture(ART .. (flat(ns.Option("hudMap")) and "ring.tga" or "ring-rainbow.tga"))
    if not turned then return end
    UI.ShowMinimapButton()
    local lib = type(LibStub) == "table" and LibStub("LibDBIcon-1.0", true)
    if lib and lib.GetButtonList and lib.Refresh then
        for _, name in ipairs(lib:GetButtonList()) do pcall(lib.Refresh, lib, name) end
    end
end

function Hud.Square() return square == true end

local hooked
local function hooks()
    if hooked then return end
    hooked = true
    if type(LoadMicroButtonTextures) == "function" then hooksecurefunc("LoadMicroButtonTextures", function() only("hudMenu") end) end
    for _, bar in ipairs({ _G.MainActionBar or false, _G.BagsBar or false }) do
        hook(bar, "UpdateDividers", function()
            if ns.Option("hudTrim") ~= "game" then ns.Guarded("menu, bags and map", posts, bar) end
            only("hudTrim")
        end)
    end
    hook(_G.MinimapCluster, "UpdateMinimapConfig", function() ns.Guarded("menu, bags and map", shape) end)
    if type(Minimap) == "table" then Minimap:HookScript("OnSizeChanged", function() ns.Guarded("menu, bags and map", shape) end) end
    local lib = type(LibStub) == "table" and LibStub("LibDBIcon-1.0", true)
    if lib and lib.RegisterCallback then
        lib.RegisterCallback(Hud, "LibDBIcon_IconCreated", function() C_Timer.After(0, function() ns.Guarded("menu, bags and map", newIcons) end) end)
    end
    if type(Minimap) == "table" then
        Minimap:HookScript("OnEnter", function()
            local now = GetTime and GetTime() or 0
            if now - lookedAt < 5 then return end
            lookedAt = now
            ns.Guarded("menu, bags and map", newIcons)
        end)
    end
end

-- A setting changed, or the game has made more of them by now.
function Hud.Refresh()
    if ns.Option("hudMenu") ~= "game" then menu() end
    if ns.Option("hudBags") ~= "game" then bags() end
    if ns.Option("hudTrim") ~= "game" then trim() end
    if ns.Option("hudMap") ~= "game" then mapRing() end
    if ns.Option("mapTrim") ~= "game" then mapTrim() end
    if ns.Option("mapIcons") ~= "game" then mapIcons() end
    if ns.Option("chatColour") ~= "game" then chat() end
    if ns.Option("trackColour") ~= "game" then UI.FrameLook.Headings(add) end
    if ns.Option("unitColour") ~= "game" then UI.UnitLook.Metal(add) end
    UI.ChatLook.Refresh()
    UI.FrameLook.Refresh()
    UI.ButtonLook.Refresh()
    map()
    hooks()
    shape()
    effect.broken = nil
    effect:Update()
end

-- Something whose colours move has come to be seen.
function Hud.Wake() if hooked and running() then W.Clock.Start(effect) end end

-- The colours of now again, for something that has changed.
function Hud.Repaint() if hooked then effect:Paint() end end

function Hud.Count(group) return #groups[group] end

W.OnRepaint(function() if hooked then Hud.Refresh() end end)
ns.On("PLAYER_LOGIN", function()
    for _, seconds in ipairs({ 0, 3, 12 }) do C_Timer.After(seconds, function() ns.Guarded("menu, bags and map", Hud.Refresh) end) end
end)
