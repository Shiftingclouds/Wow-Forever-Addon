local ADDON, ns = ...

-- Buff icons, tooltips, the quest list and the bag windows in our look (owner's wish, 2026-12-28). The quest
-- list is Questie's when that is there, by the name its frame has for everybody; the bag windows are
-- Baganator's, through what it offers for looks (Baganator.API.Skins). What they show, how large they are and
-- where they stand stays theirs. Hud.lua moves the colours.
local UI, W = ns.UI, ns.Widgets
local Look = {}
UI.FrameLook = Look

local ART = "Interface\\AddOns\\ForeverCompendium\\Art\\Bars\\"
local ALONG, WIDE = .06, .28            -- from one buff to the next in the rainbow; how much of it one edge shows
local TIPS = { "GameTooltip", "ItemRefTooltip", "ShoppingTooltip1", "ShoppingTooltip2", "ItemRefShoppingTooltip1", "ItemRefShoppingTooltip2",
    "EmbeddedItemTooltip", "SettingsTooltip", "QuickKeybindTooltip", "LibDBIconTooltip", "QuestieTrackerQuestTooltip" }
local HEADS = { "ObjectiveTrackerFrame", "ScenarioObjectiveTracker", "CampaignQuestObjectiveTracker", "QuestObjectiveTracker",
    "AdventureObjectiveTracker", "AchievementObjectiveTracker", "ProfessionsRecipeTracker", "BonusObjectiveTracker", "WorldQuestObjectiveTracker" }
local BACKDROP = { "Center", "TopEdge", "BottomEdge", "LeftEdge", "RightEdge", "TopLeftCorner", "TopRightCorner", "BottomLeftCorner", "BottomRightCorner" }

-- group -> frame -> its panel; the options of a group; whether our look is on it now
local panels = { tip = {}, track = {}, bag = {}, bagTab = {} }
local OPTIONS = {
    tip = { colour = "tipColour", ground = "tipGround", edge = "tipEdge" },
    track = { colour = "trackColour", ground = "trackGround", edge = "trackEdge" },
    bag = { colour = "bagColour", ground = "bagGround", edge = "bagEdge" },
    bagTab = { colour = "bagColour", ground = "bagGround", edge = "bagEdge" },
    btn = { colour = "btnColour", ground = "btnGround", edge = "btnEdge" },         -- ButtonLook.lua
}
local buffs, phase = {}, 0
local flat = function() return nil end                      -- the colour behind a choice; Hud.lua has it

local function on(group) return ns.Option(OPTIONS[group].colour) ~= "game" end

-- Theirs, made unseen as long as ours is on. When they set how strong it is, that is kept for later.
local quiet = {}
local function hush(t, group, want)
    if type(t) ~= "table" or not t.SetAlpha then return end
    if want == nil then want = on(group) end
    local q = quiet[t]
    if not q then
        if not want then return end
        q = { was = t:GetAlpha() }
        quiet[t] = q
        hooksecurefunc(t, "SetAlpha", function(_, alpha)
            if q.mine then return end
            q.was = alpha
            if q.off then q.set(0) end
        end)
        q.set = function(alpha)
            q.mine = true
            t:SetAlpha(alpha)
            q.mine = nil
        end
    end
    q.off = want
    q.set(want and 0 or q.was)
end

Look.Hush, Look.On = hush, on

local function paint(group, p, moving)
    local o = OPTIONS[group]
    p:Paint(phase, flat(ns.Option(o.colour)), ns.Option(o.ground), ns.Option(o.edge), moving)
    if not moving and p.Stars then p:Stars(ns.Option("bagSky")) end
end

-- Tooltips ------------------------------------------------------------------------------------------------

local function tipOn(tip)
    local shown = on("tip") and not tip.IsEmbedded and tip.NineSlice:IsShown()
    local p = panels.tip[tip]
    if not p and not shown then return end
    if not p then
        p = UI.Plate.New(tip, tip, 0, 0)
        panels.tip[tip] = p
        -- an addon that marks a tooltip with a colour of its own (Pawn does for an upgrade) still can
        if tip.NineSlice.SetBorderColor then
            hooksecurefunc(tip.NineSlice, "SetBorderColor", function(_, r, g, b)
                if issecretvalue and issecretvalue(r) then return end
                p.given = r and not (r > .98 and g > .98 and b > .98) and { r, g, b } or nil
                if on("tip") then ns.Guarded("tooltips", paint, "tip", p) end
            end)
        end
    end
    hush(tip.NineSlice, "tip")
    p:Show(shown)
    if shown then paint("tip", p) end
end

local watched = {}
local function watch(tip)
    if type(tip) ~= "table" or watched[tip] or tip.IsForbidden and tip:IsForbidden() or type(tip.NineSlice) ~= "table" or not tip.HookScript then return end
    watched[tip] = true
    tip:HookScript("OnShow", function() ns.Guarded("tooltips", tipOn, tip) end)
    if tip:IsShown() then tipOn(tip) end
end

-- The quest list ------------------------------------------------------------------------------------------

local function tracker()
    local f = _G.Questie_BaseFrame
    if type(f) ~= "table" or not f.CreateTexture then return end
    local p = panels.track[f]
    if not p then
        p = UI.Plate.New(f, f, 0, 0)
        panels.track[f] = p
    end
    for _, key in ipairs(BACKDROP) do hush(f[key], "track") end
    p:Show(on("track"))
end

-- The headings of the game's own list, for who has no Questie, and for what Questie leaves to it.
function Look.Headings(add)
    for i, name in ipairs(HEADS) do
        local header = type(_G[name]) == "table" and _G[name].Header
        if type(header) == "table" then add("trackColour", header.Background, (i - 1) * .08, .5) end
    end
end

-- The bag windows -----------------------------------------------------------------------------------------

local windows = {}                      -- frame -> the words Baganator has for it ("bank", "backpack"), each true
local function window(f, tags)
    if type(f) ~= "table" or not f.CreateTexture then return end
    if not windows[f] then
        windows[f] = {}
        for _, script in ipairs({ "OnShow", "OnHide", "OnSizeChanged" }) do f:HookScript(script, function() UI.SideCards.Moved() end) end
    end
    for _, tag in ipairs(type(tags) == "table" and tags or {}) do windows[f][tag] = true end
    if not on("bag") and not panels.bag[f] then return end
    local p = panels.bag[f]
    if not p then
        p = UI.Plate.New(f, f, 0, 0, true)
        panels.bag[f] = p
        f:HookScript("OnShow", function() if on("bag") then ns.Guarded("bag windows", paint, "bag", p) end end)
        f:HookScript("OnSizeChanged", function() if on("bag") then ns.Guarded("bag windows", p.Stars, p, ns.Option("bagSky")) end end)
    end
    for _, key in ipairs({ "NineSlice", "Bg", "TopTileStreaks" }) do hush(f[key], "bag") end
    p:Show(on("bag"))
    if on("bag") then paint("bag", p) end
end

-- Their tabs: the two below the bank, those of its pages at the side, and those on top of Baganator's own
-- settings. A page has a picture of its own, which stays.
local TABS = {
    TabButton = { "Left", "Middle", "Right", "LeftActive", "MiddleActive", "RightActive", "LeftHighlight", "MiddleHighlight", "RightHighlight",
        box = { 1, 0, -1, 5 } },
    SideTabButton = { "Background", "SelectedTexture", box = { -3, 3, 3, -3 } },
}
TABS.TopTabButton = { box = { 1, -5, -1, 0 }, unpack(TABS.TabButton) }
local tabs, late = {}, nil              -- tab -> what kind it is; one could not be touched in a fight

local function dressTab(b, kind)
    local p, want = panels.bagTab[b], on("bag") and ns.Option("bagTabs")
    if not p then
        if not want then return end
        if InCombatLockdown and InCombatLockdown() and b:IsProtected() then
            late = true
            return
        end
        local side, box = kind == "SideTabButton", TABS[kind].box
        local mark = side and b.SelectedTexture
        p = UI.TabLook.New(b, function()
            if side then return type(mark) == "table" and mark:IsShown() end
            return not b:IsEnabled()                       -- the game's tabs: the open one cannot be pressed
        end, unpack(box))
        panels.bagTab[b] = p
        local function again() if p.on then ns.Guarded("bag windows", paint, "bagTab", p) end end
        for _, script in ipairs({ "OnShow", "OnEnable", "OnDisable" }) do b:HookScript(script, again) end
        if type(mark) == "table" then
            for _, method in ipairs({ "Show", "Hide", "SetShown" }) do hooksecurefunc(mark, method, again) end
        end
    end
    for _, key in ipairs(TABS[kind]) do hush(b[key], "bag", want) end
    p:Show(want)
    if kind ~= "SideTabButton" then UI.ButtonLook.Words(b, p, want) end
    if want then paint("bagTab", p) end
end

local function tab(b, kind)
    if type(b) ~= "table" or not b.CreateTexture then return end
    tabs[b] = kind
    dressTab(b, kind)
end

local function redressTabs()
    late = nil
    for b, kind in pairs(tabs) do dressTab(b, kind) end
end
ns.On("PLAYER_REGEN_ENABLED", function() if late then ns.Guarded("bag windows", redressTabs) end end)

function Look.Windows() return windows end

function Look.HasBags() return type(Baganator) == "table" and type(Baganator.API) == "table" and type(Baganator.API.Skins) == "table" end

-- Buff icons ----------------------------------------------------------------------------------------------

-- Debuffs stay as they are: the colour of their edge says what can take them off.
local function buff(button, i)
    local icon = button.Icon
    if button.isAuraAnchor or type(icon) ~= "table" or not icon.AddMaskTexture then return end
    local own = buffs[button]
    local want = ns.Option("buffColour") ~= "game"
    if not own then
        if not want then return end
        own = { at = (i - 1) * ALONG, icon = icon, mask = button:CreateMaskTexture(), edge = button:CreateTexture(nil, "OVERLAY", nil, 1) }
        own.mask:SetAllPoints(icon)
        own.edge:SetAllPoints(icon)
        buffs[button] = own
    end
    if want ~= (own.on or false) then
        own.on = want
        if want then icon:AddMaskTexture(own.mask) else icon:RemoveMaskTexture(own.mask) end
        if button.TempEnchantBorder then button.TempEnchantBorder:SetAlpha(want and 0 or 1) end
        own.edge:SetShown(want)
    end
    if not want then return end
    local shape = ns.Option("buffShape")
    if shape == "bars" then shape = ns.Option("barLook") and ns.Option("barShape") or "soft" end      -- the game's own are soft squares
    own.mask:SetTexture(ART .. shape .. "-fill.tga", "CLAMPTOBLACKADDITIVE", "CLAMPTOBLACKADDITIVE")
    own.edge:SetTexture(ART .. shape .. "-" .. ns.Option("barEdge") .. ".tga")
    own.edge:SetAlpha(ns.Option("buffGlow"))
end

local function paintBuffs(moving)
    local one = flat(ns.Option("buffColour"))
    if moving and one then return end
    for button, own in pairs(buffs) do
        if own.on and (not moving or button:IsVisible()) then
            if one then W.VertexColor(own.edge, one)
            else W.Gradient(own.edge, "edge", own.at - phase, own.at - phase + WIDE, 1) end
        end
    end
end

-- All of it -----------------------------------------------------------------------------------------------

function Look.Paint(now, colour, moving)
    phase, flat = now, colour
    for group, list in pairs(panels) do
        if on(group) then
            for f, p in pairs(list) do
                if not moving or f:IsVisible() then paint(group, p, moving) end
            end
        end
    end
    if ns.Option("buffColour") ~= "game" then paintBuffs(moving) end
end

-- Is there something whose colours move?
function Look.Moves()
    for group, list in pairs(panels) do
        if next(list) and ns.Option(OPTIONS[group].colour) == "rainbow" then return true end
    end
    return next(buffs) ~= nil and ns.Option("buffColour") == "rainbow"
end

local hooked
local function hooks()
    if hooked then return end
    hooked = true
    -- tooltips made later, and those that change their look
    if type(SharedTooltip_SetBackdropStyle) == "function" then
        hooksecurefunc("SharedTooltip_SetBackdropStyle", function(tip)
            ns.Guarded("tooltips", watch, tip)
            if panels.tip[tip] and tip:IsShown() then ns.Guarded("tooltips", tipOn, tip) end
        end)
    end
    local questie = type(Questie) == "table" and type(Questie.API) == "table" and Questie.API
    if questie and type(questie.RegisterOnReady) == "function" then
        questie.RegisterOnReady(function() ns.Guarded("quest list", UI.Hud.Refresh) end)
    end
end

-- The windows of Baganator there are and those it makes later.
local listening
local function listen()
    if listening or not Look.HasBags() then return end
    listening = true
    Baganator.API.Skins.RegisterListener(function(details)
        if details.regionType == "Button" then ns.Guarded("buttons", UI.ButtonLook.Dress, details.region) end
        if details.regionType == "ButtonFrame" then ns.Guarded("bag windows", window, details.region, details.tags) end
        if TABS[details.regionType] then ns.Guarded("bag windows", tab, details.region, details.regionType) end
    end)
    for _, details in ipairs(Baganator.API.Skins.GetAllFrames()) do
        if details.regionType == "ButtonFrame" then window(details.region, details.tags) end
        if TABS[details.regionType] then tab(details.region, details.regionType) end
    end
end

function Look.Refresh()
    for _, name in ipairs(TIPS) do watch(_G[name]) end
    for tip in pairs(watched) do
        if panels.tip[tip] or tip:IsShown() then tipOn(tip) end
    end
    if on("track") or next(panels.track) then tracker() end
    for f in pairs(windows) do window(f) end
    redressTabs()
    hooks()
    listen()
    local list = type(_G.BuffFrame) == "table" and _G.BuffFrame.auraFrames
    if type(list) == "table" then
        for i, button in ipairs(list) do buff(button, i) end
    end
end
