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
local DOT = " \194\183 "

-- What decides whether this person or creature can be met at all, first things
-- first: a raid that is not open yet, an event, standing with a faction.
local function conditions(npc)
  local out = {}
  if npc and npc.closed then out[#out + 1] = "In " .. npc.closed .. ", not open yet" end
  if npc and npc.event then out[#out + 1] = "Only during " .. npc.event end
  if npc and npc.needs then out[#out + 1] = "Needs " .. npc.needs .. " reputation" end
  return out
end

-- What the item costs when it is not bought with gold: "45 Merchant's Favor",
-- "Darkmoon tickets", "a special currency"; nil when it is, or not recorded.
local function currencyText(itemID)
  local src = record("sources", itemID)
  if not src or not src.currency then return nil end
  return src.favor and (src.favor .. " " .. src.currency) or src.currency
end

-- What this seller asks for the item, or nil when it is not recorded.
local function sellerPriceText(itemID, npcID)
  local src = record("sources", itemID)
  for i = 1, src and src.special and #src.special or 0 do
    local s = src.special[i]
    if s.npc == npcID then
      return currencyText(itemID) or (s.price and ns.Prices.Format(s.price)) or nil
    end
  end
  local copper = ns.Prices.Vendor(itemID, npcID)
  if not copper then return nil end
  if copper == ns.Prices.Vendor(itemID) then return ns.Prices.Stack(itemID) or ns.Prices.Format(copper) end
  return ns.Prices.Format(copper)
end

-- "Black market: 50g each", "Darkmoon Faire: 2s each": the price of a seller
-- who is not always there, for an item no everyday vendor sells.
local function occasionalPriceText(itemID)
  local src = record("sources", itemID)
  for i = 1, src and src.special and #src.special or 0 do
    local s = src.special[i]
    if s.price and s.why then
      local label = s.why:gsub(" only$", "")
      return label:sub(1, 1):upper() .. label:sub(2) .. ": " .. ns.Prices.Format(s.price) .. " each"
    end
  end
  return nil
end

-- The price facts of the item page's header, or nil when none is recorded. A
-- cheaper auction price is named beside the vendor's, not in its place.
local function priceText(itemID)
  local facts = {}
  local vendor = ns.Prices.Vendor(itemID)
  if vendor then
    facts[1] = "Vendor: " .. (ns.Prices.Stack(itemID) or (ns.Prices.Format(vendor) .. " each"))
  elseif currencyText(itemID) then
    facts[1] = "Costs " .. currencyText(itemID)
  end
  local copper, from = ns.Prices.Cost(itemID)
  if copper and from == "auction" then
    facts[#facts + 1] = "Auctionator: " .. ns.Prices.Format(copper) .. " each"
  end
  if #facts == 0 then facts[1] = occasionalPriceText(itemID) end
  return #facts > 0 and table.concat(facts, " \194\183 ") or nil
end

local HOW = { trainer = "trainer", vendor = "vendor", drop = "drop", quest = "quest", fishing = "fishing",
  pickpocket = "pickpocketing", container = "in a container", world_object = "found in the world",
  crafted = "made by a player", auto = "with the profession" }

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
      elseif r.unlisted then
        row.rank = 3
        row.note = "not known to be available yet"
      elseif ns.Recipes.OtherSide(r, factionOf(state)) then
        row.rank = 3
        row.note = SIDE_NAME[r.side] .. " only"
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

-- Creatures that stand together in the list, easiest first; the order they came in
-- otherwise. Those of a raid that is not open stay last.
local function byReach(sources)
  local order, at = ns.Reach.Order, {}
  local from = 1
  while from <= #sources do
    local kind, to = sources[from].kind, from
    while sources[to + 1] and sources[to + 1].kind == kind do to = to + 1 end
    if kind == "drop" or kind == "skin" then
      local run = {}
      for i = from, to do run[#run + 1] = sources[i]; at[sources[i]] = i end
      local function rank(s) return s.closed and 9 or order[s.grade] or 8 end
      table.sort(run, function(a, b)
        if rank(a) ~= rank(b) then return rank(a) < rank(b) end
        return at[a] < at[b]
      end)
      for i = from, to do sources[i] = run[i - from + 1] end
    end
    from = to + 1
  end
end

local AT_YOUR_LEVEL = { easy = "easy to farm.", effort = "can be farmed with some effort.",
  group = "near impossible without a group." }

function EntityView.Item(itemID, state)
  local rec = record("items", itemID)
  local view = { known = rec ~= nil, id = itemID }
  view.title = rec and rec.name or ("Item " .. tostring(itemID))
  view.have = ns.Counts.Have(itemID)
  view.haveText = "Bags " .. view.have.bags .. " \194\183 Bank " .. view.have.bank
  view.sources = ns.Sources.For(itemID, zoneOf(state), factionOf(state))
  for i = 1, #view.sources do
    view.sources[i].parts = ns.Links.Parts(view.sources[i])
    view.sources[i].reach, view.sources[i].grade = ns.Reach.Source(view.sources[i], state)
  end
  byReach(view.sources)
  local grade, lack = ns.Reach.Item(itemID, state)
  view.reach = grade and (AT_YOUR_LEVEL[grade] and "At your level: " .. AT_YOUR_LEVEL[grade] or "To farm it yourself: " .. lack .. ".")
  view.grade = grade
  view.madeBy = recipeRows(ns.Recipes.Making(itemID))
  view.usedIn = useRows(ns.Recipes.UsedIn(itemID), state)
  view.usedInMine = 0   -- how many the character knows or can learn at their skill
  for i = 1, #view.usedIn do
    if view.usedIn[i].atMySkill then view.usedInMine = view.usedInMine + 1 end
  end
  if rec and rec.req then view.req = "Requires level " .. rec.req end
  view.price = priceText(itemID)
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

-- few: { loots, item, times it came, ... } of a creature looted only a few
-- times, whose rows give the count in place of a percentage.
local function chanceRows(flat, few)
  local rows, times = {}, {}
  for i = 2, few and #few or 0, 2 do times[few[i]] = few[i + 1] end
  for i = 1, flat and #flat or 0, 2 do
    local item, pct = flat[i], flat[i + 1]
    if type(pct) ~= "number" or pct <= 0 then pct = nil end
    rows[#rows + 1] = {
      item = item, name = ns.Recipes.ItemName(item), pct = pct,
      text = times[item] and ns.Sources.LootText(times[item], few[1])
        or (pct and (ns.Sources.Percent(pct) .. "%")) or "chance not recorded",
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
  local only = conditions(npc)
  if #only > 0 then sub = sub .. DOT .. table.concat(only, DOT) end
  local view = { title = npc.name or ("NPC " .. tostring(npcID)), sub = sub, id = npcID }

  view.places = {}
  for i = 1, npc.spots and #npc.spots or 0 do
    local s = npc.spots[i]
    local m = record("maps", s[1])
    view.places[i] = { map = s[1], name = m and m.name or NOT_RECORDED, x = s[2], y = s[3] }
  end
  local drops, skins, sells = data("npcDrops"), data("npcSkins"), data("npcSells")
  local few = data("npcLoots")
  view.drops = chanceRows(drops and drops[npcID], few and few[npcID])
  view.moreDrops = npc.moreDrops   -- how many drops the list leaves out, or nil
  view.skins = chanceRows(skins and skins[npcID])
  view.sells = {}
  local list = sells and sells[npcID]
  for i = 1, list and #list or 0 do
    local item = list[i]
    view.sells[i] = { item = item, name = ns.Recipes.ItemName(item), price = sellerPriceText(item, npcID) }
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
  if uiMap == thereID or title == there then
    -- the page of a continent, or of an isle with a world map of its own: it is on nothing else
    if thereID == hereID then
      return rec.low and ("You are " .. ns.Travel.Within(title) .. ".") or "You are on this continent."
    end
    if rec.low then return title .. " is not part of " .. ns.Travel.Continent(here) .. ", where you are now." end
    return ns.Travel.Continent(title):gsub("^t", "T") .. " is another continent. You are " .. ns.Travel.Within(here) .. "."
  end
  if thereID ~= hereID then
    return title .. " is " .. ns.Travel.Within(there) .. ". You are " .. ns.Travel.Within(here) .. "."
  end
  local x, y = zone.x, zone.y
  if x == nil or y == nil or not validRect(rec.rect) or not validRect(mineRec.rect) then
    return title .. " is " .. ns.Travel.Within(there) .. ", the same continent as you."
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
-- The letters one row of a zone page has room for at the window's first size
-- (the first of the pack's rows is cut at 120), and the spaces between a name
-- and what is said about it. A longer line would be cut at its end, where the
-- count and the profession stand.
local LINE, NAME_GAP = 110, 3

local function letters(text)
  return #text:gsub("[\128-\191]", "")
end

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

-- What stands behind the names of a line: "(for Enchanting)".
local function forText(line)
  return line and (" (for " .. (professionName(line) or "your profession") .. ")") or ""
end

-- "A, B, C, +2 more" from item ids: what the character's professions use
-- first, then other crafting materials, then by name; each name once. At most
-- `limit` names, and fewer when they are long, so that everything fits into
-- `room` letters with the count and forText behind it; when not even one does,
-- only how many there are: "12 items".
-- Also the profession (skill line) one of the items is useful for, or nil.
local function namedItems(items, limit, mine, seen, room)
  local list, byName, forLine = {}, {}, nil
  for i = 1, #items do
    local item = items[i]
    local line = usefulFor(item, mine, seen)
    local name, material = ns.Recipes.ItemName(item), isMaterial(item)
    local entry = byName[name]
    if not entry then
      entry = { name = name }
      byName[name] = entry
      list[#list + 1] = entry
    end
    entry.material, entry.mine = entry.material or material, entry.mine or line ~= nil
    forLine = forLine or line
  end
  table.sort(list, function(a, b)
    if a.mine ~= b.mine then return a.mine end
    if a.material ~= b.material then return a.material end
    return a.name < b.name
  end)
  local text
  for n = math.min(#list, limit), 1, -1 do
    local names = {}
    for i = 1, n do names[i] = list[i].name end
    text = table.concat(names, ", ")
    if #list > n then text = text .. ", +" .. (#list - n) .. " more" end
    if letters(text .. forText(forLine)) <= room then return text, forLine end
  end
  return #list > 1 and (#list .. " items") or text, forLine
end

-- What a person or creature is for: group, a one-line description, and
-- whether it is useful to one of the character's professions (mine: set of
-- their skill lines). What decides about going there at all stands first.
-- taken: the letters of the row that stand before the description.
local function describe(npcID, npc, mine, seen, taken)
  local parts, forLine = conditions(npc), nil
  local function named(items, limit, verb)
    if #parts == 0 then verb = verb:gsub("^%l", string.upper) end
    local before = table.concat(parts, DOT) .. (#parts > 0 and DOT or "") .. verb .. " "
    local text, useful = namedItems(items, limit, mine, seen, LINE - taken - letters(before))
    parts[#parts + 1] = verb .. " " .. text
    forLine = forLine or useful
  end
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
    named(stock, MAX_NAMED, "sells")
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
      named(items, MAX_DROPS, "drops")
    end
  end
  local what = table.concat(parts, DOT)
  if group ~= "trainer" then what = what .. forText(forLine) end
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
  -- byCreatures: no source names the zone's levels, the range is that of its creatures
  local whose = rec.byCreatures and "Creatures of level "
  if lo and hi and lo ~= hi then halves[1] = (whose or "Levels ") .. lo .. "-" .. hi
  elseif lo or hi then halves[1] = (whose or "Level ") .. (lo or hi) end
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
  -- their recipes use); those come first within a group, and whoever stands in
  -- a raid that is not open yet (closed) last. Vendors and trainers serving
  -- only the other faction are listed after everyone else, named so.
  view.npcs = {}
  view.groups = { trainer = 0, vendor = 0, creature = 0 }
  view.more = rec.more or 0                    -- creatures the pack's list leaves out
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
    row.note = row.role
    local side, before = npc and npc.side, ""
    if faction and side and side ~= faction and PEOPLE[row.role] then
      row.other = true
      row.note = row.role .. " (" .. SIDE_NAME[side] .. ")"
      before = SIDE_NAME[side] .. " only" .. DOT   -- first: a long line is cut at its end
    end
    row.group, row.what, row.mine = describe(id, npc, mine, useful, letters(row.name .. before) + NAME_GAP)
    row.what = before .. row.what
    row.closed = npc ~= nil and npc.closed ~= nil
    if row.closed then row.mine = false end   -- of no use yet
    view.groups[row.group] = view.groups[row.group] + 1
    view.npcs[#view.npcs + 1] = row
  end
  table.sort(view.npcs, function(a, b)
    if (a.other or false) ~= (b.other or false) then return not a.other end
    if a.group ~= b.group then return GROUP_ORDER[a.group] < GROUP_ORDER[b.group] end
    if a.closed ~= b.closed then return b.closed end
    if a.mine ~= b.mine then return a.mine end
    if a.name ~= b.name then return a.name < b.name end
    return a.npc < b.npc
  end)
  return view
end
