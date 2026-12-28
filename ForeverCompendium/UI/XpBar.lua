local ADDON, ns = ...

-- The game's experience bar in a running rainbow, or in the nebula of the cast bar (owner's wish,
-- 2026-12-28). The bar is the game's own and keeps its place, its frame, its numbers and the mark for
-- rested: our pictures only lie on the filled part, so there is nothing to put back when it is off.
local UI, W = ns.UI, ns.Widgets
local Xp = {}
UI.XpBar = Xp

local ART = "Interface\\AddOns\\ForeverCompendium\\Art\\"
local LAP = 1 / 8                       -- one rainbow of the eight on the strip
local HOME = { "MainStatusTrackingBarContainer", "SecondaryStatusTrackingBarContainer" }

local dressed = {}                      -- the game's status bar -> our pictures on it
local on

local function dress(bar)
    if dressed[bar] then return end
    local fill = bar:GetStatusBarTexture()
    if not fill then return end
    local place, sub = fill:GetDrawLayer()
    place, sub = place or "ARTWORK", math.min((sub or 0) + 1, 5)
    local function on_it(file, blend, alpha, more)
        local t = bar:CreateTexture(nil, place, nil, sub + more)
        t:SetTexture(file, "REPEAT", "CLAMP")
        t:SetAllPoints(fill)                            -- as long as the fill, whatever the game does with it
        t:SetBlendMode(blend)
        t:SetAlpha(alpha)
        return t
    end
    local own = { colours = on_it(ART .. "Night\\rainbow.tga", "BLEND", 1, 0), dust = on_it(ART .. "Cast\\dust.tga", "ADD", .55, 1) }
    own.star = bar:CreateTexture(nil, "OVERLAY", nil, 6)
    own.star:SetTexture(ART .. "Cast\\head.tga")
    own.star:SetBlendMode("ADD")
    own.star:SetPoint("CENTER", fill, "RIGHT", 0, 0)
    dressed[bar] = own
end

-- The experience bar is the one of the game's tracking bars that knows about rest.
local function find()
    for _, name in ipairs(HOME) do
        local home = _G[name]
        if type(home) == "table" and type(home.bars) == "table" then
            for _, bar in pairs(home.bars) do
                if type(bar) == "table" and (bar.ExhaustionLevelFillBar or bar.ExhaustionTick) and bar.StatusBar then dress(bar.StatusBar) end
            end
        end
    end
    local old = _G.MainMenuExpBar                       -- where the game has the older one
    if type(old) == "table" and old.GetStatusBarTexture then dress(old) end
end

local effect = { thin = true, phase = 0, near = 0, age = 0 }

function effect:Paint()
    local nebula = ns.Option("xpLook") == "nebula"
    for bar, own in pairs(dressed) do
        if bar:IsVisible() then
            if nebula then own.colours:SetTexCoord(self.near, self.near + 1, .2, .6)
            else own.colours:SetTexCoord((1 - self.phase) * LAP, (2 - self.phase) * LAP, 0, 1) end
            own.dust:SetTexCoord(self.near, self.near + 1, .2, .5)
            local size = bar:GetHeight() * (2 + .5 * math.sin(self.age * 3))
            own.star:SetSize(size, size)
        end
    end
end

function effect:Step(seconds)
    seconds = seconds * ns.Option("speed")
    self.phase, self.near, self.age = (self.phase + seconds * .12) % 1, (self.near + seconds * .02) % 1, self.age + seconds
    self:Paint()
end

function effect:Still() if on then self:Paint() end end
function effect:Update() if on then self:Paint() end end

-- A setting changed, or the game may have made its bars by now.
function Xp.Refresh()
    on = ns.Option("xpLook") ~= "game"
    if on then find() end
    local file = ns.Option("xpLook") == "nebula" and "Cast\\nebula.tga" or "Night\\rainbow.tga"
    for _, own in pairs(dressed) do
        own.colours:SetTexture(ART .. file, "REPEAT", "CLAMP")
        local glow = ns.Option("xpGlow")
        own.colours:SetAlpha(glow)
        own.dust:SetAlpha(.55 * glow)
        own.star:SetAlpha(glow)
        for _, t in pairs(own) do t:SetShown(on) end
    end
    if on and next(dressed) then
        effect:Paint()
        W.Clock.Start(effect)
    else W.Clock.Stop(effect) end
end

function Xp.Count()
    local n = 0
    for _ in pairs(dressed) do n = n + 1 end
    return n
end

W.OnRepaint(function() if on then Xp.Refresh() end end)
ns.On("PLAYER_LOGIN", function()
    for _, seconds in ipairs({ 0, 3 }) do C_Timer.After(seconds, function() ns.Guarded("experience bar", Xp.Refresh) end) end
end)
