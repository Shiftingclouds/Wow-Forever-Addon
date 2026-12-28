local ADDON, ns = ...

-- What the addon learns from the player's own play (owner's request, 2026-12-28): how long a quest
-- took, what creatures really dropped, and what an hour in a zone brought. It is kept for the whole
-- account, so an alt has what the main found out. Nothing leaves the computer.
local Learn = {}
ns.Learn = Learn

local PAUSE = 480           -- seconds: nothing happened for longer than this was a break
local LONG_AGO = 180        -- between two corpses: more than this was not farming
local ONE = 15              -- what the first corpse after a break counts for
local ENOUGH = 5            -- quests timed before the estimates of the others follow
local SURE = 600            -- seconds in a zone before it says anything an hour

local function saved(name)
    local db = ns.DB()
    if type(db[name]) ~= "table" then db[name] = {} end
    return db[name]
end

function Learn.On() return not ns.DB().learnOff end

-- Quests -------------------------------------------------------------------------------------------

-- The time that passes goes to the quest that moved on: from one step to the next of any quest, it was
-- spent on that one. So quests done side by side share their time, and it adds up to what was played.
-- The way back is shared by all that were ready to hand in.
local last, seen, away       -- the last step; quest -> how far it was; not at the keyboard

local function open() return ns.State.Mine("questClock") end

local function gap(now)
    local passed = last and not away and math.max(0, now - last) or 0
    last = now
    return math.min(passed, PAUSE)
end

local function give(quests, seconds)
    local running = open()
    for _, id in ipairs(quests) do
        if running[id] then running[id] = running[id] + seconds / #quests end
    end
end

function Learn.Accepted(id, now)
    gap(now)                    -- the way to the giver belongs to no quest
    if not Learn.On() then return end
    open()[id] = 0
    if seen then seen[id] = 0 end
end

-- progress: { [quest] = how much of it is done }, every quest in the log.
function Learn.Progress(progress, now)
    if not seen then seen = progress return end      -- after login: where everything stood
    local moved = {}
    for id, done in pairs(progress) do
        if done > (seen[id] or 0) then moved[#moved + 1] = id end
    end
    seen = progress
    if #moved > 0 and Learn.On() then give(moved, gap(now)) end
end

-- ready: the quests that could be handed in, this one with them.
function Learn.TurnedIn(id, ready, now)
    if not Learn.On() then return end
    local all = { id }
    for other in pairs(ready) do if other ~= id then all[#all + 1] = other end end
    give(all, gap(now))
    local running = open()
    local took = running[id]
    running[id] = nil
    if type(took) ~= "number" or took < 5 then return end
    local quests = saved("learnedQuests")
    local q = type(quests[id]) == "table" and quests[id] or { n = 0, s = 0 }
    q.n, q.s = q.n + 1, math.floor(q.s + took + .5)
    quests[id] = q
end

function Learn.Dropped(id) open()[id] = nil end

function Learn.Away(isAway, now)
    if isAway then gap(now) elseif away then last = now end
    away = isAway or nil
end

-- A login: what happened before it is no time spent.
function Learn.Reset(now) last, seen, away = now, nil, nil end

-- seconds a quest took on average, and how many times it was done; nil when never.
function Learn.QuestTime(id)
    local q = saved("learnedQuests")[id]
    if type(q) ~= "table" or type(q.s) ~= "number" or type(q.n) ~= "number" or q.n < 1 then return nil end
    return q.s / q.n, q.n
end

-- How this player's times compare to the estimates: .5 is twice as fast. 1 until there are enough.
-- estimate(id) -> seconds or nil.
function Learn.Factor(estimate)
    local ratios = {}
    for id in pairs(saved("learnedQuests")) do
        local mine, guess = Learn.QuestTime(id), estimate(id)
        if mine and guess and guess > 0 then ratios[#ratios + 1] = mine / guess end
    end
    if #ratios < ENOUGH then return 1, #ratios end
    table.sort(ratios)
    return math.max(.2, math.min(3, ratios[math.ceil(#ratios / 2)])), #ratios
end

-- Loot ---------------------------------------------------------------------------------------------

local looted = {}           -- corpses counted already this session
local lastLoot, lastZone

local function worth(e)
    if e.copper then return e.copper end
    local price = ns.Prices.Quote(e.item)
    return math.max(price or 0, ns.Game.SellPrice(e.item) or 0) * (e.count or 1)
end

-- One loot window: { { guid, npc, item, count } or { guid, npc, copper } }, the map, the time.
-- Only alone: in a group the others take their share.
function Learn.Loot(entries, map, now)
    if not Learn.On() or #entries == 0 then return end
    local drops, fresh, copper = saved("learnedDrops"), {}, 0
    for _, e in ipairs(entries) do
        if e.npc and e.guid and not looted[e.guid] then
            if not fresh[e.guid] then
                fresh[e.guid] = {}
                local d = type(drops[e.npc]) == "table" and drops[e.npc] or { n = 0, i = {} }
                d.n = d.n + 1
                drops[e.npc] = d
            end
            copper = copper + worth(e)
            -- the same item twice on one corpse is one drop
            if e.item and not fresh[e.guid][e.item] then
                fresh[e.guid][e.item] = true
                local items = drops[e.npc].i
                items[e.item] = (items[e.item] or 0) + 1
            end
        end
    end
    local corpses = 0
    for guid in pairs(fresh) do looted[guid], corpses = true, corpses + 1 end
    if corpses == 0 or not map then return end
    local zones = saved("learnedZones")
    local z = type(zones[map]) == "table" and zones[map] or { s = 0, c = 0, n = 0 }
    local passed = lastLoot and lastZone == map and now - lastLoot or math.huge
    z.s = z.s + (passed <= LONG_AGO and passed or ONE)
    z.c, z.n = z.c + copper, z.n + corpses
    zones[map], lastLoot, lastZone = z, now, map
end

-- how often an item dropped, from how many corpses; nil when the creature was never looted.
function Learn.Drops(npc, item)
    local d = saved("learnedDrops")[npc]
    if type(d) ~= "table" or type(d.n) ~= "number" or type(d.i) ~= "table" then return nil end
    return d.i[item] or 0, d.n
end

-- A chance (per cent, known from `sample` loots) with the player's own loots laid over it.
function Learn.Chance(npc, item, pct, sample)
    local got, n = Learn.Drops(npc, item)
    if not n then return pct end
    if not pct then return n >= 10 and 100 * got / n or nil end
    local before = math.max(10, math.min(sample or 10, 200))
    return (pct * before + 100 * got) / (before + n)
end

-- What each zone brought an hour, the best first: { map, rate (copper), seconds, corpses }
function Learn.Zones()
    local rows = {}
    for map, z in pairs(saved("learnedZones")) do
        if type(z) == "table" and type(z.s) == "number" and type(z.c) == "number" and z.s >= SURE then
            rows[#rows + 1] = { map = map, rate = z.c * 3600 / z.s, seconds = z.s, corpses = z.n or 0 }
        end
    end
    table.sort(rows, function(a, b)
        if a.rate ~= b.rate then return a.rate > b.rate end
        return a.map < b.map
    end)
    return rows
end

function Learn.Forget()
    local db = ns.DB()
    db.learnedQuests, db.learnedDrops, db.learnedZones = nil, nil, nil
end

-- What the game tells us -----------------------------------------------------------------------------

local function clock() return GetTime and GetTime() or 0 end
local Game = ns.Game
if not Game then return end

ns.On("PLAYER_LOGIN", function() Learn.Reset(clock()) end)
ns.On("QUEST_ACCEPTED", function(a, b)
    local id = Game.Plain(b) or Game.Plain(a)       -- older clients give the place in the log first
    if type(id) == "number" then Learn.Accepted(id, clock()) end
end)
local waiting
ns.On("QUEST_LOG_UPDATE", function()
    if waiting then return end
    waiting = true
    C_Timer.After(.5, function()
        waiting = false
        ns.Guarded("quest times", function() Learn.Progress(Game.QuestProgress(), clock()) end)
    end)
end)
local handed        -- it leaves the log as well: that is no quest given up
ns.On("QUEST_TURNED_IN", function(id)
    id = Game.Plain(id)
    if type(id) ~= "number" then return end
    handed = id
    local ready = {}
    for quest, state in pairs(Game.QuestLog()) do if state == "ready" then ready[quest] = true end end
    Learn.TurnedIn(id, ready, clock())
end)
ns.On("QUEST_REMOVED", function(id)
    id = Game.Plain(id)
    if type(id) == "number" and id ~= handed then
        -- the two events may come in either order
        C_Timer.After(2, function() if handed ~= id then Learn.Dropped(id) end end)
    end
end)
ns.On("PLAYER_FLAGS_CHANGED", function(unit)
    if Game.Plain(unit) == "player" then Learn.Away(Game.Away(), clock()) end
end)

local skinned       -- when the last hide was cut: what comes next is no loot of the kill
ns.On("UNIT_SPELLCAST_SUCCEEDED", function(unit, _, spell)
    if Game.Plain(unit) ~= "player" or not Learn.On() then return end
    local name = Game.SpellName(Game.Plain(spell))
    if not name then return end
    for _, p in ipairs(ns.State.Get().professions) do
        if p.skillLine == 393 and p.name == name then skinned = clock() end
    end
end)
ns.On("LOOT_READY", function()
    if not Learn.On() or Game.InGroup() or (skinned and clock() - skinned < 3) then return end
    local zone = Game.Zone()
    Learn.Loot(Game.Loot(), zone and not zone.inInstance and zone.map or nil, clock())
end)
