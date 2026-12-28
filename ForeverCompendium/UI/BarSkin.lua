local ADDON, ns = ...

-- The game's action buttons in another shape, with the thin running edge of Night Sky, a shine and a
-- shade of cooldown that fits (owner's request, 2026-12-28). The buttons are the game's own and stay
-- where they are: only their pictures are changed, never a value of the button, so nothing they do in
-- a fight is touched. What the game had there is remembered before the first change, and put back the
-- moment the look is switched off. The pictures are drawn by tools/fc_tools/bars.py.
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
local PLAIN, SHADE = "Interface\\Buttons\\WHITE8x8", .64      -- the game's own shade of cooldown: a plain square, this dark

local dressed = {}          -- button -> its own pictures; in the order of `order`
local order = {}

local function part(button, name)
    local t = button[name]
    return type(t) == "table" and t.SetAlpha and t or nil
end

local function places(t)
    local list = {}
    for i = 1, t:GetNumPoints() do list[i] = { t:GetPoint(i) } end
    return list
end

local function place(t, list)
    t:ClearAllPoints()
    for _, p in ipairs(list) do t:SetPoint(p[1], p[2], p[3], p[4], p[5]) end
end

-- One of the game's pictures that only has to go.
local function away(own, t)
    if not t then return end
    if not own.faded[t] then own.faded[t] = t:GetAlpha() end
    t:SetAlpha(0)
end

-- What the game has there now. Ours are files; an atlas is always the game's, also one it set later.
local function keep(own, t)
    local was = own.was[t]
    if not was then
        was = { file = t:GetTexture(), cut = { t:GetTexCoord() }, blend = t:GetBlendMode(), colour = { t:GetVertexColor() },
            wide = t:GetWidth(), high = t:GetHeight(), places = places(t) }
        own.was[t] = was
    end
    was.atlas = t:GetAtlas() or was.atlas
end

local function giveBack(t, was)
    if was.atlas then t:SetAtlas(was.atlas)
    else
        t:SetTexture(was.file)
        t:SetTexCoord(unpack(was.cut))
    end
    t:SetBlendMode(was.blend)
    if was.painted then W.VertexColor(t, was.colour) end
    t:SetSize(was.wide, was.high)
    place(t, was.places)
end

-- One of the button's own pictures (pressed, under the mouse, switched on) as our shape.
local function reshape(own, t, file, blend, colour)
    if not t then return end
    keep(own, t)
    t:SetTexture(file)
    t:SetTexCoord(0, 1, 0, 1)
    t:ClearAllPoints()
    t:SetAllPoints(t:GetParent())
    if not blend then return end
    t:SetBlendMode(blend)
    own.was[t].painted = true
    W.VertexColor(t, colour)
end

local function called(button, method)
    if type(button[method]) ~= "function" then return nil end
    local ok, t = pcall(button[method], button)
    return ok and t or nil
end

local COOLDOWNS = { "cooldown", "chargeCooldown", "lossOfControlCooldown" }

-- The masks: ours in place of the game's own, a square with round corners, or the other way round.
local function mask(own, on)
    local button = own.button
    local icon, theirs = part(button, "icon"), button.IconMask or button.SquareMask
    for _, name in ipairs({ "icon", "Flash" }) do
        local t = part(button, name)
        if t and t.AddMaskTexture then
            if on then t:AddMaskTexture(own.mask) else t:RemoveMaskTexture(own.mask) end
        end
    end
    if not icon or not theirs or not icon.RemoveMaskTexture then return end
    if on then own.unmasked = pcall(icon.RemoveMaskTexture, icon, theirs)
    elseif own.unmasked then pcall(icon.AddMaskTexture, icon, theirs) end
end

local function dress(button)
    local own = dressed[button]
    if not own then
        own = { button = button, at = #order * ALONG, was = {}, faded = {}, placed = {} }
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
        -- the game puts its own pictures back when a bar changes its look
        for _, method in ipairs({ "UpdateButtonArt", "UpdateTextures" }) do
            if type(hooksecurefunc) == "function" and type(button[method]) == "function" then
                hooksecurefunc(button, method, function() ns.Guarded("action bars", Skin.Again, button) end)
            end
        end
    end
    if not own.on then
        own.on = true
        mask(own, true)
        own.ground:Show()
        own.edge:Show()
    end
    local shape = ns.Option("barShape")
    local fill, line = ART .. shape .. "-fill.tga", ART .. shape .. "-" .. ns.Option("barEdge") .. ".tga"
    own.mask:SetTexture(fill, CLAMP, CLAMP)
    own.ground:SetTexture(fill)
    W.VertexColor(own.ground, GROUND)
    own.edge:SetTexture(line)
    own.shine:SetShown(ns.Option("barShine"))
    own.edge:SetAlpha(ns.Option("barGlow"))
    away(own, called(button, "GetNormalTexture"))
    away(own, part(button, "SlotArt"))
    away(own, part(button, "SlotBackground"))
    reshape(own, called(button, "GetHighlightTexture"), fill, "ADD", OVER)
    reshape(own, called(button, "GetPushedTexture"), fill, "BLEND", DOWN)
    reshape(own, called(button, "GetCheckedTexture"), ART .. shape .. "-bold.tga", "ADD", ACTIVE)
    reshape(own, part(button, "SlotHighlightTexture"), ART .. shape .. "-bold.tga", "ADD", ACTIVE)       -- a bag that is open
    away(own, part(button, "IconBorder"))
    -- the mark of something worn: the game shows, hides and colours it
    local worn = part(button, "Border")
    if worn and worn.SetTexture then reshape(own, worn, ART .. shape .. "-bold.tga") end
    for _, name in ipairs(COOLDOWNS) do
        local c = button[name]
        if type(c) == "table" and c.SetSwipeTexture then
            if not own.placed[c] then                    -- a frame, so it is placed once and never in a fight
                own.placed[c] = places(c)
                c:ClearAllPoints()
                c:SetAllPoints(button)
            end
            c:SetSwipeTexture(fill)
            if name ~= "lossOfControlCooldown" then c:SetSwipeColor(0, 0, 0, name == "cooldown" and .72 or 0) end
            if c.SetUseCircularEdge then c:SetUseCircularEdge(true) end
        end
    end
end

-- The button as the game made it. Never in a fight: the cooldown is a frame.
local function undress(own)
    own.on = false
    mask(own, false)
    for _, t in ipairs({ own.ground, own.shine, own.edge }) do t:Hide() end
    for t, was in pairs(own.was) do giveBack(t, was) end
    for t, alpha in pairs(own.faded) do t:SetAlpha(alpha) end
    for c, was in pairs(own.placed) do
        place(c, was)
        c:SetSwipeTexture(PLAIN)
        if c ~= own.button.lossOfControlCooldown then c:SetSwipeColor(0, 0, 0, SHADE) end
        if c.SetUseCircularEdge then c:SetUseCircularEdge(false) end
    end
    own.was, own.faded, own.placed = {}, {}, {}
end

function Skin.Again(button)
    if dressed[button] and dressed[button].on then dress(button) end
end

-- The colours of the edge --------------------------------------------------------------------------------

local effect = { thin = true, phase = 0 }

local function starry() return ns.Themes[ns.Theme.current].sky == true end

local function classColour()
    local class = ns.Game.Class()
    local c = type(RAID_CLASS_COLORS) == "table" and class and RAID_CLASS_COLORS[class]
    return c and { c.r, c.g, c.b } or SILVER
end

Skin.ClassColour = classColour

function effect:Paint()
    local how = ns.Option("barColour")
    local flat = how == "class" and classColour() or how == "silver" and SILVER or nil
    local faint = flat and { flat[1], flat[2], flat[3], FAINT }
    for _, own in ipairs(order) do
        if own.on and own.button:IsVisible() then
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
    if not Skin.on then W.Clock.Stop(self) return end
    self:Paint()
    if #order > 0 and starry() and ns.Option("barColour") == "rainbow" then W.Clock.Start(self) else W.Clock.Stop(self) end
end

function effect:Still() if Skin.on then self:Paint() end end
W.OnRepaint(function() if Skin.on then effect:Update() end end)

-- A setting changed. A button is dressed or undressed only out of a fight; the rest waits for its end.
local waiting

function Skin.Refresh()
    local want, late = {}, false
    local fight = ns.Game.InCombat()
    local function some(name)
        local button = _G[name]
        if type(button) ~= "table" or not button.CreateMaskTexture then return end
        want[button] = true
        if fight and not (dressed[button] and dressed[button].on) then late = true else dress(button) end
    end
    Skin.on = ns.Option("barLook")
    if Skin.on then
        for _, list in ipairs({ BARS, ns.Option("barSmall") and SMALL or {} }) do
            for _, name in ipairs(list) do
                for i = 1, 12 do some(name .. i) end
            end
        end
        if ns.Option("barBags") then
            for _, name in ipairs(BAGS) do some(name) end
        end
    end
    for _, own in ipairs(order) do
        if own.on and not want[own.button] then
            if fight then late = true else undress(own) end
        end
    end
    if late and not waiting then ns.Print("The buttons change when the fight is over.") end
    waiting = late
    effect.broken = nil
    effect:Update()
end

ns.On("PLAYER_REGEN_ENABLED", function()
    if not waiting then return end
    ns.Guarded("action bars", Skin.Refresh)
    UI.Hud.Refresh()                        -- the light on the bags has the shape of the bags
end)

function Skin.Mask(button) return dressed[button] and dressed[button].on and dressed[button].mask or nil end

function Skin.Count()
    local n = 0
    for _, own in ipairs(order) do if own.on then n = n + 1 end end
    return n
end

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
