local ADDON, ns = ...

-- A snapshot of the character, refreshed from ns.Game, and what is saved for
-- this character alone. Game-free: it reads ns.Game and ns.Data at call time,
-- and every game read is guarded.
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

-- What is saved for this character alone -------------------------------------

-- The saved variables are one table for the whole account. The pin
-- (db.pins), the farm runs (db.farmHistory) and the learned flight points
-- (db.flightPoints) belong to one character, each under its own key.
local UNNAMED = "local"    -- the key while the game has not named the character

local function tableIn(t, name)
    if type(t[name]) ~= "table" then t[name] = {} end
    return t[name]
end

-- Data saved before it was kept per character, or under a key two characters
-- could share, goes to the first character that logs in: once, by moving it.
local function takeOver(key)
    local db = ns.DB()
    if db.pinnedRecipe ~= nil then
        if type(db.pinnedRecipe) == "number" then
            tableIn(db, "pins")[key] = { recipe = db.pinnedRecipe, crafts = db.pinnedCrafts }
        end
        db.pinnedRecipe, db.pinnedCrafts = nil, nil
    end
    for _, name in ipairs({ "farmHistory", "flightPoints" }) do
        local all = db[name]
        for _, old in ipairs({ read("FormerCharacter", UNNAMED), UNNAMED }) do
            if type(all) == "table" and old ~= key and all[old] ~= nil and all[key] == nil then
                all[key], all[old] = all[old], nil
            end
        end
    end
    -- The first version took every point of a flight map for a learned one, so
    -- what it saved cannot be told from a guess. Without it the routes assume
    -- every point again, and say so, until the next flight master.
    db.taxiKnown = nil
end

-- This character's key, or nil; whatever still waits for an owner is its own.
local function owner()
    local key = read("Character", nil)
    if key then takeOver(key) end
    return key
end

-- This character's part of a saved table ("farmHistory", "flightPoints"),
-- made on first use.
function State.Mine(name)
    local key = owner() or UNNAMED
    return tableIn(tableIn(ns.DB(), name), key)
end

-- This character's pin: the recipe and how many crafts; nil without one. A pin
-- made while the game has not named the character waits in the old place.
function State.Pin()
    local key, db = owner(), ns.DB()
    local recipe, crafts = db.pinnedRecipe, db.pinnedCrafts
    if key then
        local pin = type(db.pins) == "table" and db.pins[key]
        if type(pin) ~= "table" then return nil end
        recipe, crafts = pin.recipe, pin.crafts
    end
    if type(recipe) ~= "number" then return nil end   -- a damaged file
    return recipe, crafts
end

-- Pin a recipe and a number of crafts for this character; nil unpins.
function State.SetPin(recipe, crafts)
    if recipe == nil then crafts = nil end
    local key, db = owner(), ns.DB()
    if key then
        tableIn(db, "pins")[key] = recipe and { recipe = recipe, crafts = crafts } or nil
    else
        db.pinnedRecipe, db.pinnedCrafts = recipe, crafts
    end
end

-- The snapshot ---------------------------------------------------------------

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

local function putPin(s)
    local recipe, crafts = State.Pin()
    s.pinned, s.pinnedCrafts = recipe, ns.Recipes.BatchSize(crafts)
end

function State.Get()
    putPin(snapshot)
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
        class = read("Class", nil),
    }
    putPin(snapshot)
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
