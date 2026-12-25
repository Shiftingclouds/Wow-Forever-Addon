local ADDON, ns = ...

-- "Where do I get this item": nearest vendor, gathering, recipes, drops, and
-- what else is known. The everyday way comes first, the rare one last.
-- Game-free: reads ns.Data at call time and never raises when it is missing.
local Sources = {}
ns.Sources = Sources

local floor = math.floor

local function npcName(id)
  local data = ns.Data
  local npc = data and data.npcs and data.npcs[id]
  return (npc and npc.name) or ("NPC " .. tostring(id))
end

local function mapRecord(map)
  local data = ns.Data
  if map == nil or not data or not data.maps then return nil end
  return data.maps[map]
end

local function spotsOf(id)
  local data = ns.Data
  local npc = data and data.npcs and data.npcs[id]
  return npc and npc.spots or nil
end

-- No decimals at 10 and above, one decimal below. A recorded chance never
-- reads "0.0", which would say that the item never comes.
local function percent(pct)
  local tenth = floor(pct * 10 + 0.5) / 10
  if pct > 0 and tenth < 0.1 then return "under 0.1" end
  if tenth >= 10 then return string.format("%d", floor(pct + 0.5)) end
  return string.format("%.1f", tenth)
end

Sources.Percent = percent

-- What keeps every character from someone: 2 they stand in a raid that is not
-- open yet, 1 they deal only with those who have earned standing first, 0 nothing.
local function hurdle(npc)
  return npc and (npc.closed and 2 or npc.needs and 1) or 0
end

-- The same in words, or nil.
local function hurdleText(npc)
  if npc and npc.closed then return "in " .. npc.closed .. ", not open yet" end
  if npc and npc.needs then return "needs " .. npc.needs .. " reputation" end
  return nil
end

-- The ids whose creature serves `faction` ("A" or "H"): a creature with the
-- other side's `side` is left out. With no faction nothing is left out. Those
-- behind a hurdle are left out as well, unless nobody else is left.
local function usable(npcIDs, faction)
  local data = ns.Data
  local npcs = data and data.npcs
  local out, least = {}, nil
  for i = 1, #npcIDs do
    local rec = npcs and npcs[npcIDs[i]]
    local side = rec and rec.side
    if side == nil or faction == nil or side == faction then
      local behind = hurdle(rec)
      if least == nil or behind < least then out, least = {}, behind end
      if behind == least then out[#out + 1] = npcIDs[i] end
    end
  end
  return out
end

-- Is this the map of a zone or a city? A continent has no rect.
local function isZone(map)
  local rec = mapRecord(map)
  return rec ~= nil and type(rec.rect) == "table"
end

-- Is this the map of a continent, or of the whole world?
local function isContinent(map)
  local rec = mapRecord(map)
  if rec == nil or isZone(map) then return false end
  local above = mapRecord(rec.parent)
  return above == nil or above.parent == nil
end

-- Has one of these people a place on the map of a zone or a city? Then the
-- places some of them have on a continent's map are passed over.
local function anyInZones(npcIDs)
  for i = 1, #npcIDs do
    local spots = spotsOf(npcIDs[i])
    for j = 1, spots and #spots or 0 do
      if isZone(spots[j][1]) then return true end
    end
  end
  return false
end

-- The home zones and cities of each side: a creature found only there is no
-- advice for the other side while there is another one.
local HOMES = {
  A = { [1426] = true, [1429] = true, [1432] = true, [1436] = true, [1438] = true, [1439] = true,
    [1453] = true, [1455] = true, [1457] = true },
  H = { [1411] = true, [1412] = true, [1413] = true, [1420] = true, [1421] = true,
    [1454] = true, [1456] = true, [1458] = true },
}
local THEIR_HOMES = { A = HOMES.H, H = HOMES.A }

-- How wide and how high a map is, in yards. Zone maps are wider than high, so
-- distances in fractions of the map are not distances. 1 and 1 without a rect.
local function mapSize(map)
  local rec = mapRecord(map)
  local r = rec and rec.rect
  if type(r) ~= "table" or not (r[1] and r[2] and r[3] and r[4]) then return 1, 1 end
  return r[4] - r[3], r[2] - r[1]
end

-- npcID|nil, spot|nil. Closest on the zone's map, else a sibling map (same
-- parent), else any spot, else the first NPC with no spot. A place on a
-- continent's map counts only when nobody has one on a zone's. With a faction,
-- creatures serving only the other side are never chosen.
function Sources.Nearest(npcIDs, zone, faction)
  if not npcIDs then return nil, nil end
  npcIDs = usable(npcIDs, faction)
  if #npcIDs == 0 then return nil, nil end
  zone = zone or {}
  local map, x, y = zone.map, zone.x, zone.y
  local located = x ~= nil and y ~= nil
  local zoned = anyInZones(npcIDs)
  if map ~= nil then
    local best, bestSpot, bestDist
    local width, height = mapSize(map)
    local atSea = zoned and isContinent(map)   -- on no zone's map: nobody is "here"
    for i = 1, #npcIDs do
      local spots = spotsOf(npcIDs[i])
      for j = 1, spots and #spots or 0 do
        local s = spots[j]
        if s[1] == map and not atSea then
          local d = located and (((s[2] - x) * width) ^ 2 + ((s[3] - y) * height) ^ 2) or 0
          if not best or d < bestDist then best, bestSpot, bestDist = npcIDs[i], s, d end
        end
      end
      if best and not located then return best, bestSpot end
    end
    if best then return best, bestSpot end
    local rec = mapRecord(map)
    local parent = rec and rec.parent
    if parent ~= nil and atSea then parent = map end   -- the zones of that continent
    if parent ~= nil then
      -- Without a local vendor, compare recorded spots in world yards.
      -- The first NPC in database order can be a continent's length away.
      local continent, north, west
      if located and ns.Travel then continent, north, west = ns.Travel.World(map, x, y) end
      for i = 1, #npcIDs do
        local spots = spotsOf(npcIDs[i])
        for j = 1, spots and #spots or 0 do
          local spot = spots[j]
          local other = mapRecord(spot[1])
          if other and other.parent == parent and not (zoned and isContinent(spot[1])) then
            if not continent then return npcIDs[i], spot end
            local there, n, w = ns.Travel.World(spot[1], spot[2], spot[3])
            local d = there == continent and ((north - n) ^ 2 + (west - w) ^ 2) or math.huge
            if not best or d < bestDist then best, bestSpot, bestDist = npcIDs[i], spot, d end
          end
        end
      end
      if best then return best, bestSpot end
    end
  end
  local any, anySpot
  for i = 1, #npcIDs do
    local spots = spotsOf(npcIDs[i])
    for j = 1, spots and #spots or 0 do
      if isZone(spots[j][1]) then return npcIDs[i], spots[j] end
      if not any then any, anySpot = npcIDs[i], spots[j] end
    end
  end
  return any or npcIDs[1], anySpot
end

-- Trainers ----------------------------------------------------------------------------------------

-- A seller nearby is worth a try; a trainer is worth a journey, so it has to
-- be one this character can get to and who will teach them. From the best:
local HERE = 1        -- in the zone they are in now
local OUTSIDE = 2     -- in a city, or a zone that is not above their level
local THEIRS = 3      -- the same, but in a home zone of the other side
local INSIDE = 4      -- in a dungeon that is not above their level
local UNPLACED = 5    -- somewhere the pack does not know
local HIGH = 6        -- where the creatures are above their level
local STANDING = 7    -- deals only with those who have earned standing with a faction
local CLOSED = 8      -- in a raid that is not open yet

local HUGE = math.huge
local NO_ZONE = {}

-- Is the zone a home of the other side in which no flight master serves this
-- one? (The Barrens are the Horde's, but Ratchet is open to all.)
local function isTheirs(map, faction)
  local theirs = THEIR_HOMES[faction]
  if not (theirs and theirs[map]) then return false end
  for _, node in pairs(ns.Data.taxi or {}) do
    if node.map == map and (node.side == faction or node.side == "B") then return false end
  end
  return true
end

-- The place of a dungeon's entrance, one table for each, so that the way to it
-- is remembered like the others.
local doors = setmetatable({}, { __mode = "k" })
local function doorOf(entrance)
  if entrance and not doors[entrance] then doors[entrance] = { entrance.map, entrance.x, entrance.y } end
  return entrance and doors[entrance]
end

-- One entry per place of each trainer who serves the character's side:
-- { npc, order, group, spot, place = what a way leads to, low = its zone's level }.
local function trainerPlaces(ids, state, level)
  local data = ns.Data
  local npcs = data and data.npcs or {}
  local zone, faction = state.zone or NO_ZONE, state.faction
  local here = zone.map
  if isContinent(here) and anyInZones(ids) then here = nil end   -- at sea: in no zone
  local out = {}
  local function add(npc, order, group, spot, place, low)
    if group < HIGH and group ~= HERE and level and low and low > level then group = HIGH end
    out[#out + 1] = { npc = npc, order = order, group = group, spot = spot, place = place, low = low or 0 }
  end
  for i = 1, #ids do
    local npc, rec = ids[i], npcs[ids[i]]
    if not (rec and rec.side and faction and rec.side ~= faction) then
      local behind = hurdle(rec)
      local group = behind == 2 and CLOSED or behind == 1 and STANDING or nil
      local spots = rec and rec.spots
      local found, first = false, spots and spots[1]
      for j = 1, spots and #spots or 0 do
        local s = spots[j]
        local own = here ~= nil and s[1] == here
        if own or isZone(s[1]) then
          found = true
          add(npc, i, group or own and HERE or isTheirs(s[1], faction) and THEIRS or OUTSIDE, s, s,
            mapRecord(s[1]) and mapRecord(s[1]).low)
        end
      end
      if not found then
        local dungeon = rec and rec.dungeon and data.dungeons and data.dungeons[rec.dungeon]
        add(npc, i, group or (dungeon and not first and INSIDE or UNPLACED), first,
          first or (dungeon and doorOf(dungeon.entrance)), dungeon and dungeon.suggested and dungeon.suggested[1])
      end
    end
  end
  return out
end

-- A way takes a millisecond to work out and the profession page asks again on
-- every change of the bags, so the minutes to each place are remembered until
-- the character moves on, learns a flight point or the pack changes. The way
-- starts in the middle of a cell, 20 to a map, so a few steps change nothing;
-- the cell they came from is kept too, for someone gathering between two.
local CELLS = 20
local fromHere, fromBefore = {}, {}   -- { key, data, minutes = { [place] = minutes } }

-- Where all ways start from, as Travel.To wants it; nil when the character's
-- place or side is not known.
local function startOf(state)
  local zone = state.zone or NO_ZONE
  if not (ns.Travel and state.faction and zone.map and zone.x and zone.y) then return nil end
  local x, y = (floor(zone.x * CELLS) + 0.5) / CELLS, (floor(zone.y * CELLS) + 0.5) / CELLS
  local points = 0
  for _ in pairs(ns.Travel.Known() or {}) do points = points + 1 end
  local key = table.concat({ zone.map, x, y, state.faction, state.class or "", points }, "|")
  if fromHere.key ~= key or fromHere.data ~= ns.Data then fromHere, fromBefore = fromBefore, fromHere end
  if fromHere.key ~= key or fromHere.data ~= ns.Data then
    fromHere = { key = key, data = ns.Data, minutes = {} }
  end
  return { zone = { map = zone.map, x = x, y = y }, faction = state.faction, class = state.class }
end

local function minutesTo(place, start)
  local known = fromHere.minutes[place]
  if known == nil then
    if fromHere.ways == nil then fromHere.ways = ns.Travel.Minutes(start) or false end
    known = fromHere.ways and fromHere.ways(place[1], place[2], place[3]) or HUGE
    fromHere.minutes[place] = known
  end
  return known
end

local function isCity(place)
  local rec = place and mapRecord(place[1])
  return rec ~= nil and rec.low == nil and isZone(place[1])
end

-- Without a start: the straight line on the character's own continent. A
-- wild zone counts for half as far again: the straight line crosses it.
local WILD = 1.5
local function straightTo(place, zone)
  if zone.map == nil then return 0 end
  if zone.x == nil or zone.y == nil or not ns.Travel then
    local here, there = mapRecord(zone.map), mapRecord(place[1])
    return here and there and here.parent == there.parent and 1 or 2
  end
  local c1, n1, w1 = ns.Travel.World(zone.map, zone.x, zone.y)
  local c2, n2, w2 = ns.Travel.World(place[1], place[2], place[3])
  if c1 == nil or c1 ~= c2 then return HUGE end
  return math.sqrt((n1 - n2) ^ 2 + (w1 - w2) ^ 2) * (isCity(place) and 1 or WILD)
end

-- How far a trainer's place is, for comparing two of one group.
local function farTo(t, trip)
  if t.far == nil then
    local zone = trip.state.zone or NO_ZONE
    if t.place == nil then
      t.far = HUGE
    elseif t.group == HERE then
      local width, height = mapSize(zone.map)
      t.far = zone.x and zone.y and ((t.place[2] - zone.x) * width) ^ 2 + ((t.place[3] - zone.y) * height) ^ 2 or 0
    else
      if trip.start == nil then trip.start = startOf(trip.state) or false end
      t.far = trip.start and minutesTo(t.place, trip.start) or straightTo(t.place, zone)
    end
  end
  return t.far
end

-- Is trainer a, of the same group, the better one to go to? Where all are above
-- the character, the least high zone; then the sooner reached; then a city.
local function better(a, b, trip)
  if a.group == HIGH and a.low ~= b.low then return a.low < b.low end
  local far, other = farTo(a, trip), farTo(b, trip)
  if far ~= other then return far < other end
  local city, otherCity = isCity(a.place), isCity(b.place)
  if city ~= otherCity then return city end
  return a.order < b.order
end

-- The trainers of a list for this character, best first, at most `max`: who
-- stands in their zone, then who is reached soonest (in a home zone of the
-- other side only after the rest). Those they cannot get to or who will not
-- teach them come after all the others. Rows: { npc, spot (nil: inside a
-- dungeon, or not recorded), says = what is in the way, or nil }.
-- level: the level it can be learned at, when that is above the character's.
function Sources.Trainers(ids, state, max, level)
  state = state or {}
  local npcs = ns.Data and ns.Data.npcs or {}
  local own = type(state.level) == "number" and state.level > 0 and state.level or nil
  local pool = trainerPlaces(ids or {}, state, own and math.max(own, level or 0))
  local trip, out = { state = state }, {}
  while #pool > 0 and #out < max do
    local group = CLOSED
    for i = 1, #pool do group = math.min(group, pool[i].group) end
    local best
    for i = 1, #pool do
      local t = pool[i]
      if t.group == group and (best == nil or better(t, best, trip)) then best = t end
    end
    out[#out + 1] = { npc = best.npc, spot = best.spot, says = hurdleText(npcs[best.npc]) }
    for i = #pool, 1, -1 do
      if pool[i].npc == best.npc then table.remove(pool, i) end
    end
  end
  return out
end

-- npcID|nil, spot|nil, says|nil: the first of them.
function Sources.Trainer(ids, state, level)
  local best = Sources.Trainers(ids, state, 1, level)[1]
  if best == nil then return nil, nil, nil end
  return best.npc, best.spot, best.says
end

-- Is comparing farm sites the way to this item, when `source` is what is said of it?
-- Not for what is crafted, disenchanted, lies in a container (clams) or is owned already:
-- the sites on record are creatures that drop it once in a blue moon.
local NOT_FARMED = { craft = true, disenchant = true, inside = true, stock = true }
function Sources.Farmed(itemID, source)
  local farms = ns.Data and ns.Data.farms
  return farms ~= nil and farms[itemID] ~= nil and not (source and NOT_FARMED[source.kind])
end

-- Lines ---------------------------------------------------------------------------------------------

-- The pack writes 0 for a chance it has no record of: treat it as missing.
local function recordedChance(pct)
  if type(pct) == "number" and pct > 0 then return pct end
  return nil
end

local ENOUGH_LOOTS = 20   -- a percentage from fewer loots than this says little

-- "1 of 4 loots", "54 of 519 loots".
local function lootText(n, of)
  return n .. " of " .. of .. (of == 1 and " loot" or " loots")
end

local SIDE_NAME = { A = "Alliance", H = "Horde" }

local function push(list, row)
  list = list or {}
  list[#list + 1] = row
  return list
end

-- 1 a creature of the player's zone, 3 one found only in the homes of the
-- other side (theirs), 2 any other. One that comes with an event is not there
-- today, whatever its place.
local function nearness(npc, map, theirs)
  local spots = npc and npc.spots
  local home, elsewhere = false, false
  for i = 1, spots and #spots or 0 do
    local at = spots[i][1]
    if at == map and not npc.event then return 1 end
    if theirs and theirs[at] then home = true elseif not elsewhere then elsewhere = isZone(at) end
  end
  return home and not elsewhere and 3 or 2
end

-- A creature that gives the item less than a tenth as often as the best one
-- is not put first for being near: 0.01% here is no match for 29% next door.
local FAR_LESS = 10

-- Rows of the pack's `drops` or `skins`, best first: creatures of the player's
-- zone, the others, those of the other side's homes; within each as the pack
-- has them, by the loots counted. Apart from them, in two lists of their own
-- (nil when empty): creatures of a raid that is not open yet, and (spare: true)
-- those of the player's own side, which are not for killing.
local function sortRows(rows, map, faction, spare)
  local npcs, theirs = ns.Data.npcs or {}, THEIR_HOMES[faction]
  local here, rest, far, closed, own, best
  for i = 1, #rows do
    local row = rows[i]
    local npc = npcs[row.npc]
    if npc and npc.closed then
      closed = push(closed, row)
    elseif spare and faction and npc and npc.side == faction then
      own = push(own, row)
    else
      local pct = row.pct or 0
      best = best or pct
      local near = nearness(npc, map, theirs)
      if near == 3 then far = push(far, row)
      elseif near == 1 and (pct == 0 or pct * FAR_LESS >= best) then here = push(here, row)
      else rest = push(rest, row) end
    end
  end
  local out = here or rest or far or {}
  if rest and out ~= rest then for i = 1, #rest do out[#out + 1] = rest[i] end end
  if far and out ~= far then for i = 1, #far do out[#out + 1] = far[i] end end
  return out, closed, own
end

-- The zone to name for a creature that is not in the player's: the first place
-- recorded, outside the other side's homes when there is one. Nil when the
-- player's own zone is not known.
local function zoneElsewhere(npc, map, faction)
  local spots = map ~= nil and npc and not npc.closed and npc.spots
  if not spots then return nil end
  local theirs = THEIR_HOMES[faction]
  local found
  for i = 1, #spots do
    local at = spots[i][1]
    if at == map then return nil end
    if isZone(at) and (found == nil or (theirs and theirs[found] and not theirs[at])) then found = at end
  end
  return found and mapRecord(found).name
end

-- One line of the panel beside the profession window holds about this many letters.
local LINE = 46

-- The creature with its chance, the loots counted in Forever behind it, and
-- the event it appears in: "Name (10%, 54 of 519 loots)". After a few loots
-- only the count is given, so one lucky kill never reads "100%". The zone of a
-- creature elsewhere is named as long as the line stays short.
local function chanceText(prefix, row, pct, map, faction, side)
  local facts = {}
  local counted = row.n and row.of and row.of > 0
  if pct and not (counted and row.of < ENOUGH_LOOTS) then facts[1] = percent(pct) .. "%" end
  if counted then facts[#facts + 1] = lootText(row.n, row.of) end
  local npc = ns.Data.npcs and ns.Data.npcs[row.npc]
  if npc and npc.event then facts[#facts + 1] = "only during " .. npc.event end
  if side then facts[#facts + 1] = SIDE_NAME[side] end
  if npc and npc.closed then facts[#facts + 1] = hurdleText(npc) end
  local name = prefix .. npcName(row.npc)
  local tail = #facts > 0 and (" (" .. table.concat(facts, ", ") .. ")") or ""
  local room = LINE - #name - #tail - 4
  local zone = room > 0 and zoneElsewhere(npc, map, faction)
  if zone and #zone <= room then return name .. " in " .. zone .. tail end
  return name .. tail
end

Sources.LootText = lootText

-- The nearest of some sellers as a source, or nil when none serves the
-- player's side. list: entries of the pack's `vendors` or `special`. Then his
-- entry in the list, what keeps characters from him, in words, or nil, and
-- whether that is a raid nobody can enter yet.
local function sellerSource(list, zone, faction)
  local ids, byNpc = {}, {}
  for i = 1, #list do
    ids[i] = list[i].npc
    byNpc[ids[i]] = list[i]
  end
  local npc, spot = Sources.Nearest(ids, zone, faction)
  if not npc then return nil end
  local entry = { kind = "vendor", npc = npc }
  local text = "Sold by " .. npcName(npc)
  if spot then
    entry.map, entry.x, entry.y = spot[1], spot[2], spot[3]
    local rec = mapRecord(spot[1])
    if rec and rec.name then text = text .. ", " .. rec.name end
  end
  entry.text = text
  local rec = ns.Data.npcs and ns.Data.npcs[npc]
  return entry, byNpc[npc], hurdleText(rec), rec and rec.closed ~= nil
end

-- The nearest of the item's everyday sellers, who take gold. Nil and the
-- source for one who only stands in a raid that is not open yet.
local function vendorSource(itemID, src, zone, faction)
  if #src.vendors == 0 then return nil end
  local entry, seller, hurdle, closed = sellerSource(src.vendors, zone, faction)
  if not entry then return nil end
  entry.price = ns.Prices and ns.Prices.Vendor(itemID, entry.npc) or seller.price
  if hurdle then entry.text = entry.text .. " (" .. hurdle .. ")" end
  if closed then return nil, entry end
  return entry
end

-- `special` sellers: those not always there (rare), or those who take
-- something other than gold. The reason stands behind the place. Nil and the
-- source for one who only stands in a raid that is not open yet.
local function specialSource(src, rare, zone, faction)
  local list = {}
  for i = 1, src.special and #src.special or 0 do
    local s = src.special[i]
    if (s.occasional or false) == rare then list[#list + 1] = s end
  end
  if #list == 0 then return nil end
  local entry, seller, hurdle, closed = sellerSource(list, zone, faction)
  if not entry then return nil end
  local facts = { seller.why }
  if seller.price and ns.Prices then
    entry.price = seller.price
    facts[#facts + 1] = ns.Prices.Format(seller.price) .. " each"
  end
  -- the pack's reason already says that a raid is not open
  if hurdle and not (closed and seller.why) then facts[#facts + 1] = hurdle end
  if #facts > 0 then entry.text = entry.text .. " (" .. table.concat(facts, ", ") .. ")" end
  if closed then return nil, entry end
  return entry
end

-- Up to three names of maps and their ids, from { map = id } rows, each once.
local function mapNames(rows)
  local names, maps, seen = {}, {}, {}
  for i = 1, rows and #rows or 0 do
    local map = rows[i].map
    local rec = mapRecord(map)
    if rec and rec.name and #names < 3 and not seen[map] then
      seen[map] = true
      names[#names + 1] = rec.name
      maps[#maps + 1] = map
    end
  end
  return names, maps
end

-- Fish: the waters of the Farms page where they are recorded.
local function fishSource(itemID, src)
  local farms = ns.Data.farms and ns.Data.farms[itemID]
  local waters = {}
  for i = 1, farms and #farms or 0 do
    if farms[i].kind == "fish" then waters[#waters + 1] = farms[i] end
  end
  if #waters == 0 and not (src and src.fished) then return nil end   -- not from the water
  table.sort(waters, function(a, b)
    if (a.n or 0) ~= (b.n or 0) then return (a.n or 0) > (b.n or 0) end
    return a.map < b.map
  end)
  local names, maps = mapNames(waters)
  return { kind = "gather", maps = maps,
    text = #names > 0 and ("Fished in " .. table.concat(names, ", ")) or "Caught by fishing" }
end

local QUALITY = { [2] = "uncommon", [3] = "rare", [4] = "epic" }

-- The node the item comes from most often. A vein that gives a gem now and
-- then says how often; one that gives its own ore needs no number.
local MOSTLY = 50
local function nodeSource(src)
  local node = src and src.nodes and src.nodes[1]
  if not node then return nil end
  local obj = ns.Data.objs and ns.Data.objs[node.obj]
  local text = "Gathered from " .. (obj and obj.name or ("object " .. tostring(node.obj)))
  local pct = recordedChance(node.pct)
  if pct and pct < MOSTLY then text = text .. " (" .. percent(pct) .. "%)" end
  local names, maps = mapNames(src.zones)
  if #names > 0 then text = text .. " in " .. table.concat(names, ", ") end
  return { kind = "gather", text = text, obj = node.obj, maps = maps }, pct
end

-- A recipe that turns one thing into another and back again (Earth to Water,
-- Water to Air ...) is the last way to get a material, not the first.
local function isTransmute(r)
  return type(r.name) == "string" and r.name:sub(1, 9) == "Transmute"
end

-- No line comes twice: two creatures of one name with the same chance are one line.
local function add(out, entry)
  if not entry then return end
  for i = 1, #out do
    if out[i].text == entry.text then return end
  end
  out[#out + 1] = entry
end

local PREFIX = { skin = "Skinned from ", drop = "Dropped by " }

-- side: whose creatures these are, to be said behind the chance (nil: say nothing).
-- closed: they stand in a raid that is not open yet.
local function addCreatures(out, kind, rows, map, faction, side, closed)
  for i = 1, rows and #rows or 0 do
    local pct = recordedChance(rows[i].pct)
    add(out, { kind = kind, npc = rows[i].npc, pct = pct, closed = closed,
      text = chanceText(PREFIX[kind], rows[i], pct, map, faction, side) })
  end
end

local function addRecipes(out, recipes, transmutes)
  for i = 1, #recipes do
    local r = recipes[i]
    if isTransmute(r) == transmutes then
      local prof = ns.Data.professions and ns.Data.professions[r.skillLine]
      add(out, { kind = "craft", recipe = r.spell,
        text = "Made with " .. (prof and prof.name or "a profession") .. ": "
          .. (r.name or ("Recipe " .. tostring(r.spell))) })
    end
  end
end

-- faction: "A", "H" or nil; vendors of the other side are not offered, nor
-- creatures of the player's own side as something to kill. No line comes twice,
-- and what stands in a raid that is not open yet comes after all the rest.
function Sources.For(itemID, zone, faction)
  local out = {}
  local data = ns.Data
  if not data or itemID == nil then return out end
  local src = data.sources and data.sources[itemID]
  local map = zone and zone.map

  local vendor, closedSeller
  if src and src.vendors then vendor, closedSeller = vendorSource(itemID, src, zone, faction) end
  if src and not vendor then
    local closed
    vendor, closed = specialSource(src, false, zone, faction)
    closedSeller = closedSeller or closed
  end
  add(out, vendor)

  -- Leather, herbs and fish come from the world before anyone makes them (Light
  -- Leather from scraps); a bolt or a bar comes from its recipe before a drop.
  -- A node that gives the thing less often than a creature does, by a good
  -- number of loots, comes after the creatures.
  local node, often = nodeSource(src)
  local drops, closedDrops, ownDrops
  if src and src.drops then drops, closedDrops, ownDrops = sortRows(src.drops, map, faction, true) end
  local best = drops and drops[1]
  local behind = node and often and best and (best.of or 0) >= ENOUGH_LOOTS and often < (best.pct or 0)
  if not behind then add(out, node) end
  local skins, closedSkins
  if src and src.skins then skins, closedSkins = sortRows(src.skins, map, faction) end
  addCreatures(out, "skin", skins, map, faction)
  local fish = fishSource(itemID, src)
  if src and src.fished then add(out, fish) end
  local recipes = ns.Recipes and ns.Recipes.Making(itemID) or {}
  addRecipes(out, recipes, false)
  if src then
    local de = src.disenchant
    if de and QUALITY[de.quality] and de.low then
      add(out, { kind = "disenchant", text = "From disenchanting " .. QUALITY[de.quality] .. " items, item level "
        .. de.low .. (de.high and ("-" .. de.high) or "+") })
    end
    -- the build names a container beside drops only when it is the better way
    local inside = src.inside and #src.inside > 0
      and { kind = "inside", text = "Found in: " .. table.concat(src.inside, ", ") }
    if src.drops then add(out, inside) end   -- else it follows below
    addCreatures(out, "drop", drops, map, faction)
    if behind then add(out, node) end
    if src.world then
      add(out, { kind = "world", level = src.world, text = "World drop from enemies level " .. src.world .. " and up" })
    end
    for i = 1, src.quests and #src.quests or 0 do
      local text = "Quest reward: " .. src.quests[i]
      if src.questSide and src.questSide ~= faction and SIDE_NAME[src.questSide] then
        text = text .. " (" .. SIDE_NAME[src.questSide] .. " only)"
      end
      add(out, { kind = "quest", text = text })
    end
    if not src.drops then add(out, inside) end
    if src.ground then
      local zones = {}
      for i = 1, #src.ground do zones[i] = { map = src.ground[i] } end
      local names, maps = mapNames(zones)
      add(out, { kind = "gather", maps = maps, text = "Picked up from the ground"
        .. (#names > 0 and (" in " .. table.concat(names, ", ")) or "") })
    end
    if src.nameless then add(out, { kind = "drop", text = "Dropped by a creature whose name is not recorded" }) end
  end
  if not (src and src.fished) then add(out, fish) end   -- an essence that some pools give as well
  addRecipes(out, recipes, true)
  if src then
    if not vendor then
      local closed
      vendor, closed = specialSource(src, true, zone, faction)
      closedSeller = closedSeller or closed
      add(out, vendor)
    end
    if #out == 0 and faction then
      if not closedSeller and ((src.vendors and src.vendors[1]) or (src.special and src.special[1])) then
        add(out, { kind = "note", text = "Sold only by " .. SIDE_NAME[faction == "A" and "H" or "A"] .. " vendors" })
      end
      addCreatures(out, "drop", ownDrops, map, faction, faction)
    end
    if src.note then add(out, { kind = "note", text = src.note }) end
    addCreatures(out, "skin", closedSkins, map, faction, nil, true)
    addCreatures(out, "drop", closedDrops, map, faction, nil, true)
    if closedSeller then closedSeller.closed = true end
    add(out, closedSeller)
  end
  return out
end
