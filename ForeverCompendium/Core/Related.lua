local ADDON, ns = ...

-- What belongs to a page: for the card "Where you left off" on Suggested (owner's wish, 2026-12-28: "show the
-- last thing you had open, and related things to it"). Game-free. Only pages the data knows are named.
local Related = {}
ns.Related = Related

local MOST = 8

local function known(page, id)
    if id == nil then return false end
    if page == "dungeon" then return ns.Data and ns.Data.dungeons and ns.Data.dungeons[id] ~= nil or false end
    return ns.Links.To(page, id).page ~= nil
end
Related.Known = known

local MAKE = {}

-- What it makes, what it takes, its profession, and what else the first material is good for.
function MAKE.recipe(add, id)
    local r = ns.Recipes.Get(id)
    add("item", r.makes)
    for i = 1, #(r.mats or {}), 2 do add("item", r.mats[i], 4) end
    add("profession", r.skillLine)
    for _, other in ipairs(r.mats and r.mats[1] and ns.Recipes.UsedIn(r.mats[1]) or {}) do add("recipe", other.spell, 2) end
end

-- How it is made, who has it and where, and what it is good for: what the character can make comes first.
function MAKE.item(add, id, state)
    local view = ns.EntityView.Item(id, state)
    for _, r in ipairs(view.madeBy) do add("recipe", r.spell, 1) end
    for _, s in ipairs(view.sources) do
        for _, part in ipairs(s.parts or {}) do
            if part.page then add(part.page, part.id, 2) end
        end
    end
    for _, r in ipairs(view.usedIn) do add("recipe", r.spell, 4) end
end

-- What to make next in it, and what that takes.
function MAKE.profession(add, id, state)
    local steps = ns.ProfessionView.Steps(id, state)
    local any = false
    for _, step in ipairs(steps or {}) do
        if step.spell then
            any = true
            add("recipe", step.spell, 3)
        end
    end
    if not any then
        for _, r in ipairs(ns.Recipes.ForProfession(id)) do add("recipe", r.spell, 3) end
    end
    for _, step in ipairs(steps or {}) do
        local r = step.spell and ns.Recipes.Get(step.spell)
        for i = 1, #(r and r.mats or {}), 2 do add("item", r.mats[i], 3) end
    end
end

function MAKE.npc(add, id, state)
    local view = ns.EntityView.Npc(id, state)
    if not view then return end
    for _, p in ipairs(view.places) do add("zone", p.map, 1) end
    add("profession", view.trainsLine)
    for _, list in ipairs({ view.drops, view.skins, view.sells }) do
        for _, row in ipairs(list) do add("item", row.item, 3) end
    end
end

-- The dungeons whose door is in that zone, always in the same order.
local function dungeonsAt(map)
    local keys = {}
    for key, d in pairs(ns.Data.dungeons or {}) do
        if d.entrance and d.entrance.map == map then keys[#keys + 1] = key end
    end
    table.sort(keys)
    return keys
end

-- The dungeons in it, what there is to farm, and who is there.
function MAKE.zone(add, id, state)
    for _, key in ipairs(dungeonsAt(id)) do add("dungeon", key, 2) end
    local nearby = ns.Farms.Nearby(id)
    for _, item in ipairs(nearby and nearby.examples or {}) do add("item", item) end
    local view = ns.EntityView.Zone(id, state)
    for _, n in ipairs(view and view.npcs or {}) do add("npc", n.npc, 3) end
end

function MAKE.dungeon(add, id)
    local d = ns.Data.dungeons[id]
    add("zone", d.entrance and d.entrance.map)
    local bosses = 0
    for _, stop in ipairs(d.stops or {}) do                  -- the data has their names only
        if stop.kind == "boss" and bosses < 4 then
            bosses = bosses + 1
            local hit = ns.Search.Find(stop.name, 1, "npc")[1]
            if hit and hit.name == stop.name then add("npc", hit.id) end
        end
    end
    for _, key in ipairs(d.entrance and dungeonsAt(d.entrance.map) or {}) do add("dungeon", key, 2) end      -- another wing, or next door
end

local kept, keptFor, keptKey

-- { page, id } entries, the closest first; none for a page that is not known.
function Related.For(page, id, state)
    if not MAKE[page] or not known(page, id) then return {} end
    -- the page is drawn again with every change in the bags, and a zone takes a while to look through
    local key = table.concat({ page, tostring(id), tostring(state.level), tostring(#(state.professions or {})) }, ":")
    if keptFor == ns.Data and keptKey == key then return kept end
    local out, seen, of = {}, { [page .. ":" .. tostring(id)] = true }, {}
    MAKE[page](function(p, i, most)
        if not known(p, i) then return end
        local name = p .. ":" .. tostring(i)
        if seen[name] or #out >= MOST or (of[p] or 0) >= (most or MOST) then return end
        seen[name], of[p] = true, (of[p] or 0) + 1
        out[#out + 1] = { page = p, id = i }
    end, id, state)
    kept, keptFor, keptKey = out, ns.Data, key
    return out
end
