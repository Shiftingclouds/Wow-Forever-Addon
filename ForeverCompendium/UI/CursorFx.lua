local ADDON, ns = ...

-- Effects that follow the mouse, in many kinds, each of a material of its own: curtains of light, mist,
-- flames, smoke, petals, a ribbon. First built 2026-12-28; the owner found it flickering, too bright and
-- full of gaps. Then all of them became ribbons, and that was wrong too: "it ruined a lot of the effects
-- ... styles should be distinct. I just want them to flow without stutter". So the materials are back, and
-- what made them stutter is not: the pieces of a cloud lie evenly on the way the mouse went, not at
-- random; how strong one is depends only on how long ago the mouse was there; colours run into each other;
-- and clouds cover each other instead of adding up to white. The mouse itself is the game's; the pictures
-- lie under it and never catch a click. They are drawn by tools/fc_tools/cursor.py.
local UI, W = ns.UI, ns.Widgets
local Fx = {}
UI.CursorFx = Fx

local ART = "Interface\\AddOns\\ForeverCompendium\\Art\\Cursor\\"
local PIECES = 40                       -- a ribbon of full length is made of so many straight pieces
local REACH, LAST = 460, .42            -- its greatest length, and the seconds until a place is forgotten
local PERIOD = 300                      -- the way in which the colours come round once
local MOST, PER_FRAME = 90, 8           -- small things in the air, and new ones in one frame

local function c(r, g, b) return { r, g, b } end
local RAINBOW = { c(1, .42, .5), c(1, .68, .38), c(.98, .9, .48), c(.48, .9, .58), c(.42, .76, 1), c(.6, .5, 1), c(.94, .5, .92) }
local WHITE, PINK, ROSE, VIOLET, LILAC, BLUE, SKY, ICE = c(1, 1, 1), c(1, .55, .85), c(1, .35, .55), c(.6, .35, 1), c(.82, .65, 1), c(.35, .5, 1), c(.5, .8, 1), c(.8, .95, 1)
local GOLD, CREAM, AMBER, RED, TEAL, MINT, LIME = c(1, .8, .3), c(1, .95, .75), c(1, .55, .15), c(1, .22, .08), c(.2, .95, .8), c(.45, 1, .65), c(.75, 1, .35)
local GREY, PLUM, BLUSH, FERN, INK, SMOKE = c(.75, .8, .9), c(.3, .12, .5), c(1, .75, .86), c(.35, .8, .35), c(.1, .04, .18), c(.3, .16, .45)
local ORCHID, FOG = c(.95, .42, .95), c(.9, .94, 1)

-- A kind is made of some of these.
-- cloud: pieces that lie on the way the mouse went, `gap` pixels apart and at most `n`; each stays `life`
--   seconds, goes from its size to `grow` of it, and drifts (up, sway, spin). colours run along the way
--   (once round in `lap` pixels), or with `fade` from new to old. stand: it stands on the way; tall: how
--   much higher than wide; uneven: how much some are
--   higher than others; waver: how much its strength goes up and down, slowly.
-- plume: what rises from the mouse all the time, also at rest: `n` pieces, evenly spread over their life.
-- halo: `n` pieces that stay with the mouse, `round` pixels from it, going round (turn, times a second) or
--   side by side (row, pixels apart).
-- small: what flies off now and then: one in every `every` pixels, and `rate` a second.
-- lines (without a name): strands of colours, width, strength, wave (how far it swings out), turn (where in
--   the swing it begins), long (the way of one swing); jag: from side to side; side: this far beside the way, so that
--   several make one wide band without a seam. last: how much longer than the usual it stays.
-- light: the colour that a light under the mouse takes from it. sign: a symbol round the mouse.
-- lit: it adds light to what is under it; everything else covers it. alpha: how strong.
local KINDS = {
    rainbow = { light = LILAC, last = 1.7, { { c(1, .36, .42) }, 3.4, .7, side = 6 }, { { c(1, .66, .32) }, 3.4, .7, side = 3.6 }, { { c(.98, .9, .42) }, 3.4, .7, side = 1.2 },
        { { c(.42, .9, .55) }, 3.4, .7, side = -1.2 }, { { c(.4, .7, 1) }, 3.4, .7, side = -3.6 }, { { c(.68, .46, 1) }, 3.4, .7, side = -6 }, small = { { pic = "sparkle", tints = { WHITE }, every = 50, rate = .6, life = { .5, .9 }, size = { 8, 16 }, out = 16, fall = 20 } } },
    aurora = { light = MINT, cloud = { { pic = "curtain", colours = { TEAL, MINT, SKY, VIOLET, PINK, VIOLET, SKY }, lap = 520, gap = 8, n = 72, life = 1.6, size = { 34, 50 }, tall = 1.9, uneven = .5, stand = true, sway = 7, grow = 1.15, waver = .3, alpha = .36 } },
        halo = { { pic = "curtain", colours = { TEAL, MINT, SKY, VIOLET, PINK, VIOLET, SKY }, lap = 520, n = 7, row = 9, size = 40, tall = 1.8, uneven = .5, stand = true, sway = 5, waver = .35, alpha = .3 } } },
    galaxy = { light = VIOLET, cloud = { { pic = "puff", colours = { VIOLET, BLUE, PINK }, lap = 340, gap = 13, n = 46, life = 1.4, size = { 36, 64 }, grow = 1.25, spin = .04, alpha = .42 } },
        halo = { { pic = "spiral", colours = { LILAC, SKY, PINK }, n = 1, size = 60, spin = -.07, lit = true, alpha = .6 } },
        small = { { pic = "sparkle", tints = { WHITE, CREAM, SKY }, every = 13, rate = 3, life = { .7, 1.4 }, size = { 5, 13 }, out = 8, round = 22 } } },
    comet = { light = PINK, cloud = { { pic = "soft", fade = { BLUSH, PINK, ORCHID, VIOLET, VIOLET }, gap = 3.5, n = 130, life = .8, size = { 25, 25 }, grow = .1, soon = 4, alpha = .3 } },
        halo = { { pic = "soft", colours = { PINK }, n = 1, size = 40, lit = true, alpha = .4 }, { pic = "soft", colours = { BLUSH }, n = 1, size = 17, lit = true, alpha = .8 } },
        small = { { pic = "sparkle", tints = { BLUSH, PINK, LILAC }, every = 34, life = { .4, .9 }, size = { 7, 14 }, out = 34 } } },
    stars = { light = CREAM, halo = { { pic = "soft", colours = { CREAM }, n = 1, size = 44, lit = true, alpha = .14 } },
        small = { { pic = "star", tints = { GOLD, CREAM, PINK, SKY, LILAC }, every = 20, rate = 1.4, life = { .8, 1.3 }, size = { 11, 22 }, out = 36, fall = 60, spin = .35 } } },
    sparkles = { light = WHITE, small = { { pic = "sparkle", tints = { WHITE, CREAM, PINK, SKY }, every = 8, rate = 8, life = { .6, 1.2 }, size = { 8, 24 }, out = 20, fall = 16, round = 15 } } },
    gold = { light = GOLD, cloud = { { pic = "soft", colours = { GOLD, AMBER }, lap = 160, gap = 5, n = 50, life = .5, size = { 18, 22 }, grow = .3, alpha = .16 } },
        small = { { pic = "sparkle", tints = { GOLD, CREAM, AMBER }, every = 7, rate = 5, life = { .6, 1.2 }, size = { 6, 16 }, out = 18, fall = 85, round = 6 } } },
    purple = { light = VIOLET, cloud = { { pic = "soft", colours = { VIOLET, LILAC, VIOLET, PINK }, lap = 420, gap = 5, n = 100, life = .95, size = { 34, 42 }, grow = .35, alpha = .16 } },
        halo = { { pic = "soft", colours = { VIOLET, LILAC }, n = 1, size = 58, alpha = .3 } },
        small = { { pic = "sparkle", tints = { LILAC, PINK }, every = 36, rate = 1.2, life = { .6, 1.1 }, size = { 7, 15 }, out = 20, round = 14 } } },
    mist = { light = GREY, cloud = { { pic = "puff", colours = { FOG, ICE, FOG, LILAC }, lap = 700, gap = 19, n = 40, life = 2, size = { 44, 84 }, grow = 1.6, up = 9, sway = 6, spin = .025, alpha = .42 } },
        plume = { { pic = "puff", colours = { FOG, ICE, LILAC }, n = 8, life = 2.6, size = 54, grow = 1.6, up = 10, round = 18, sway = 5, spin = .03, alpha = .36 } } },
    fire = { light = AMBER, cloud = { { pic = "flame", fade = { CREAM, GOLD, AMBER, RED, RED }, gap = 7, n = 60, life = .6, size = { 24, 38 }, grow = .3, up = 60, tall = 1.25, uneven = .3, lit = true, alpha = .38 } },
        plume = { { pic = "flame", fade = { CREAM, GOLD, AMBER, RED, RED }, n = 11, life = .7, size = 33, grow = .35, up = 66, tall = 1.25, round = 7, sway = 2, lit = true, alpha = .42 } },
        halo = { { pic = "soft", colours = { AMBER }, n = 1, size = 66, lit = true, alpha = .2 } },
        small = { { pic = "soft", tints = { GOLD, AMBER }, every = 24, rate = 4, life = { .6, 1.2 }, size = { 4, 7 }, up = 78, out = 28, sway = 12 } } },
    frost = { light = SKY, cloud = { { pic = "puff", colours = { ICE, SKY }, lap = 300, gap = 12, n = 50, life = 1.1, size = { 34, 52 }, grow = 1.4, alpha = .15 } },
        small = { { pic = "flake", tints = { WHITE, ICE, SKY }, every = 18, rate = 2.5, life = { 1, 1.8 }, size = { 11, 24 }, out = 16, up = -26, sway = 11, spin = .16, round = 12 } } },
    arcane = { light = VIOLET, sign = "rune", { { VIOLET, BLUE }, 2, .9, 5, 0, 110 }, { { PINK, LILAC }, 2, .8, 5, 2.09, 110 }, { { BLUE, SKY }, 1.6, .75, 5, 4.19, 110 },
        halo = { { pic = "sparkle", colours = { PINK, LILAC, BLUE }, n = 3, round = 31, turn = .13, size = 15, lit = true, alpha = .85 } },
        small = { { pic = "sparkle", tints = { PINK, LILAC, BLUE }, every = 34, life = { .5, .9 }, size = { 7, 14 }, out = 16 } } },
    storm = { light = SKY, { { WHITE, SKY, LILAC }, 1.8, 1, 5, jag = true }, { { SKY, BLUE }, 1.4, .6, 8, jag = true } },
    shadow = { light = PLUM, cloud = { { pic = "puff", colours = { INK, SMOKE, INK }, lap = 260, gap = 8, n = 64, life = 1.2, size = { 40, 58 }, grow = 1.4, up = 14, spin = .04, alpha = .34 } },
        plume = { { pic = "puff", colours = { INK, SMOKE }, n = 8, life = 1.7, size = 46, grow = 1.4, up = 18, round = 10, spin = .04, alpha = .36 } },
        small = { { pic = "soft", tints = { VIOLET, PINK }, every = 26, rate = 2.5, life = { .6, 1.1 }, size = { 5, 9 }, up = 28, out = 20 } } },
    hearts = { light = PINK, small = { { pic = "heart", tints = { ROSE, PINK, BLUSH, LILAC }, every = 21, rate = 1.3, life = { .9, 1.5 }, size = { 12, 24 }, out = 14, up = 40, sway = 9, flat = true } } },
    bubbles = { light = SKY, small = { { pic = "bubble", tints = { ICE, SKY, PINK, MINT, WHITE }, every = 21, rate = 1.8, life = { 1.1, 2 }, size = { 11, 30 }, out = 12, up = 36, sway = 12, round = 8 } } },
    blossom = { light = PINK, small = { { pic = "petal", tints = { BLUSH, PINK, WHITE }, every = 17, rate = 1.8, life = { 1.2, 2.1 }, size = { 11, 21 }, out = 18, up = -32, sway = 22, spin = .35, flat = true } } },
    nature = { light = MINT, small = { { pic = "leaf", tints = { MINT, LIME, FERN }, every = 23, rate = 1.3, life = { 1.1, 1.9 }, size = { 12, 23 }, out = 18, up = -24, sway = 20, spin = .3, flat = true },
        { pic = "soft", tints = { LIME, CREAM }, every = 34, rate = 2, life = { .9, 1.7 }, size = { 5, 9 }, out = 12, up = 11, sway = 16, round = 24 } } },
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
local keep, far = LAST, REACH          -- how long and how far back the kind needs the way of the mouse
local there, still = 0, 0               -- how much of what stays with the mouse is shown; seconds at rest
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
    while first < count and (clock - T[first + 1] > keep * long or D[count] - D[first + 1] > far) do first = first + 1 end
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
        ax + (bx - ax) * u, ay + (by - ay) * u, i + 1, T[i] + (T[i + 1] - T[i]) * u
end

-- Where the mouse was at a time, and how far it had come.
local function at(time)
    if time >= T[count] then return X[count], Y[count], D[count] end
    if time <= T[1] then return X[1], Y[1], D[1] end
    local low, high = 1, count
    while high - low > 1 do
        local mid = math.floor((low + high) / 2)
        if T[mid] <= time then low = mid else high = mid end
    end
    local span = T[high] - T[low]
    local u = span > 0 and (time - T[low]) / span or 1
    return X[low] + (X[high] - X[low]) * u, Y[low] + (Y[high] - Y[low]) * u, D[low] + (D[high] - D[low]) * u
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
    local long, wide, strong = ns.Option("cursorLong") * (kind.last or 1), ns.Option("cursorSize"), ns.Option("cursorSoft")
    local n, length, step = 0, 0, REACH * long / PIECES
    if count > 1 then
        -- the end: where the mouse was LAST seconds ago, or as far back as the ribbon reaches
        local _, _, tail = at(clock - LAST * long)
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
            if strand.side then
                local by = strand.side * wide * (1 - t) ^ .7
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

-- Clouds, plumes and what stays with the mouse -----------------------------------------------------------

local free, used, picture = {}, {}, 0   -- pictures at rest; element -> its pictures by their place in it

-- The same number for the same piece every time, between 0 and 1.
local function chanceOf(k, salt) return math.sin(k * 127.1 + salt * 311.7) * 43758.5453 % 1 end

local function piecemeal(e, slot)
    local mine = used[e]
    if not mine then
        mine = {}
        used[e] = mine
    end
    local p = mine[slot]
    if not p then
        p = table.remove(free) or { t = frame:CreateTexture(nil, "ARTWORK"), colour = { 1, 1, 1, 1 } }
        p.t:SetDrawLayer("ARTWORK", e.under or -4)
        p.t:SetTexture(ART .. e.pic .. ".tga")
        p.t:SetBlendMode(e.lit and "ADD" or "BLEND")
        p.t:SetRotation(0)
        mine[slot] = p
    end
    p.seen = picture
    return p
end

local function lay(e, slot, x, y, wide, turn, k)
    local p = piecemeal(e, slot)
    local high = wide * (e.tall or 1) * (e.uneven and 1 + e.uneven * (chanceOf(k, 7) - .5) or 1)
    p.t:SetSize(wide, high)
    p.t:SetPoint("CENTER", frame, "BOTTOMLEFT", x, e.stand and y + high * .42 or y)
    if turn then p.t:SetRotation(turn) end
    return p
end

local function colourOf(e, p, strength, t, along)
    if e.fade then blend(p.colour, e.fade, t) else blend(p.colour, e.colours, along, true) end
    p.colour[4] = strength
    W.VertexColor(p.t, p.colour)
    p.t:Show()
end

local function waver(e, k) return 1 - (e.waver or 0) * (.5 + .5 * math.sin(clock * .9 + k * .37)) end

local function cloud(e, size, long, strong)
    if count < 2 then return end
    local gap, life, head = e.gap * size, e.life * long, D[count]
    local reach = gap * e.n
    local last, i = math.max(D[1], head - reach), count
    for k = math.floor(head / gap), 0, -1 do
        local d = k * gap
        if d <= last then break end
        local x, y, _, _, near, time = place(d, i)
        i = near
        local t = (clock - time) / life
        if t >= 1 then break end
        t = math.max(0, t)
        local age = t * life
        local wide = e.size[1] + (e.size[2] - e.size[1]) * (.5 + .5 * math.sin(k * .7) * math.cos(k * .31))
        wide = wide * size * (1 + ((e.grow or 1) - 1) * t)
        -- it comes softly behind the mouse, goes softly with time, and at the far end of a long flick
        local strength = e.alpha * strong * math.min(1, (head - d) / ((e.soon or 26) * size)) * (1 - t) ^ 1.4
            * math.min(1, (d - head + reach) / (reach * .35)) * waver(e, k)
        x = x + (e.sway or 0) * math.sin(clock * 1.1 + k * .2) * (e.stand and 1 or t)
        y = y + (e.up or 0) * age
        local turn = e.spin and (chanceOf(k, 1) + e.spin * age * (k % 2 == 0 and 1 or -1)) * 6.2832
        local p = lay(e, k % e.n + 1, x, y, wide, turn, k)
        colourOf(e, p, strength, t, d / (e.lap or PERIOD))
    end
end

local function plume(e, size, strong)
    if count < 1 or there <= 0 then return end
    for i = 1, e.n do
        local turns = clock / e.life + i / e.n
        local round = math.floor(turns)
        local t, seed = turns - round, round * e.n + i
        local age = t * e.life
        local x, y = at(clock - age)
        x = x + ((chanceOf(seed, 2) - .5) * 2 * (e.round or 0) + (e.sway or 0) * math.sin(seed + age * 2)) * size
        y = y + ((chanceOf(seed, 3) - .5) * (e.round or 0) + e.up * age * (.75 + .5 * chanceOf(seed, 4))) * size
        local p = lay(e, i, x, y, e.size * size * (1 + (e.grow - 1) * t), e.spin and (chanceOf(seed, 5) + e.spin * age) * 6.2832)
        colourOf(e, p, e.alpha * strong * there * math.min(1, t * 4) * (1 - t) ^ 1.2, t, chanceOf(seed, 6))
    end
end

local function halo(e, size, strong, x, y)
    if there <= 0 then return end
    for i = 1, e.n do
        local dx, dy = 0, 0
        if e.row then dx = (i - (e.n + 1) / 2) * e.row + e.sway * math.sin(clock * .8 + i * .5)
        elseif e.round then
            local way = (clock * e.turn + i / e.n) * 6.2832
            dx, dy = e.round * math.cos(way), e.round * math.sin(way)
        end
        local p = lay(e, i, x + dx * size, y + dy * size, e.size * size, e.spin and clock * e.spin * 6.2832, i)
        -- a row is weaker at its ends
        local ends = e.row and math.sin(i / (e.n + 1) * 3.1416) or 1
        colourOf(e, p, e.alpha * strong * there * ends * waver(e, i * 2), 0,
            e.row and (D[count] + dx * size) / e.lap or clock / 16 + (i - 1) / e.n)       -- a row goes on in the colours of the way
    end
end

-- Those that no element used in this picture.
local function clear(all)
    for e, mine in pairs(used) do
        for slot, p in pairs(mine) do
            if all then
                p.t:Hide()
                free[#free + 1] = p
                mine[slot] = nil
            elseif p.seen ~= picture then p.t:Hide() end
        end
        if all then used[e] = nil end
    end
end

local function material(seconds, x, y, away)
    picture = picture + 1
    local size, long, strong = ns.Option("cursorSize"), ns.Option("cursorLong"), ns.Option("cursorSoft")
    local want = not away and not (ns.Option("cursorWhen") == "move" and still > REST)
    there = away and 0 or math.max(0, math.min(1, there + (want and seconds or -seconds) * SOFTLY))
    for _, e in ipairs(kind.cloud or {}) do cloud(e, size, long, strong) end
    for _, e in ipairs(kind.plume or {}) do plume(e, size, strong) end
    for _, e in ipairs(kind.halo or {}) do halo(e, size, strong, x, y) end
    clear()
end

-- The small things ----------------------------------------------------------------------------------------

local function between(range) return range[1] + (range[2] - range[1]) * math.random() end

local function throw(e, x, y, hard, age)
    if #live >= MOST then return end
    local p = table.remove(pool) or { t = frame:CreateTexture(nil, "ARTWORK", nil, 7) }
    local size, way = math.sqrt(ns.Option("cursorSize")), math.random() * 6.2832
    p.e, p.age, p.life = e, age or 0, between(e.life)
    local out, round = math.random() * 6.2832, (e.round or 0) * size * math.sqrt(math.random())
    p.x, p.y = x + round * math.cos(out), y + round * math.sin(out)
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

-- Now and then one, spread evenly over the way and the time of this frame.
local function feed(way, seconds)
    local much = ns.Option("cursorMuch")
    if much <= 0 or not kind.small or count < 1 then return end
    local from = math.max(1, count - 1)
    local ax, ay, bx, by = X[from], Y[from], X[count], Y[count]
    local resting = still > REST and ns.Option("cursorWhen") == "move"
    for _, e in ipairs(kind.small) do
        e.due = (e.due or 0) + way * much / e.every + (resting and 0 or seconds * (e.rate or 0) * much)
        local n = math.floor(e.due)
        e.due = e.due - n
        n = math.min(n, PER_FRAME)
        for i = 1, n do
            local part = way > 0 and (i - math.random()) / n or 1
            throw(e, ax + (bx - ax) * part, ay + (by - ay) * part, nil, (1 - part) * seconds)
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
local lit, tint = 0, { 1, 1, 1 }
local function shine(seconds, x, y, way, away)
    local name = ns.Option("cursorLight")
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
        still = way > 0 and 0 or still + seconds
        trim(ns.Option("cursorLong"))
        feed(way, seconds)
        if ns.Option("cursorClick") then click(x, y) end
    end
    shine(seconds, x, y, way, away)
    mark(seconds, x, y, away)
    draw(seconds)
    material(seconds, x, y, away)
    move(seconds)
end

local function stop()
    if not frame then return end
    frame:SetScript("OnUpdate", nil)
    frame:Hide()
    forget()
    for s = 1, #lines do rest(s, 1) end
    clear(true)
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
    local was = kind
    kind = KINDS[name] or NONE              -- the light may be on without an effect
    if kind ~= was then clear(true) end
    keep, far = LAST * (kind.last or 1), REACH * ns.Option("cursorLong") * (kind.last or 1)
    for _, e in ipairs(kind.cloud or {}) do
        keep = math.max(keep, e.life)
        far = math.max(far, e.gap * e.n * ns.Option("cursorSize") + 40)
    end
    for _, e in ipairs(kind.plume or {}) do keep = math.max(keep, e.life / ns.Option("cursorLong")) end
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
        ns.ReportOnce("mouse effect|" .. tostring(err), "Forever Compendium: error in the effect behind the mouse, so it is off: " .. tostring(err))
    end)
end

function Fx.Live() return #live end

ns.On("PLAYER_LOGIN", function() ns.Guarded("mouse effect", Fx.Refresh) end)
