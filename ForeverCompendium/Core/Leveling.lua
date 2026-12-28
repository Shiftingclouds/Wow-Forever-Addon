local ADDON, ns = ...

-- Leveling through quests (owner's request, 2026-12-28): which quests bring the most for the time
-- they take, where to go next, which to leave, and which rewards not to miss. It goes by this
-- character: level, side, race, class, the quests done and those in the log. Times are worked out
-- by the build (tools/fc_tools/quests.py) and good for comparing, not for a clock.
local Leveling = {}
ns.Leveling = Leveling

local TOP = 60
local GOOD, POOR = 1.4, .45     -- times the usual XP a minute at that level: worth a detour; not worth it
local ABOVE = 2                 -- a quest this many levels above the character can still be done
local ALONE = 4                 -- an elite this many levels below the character is no trouble
local AHEAD = 4                 -- how many levels ahead rewards are shown
local GAIN = .05                -- a reward this much better is an upgrade
local HALL = 90                 -- seconds a stop costs whatever one does there
local SLOW = 900                -- seconds of killing for one quest
local CHAIN = 8                 -- how far a chain is followed
-- XP from each level to the next, for the levels to come; the game says what this one takes
local TAKES = { 400, 900, 1400, 2100, 2800, 3600, 4500, 5400, 6500, 7600, 8800, 10100, 11400, 12900, 14400,
    16000, 17700, 19400, 21300, 23200, 25200, 27300, 29400, 31700, 34000, 36400, 38900, 41400, 44300, 47400,
    50800, 54500, 58600, 62800, 67100, 71600, 76100, 80800, 85700, 90700, 95800, 101000, 106300, 111800,
    117500, 123200, 129100, 135100, 141200, 147500, 153900, 160400, 167100, 173900, 180800, 187900, 195000,
    202300, 209800 }

local function count(n, word) return n .. " " .. word .. (n == 1 and "" or "s") end
Leveling.Count = count

-- "12,400"
function Leveling.Number(n)
    local text = tostring(math.floor(n + .5))
    repeat
        local more
        text, more = text:gsub("^(%-?%d+)(%d%d%d)", "%1,%2")
    until more == 0
    return text
end

local function has(mask, id)
    return not mask or not id or math.floor(mask / 2 ^ (id - 1)) % 2 == 1
end

-- Who is asking -----------------------------------------------------------------------------------

local tune      -- below, with the times
function Leveling.Who()
    local s, Game = ns.State.Get(), ns.Game
    tune()
    local xp, most, rested = Game.Experience()
    return { level = s.level, xp = xp, most = most, rested = rested, side = s.faction, class = s.class,
        classID = Game.ClassID(), raceID = Game.RaceID(), done = Game.QuestsDone(), log = Game.QuestLog(),
        zone = s.zone, professions = s.professions, marks = ns.State.Mine("questMarks") }
end

-- Could this character ever do it? Forever's new races have numbers the data cannot be sure of, so
-- a list of races speaks only for the old ones.
local function forMe(q, who)
    if q.side and who.side and q.side ~= who.side then return false end
    if not has(q.classes, who.classID) then return false end
    if q.races and who.raceID and who.raceID <= 8 then
        local mine = false
        for _, race in ipairs(q.races) do mine = mine or race == who.raceID end
        if not mine then return false end
    end
    if q.skill then
        for _, p in ipairs(who.professions or {}) do
            if p.skillLine == q.skill[1] then return p.skill >= q.skill[2] end
        end
        return false
    end
    return true
end

-- Is the way to it open: what comes before is done, and nothing that rules it out.
local function open(q, done, log)
    if q.any then
        local one = false
        for _, id in ipairs(q.any) do one = one or done[id] end
        if not one then return false end
    end
    for _, id in ipairs(q.all or {}) do if not done[id] then return false end end
    for _, id in ipairs(q["not"] or {}) do if done[id] or (log and log[id]) then return false end end
    return true
end

-- What a quest pays --------------------------------------------------------------------------------

-- The share of its XP a quest still pays a character of this level.
function Leveling.Share(quest, level)
    local over = level - quest
    if over <= 5 then return 1 end
    return over >= 10 and .1 or 1 - .2 * (over - 5)
end

local function xpNow(q, level) return q.xp * Leveling.Share(q.level, level) end

-- What the kills for it pay. More than twice the quest's own XP is not counted: that is grinding, and
-- could be done anywhere.
local function kills(q, level)
    if not q.kills or level - q.level > 7 then return 0 end
    return math.min(2 * xpNow(q, level), q.kills * (45 + 5 * q.level))
end

local function guess(q) return (q.took or q.work) + q.walk / 2 end

-- How this player's own times stand to the estimates (ns.Learn): read once for a page.
local factor = 1
local function seconds(id, q)
    return ns.Learn and ns.Learn.QuestTime(id) or guess(q) * factor
end

local function usual(level)
    local par = ns.Data.questPar
    return math.max(1, par and par[math.max(1, math.min(TOP, level))] or 1) / factor
end

function tune()
    if not ns.Learn then return end
    factor = ns.Learn.Factor(function(id)
        local q = ns.Data and ns.Data.quests and ns.Data.quests[id]
        return q and not q.dungeon and guess(q) or nil
    end)
end

-- quest -> the quests that come after it, made once for a data pack
local afterFor, after
local function nextOf(id)
    if afterFor ~= ns.Data.quests then
        afterFor, after = ns.Data.quests, {}
        for quest, q in pairs(afterFor) do
            for _, list in ipairs({ q.any or {}, q.all or {} }) do
                for _, before in ipairs(list) do
                    after[before] = after[before] or {}
                    after[before][#after[before] + 1] = quest
                end
            end
        end
        for _, list in pairs(after) do table.sort(list) end
    end
    return after[id] or {}
end

-- The quests a quest opens, near enough in level to be done on the way, the nearest first.
local function chain(id, who)
    local list, seen, at = {}, { [id] = true }, { id }
    for _ = 1, CHAIN do
        local further = {}
        for _, one in ipairs(at) do
            for _, quest in ipairs(nextOf(one)) do
                local q = ns.Data.quests[quest]
                if not seen[quest] and not who.done[quest] and forMe(q, who) and q.min <= who.level + AHEAD then
                    seen[quest] = true
                    list[#list + 1], further[#further + 1] = quest, quest
                end
            end
        end
        if #further == 0 then break end
        at = further
    end
    return list
end

-- Rewards ------------------------------------------------------------------------------------------

-- Inventory type -> the equipment slots it can go in.
local SLOTS = { [1] = {1}, [2] = {2}, [3] = {3}, [5] = {5}, [6] = {6}, [7] = {7}, [8] = {8}, [9] = {9}, [10] = {10},
    [11] = {11, 12}, [12] = {13, 14}, [13] = {16}, [14] = {17}, [15] = {18}, [16] = {15}, [17] = {16}, [20] = {5},
    [21] = {16}, [22] = {17}, [23] = {17}, [25] = {18}, [26] = {18}, [28] = {18} }
local BAG = 18
-- class -> the heaviest armor it wears (1 cloth to 4 plate; from level 40 the last step), whether it
-- carries a shield, and the weapon kinds it can learn (the game's subclass numbers)
local ABLE = {
    WARRIOR = { 4, true, "0 1 2 3 4 5 6 7 8 10 13 15 16 18" }, PALADIN = { 4, true, "0 1 4 5 6 7 8" },
    HUNTER = { 3, false, "0 1 2 3 6 7 8 10 13 15 18" }, ROGUE = { 2, false, "2 3 4 7 13 15 16 18 0" },
    PRIEST = { 1, false, "4 10 15 19" }, SHAMAN = { 3, true, "0 1 4 5 10 13 15" },
    MAGE = { 1, false, "7 10 15 19" }, WARLOCK = { 1, false, "7 10 15 19" }, DRUID = { 2, false, "4 5 6 10 13 15" },
}

local function canWear(g, who)
    local able = ABLE[who.class or ""]
    if g[7] ~= 0 and not has(g[7], who.classID) then return false end
    if g[1] == BAG then         -- a quiver is for a hunter, a soul bag for a warlock
        return g[2] ~= 11 and not (g[2] == 1 and g[3] == 1) or who.class == (g[2] == 11 and "HUNTER" or "WARLOCK")
    end
    if not able then return true end
    if g[2] == 4 then
        if g[3] == 6 then return able[2] end
        if g[3] < 1 or g[3] > 4 or g[1] == 16 then return true end      -- a ring, a cloak
        local heaviest = able[1]
        if heaviest >= 3 and who.level + AHEAD < 40 then heaviest = heaviest - 1 end
        return g[3] <= heaviest and g[3] >= heaviest - 1
    elseif g[2] == 2 then
        return (" " .. able[3] .. " "):find(" " .. g[3] .. " ", 1, true) ~= nil
    end
    return true
end

-- What a reward is to this character: { item, gain (.12 = 12% better), levels (item levels above
-- what is worn), quality, bag (slots), later (the level to wear it) }; nil when it is of no use.
local function reward(item, who)
    local g = ns.Data.questGear and ns.Data.questGear[item]
    if not g or not canWear(g, who) then return nil end
    local r = { item = item, quality = g[5], later = g[6] > who.level and g[6] or nil }
    if g[1] == BAG then
        r.bag = g[8]
        return g[8] >= 8 and r or nil
    end
    r.gain = ns.Game.UpgradeGain(item)
    if r.gain then return (r.gain >= GAIN) and r or nil end
    local worst
    for _, slot in ipairs(SLOTS[g[1]] or {}) do
        local worn = ns.Game.WornLevel(slot)
        if worn and (not worst or worn < worst) then worst = worn end
    end
    if not worst then return g[5] >= 3 and r or nil end
    r.levels = g[4] - worst
    return r.levels > 0 and r or nil
end

local function betterReward(a, b)
    if not b then return true end
    if (a.gain or 0) ~= (b.gain or 0) then return (a.gain or 0) > (b.gain or 0) end
    if a.quality ~= b.quality then return a.quality > b.quality end
    if (a.levels or a.bag or 0) ~= (b.levels or b.bag or 0) then return (a.levels or a.bag or 0) > (b.levels or b.bag or 0) end
    return a.item < b.item
end

-- The best thing a quest gives this character, or nil.
function Leveling.Reward(q, who)
    local best
    for _, list in ipairs({ q.choice or {}, q.fixed or {} }) do
        for _, item in ipairs(list) do
            local r = reward(item, who)
            if r and betterReward(r, best) then best = r end
        end
    end
    return best
end

-- "Prize": good enough to do the quest for it. A plain green a little better than what is worn is not.
local function prize(r)
    return r and (r.quality >= 3 or (r.gain or 0) >= .1 or (r.bag or 0) >= 10 or (r.levels or 0) >= 6) or false
end

-- The verdict --------------------------------------------------------------------------------------

local why = {}
function why.skip(q, who, now)
    if Leveling.Share(q.level, who.level) <= .4 then return "too low for you now" end
    if q.guess then return "little XP, and nobody recorded what it takes" end
    if q.walk > 1.5 * q.work and q.walk > 150 then
        return ("a long way for %s XP"):format(Leveling.Number(now))
    end
    if q.work > SLOW then return "slow: rare drops or a lot to kill" end
    return ("only %s XP for the time"):format(Leveling.Number(now))
end

-- What to think of a quest: { verdict, xp, pace, reward, opens, why }
--   verdict: "miss" (do not miss it), "best", "good" or "skip"
--   pace: times the usual XP a minute; opens: what the chain behind it leads to
function Leveling.Judge(id, who)
    local q = ns.Data.quests[id]
    local now = xpNow(q, who.level)
    local xp, time = now + kills(q, who.level), seconds(id, q)
    local out = { xp = now, reward = Leveling.Reward(q, who) }
    if ns.Learn then out.mine, out.times = ns.Learn.QuestTime(id) end
    local yard = usual(math.min(q.level, who.level))
    local pace, sumXP, sumTime = xp * 60 / math.max(30, time) / yard, xp, time
    local led, ledTo
    local line = chain(id, who)
    for _, quest in ipairs(line) do
        local n = ns.Data.quests[quest]
        if not n.dungeon and not n.elite then
            sumXP, sumTime = sumXP + xpNow(n, who.level) + kills(n, who.level), sumTime + seconds(quest, n)
        end
        local r = Leveling.Reward(n, who)
        if prize(r) and betterReward(r, led) then led, ledTo = r, quest end
    end
    -- a good chain makes up for a poor first step, unless that step is the slow one
    out.pace = math.max(pace, #line > 0 and (q.took or q.work) <= SLOW and sumXP * 60 / math.max(30, sumTime) / yard or 0)
    out.follows = #line
    if led then out.opens = { reward = led, quest = ledTo } end
    local mark = who.marks and who.marks[id]
    if mark == "skip" then
        out.verdict, out.why = "skip", "your choice"
    elseif prize(out.reward) or (q.own and q.classes) then
        out.verdict = "miss"
        if not prize(out.reward) then out.why = "a quest for your class" end
    elseif mark == "do" then
        out.verdict, out.why = "good", "your choice"
    elseif out.pace >= GOOD and Leveling.Share(q.level, who.level) > .4 then
        out.verdict = "best"
    elseif q.dungeon and Leveling.Share(q.level, who.level) > .4 then
        out.verdict = "good"            -- one run does them all: the way there is no reason against it
    elseif not led and (out.pace < POOR or Leveling.Share(q.level, who.level) <= .4) then
        out.verdict, out.why = "skip", why.skip(q, who, now)
    else
        out.verdict = "good"
    end
    return out
end

-- Mark a quest as one to do or to skip whatever the page thinks; the same mark again takes it off.
function Leveling.Mark(id, mark)
    local marks = ns.State.Mine("questMarks")
    marks[id] = marks[id] ~= mark and mark or nil
end

-- Lists --------------------------------------------------------------------------------------------

local function tooHard(q, level)
    return q.level > level + ABOVE or (q.elite and q.level > level - ALONE) or false
end

-- What this character can take now, or could before long. `ahead`: levels to look ahead.
local function takeable(who, ahead)
    local list = {}
    for id, q in pairs(ns.Data.quests or {}) do
        if not who.done[id] and q.min <= who.level + (ahead or 0) and forMe(q, who) then list[#list + 1] = id end
    end
    table.sort(list)
    return list
end

local function row(id, who, judged)
    local q = ns.Data.quests[id]
    return { quest = id, q = q, log = who.log[id], open = open(q, who.done, who.log), hard = tooHard(q, who.level),
        soon = q.min > who.level and q.min or nil, judge = judged or Leveling.Judge(id, who) }
end

-- The quests in the log: ready to hand in first, then the ones that pay most for their time.
function Leveling.Log(who)
    local rows, ready = {}, 0
    for id, state in pairs(who.log) do
        if ns.Data.quests[id] then
            rows[#rows + 1] = row(id, who)
            if state == "ready" then ready = ready + rows[#rows].judge.xp end
        end
    end
    table.sort(rows, function(a, b)
        if a.log ~= b.log then return a.log == "ready" end
        if a.judge.pace ~= b.judge.pace then return a.judge.pace > b.judge.pace end
        return a.quest < b.quest
    end)
    return rows, ready
end

-- What the quest givers of a place have for this character and is worth taking; inside(place) says
-- whether somebody stands there.
function Leveling.Offered(who, inside)
    local rows = {}
    for _, id in ipairs(takeable(who)) do
        local q = ns.Data.quests[id]
        if q.start and not who.log[id] and inside(q.start) and not tooHard(q, who.level) and open(q, who.done, who.log)
            and Leveling.Share(q.level, who.level) > .4 then
            local judged = Leveling.Judge(id, who)
            if judged.verdict ~= "skip" then rows[#rows + 1] = row(id, who, judged) end
        end
    end
    return rows
end

-- Rewards worth a quest, now and a few levels ahead: the biggest gain first. A chain is listed by the
-- quest that gives the thing.
function Leveling.Prizes(who)
    local rows = {}
    for _, id in ipairs(takeable(who, AHEAD)) do
        local q = ns.Data.quests[id]
        local r = Leveling.Reward(q, who)
        if q.level <= who.level + AHEAD and (prize(r) or (q.own and q.classes and q.level > who.level - 15)) then
            rows[#rows + 1] = row(id, who)
        end
    end
    table.sort(rows, function(a, b)
        local x, y = a.judge.reward, b.judge.reward
        if prize(x) ~= prize(y) then return prize(x) end
        if x and y and x.item ~= y.item then return betterReward(x, y) end
        if a.q.level ~= b.q.level then return a.q.level < b.q.level end
        return a.quest < b.quest
    end)
    return rows
end

-- What can be taken now and is not worth it; what is in the log first, it takes up a place there.
function Leveling.Skips(who)
    local rows = {}
    for _, id in ipairs(takeable(who)) do
        local q = ns.Data.quests[id]
        if (who.log[id] or open(q, who.done, who.log)) and not q.dungeon and q.level > who.level - 12
            and q.level <= who.level + AHEAD then
            local judged = Leveling.Judge(id, who)
            if judged.verdict == "skip" then rows[#rows + 1] = row(id, who, judged) end
        end
    end
    table.sort(rows, function(a, b)
        if (a.log ~= nil) ~= (b.log ~= nil) then return a.log ~= nil end
        local here, there = a.q.start and a.q.start.map == who.zone.map, b.q.start and b.q.start.map == who.zone.map
        if here ~= there then return here or false end
        if a.q.level ~= b.q.level then return a.q.level > b.q.level end
        return a.quest < b.quest
    end)
    return rows
end

-- Dungeon quests by dungeon: worth collecting before a run. { { name, level, xp, rows } }
function Leveling.Dungeons(who)
    local by, list = {}, {}
    for _, id in ipairs(takeable(who, AHEAD)) do
        local q = ns.Data.quests[id]
        if q.dungeon and Leveling.Share(q.level, who.level) > .4 and q.level <= who.level + 2 * AHEAD then
            local d = by[q.dungeon]
            if not d then
                d = { name = q.dungeon, xp = 0, level = 0, rows = {} }
                by[q.dungeon], list[#list + 1] = d, d
            end
            local r = row(id, who)
            d.rows[#d.rows + 1], d.xp, d.level = r, d.xp + r.judge.xp, d.level + q.level
        end
    end
    for _, d in ipairs(list) do
        d.level = d.level / #d.rows
        table.sort(d.rows, function(a, b)
            if a.open ~= b.open then return a.open end
            if a.q.level ~= b.q.level then return a.q.level < b.q.level end
            return a.quest < b.quest
        end)
    end
    table.sort(list, function(a, b)
        local x, y = math.abs(a.level - who.level), math.abs(b.level - who.level)
        if x ~= y then return x < y end
        return a.name < b.name
    end)
    return list
end

-- The route ----------------------------------------------------------------------------------------

-- What a level takes. The game says it for this one; the others follow the same scale.
local function takes(level, who)
    local scale = who.most > 0 and TAKES[who.level] and who.most / TAKES[who.level] or 1
    return (TAKES[level] or math.huge) * scale
end

local function gain(at, xp, who)
    at.xp = at.xp + xp
    while at.level < TOP and at.xp >= takes(at.level, who) do
        at.xp = at.xp - takes(at.level, who)
        at.level = at.level + 1
    end
end

-- "Sentinel Hill, Westfall"; a place without a name goes by who stands there.
function Leveling.StopName(hub, giver)
    local zone = ns.Data.maps and ns.Data.maps[hub.map]
    local city = zone and not zone.low
    zone = zone and zone.name or "?"
    if hub.name and hub.name ~= zone then return hub.name .. ", " .. zone end
    return giver and not city and giver .. ", " .. zone or zone
end

-- Everything worth doing at a stop for a character that has come this far, with what opens there on
-- the way: the quests in order, the XP, and the minutes for it.
local function visit(quests, at, who, verdict)
    local took, list, xp, work, far, walk = {}, {}, 0, 0, 0, 0
    local done = setmetatable({}, { __index = function(_, id) return took[id] or at.done[id] end })
    local more = true
    while more do
        more = false
        for _, id in ipairs(quests) do
            local q = ns.Data.quests[id]
            if not done[id] and not who.log[id] and q.min <= at.level and not tooHard(q, at.level)
                and Leveling.Share(q.level, at.level) > .4 and open(q, done, who.log) and verdict(id) ~= "skip" then
                took[id], more, list[#list + 1] = true, true, id
                xp = xp + xpNow(q, at.level) + kills(q, at.level)
                local mine = ns.Learn and ns.Learn.QuestTime(id)
                if mine then work = work + mine         -- the way is in it
                else
                    work = work + (q.took or q.work) * factor
                    far, walk = math.max(far, q.walk * factor), walk + q.walk * factor
                end
            end
        end
    end
    -- the walks are shared: the longest one, and a part of the others
    return list, xp, work + far + .35 * (walk - far) + HALL
end

-- The next `most` stops: each time the one that brings the most XP for the time to get there and do
-- it. { { hub, name, quests (rows), xp, minutes, travel, from, to } }, from and to are levels.
function Leveling.Route(who, most)
    local hubs, stops, Data = {}, {}, ns.Data
    if not Data or not Data.quests or who.level >= TOP or who.level < 1 then return stops end
    for _, id in ipairs(takeable(who, 2 * AHEAD)) do
        local q = Data.quests[id]
        if q.hub and not q.dungeon and Leveling.Share(q.level, who.level) > .4 then
            hubs[q.hub] = hubs[q.hub] or {}
            hubs[q.hub][#hubs[q.hub] + 1] = id
        end
    end
    local judged = {}
    local function verdict(id)
        judged[id] = judged[id] or Leveling.Judge(id, who)
        return judged[id].verdict
    end
    local at = { level = who.level, xp = who.xp, done = {}, zone = who.zone }
    for id in pairs(who.done) do at.done[id] = true end
    for _ = 1, most do
        local minutes = ns.Travel.Minutes({ zone = at.zone, faction = who.side, class = who.class })
        local best
        for number, quests in pairs(hubs) do
            local hub = Data.questHubs[number]
            local travel = minutes and minutes(hub.map, hub.x, hub.y) or (minutes == nil and hub.map == at.zone.map and 3)
            if travel or not minutes then
                travel = travel or 15
                local list, xp, time = visit(quests, at, who, verdict)
                local pace = xp / (time / 60 + travel)
                -- a stop for next to nothing is only noise in the list
                if xp >= (travel <= 3 and .04 or .12) * takes(at.level, who) and (not best or pace > best.pace
                    or (pace == best.pace and number < best.number)) then
                    best = { number = number, hub = hub, list = list, xp = xp, minutes = time / 60, travel = travel, pace = pace }
                end
            end
        end
        if not best then break end
        local first = Data.quests[best.list[1]].start
        local stop = { hub = best.hub, name = Leveling.StopName(best.hub, first and first.who), xp = best.xp, minutes = best.minutes,
            travel = best.travel, from = at.level + at.xp / takes(at.level, who), rows = {} }
        for _, id in ipairs(best.list) do
            stop.rows[#stop.rows + 1] = row(id, who, judged[id])
            at.done[id] = true
        end
        gain(at, best.xp, who)
        stop.to = at.level + (at.level < TOP and at.xp / takes(at.level, who) or 0)
        at.zone = { map = best.hub.map, x = best.hub.x, y = best.hub.y }
        stops[#stops + 1] = stop
        if at.level >= TOP then break end
    end
    return stops
end

-- The next step ------------------------------------------------------------------------------------

-- Where a quest wants the character now: hand it in, do it, or take it. place, "Hand in", ...
function Leveling.Place(id, state)
    local q = ns.Data.quests[id]
    if state == "ready" then return q.stop, "Hand in" end
    if state == "active" then return q.go and q.go[1] or q.stop, q.go and "Do" or "Go to" end
    return q.start, "Take"
end

-- The one thing to do now: { quest, place, verb, minutes }. What is close comes first, whatever it is;
-- of the quests to take, only those of the first stop of the route.
function Leveling.Next(who, route)
    local minutes = ns.Travel.Minutes({ zone = who.zone, faction = who.side, class = who.class })
    if not minutes then return nil end
    local best
    local function offer(id, state, extra)
        local place, verb = Leveling.Place(id, state)
        local away = place and minutes(place.map, place.x, place.y)
        if away and (not best or away + extra < best.rank or (away + extra == best.rank and id < best.quest)) then
            best = { quest = id, place = place, verb = verb, minutes = away, rank = away + extra }
        end
    end
    for id, state in pairs(who.log) do
        local q = ns.Data.quests[id]
        if q and not q.dungeon and not tooHard(q, who.level) and Leveling.Judge(id, who).verdict ~= "skip" then
            offer(id, state, state == "ready" and 0 or 1)       -- hand in what is as near as the work
        end
    end
    for _, r in ipairs(route and route[1] and route[1].rows or {}) do
        if r.open and not r.log then offer(r.quest, nil, -1) end            -- first take all there is
    end
    return best
end

-- Your characters ----------------------------------------------------------------------------------

local RESTED_A_DAY = .15        -- of a level, in an inn or a city: 5% every 8 hours
local RESTED_MOST = 1.5

-- Remember how this character stands, for the page of the others.
function Leveling.Remember(now, nextStop)
    local s = ns.State.Get()
    if s.level <= 0 then return end
    local xp, most, rested = ns.Game.Experience()
    local mine, skills, profs = ns.State.Mine("characters"), {}, {}
    for _, p in ipairs(s.professions) do
        if p.name then skills[#skills + 1] = p.name .. " " .. p.skill end
        profs[p.skillLine] = p.skill
    end
    mine.level, mine.xp, mine.most, mine.rested = s.level, xp, most, rested
    mine.class, mine.side, mine.resting, mine.seen = s.class, s.faction, ns.Game.Resting(), now
    mine.zone, mine.skills = s.zone and s.zone.name, table.concat(skills, ", ")
    mine.profs = profs
    if nextStop ~= nil then mine.next = nextStop or nil end
end

-- Every character this addon has seen, the lowest level first: { name, level, share, rested (of a
-- level, as it should be by now), full, ... }
function Leveling.Characters(now)
    local rows, saved = {}, ns.DB().characters
    for key, c in pairs(type(saved) == "table" and saved or {}) do
        if type(c) == "table" and type(c.level) == "number" and c.level > 0 then
            local most = type(c.most) == "number" and c.most > 0 and c.most or nil
            local rested = most and (c.rested or 0) / most or 0
            local days = math.max(0, (now - (c.seen or now)) / 86400)
            rested = math.min(RESTED_MOST, rested + days * RESTED_A_DAY / (c.resting and 1 or 4))
            rows[#rows + 1] = { key = key, name = key:match("^(.-)%-[^%-]*$") or key, level = c.level,
                share = most and (c.xp or 0) / most or 0, rested = c.level < TOP and rested or 0,
                full = rested >= RESTED_MOST, class = c.class, side = c.side, zone = c.zone, resting = c.resting,
                skills = c.skills, next = c.next, days = days, me = key == ns.Game.Character() }
        end
    end
    table.sort(rows, function(a, b)
        if (a.level >= TOP) ~= (b.level >= TOP) then return b.level >= TOP end
        if a.rested ~= b.rested then return a.rested > b.rested end
        if a.level ~= b.level then return a.level > b.level end
        return a.key < b.key
    end)
    return rows
end

-- XP an hour since login: from what the bar moved, over a level too.
local session = { gained = 0 }
function Leveling.Watch(now)
    local level = ns.Game.Level()
    local xp, most = ns.Game.Experience()
    if not session.since then session.since = now
    elseif session.level == level then session.gained = session.gained + math.max(0, xp - session.xp)
    elseif level > session.level then session.gained = session.gained + math.max(0, session.most - session.xp) + xp end
    session.level, session.xp, session.most = level, xp, most
end

-- XP an hour, or nil in the first minutes, when it says nothing yet.
function Leveling.Rate(now)
    local spent = session.since and now - session.since or 0
    if spent < 300 or session.gained <= 0 then return nil end
    return session.gained * 3600 / spent
end
