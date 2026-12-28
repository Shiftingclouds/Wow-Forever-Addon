local ADDON, ns = ...

-- The game's action buttons in another shape, with the thin running edge of Night Sky, a shine and a
-- shade of cooldown that fits (owner's request, 2026-12-28). The buttons are the game's own and stay
-- where they are: only their pictures are changed, never a value of the button, so nothing they do in
-- a fight is touched. The pictures are drawn by tools/fc_tools/bars.py.
local UI, W = ns.UI, ns.Widgets
local Skin = {}
UI.BarSkin = Skin

local ART = "Interface\\AddOns\\ForeverCompendium\\Art\\Bars\\"
local CLAMP = "CLAMPTOBLACKADDITIVE"
local BARS = { "ActionButton", "MultiBarBottomLeftButton", "MultiBarBottomRightButton", "MultiBarRightButton", "MultiBarLeftButton",
    "MultiBar5Button", "MultiBar6Button", "MultiBar7Button" }
local SMALL = { "StanceButton", "PetActionButton" }
local BAGS = { "KeyRingButton", "CharacterReagentBag0Slot", "CharacterBag3Slot", "CharacterBag2Slot", "CharacterBag1Slot", "CharacterBag0Slot",
    "MainMenuBarBackpackButton" }
local ALONG = .09           -- how much further on in the rainbow the next button is
local WIDE = .28            -- how much of the rainbow one edge shows
local FAINT = .35           -- the edge of an empty place
local GROUND, OVER, DOWN, ACTIVE = { .03, .02, .08, .62 }, { 1, 1, 1, .22 }, { 0, 0, 0, .4 }, { 1, .85, .35 }
local SILVER = { .78, .8, .86 }

local dressed = {}          -- button -> its own pictures; in the order of `order`
local order = {}

local function part(button, name)
    local t = button[name]
    return type(t) == "table" and t.SetAlpha and t or nil
end

local function away(t) if t then t:SetAlpha(0) end end

-- One of the button's own pictures (pressed, under the mouse, switched on) as our shape.
local function reshape(t, file, blend, colour)
    if not t then return end
    t:SetTexture(file)
    t:SetTexCoord(0, 1, 0, 1)
    t:ClearAllPoints()
    t:SetAllPoints(t:GetParent())
    t:SetBlendMode(blend)
    W.VertexColor(t, colour)
end

local function called(button, method)
    if type(button[method]) ~= "function" then return nil end
    local ok, t = pcall(button[method], button)
    return ok and t or nil
end

local function dress(button)
    local own = dressed[button]
    if not own then
        own = { button = button, at = #order * ALONG }
        dressed[button] = own
        order[#order + 1] = own
        own.mask = button:CreateMaskTexture()
        own.mask:SetAllPoints(button)
        own.ground = button:CreateTexture(nil, "BACKGROUND", nil, -8)
        own.ground:SetAllPoints(button)
        own.shine = button:CreateTexture(nil, "ARTWORK", nil, 6)
        own.shine:SetAllPoints(button)
        own.shine:SetTexture(ART .. "shine.tga")
        own.shine:SetBlendMode("ADD")
        own.shine:AddMaskTexture(own.mask)
        own.edge = button:CreateTexture(nil, "OVERLAY", nil, 1)
        own.edge:SetAllPoints(button)
        local icon, theirs = part(button, "icon"), button.IconMask or button.SquareMask        -- the game's own, a square with round corners
        if icon and theirs and icon.RemoveMaskTexture then pcall(icon.RemoveMaskTexture, icon, theirs) end
        for _, name in ipairs({ "icon", "Flash" }) do
            local t = part(button, name)
            if t and t.AddMaskTexture then t:AddMaskTexture(own.mask) end
        end
        -- the game puts its own pictures back when a bar changes its look
        for _, method in ipairs({ "UpdateButtonArt", "UpdateTextures" }) do
            if type(hooksecurefunc) == "function" and type(button[method]) == "function" then
                hooksecurefunc(button, method, function() ns.Guarded("action bars", Skin.Again, button) end)
            end
        end
    end
    local shape = ns.Option("barShape")
    local fill, line = ART .. shape .. "-fill.tga", ART .. shape .. "-" .. ns.Option("barEdge") .. ".tga"
    own.mask:SetTexture(fill, CLAMP, CLAMP)
    own.ground:SetTexture(fill)
    W.VertexColor(own.ground, GROUND)
    own.edge:SetTexture(line)
    own.shine:SetShown(ns.Option("barShine"))
    own.edge:SetAlpha(ns.Option("barGlow"))
    away(called(button, "GetNormalTexture"))
    away(part(button, "SlotArt"))
    away(part(button, "SlotBackground"))
    reshape(called(button, "GetHighlightTexture"), fill, "ADD", OVER)
    reshape(called(button, "GetPushedTexture"), fill, "BLEND", DOWN)
    reshape(called(button, "GetCheckedTexture"), ART .. shape .. "-bold.tga", "ADD", ACTIVE)
    reshape(part(button, "SlotHighlightTexture"), ART .. shape .. "-bold.tga", "ADD", ACTIVE)       -- a bag that is open
    away(part(button, "IconBorder"))
    -- the mark of something worn: the game shows, hides and colours it
    local worn = part(button, "Border")
    if worn and worn.SetTexture then
        worn:SetTexture(ART .. shape .. "-bold.tga")
        worn:ClearAllPoints()
        worn:SetAllPoints(button)
    end
    for _, name in ipairs({ "cooldown", "chargeCooldown", "lossOfControlCooldown" }) do
        local c = button[name]
        if type(c) == "table" and c.SetSwipeTexture then
            if not own[name] then                        -- a frame, so it is placed once and never in a fight
                own[name] = true
                c:ClearAllPoints()
                c:SetAllPoints(button)
            end
            c:SetSwipeTexture(fill)
            if name ~= "lossOfControlCooldown" then c:SetSwipeColor(0, 0, 0, name == "cooldown" and .72 or 0) end
            if c.SetUseCircularEdge then c:SetUseCircularEdge(true) end
        end
    end
end

function Skin.Again(button)
    if Skin.on and dressed[button] then dress(button) end
end

-- The colours of the edge --------------------------------------------------------------------------------

local effect = { thin = true, phase = 0 }

local function starry() return ns.Themes[ns.Theme.current].sky == true end

local function classColour()
    local class = ns.Game.Class()
    local c = type(RAID_CLASS_COLORS) == "table" and class and RAID_CLASS_COLORS[class]
    return c and { c.r, c.g, c.b } or SILVER
end

function effect:Paint()
    local how = ns.Option("barColour")
    local flat = how == "class" and classColour() or how == "silver" and SILVER or nil
    local faint = flat and { flat[1], flat[2], flat[3], FAINT }
    for _, own in ipairs(order) do
        if own.button:IsVisible() then
            local icon = part(own.button, "icon")
            local empty = icon and not icon:IsShown()
            if flat then W.VertexColor(own.edge, empty and faint or flat)
            elseif not starry() then W.VertexColor(own.edge, "accent")
            else
                local from = own.at - self.phase
                W.Gradient(own.edge, "edge", from, from + WIDE, empty and FAINT or 1)
            end
        end
    end
end

function effect:Step(seconds)
    self.phase = (self.phase + seconds * ns.Theme.motion.thin / ns.Theme.motion.lap) % 1
    self:Paint()
end

function effect:Update()
    if not Skin.on then return end
    self:Paint()
    if #order > 0 and starry() and ns.Option("barColour") == "rainbow" then W.Clock.Start(self) else W.Clock.Stop(self) end
end

function effect:Still() if Skin.on then self:Paint() end end
W.OnRepaint(function() if Skin.on then effect:Update() end end)

-- A setting changed. The game's own pictures come back with /reload: they are never kept by us.
function Skin.Refresh()
    if not ns.Option("barLook") then
        if Skin.on then
            Skin.on = false
            W.Clock.Stop(effect)
            ns.Print("Type /reload to get the game's own buttons back.")
        end
        return
    end
    Skin.on = true
    for _, list in ipairs({ BARS, ns.Option("barSmall") and SMALL or {} }) do
        for _, name in ipairs(list) do
            for i = 1, 12 do
                local button = _G[name .. i]
                if type(button) == "table" and button.CreateMaskTexture then dress(button) end
            end
        end
    end
    if ns.Option("barBags") then
        for _, name in ipairs(BAGS) do
            local button = _G[name]
            if type(button) == "table" and button.CreateMaskTexture then dress(button) end
        end
    end
    effect.broken = nil
    effect:Update()
end

function Skin.Mask(button) return Skin.on and dressed[button] and dressed[button].mask or nil end

function Skin.Count() return #order end

ns.On("PLAYER_LOGIN", function() C_Timer.After(0, function() ns.Guarded("action bars", Skin.Refresh) end) end)
-- without the running rainbow the edges are painted when what is on the bars changes
for _, event in ipairs({ "ACTIONBAR_SLOT_CHANGED", "ACTIONBAR_PAGE_CHANGED", "UPDATE_SHAPESHIFT_FORM", "PLAYER_ENTERING_WORLD" }) do
    local waiting
    ns.On(event, function()
        if waiting or not Skin.on then return end
        waiting = true
        C_Timer.After(.2, function()
            waiting = nil
            if Skin.on then ns.Guarded("action bars", effect.Paint, effect) end
        end)
    end)
end
