local ADDON, ns = ...

-- A glow round the mouse with a trail behind it, in many kinds (owner's wish, 2026-12-28). The mouse
-- itself is the game's and stays as it is; the pictures lie under it and never catch a click. They are
-- drawn by tools/fc_tools/cursor.py.
local UI, W = ns.UI, ns.Widgets
local Fx = {}
UI.CursorFx = Fx

local ART = "Interface\\AddOns\\ForeverCompendium\\Art\\Cursor\\"
local MOST = 130                        -- pictures at a time
local PER_FRAME = 10                    -- new ones in one frame, however far the mouse went
local REST = .6                         -- seconds without a move until it counts as resting

local function c(r, g, b) return { r, g, b } end
local RAINBOW = {}
for i = 0, 23 do
    local h = i / 4                     -- once round the colours, a little pale
    local function part(n) local k = (n + h) % 6; return .3 + .7 * math.max(0, math.min(1, k, 4 - k)) end
    RAINBOW[i + 1] = c(part(4), part(2), part(0))
end
local WHITE, PINK, ROSE, VIOLET, LILAC, BLUE, SKY, ICE = c(1, 1, 1), c(1, .55, .85), c(1, .35, .55), c(.6, .3, 1), c(.82, .65, 1), c(.35, .5, 1), c(.5, .8, 1), c(.8, .95, 1)
local GOLD, CREAM, AMBER, RED, TEAL, MINT, LIME = c(1, .8, .3), c(1, .95, .75), c(1, .55, .15), c(1, .22, .08), c(.2, .95, .8), c(.45, 1, .65), c(.75, 1, .35)
local SMOKE, INK, GREY = c(.35, .2, .5), c(.12, .05, .2), c(.75, .8, .9)

-- A kind: halo { colours, size, strength }; ring { picture, size, turns a second, colour, strength };
-- and what comes off the mouse, each
--   pic, tints (one by chance; walk: one after the other), fade (colours it goes through as it ages),
--   every (pixels moved for one), rate (a second, also at rest), life and size (from, to), grow (its
--   size at the end), out (speed in any direction), up (speed upward), fall (pull downward), sway,
--   spin (turns a second), round (how far from the mouse it begins), flat (drawn over, not lit), alpha
local KINDS = {
    rainbow = { halo = { RAINBOW, 70, .4 }, { pic = "soft", tints = RAINBOW, walk = true, every = 6, life = { .85, .95 }, size = { 36, 38 }, grow = .3, alpha = .8 },
        { pic = "sparkle", tints = { WHITE }, every = 40, rate = 2, life = { .4, .8 }, size = { 12, 24 }, out = 25, fall = 30 } },
    aurora = { halo = { { TEAL, MINT, LILAC }, 90, .3 }, { pic = "curtain", tints = { TEAL, MINT, MINT, SKY, VIOLET, PINK }, every = 13, rate = 5, life = { .9, 1.5 }, size = { 46, 84 }, grow = 1.25, up = 14, sway = 9, round = 12, alpha = .55 } },
    stars = { halo = { { CREAM }, 60, .3 }, { pic = "star", tints = { GOLD, CREAM, PINK, SKY, LILAC }, every = 20, rate = 2.5, life = { .7, 1.2 }, size = { 14, 28 }, grow = .3, out = 45, fall = 70, spin = .5 } },
    sparkles = { halo = { { WHITE }, 56, .3 }, { pic = "sparkle", tints = { WHITE, CREAM, PINK, SKY }, every = 7, rate = 12, life = { .45, 1.1 }, size = { 12, 34 }, grow = .1, out = 28, fall = 25, round = 16 } },
    purple = { halo = { { VIOLET, LILAC }, 84, .5 }, { pic = "soft", tints = { VIOLET, VIOLET, LILAC, PINK }, every = 7, rate = 4, life = { .7, 1.1 }, size = { 26, 44 }, grow = .2, out = 8, alpha = .6 },
        { pic = "sparkle", tints = { LILAC, PINK }, every = 30, rate = 3, life = { .5, .9 }, size = { 12, 24 }, out = 30, round = 14 } },
    mist = { halo = { { GREY }, 90, .18 }, { pic = "puff", tints = { GREY, SKY, LILAC }, every = 12, rate = 5, life = { 1.1, 1.9 }, size = { 44, 80 }, grow = 1.7, out = 10, up = 8, sway = 6, spin = .06, round = 10, alpha = .26 } },
    fire = { halo = { { AMBER, GOLD }, 80, .45 }, { pic = "flame", fade = { CREAM, GOLD, AMBER, RED }, every = 8, rate = 24, life = { .35, .65 }, size = { 24, 42 }, grow = .3, up = 75, out = 10, round = 6, alpha = .8 },
        { pic = "soft", tints = { GOLD, AMBER }, every = 24, rate = 5, life = { .6, 1.2 }, size = { 5, 9 }, up = 80, out = 35, sway = 14 } },
    frost = { halo = { { SKY, ICE }, 80, .4 }, { pic = "flake", tints = { WHITE, ICE, SKY }, every = 18, rate = 4, life = { .9, 1.7 }, size = { 13, 28 }, grow = .6, out = 18, up = -28, sway = 12, spin = .25, round = 12 },
        { pic = "puff", tints = { ICE, SKY }, every = 22, rate = 2.5, life = { .8, 1.3 }, size = { 34, 56 }, grow = 1.4, out = 6, alpha = .35 } },
    arcane = { halo = { { VIOLET, PINK }, 74, .4 }, ring = { "rune", 74, .12, LILAC, .7 }, { pic = "sparkle", tints = { PINK, LILAC, BLUE }, every = 14, rate = 7, life = { .5, 1 }, size = { 10, 24 }, grow = .2, out = 22, round = 34 },
        { pic = "soft", tints = { VIOLET, BLUE, PINK }, every = 10, life = { .4, .6 }, size = { 18, 28 }, grow = .2, alpha = .55 } },
    comet = { halo = { { CREAM }, 58, .7 }, { pic = "soft", fade = { WHITE, CREAM, AMBER, ROSE, VIOLET, BLUE }, every = 5, life = { .8, .9 }, size = { 28, 32 }, grow = .08, alpha = .8 },
        { pic = "sparkle", fade = { WHITE, GOLD, ROSE, VIOLET }, every = 16, life = { .4, .9 }, size = { 10, 20 }, out = 40 } },
    galaxy = { halo = { { VIOLET, BLUE, PINK }, 96, .35 }, { pic = "puff", tints = { VIOLET, BLUE, PINK }, every = 14, rate = 4, life = { .9, 1.4 }, size = { 44, 70 }, grow = 1.3, out = 5, spin = .1, alpha = .6 },
        { pic = "sparkle", tints = { WHITE, CREAM, SKY }, every = 10, rate = 8, life = { .4, 1.1 }, size = { 7, 18 }, out = 10, round = 26 } },
    hearts = { halo = { { PINK }, 64, .35 }, { pic = "heart", tints = { ROSE, PINK, c(1, .7, .8), LILAC }, every = 22, rate = 2.5, life = { .8, 1.4 }, size = { 14, 28 }, grow = .7, out = 16, up = 42, sway = 10, flat = true } },
    bubbles = { halo = { { SKY }, 60, .2 }, { pic = "bubble", tints = { ICE, SKY, PINK, MINT, WHITE }, every = 22, rate = 3, life = { 1, 1.9 }, size = { 12, 34 }, grow = 1.15, out = 14, up = 38, sway = 14, round = 8 } },
    blossom = { halo = { { PINK }, 60, .22 }, { pic = "petal", tints = { c(1, .72, .84), c(1, .85, .92), PINK }, every = 18, rate = 3, life = { 1.1, 2 }, size = { 13, 24 }, out = 20, up = -34, sway = 26, spin = .5, flat = true } },
    nature = { halo = { { MINT, LIME }, 66, .28 }, { pic = "leaf", tints = { MINT, LIME, c(.35, .8, .35) }, every = 24, rate = 2, life = { 1, 1.8 }, size = { 14, 26 }, out = 20, up = -26, sway = 24, spin = .4, flat = true },
        { pic = "soft", tints = { LIME, CREAM }, every = 26, rate = 4, life = { .8, 1.6 }, size = { 6, 11 }, out = 14, up = 12, sway = 18, round = 26 } },
    gold = { halo = { { GOLD, CREAM }, 80, .45 }, { pic = "sparkle", tints = { GOLD, CREAM, AMBER }, every = 7, rate = 7, life = { .5, 1.1 }, size = { 9, 24 }, grow = .3, out = 22, fall = 85, round = 6 },
        { pic = "soft", tints = { GOLD }, every = 9, life = { .35, .5 }, size = { 16, 24 }, grow = .2, alpha = .45 } },
    storm = { halo = { { SKY, WHITE }, 78, .4 }, { pic = "bolt", tints = { WHITE, SKY, LILAC }, every = 26, rate = 9, life = { .14, .3 }, size = { 30, 58 }, round = 20, turned = true },
        { pic = "soft", tints = { BLUE, SKY }, every = 9, life = { .3, .5 }, size = { 18, 28 }, grow = .2, alpha = .5 } },
    shadow = { halo = { { VIOLET }, 84, .3 }, { pic = "puff", tints = { INK, SMOKE, INK }, every = 9, rate = 8, life = { .7, 1.2 }, size = { 38, 62 }, grow = 1.4, up = 16, out = 8, spin = .1, flat = true, alpha = .8 },
        { pic = "soft", tints = { VIOLET, PINK }, every = 26, rate = 4, life = { .5, 1 }, size = { 5, 10 }, up = 30, out = 24 } },
}
Fx.KINDS = KINDS

local frame, halo, ring
local pool, live = {}, {}               -- pictures at rest; those in the air
local kind, chance                      -- the kind now; the one drawn by lot for this login
local lastX, lastY, still, down = nil, nil, 0, false
local age, shown = 0, 0                 -- seconds; how much of the halo there is, 0 to 1

local function build()
    frame = CreateFrame("Frame", "ForeverCompendiumCursor", UIParent)
    frame:SetAllPoints(UIParent)
    frame:SetFrameStrata("TOOLTIP")
    halo = frame:CreateTexture(nil, "BACKGROUND")
    halo:SetTexture(ART .. "soft.tga")
    halo:SetBlendMode("ADD")
    ring = frame:CreateTexture(nil, "BORDER")
    ring:SetBlendMode("ADD")
end

local function between(range) return range[1] + (range[2] - range[1]) * math.random() end

-- One new picture at x, y; hard: thrown out by a click.
local function throw(e, x, y, hard)
    if #live >= MOST then return end
    local p = table.remove(pool)
    if not p then p = { t = frame:CreateTexture(nil, "ARTWORK") } end
    local size, way = ns.Option("cursorSize"), math.random() * math.pi * 2
    local round = (e.round or 0) * size * math.sqrt(math.random())
    p.e, p.age, p.life = e, 0, between(e.life)
    p.x, p.y = x + round * math.cos(way), y + round * math.sin(way)
    way = math.random() * math.pi * 2
    local fast = ((e.out or 0) * math.random() + (hard and 70 + 90 * math.random() or 0)) * size
    p.vx, p.vy = fast * math.cos(way), fast * math.sin(way) + (e.up or 0) * size * (.6 + .8 * math.random())
    p.size, p.sway = between(e.size) * size, math.random() * 6.3
    p.turn, p.spin = (e.spin or e.turned) and math.random() * 6.3 or 0, (e.spin or 0) * 6.3 * (math.random() < .5 and -1 or 1)
    e.next = (e.next or 0) + 1
    p.step = nil
    p.t:SetTexture(ART .. e.pic .. ".tga")
    p.t:SetBlendMode(e.flat and "BLEND" or "ADD")
    p.t:SetRotation(p.turn)
    if e.tints then W.VertexColor(p.t, e.tints[e.walk and e.next % #e.tints + 1 or math.random(#e.tints)]) end
    live[#live + 1] = p
end

local function move(seconds)
    for i = #live, 1, -1 do
        local p = live[i]
        local e = p.e
        p.age = p.age + seconds
        local t = p.age / p.life
        if t >= 1 then
            p.t:Hide()
            pool[#pool + 1] = p
            live[i] = live[#live]
            live[#live] = nil
        else
            p.vy = p.vy - (e.fall or 0) * seconds
            p.x, p.y = p.x + p.vx * seconds, p.y + p.vy * seconds
            if e.fade then                                 -- through its colours as it cools
                local step = math.floor(t * #e.fade) + 1
                if step ~= p.step then
                    p.step = step
                    W.VertexColor(p.t, e.fade[step])
                end
            end
            local size = p.size * (1 + ((e.grow or 1) - 1) * t)
            p.t:SetSize(size, size)
            p.t:SetPoint("CENTER", frame, "BOTTOMLEFT", p.x + (e.sway or 0) * math.sin(p.sway + p.age * 3), p.y)
            if p.spin ~= 0 then p.t:SetRotation(p.turn + p.spin * p.age) end
            p.t:SetAlpha((e.alpha or 1) * math.min(1, t * 8) * math.min(1, (1 - t) * 1.8))
            p.t:Show()
        end
    end
end

-- New ones: along the way the mouse went, and by the clock.
local function feed(seconds, x, y)
    local dx, dy = x - (lastX or x), y - (lastY or y)
    local way, much = math.sqrt(dx * dx + dy * dy), ns.Option("cursorMuch")
    local resting = still > REST and ns.Option("cursorWhen") == "move"
    for _, e in ipairs(kind) do
        e.due = (e.due or 0) + way / (e.every / much)
        local n = math.min(math.floor(e.due), PER_FRAME)
        for i = 1, n do
            local at = i / n
            throw(e, lastX + dx * at, lastY + dy * at)
        end
        e.due = e.due >= PER_FRAME and 0 or e.due - n
        if e.rate and not resting then
            e.tick = (e.tick or 0) + seconds * e.rate * much
            if e.tick >= 1 then
                e.tick = e.tick % 1
                throw(e, x, y)
            end
        end
    end
    if ns.Option("cursorClick") then
        local now = IsMouseButtonDown and (IsMouseButtonDown("LeftButton") or IsMouseButtonDown("RightButton")) and true or false
        if now and not down then
            for i = 1, math.floor(14 * much) do throw(kind[i % #kind + 1], x, y, true) end
        end
        down = now
    end
    return way
end

local function step(_, seconds)
    seconds = math.min(seconds, .1)
    age = age + seconds
    local x, y = GetCursorPosition()
    local scale = frame:GetEffectiveScale()
    x, y = x / scale, y / scale
    -- turning the camera hides the mouse, and there is nothing to glow then
    local away = IsMouselooking and IsMouselooking() or ns.Option("cursorWhen") == "calm" and ns.Game.InCombat()
    if away then lastX, lastY = nil, nil else
        local way = feed(seconds, x, y)
        still = way > .5 and 0 or still + seconds
        lastX, lastY = x, y
    end
    local want = not away and ns.Option("cursorGlow") and not (still > REST and ns.Option("cursorWhen") == "move")
    shown = math.max(0, math.min(1, shown + (want and seconds or -seconds) * 5))
    halo:SetShown(shown > 0)
    ring:SetShown(shown > 0 and kind.ring ~= nil)
    if shown > 0 then
        local size, h = ns.Option("cursorSize"), kind.halo
        local wide = h[2] * size * (1 + .08 * math.sin(age * 3))
        halo:SetSize(wide, wide)
        halo:SetPoint("CENTER", frame, "BOTTOMLEFT", x, y)
        halo:SetAlpha(h[3] * shown)
        local tint = h[1][math.floor(age * (#h[1] > 6 and 8 or .8)) % #h[1] + 1]
        if halo.tint ~= tint then
            halo.tint = tint
            W.VertexColor(halo, tint)
        end
        if kind.ring then
            ring:SetSize(kind.ring[2] * size, kind.ring[2] * size)
            ring:SetPoint("CENTER", frame, "BOTTOMLEFT", x, y)
            ring:SetRotation(age * kind.ring[3] * 6.3)
            ring:SetAlpha(kind.ring[5] * shown)
        end
    end
    move(seconds)
end

local function stop()
    if not frame then return end
    frame:SetScript("OnUpdate", nil)
    frame:Hide()
    for i = #live, 1, -1 do
        live[i].t:Hide()
        pool[#pool + 1] = live[i]
        live[i] = nil
    end
end

-- A setting changed.
function Fx.Refresh()
    local name = ns.Option("cursorFx")
    if name == "off" or not GetCursorPosition then return stop() end
    if name == "lot" then
        if not chance then
            local names = {}
            for known in pairs(KINDS) do names[#names + 1] = known end
            table.sort(names)
            chance = names[math.random(#names)]
        end
        name = chance
    end
    if not frame then build() end
    kind = KINDS[name]
    for _, e in ipairs(kind) do e.due, e.tick = 0, 0 end
    halo.tint = nil
    if kind.ring then
        ring:SetTexture(ART .. kind.ring[1] .. ".tga")
        W.VertexColor(ring, kind.ring[4])
    end
    frame:Show()
    frame:SetScript("OnUpdate", function(f, seconds)
        local ok, err = pcall(step, f, seconds)
        if ok then return end
        stop()
        ns.ReportOnce("mouse glow|" .. tostring(err), "Forever Compendium: error in the glow round the mouse, so it is off: " .. tostring(err))
    end)
end

function Fx.Live() return #live end

ns.On("PLAYER_LOGIN", function() ns.Guarded("mouse glow", Fx.Refresh) end)
