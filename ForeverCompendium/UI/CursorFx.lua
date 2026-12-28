local ADDON, ns = ...

-- A thin ribbon that follows the mouse, in many kinds. First built 2026-12-28 as glowing puffs; the owner
-- found those too bright and thick, flickering, and full of gaps when the mouse went fast. So now it is
-- one unbroken line through every place the mouse was, its colours run into each other, and nothing
-- blinks. The mouse itself is the game's; the pictures lie under it and never catch a click. They are
-- drawn by tools/fc_tools/cursor.py.
local UI, W = ns.UI, ns.Widgets
local Fx = {}
UI.CursorFx = Fx

local ART = "Interface\\AddOns\\ForeverCompendium\\Art\\Cursor\\"
local PIECES = 40                       -- a ribbon of full length is made of so many straight pieces
local REACH, LAST = 460, .42            -- its greatest length, and the seconds until a place is forgotten
local PERIOD = 300                      -- the way in which the colours come round once
local MOST, PER_FRAME = 60, 6           -- small things in the air, and new ones in one frame

local function c(r, g, b) return { r, g, b } end
local RAINBOW = { c(1, .42, .5), c(1, .68, .38), c(.98, .9, .48), c(.48, .9, .58), c(.42, .76, 1), c(.6, .5, 1), c(.94, .5, .92) }
local WHITE, PINK, ROSE, VIOLET, LILAC, BLUE, SKY, ICE = c(1, 1, 1), c(1, .55, .85), c(1, .35, .55), c(.6, .35, 1), c(.82, .65, 1), c(.35, .5, 1), c(.5, .8, 1), c(.8, .95, 1)
local GOLD, CREAM, AMBER, RED, TEAL, MINT, LIME = c(1, .8, .3), c(1, .95, .75), c(1, .55, .15), c(1, .22, .08), c(.2, .95, .8), c(.45, 1, .65), c(.75, 1, .35)
local GREY, PLUM, BLUSH, FERN = c(.75, .8, .9), c(.3, .12, .5), c(1, .75, .86), c(.35, .8, .35)

-- A kind: strands, each { colours, width, strength, wave (how far it swings out), turn (where in the swing
-- it begins), long (the way of one swing) }; sign: a symbol of its own round the mouse, besides the light; fade: the colours go from the mouse to the end, instead of
-- staying where they were laid; jag: it jumps from side to side. light: the colour that a light under the
-- mouse takes from it. small: what drifts off it now and then, each pic, tints, every (pixels of way for one), life and
-- size (from, to), out, up, fall, sway, spin, flat (drawn over, not lit).
local KINDS = {
    rainbow = { light = LILAC, { RAINBOW, 3.6, 1 }, small = { { pic = "sparkle", tints = { WHITE }, every = 90, life = { .4, .8 }, size = { 7, 12 }, out = 14 } } },
    aurora = { light = MINT, { { TEAL, MINT, VIOLET }, 20, .17 }, { { TEAL, MINT, SKY }, 2.4, .9, 6, 0, 190 }, { { MINT, TEAL, LILAC }, 2, .75, 8, 2.1, 240 }, { { VIOLET, PINK, TEAL }, 2, .7, 7, 4.2, 210 } },
    galaxy = { light = VIOLET, { { VIOLET, BLUE, PINK }, 18, .2 }, { { VIOLET, BLUE, PINK }, 3, 1 }, { { PINK, LILAC, BLUE }, 1.6, .7, 6, 0, 170 },
        small = { { pic = "sparkle", tints = { WHITE, CREAM, SKY }, every = 24, life = { .7, 1.3 }, size = { 5, 11 }, out = 8 } } },
    comet = { light = PINK, { { VIOLET, PINK }, 12, .16 }, { { BLUSH, PINK, c(.95, .42, .95), VIOLET, VIOLET }, 4.4, 1, fade = true }, small = { { pic = "sparkle", tints = { BLUSH, PINK, LILAC }, every = 60, life = { .4, .8 }, size = { 6, 11 }, out = 22 } } },
    stars = { light = CREAM, { { CREAM, GOLD }, 1.8, .7 }, small = { { pic = "star", tints = { GOLD, CREAM, PINK, SKY, LILAC }, every = 44, life = { .7, 1.1 }, size = { 8, 14 }, out = 20, fall = 40, spin = .3 } } },
    sparkles = { light = WHITE, { { WHITE, PINK, SKY }, 1.5, .6 }, small = { { pic = "sparkle", tints = { WHITE, CREAM, PINK, SKY }, every = 18, life = { .5, 1 }, size = { 6, 15 }, out = 16, fall = 14 } } },
    gold = { light = GOLD, { { GOLD, CREAM, AMBER }, 2, .85, 3, 0, 130 }, { { CREAM, GOLD }, 1.5, .7, 3, 3.14, 130 }, small = { { pic = "sparkle", tints = { GOLD, CREAM }, every = 30, life = { .5, 1 }, size = { 5, 11 }, out = 10, fall = 55 } } },
    purple = { light = VIOLET, { { VIOLET, LILAC }, 2.6, .95, 3, 0, 180 }, { { LILAC, PINK, VIOLET }, 1.8, .75, 4, 3.14, 180 } },
    mist = { light = GREY, { { GREY, SKY, LILAC }, 13, .16 }, { { ICE, GREY }, 6, .16, 3, 1, 260 } },
    fire = { light = AMBER, { { CREAM, GOLD, AMBER, RED, RED }, 3.4, 1, fade = true }, { { GOLD, AMBER, RED }, 1.8, .7, 4, 1, 90, fade = true },
        small = { { pic = "soft", tints = { GOLD, AMBER }, every = 32, life = { .5, .9 }, size = { 3, 5 }, up = 45, out = 14, sway = 6 } } },
    frost = { light = SKY, { { ICE, SKY, WHITE }, 2.2, .9 }, { { SKY, BLUE, ICE }, 1.5, .6, 4, 0, 150 }, small = { { pic = "flake", tints = { WHITE, ICE, SKY }, every = 48, life = { .8, 1.4 }, size = { 8, 14 }, out = 8, up = -20, sway = 8, spin = .12 } } },
    arcane = { light = VIOLET, sign = "rune", { { VIOLET, BLUE }, 2, .9, 5, 0, 110 }, { { PINK, LILAC }, 2, .8, 5, 2.09, 110 }, { { BLUE, SKY }, 1.6, .75, 5, 4.19, 110 } },
    storm = { light = SKY, { { WHITE, SKY, LILAC }, 1.8, 1, 5, jag = true }, { { SKY, BLUE }, 1.4, .6, 8, jag = true } },
    shadow = { light = PLUM, { { PLUM }, 9, .4 }, { { VIOLET, PLUM, PINK }, 1.8, .85, 3, 0, 170 } },
    hearts = { light = PINK, { { PINK, ROSE, LILAC }, 1.8, .75 }, small = { { pic = "heart", tints = { ROSE, PINK, LILAC }, every = 48, life = { .8, 1.3 }, size = { 8, 14 }, out = 8, up = 28, sway = 6, flat = true } } },
    bubbles = { light = SKY, { { SKY, ICE, MINT }, 1.6, .55 }, small = { { pic = "bubble", tints = { ICE, SKY, PINK, MINT }, every = 40, life = { .9, 1.6 }, size = { 7, 17 }, out = 8, up = 26, sway = 8 } } },
    blossom = { light = PINK, { { PINK, BLUSH }, 1.7, .65, 3, 0, 220 }, small = { { pic = "petal", tints = { BLUSH, PINK, WHITE }, every = 42, life = { 1, 1.7 }, size = { 8, 13 }, out = 12, up = -24, sway = 14, spin = .3, flat = true } } },
    nature = { light = MINT, { { MINT, LIME, FERN }, 1.8, .8, 3, 0, 160 }, { { FERN, MINT }, 1.4, .7, 3, 3.14, 160 }, small = { { pic = "leaf", tints = { MINT, LIME, FERN }, every = 52, life = { .9, 1.5 }, size = { 8, 14 }, out = 12, up = -18, sway = 13, spin = .25, flat = true } } },
}
Fx.KINDS = KINDS
local NONE = { light = LILAC }

-- The light under the mouse: its size, how much stronger than the soft one, and whether it turns
local SHAPES = { soft = { 46, .7 }, ring = { 40, 1 }, rings = { 48, 1, turn = true }, sparkle = { 54, .9, turn = true }, rune = { 52, 1, turn = true },
    flower = { 50, .8, turn = true }, heart = { 50, .7 }, moon = { 46, .9 } }
local TINTS = { purple = VIOLET, pink = PINK, red = c(1, .25, .3), blue = BLUE, ice = ICE, green = MINT, gold = GOLD, white = WHITE }
local LAP, REST, SOFTLY = 14, .5, 3     -- seconds for all the rainbow; at rest until it goes; how fast it comes and goes

local frame, light, sign
local SIGN = 52
local lines = {}                        -- strand -> its pieces
local pool, live = {}, {}               -- small things at rest; those in the air
local kind, chance                      -- the kind now; the one drawn by lot for this login
local down, clock = false, 0
local glow = 0                          -- how strong the ribbon is now: it comes and goes slowly

-- Where the mouse was, the newest last: place, time, and the way until there.
local X, Y, T, D, count = {}, {}, {}, {}, 0

local function forget() count = 0 end

local function record(x, y)
    if count > 0 then
        local dx, dy = x - X[count], y - Y[count]
        local way = math.sqrt(dx * dx + dy * dy)
        if way < .5 then return 0 end
        if clock - T[count] > .03 then          -- it rested here: the place is as new as the way that starts now
            count = count + 1
            X[count], Y[count], T[count], D[count] = X[count - 1], Y[count - 1], clock - .016, D[count - 1]
        end
        count = count + 1
        X[count], Y[count], T[count], D[count] = x, y, clock, D[count - 1] + way
        return way
    end
    count = 1
    X[1], Y[1], T[1], D[1] = x, y, clock, D[1] or 0
    return 0
end

-- Drops what is too old or too far back; one place beyond the end stays, so the end moves smoothly.
local function trim(long)
    local first = 1
    while first < count and (clock - T[first + 1] > LAST * long or D[count] - D[first + 1] > REACH * long) do first = first + 1 end
    if first == 1 then return end
    for i = first, count do
        local to = i - first + 1
        X[to], Y[to], T[to], D[to] = X[i], Y[i], T[i], D[i]
    end
    count = count - first + 1
end

-- The place at a way `d`, on a smooth curve through the recorded ones, and which way it runs there.
local function direction(i)
    local a, b = math.max(1, i - 1), math.min(count, i + 1)
    local way = D[b] - D[a]
    if way <= 0 then return 0, 0 end
    return (X[b] - X[a]) / way, (Y[b] - Y[a]) / way
end

local function place(d, from)
    local i = from
    while i > 1 and D[i] > d do i = i - 1 end
    if i >= count then i = count - 1 end
    local way = D[i + 1] - D[i]
    local u = way > 0 and math.max(0, math.min(1, (d - D[i]) / way)) or 0
    local ax, ay = direction(i)
    local bx, by = direction(i + 1)
    local u2, u3 = u * u, u * u * u
    local p, q, r, s = 2 * u3 - 3 * u2 + 1, (u3 - 2 * u2 + u) * way, 3 * u2 - 2 * u3, (u3 - u2) * way
    return p * X[i] + q * ax + r * X[i + 1] + s * bx, p * Y[i] + q * ay + r * Y[i + 1] + s * by,
        ax + (bx - ax) * u, ay + (by - ay) * u, i + 1
end

-- The colour at `at` (0 to 1) of a row of them, blended; round: the last runs into the first again.
local function blend(into, row, at, round)
    local n = #row
    local k = round and at % 1 * n or math.min(at, .9999) * (n - 1)
    local i = math.floor(k)
    local a, b, f = row[i + 1], row[(i + 1) % n + 1], k - i
    for j = 1, 3 do into[j] = a[j] + (b[j] - a[j]) * f end
end

local function piece(s, i)
    lines[s] = lines[s] or {}
    local l = lines[s][i]
    if not l then
        l = { t = frame:CreateLine(nil, "ARTWORK", nil, math.min(s, 6)), colour = { 1, 1, 1, 1 } }
        l.t:SetTexture(ART .. "ribbon.tga")
        l.t:SetBlendMode("BLEND")
        lines[s][i] = l
    end
    return l
end

local function rest(s, from)
    for i = from, #(lines[s] or {}) do lines[s][i].t:Hide() end
end

local NX, NY, ND, NQX, NQY = {}, {}, {}, {}, {}
local function draw(seconds)
    local long, wide, strong = ns.Option("cursorLong"), ns.Option("cursorSize"), ns.Option("cursorSoft")
    trim(long)
    local n, length, step = 0, 0, REACH * long / PIECES
    if count > 1 then
        -- the end: where the mouse was LAST seconds ago, or as far back as the ribbon reaches
        local old = clock - LAST * long
        local tail = D[1]
        if T[1] < old then
            local span = T[2] - T[1]
            tail = D[1] + (D[2] - D[1]) * (span > 0 and math.min(1, (old - T[1]) / span) or 1)
        end
        tail = math.max(tail, D[count] - REACH * long)
        length = D[count] - tail
        -- the joints stay where they were laid, so nothing crawls along the ribbon
        local i, d = count, D[count]
        while length > 1 do
            n = n + 1
            NX[n], NY[n], NQX[n], NQY[n], i = place(d, i)
            ND[n] = d
            if d <= tail then break end
            d = math.max(tail, (math.ceil(d / step - .001) - 1) * step)
        end
    end
    glow = glow + (math.min(1, length / 50) - glow) * math.min(1, seconds * 12)
    local whole = glow * strong
    for s, strand in ipairs(kind) do
        local colours, thick, alpha, wave, turn, swing = unpack(strand)
        local px, py
        for i = 1, n do
            local t = (D[count] - ND[i]) / length
            local x, y = NX[i], NY[i]
            if wave then
                local by
                if strand.jag then by = i == 1 and 0 or ((math.floor(ND[i] / step + .5) * 7919 + s * 31) % 13 / 6 - 1)
                else by = math.sin(ND[i] / swing * 6.2832 + turn) end
                by = by * wave * wide * math.min(1, t * 4)
                x, y = x - NQY[i] * by, y + NQX[i] * by
            end
            if i > 1 then
                local l, mid = piece(s, i - 1), t - (ND[i - 1] - ND[i]) / length / 2
                blend(l.colour, colours, strand.fade and mid or ND[i] / PERIOD, not strand.fade)
                l.colour[4] = alpha * whole * (1 - mid) ^ 1.3
                W.VertexColor(l.t, l.colour)
                l.t:SetThickness(math.max(1.2, thick * wide * (1 - mid) ^ .7))
                l.t:SetStartPoint("BOTTOMLEFT", frame, px, py)
                l.t:SetEndPoint("BOTTOMLEFT", frame, x, y)
                l.t:Show()
            end
            px, py = x, y
        end
        rest(s, math.max(1, n))
    end
    for s = #kind + 1, #lines do rest(s, 1) end
end

-- The small things ----------------------------------------------------------------------------------------

local function between(range) return range[1] + (range[2] - range[1]) * math.random() end

local function throw(e, x, y, hard)
    if #live >= MOST then return end
    local p = table.remove(pool) or { t = frame:CreateTexture(nil, "ARTWORK", nil, 7) }
    local size, way = math.sqrt(ns.Option("cursorSize")), math.random() * 6.2832
    p.e, p.age, p.life, p.x, p.y = e, 0, between(e.life), x, y
    local fast = (e.out or 0) * math.random() + (hard and 30 + 40 * math.random() or 0)
    p.vx, p.vy = fast * math.cos(way), fast * math.sin(way) + (e.up or 0) * (.6 + .8 * math.random())
    p.size, p.sway = between(e.size) * size, math.random() * 6.3
    p.turn, p.spin = e.spin and math.random() * 6.3 or 0, (e.spin or 0) * 6.3 * (math.random() < .5 and -1 or 1)
    p.t:SetTexture(ART .. e.pic .. ".tga")
    p.t:SetBlendMode(e.flat and "BLEND" or "ADD")
    p.t:SetRotation(p.turn)
    W.VertexColor(p.t, e.tints[math.random(#e.tints)])
    live[#live + 1] = p
end

local function move(seconds)
    local strong = ns.Option("cursorSoft")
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
            local size = p.size * (1 - .4 * t)
            p.t:SetSize(size, size)
            p.t:SetPoint("CENTER", frame, "BOTTOMLEFT", p.x + (e.sway or 0) * math.sin(p.sway + p.age * 3), p.y)
            if p.spin ~= 0 then p.t:SetRotation(p.turn + p.spin * p.age) end
            p.t:SetAlpha(strong * math.min(1, t * 5) * math.min(1, (1 - t) * 1.6))
            p.t:Show()
        end
    end
end

-- Now and then one, spread evenly over the way of this frame.
local function feed(way)
    local much = ns.Option("cursorMuch")
    if way <= 0 or much <= 0 or not kind.small then return end
    local ax, ay, bx, by = X[count - 1], Y[count - 1], X[count], Y[count]
    for _, e in ipairs(kind.small) do
        e.due = (e.due or 0) + way * much / e.every
        local n = math.floor(e.due)
        e.due = e.due - n
        n = math.min(n, PER_FRAME)
        for i = 1, n do
            local at = (i - math.random()) / n
            throw(e, ax + (bx - ax) * at, ay + (by - ay) * at)
        end
    end
end

local SPARK = { pic = "sparkle", tints = { WHITE }, life = { .4, .7 }, size = { 6, 11 } }
local function click(x, y)
    local now = IsMouseButtonDown and (IsMouseButtonDown("LeftButton") or IsMouseButtonDown("RightButton")) and true or false
    if now and not down then
        for _ = 1, 7 do throw(kind.small and kind.small[1] or SPARK, x, y, true) end
    end
    down = now
end

local function build()
    frame = CreateFrame("Frame", "ForeverCompendiumCursor", UIParent)
    frame:SetAllPoints(UIParent)
    frame:SetFrameStrata("TOOLTIP")
    light = frame:CreateTexture(nil, "BACKGROUND")
    light:SetBlendMode("ADD")
    sign = frame:CreateTexture(nil, "BACKGROUND", nil, 1)
    sign:SetBlendMode("ADD")
end

-- The symbol of a kind (arcane has one), with a switch, a size and a strength of its own.
local signed = 0
local function mark(seconds, x, y, away)
    local want = kind.sign and ns.Option("cursorSign") and not away
    signed = away and 0 or math.max(0, math.min(1, signed + (want and seconds or -seconds) * 3))
    sign:SetShown(signed > 0)
    if signed <= 0 then return end
    sign:SetPoint("CENTER", frame, "BOTTOMLEFT", x, y)
    sign:SetAlpha(signed * ns.Option("cursorSignSoft"))
    sign:SetRotation(-clock * .3)
end

-- The light: steady, and never on or off at once.
local lit, still, tint = 0, 0, { 1, 1, 1 }
local function shine(seconds, x, y, way, away)
    local name = ns.Option("cursorLight")
    still = way > 0 and 0 or still + seconds
    local want = name ~= "off" and not away and not (ns.Option("cursorWhen") == "move" and still > REST)
    lit = math.max(0, math.min(1, lit + (want and seconds or -seconds) * SOFTLY))
    if name == "off" or away then lit = 0 end               -- the mouse itself is gone then
    light:SetShown(lit > 0)
    if lit <= 0 then return end
    local shape = SHAPES[name]
    light:SetPoint("CENTER", frame, "BOTTOMLEFT", x, y)
    light:SetAlpha(lit * shape[2] * ns.Option("cursorLightSoft"))
    if ns.Option("cursorTint") == "rainbow" then
        blend(tint, RAINBOW, clock / LAP, true)
        W.VertexColor(light, tint)
    end
    light:SetRotation(shape.turn and ns.Option("cursorTurn") and clock * .35 or 0)
end

local function step(_, seconds)
    seconds = math.min(seconds, .1)
    clock = clock + seconds
    local x, y = GetCursorPosition()
    local scale = frame:GetEffectiveScale()
    x, y = x / scale, y / scale
    -- turning the camera hides the mouse, and there is nothing to follow then
    local away = IsMouselooking and IsMouselooking() or ns.Option("cursorCalm") and ns.Game.InCombat()
    local way = 0
    if away then forget() else
        way = record(x, y)
        feed(way)
        if ns.Option("cursorClick") then click(x, y) end
    end
    shine(seconds, x, y, way, away)
    mark(seconds, x, y, away)
    draw(seconds)
    move(seconds)
end

local function stop()
    if not frame then return end
    frame:SetScript("OnUpdate", nil)
    frame:Hide()
    forget()
    for s = 1, #lines do rest(s, 1) end
    for i = #live, 1, -1 do
        live[i].t:Hide()
        pool[#pool + 1] = live[i]
        live[i] = nil
    end
end

-- A setting changed.
function Fx.Refresh()
    local name = ns.Option("cursorFx")
    local shape = SHAPES[ns.Option("cursorLight")]
    if name == "off" and not shape or not GetCursorPosition then return stop() end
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
    kind = KINDS[name] or NONE              -- the light may be on without a ribbon
    if shape then
        local size = shape[1] * ns.Option("cursorLightSize")
        light:SetTexture(ART .. ns.Option("cursorLight") .. ".tga")
        light:SetSize(size, size)
        W.VertexColor(light, TINTS[ns.Option("cursorTint")] or kind.light)
    end
    if kind.sign then
        local size = SIGN * ns.Option("cursorSignSize")
        sign:SetTexture(ART .. kind.sign .. ".tga")
        sign:SetSize(size, size)
        W.VertexColor(sign, kind.light)
    end
    frame:Show()
    frame:SetScript("OnUpdate", function(f, seconds)
        local ok, err = pcall(step, f, seconds)
        if ok then return end
        stop()
        ns.ReportOnce("mouse ribbon|" .. tostring(err), "Forever Compendium: error in the ribbon behind the mouse, so it is off: " .. tostring(err))
    end)
end

function Fx.Live() return #live end

ns.On("PLAYER_LOGIN", function() ns.Guarded("mouse ribbon", Fx.Refresh) end)
