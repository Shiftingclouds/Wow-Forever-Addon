local ADDON, ns = ...

-- Travel routes: real steps from where the character stands to a place.
-- "Go to the flight master at Sentinel Hill, fly to Nethergarde Keep, then
-- ride south-west 400 yards." Game-free: reads ns.Data at call time and never
-- raises when it is missing.
--
-- The world is a small graph: the flight points a faction can use
-- (FCData.taxi), which fly to which (FCData.taxiPaths), and the boats,
-- zeppelins, skyships, the tram and the portal of WoW: Forever with the
-- places they leave from and arrive at (FCData.travelLinks). The route is the
-- quickest way through it, with a walk at each end and between a dock and the
-- next flight master or dock. Walks are straight lines: they know nothing of
-- mountains or walls, and of water only that nobody walks to Teldrassil.
local Travel = {}
ns.Travel = Travel

local WALK, FLY = 8, 30          -- yards a second on foot (or a slow mount), and in the air
local HOP = 10                   -- seconds lost at each flight point
local LINK = { tram = 180, portal = 10 }   -- seconds for a ride, waiting included
local LINK_OTHER = 300                     -- the same for a boat, zeppelin or skyship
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

-- From where one stands to a place, both as World gives them: "150 yards north-east",
-- "right here", or "in Kalimdor" for another continent; and the yards (nil there).
function Travel.Far(c1, n1, w1, c2, n2, w2)
  if c1 ~= c2 then
    local rec = maps()[c2]
    return Travel.Within(rec and rec.name or "another land"), nil
  end
  local away = yardsBetween(n1, w1, n2, w2)
  if away < NEAR then return "right here", away end
  local wind, yards = heading(n1, w1, n2, w2)
  return yards .. " yards " .. wind, away
end

local function capital(text)
  return (text:gsub("^%l", string.upper))
end

-- A continent's name in a sentence ("the Eastern Kingdoms", "Kalimdor"), and
-- where something on it is ("in Kalimdor", "on Zephras Isle").
function Travel.Continent(name)
  return name:find("Kingdoms") and "the " .. name or name
end

function Travel.Within(name)
  return (name:find(" Isle") and "on " or "in ") .. Travel.Continent(name)
end

-- What a ride is called: its kind, unless named here.
local RIDE = { airship = "skyship", tram = "Deeprun Tram" }
-- Where it sets you down: the dock, unless named here.
local LANDING = { tram = "the tram station", portal = "the portal" }

-- "zeppelin to Undercity". A data pack from before the rides had a
-- destination gives the name of the line instead.
local function rideName(link)
  local word = RIDE[link.kind] or link.kind
  if link.to then return word .. " to " .. link.to end
  return word .. " (" .. tostring(link.name) .. ")"
end

-- Places nobody can walk between have different lands. A continent is one
-- land, but for Teldrassil: the tree with Darnassus stands in the sea, and
-- Rut'theran Village lies at its foot, below the portal that leads up to
-- Darnassus. FOOT parts the two on Teldrassil's map: nothing in the village
-- is recorded north of 8810 yards, nothing up in the tree south of 9070.
local TELDRASSIL, DARNASSUS, FOOT = 1438, 1457, 8950

-- The zone a stop is in: its own map, or in a data pack from before each
-- point knew that, the smallest zone around it.
local function zoneOf(p)
  return p.map or (zoneAt(p.c, p.n, p.w))
end

local function landOf(p, portal)
  local map = zoneOf(p)
  if map ~= TELDRASSIL and map ~= DARNASSUS then return p.c end
  -- a data pack without the portal has no way up: leave the tree in one piece
  if portal and map == TELDRASSIL and p.n < FOOT then return "Rut'theran" end
  return "Teldrassil"
end

-- The quickest way from the start to the end for this side (and, when
-- `known` is given, over the flight points the character knows). `class` is
-- the character's ("DRUID"), nil when it is not known.
-- finish.whole: the goal is a whole zone, reached wherever a ride sets you down
-- in it. Returns
--   hops = { { kind = "walk" | "fly" | a travelLinks kind, from, to }, ... },
--   and place = { [id] = { c, n, w, map, mx, my, name, link, leaves } } for every
--   stop: "S" (start), "E" (end), a flight point id, or a dock ("o" .. i where
--   ride i leaves, "d" .. i where it arrives; link is its record).
-- nil when the end cannot be reached.
local function quickest(start, finish, side, known, class)
  local data = ns.Data
  local taxi = data.taxi or {}
  -- The game lists flight points one continent at a time, so `known` may
  -- cover only some continents: one with no recorded point is assumed known.
  local recorded = {}
  for id in pairs(known or {}) do
    if taxi[id] then recorded[taxi[id].c] = true end
  end
  -- A class's own flight master is open to that class and to nobody else.
  -- There is nothing to learn there, so no flight map ever lists it.
  local function canUse(id, node)
    if node.side ~= side and node.side ~= "B" then return false end
    if node.class then return node.class == class end
    return known == nil or known[id] or not recorded[node.c]
  end
  local place = { S = start, E = finish }
  for id, node in pairs(taxi) do
    if canUse(id, node) then
      place[id] = { c = node.c, n = node.x, w = node.y, name = node.name, map = node.map, mx = node.mx, my = node.my }
    end
  end
  -- edges[from] = { { to, seconds, kind }, ... }
  local edges = {}
  local function add(from, to, seconds, kind)
    edges[from] = edges[from] or {}
    edges[from][#edges[from] + 1] = { to, seconds, kind }
  end
  local portal = false
  for i, link in ipairs(data.travelLinks or {}) do
    if link.side == side or link.side == "B" then
      place["o" .. i] = { c = link.c, n = link.x, w = link.y, link = link, leaves = true,
        map = link.map, mx = link.mx, my = link.my }
      place["d" .. i] = { c = link.tc, n = link.tx, w = link.ty, link = link, map = link.tmap }
      add("o" .. i, "d" .. i, LINK[link.kind] or LINK_OTHER, link.kind)
      if link.kind == "portal" then portal = true end
    end
  end
  for _, p in pairs(place) do p.land = landOf(p, portal) end
  -- Landing at such a stop is being there. Nobody is sent to one on foot,
  -- though: walking, the way to a zone is the way to its middle.
  local function there(p)
    return finish and finish.whole and p.land == finish.land and zoneOf(p) == finish.map
  end
  local function walk(from, to)
    local a, b = place[from], place[to]
    add(from, to, yardsBetween(a.n, a.w, b.n, b.w) / WALK, "walk")
  end
  if finish and start.land == finish.land then walk("S", "E") end
  for id, p in pairs(place) do
    if id ~= "S" and id ~= "E" then
      local arrival, departure = p.link and not p.leaves, p.link and p.leaves
      -- from the start to anywhere one can leave from; from anywhere one can arrive at to the end
      if p.land == start.land and not arrival and not there(p) then walk("S", id) end
      if there(p) then
        add(id, "E", 0, "walk")
      elseif finish and p.land == finish.land and not departure then
        walk(id, "E")
      end
      if not p.link then
        for _, to in ipairs((data.taxiPaths or {})[id] or {}) do
          local other = place[to]
          if other then add(id, to, yardsBetween(p.n, p.w, other.n, other.w) / FLY + HOP, "fly") end
        end
      end
      -- to change: from a flight master or an arrival dock to a departure dock or a flight master
      if not departure then
        for other, q in pairs(place) do
          if other ~= id and other ~= "S" and other ~= "E" and q.land == p.land and (p.link or q.link)
            and not (q.link and not q.leaves) and not there(q) then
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
    if at == nil then
      if finish then return nil end
      return best, place, portal
    end
    if at == "E" then break end
    done[at] = true
    for _, e in ipairs(edges[at] or {}) do
      local seconds = least + e[2]
      if best[e[1]] == nil or seconds < best[e[1]] then
        best[e[1]] = seconds
        via[e[1]] = { from = at, to = e[1], kind = e[3], seconds = e[2] }
      end
    end
  end
  local hops, at = {}, "E"
  while via[at] do
    table.insert(hops, 1, via[at])
    at = via[at].from
  end
  return hops, place
end

-- "the Eastern Kingdoms and Kalimdor", from a list of continents.
local function continentNames(list)
  local names = {}
  for i = 1, #list do
    local rec = maps()[list[i]]
    names[i] = Travel.Continent(rec and rec.name or "one continent")
  end
  return table.concat(names, " and ")
end

local SIDE_NAME = { A = "the Alliance", H = "the Horde" }

-- A route from one map position to another.
--   from, to: { map, x, y }; to.name is what the end is called ("the vendor").
--   side: "A" or "H". known: set of flight point ids the character knows, or
--   nil when that is not recorded (every point of the side is then assumed).
--   class: the character's class ("DRUID"), or nil when it is not known.
-- When to.name is the name of the map itself, the whole zone is the goal: the
-- route is done as soon as it lands there.
-- Returns nil when either place is not on a map the data knows, else
--   { steps = { { kind, text, map, x, y, label (a pin for the step, when it has one) } },
--     minutes, assumed (true when it flies over points that were never recorded),
--     guessed (the continents, in words, where it does) }.
-- kind: "walk", "fly", a travelLinks kind, or "none" for "no route".
function Travel.Route(from, to, side, known, class)
  if not ns.Data or not from or not to then return nil end
  local c1, n1, w1 = world(from.map, from.x, from.y)
  local c2, n2, w2 = world(to.map, to.x, to.y)
  if not c1 or not c2 then return nil end
  local name = to.name or "it"
  local wholeZone = name == maps()[to.map].name
  local route = { steps = {}, minutes = 0, assumed = false }
  local function step(kind, text, at, label)
    local s = { kind = kind, text = text }
    if at then
      if at.map and at.mx then
        s.map, s.x, s.y = at.map, at.mx, at.my
      else   -- a data pack from before each point knew its own map
        s.map, s.x, s.y = zoneAt(at.c, at.n, at.w)
      end
      s.label = label
    end
    route.steps[#route.steps + 1] = s
  end

  if c1 == c2 and yardsBetween(n1, w1, n2, w2) < NEAR then
    step("walk", "You are here.")
    return route
  end
  local hops, place = quickest({ c = c1, n = n1, w = w1, map = from.map },
    { c = c2, n = n2, w = w2, map = to.map, whole = wholeZone }, side, known, class)
  if not hops then
    local all = maps()
    if c1 == c2 then
      step("none", capital(name) .. " is across the water. No way there is recorded for "
        .. (SIDE_NAME[side] or "your side") .. " yet.")
    else
      step("none", capital(name) .. " is " .. Travel.Within(all[c2].name or "another continent") .. ". You are "
        .. Travel.Within(all[c1].name or "this one") .. ". No route across is recorded yet.")
    end
    return route
  end

  local seconds, guessed = 0, {}
  local taxi = ns.Data.taxi or {}
  local function assume(id)
    local node = taxi[id]
    if node.class or (known and known[id]) or guessed[node.c] then return end
    guessed[node.c] = true
    guessed[#guessed + 1] = node.c
  end
  local i = 1
  while i <= #hops do
    local hop = hops[i]
    local a, b = place[hop.from], place[hop.to]
    seconds = seconds + hop.seconds
    if hop.kind == "walk" then
      local wind, yards = heading(a.n, a.w, b.n, b.w)
      if hop.from == "S" and hop.to == "E" then
        step("walk", capital(name) .. " is " .. wind .. " of you, about " .. yards .. " yards.")
      elseif hop.to == "E" and wholeZone and zoneOf(a) == to.map then
        seconds = seconds - hop.seconds   -- the last ride already ended in the zone asked for
      elseif yardsBetween(a.n, a.w, b.n, b.w) >= NEAR then
        if hop.to == "E" then
          step("walk", "From " .. (a.link and (LANDING[a.link.kind] or "the dock") or a.name) .. " go " .. wind
            .. ", about " .. yards .. " yards, to " .. (wholeZone and "the middle of " or "") .. name .. ".")
        elseif b.link then
          step("walk", "Go to the " .. rideName(b.link) .. ": " .. wind .. ", about " .. yards .. " yards.",
            b, capital(rideName(b.link)))
        else
          step("walk", "Go to the flight master at " .. b.name .. ": " .. wind .. ", about " .. yards .. " yards.",
            b, b.name)
        end
      end
    elseif hop.kind == "fly" then
      -- several flights in a row are one trip: the game flies you through
      local last = i
      while hops[last + 1] and hops[last + 1].kind == "fly" do
        last = last + 1
        seconds = seconds + hops[last].seconds
      end
      for h = i, last do
        assume(hops[h].from)
        assume(hops[h].to)
      end
      step("fly", "Fly from " .. a.name .. " to " .. place[hops[last].to].name .. ".", a, a.name)
      i = last
    else
      -- A ship that stops on its way is one ride: it sails on from the pier it
      -- stopped at. Between the two sailings stands a walk of a few yards.
      local last = i
      while hops[last + 2] and hops[last + 1].kind == "walk" do
        local off, on = place[hops[last + 1].from], place[hops[last + 1].to]
        if not on.leaves or on.link.name ~= a.link.name or yardsBetween(off.n, off.w, on.n, on.w) >= NEAR then break end
        last = last + 2
        seconds = seconds + hops[last].seconds
      end
      local text, stay = "Take the " .. rideName(a.link), place[hops[last].to].link.to
      if last > i and stay then text = text .. " and stay on it until " .. stay end
      step(hop.kind, text .. ".", a, capital(rideName(a.link)))
      i = last
    end
    i = i + 1
  end
  route.minutes = math.max(1, math.floor(seconds / 60 + 0.5))
  if #guessed > 0 then
    route.assumed, route.guessed, route.continents = true, continentNames(guessed), #guessed
  end
  if #route.steps == 0 then step("walk", "You are here.") end
  return route
end

-- What the character knows ---------------------------------------------------------------------

-- The flight points this character has been seen to know, as a set of ids,
-- or nil when none were ever recorded.
function Travel.Known()
  local mine = ns.State.Mine("flightPoints")
  if next(mine) == nil then return nil end
  return mine
end

-- Remember flight points the game just listed as known (a list of ids). Points
-- are only ever added: one the character knows can still be out of reach from
-- this flight master, and the game then lists it like one never learned.
function Travel.Learn(ids)
  local mine = ns.State.Mine("flightPoints")
  for i = 1, #ids do mine[ids[i]] = true end
end

-- Minutes from where the character stands to any number of places, as Travel.To
-- counts them, for choosing between many: the ways are worked out once, and only
-- the last walk is added for each place. Returns a function of { map, x, y } that
-- gives the minutes, or nil where no way is known; nil without a position or side.
function Travel.Minutes(state)
  local zone = state and state.zone
  if not (ns.Data and zone and zone.map and zone.x and zone.y and state.faction) then return nil end
  local c, n, w = world(zone.map, zone.x, zone.y)
  if not c then return nil end
  local best, place, portal = quickest({ c = c, n = n, w = w, map = zone.map }, nil, state.faction,
    Travel.Known(), state.class)
  return function(map, x, y)
    local c2, n2, w2 = world(map, x, y)
    if not c2 then return nil end
    if c2 == c and yardsBetween(n, w, n2, w2) < NEAR then return 0 end
    local land, least = landOf({ c = c2, n = n2, w = w2, map = map }, portal), nil
    for id, seconds in pairs(best) do
      local p = place[id]
      if p.land == land and not p.leaves then   -- not from a pier one only leaves from
        local all = seconds + yardsBetween(p.n, p.w, n2, w2) / WALK
        if least == nil or all < least then least = all end
      end
    end
    return least and math.max(1, math.floor(least / 60 + 0.5))
  end
end

-- For the pages ------------------------------------------------------------------------------------

-- The route from where the character stands (state.zone) to a place
-- { map, x, y, name }; nil when the character's position or faction is not known.
function Travel.To(place, state)
  local zone = state and state.zone
  if not zone or zone.map == nil or zone.x == nil or zone.y == nil or not state.faction then return nil end
  return Travel.Route({ map = zone.map, x = zone.x, y = zone.y }, place, state.faction, Travel.Known(), state.class)
end

local function assumedNote(route)
  return "This assumes you know every flight point in " .. route.guessed .. ". Open a flight master's map "
    .. (route.continents > 1 and "on each continent" or "there") .. " once and it will use only yours."
end

-- The route as rows for an entity page's list: a heading, one row per step
-- (with the step's place for the Show on map button), and a note when the
-- flight points were assumed. Empty when there is no route to give. route: what
-- Travel.To gave for the same place, when the page has asked already.
function Travel.Rows(place, state, route)
  route = route or Travel.To(place, state)
  local rows = {}
  if not route or #route.steps == 0 then return rows end
  local minutes = route.minutes > 0 and (" (ABOUT " .. route.minutes .. (route.minutes == 1 and " MINUTE)" or " MINUTES)")) or ""
  rows[1] = { kind = "heading", text = "How to get there" .. minutes }
  for i = 1, #route.steps do
    local s = route.steps[i]
    local text = (#route.steps > 1 and (i .. ". ") or "") .. s.text
    rows[#rows + 1] = { kind = "links", wrap = true, parts = { { text = text } },
      map = s.map, x = s.x, y = s.y, label = s.label }
  end
  if route.assumed then rows[#rows + 1] = { kind = "text", text = assumedNote(route) } end
  return rows
end
