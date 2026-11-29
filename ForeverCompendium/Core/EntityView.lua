local ADDON, ns = ...

-- Content of item, creature and zone pages and of the hover card.
-- Game-free; reads ns.Data at call time and never raises when it is missing.
local EntityView = {}
ns.EntityView = EntityView

local floor = math.floor
local NOT_RECORDED = "not recorded yet"

local function data(name)
  local d = ns.Data
  return d and d[name] or nil
end

local function record(name, id)
  local t = data(name)
  return id ~= nil and t and t[id] or nil
end

local function professionName(skillLine)
  local p = record("professions", skillLine)
  return p and p.name or nil
end

local function recipeRows(recipes)
  local rows = {}
  for i = 1, #recipes do
    local r = recipes[i]
    rows[i] = { spell = r.spell, name = r.name or ("Recipe " .. tostring(r.spell)),
      skillLine = r.skillLine, profession = professionName(r.skillLine) }
  end
  return rows
end

local function zoneOf(state)
  return state and state.zone or nil
end

local function factionOf(state)
  return state and state.faction or nil
end

local SIDE_NAME = { A = "Alliance", H = "Horde" }

-- Vendor price text: the pack's vendor price, else Auctionator.
local function vendorPriceText(itemID)
  local copper, from = ns.Prices.Cost(itemID)
  if copper and from == "vendor" then return ns.Prices.Format(copper) end
  return nil
end

local HOW = { trainer = "trainer", vendor = "vendor", drop = "drop", quest = "quest" }

-- The recipes that use an item, seen from the character: for a recipe of one
-- of their professions, whether they know it (and its colour at their skill),
-- can learn it at their skill, or need more skill first. Rows: recipeRows
-- plus mine, known, atMySkill (known, or learnable at their skill), note.
-- Known first, then learnable, then the rest of their professions, then other
-- professions; by name within each. Without professions: plain rows by name.
local function useRows(recipes, state)
  local rows = recipeRows(recipes)
  local mine, any = {}, false
  local profs = state and state.professions
  for i = 1, profs and #profs or 0 do
    mine[profs[i].skillLine] = profs[i].skill or 0
    any = true
  end
  for i = 1, #rows do
    local row, r = rows[i], recipes[i]
    row.mine, row.known, row.atMySkill, row.note, row.rank = false, false, false, "", 4
    local skill = mine[r.skillLine]
    if skill ~= nil then
      row.mine = true
      row.known = ns.State.Knows(r.spell)
      if row.known then
        row.atMySkill, row.rank = true, 1
        row.note = "you know it \194\183 " .. ns.Recipes.Colour(r, skill)
      elseif r.learn and r.learn > skill then
        row.rank = 3
        row.note = "needs " .. (row.profession or "skill") .. " " .. r.learn
      else
        row.atMySkill, row.rank = true, 2
        local how = r.how and r.how[1]
        row.note = "not learned" .. (how and (" (" .. (HOW[how] or how) .. ")") or "")
      end
    elseif any then
      row.note = "not your profession"
    end
  end
  table.sort(rows, function(a, b)
    if a.rank ~= b.rank then return a.rank < b.rank end
    if a.name ~= b.name then return a.name < b.name end
    return a.spell < b.spell
  end)
  return rows
end

function EntityView.Item(itemID, state)
  local rec = record("items", itemID)
  local view = { known = rec ~= nil, id = itemID }
  view.title = rec and rec.name or ("Item " .. tostring(itemID))
  view.have = ns.Counts.Have(itemID)
  view.haveText = "Bags " .. view.have.bags .. " \194\183 Bank " .. view.have.bank
  view.sources = ns.Sources.For(itemID, zoneOf(state), factionOf(state))
  for i = 1, #view.sources do
    view.sources[i].parts = ns.Links.Parts(view.sources[i])
  end
  view.madeBy = recipeRows(ns.Recipes.Making(itemID))
  view.usedIn = useRows(ns.Recipes.UsedIn(itemID), state)
  view.usedInMine = 0   -- how many the character knows or can learn at their skill
  for i = 1, #view.usedIn do
    if view.usedIn[i].atMySkill then view.usedInMine = view.usedInMine + 1 end
  end
  if rec and rec.req then view.req = "Requires level " .. rec.req end
  local copper, from = ns.Prices.Cost(itemID)
  if copper then
    view.price = (from == "vendor" and "Vendor: " or "Auctionator: ") .. ns.Prices.Format(copper) .. " each"
  end
  return view
end

function EntityView.Hover(itemID, state)
  local rec = record("items", itemID)
  local have = ns.Counts.Have(itemID)
  local sources = ns.Sources.For(itemID, zoneOf(state), factionOf(state))
  local view = {
    title = rec and rec.name or ("Item " .. tostring(itemID)),
    haveText = "Bags " .. have.bags .. " \194\183 Bank " .. have.bank,
    lines = {}, more = 0,
  }
  for i = 1, math.min(3, #sources) do view.lines[i] = sources[i].text end
  if #sources == 0 then view.lines[1] = "No source recorded yet" end
  view.more = math.max(0, #sources - 3)
  return view
end

-- ---------------------------------------------------------------- creatures

local RANK = { " \194\183 Elite", " \194\183 Rare elite", " \194\183 Boss", " \194\183 Rare" }

local function levelText(npc)
  local lo, hi = npc.min, npc.max
  if lo and hi and lo > hi then lo, hi = hi, lo end
  if lo and hi and lo ~= hi then return "Level " .. lo .. "-" .. hi end
  local one = lo or hi
  if one then return "Level " .. one end
  return "Level " .. NOT_RECORDED
end

local function chanceRows(flat)
  local rows = {}
  for i = 1, flat and #flat or 0, 2 do
    local item, pct = flat[i], flat[i + 1]
    if type(pct) ~= "number" or pct <= 0 then pct = nil end
    rows[#rows + 1] = {
      item = item, name = ns.Recipes.ItemName(item), pct = pct,
      text = pct and (ns.Sources.Percent(pct) .. "%") or "chance not recorded",
    }
  end
  return rows
end

function EntityView.Npc(npcID, state)
  local npc = record("npcs", npcID)
  if not npc then return nil end
  local sub = levelText(npc) .. (npc.rank and RANK[npc.rank] or "")
  if npc.sub and npc.sub ~= "" then sub = npc.sub .. " \194\183 " .. sub end
  if SIDE_NAME[npc.side] then sub = sub .. " \194\183 " .. SIDE_NAME[npc.side] end
  local view = { title = npc.name or ("NPC " .. tostring(npcID)), sub = sub, id = npcID }

  view.places = {}
  for i = 1, npc.spots and #npc.spots or 0 do
    local s = npc.spots[i]
    local m = record("maps", s[1])
    view.places[i] = { map = s[1], name = m and m.name or NOT_RECORDED, x = s[2], y = s[3] }
  end
  local drops, skins, sells = data("npcDrops"), data("npcSkins"), data("npcSells")
  view.drops = chanceRows(drops and drops[npcID])
  view.skins = chanceRows(skins and skins[npcID])
  view.sells = {}
  local list = sells and sells[npcID]
  for i = 1, list and #list or 0 do
    local item = list[i]
    view.sells[i] = { item = item, name = ns.Recipes.ItemName(item), price = vendorPriceText(item) }
  end
  local trains = data("npcTrains")
  view.trains = trains and professionName(trains[npcID]) or nil
  if view.trains then view.trainsLine = trains[npcID] end
  return view
end

-- ------------------------------------------------------------------- zones

local DIRECTIONS = { "north", "north-east", "east", "south-east", "south", "south-west", "west", "north-west" }

-- The world maps above the continents (the game's uiMap ids: Cosmic, Azeroth).
local WORLD = { [946] = true, [947] = true }

-- The continent of a map: the top of its parent chain below the world map
-- (the map itself when it is a continent), or nil when the chain leaves the pack.
local function continentOf(uiMap)
  local id, rec = uiMap, record("maps", uiMap)
  for _ = 1, 20 do
    if not rec then return nil end
    local parent = rec.parent
    if parent == nil or WORLD[parent] then return id end
    id, rec = parent, record("maps", parent)
  end
  return nil
end

local function mapName(id)
  local m = record("maps", id)
  return m and m.name or nil
end

local function validRect(r)
  return type(r) == "table" and r[1] and r[2] and r[3] and r[4]
end

-- title is the zone view's title, which never is nil.
local function directions(uiMap, rec, title, state)
  local zone = zoneOf(state)
  local mine = zone and zone.map
  if mine == uiMap then return "You are here." end
  local mineRec = record("maps", mine)
  if not mineRec or not rec or rec.parent == nil or mineRec.parent == nil then
    return "No directions recorded yet."
  end
  local thereID, hereID = continentOf(uiMap), continentOf(mine)
  local there, here = mapName(thereID), mapName(hereID)
  if not there or not here then return "No directions recorded yet." end
  if thereID ~= hereID then
    return title .. " is on " .. there .. ". You are on " .. here .. "."
  end
  local x, y = zone.x, zone.y
  if x == nil or y == nil or not validRect(rec.rect) or not validRect(mineRec.rect) then
    return title .. " is on " .. there .. ", the same continent as you."
  end
  local a, b = mineRec.rect, rec.rect
  local worldX = a[2] - y * (a[2] - a[1])
  local worldY = a[4] - x * (a[4] - a[3])
  local north = (b[1] + b[2]) / 2 - worldX
  local west = (b[3] + b[4]) / 2 - worldY
  local bearing = math.deg(math.atan2(-west, north))  -- clockwise from north
  local sector = floor((bearing + 22.5) / 45) % 8
  local yards = math.max(100, floor(math.sqrt(north * north + west * west) / 100 + 0.5) * 100)
  return title .. " is " .. DIRECTIONS[sector + 1] .. " of you, about " .. yards .. " yards."
end

local ROLE_ORDER = { vendor = 1, trainer = 2, ["drops items"] = 3 }
local PEOPLE = { vendor = true, trainer = true }

local function roleOf(npcID)
  local sells, trains = data("npcSells"), data("npcTrains")
  local list = sells and sells[npcID]
  if list and #list > 0 then return "vendor" end
  if trains and trains[npcID] then return "trainer" end
  return "drops items"
end

local GROUP_ORDER = { trainer = 1, vendor = 2, creature = 3 }
local MAX_NAMED = 3    -- item names in a vendor's line
local MAX_DROPS = 2    -- item names in a creature's line

-- Is the item a material of a recipe of one of the character's professions?
-- Returns that profession's skill line, or nil. `seen` remembers answers.
local function usefulFor(item, mine, seen)
  local hit = seen[item]
  if hit == nil then
    hit = false
    local users = ns.Recipes.UsedIn(item)
    for i = 1, #users do
      if mine[users[i].skillLine] then
        hit = users[i].skillLine
        break
      end
    end
    seen[item] = hit
  end
  return hit or nil
end

local function isMaterial(item)
  local used = data("usedIn")
  return used ~= nil and used[item] ~= nil
end

-- "A, B, C, +2 more" from item ids: what the character's professions use
-- first, then other crafting materials, then by name.
-- Also the profession (skill line) one of the items is useful for, or nil.
local function namedItems(items, limit, mine, seen)
  local list, forLine = {}, nil
  for i = 1, #items do
    local item = items[i]
    local line = usefulFor(item, mine, seen)
    list[#list + 1] = { name = ns.Recipes.ItemName(item), material = isMaterial(item), mine = line ~= nil }
    forLine = forLine or line
  end
  table.sort(list, function(a, b)
    if a.mine ~= b.mine then return a.mine end
    if a.material ~= b.material then return a.material end
    return a.name < b.name
  end)
  local names = {}
  for i = 1, math.min(#list, limit) do names[i] = list[i].name end
  local text = table.concat(names, ", ")
  if #list > limit then text = text .. ", +" .. (#list - limit) .. " more" end
  return text, forLine
end

-- What a person or creature is for: group, a one-line description, and
-- whether it is useful to one of the character's professions (mine: set of
-- their skill lines).
local function describe(npcID, npc, mine, seen)
  local parts, forLine = {}, nil
  local trains = data("npcTrains")
  local line = trains and trains[npcID]
  local sells = data("npcSells")
  local stock = sells and sells[npcID]
  local group = (line and "trainer") or ((stock and #stock > 0) and "vendor") or "creature"
  if line then
    parts[#parts + 1] = (professionName(line) or "Profession") .. " trainer"
    if mine[line] then forLine = line end
  end
  if stock and #stock > 0 then
    local text, useful = namedItems(stock, MAX_NAMED, mine, seen)
    parts[#parts + 1] = (#parts > 0 and "sells " or "Sells ") .. text
    forLine = forLine or useful
  end
  if group == "creature" then
    local lo, hi = npc and npc.min, npc and npc.max
    if lo and hi and lo ~= hi then
      parts[#parts + 1] = "Level " .. lo .. "-" .. hi
    elseif lo or hi then
      parts[#parts + 1] = "Level " .. (lo or hi)
    end
    local drops = data("npcDrops")
    local flat = drops and drops[npcID]
    if flat and #flat > 0 then
      local items = {}
      for i = 1, #flat, 2 do items[#items + 1] = flat[i] end
      local text, useful = namedItems(items, MAX_DROPS, mine, seen)
      parts[#parts + 1] = (#parts > 0 and "drops " or "Drops ") .. text
      forLine = forLine or useful
    end
  end
  local what = table.concat(parts, " \194\183 ")
  if forLine and group ~= "trainer" then what = what .. " (for " .. (professionName(forLine) or "your profession") .. ")" end
  return group, what, forLine ~= nil
end

function EntityView.Zone(uiMap, state)
  local rec = record("maps", uiMap)
  if not rec then return nil end
  local view = { title = rec.name or ("Map " .. tostring(uiMap)), id = uiMap,
    center = { x = 0.5, y = 0.5 } }
  local halves = {}
  local lo, hi = rec.low, rec.high
  if lo and hi and lo > hi then lo, hi = hi, lo end
  if lo and hi and lo ~= hi then halves[1] = "Levels " .. lo .. "-" .. hi
  elseif lo or hi then halves[1] = "Level " .. (lo or hi) end
  view.subParts = {}
  if halves[1] then view.subParts[1] = { text = halves[1] } end
  local continent = continentOf(uiMap)
  local continentText = continent ~= uiMap and mapName(continent)
  if continentText then
    halves[#halves + 1] = continentText
    if #view.subParts > 0 then view.subParts[#view.subParts + 1] = { text = " \194\183 " } end
    view.subParts[#view.subParts + 1] = { text = continentText, page = "zone", id = continent }
  end
  view.sub = table.concat(halves, " \194\183 ")
  local zone = zoneOf(state)
  view.here = zone ~= nil and zone.map == uiMap
  view.directions = directions(uiMap, rec, view.title, state)

  view.gather = {}
  local g = data("mapGather")
  g = g and g[uiMap]
  for i = 1, g and #g or 0, 2 do
    view.gather[#view.gather + 1] = { item = g[i], name = ns.Recipes.ItemName(g[i]), n = g[i + 1] }
  end

  -- People and creatures: what each is for, so nobody has to be clicked to
  -- find out. group: "trainer", "vendor" or "creature". mine: useful to one of
  -- the character's professions (their trainer, or sells or drops something
  -- their recipes use); those come first within a group. Vendors and trainers
  -- serving only the other faction are listed last, named so.
  view.npcs = {}
  view.groups = { trainer = 0, vendor = 0, creature = 0 }
  local list = data("mapNpcs")
  list = list and list[uiMap]
  local faction = factionOf(state)
  local mine, useful = {}, {}
  local profs = state and state.professions
  for i = 1, profs and #profs or 0 do mine[profs[i].skillLine] = true end
  for i = 1, list and #list or 0 do
    local id = list[i]
    local npc = record("npcs", id)
    local row = { npc = id, name = npc and npc.name or ("NPC " .. tostring(id)), role = roleOf(id) }
    row.group, row.what, row.mine = describe(id, npc, mine, useful)
    row.note = row.role
    local side = npc and npc.side
    if faction and side and side ~= faction and PEOPLE[row.role] then
      row.other = true
      row.note = row.role .. " (" .. SIDE_NAME[side] .. ")"
      row.what = row.what .. " (" .. SIDE_NAME[side] .. " only)"
    end
    view.groups[row.group] = view.groups[row.group] + 1
    view.npcs[#view.npcs + 1] = row
  end
  table.sort(view.npcs, function(a, b)
    if (a.other or false) ~= (b.other or false) then return not a.other end
    if a.group ~= b.group then return GROUP_ORDER[a.group] < GROUP_ORDER[b.group] end
    if a.mine ~= b.mine then return a.mine end
    if a.name ~= b.name then return a.name < b.name end
    return a.npc < b.npc
  end)
  return view
end
