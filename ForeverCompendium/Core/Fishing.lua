local ADDON, ns = ...

-- The fishing helper: what the one button does next (take the pole, put on a lure, cast), and what was
-- caught, today and ever.
local Fishing = {}
ns.Fishing = Fishing

Fishing.LINE, Fishing.SPELL = 356, 7620
-- lure -> what it adds, the skill it asks for
local LURES = { { 6533, 100, 100 }, { 7307, 75, 100 }, { 6532, 75, 100 }, { 6530, 50, 50 }, { 6811, 50, 50 }, { 6529, 25, 1 } }
-- pole -> what it adds to the skill; the rest add nothing that is known
local POLES = { [19970] = 35, [19022] = 25, [6367] = 20, [6366] = 15, [6365] = 5, [12225] = 3 }
local TRIES = 2             -- a lure that does not show on the pole this often: this game does not tell

local tries, putOn = 0, nil

function Fishing.Skill()
    local p = ns.State.Profession(Fishing.LINE)
    return p and p.skill or 0, p and p.max or 0
end

-- The best pole in the bags, or nil.
function Fishing.Pole()
    local best, most
    for _, stack in ipairs(ns.Game.BagStacks()) do
        if ns.Game.IsPole(stack.item) then
            local adds = POLES[stack.item] or 0
            if not best or adds > most then best, most = stack.item, adds end
        end
    end
    return best
end

function Fishing.Lure()
    local skill = Fishing.Skill()
    for _, lure in ipairs(LURES) do
        if skill >= lure[3] and ns.Game.BagCount(lure[1]) > 0 then return lure[1], lure[2] end
    end
end

-- What a click does now: "pole", item; "lure", item; "cast"; or nil without a pole.
function Fishing.Next()
    if not ns.Game.PoleWorn() then
        local pole = Fishing.Pole()
        if pole then return "pole", pole end
        return nil
    end
    if ns.Option("fishLure") and tries < TRIES and not ns.Game.LureLeft() then
        local lure = Fishing.Lure()
        if lure then return "lure", lure end
    end
    return "cast"
end

-- The button put a lure on: if the pole never shows one, the button stops asking for it.
function Fishing.LurePut(now)
    if putOn and now - putOn < 8 then return end
    putOn, tries = now, tries + 1
end
function Fishing.LureSeen() if ns.Game.LureLeft() then tries = 0 end end

local session = { n = 0, items = {} }
local last

local function book(map)
    local db = ns.DB()
    if type(db.fishLog) ~= "table" then db.fishLog = {} end
    if type(db.fishLog[map]) ~= "table" then db.fishLog[map] = { n = 0, i = {} } end
    return db.fishLog[map]
end

-- One catch: { { item, count } }. The game may say it twice.
function Fishing.Catch(items, map, now)
    if #items == 0 or last and now - last < 1.5 then return false end
    last = now
    local log = map and book(map)
    session.n = session.n + 1
    session.since = session.since or now
    if log then log.n = log.n + 1 end
    for _, it in ipairs(items) do
        session.items[it.item] = (session.items[it.item] or 0) + it.count
        if log then log.i[it.item] = (log.i[it.item] or 0) + it.count end
    end
    return true
end

local function worth(items)
    local sum = 0
    for item, n in pairs(items) do sum = sum + n * math.max(ns.Prices.Quote(item) or 0, ns.Game.SellPrice(item) or 0) end
    return sum
end

local function ranked(items)
    local list = {}
    for item, n in pairs(items) do if type(n) == "number" then list[#list + 1] = { item = item, n = n } end end
    table.sort(list, function(a, b)
        if a.n ~= b.n then return a.n > b.n end
        return a.item < b.item
    end)
    return list
end

-- { n, worth, items = { { item, n } } } since login
function Fishing.Session() return { n = session.n, worth = worth(session.items), items = ranked(session.items) } end

-- Every water, the most fished first: { map, n, worth, items }
function Fishing.Log()
    local rows = {}
    for map, log in pairs(type(ns.DB().fishLog) == "table" and ns.DB().fishLog or {}) do
        if type(log) == "table" and type(log.n) == "number" and type(log.i) == "table" then
            rows[#rows + 1] = { map = map, n = log.n, worth = worth(log.i), items = ranked(log.i) }
        end
    end
    table.sort(rows, function(a, b)
        if a.n ~= b.n then return a.n > b.n end
        return a.map < b.map
    end)
    return rows
end

function Fishing.Forget()
    ns.DB().fishLog = nil
    session = { n = 0, items = {} }
end

ns.On("LOOT_READY", function()
    local items = ns.Game.Caught()
    if items and Fishing.Catch(items, ns.Game.Zone().map, GetTime and GetTime() or 0) and ns.UI and ns.UI.FishBar then ns.UI.FishBar.Refresh() end
end)

-- A louder splash: while the line is out, music and wind are off and the effects at full. What the
-- player had is saved first, and put back even after a crash.
local QUIET = { Sound_MusicVolume = "0", Sound_AmbienceVolume = "0", Sound_SFXVolume = "1" }
function Fishing.Sound(loud)
    local db = ns.DB()
    if loud then
        if not ns.Option("fishLoud") or db.fishSound then return end
        db.fishSound = {}
        for name, value in pairs(QUIET) do
            db.fishSound[name] = ns.Game.CVar(name)
            if db.fishSound[name] then ns.Game.SetCVar(name, value) end
        end
    elseif type(db.fishSound) == "table" then
        for name, value in pairs(db.fishSound) do if QUIET[name] then ns.Game.SetCVar(name, value) end end
        db.fishSound = nil
    end
end
local function isFishing(unit, spell)
    if ns.Game.Plain(unit) ~= "player" then return false end
    local name = ns.Game.SpellName(ns.Game.Plain(spell))
    return name ~= nil and name == ns.Game.SpellName(Fishing.SPELL)
end
ns.On("UNIT_SPELLCAST_CHANNEL_START", function(unit, _, spell) if isFishing(unit, spell) then Fishing.Sound(true) end end)
ns.On("UNIT_SPELLCAST_CHANNEL_STOP", function(unit)
    if ns.Game.Plain(unit) == "player" then Fishing.Sound(false) end
end)
ns.On("PLAYER_LOGIN", function() Fishing.Sound(false) end)
ns.On("PLAYER_LOGOUT", function() Fishing.Sound(false) end)
