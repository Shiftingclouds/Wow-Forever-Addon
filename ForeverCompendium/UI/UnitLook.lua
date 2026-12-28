local ADDON, ns = ...

-- Your own frame, your target's and the small ones beside them in our look, with colours and effects for the
-- health and mana bars (owner's wish, 2026-12-28: "I want the rainbow asthetic applied to those too"). The
-- frames stay the game's own. How full a bar is may be kept from addons in a fight, so it is never asked:
-- our pictures lie on the game's fill, and what flies over a bar is cut by a mask that hangs on it.
-- The metal is painted by Hud.lua.
local UI, W = ns.UI, ns.Widgets
local Units = {}
UI.UnitLook = Units

local ART = "Interface\\AddOns\\ForeverCompendium\\Art\\"
local CLAMP = "CLAMPTOBLACKADDITIVE"
local LAP = 1 / 8                       -- one rainbow of the eight on the strip
local PLAIN, DARK, GREY = { 1, 1, 1 }, { .04, .02, .1 }, { .6, .6, .66 }
local FRAMES = 8                        -- pictures of a falling star, two beside each other
local FLYERS = 2
local WIDE, HIGH = 124, 16              -- of a bar whose size the game keeps to itself

-- What a bar shows: a picture, how much of it, how fast it runs. tint: it takes one colour.
local LOOKS = {
    rainbow = { "Night\\rainbow.tga", LAP, .1 },
    nebula = { "Cast\\nebula.tga", .5, .03, low = .2, high = .6 },
    class = { "Xp\\light.tga", 1, .08, tint = "class" },
    kind = { "Xp\\light.tga", 1, .08, tint = "kind" },
}
for _, name in ipairs({ "aurora", "fire", "frost", "gold", "purple", "pink", "forest" }) do LOOKS[name] = { "Xp\\" .. name .. ".tga", 1, .06 } end

local LOOK, EFFECT = { health = "healthLook", mana = "manaLook" }, { health = "healthFx", mana = "manaFx" }

local bars, metal = {}, {}              -- the game's bar -> what is ours on it; frames whose metal is known

local function child(t, ...)
    for _, key in ipairs({ ... }) do
        if type(t) ~= "table" then return nil end
        t = t[key]
    end
    return t
end
local function open(value) return not (issecretvalue and issecretvalue(value)) end

-- Whose frames are wanted: "unitPlayer", "unitTarget" (with the target of the target), "unitOthers".
local function wanted(who) return ns.Option(who) end

-- The colour of who it is: the class of a player, how a creature stands to you.
local TINT = {}
function TINT.class(unit)
    local player = UnitIsPlayer and UnitIsPlayer(unit)
    if not open(player) then return GREY end
    if player then
        local _, class = UnitClass(unit)
        local c = open(class) and class and RAID_CLASS_COLORS and RAID_CLASS_COLORS[class]
        return c and { c.r, c.g, c.b } or GREY
    end
    local stands = UnitReaction and UnitReaction(unit, "player")
    local c = open(stands) and stands and FACTION_BAR_COLORS and FACTION_BAR_COLORS[stands]
    return c and { c.r, c.g, c.b } or GREY
end
-- Mana blue, rage red, energy yellow.
function TINT.kind(unit)
    if not UnitPowerType then return GREY end
    local _, token = UnitPowerType(unit)
    local c = open(token) and token and PowerBarColor and PowerBarColor[token]
    return c and c.r and { c.r, c.g, c.b } or GREY
end

local function look(own) return LOOKS[ns.Option(LOOK[own.part])] end

local function tint(own)
    local l = look(own)
    if l then W.VertexColor(own.colours, l.tint and TINT[l.tint](own.unit) or PLAIN) end
    local dead = UnitIsDeadOrGhost and UnitIsDeadOrGhost(own.unit)
    own.dead = open(dead) and dead and true or false
    if own.part == "mana" and UnitPowerMax then           -- a creature without mana has an empty bar
        local most = UnitPowerMax(own.unit)
        if open(most) and most == 0 then own.dead = true end
    end
end

local function make(bar, mask, unit, part, who)
    if type(bar) ~= "table" or bars[bar] or not bar.GetStatusBarTexture then return end
    local fill = bar:GetStatusBarTexture()
    if not fill then return end
    local layer, sub = fill:GetDrawLayer()
    layer, sub = layer or "ARTWORK", math.min((sub or 0) + 1, 3)
    local own = { bar = bar, unit = unit, part = part, who = who, flyers = {} }
    local full = bar:CreateMaskTexture()                  -- as long as the fill, however long that is
    full:SetTexture(ns.Theme.texture.flat, CLAMP, CLAMP)
    full:SetAllPoints(fill)
    local function picture(file, blend, more, cut)
        local t = bar:CreateTexture(nil, layer, nil, sub + more)
        t.ignoreInLayout = true
        t:SetTexture(file, "REPEAT", "REPEAT")
        t:SetBlendMode(blend)
        if type(mask) == "table" then pcall(t.AddMaskTexture, t, mask) end      -- the game's own shape of this bar
        if cut then t:AddMaskTexture(full) end
        t:Hide()
        return t
    end
    own.ground = picture(ns.Theme.texture.flat, "BLEND", 0)
    W.VertexColor(own.ground, DARK)
    own.colours = picture(ART .. "Xp\\light.tga", "BLEND", 1)
    own.ground:SetAllPoints(fill)
    own.colours:SetAllPoints(fill)
    own.dust = picture(ART .. "Cast\\dust.tga", "ADD", 2, true)
    own.dust:SetAllPoints(bar)
    own.band = picture(ART .. "Xp\\shade.tga", "ADD", 2, true)
    for i = 1, FLYERS do own.flyers[i] = { t = picture(ART .. "Cast\\meteor.tga", "ADD", 2, true), wait = .4 + 1.1 * i } end
    own.star = picture(ART .. "Cast\\head.tga", "ADD", 3)
    own.star:SetPoint("CENTER", fill, "RIGHT", 0, 0)
    bars[bar] = own
end

local function target(frame, unit, who)
    local main = child(frame, "TargetFrameContent", "TargetFrameContentMain")
    if main then
        make(child(main, "HealthBarsContainer", "HealthBar"), child(main, "HealthBarsContainer", "HealthBarMask"), unit, "health", who)
        make(main.ManaBar, child(main, "ManaBar", "ManaBarMask"), unit, "mana", who)
        metal[#metal + 1] = { child(frame, "TargetFrameContainer", "FrameTexture"), 0, .35, who }
        metal[#metal + 1] = { main.LevelBackgroundCircle, .3, nil, who }
    end
    local small = child(frame, "totFrame")
    if type(small) == "table" then
        make(small.HealthBar, child(small, "HealthBar", "HealthBarMask"), unit .. "target", "health", who)
        make(small.ManaBar, child(small, "ManaBar", "ManaBarMask"), unit .. "target", "mana", who)
        metal[#metal + 1] = { small.FrameTexture, .4, .25, who }
    end
end

local found
local function find()
    if found then return end
    found = true
    local main, box = child(_G.PlayerFrame, "PlayerFrameContent", "PlayerFrameContentMain"), child(_G.PlayerFrame, "PlayerFrameContainer")
    if main then
        make(child(main, "HealthBarsContainer", "HealthBar"), child(main, "HealthBarsContainer", "HealthBarMask"), "player", "health", "unitPlayer")
        make(child(main, "ManaBarArea", "ManaBar"), child(main, "ManaBarArea", "ManaBar", "ManaBarMask"), "player", "mana", "unitPlayer")
        for _, key in ipairs({ "FrameTexture", "VehicleFrameTexture", "AlternatePowerFrameTexture" }) do metal[#metal + 1] = { child(box, key), 0, .35, "unitPlayer" } end
        metal[#metal + 1] = { main.LevelBackgroundCircle, .3, nil, "unitPlayer" }
        metal[#metal + 1] = { child(_G.PlayerFrame, "PlayerFrameContent", "PlayerFrameContentContextual", "PlayerPortraitCornerIcon"), .1, nil, "unitPlayer" }
    end
    target(_G.TargetFrame, "target", "unitTarget")
    target(_G.FocusFrame, "focus", "unitOthers")
    for i = 1, 5 do target(_G["Boss" .. i .. "TargetFrame"], "boss" .. i, "unitOthers") end
    make(_G.PetFrameHealthBar, _G.PetFrameHealthBarMask, "pet", "health", "unitOthers")
    make(_G.PetFrameManaBar, _G.PetFrameManaBarMask, "pet", "mana", "unitOthers")
    metal[#metal + 1] = { _G.PetFrameTexture, .2, .25, "unitOthers" }
end

-- The metal round them, for Hud.lua. The gold dragon of an elite and the colour behind a name say something
-- about who it is, so they stay.
function Units.Metal(add)
    find()
    for _, m in ipairs(metal) do
        if m[1] then                                      -- not every frame has every part
            local e = add("unitColour", m[1], m[2], m[3])
            if e then e.skip = function() return not wanted(m[4]) end end
        end
    end
end

-- Moving it -------------------------------------------------------------------------------------------------

local effect = { phase = 0, slow = 0, age = 0, asked = 0 }

local function size(bar)
    local w, h = bar:GetWidth(), bar:GetHeight()
    if not open(w) or not open(h) or w <= 0 or h <= 0 then return WIDE, HIGH end
    return w, h
end

local FX = {}
function FX.dust(own, _, w)
    local shown, at = w / 512 * 1.3, effect.slow
    own.dust:SetTexCoord(at, at + shown, .1, .42)
end
-- A band of light that passes, and comes again after a while.
function FX.shimmer(own, _, w, h)
    local at = (effect.age * .32 + own.ahead) % 1.6
    own.band:SetSize(h * 2.4, h * 1.4)
    own.band:SetPoint("CENTER", own.bar, "LEFT", (w + h * 3) * at - h * 1.5, 0)
end
function FX.meteor(own, seconds, w, h)
    for i, f in ipairs(own.flyers) do
        f.wait = f.wait - seconds
        if f.wait <= 0 then
            if not f.x then
                f.x, f.y, f.speed, f.size = 0, h * (math.random() - .5) * .5, w * (.5 + .5 * math.random()), .8 + .5 * math.random()
                f.t:SetSize(h * 3 * f.size, h * .75 * f.size)
            end
            f.x = f.x + f.speed * seconds
            if f.x > w + h * 4 then f.x, f.wait = nil, .6 + 2.4 * math.random()
            else
                f.t:SetPoint("RIGHT", own.bar, "LEFT", f.x, f.y)
                local k = math.floor(effect.age * 18 + i * 3) % FRAMES
                local x, y = k % 2 / 2, math.floor(k / 2) / (FRAMES / 2)
                f.t:SetTexCoord(x, x + .5, y, y + 2 / FRAMES)
            end
        end
        f.t:SetShown(f.x ~= nil and not own.dead)
    end
end

local function draw(own, seconds)
    local l = look(own)
    if not l or not own.on then return end
    local from = (1 - effect.phase * l[3] * 10) % 1       -- the colours run to the right
    if l.low then from = effect.slow end
    own.colours:SetTexCoord(from, from + l[2], l.low or 0, l.high or 1)
    local w, h = size(own.bar)
    local fx = FX[ns.Option(EFFECT[own.part])]
    if fx then fx(own, seconds, w, h) end
    if own.star:IsShown() then
        local wide = h * (1.5 + .3 * math.sin(effect.age * 3))
        own.star:SetSize(wide, wide)
    end
end

function effect:Paint(seconds)
    for bar, own in pairs(bars) do
        if own.on and bar:IsVisible() then draw(own, seconds or 0) end
    end
end

-- What is alive, and what is on it, is looked at twice a second.
local function parts(own)
    local fx, alive = ns.Option(EFFECT[own.part]), own.on and not own.dead
    own.dust:SetShown(alive and fx == "dust")
    own.band:SetShown(alive and fx == "shimmer")
    if not alive or fx ~= "meteor" then
        for _, f in ipairs(own.flyers) do f.t:Hide() end
    end
    own.star:SetShown(alive and ns.Option("unitStar"))
end

function effect:Step(seconds)
    seconds = seconds * ns.Option("speed") * ns.Option("unitSpeed")
    self.phase, self.slow, self.age = (self.phase + seconds * .1) % 10, (self.slow + seconds * .02) % 1, self.age + seconds
    self.asked = self.asked + seconds
    if self.asked > .5 then
        self.asked = 0
        for bar, own in pairs(bars) do
            if own.on and bar:IsVisible() then
                tint(own)
                parts(own)
            end
        end
    end
    self:Paint(seconds)
end
function effect:Still() self:Paint() end
function effect:Update() self:Paint() end

function Units.Refresh()
    local any, ahead = false, 0
    if ns.Option("healthLook") ~= "game" or ns.Option("manaLook") ~= "game" then find() end
    for _, own in pairs(bars) do
        local l = look(own)
        own.on = l ~= nil and wanted(own.who) and true or false
        own.ahead, ahead = own.ahead or ahead, ahead + .23
        any = any or own.on
        own.ground:SetShown(own.on)
        own.colours:SetShown(own.on)
        if own.on then
            own.colours:SetTexture(ART .. l[1], "REPEAT", "CLAMP")
            own.colours:SetAlpha(ns.Option("unitGlow"))
            own.dust:SetAlpha(.8 * ns.Option("unitGlow"))
            own.band:SetAlpha(.28 * ns.Option("unitGlow"))
            own.star:SetAlpha(.8 * ns.Option("unitGlow"))
            tint(own)
        end
        parts(own)
    end
    effect.broken = nil
    effect:Paint()
    if any and ns.Option("unitSpeed") > 0 then W.Clock.Start(effect) else W.Clock.Stop(effect) end
end

function Units.Count()
    local n = 0
    for _, own in pairs(bars) do if own.on then n = n + 1 end end
    return n
end
function Units.Bar(bar) return bars[bar] end

-- Somebody else is in the frame now.
local function changed()
    for _, own in pairs(bars) do
        if own.on then
            tint(own)
            parts(own)
        end
    end
    effect:Paint()
end
W.OnRepaint(function() if next(bars) then Units.Refresh() end end)
ns.On("PLAYER_LOGIN", function()
    for _, seconds in ipairs({ 0, 3 }) do C_Timer.After(seconds, function() ns.Guarded("unit frames", Units.Refresh) end) end
end)
for _, event in ipairs({ "PLAYER_TARGET_CHANGED", "PLAYER_FOCUS_CHANGED", "UNIT_PET", "INSTANCE_ENCOUNTER_ENGAGE_UNIT" }) do
    ns.On(event, function() ns.Guarded("unit frames", changed) end)
end
ns.On("UNIT_DISPLAYPOWER", function(unit)                    -- a druid changes shape
    if unit == "player" or unit == "target" then ns.Guarded("unit frames", changed) end
end)
