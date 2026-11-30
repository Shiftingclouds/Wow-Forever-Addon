local ADDON, ns = ...

-- Content of the profession page and of the index of professions.
-- Game-free; reads ns.Data and ns.Game at call time and never raises when
-- either is missing or the skill line is unknown.
local ProfessionView = {}
ns.ProfessionView = ProfessionView

local ARROW = " \226\134\146 "      -- " → "
local TIMES = " \195\151 "          -- " × "
local GAP = "   "
local CLASSIC_LABEL = "from Classic, not rechecked"
local MAX_TRAINERS = 10
local MAX_ZONES = 4
local SHOWN_STEPS = 3
local SKINNING, FISHING = 393, 356

-- Counted by tests: path builds and node index builds.
ProfessionView._builds = 0
ProfessionView._indexBuilds = 0

local function profession(skillLine)
  local data = ns.Data
  return data and data.professions and data.professions[skillLine] or nil
end

local function stateProfession(state, skillLine)
  local list = state and state.professions
  for i = 1, list and #list or 0 do
    if list[i].skillLine == skillLine then return list[i] end
  end
  return nil
end

local function recipeName(spell)
  local r = ns.Recipes.Get(spell)
  return (r and r.name) or ("Recipe " .. tostring(spell))
end

-- Gathering nodes -> zones ----------------------------------------------------------------

-- node name -> { map ids, most sightings first }, from the items each node
-- gives and the zones those items are found in; and node name -> the item of
-- the same name it gives (Peacebloom gives Peacebloom). Built once per data table.
local indexFor, nodeZones, nodeItems

local function gatherIndex()
  local data = ns.Data
  if indexFor == data and nodeZones then return nodeZones, nodeItems end
  ProfessionView._indexBuilds = ProfessionView._indexBuilds + 1
  local counts, sameName = {}, {}
  local objs = data and data.objs or {}
  local items = data and data.items or {}
  for item, src in pairs(data and data.sources or {}) do
    if src.nodes and src.zones then
      local seen = {}
      local itemName = items[item] and items[item].name
      for i = 1, #src.nodes do
        local obj = objs[src.nodes[i].obj]
        local name = obj and obj.name
        if name and name == itemName then sameName[name] = item end
        if name and not seen[name] then
          seen[name] = true
          local per = counts[name]
          if not per then per = {}; counts[name] = per end
          for z = 1, #src.zones do
            local map = src.zones[z].map
            per[map] = (per[map] or 0) + (src.zones[z].n or 1)
          end
        end
      end
    end
  end
  local index = {}
  for name, per in pairs(counts) do
    local list = {}
    for map, n in pairs(per) do list[#list + 1] = { map = map, n = n } end
    table.sort(list, function(a, b)
      if a.n ~= b.n then return a.n > b.n end
      return a.map < b.map
    end)
    local maps = {}
    for i = 1, #list do maps[i] = list[i].map end
    index[name] = maps
  end
  indexFor, nodeZones, nodeItems = data, index, sameName
  return index, sameName
end

local function mapName(map)
  local data = ns.Data
  local rec = data and data.maps and data.maps[map]
  return rec and rec.name or nil
end

local function zoneParts(zones)
  local parts = {}
  for i = 1, #zones do
    if #parts > 0 then parts[#parts + 1] = { text = ", " } end
    parts[#parts + 1] = { text = mapName(zones[i]), page = "zone", id = zones[i] }
  end
  return parts
end

local function gatherRows(skillLine, skill)
  local data = ns.Data
  local nodes = data and data.gather and data.gather[skillLine] or {}
  local index, items = gatherIndex()
  local rows = {}
  for i = 1, #nodes do
    local n = nodes[i]
    local zones = {}
    local maps = index[n.name] or {}
    for z = 1, #maps do
      if #zones >= MAX_ZONES then break end
      if mapName(maps[z]) then zones[#zones + 1] = maps[z] end
    end
    -- Classic gathering rule: yellow at the node's skill + 25, grey at + 100
    local colour = skill and ns.Recipes.Colour({ yellow = n.skill + 25, grey = n.skill + 100 }, skill) or nil
    rows[#rows + 1] = { name = n.name, skill = n.skill, zones = zones, item = items[n.name],
      zoneParts = zoneParts(zones), colour = colour }
  end
  return rows
end

-- Trainers, nearest first -----------------------------------------------------------------

local function trainerRows(skillLine, zone, faction)
  local data = ns.Data
  local pool = {}
  local ids = data and data.trainers and data.trainers[skillLine] or {}
  for i = 1, #ids do pool[i] = ids[i] end
  local rows = {}
  while #pool > 0 and #rows < MAX_TRAINERS do
    local npc, spot = ns.Sources.Nearest(pool, zone, faction)
    if npc == nil then break end
    for i = 1, #pool do
      if pool[i] == npc then table.remove(pool, i); break end
    end
    local rec = data.npcs and data.npcs[npc]
    local row = { npc = npc, name = (rec and rec.name) or ("NPC " .. tostring(npc)), where = "" }
    if spot then
      row.map, row.x, row.y = spot[1], spot[2], spot[3]
      row.where = mapName(spot[1]) or ""
    end
    rows[#rows + 1] = row
  end
  return rows
end

-- The path ------------------------------------------------------------------------------------

local function plural(n, one, many)
  return n == 1 and one or many
end

local LEARN_FIRST = "Learn it first: "

local function joined(parts)
  local out = {}
  for i = 1, #parts do out[i] = parts[i].text end
  return table.concat(out)
end

local function stepRow(step, unknownLearn, state)
  if step.kind == "craft" then
    local name = recipeName(step.spell)
    local lead = step["from"] .. ARROW .. step.to .. GAP .. "Make " .. step.crafts .. TIMES
    local row = { kind = "craft", spell = step.spell, text = lead .. name,
      parts = { { text = lead }, { text = name, page = "recipe", id = step.spell } } }
    if step.unknown then
      -- a recipe the character does not know yet: say how to learn it, with links
      row.unknown = true
      row.subParts = { { text = LEARN_FIRST } }
      local learn = ns.RecipeView.LearnParts(step.spell, state)
      for i = 1, #learn do row.subParts[#row.subParts + 1] = learn[i] end
      row.sub = joined(row.subParts)
    end
    return row
  elseif step.kind == "rank" then
    local text = step.at .. GAP .. "Visit a trainer for " .. step.name
    return { kind = "rank", text = text, parts = { { text = text } } }
  end
  local text = step.at .. GAP .. "Visit a trainer: nothing you know gives skill here"
  local sub
  if unknownLearn > 0 then
    sub = unknownLearn .. plural(unknownLearn, " recipe has", " recipes have") .. " no recorded learning skill yet"
  end
  return { kind = "trainer", text = text, sub = sub, parts = { { text = text } } }
end

local function hasRank(rows, count)
  for i = 1, math.min(count, #rows) do
    if rows[i].kind == "rank" then return true end
  end
  return false
end

local function knownKey(known)
  local ids = {}
  for spell in pairs(known) do ids[#ids + 1] = spell end
  table.sort(ids)
  return table.concat(ids, ",")
end

-- skillLine -> { key, rows, shop = { {item, need} ... } }
local pathCache = {}
local cacheData

-- How the path judges cost: what each material is worth to a character of
-- this level (Prices.Estimate), looked up once per item. "price" when Auctionator supplies auction prices,
-- "estimate" when it is vendor prices and estimated values only.
local costLevel   -- the level the last cost function was made for; part of the path's cache key

local function costFunction(state)
  local level = state and state.level
  if type(level) ~= "number" or level <= 0 then level = nil end
  costLevel = level
  local memo = {}
  local function costOf(item)
    local m = memo[item]
    if m == nil then
      local cost, how = ns.Prices.Estimate(item, level)
      m = { cost, how }
      memo[item] = m
    end
    return m[1], m[2]
  end
  return ns.Prices.Available() and "price" or "estimate", costOf
end

local function unknownLearnCount(skillLine, known)
  local n = 0
  local recipes = ns.Recipes.ForProfession(skillLine)
  for i = 1, #recipes do
    local r = recipes[i]
    if r.learn == nil and not known[r.spell] then n = n + 1 end
  end
  return n
end

local function pathFor(skillLine, skill, max, known, costMode, costOf)
  local data = ns.Data
  if cacheData ~= data then pathCache, cacheData = {}, data end
  local key = table.concat({ skill, max, costMode, tostring(costLevel), knownKey(known) }, "|")
  local hit = pathCache[skillLine]
  if hit and hit.key == key then return hit end
  ProfessionView._builds = ProfessionView._builds + 1
  local steps = ns.Path.Build(skillLine, skill, 300, known, costOf, max)
  local entry = { key = key, steps = steps, shop = {} }
  for _, step in ipairs(steps) do
    if step.kind == "craft" then
      entry.shop = ns.Path.Shopping({ step })
      break
    end
  end
  pathCache[skillLine] = entry
  return entry
end

function ProfessionView.Build(skillLine, state)
  local prof = profession(skillLine)
  if not prof then return nil end
  local view = { skillLine = skillLine, title = prof.name or ("Profession " .. tostring(skillLine)),
    kind = prof.kind or "craft", steps = {}, allSteps = {}, shopping = {}, unknownLearn = 0,
    trainers = trainerRows(skillLine, state and state.zone, state and state.faction), gather = {} }
  local mine = stateProfession(state, skillLine)
  view.learned = mine ~= nil
  view.header = mine and ("your skill: " .. mine.skill .. " / " .. mine.max)
    or "You have not learned this profession"
  local costMode, costOf = costFunction(state)
  view.costMode = costMode
  view.costLine = costMode == "price" and "Cheapest and easiest, by auction and vendor prices"
    or "Cheapest and easiest, by vendor prices and estimated values"
  if not mine then return view end

  if view.kind == "gather" then
    view.label = CLASSIC_LABEL
    view.fullLabel = CLASSIC_LABEL
    if skillLine == SKINNING then
      -- Classic rule: 10 + skill / 10 below skill 100, skill / 5 from 100
      local level = mine.skill < 100 and 10 + math.floor(mine.skill / 10) or math.floor(mine.skill / 5)
      view.gatherNote = "Skin beasts up to level " .. level
    elseif skillLine == FISHING then
      -- nothing from Classic is shown here, so no Classic label
      view.label, view.fullLabel = nil, nil
      view.gatherNote = "Fishing areas are not covered yet."
    else
      view.gather = gatherRows(skillLine, mine.skill)
    end
    return view
  end

  local known = ns.State.Known(skillLine)
  view.unknownLearn = unknownLearnCount(skillLine, known)
  local entry = pathFor(skillLine, mine.skill, mine.max, known, costMode, costOf)
  for i, step in ipairs(entry.steps) do
    view.allSteps[i] = stepRow(step, view.unknownLearn, state)
  end
  for i = 1, math.min(SHOWN_STEPS, #view.allSteps) do view.steps[i] = view.allSteps[i] end
  for i, row in ipairs(entry.shop) do
    local have = ns.Counts.Have(row.item)
    view.shopping[i] = { item = row.item, name = ns.Recipes.ItemName(row.item),
      need = row.need, have = have.bags }
  end
  if hasRank(view.allSteps, #view.allSteps) then view.fullLabel = CLASSIC_LABEL end
  if hasRank(view.steps, #view.steps) then view.label = CLASSIC_LABEL end
  return view
end

-- The cached levelling path of a profession the character has, from its
-- skill to 300: steps, costMode. Nil when the pack or the character lacks it.
-- The profession helper builds on this, so both use one path and one cost rule.
function ProfessionView.Steps(skillLine, state)
  if not profession(skillLine) then return nil end
  local mine = stateProfession(state, skillLine)
  if not mine then return nil end
  local costMode, costOf = costFunction(state)
  local entry = pathFor(skillLine, mine.skill, mine.max, ns.State.Known(skillLine), costMode, costOf)
  return entry.steps, costMode
end

-- Every profession, the character's own first (in their order, with skill), then the
-- rest by name. Rows: { skillLine, name, skill|nil, max|nil }.
function ProfessionView.Index(state)
  local data = ns.Data
  local rows, own = {}, {}
  local list = state and state.professions
  for i = 1, list and #list or 0 do
    local p = list[i]
    local rec = profession(p.skillLine)
    if rec and not own[p.skillLine] then
      own[p.skillLine] = true
      rows[#rows + 1] = { skillLine = p.skillLine, name = rec.name, skill = p.skill, max = p.max }
    end
  end
  local rest = {}
  for skillLine, rec in pairs(data and data.professions or {}) do
    if not own[skillLine] then
      rest[#rest + 1] = { skillLine = skillLine, name = rec.name or tostring(skillLine) }
    end
  end
  table.sort(rest, function(a, b)
    if a.name ~= b.name then return a.name < b.name end
    return a.skillLine < b.skillLine
  end)
  for i = 1, #rest do rows[#rows + 1] = rest[i] end
  return rows
end
