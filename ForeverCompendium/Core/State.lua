local ADDON, ns = ...

-- A snapshot of the character, refreshed from ns.Game. Game-free: it reads
-- ns.Game and ns.Data at call time, and every game read is guarded.
local State = {}
ns.State = State

local snapshot = { level = 0, zone = {}, professions = {} }
local listeners = {}
local lastSignature

-- Call a Game function if present; empty on a missing function or an error.
local function read(name, empty, ...)
    local game = ns.Game
    local fn = game and game[name]
    if fn == nil then return empty end
    local ok, value = pcall(fn, ...)
    if not ok or value == nil then return empty end
    return value
end

local function copyProfessions(list)
    local out = {}
    for i = 1, #list do
        local p = list[i]
        out[#out + 1] = { skillLine = p.skillLine, name = p.name, skill = p.skill or 0, max = p.max or 0 }
    end
    return out
end

local function copyZone(z)
    return {
        map = z.map, name = z.name, subzone = z.subzone, x = z.x, y = z.y,
        inInstance = z.inInstance and true or false, instanceName = z.instanceName,
    }
end

local function signature(s)
    local parts = { s.level, s.openProfession or "", s.quest or "", s.pinned or "", s.pinnedCrafts, s.faction or "" }
    local z = s.zone
    parts[#parts + 1] = table.concat({
        z.map or "", z.name or "", z.subzone or "", tostring(z.inInstance), z.instanceName or "",
        z.x and math.floor(z.x * 100) or "", z.y and math.floor(z.y * 100) or "",
    }, ",")
    for _, p in ipairs(s.professions) do
        parts[#parts + 1] = p.skillLine .. ":" .. p.skill .. "/" .. p.max
    end
    return table.concat(parts, "|")
end

function State.Get()
    snapshot.pinned = ns.DB().pinnedRecipe
    snapshot.pinnedCrafts = ns.Recipes.BatchSize(ns.DB().pinnedCrafts)
    return snapshot
end

function State.OnChange(fn)
    listeners[#listeners + 1] = fn
end

function State.Refresh()
    local level = read("Level", 0)
    snapshot = {
        level = type(level) == "number" and level or 0,
        zone = copyZone(read("Zone", {})),
        professions = copyProfessions(read("Professions", {})),
        openProfession = read("OpenProfession", nil),
        quest = read("TrackedQuestTitle", nil),
        faction = read("Faction", nil),
        pinned = ns.DB().pinnedRecipe,
        pinnedCrafts = ns.Recipes.BatchSize(ns.DB().pinnedCrafts),
    }
    local sig = signature(snapshot)
    if sig == lastSignature then return end
    lastSignature = sig
    for i = 1, #listeners do
        local ok, err = pcall(listeners[i])
        if not ok then
            ns.ReportOnce("state listener|" .. tostring(err),
                "Forever Compendium: error in a state listener: " .. tostring(err))
        end
    end
end

function State.Profession(skillLine)
    for _, p in ipairs(snapshot.professions) do
        if p.skillLine == skillLine then return p end
    end
    return nil
end

-- { [spellID] = true } for this profession's recipes the character knows.
-- Does the character know this one recipe? (State.Known asks about a whole profession.)
function State.Knows(spell)
    return read("KnowsSpell", false, spell) and true or false
end

function State.Known(skillLine)
    local known = {}
    local data = ns.Data
    local list = data and data.byProfession and data.byProfession[skillLine]
    if not list then return known end
    for i = 1, #list do
        if read("KnowsSpell", false, list[i]) then known[list[i]] = true end
    end
    return known
end
