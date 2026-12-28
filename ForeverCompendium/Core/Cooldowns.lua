local ADDON, ns = ...

-- Recipes that can be used once in hours or days (transmutes, Mooncloth), for all the player's
-- characters: when each is ready again. Saved as a time of day, so an alt can read it days later.
local Cooldowns = {}
ns.Cooldowns = Cooldowns

local SHORT = 300           -- seconds: anything ready sooner is not worth a note
local FRESH = 5             -- after a craft the game may answer late

local function saved() return ns.State.Mine("cooldowns") end

-- The recipes with one this character knows.
local function mine()
    local list = {}
    for _, p in ipairs(ns.State.Get().professions) do
        for _, r in ipairs(ns.Data and ns.Recipes.ForProfession(p.skillLine) or {}) do
            if r.cooldown and r.cooldown > SHORT and ns.State.Knows(r.spell) then list[#list + 1] = r end
        end
    end
    return list
end

local crafted = {}          -- spell -> when it was made in this session

-- Ask the game. sure: the profession whose window is open, for which "nothing" means ready.
function Cooldowns.Read(now, sure)
    if not ns.Data then return end
    local all = saved()
    for _, r in ipairs(mine()) do
        local left = ns.Game.RecipeCooldown(r.spell)
        if left and left > SHORT then all[r.spell] = math.floor(now + left + .5)
        elseif all[r.spell] == nil then all[r.spell] = 0        -- known, and ready
        elseif sure == r.skillLine and left == 0 and now - (crafted[r.spell] or 0) > FRESH then all[r.spell] = 0 end
    end
end

-- A craft was finished. All transmutes wait together.
function Cooldowns.Made(spell, now)
    local r = ns.Data and ns.Recipes.Get(spell)
    if not r or not r.cooldown or r.cooldown <= SHORT then return false end
    local all = saved()
    all[spell], crafted[spell] = now + r.cooldown, now
    if (r.name or ""):find("^Transmute") then
        for _, other in ipairs(mine()) do
            if other.name:find("^Transmute") then
                all[other.spell], crafted[other.spell] = math.max(all[other.spell] or 0, now + math.min(r.cooldown, other.cooldown)), now
            end
        end
    end
    return true
end

-- Every character's, what is ready first: { who, key, me, spell, name, skillLine, ready, left, n }.
-- Transmutes that wait together are one line (n of them).
function Cooldowns.List(now)
    local rows, me = {}, ns.Game.Character()
    for key, all in pairs(type(ns.DB().cooldowns) == "table" and ns.DB().cooldowns or {}) do
        local together = {}
        local spells = {}
        for spell in pairs(type(all) == "table" and all or {}) do if type(spell) == "number" then spells[#spells + 1] = spell end end
        table.sort(spells)
        for _, spell in ipairs(spells) do
            local r, ready = ns.Recipes.Get(spell), tonumber(all[spell])
            if r and ready then
                ready = ready <= now and 0 or ready
                local transmute = r.name:find("^Transmute") ~= nil
                local group = transmute and together[math.floor(ready / 60)]
                if group then
                    group.n = group.n + 1
                    group.name = "Transmutes (" .. group.n .. ")"
                else
                    local row = { who = key:match("^(.-)%-[^%-]*$") or key, key = key, me = key == me, spell = spell, name = r.name,
                        skillLine = r.skillLine, ready = ready, left = math.max(0, ready - now), n = 1 }
                    rows[#rows + 1] = row
                    if transmute then together[math.floor(ready / 60)] = row end
                end
            end
        end
    end
    table.sort(rows, function(a, b)
        if a.left ~= b.left then return a.left < b.left end
        if a.key ~= b.key then return a.key < b.key end
        return a.spell < b.spell
    end)
    return rows
end

-- Is there something to tell? (asked before the data is loaded for it)
local function due(now)
    local db = ns.DB()
    for key, all in pairs(type(db.cooldowns) == "table" and db.cooldowns or {}) do
        for spell, ready in pairs(type(all) == "table" and all or {}) do
            if type(ready) == "number" and ready > 0 and ready <= now
                and (type(db.cooldownTold) ~= "table" or db.cooldownTold[key .. "#" .. spell] ~= ready) then return true end
        end
    end
    return false
end

-- What became ready since the last look; each is told once.
function Cooldowns.News(now)
    local db, news = ns.DB(), {}
    if type(db.cooldownTold) ~= "table" then db.cooldownTold = {} end
    for key, all in pairs(type(db.cooldowns) == "table" and db.cooldowns or {}) do
        for spell, ready in pairs(type(all) == "table" and all or {}) do
            local id = key .. "#" .. spell
            if type(ready) == "number" and ready > 0 and ready <= now and db.cooldownTold[id] ~= ready then
                db.cooldownTold[id] = ready
                local r = ns.Data and ns.Recipes.Get(spell)
                if r then
                    local name = r.name:find("^Transmute") and "Transmutes" or r.name
                    news[(key == ns.Game.Character() and "" or (key:match("^(.-)%-[^%-]*$") or key) .. ": ") .. name] = true
                end
            end
        end
    end
    local list = {}
    for text in pairs(news) do list[#list + 1] = text end
    table.sort(list)
    return list
end

-- "ready", "2 h 10", "3 d 4 h"
function Cooldowns.Words(left)
    if left <= 0 then return "ready" end
    local m = math.ceil(left / 60)
    if m < 60 then return m .. " min" end
    if m < 1440 then return ("%d h %02d"):format(math.floor(m / 60), m % 60) end
    return ("%d d %d h"):format(math.floor(m / 1440), math.floor(m % 1440 / 60))
end

local function clock() return time and time() or 0 end
local function look(sure)
    if not ns.Data and not (ns.Option("cooldownAlert") and due(clock()) and not ns.Game.InCombat() and ns.UI and ns.UI.EnsureData()) then return end
    Cooldowns.Read(clock(), sure)
    local news = Cooldowns.News(clock())
    if #news > 0 and ns.Option("cooldownAlert") and ns.UI and ns.UI.Toast then
        ns.UI.Toast.Show("cooldown", "Ready again", table.concat(news, ", "), "alchemy", function() ns.UI.Tracker.Open("cooldowns") end)
    end
end
Cooldowns.Look = look

ns.On("UNIT_SPELLCAST_SUCCEEDED", function(unit, _, spell)
    if ns.Game.Plain(unit) ~= "player" or not ns.Data then return end
    spell = ns.Game.Plain(spell)
    if type(spell) == "number" and Cooldowns.Made(spell, clock()) then
        C_Timer.After(2, function() ns.Guarded("cooldowns", look) end)
    end
end)
-- the game has no event for it: it is looked at when something else happens, twice a minute at most
local last
local function now_and_then()
    local t = clock()
    if last and t - last < 30 then return end
    last = t
    look()
end
ns.On("PLAYER_LOGIN", function() C_Timer.After(10, function() ns.Guarded("cooldowns", look) end) end)
ns.On("TRADE_SKILL_LIST_UPDATE", function()
    local open = ns.Game.OpenProfession()
    if open then look(open) end
end)
for _, event in ipairs({ "BAG_UPDATE_DELAYED", "ZONE_CHANGED", "ZONE_CHANGED_NEW_AREA", "PLAYER_REGEN_ENABLED", "PLAYER_UPDATE_RESTING" }) do
    ns.On(event, now_and_then)
end
