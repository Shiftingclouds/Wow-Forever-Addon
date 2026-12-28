local ADDON, ns = ...

-- The town checklist (owner's request, 2026-12-28): what to do here before leaving. Quests to hand in
-- and to take, what the trainers and vendors of this town have for this character, what the bank holds
-- for the pinned batch, repairs and full bags. Spells of the class are left to What's Training.
local Town = {}
ns.Town = Town

local ENTER, LEAVE = 200, 320       -- yards from the middle of a town; two, so its edge does not flicker
local AROUND = 300                  -- and how far from it people still belong to it
local CITIES = { [1453] = true, [1454] = true, [1455] = true, [1456] = true, [1457] = true, [1458] = true }
local NAMES = 4                     -- names in one line; the game ends a longer one in dots
local RECIPES = 3                   -- recipes to buy that are named, at most
local REPAIRS = { "Armor", "Weapon", "Bowyer", "Gunsmith", "Blade", "Shield" }      -- who mends things

local count = function(n, word) return n .. " " .. word .. (n == 1 and "" or "s") end

local function yards(a, b)
    local c, n, w = ns.Travel.World(a.map, a.x, a.y)
    local c2, n2, w2 = ns.Travel.World(b.map, b.x, b.y)
    if not c or c ~= c2 then return math.huge end
    return math.sqrt((n - n2) ^ 2 + (w - w2) ^ 2)
end

-- The town a character stands in: { key, name, map, x, y, city } or nil. was: the one they were in.
function Town.At(zone, was)
    local data = ns.Data
    if not data or not zone or zone.inInstance or not zone.map then return nil end
    if CITIES[zone.map] then
        local map = data.maps[zone.map]
        return { key = zone.map, name = map and map.name or "?", map = zone.map, city = true }
    end
    if not zone.x or not data.questHubs then return nil end
    local best, near
    for number, hub in pairs(data.questHubs) do
        if hub.name and hub.map == zone.map then
            local away = yards(zone, hub)
            local key = "hub" .. number
            if away <= (was and was.key == key and LEAVE or ENTER) and (not near or away < near) then
                best, near = { key = key, name = hub.name, map = hub.map, x = hub.x, y = hub.y }, away
            end
        end
    end
    return best
end

local function inside(town, place)
    if not place then return false end
    if town.city then return place.map == town.map end
    return place.map == town.map and yards(town, place) <= AROUND
end

-- Who stands in a town and deals with this side: { [npc] = place }. Made once for each town.
local peopleFor, people
local function residents(town, side)
    if peopleFor ~= ns.Data then peopleFor, people = ns.Data, {} end
    local key = town.key .. (side or "")
    if people[key] then return people[key] end
    local found = {}
    for id, npc in pairs(ns.Data.npcs) do
        if npc.spots and (npc.sub or ns.Data.npcSells[id] or ns.Data.npcTrains[id])
            and (not npc.side or not side or npc.side == side) then
            for _, s in ipairs(npc.spots) do
                local place = { map = s[1], x = s[2], y = s[3], who = npc.name }
                if inside(town, place) then found[id] = place break end
            end
        end
    end
    people[key] = found
    return found
end

-- The first of these people who is here, always the same one.
local function oneOf(ids, here)
    local best
    for _, id in ipairs(ids or {}) do if here[id] and (not best or id < best) then best = id end end
    return best and here[best]
end

local function anyone(here, fits)
    local best
    for id in pairs(here) do if (not best or id < best) and fits(id, ns.Data.npcs[id]) then best = id end end
    return best and here[best]
end

local function seller(item, here)
    local ids, src = {}, ns.Data.sources[item]
    for _, v in ipairs(src and src.vendors or {}) do ids[#ids + 1] = v.npc end
    return oneOf(ids, here)
end

local money = function(copper) return ns.Prices.Format(copper) end

-- What to do -----------------------------------------------------------------------------------------

local function quests(town, who, add)
    if not ns.Data.quests then return end
    local Leveling, stops, order = ns.Leveling, {}, {}
    local ids = {}
    for id in pairs(who.log) do ids[#ids + 1] = id end
    table.sort(ids)
    for _, id in ipairs(ids) do
        local q, state = ns.Data.quests[id], who.log[id]
        -- a letter to somebody here can be handed in as well
        if q and (state == "ready" or not q.go) and inside(town, q.stop) then
            local at = q.stop.who or "?"
            if not stops[at] then
                stops[at] = { place = q.stop, names = {}, xp = 0 }
                order[#order + 1] = at
            end
            stops[at].names[#stops[at].names + 1] = q.name
            stops[at].xp = stops[at].xp + q.xp * Leveling.Share(q.level, who.level)
        end
    end
    for _, at in ipairs(order) do
        local s = stops[at]
        add("handin", "Hand in to " .. at, table.concat(s.names, ", ")
            .. (who.level < 60 and " (" .. Leveling.Number(s.xp) .. " XP)" or ""), s.place)
    end
    local offered = Leveling.Offered(who, function(place) return inside(town, place) end)
    if #offered == 0 then return end
    table.sort(offered, function(a, b)
        local x, y = a.judge.verdict == "miss", b.judge.verdict == "miss"
        if x ~= y then return x end
        if a.judge.pace ~= b.judge.pace then return a.judge.pace > b.judge.pace end
        return a.quest < b.quest
    end)
    local names = {}
    for i = 1, math.min(NAMES, #offered) do names[i] = offered[i].q.name end
    add("take", "Take " .. count(#offered, "quest"), table.concat(names, ", "), offered[1].q.start, "leveling")
end

local function professions(state, here, add)
    local data, bought = ns.Data, 0
    for _, p in ipairs(state.professions) do
        local name = data.professions[p.skillLine] and data.professions[p.skillLine].name
        if name then
            for _, rank in ipairs(data.ranks and data.ranks[p.skillLine] or {}) do
                if p.max and rank.cap > p.max then      -- the next one, and only that
                    local who = rank.how == "trainer" and oneOf(rank.trainers, here)
                    if who and p.skill >= rank.from and state.level >= (rank.level or 0) then
                        add("train", ("%s: become %s"):format(name, rank.name), ("%s, skill up to %d%s"):format(who.who,
                            rank.cap, rank.cost and " for " .. money(rank.cost) or ""), who, "profession", p.skillLine)
                    end
                    break
                end
            end
            local new, cost, teacher = {}, 0, nil
            for _, r in ipairs(ns.Recipes.ForProfession(p.skillLine)) do
                if (r.learn or 1) <= p.skill and not r.spec and not ns.Recipes.OtherSide(r, state.faction)
                    and ns.Recipes.Colour(r, p.skill) ~= "grey" and not ns.State.Knows(r.spell) then
                    local at = oneOf(r.trainers, here)
                    if at then
                        teacher = teacher or at
                        new[#new + 1], cost = r.name, cost + (r.trainCost or 0)
                    elseif not r.rep and bought < RECIPES then
                        for _, item in ipairs(r.recipeItems or {}) do
                            local shop = seller(item, here)
                            if shop and ns.Counts.Have(item).bags == 0 then
                                bought = bought + 1
                                local price = ns.Prices.Vendor(item)
                                add("recipe", "Buy " .. ns.Recipes.ItemName(item), shop.who
                                    .. (price and ", " .. money(price) or "") .. ", new for you", shop, "item", item)
                                break
                            end
                        end
                    end
                end
            end
            if #new > 0 then
                add("train", ("%s: %s to learn"):format(name, count(#new, "recipe")), (cost > 0 and money(cost) .. ": " or "")
                    .. table.concat(new, ", ", 1, math.min(NAMES, #new)),
                    teacher, "profession", p.skillLine)
            end
        end
    end
end

local function pinned(state, here, add)
    local banker = anyone(here, function(_, npc) return npc.sub == "Banker" end)
    for _, m in ipairs(ns.Counts.Missing(ns.Recipes.Get(state.pinned), state.pinnedCrafts)) do
        if m.short > 0 then
            local name, bank = ns.Recipes.ItemName(m.item), ns.Counts.Have(m.item).bank
            local take = banker and math.min(bank, m.short) or 0
            if take > 0 then add("bank", ("Take %d %s from the bank"):format(take, name), "For your pinned batch", banker, "item", m.item) end
            local shop = m.short > take and seller(m.item, here)
            if shop then
                add("batch", ("Buy %d %s"):format(m.short - take, name), shop.who .. ", for your pinned batch", shop, "item", m.item)
            end
        end
    end
end

-- What a profession cannot do without: any one of these will do (what is worn counts too).
local TOOLS = {
    [186] = { "Mining Pick", 2901, 756, 778, 1819, 1893, 1959, 9465, 20723 },
    [393] = { "Skinning Knife", 7005, 12709, 19901, 269716 },
    [164] = { "Blacksmith Hammer", 5956, 285279, 285280, 285281 },
    [202] = { "Arclight Spanner", 6219 },
    [356] = { "Fishing Pole", 6256, 3567, 4598, 6365, 6366, 6367, 12221, 12225, 19022, 19970, 276203, 285094 },
}
-- A tool of one of this character's professions?
function Town.IsTool(item)
    for _, p in ipairs(ns.State.Get().professions) do
        for i = 2, #(TOOLS[p.skillLine] or {}) do if TOOLS[p.skillLine][i] == item then return true end end
    end
    return false
end

local function tools(state, here, add)
    for _, p in ipairs(state.professions) do
        local tool, has = TOOLS[p.skillLine], false
        for i = 2, #(tool or {}) do has = has or ns.Game.TotalCount(tool[i]) > 0 end
        local shop = tool and not has and seller(tool[2], here)
        if shop then add("tool", "Buy a " .. tool[1], shop.who .. ", you have none for your " .. ns.Data.professions[p.skillLine].name, shop, "item", tool[2]) end
    end
end

local function upkeep(here, add)
    local whole = ns.Game.Durability()
    if whole and whole < ns.Option("townWorn") then
        local smith = anyone(here, function(id, npc)
            if not ns.Data.npcSells[id] then return false end
            for _, word in ipairs(REPAIRS) do if (npc.sub or ""):find(word, 1, true) then return true end end
            return false
        end)
        if smith then add("repair", "Repair", ("%s, the worst piece is at %d%%"):format(smith.who, 100 * whole), smith) end
    end
    local free = ns.Game.FreeSlots()
    if free and free <= ns.Option("townFree") then
        local shop = anyone(here, function(id) return ns.Data.npcSells[id] ~= nil end)
        if shop then add("sell", "Empty your bags", (free == 0 and "No place" or count(free, "place")) .. " left, " .. shop.who .. " buys", shop) end
    end
end

-- The list for a town: { { kind, text, note, place, page, id } }, what matters most first.
function Town.List(town)
    local rows, state = {}, ns.State.Get()
    if not town or not ns.Data then return rows end
    local here = residents(town, state.faction)
    local function add(kind, text, note, place, page, id)
        rows[#rows + 1] = { kind = kind, text = text, note = note, place = place, page = page, id = id }
    end
    -- each kind can be switched off in Settings
    local WANTED = { handin = "town_handin", take = "town_take", train = "town_train", recipe = "town_recipe", batch = "town_batch",
        bank = "town_batch", repair = "town_repair", sell = "town_sell",
        tool = "town_tool" }
    local plain = add
    add = function(kind, ...)
        if ns.Option(WANTED[kind]) then plain((kind == "recipe" or kind == "batch" or kind == "tool") and "buy" or kind, ...) end
    end
    quests(town, ns.Leveling.Who(), add)
    professions(state, here, add)
    pinned(state, here, add)
    tools(state, here, add)
    upkeep(here, add)
    return rows
end
