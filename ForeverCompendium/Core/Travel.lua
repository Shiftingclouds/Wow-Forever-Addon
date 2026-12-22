local ADDON, ns = ...

-- Travel routes: real steps from where the character stands to a place.
-- "Go to the flight master at Sentinel Hill, fly to Nethergarde Keep, then
-- ride south-west 400 yards." Game-free: reads ns.Data at call time and never
-- raises when it is missing.
--
-- The world is a small graph: the flight points a faction can use
-- (FCData.taxi), which fly to which (FCData.taxiPaths), and the boats and
-- zeppelins of WoW: Forever with the docks they leave from and arrive at
-- (FCData.travelLinks). The route is the quickest way through it, with a
-- walk at each end and between a dock and a flight master in the same town.
-- Walks are straight lines: they know nothing of mountains, walls or water.
local Travel = {}
ns.Travel = Travel

local WALK, FLY = 8, 30          -- yards a second on foot (or a slow mount), and in the air
local HOP, LINK = 10, 300        -- seconds lost at each flight point; seconds for a boat or zeppelin, waiting included
local TRANSFER = 1200            -- a dock and a flight master within this many yards are one town
local NEAR = 30                  -- closer than this many yards counts as being there
local WINDS = { "north", "north-east", "east", "south-east", "south", "south-west", "west", "north-west" }

local function maps()
  local data = ns.Data
  return data and data.maps
end

-- The continent a map belongs to: the top of its parent chain below the world.
local function continentOf(map)
  local all = maps()
  local id, rec = map, all and all[map]
  for _ = 1, 20 do
    if not rec then return nil end
    local parent = rec.parent
    local above = parent and all[parent]
    if not above or above.parent == nil then return id end
    id, rec = parent, above
  end
  return nil
end

local function validRect(r)
  return type(r) == "table" and r[1] and r[2] and r[3] and r[4] and r[1] ~= r[2] and r[3] ~= r[4]
end

-- A map position as a place in the world: continent, yards north, yards west.
local function world(map, x, y)
  local all = maps()
  local rec = all and all[map]
  if not rec or not validRect(rec.rect) or x == nil or y == nil then return nil end
  local r = rec.rect
  return continentOf(map), r[2] - y * (r[2] - r[1]), r[4] - x * (r[4] - r[3])
end
Travel.World = world

-- The zone a place in the world lies in, and where on its map: map, x, y.
-- The smallest zone that holds it wins (a city inside a zone).
local function zoneAt(continent, north, west)
  local best, bestArea, bx, by
  for id, rec in pairs(maps() or {}) do
    local r = rec.rect
    if rec.parent == continent and validRect(r) then
      local lo1, hi1, lo2, hi2 = math.min(r[1], r[2]), math.max(r[1], r[2]), math.min(r[3], r[4]), math.max(r[3], r[4])
      if north >= lo1 and north <= hi1 and west >= lo2 and west <= hi2 then
        local area = (hi1 - lo1) * (hi2 - lo2)
        if not best or area < bestArea then
          best, bestArea = id, area
          bx, by = (r[4] - west) / (r[4] - r[3]), (r[2] - north) / (r[2] - r[1])
        end
      end
    end
  end
  return best, bx, by
end

local function yardsBetween(n1, w1, n2, w2)
  return math.sqrt((n2 - n1) ^ 2 + (w2 - w1) ^ 2)
end

-- "south-west, about 400 yards" from one place to another.
local function heading(n1, w1, n2, w2)
  local north, west = n2 - n1, w2 - w1
  local bearing = math.deg(math.atan2(-west, north))   -- clockwise from north
  local wind = WINDS[math.floor((bearing + 22.5) / 45) % 8 + 1]
  local yards = math.max(50, math.floor(yardsBetween(n1, w1, n2, w2) / 50 + 0.5) * 50)
  return wind, yards
end

local function capital(text)
  return (text:gsub("^%l", string.upper))
end

-- The quickest way from the start to the end for this side (and, when
-- `known` is given, over the flight points the character knows). Returns
--   hops = { { kind = "walk" | "fly" | "boat" | "zeppelin", from, to }, ... },
--   the seconds it takes, and
--   place = { [id] = { c, n, w, name, link, leaves } } for every stop: "S"
--   (start), "E" (end), a flight point id, or a dock ("o" .. i where boat or
--   zeppelin i leaves, "d" .. i where it arrives; link is its record).
-- nil when the end cannot be reached.
local function quickest(start, finish, side, known)
  local data = ns.Data
  local taxi = data.taxi or {}
  -- The game lists flight points one continent at a time, so `known` may
  -- cover only some continents: one with no recorded point is assumed known.
  local recorded = {}
  for id in pairs(known or {}) do
    if taxi[id] then recorded[taxi[id].c] = true end
  end
  local place = { S = { c = start.c, n = start.n, w = start.w }, E = { c = finish.c, n = finish.n, w = finish.w } }
  for id, node in pairs(taxi) do
    if (node.side == side or node.side == "B") and (known == nil or known[id] or not recorded[node.c]) then
      place[id] = { c = node.c, n = node.x, w = node.y, name = node.name }
    end
  end
  -- edges[from] = { { to, seconds, kind }, ... }
  local edges = {}
  local function add(from, to, seconds, kind)
    edges[from] = edges[from] or {}
    edges[from][#edges[from] + 1] = { to, seconds, kind }
  end
  for i, link in ipairs(data.travelLinks or {}) do
    if link.side == side or link.side == "B" then
      place["o" .. i] = { c = link.c, n = link.x, w = link.y, link = link, leaves = true }
      place["d" .. i] = { c = link.tc, n = link.tx, w = link.ty, link = link }
      add("o" .. i, "d" .. i, LINK, link.kind)
    end
  end
  local function walk(from, to)
    local a, b = place[from], place[to]
    add(from, to, yardsBetween(a.n, a.w, b.n, b.w) / WALK, "walk")
  end
  if start.c == finish.c then walk("S", "E") end
  for id, p in pairs(place) do
    if id ~= "S" and id ~= "E" then
      local arrival, departure = p.link and not p.leaves, p.link and p.leaves
      -- from the start to anywhere one can leave from; from anywhere one can arrive at to the end
      if p.c == start.c and not arrival then walk("S", id) end
      if p.c == finish.c and not departure then walk(id, "E") end
      if not p.link then
        for _, to in ipairs((data.taxiPaths or {})[id] or {}) do
          local other = place[to]
          if other then add(id, to, yardsBetween(p.n, p.w, other.n, other.w) / FLY + HOP, "fly") end
        end
      end
      -- within a town: from a flight master or an arrival dock to a departure dock or a flight master
      if not departure then
        for other, q in pairs(place) do
          if other ~= id and other ~= "S" and other ~= "E" and q.c == p.c and (p.link or q.link)
            and not (q.link and not q.leaves) and yardsBetween(p.n, p.w, q.n, q.w) <= TRANSFER then
            walk(id, other)
          end
        end
      end
    end
  end

  local best, via, done = { S = 0 }, {}, {}
  while true do
    local at, least
    for id, seconds in pairs(best) do
      if not done[id] and (least == nil or seconds < least) then at, least = id, seconds end
    end
    if at == nil then return nil end
    if at == "E" then break end
    done[at] = true
    for _, e in ipairs(edges[at] or {}) do
      local seconds = least + e[2]
      if best[e[1]] == nil or seconds < best[e[1]] then
        best[e[1]] = seconds
        via[e[1]] = { from = at, to = e[1], kind = e[3] }
      end
    end
  end
  local hops, at = {}, "E"
  while via[at] do
    table.insert(hops, 1, via[at])
    at = via[at].from
  end
  return hops, best.E, place
end

-- A route from one map position to another.
--   from, to: { map, x, y }; to.name is what the end is called ("the vendor").
--   side: "A" or "H". known: set of flight point ids the character knows, or
--   nil when that is not recorded (every point of the side is then assumed).
-- Returns nil when either place is not on a map the data knows, else
--   { steps = { { kind, text, map, x, y (a pin for the step, when it has one) } },
--     minutes, assumed (true when `known` was nil) }.
-- kind: "walk", "fly", "boat", "zeppelin", or "none" for "no route".
function Travel.Route(from, to, side, known)
  if not ns.Data or not from or not to then return nil end
  local c1, n1, w1 = world(from.map, from.x, from.y)
  local c2, n2, w2 = world(to.map, to.x, to.y)
  if not c1 or not c2 then return nil end
  local name = to.name or "it"
  local route = { steps = {}, minutes = 0, assumed = known == nil }
  local function step(kind, text, at)
    local s = { kind = kind, text = text }
    if at then s.map, s.x, s.y = zoneAt(at.c, at.n, at.w) end
    route.steps[#route.steps + 1] = s
  end

  if c1 == c2 and yardsBetween(n1, w1, n2, w2) < NEAR then
    step("walk", "You are here.")
    return route
  end
  local hops, seconds, place = quickest({ c = c1, n = n1, w = w1 }, { c = c2, n = n2, w = w2 }, side, known)
  if not hops then
    local all = maps()
    step("none", capital(name) .. " is on " .. (all[c2].name or "another continent") .. ". You are on "
      .. (all[c1].name or "this one") .. ". No route across is recorded yet.")
    return route
  end
  route.minutes = math.max(1, math.floor(seconds / 60 + 0.5))

  local i = 1
  while i <= #hops do
    local hop = hops[i]
    local a, b = place[hop.from], place[hop.to]
    if hop.kind == "walk" then
      local wind, yards = heading(a.n, a.w, b.n, b.w)
      if hop.from == "S" and hop.to == "E" then
        step("walk", capital(name) .. " is " .. wind .. " of you, about " .. yards .. " yards.")
      elseif yardsBetween(a.n, a.w, b.n, b.w) >= NEAR then
        if hop.to == "E" then
          step("walk", "From " .. (a.link and "the dock" or a.name) .. " go " .. wind .. ", about " .. yards
            .. " yards, to " .. name .. ".")
        elseif b.link then
          step("walk", "Go to the dock of the " .. b.link.kind .. " (" .. b.link.name .. "): " .. wind
            .. ", about " .. yards .. " yards.", b)
        else
          step("walk", "Go to the flight master at " .. b.name .. ": " .. wind .. ", about " .. yards .. " yards.", b)
        end
      end
    elseif hop.kind == "fly" then
      -- several flights in a row are one trip: the game flies you through
      local last = i
      while hops[last + 1] and hops[last + 1].kind == "fly" do last = last + 1 end
      step("fly", "Fly from " .. a.name .. " to " .. place[hops[last].to].name .. ".", a)
      i = last
    else
      step(hop.kind, "Take the " .. hop.kind .. " (" .. a.link.name .. ").", a)
    end
    i = i + 1
  end
  if #route.steps == 0 then step("walk", "You are here.") end
  return route
end

-- What the character knows ---------------------------------------------------------------------

local function character()
  local name = ns.Game and ns.Game.Character and ns.Game.Character()
  return name or "?"
end

-- The flight points this character has been seen to know, as a set of ids,
-- or nil when none were ever recorded.
function Travel.Known()
  local all = ns.DB().taxiKnown
  local mine = type(all) == "table" and all[character()]
  if type(mine) ~= "table" or next(mine) == nil then return nil end
  return mine
end

-- Remember flight points the game just listed as known (a list of ids).
function Travel.Learn(ids)
  local db = ns.DB()
  if type(db.taxiKnown) ~= "table" then db.taxiKnown = {} end
  local key = character()
  local mine = db.taxiKnown[key]
  if type(mine) ~= "table" then
    mine = {}
    db.taxiKnown[key] = mine
  end
  for i = 1, #ids do mine[ids[i]] = true end
end

-- For the pages ------------------------------------------------------------------------------------

-- The route from where the character stands (state.zone) to a place
-- { map, x, y, name }; nil when the character's position or faction is not known.
function Travel.To(place, state)
  local zone = state and state.zone
  if not zone or zone.map == nil or zone.x == nil or zone.y == nil or not state.faction then return nil end
  return Travel.Route({ map = zone.map, x = zone.x, y = zone.y }, place, state.faction, Travel.Known())
end

local ASSUMED = "This assumes you know every flight point. Open a flight master's map once and it will use only yours."

-- The route as rows for an entity page's list: a heading, one row per step
-- (with the step's place for the Show on map button), and a note when the
-- flight points were assumed. Empty when there is no route to give.
function Travel.Rows(place, state)
  local route = Travel.To(place, state)
  local rows = {}
  if not route or #route.steps == 0 then return rows end
  local flies = false
  for i = 1, #route.steps do
    if route.steps[i].kind ~= "walk" and route.steps[i].kind ~= "none" then flies = true end
  end
  local minutes = route.minutes > 0 and (" (ABOUT " .. route.minutes .. (route.minutes == 1 and " MINUTE)" or " MINUTES)")) or ""
  rows[1] = { kind = "heading", text = "HOW TO GET THERE" .. minutes }
  for i = 1, #route.steps do
    local s = route.steps[i]
    local text = (#route.steps > 1 and (i .. ". ") or "") .. s.text
    local label = s.map and (s.text:match("flight master at ([^:]+):") or s.text:match("%((.-)%)")
      or s.text:match("from ([^%.]-) to ")) or nil
    rows[#rows + 1] = { kind = "links", parts = { { text = text } }, map = s.map, x = s.x, y = s.y, label = label }
  end
  if flies and route.assumed then rows[#rows + 1] = { kind = "text", text = ASSUMED } end
  return rows
end
