local ADDON, ns = ...

-- The dungeon guide's memory of a run: which dungeon the character is in,
-- which stops are done, which one is next. It asks the game for nothing but
-- the character's name: it is told what happened (entered, boss pulled or
-- killed, room named, button pressed) and when, and reads ns.Data at call
-- time; it never raises when the data is missing.
--
-- A dungeon's stops are its bosses in route order (FCData.dungeons[key].stops).
-- The next stop is the first boss not done yet; rare and optional bosses are
-- listed but never chosen for the player, who can pick one (Choose).
--
-- The run of each character is kept in the saved variables, so a reload or a
-- lost connection does not lose it. The game does not tell an addon which copy
-- of a dungeon it is in, so a new copy is known by what happens there: a boss
-- that was killed is alive again, the game says the dungeon has been reset, or
-- a finished dungeon is entered again from outside.
--
-- `now` is a time in seconds that goes on through a reload; without it the
-- rules about time do not apply. Room and View take the game's own clock.
local Dungeon = {}
ns.Dungeon = Dungeon

local current                 -- key of the dungeon the character is in, or nil
local instanceName            -- what the game calls it ("Scarlet Monastery")
-- key -> { done = { [index] = true }, order = { index, ... } as ticked,
--   kills = { index, ... } the game reported, at = { [index] = when },
--   chosen, left (gone outside since), time (of the last change), name, stops }
local runs = {}
local places = {}             -- key -> { room, roomAt, roomCurrent, landmark }: never saved
local lastWing = {}           -- instance ID -> key of the wing the character was in
local seenMap, wrongMap       -- the game's map this visit; one that a boss kill has disproved
local listeners = {}
Dungeon.ROOM_TTL = 90
local AGAIN = 60              -- one kill is reported twice; this much later it is another one
local KEEP = 3 * 3600         -- a run nobody has touched for this long is over

local function record(key)
  local data = ns.Data
  return data and data.dungeons and key and data.dungeons[key] or nil
end

-- What is kept for this character: { runs = { [key] = run }, wings = { [instance ID] = key } },
-- or nil when there is nothing yet (made when `create`).
local function saved(create)
  local who = ns.Game.Character() or "local"
  local db = ns.DB()
  if type(db.dungeonRuns) ~= "table" then
    if not create then return nil end
    db.dungeonRuns = {}
  end
  local mine = db.dungeonRuns[who]
  if type(mine) ~= "table" or type(mine.runs) ~= "table" or type(mine.wings) ~= "table" then
    if not create then return nil end
    mine = { runs = {}, wings = {} }
    db.dungeonRuns[who] = mine
  end
  return mine
end

-- The stops a run was made with: after an update of the data its numbers may
-- mean other bosses.
local function stopNames(rec)
  local names = {}
  for i, stop in ipairs(rec.stops or {}) do names[i] = stop.name end
  return table.concat(names, "|")
end

local function place(key)
  if not places[key] then places[key] = {} end
  return places[key]
end

local function forgetPosition(key)
  local p = places[key]
  if p then p.roomCurrent, p.landmark = false, nil end
end

local EMPTY = { done = {}, order = {}, kills = {}, at = {} }

-- The run to write in. Only here is one made, so looking at a dungeon's page saves nothing.
local function run(key)
  local r = runs[key]
  if not r then
    r = { done = {}, order = {}, kills = {}, at = {}, name = instanceName, stops = stopNames(record(key)) }
    runs[key] = r
    local mine = saved(true)
    if mine then mine.runs[key] = r end
  end
  return r
end

local function forget(key)
  runs[key] = nil
  if places[key] then places[key].landmark = nil end
  local mine = saved()
  if mine then mine.runs[key] = nil end
end

local function changed()
  for i = 1, #listeners do listeners[i]() end
end

-- fn() is called after anything about the run changes.
function Dungeon.OnChange(fn)
  listeners[#listeners + 1] = fn
end

function Dungeon.Get(key)
  return record(key)
end

function Dungeon.Current()
  return current
end

-- The dungeons of an instance ID (wings share one), as keys.
local function keysOf(instanceID)
  local data = ns.Data
  local list = data and data.dungeonByInstance and instanceID and data.dungeonByInstance[instanceID]
  return list or {}
end

-- Entering and leaving --------------------------------------------------------------------------

-- The only wing that passes the test, or nil when none or several do.
local function onlyWing(keys, test)
  local found
  for i = 1, #keys do
    if test(record(keys[i])) then
      if found then return nil end
      found = keys[i]
    end
  end
  return found
end

-- The wing whose floor the game's map shows. Says nothing where a wing has
-- floors the game has no map of: whatever map it gives there may be another wing's.
local function wingOfMap(keys, map)
  if not map or map == wrongMap then return nil end
  for i = 1, #keys do
    for _, floor in ipairs(record(keys[i]).floors or {}) do
      if floor.picture then return nil end
    end
  end
  return onlyWing(keys, function(rec)
    for _, floor in ipairs(rec.floors or {}) do
      if floor.map == map then return true end
    end
  end)
end

local function hasRoom(rec, name)
  for _, room in ipairs(rec.rooms or {}) do
    if room.name == name then return true, room.passage end
  end
  return false
end

-- The wing the named room is in; else the one with a floor of that name.
local function wingOfRoom(keys, name)
  if not name or name == "" then return nil end
  local listed, passage = false, false
  for i = 1, #keys do
    local has, through = hasRoom(record(keys[i]), name)
    listed, passage = listed or has, passage or through
  end
  if passage then return nil end   -- a way through to the other wings as well
  return onlyWing(keys, function(rec)
    if listed then return (hasRoom(rec, name)) end
    for _, floor in ipairs(rec.floors or {}) do
      if floor.name == name then return true end
    end
  end)
end

local function rememberWing(instanceID, key)
  if #keysOf(instanceID) < 2 then return end
  lastWing[instanceID] = key
  local mine = saved(true)
  if mine then mine.wings[instanceID] = key end
end

local function oneOf(keys, key)
  for i = 1, #keys do
    if keys[i] == key then return key end
  end
  return nil
end

-- The wing the character is in: by the game's map, else by the room's name,
-- else the one already shown, else the one of the last visit, else the first.
local function wingOf(instanceID, where)
  local keys = keysOf(instanceID)
  if #keys < 2 then return keys[1] end
  local key = wingOfMap(keys, where.map) or wingOfRoom(keys, where.room)
  if key then
    rememberWing(instanceID, key)
    return key
  end
  local mine = saved()
  return oneOf(keys, current) or oneOf(keys, lastWing[instanceID])
    or oneOf(keys, mine and mine.wings[instanceID]) or keys[1]
end

local function usable(r, key)
  return type(r) == "table" and type(r.done) == "table" and type(r.order) == "table" and type(r.kills) == "table"
    and type(r.at) == "table" and r.stops == stopNames(record(key))
end

local function expired(r, now)
  return now and type(r.time) == "number" and math.abs(now - r.time) > KEEP
end

-- Take up the runs of these wings again after a reload, and drop those that are over.
local function restore(keys, now)
  local mine = saved()
  for i = 1, #keys do
    local key = keys[i]
    local r = runs[key] or (mine and mine.runs[key])
    if r then
      if usable(r, key) and not expired(r, now) then runs[key] = r else forget(key) end
    end
  end
end

-- Outside: every run counts as left, also those saved before a logout. The
-- ones that are over go, so that old runs do not pile up in the saved file.
local function markLeft(now, exceptInstance)
  local mine = saved()
  if runs[current] then runs[current].time = now or runs[current].time end
  for _, list in ipairs({ runs, mine and mine.runs or {} }) do
    for key, r in pairs(list) do
      local rec = record(key)
      if type(r) ~= "table" or expired(r, now) then
        list[key] = nil
      elseif not (rec and rec.instance == exceptInstance) then
        r.left = true
      end
    end
  end
end

-- The index of the next stop: the chosen one, else the first boss not done.
local function target(rec, r)
  if r.chosen and not r.done[r.chosen] then return r.chosen end
  local stops = rec.stops or {}
  for i = 1, #stops do
    if stops[i].kind == "boss" and not r.done[i] then return i end
  end
  return nil
end

-- Make this wing the current one. A finished run the character has left since
-- is not taken up again: coming back in is a new run. One that is only half
-- done goes on (a death, a walk outside).
local function open(key)
  if current ~= key then forgetPosition(current) end
  current = key
  local r = runs[key]
  if not r then return end
  if r.left and target(record(key), r) == nil then
    forget(key)
  else
    r.left = nil
  end
end

-- The character is inside instance `instanceID`; `where` says what the game
-- shows there: { map = its map, room = the room's name, name = the instance's
-- name }. Returns the dungeon's key, or nil when it is not a dungeon the data
-- knows. Called again when the room changes, since that may tell the wing.
function Dungeon.Enter(instanceID, where, now)
  where = where or {}
  local here = record(current)
  local arrived = not (here and here.instance == instanceID)
  if arrived then
    markLeft(now, current == nil and instanceID or nil)   -- from nowhere: after a reload inside
    seenMap, wrongMap = nil, nil
    restore(keysOf(instanceID), now)
  end
  local key = wingOf(instanceID, where)
  instanceName, seenMap = where.name or instanceName, where.map
  if arrived or key ~= current then
    local before = current
    if key then open(key) else forgetPosition(current) end
    current = key
    if key ~= before then changed() end
  end
  return current
end

function Dungeon.Leave(now)
  markLeft(now)
  if current ~= nil then
    forgetPosition(current)
    current = nil
    changed()
  end
end

-- Forget the progress of the current dungeon ("Start over").
function Dungeon.Reset()
  if current then
    forget(current)
    places[current] = nil
    changed()
  end
end

-- The game wrote a line of its own in the chat. "Deadmines has been reset."
-- ends the runs of that dungeon, unless the character is in it.
function Dungeon.SystemMessage(text)
  if type(text) ~= "string" then return end
  local here, mine = record(current), saved()
  local over = {}
  for _, list in ipairs({ runs, mine and mine.runs or {} }) do
    for key, r in pairs(list) do
      local rec = record(key)
      if rec and type(r) == "table" and not (here and here.instance == rec.instance) then
        for _, name in ipairs({ r.name or rec.name, rec.name }) do
          local ok, line = pcall(string.format, _G.INSTANCE_RESET_SUCCESS or "%s has been reset.", name)
          if ok and line == text then over[rec.instance] = true end
        end
      end
    end
  end
  for instanceID in pairs(over) do
    for _, key in ipairs(keysOf(instanceID)) do forget(key) end
  end
  if next(over) then changed() end
end

-- What was done -----------------------------------------------------------------------------------

local function mark(key, index, confirmed, now)
  local r, p = run(key), place(key)
  r.time = now or r.time
  if confirmed and not oneOf(r.kills, index) then
    r.kills[#r.kills + 1] = index
    r.at[index] = now
    p.landmark = nil
  end
  if not r.done[index] then
    p.landmark = nil
    r.done[index] = true
    r.order[#r.order + 1] = index
  end
  if r.chosen == index then r.chosen = nil end
end

-- The wing an encounter belongs to, the current one first, and the stops that
-- have it: two bosses can be one fight (Mograine and Whitemane).
local function stopsOf(encounterID)
  local here = record(current)
  if not here or not encounterID then return nil end
  local keys = keysOf(here.instance)
  for pass = 1, 2 do
    for k = 1, #keys do
      if (pass == 1) == (keys[k] == current) then
        local found = {}
        for i, stop in ipairs(record(keys[k]).stops or {}) do
          if oneOf(stop.encounters or {}, encounterID) then found[#found + 1] = i end
        end
        if #found > 0 then return keys[k], found end
      end
    end
  end
  return nil
end

-- A boss of wing `key` is being fought: that settles the wing. True when it
-- changed anything. A boss killed a while ago who is there again means a new
-- copy of the dungeon, with every wing of it. Bosses ticked by hand have no
-- time and do not count.
local function fighting(key, index, now)
  local r = runs[key]
  local at, again = r and r.at[index], false
  if type(at) == "number" and now and now - at >= AGAIN then
    for _, wing in ipairs(keysOf(record(key).instance)) do forget(wing) end
    again = true
  end
  if key == current then return again end
  wrongMap = seenMap
  rememberWing(record(key).instance, key)
  open(key)
  return true
end

-- A boss fight has begun.
function Dungeon.BossPulled(encounterID, now)
  local key, found = stopsOf(encounterID)
  if key and fighting(key, found[1], now) then changed() end
end

-- The game reported a boss kill. Ticks the stops with that encounter, in the
-- current dungeon or another wing of the same instance (which then becomes
-- the current one). False when no stop has it.
function Dungeon.BossKilled(encounterID, now)
  local key, found = stopsOf(encounterID)
  if not key then return false end
  fighting(key, found[1], now)
  local stops = record(key).stops
  local last
  for i, stop in ipairs(stops) do
    if stop.kind == "boss" then last = i end
  end
  if oneOf(found, last) then
    -- the last boss is dead: tick the ones whose death the game never reports
    for i, stop in ipairs(stops) do
      if stop.kind == "boss" and #(stop.encounters or {}) == 0 then mark(key, i, false, now) end
    end
  end
  for _, index in ipairs(found) do mark(key, index, true, now) end
  changed()
  return true
end

-- "Done, next step": tick the current stop by hand.
function Dungeon.Next(now)
  local rec = record(current)
  if not rec then return end
  local index = target(rec, runs[current] or EMPTY)
  if index then
    mark(current, index, false, now)
    changed()
  end
end

-- Undo the last tick, whether a kill or the button made it.
function Dungeon.Back(now)
  local r = current and runs[current]
  if not r or #r.order == 0 then return end
  local index = table.remove(r.order)
  r.done[index], r.at[index] = nil, nil
  r.time = now or r.time
  place(current).landmark = nil
  for i = #r.kills, 1, -1 do
    if r.kills[i] == index then table.remove(r.kills, i) end
  end
  changed()
end

-- Make stop `index` the next one (a rare or optional boss, or a boss out of
-- order). One that is done stays done.
function Dungeon.Choose(index, now)
  local rec = record(current)
  if not rec or not (rec.stops and rec.stops[index]) then return end
  if runs[current] and runs[current].done[index] then return end
  local r = run(current)
  r.chosen, r.time = index, now or r.time
  changed()
end

-- Where the character is ----------------------------------------------------------------------------

-- Remember the most recent recognized room, but retire the current-room
-- claim as soon as we move into an unrecognized area or leave the dungeon.
function Dungeon.Room(text, now, keepStart)
  local rec = record(current)
  if not rec then return false end
  local p = place(current)
  local known = false
  if type(text) == "string" and text ~= "" then
    known = hasRoom(rec, text)
    if not known and ns.Landmarks then known = ns.Landmarks.Recognizes(current, rec, text) end
  end
  if known then
    if text ~= p.room and not keepStart then p.landmark = nil end
    p.room, p.roomAt, p.roomCurrent = text, now, true
    changed()
    return true
  elseif p.roomCurrent then
    p.roomCurrent = false
    if not keepStart then p.landmark = nil end
    changed()
  end
  return false
end

-- A landmark is separate from both the kill log and the next chosen boss.
function Dungeon.Locate(key, index)
  local rec = record(current)
  if not rec or current ~= key or not ns.Landmarks.Get(key, rec, index) then return false end
  place(key).landmark = index
  changed()
  return true
end

-- What to show ----------------------------------------------------------------------------------------

-- How a floor is called: its own name, or "Floor 2" when it has none or
-- shares it with another floor. Also its number; nil for a floor the dungeon
-- does not have.
function Dungeon.FloorName(rec, map)
  local floors = rec and rec.floors or {}
  local name, number, same = nil, nil, 0
  for i, floor in ipairs(floors) do
    if floor.map == map and not number then name, number = floor.name, i end
  end
  if not number then return nil end
  for _, floor in ipairs(floors) do
    if floor.name == name then same = same + 1 end
  end
  if not name or name == "" or same > 1 then name = "Floor " .. number end
  return name, number
end

local WINDS = { "north", "north-east", "east", "south-east", "south", "south-west", "west", "north-west" }

-- Which way stop `to` is from stop `from`, in the words of the data's own `go`
-- (tools/fc_tools/dungeons.py): "east, about 180 yards", "on to Ironclad
-- Cove". nil where the size of the floor is not known.
local function way(rec, from, to)
  if from.floor ~= to.floor then
    local name, number = Dungeon.FloorName(rec, to.floor)
    if not number then return nil end
    -- the dungeon's own name would send the player to where they are
    if name == rec.name or name == "Floor " .. number then name = "floor " .. number end
    return "on to " .. name
  end
  local yards
  for _, floor in ipairs(rec.floors or {}) do
    if floor.map == to.floor then yards = floor.yards end
  end
  if not yards then return nil end
  local east, north = (to.x - from.x) * yards[1], (from.y - to.y) * yards[2]
  local distance = math.sqrt(east * east + north * north)
  if distance < 5 then return "right here" end
  local eighth = math.floor(math.deg(math.atan2(east, north)) / 45 + 0.5) % 8
  return WINDS[eighth + 1] .. ", about " .. math.max(10, math.floor(distance / 10 + 0.5) * 10) .. " yards"
end

-- "1 boss", "6 bosses".
function Dungeon.Bosses(count)
  return count .. (count == 1 and " boss" or " bosses")
end

-- The tips of a dungeon as they are listed and marked: each place has a letter,
-- and a text that stands at several places comes once with all their letters.
-- Returns the rows { text, letters = "b, c", floor } and the marks
-- { letter, text, floor, x, y }. With `floor`, only the tips on it.
function Dungeon.Tips(key, floor)
  local rec = record(key)
  local rows, marks, byText = {}, {}, {}
  for i, hint in ipairs(rec and rec.hints or {}) do
    if not floor or hint.floor == floor then
      local letter = string.char(96 + (i - 1) % 26 + 1)
      marks[#marks + 1] = { letter = letter, text = hint.text, floor = hint.floor, x = hint.x, y = hint.y }
      local row = byText[hint.text]
      if row then
        row.letters = row.letters .. ", " .. letter
      else
        row = { text = hint.text, letters = letter, floor = hint.floor }
        byText[hint.text] = row
        rows[#rows + 1] = row
      end
    end
  end
  return rows, marks
end

-- What the guide shows for the current dungeon, or nil outside one:
--   key, title, done, total (bosses only), complete, started (anything done),
--   steps = every stop: { index, name, kind, done, note, floor, x, y,
--     go = which way it is from the stop listed before it },
--   target (index of the next stop) and step (that stop), nil when complete,
--   go (which way the next stop is from the last one done, nil when that
--     cannot be told),
--   floor (the map level of the next stop; the first level when complete),
--   hints = the tips on that floor and marks = the places of all of them
--     (Dungeon.Tips), room (the last room the game named),
--   last (name of the stop ticked last), floors, paths (the dungeon's own).
local function viewOf(key, now)
  local rec = record(key)
  if not rec then return nil end
  local r, p = runs[key] or EMPTY, places[key] or EMPTY
  local view = { key = key, title = rec.name, done = 0, total = 0, steps = {}, started = #r.order > 0,
    room = p.room, floors = rec.floors or {}, paths = rec.paths or {} }
  view.roomCurrent = key == current and p.roomCurrent and
    (not now or not p.roomAt or now - p.roomAt < Dungeon.ROOM_TTL) or false
  view.landmark = p.landmark
  view.confirmed = r.kills[#r.kills]
  local stops = rec.stops or {}
  for i = 1, #stops do
    local s = stops[i]
    local done = r.done[i] and true or false
    view.steps[i] = { index = i, name = s.name, kind = s.kind, done = done, note = s.note, go = s.go,
      floor = s.floor, x = s.x, y = s.y }
    if s.kind == "boss" then
      view.total = view.total + 1
      if done then view.done = view.done + 1 end
    end
  end
  view.target = target(rec, r)
  view.step = view.target and view.steps[view.target] or nil
  view.complete = view.total > 0 and view.target == nil
  view.floor = (view.step and view.step.floor) or (view.floors[1] and view.floors[1].map) or nil
  local last = stops[r.order[#r.order]]
  view.last = last and last.name or nil
  if last and last.floor and view.step and view.step.floor then view.go = way(rec, last, view.step) end
  local _
  view.hints = Dungeon.Tips(key, view.floor)
  _, view.marks = Dungeon.Tips(key)
  return view
end

function Dungeon.View(now)
  return viewOf(current, now)
end

-- The same view for any dungeon by key (its page in the Compendium); the
-- progress is that of its last run this session, if there was one.
function Dungeon.Preview(key)
  return viewOf(key)
end

-- Every dungeon, lowest level first: { key, name, low, high, suggested }. The
-- levels are those the game's Group Finder suggests (suggested = true), else
-- the ones of the route data.
function Dungeon.List()
  local rows = {}
  local data = ns.Data
  for key, rec in pairs(data and data.dungeons or {}) do
    local levels = rec.suggested or rec.levels or {}
    rows[#rows + 1] = { key = key, name = rec.name or key, low = levels[1] or 0, high = levels[2] or levels[1] or 0,
      suggested = rec.suggested ~= nil }
  end
  table.sort(rows, function(a, b)
    if a.low ~= b.low then return a.low < b.low end
    if a.name ~= b.name then return a.name < b.name end
    return a.key < b.key
  end)
  return rows
end
