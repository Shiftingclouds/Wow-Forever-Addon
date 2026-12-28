local ADDON, ns = ...

-- "Collect 20 Copper Ore": what the player wants to have, for this character. Bags and bank count.
local Goals = {}
ns.Goals = Goals

local MOST, LARGEST = 10, 9999
local function saved() return ns.State.Mine("goals") end

local function find(item)
    for i, g in ipairs(saved()) do if g.item == item then return i, g end end
end

function Goals.Want(item)
    local _, g = find(item)
    return g and g.want or nil
end

-- want: how many to have; 0 or less takes it off. False when there are too many already.
function Goals.Set(item, want)
    local i, g = find(item)
    want = math.min(LARGEST, math.floor(tonumber(want) or 0))
    if want <= 0 then
        if i then table.remove(saved(), i) end
        return true
    end
    if g then
        g.want, g.told = want, nil
        return true
    end
    if #saved() >= MOST then return false end
    table.insert(saved(), { item = item, want = want })
    return true
end

-- { { item, name, want, have, done } } in the order they were made
function Goals.List()
    local rows = {}
    for _, g in ipairs(saved()) do
        if type(g) == "table" and type(g.item) == "number" and type(g.want) == "number" then
            local have = ns.Counts.Have(g.item)
            local n = have.bags + have.bank
            rows[#rows + 1] = { item = g.item, name = ns.Recipes.ItemName(g.item), want = g.want, have = n, done = n >= g.want }
        end
    end
    return rows
end

-- The names of those that became complete since the last look.
function Goals.News()
    local names = {}
    for _, row in ipairs(Goals.List()) do
        local _, g = find(row.item)
        if row.done and not g.told then names[#names + 1] = row.want .. " " .. row.name end
        g.told = row.done or nil
    end
    return names
end

-- "20 copper ore", "copper ore 20", "copper ore" -> item, want; nil and why not
function Goals.Read(text)
    local n, name = text:match("^(%d+)%s*x?%s+(.+)$")
    if not n then name, n = text:match("^(.-)%s+x?(%d+)$") end
    name = (name or text):lower():match("^%s*(.-)%s*$")
    if name == "" then return nil, "Say what to collect: /fc track 20 copper ore" end
    local best, called, useful
    for id, item in pairs(ns.Data.items) do
        local this = not item.hidden and item.name and item.name:lower()
        if this and this:find(name, 1, true) then
            -- the very name, else a material before what is made, else the shortest that has the words in it
            local rank = this == name and 2 or (ns.Data.usedIn or {})[id] and 1 or 0
            if not best or rank > useful or rank == useful and (#this < #called or #this == #called and id < best) then
                best, called, useful = id, this, rank
            end
        end
    end
    if not best then return nil, "No item called \"" .. name .. "\"." end
    return best, tonumber(n) or 20
end
