local ADDON, ns = ...

-- The game's experience bar in a running rainbow, in the nebula of the cast bar or in other colours, with
-- a star at its end, the rested part and a few words if wanted (owner's wishes, 2026-12-28). The bar is the game's own and keeps its place, its frame, its numbers and the mark for
-- rested: our pictures only lie on the filled part, so there is nothing to put back when it is off.
local UI, W = ns.UI, ns.Widgets
local Xp = {}
UI.XpBar = Xp

local ART = "Interface\\AddOns\\ForeverCompendium\\Art\\"
local LAP = 1 / 8                       -- one rainbow of the eight on the strip
local HOME = { "MainStatusTrackingBarContainer", "SecondaryStatusTrackingBarContainer" }

-- What the filled part shows: a picture, how much of it, and how fast it runs. tint: it takes one colour.
local LOOKS = {
    rainbow = { "Night\\rainbow.tga", LAP, .12 },
    nebula = { "Cast\\nebula.tga", 1, .02, low = .2, high = .6 },
    class = { "Xp\\light.tga", 1, .06, tint = true },
}
for _, name in ipairs({ "aurora", "fire", "frost", "gold", "purple", "pink", "forest" }) do LOOKS[name] = { "Xp\\" .. name .. ".tga", 1, .06 } end
Xp.LOOKS = LOOKS
local PLAIN = { 1, 1, 1 }
local REST = .4                         -- the rested part is so much weaker than the filled one

local dressed = {}                      -- the game's status bar -> our pictures on it
local on

local function dress(bar, home)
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
    if home and home.ExhaustionLevelFillBar then          -- as far as the rested experience reaches; the filled part lies over it
        own.rest = home:CreateTexture(nil, "ARTWORK", nil, 0)
        own.rest:SetAllPoints(home.ExhaustionLevelFillBar)
    end
    own.home = home
    dressed[bar] = own
end

-- The experience bar is the one of the game's tracking bars that knows about rest.
local function find()
    for _, name in ipairs(HOME) do
        local home = _G[name]
        if type(home) == "table" and type(home.bars) == "table" then
            for _, bar in pairs(home.bars) do
                if type(bar) == "table" and (bar.ExhaustionLevelFillBar or bar.ExhaustionTick) and bar.StatusBar then dress(bar.StatusBar, bar) end
            end
        end
    end
    local old = _G.MainMenuExpBar                       -- where the game has the older one
    if type(old) == "table" and old.GetStatusBarTexture then dress(old) end
end

-- The words. The game shows its own numbers under the mouse; ours step aside for them.
local SAY = {
    percent = function(xp, most) return ("%d%%"):format(xp / most * 100) end,
    left = function(xp, most) return ns.Leveling.Number(most - xp) .. " XP to go" end,
    all = function(xp, most, rested)
        local text = ("%d%%  ·  %s to go"):format(xp / most * 100, ns.Leveling.Number(most - xp))
        return rested > 0 and text .. "  ·  rested " .. ns.Leveling.Number(rested) or text
    end,
}

local FITS = .86                        -- letters to the height of the bar: then they stay inside it
local DARK = { .03, .01, .08 }

local function words()
    local say = SAY[ns.Option("xpText")]
    for bar, own in pairs(dressed) do
        local over = own.home and own.home.OverlayFrame
        if over and say and not own.text then
            own.text = W.Text(over, "")
            own.text:SetPoint("CENTER", bar, "CENTER", 0, 0)
            W.TextColor(own.text, PLAIN)
            -- behind them, for the bright parts of the bar; it fades out at both ends
            own.shade = over:CreateTexture(nil, "ARTWORK", nil, 7)
            own.shade:SetTexture(ART .. "Xp\\shade.tga")
            W.VertexColor(own.shade, DARK)
            if type(hooksecurefunc) == "function" and type(own.home.UpdateTextVisibility) == "function" then
                hooksecurefunc(own.home, "UpdateTextVisibility", function() ns.Guarded("experience bar", words) end)
            end
        end
        if own.text then
            local xp, most, rested = ns.Game.Experience()
            local theirs = over.Text and over.Text:IsShown()
            local high = bar:GetHeight()
            W.Font(own.text, "strong", math.max(6, high * FITS * ns.Option("xpTextSize")), "OUTLINE")
            own.text:SetText(say and most > 0 and say(xp, most, rested) or "")
            local seen = say ~= nil and most > 0 and not theirs
            own.text:SetShown(seen)
            own.shade:SetShown(seen and ns.Option("xpShade") > 0)
            own.shade:SetAlpha(ns.Option("xpShade"))
            own.shade:ClearAllPoints()
            own.shade:SetPoint("CENTER", bar, "CENTER", 0, 0)
            own.shade:SetSize(math.min(W.TextWidth(own.text) + 5 * high, bar:GetWidth()), high)
        end
    end
end

local effect = { thin = true, phase = 0, near = 0, age = 0 }

function effect:Paint()
    local look = LOOKS[ns.Option("xpLook")]
    if not look then return end
    local wide, low, high = look[2], look.low or 0, look.high or 1
    local from = look.low and self.near or (1 - self.phase) * wide          -- the colours run to the right
    for bar, own in pairs(dressed) do
        if bar:IsVisible() then
            own.colours:SetTexCoord(from, from + wide, low, high)
            if own.rest then
                own.rest:SetTexCoord(from, from + wide, low, high)
                own.rest:SetShown(ns.Option("xpRest") and own.home.ExhaustionLevelFillBar:IsShown())
            end
            own.dust:SetTexCoord(self.near, self.near + 1, .2, .5)
            local size = bar:GetHeight() * (2 + .5 * math.sin(self.age * 3)) * ns.Option("xpStarSize")
            own.star:SetSize(size, size)
        end
    end
end

function effect:Step(seconds)
    seconds = seconds * ns.Option("speed") * ns.Option("xpSpeed")
    local look = LOOKS[ns.Option("xpLook")]
    self.phase, self.near, self.age = (self.phase + seconds * (look and look[3] or 0)) % 1, (self.near + seconds * .02) % 1, self.age + seconds
    self:Paint()
end

function effect:Still() if on then self:Paint() end end
function effect:Update() if on then self:Paint() end end

-- A setting changed, or the game may have made its bars by now.
function Xp.Refresh()
    local look = LOOKS[ns.Option("xpLook")]
    on = look ~= nil
    if on or SAY[ns.Option("xpText")] then find() end
    local glow = ns.Option("xpGlow")
    for _, own in pairs(dressed) do
        for _, t in ipairs({ own.colours, own.rest }) do
            if look then
                t:SetTexture(ART .. look[1], "REPEAT", "CLAMP")
                W.VertexColor(t, look.tint and UI.BarSkin.ClassColour() or PLAIN)
            end
        end
        own.colours:SetAlpha(glow)
        own.dust:SetAlpha(.55 * glow)
        own.star:SetAlpha(glow)
        own.colours:SetShown(on)
        own.dust:SetShown(on and ns.Option("xpDust"))
        own.star:SetShown(on and ns.Option("xpStar"))
        if own.rest then
            own.rest:SetAlpha(REST * glow)
            own.rest:SetShown(on and ns.Option("xpRest") and own.home.ExhaustionLevelFillBar:IsShown())
        end
    end
    words()
    if on and next(dressed) then
        effect:Paint()
        if ns.Option("xpSpeed") > 0 then W.Clock.Start(effect) else W.Clock.Stop(effect) end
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
for _, event in ipairs({ "PLAYER_XP_UPDATE", "UPDATE_EXHAUSTION", "PLAYER_LEVEL_UP" }) do
    ns.On(event, function()
        if next(dressed) then ns.Guarded("experience bar", Xp.Refresh) end
    end)
end
