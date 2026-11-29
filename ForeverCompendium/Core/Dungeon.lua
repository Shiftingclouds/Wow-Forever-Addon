local ADDON, ns = ...

-- The dungeon guide's memory of a run: which dungeon the character is in,
-- which stops are done, which one is next. Game-free: it is told what
-- happened (entered, boss killed, room named, button pressed) and reads
-- ns.Data at call time; it never raises when the data is missing.
--
-- A dungeon's stops are its bosses in route order (FCData.dungeons[key].stops).
-- The next stop is the first boss not done yet; rare and optional bosses are
-- listed but never chosen for the player, who can pick one (Choose).
local Dungeon = {}
ns.Dungeon = Dungeon

local current                 -- key of the dungeon the character is in, or nil
local runs = {}               -- key -> { done = { [index] = true }, order = { index, ... }, chosen, room }
local listeners = {}

local function record(key)
  local data = ns.Data
  return data and data.dungeons and key and data.dungeons[key] or nil
end

local function run(key)
  local r = runs[key]
  if not r then
    r = { done = {}, order = {} }
    runs[key] = r
  end
  return r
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

-- The character is inside instance `instanceID`. Returns the dungeon's key,
-- or nil when it is not a dungeon the data knows. Coming back into the same
-- dungeon (a death, a walk outside) keeps the run.
function Dungeon.Enter(instanceID)
  local keys = keysOf(instanceID)
  local key = keys[1]
  for i = 1, #keys do
    if keys[i] == current then key = current end   -- stay in the wing already chosen
  end
  if key ~= current then
    current = key
    changed()
  end
  return current
end

function Dungeon.Leave()
  if current ~= nil then
    current = nil
    changed()
  end
end

-- Forget the progress of the current dungeon (a new run after a reset).
function Dungeon.Reset()
  if current then
    runs[current] = nil
    changed()
  end
end

local function mark(key, index)
  local r = run(key)
  if not r.done[index] then
    r.done[index] = true
    r.order[#r.order + 1] = index
  end
  if r.chosen == index then r.chosen = nil end
end

-- The game reported a boss kill. Ticks the stop with that encounter, in the
-- current dungeon or another wing of the same instance (which then becomes
-- the current one). False when no stop has it.
function Dungeon.BossKilled(encounterID)
  local here = record(current)
  if not here then return false end
  local keys = keysOf(here.instance)
  for pass = 1, 2 do
    for k = 1, #keys do
      local key = keys[k]
      if (pass == 1) == (key == current) then
        local stops = record(key).stops or {}
        for i = 1, #stops do
          local ids = stops[i].encounters or {}
          for e = 1, #ids do
            if ids[e] == encounterID then
              current = key
              mark(key, i)
              changed()
              return true
            end
          end
        end
      end
    end
  end
  return false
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

-- "Done, next step": tick the current stop by hand.
function Dungeon.Next()
  local rec = record(current)
  if not rec then return end
  local index = target(rec, run(current))
  if index then
    mark(current, index)
    changed()
  end
end

-- Undo the last tick, whether a kill or the button made it.
function Dungeon.Back()
  local r = current and runs[current]
  if not r or #r.order == 0 then return end
  local index = table.remove(r.order)
  r.done[index] = nil
  changed()
end

-- Make stop `index` the next one (a rare or optional boss, or a boss out of order).
function Dungeon.Choose(index)
  local rec = record(current)
  if not rec or not (rec.stops and rec.stops[index]) then return end
  run(current).chosen = index
  changed()
end

-- The game named the room the character is in. Kept when the current
-- dungeon has a room of that name; false otherwise.
function Dungeon.Room(text)
  local rec = record(current)
  if not rec or type(text) ~= "string" or text == "" then return false end
  local rooms = rec.rooms or {}
  for i = 1, #rooms do
    if rooms[i].name == text then
      local r = run(current)
      if r.room ~= text then
        r.room = text
        changed()
      end
      return true
    end
  end
  return false
end

-- What the guide shows for the current dungeon, or nil outside one:
--   key, title, done, total (bosses only), complete,
--   steps = every stop: { index, name, kind, done, note, go, floor, x, y },
--   target (index of the next stop) and step (that stop), nil when complete,
--   floor (the map level of the next stop; the first level when complete),
--   hints = the hints on that floor, room (the last room the game named),
--   last (name of the stop ticked last), floors, paths (the dungeon's own).
local function viewOf(key)
  local rec = record(key)
  if not rec then return nil end
  local r = run(key)
  local view = { key = key, title = rec.name, done = 0, total = 0, steps = {}, hints = {},
    room = r.room, floors = rec.floors or {}, paths = rec.paths or {} }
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
  view.complete = view.target == nil
  view.floor = (view.step and view.step.floor) or (view.floors[1] and view.floors[1].map) or nil
  local last = r.order[#r.order]
  view.last = last and stops[last] and stops[last].name or nil
  local hints = rec.hints or {}
  for i = 1, #hints do
    if hints[i].floor == view.floor then view.hints[#view.hints + 1] = hints[i] end
  end
  return view
end

function Dungeon.View()
  return viewOf(current)
end

-- The same view for any dungeon by key (its page in the Compendium); the
-- progress is that of its last run this session, if there was one.
function Dungeon.Preview(key)
  return viewOf(key)
end

-- Every dungeon, lowest level first: { key, name, low, high }.
function Dungeon.List()
  local rows = {}
  local data = ns.Data
  for key, rec in pairs(data and data.dungeons or {}) do
    local levels = rec.levels or {}
    rows[#rows + 1] = { key = key, name = rec.name or key, low = levels[1] or 0, high = levels[2] or levels[1] or 0 }
  end
  table.sort(rows, function(a, b)
    if a.low ~= b.low then return a.low < b.low end
    if a.name ~= b.name then return a.name < b.name end
    return a.key < b.key
  end)
  return rows
end
