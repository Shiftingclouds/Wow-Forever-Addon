local ADDON, ns = ...

-- Herbs and veins on the map (owner's request, 2026-12-28): every place the data pack knows, and every
-- one the player gathered themselves, kept for the whole account. The pack writes a place as six
-- digits, x and y in thousandths of the map.
local Nodes = {}
ns.Nodes = Nodes

local SAME = 15             -- yards: closer than this it is the same node
local LINE = { herb = 182, ore = 186 }
Nodes.LINE = LINE

local function own()
    local db = ns.DB()
    if type(db.nodes) ~= "table" then db.nodes = {} end
    return db.nodes
end

local made, madeFor = {}, nil       -- map -> its places, worked out once
local function forget(map) made[map] = nil end

-- { { name, kind, skill, item, x, y, own, c, n, w } } for a map, whatever the character can gather.
function Nodes.All(map)
    local data = ns.Data
    if not data or not data.nodeKinds or not map then return {} end
    if madeFor ~= data then made, madeFor = {}, data end
    if made[map] then return made[map] end
    local list = {}
    local function add(name, x, y, mine)
        local kind = data.nodeKinds[name]
        if not kind then return end
        local c, n, w = ns.Travel.World(map, x, y)
        list[#list + 1] = { name = name, kind = kind.kind, skill = kind.skill or 1, item = kind.item, x = x, y = y, own = mine, c = c, n = n, w = w }
    end
    for name, text in pairs(data.nodes[map] or {}) do
        for x, y in text:gmatch("(%d%d%d)(%d%d%d)") do add(name, x / 1000, y / 1000) end
    end
    local mine = own()[map]
    for name, places in pairs(type(mine) == "table" and mine or {}) do
        for _, p in ipairs(type(places) == "table" and places or {}) do
            if type(p) == "table" and tonumber(p[1]) and tonumber(p[2]) then add(name, p[1], p[2], true) end
        end
    end
    -- where there is no room for all, the player's own come first, then the rarer ones
    table.sort(list, function(a, b)
        if a.own ~= b.own then return a.own == true end
        if a.skill ~= b.skill then return a.skill > b.skill end
        if a.name ~= b.name then return a.name < b.name end
        if a.x ~= b.x then return a.x < b.x end
        return a.y < b.y
    end)
    made[map] = list
    return list
end

-- Only what the settings ask for: the player's own professions, and what they have the skill for.
function Nodes.On(map)
    local skills = {}
    for _, p in ipairs(ns.State.Get().professions) do skills[p.skillLine] = p.skill end
    local everyone, easy, recorded = ns.Option("nodesFor") == "all", ns.Option("nodesEasy"), ns.Option("nodesKnown")
    local list = {}
    for _, node in ipairs(Nodes.All(map)) do
        local skill = skills[LINE[node.kind]]
        if (everyone or skill and (not easy or node.skill <= skill)) and (node.own or recorded) then list[#list + 1] = node end
    end
    return list
end

-- A test for "is there room for this one": none of its own name closer than `same`, none at all closer
-- than `other`. Give it the places in the order of importance.
function Nodes.Room(same, other)
    local cells, size = {}, math.max(same, other)
    return function(name, x, y)
        local cx, cy = math.floor(x / size), math.floor(y / size)
        for i = cx - 1, cx + 1 do
            for j = cy - 1, cy + 1 do
                for _, p in ipairs(cells[i * 100000 + j] or {}) do
                    local far = p[1] == name and same or other
                    if (p[2] - x) ^ 2 + (p[3] - y) ^ 2 < far * far then return false end
                end
            end
        end
        local key = cx * 100000 + cy
        cells[key] = cells[key] or {}
        table.insert(cells[key], { name, x, y })
        return true
    end
end

-- Is there anything to show for this character? (without the data: do they gather at all)
function Nodes.Wanted()
    if ns.Option("nodesFor") == "all" then return true end
    for _, p in ipairs(ns.State.Get().professions) do
        if p.skillLine == LINE.herb or p.skillLine == LINE.ore then return true end
    end
    return false
end

local function near(a, b)
    if a.c and a.c == b.c then return (a.n - b.n) ^ 2 + (a.w - b.w) ^ 2 <= SAME ^ 2 end
    return (a.x - b.x) ^ 2 + (a.y - b.y) ^ 2 <= .005 ^ 2
end

-- One was gathered here. True when it is new to the player's own list.
function Nodes.Found(name, map, x, y)
    if not ns.Data or not ns.Data.nodeKinds or not ns.Data.nodeKinds[name] or not map or not x or not y then return false end
    local c, n, w = ns.Travel.World(map, x, y)
    local here = { x = x, y = y, c = c, n = n, w = w }
    for _, node in ipairs(Nodes.All(map)) do
        if node.own and node.name == name and near(node, here) then return false end
    end
    local all = own()
    if type(all[map]) ~= "table" then all[map] = {} end
    if type(all[map][name]) ~= "table" then all[map][name] = {} end
    table.insert(all[map][name], { math.floor(x * 10000 + .5) / 10000, math.floor(y * 10000 + .5) / 10000 })
    forget(map)
    return true
end

function Nodes.Count()
    local n = 0
    for _, names in pairs(own()) do
        for _, places in pairs(type(names) == "table" and names or {}) do n = n + (type(places) == "table" and #places or 0) end
    end
    return n
end

function Nodes.Forget()
    ns.DB().nodes = nil
    made = {}
end

ns.On("LOOT_READY", function()
    if not ns.Option("nodesLearn") then return end
    local object = ns.Game.LootedObject()
    if not object or not ns.Data and not (Nodes.Wanted() and ns.UI and ns.UI.EnsureData()) then return end
    local name = ns.Data.objs and ns.Data.objs[object] and ns.Data.objs[object].name
    if not name then return end
    local zone = ns.Game.Zone()
    if zone.inInstance then return end
    if Nodes.Found(name, zone.map, zone.x, zone.y) and ns.UI and ns.UI.NodePins then ns.UI.NodePins.Refresh() end
end)
