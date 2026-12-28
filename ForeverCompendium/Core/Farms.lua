local ADDON, ns = ...
local Farms = {}
ns.Farms = Farms

Farms.names = { herb = "Herbs", ore = "Mining", skin = "Skinning", fish = "Fishing", drop = "Drops" }
-- What the worth of a site is for: "~45s a kill".
Farms.one = { drop = "kill", skin = "skin", herb = "herb", ore = "vein", fish = "catch" }

-- The saved farm sites; a new list when there is none, or a damaged one.
local function watched()
    local db = ns.DB()
    if type(db.farmWatch) ~= "table" then db.farmWatch = {} end
    return db.farmWatch
end

function Farms.Toggle(item)
    local saved = watched()
    saved[item] = not saved[item] or nil
end

-- These entries don't change while the pack is loaded. Keep prices and character
-- state separate so a new scan, skill rank or zone can reorder the same entries.
local indexed, index
local function entries(data)
    if indexed == data and index then return index end
    indexed, index = data, {}
    for item, sites in pairs(data.farms or {}) do
        local name = ns.Recipes.ItemName(item)
        for _, site in ipairs(sites) do
            local npc = site.npc and data.npcs[site.npc]
            local source = npc and npc.name or site.node
            local zone = data.maps[site.map]
            if zone and source and site.points and #site.points >= 2 then
                local n = math.min(12, site.n or 1)
                local score = (site.pct or 1) * math.sqrt(n)
                if site.sample then score = score * math.min(1, site.sample / 20) end
                index[#index + 1] = {
                    item = item, name = name, site = site, source = source, zone = zone.name,
                    low = npc and npc.min or zone.low, high = npc and npc.max or zone.high,
                    score = score,
                    search = table.concat({ name, zone.name, source, Farms.names[site.kind] }, " "):lower(),
                }
            end
        end
    end
    return index
end

local function freshQuotes()
    local seen = {}
    return function(id)
        if seen[id] == nil then
            local price, age, ask, from = ns.Prices.Quote(id)
            seen[id] = price and { price = price, age = age, ask = ask, tsm = from == "tsm" } or false
        end
        return seen[id]
    end
end

-- Home needs a few local examples, without starting a price lookup for
-- every material on each bag change. Keep the best documented source per type.
local localFor, summaries
function Farms.Nearby(map)
    local data = ns.Data
    if not map or not data or not data.farms then return end
    if localFor ~= data then localFor, summaries = data, {} end
    if summaries[map] then return summaries[map] end
    local items, examples, total = {}, {}, 0
    for id, sites in pairs(data.farms) do
        for _, site in ipairs(sites) do
            -- an event creature is no example of what to farm here today
            if site.map == map and not site.event then
                if not items[id] then items[id], total = true, total + 1 end
                local rank = (site.n or 1) * (site.pct or 1) * math.min(1, (site.sample or 20) / 20)
                local best = examples[site.kind]
                if not best or best.rank < rank or (best.rank == rank and id < best.item) then
                    examples[site.kind] = { item = id, rank = rank }
                end
            end
        end
    end
    local picked, ids = {}, {}
    for _, kind in ipairs({ "drop", "ore", "herb", "skin", "fish" }) do
        local e = examples[kind]
        if e and not picked[e.item] and #ids < 3 then
            picked[e.item] = true
            ids[#ids + 1] = e.item
        end
    end
    summaries[map] = { count = total, examples = ids }
    return summaries[map]
end

local function matches(name, text)
    return not text or text == "" or name:find(text, 1, true) ~= nil
end

local function better(a, b)
    if a.event ~= b.event then return b.event end        -- only there on some occasion: last
    if a.longShot ~= b.longShot then return b.longShot end
    if a.reachable ~= b.reachable then return a.reachable end
    if a.here ~= b.here then return a.here end
    if a.e.score ~= b.e.score then return a.e.score > b.e.score end
    if a.e.site.n ~= b.e.site.n then return a.e.site.n > b.e.site.n end
    if a.e.zone ~= b.e.zone then return a.e.zone < b.e.zone end
    if a.e.site.kind ~= b.e.site.kind then return a.e.site.kind < b.e.site.kind end
    return a.item < b.item
end

-- "Closest to me": from where the player stands at this moment to the nearest spot of
-- a site: which of its points, how far in words, and in yards (nil across the sea).
-- Nil when the game does not say where that is (inside a dungeon).
local function distances()
    local zone, World = ns.Game.Zone(), ns.Travel.World
    if not zone or zone.inInstance or not zone.map then return nil end
    local c, n, w = World(zone.map, zone.x, zone.y)
    if not c then return nil end
    return function(site)
        local point, far, yards
        for i = 1, #site.points, 2 do
            local c2, n2, w2 = World(site.map, site.points[i], site.points[i + 1])
            if c2 then
                local text, away = ns.Travel.Far(c, n, w, c2, n2, w2)
                if not far or (away and away < yards) then
                    point, far, yards = (i + 1) / 2, text, away or math.huge
                end
            end
        end
        return point, far, yards
    end
end

-- "Most money now": what one kill, herb or vein is worth on average, at today's auction
-- price or what a vendor pays, whichever is more. Nil when neither is known, or how
-- often it comes is not.
local function worthOf(data, id, site, quote)
    local item = data.items[id]
    local paid = math.max(quote and quote.price or 0, item and item.sell or 0)
    local pct = site.pct or (site.got and site.sample and site.sample >= 10 and 100 * site.got / site.sample) or nil
    if site.kind == "drop" and site.npc then pct = ns.Learn.Chance(site.npc, id, pct, site.sample) end
    if paid <= 0 or not pct then return nil end
    return paid * pct / 100, paid
end

-- Behind what one can farm: too hard, or the skill is missing; then what is only there
-- on some occasion. A worth that rests on a few loots or none stands behind too, and so does
-- what hardly anybody buys.
local SELLS = 20        -- sold a day in the whole region
local function standing(row)
    return row.event and 2 or row.reachable and not row.unsure and not row.slow and 0 or 1
end

-- "Rising prices": how far above the usual price it is. Less than this is an ordinary day.
local RISE = .1

local function sorted(a, b)
    local s, t = standing(a), standing(b)
    if s ~= t then return s < t end
    if a.rise ~= b.rise then return (a.rise or 0) > (b.rise or 0) end
    if a.worth ~= b.worth then return (a.worth or 0) > (b.worth or 0) end
    if a.yards ~= b.yards then return (a.yards or math.huge) < (b.yards or math.huge) end
    if a.e.name ~= b.e.name then return a.e.name < b.e.name end
    return better(a, b)
end

local function sites(data, state, opt, quote)
    local saved = watched()
    local missing, pick, rows = {}, {}, {}
    for _, m in ipairs(ns.Counts.Missing(ns.Recipes.Get(state.pinned), state.pinnedCrafts)) do
        if m.short > 0 then missing[m.item] = m.short end
    end
    local market = opt.mode == "sell"
    local distance = not market and opt.sort == "near" and distances() or nil
    local rising = not market and opt.sort == "rise"
    local money = rising or not market and opt.sort == "money"
    for _, e in ipairs(entries(data)) do
        local id, site = e.item, e.site
        local here = state.zone.map == site.map
        local grade, lack = ns.Reach.Site(site, state)
        local reachable = grade ~= "group" and grade ~= "skill"
        if (not opt.here or here) and (not opt.mine or reachable)
            and (not opt.reports or site.recent)
            and (not opt.kind or opt.kind == site.kind)
            and (not opt.exact or opt.exact == id)
            and (opt.mode ~= "saved" or saved[id] or missing[id])
            and matches(e.search, opt.text) then
            local q = quote(id)
            if not market or q then
                local row = { item = id, e = e, here = here, reachable = reachable, event = site.event ~= nil,
                    grade = grade, lack = lack,
                    longShot = (site.pct or 100) < 1 or (site.sample or 10) < 10,
                    saved = saved[id], need = missing[id], quote = q }
                if distance then row.point, row.far, row.yards = distance(site) end
                row.yards = distance and (row.yards or math.huge) or nil
                if money then
                    row.worth, row.paid = worthOf(data, id, site, q or nil)
                    -- too few loots in Forever itself, or none: the chance is from an old list
                    local _, own = ns.Learn.Drops(site.npc, id)
                    row.unsure = (site.sample or 0) + (own or 0) < 10 and (site.npc ~= nil or site.pct ~= 100)
                    -- how it stands on the market; of no use when a vendor pays more
                    local now = q and row.paid == q.price and ns.Prices.Market(id)
                    if now then
                        row.change, row.sold = now.change, now.sold
                        row.slow = now.sold ~= nil and now.sold < SELLS
                    end
                    row.rise = rising and row.change or nil
                    if row.worth and (not rising or (row.rise or 0) >= RISE)
                        and (not pick[id] or sorted(row, pick[id])) then pick[id] = row end
                elseif not market then
                    rows[#rows + 1] = row
                elseif not pick[id] or better(row, pick[id]) then
                    pick[id] = row
                end
            end
        end
    end
    -- One material per market row. Comparing asks per unit does not estimate yields.
    for id, row in pairs(pick) do
        if opt.bags and market then row.bags = ns.Counts.Have(id).bags end
        if money then
            rows[#rows + 1] = row
        elseif not opt.bags or row.bags > 0 then
            row.value = row.quote.price * (row.bags or 1)
            rows[#rows + 1] = row
        end
    end
    table.sort(rows, (distance or money) and sorted or function(a, b)
        if market and a.value ~= b.value then return a.value > b.value end
        if not market and (not a.need) ~= (not b.need) then return a.need ~= nil end
        if not market and a.event ~= b.event then return b.event end
        if not market and a.here ~= b.here then return a.here end
        if not market and a.reachable ~= b.reachable then return a.reachable end
        if a.e.name ~= b.e.name then return a.e.name < b.e.name end
        return better(a, b)
    end)
    return rows
end

local function opportunity(data, r, quote)
    local product = r.makes and data.items[r.makes]
    if not product or product.bound or r.enchant or not r.mats or #r.mats == 0 then return end
    local sale = quote(r.makes)
    if not sale then return end
    local oldest, cost, canMake = sale.age, 0, true
    local gross = sale.price * (r.makesCount or 1)
    local search = { product.name }
    for i = 1, #r.mats, 2 do
        local id, amount = r.mats[i], r.mats[i + 1] or 1
        local material = data.items[id]
        if id == r.makes or not material or material.bound then return end
        local q = quote(id)
        if not q then return end
        oldest = math.max(oldest, q.age)
        cost = cost + q.ask * amount
        search[#search + 1] = material.name
        if ns.Counts.Have(id).bags < amount then canMake = false end
    end
    if gross <= cost then return end
    return { item = r.makes, spell = r.spell, gross = gross, cost = cost, value = gross - cost,
        age = oldest, tsm = sale.tsm, terms = search, ready = canMake, yield = r.makesCount or 1 }
end

local function crafts(data, state, opt, quote)
    local rows = {}
    for _, p in ipairs(state.professions) do
        for _, r in ipairs(ns.Recipes.ForProfession(p.skillLine)) do
            if matches(r.name:lower(), opt.text) and ns.State.Knows(r.spell) then
                local row = opportunity(data, r, quote)
                if row and (not opt.bags or row.ready) then rows[#rows + 1] = row end
            end
        end
    end
    table.sort(rows, function(a, b)
        if a.value ~= b.value then return a.value > b.value end
        return a.spell < b.spell
    end)
    return rows
end

-- This character's farm runs; one without an item or a zone (a damaged file) is taken out.
local function history()
    local list = ns.State.Mine("farmHistory")
    for i = #list, 1, -1 do
        local run = list[i]
        if type(run) ~= "table" or type(run.item) ~= "number" or type(run.zone) ~= "string" then table.remove(list, i) end
    end
    return list
end

local function runs(data, state, opt, quote)
    local rows = {}
    -- first what the player's own play brought in each zone
    for _, z in ipairs(ns.Learn.Zones()) do
        local zone = data.maps[z.map]
        if zone and matches(zone.name:lower(), opt.text) then rows[#rows + 1] = { learned = z, zone = zone.name } end
    end
    for _, entry in ipairs(history()) do
        local name = ns.Recipes.ItemName(entry.item)
        if matches((name .. " " .. entry.zone):lower(), opt.text) then
            local q = quote(entry.item)
            rows[#rows + 1] = { item = entry.item, run = entry, quote = q,
                value = q and entry.rate and q.price * entry.rate or nil }
        end
    end
    return rows
end

function Farms.Build(opt)
    if not ns.Data then return {} end
    local fn = opt.mode == "craft" and crafts or opt.mode == "runs" and runs or sites
    return fn(ns.Data, ns.State.Get(), opt, freshQuotes())
end

-- The tip of the day: three farms this character can do now, the best of each kind before a second
-- one of a kind; then what rose most. One line of text for each; empty when there is nothing to say.
local TIPS = 3
local WORTH_IT = .1       -- what rose has to pay this much of the best farm
function Farms.Tip()
    if not ns.Data or not ns.Prices.HasMarket() then return {} end
    local lines, told, kinds = {}, {}, {}
    local function list(sort)
        local good = {}
        for _, row in ipairs(Farms.Build({ mode = "farm", sort = sort, mine = true })) do
            if standing(row) == 0 and row.quote and row.paid == row.quote.price then good[#good + 1] = row end
        end
        return good
    end
    local function tell(row, start)
        local percent = math.floor(100 * (row.change or 0) + .5)
        local kind = row.e.site.kind
        told[row.item], kinds[kind] = true, true
        lines[#lines + 1] = ("%s%s: ~%s a %s (%s each%s), %s in %s"):format(start, row.e.name,
            ns.Prices.Format(row.worth), Farms.one[kind], ns.Prices.Format(row.paid),
            math.abs(percent) >= 100 * RISE and (", %+d%%"):format(percent) or "", row.e.source, row.e.zone)
    end
    local best = list("money")
    for _, again in ipairs({ false, true }) do
        for _, row in ipairs(best) do
            if #lines < TIPS and not told[row.item] and (again or not kinds[row.e.site.kind]) then tell(row, "") end
        end
    end
    for _, row in ipairs(list("rise")) do
        if not told[row.item] and row.worth >= WORTH_IT * best[1].worth then
            tell(row, "Rising: ")
            break
        end
    end
    return lines
end

-- Track just this session's net bag change. No assumptions about loot messages,
-- transfers, respawn times, or sale prices. Wait a minute before projecting a rate.
local run
function Farms.Start(id, now)
    local z = ns.Game.Zone() or {}
    run = { item = id, initial = ns.Counts.Have(id).bags, started = now,
        date = date and date("%Y-%m-%d %H:%M") or "",
        zone = z.name or (ns.Data.maps[z.map] and ns.Data.maps[z.map].name) or "Unknown zone" }
    if not z.inInstance and z.map and z.x and z.y and z.x > 0 and z.y > 0 and z.x < 1 and z.y < 1 then
        run.map, run.x, run.y = z.map, z.x, z.y
    end
end

function Farms.Finish(now)
    local p = Farms.Progress(now)
    if not p then return end
    local list = history()
    table.insert(list, 1, { item = p.item, net = p.net, seconds = math.floor(p.seconds), rate = p.rate,
        date = run.date, zone = run.zone, map = run.map, x = run.x, y = run.y })
    if #list > 20 then table.remove(list) end
    run = nil
    return p
end

function Farms.Progress(now)
    if not run then return end
    local net = ns.Counts.Have(run.item).bags - run.initial
    local seconds = math.max(0, now - run.started)
    local rate = seconds >= 60 and net > 0 and net * 3600 / seconds or nil
    local price, age = ns.Prices.Quote(run.item)
    return { item = run.item, net = net, seconds = seconds, rate = rate, age = age,
        value = rate and price and rate * price or nil }
end
