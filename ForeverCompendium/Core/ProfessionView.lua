local ADDON, ns = ...

-- Content of the profession page and of the index of professions.
-- Game-free; reads ns.Data and ns.Game at call time and never raises when
-- either is missing or the skill line is unknown.
local ProfessionView = {}
ns.ProfessionView = ProfessionView

local ARROW = " to "
local TIMES = " \195\151 "          -- " × "
local GAP = "   "
local DOT = " \194\183 "            -- " · "
local CLASSIC_LABEL = "from Classic, not rechecked"
-- The skill numbers of herbs, veins and other nodes (content/gathering.json):
-- on 2026-12-21 48 of the 57 were the same as the skill ForeverDB reads from
-- this build's own locks, and the Heavy Thorium Vein's is in the game's table of
-- locks. The others have no skill there to compare, and their rows say so.
local NODE_LABEL = "skill numbers checked against build 1.60.1.71542"
local GUIDES_LABEL = "from Forever guides"
local NODE_NOTES = { ["Ooze Covered Iron Deposit"] = CLASSIC_LABEL, ["Small Obsidian Chunk"] = CLASSIC_LABEL,
  ["Large Obsidian Chunk"] = CLASSIC_LABEL, ["Demonsage"] = GUIDES_LABEL, ["Marefoil"] = GUIDES_LABEL,
  ["Poor Copper Vein"] = GUIDES_LABEL, ["Stunted Silverleaf"] = GUIDES_LABEL,
  ["Wilted Peacebloom"] = GUIDES_LABEL }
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

-- How hard the node is for this character, and where its skill number is from when that is in doubt.
local function nodeNote(name, zones, state)
  local grade, short = ns.Reach.Node(name, zones, state)
  local words = short and "not yet" or ns.Reach.WORDS[grade]
  local from = NODE_NOTES[name]
  return words and from and (words .. DOT .. from) or words or from
end

-- "Easy: Linen Cloth, Wool Cloth and 3 more", link parts of one row for each grade.
local MAX_MATERIALS = 8
function ProfessionView.Materials(skillLine, state)
  local rows = {}
  for i, group in ipairs(ns.Reach.Materials(skillLine, state)) do
    local title = ns.Reach.TITLES[group.grade]
    if group.grade == "skill" and ns.Data.gather and (skillLine == SKINNING or ns.Data.gather[skillLine]) then
      title = "Needs more skill: "
    end
    local parts = { { text = title } }
    local shown = math.min(MAX_MATERIALS, #group.items)
    for j = 1, shown do
      if j > 1 then parts[#parts + 1] = { text = ", " } end
      parts[#parts + 1] = ns.Links.To("item", group.items[j])
    end
    if shown < #group.items then parts[#parts + 1] = { text = " and " .. (#group.items - shown) .. " more" } end
    rows[i] = parts
  end
  return rows
end

local function gatherRows(skillLine, skill, state)
  local data = ns.Data
  local nodes = data and data.gather and data.gather[skillLine] or {}
  local index, items = gatherIndex()
  -- a pack that records where each node itself stands is taken at its word: a
  -- node with no zones of its own then has none recorded
  local ownZones = false
  for i = 1, #nodes do ownZones = ownZones or nodes[i].zones ~= nil end
  local rows = {}
  for i = 1, #nodes do
    local n = nodes[i]
    local zones = {}
    local maps = (ownZones and (n.zones or {})) or index[n.name] or {}
    for z = 1, #maps do
      if #zones >= MAX_ZONES then break end
      if mapName(maps[z]) then zones[#zones + 1] = maps[z] end
    end
    -- Classic gathering rule: yellow at the node's skill + 25, grey at + 100
    -- (Forever's starter nodes have a grey of their own, and no yellow on record)
    local colour = skill and ns.Recipes.Colour({ yellow = n.skill + 25, grey = n.skill + 100 }, skill) or nil
    if n.grey then colour = skill and skill >= n.grey and "grey" or nil end
    rows[#rows + 1] = { name = n.name, skill = n.skill, zones = zones, item = items[n.name],
      zoneParts = zoneParts(zones), colour = colour, note = nodeNote(n.name, zones, state) }
  end
  return rows
end

-- Trainers, the soonest reached first -------------------------------------------------------

local function trainerRows(skillLine, state)
  local data = ns.Data
  local best = ns.Sources.Trainers(data and data.trainers and data.trainers[skillLine], state, MAX_TRAINERS)
  local rows = {}
  for i = 1, #best do
    local npc, spot = best[i].npc, best[i].spot
    local rec = data.npcs and data.npcs[npc]
    local row = { npc = npc, name = (rec and rec.name) or ("NPC " .. tostring(npc)), where = "" }
    if spot then
      row.map, row.x, row.y = spot[1], spot[2], spot[3]
      row.where = mapName(spot[1]) or ""
      row.says = best[i].says
    end
    rows[i] = row
  end
  return rows
end

-- The path ------------------------------------------------------------------------------------

local function plural(n, one, many)
  return n == 1 and one or many
end

local LEARN_FIRST = "Learn it first: "
local NOT_RECORDED = "No other recipe for this skill is recorded yet."

local function joined(parts)
  local out = {}
  for i = 1, #parts do out[i] = parts[i].text end
  return table.concat(out)
end

local function recipePart(spell)
  return { text = recipeName(spell), page = "recipe", id = spell }
end

local function append(parts, more)
  for i = 1, #more do parts[#parts + 1] = more[i] end
  return parts
end

-- "Learn it first: Trainer, skill 25 · costs 1s · nearest: ...", as link parts.
function ProfessionView.LearnFirst(spell, state)
  return append({ { text = LEARN_FIRST } }, (ns.RecipeView.LearnParts(spell, state)))
end

-- "<lead><name>, <zone or dungeon>" for one of these people and where they stand, or nil
-- when it is nobody. says: what is in the way of dealing with them, or nil.
local function personParts(lead, npc, spot, says)
  local data = ns.Data
  if npc == nil or not (data and data.npcs and data.npcs[npc] and data.npcs[npc].name) then return nil end
  local parts = { { text = lead }, ns.Links.To("npc", npc) }
  local key = data.npcs[npc].dungeon   -- stands inside a dungeon (Annora in Uldaman)
  local dungeon = key and data.dungeons and data.dungeons[key]
  if spot and mapName(spot[1]) then
    parts[3] = { text = ", " }
    parts[4] = { text = mapName(spot[1]), page = "zone", id = spot[1] }
  elseif dungeon then
    parts[3] = { text = ", " }
    parts[4] = { text = dungeon.name, page = "dungeon", id = key }
  end
  if says then parts[#parts + 1] = { text = DOT .. says } end
  return parts
end

-- The nearest seller of a book or recipe item, or nil when none is recorded.
local function sellerParts(item, state)
  local sources = ns.Sources.For(item, state and state.zone, state and state.faction)
  for i = 1, #sources do
    if sources[i].kind == "vendor" then return ns.Links.Parts(sources[i]) end
  end
  return nil
end

-- Where the person named in such a line stands: { npc, map, x, y }, for one inside a
-- dungeon its entrance; nil when it is nobody or the place is not recorded.
local function standsAt(npc, spot)
  local data = ns.Data
  local rec = npc and data.npcs and data.npcs[npc]
  if spot then return { npc = npc, map = spot[1], x = spot[2], y = spot[3] } end
  local dungeon = rec and rec.dungeon and data.dungeons and data.dungeons[rec.dungeon]
  local at = dungeon and dungeon.entrance
  return at and { npc = npc, map = at.map, x = at.x, y = at.y } or nil
end

-- What to do at a rank's skill cap: the instruction, and lines under it (link
-- parts each): the level still to reach, then where and for how much. The
-- third value is that level, when the character is below it; the fourth is where
-- the person the lines name stands, so that a map button leads to nobody else.
-- What the pack does not record is left out.
function ProfessionView.RankWords(step, state)
  local rank, name = step.rank or {}, step.name
  local data = ns.Data
  local cost = rank.cost
  local parts, where, npc, spot, says
  if rank.how == "trainer" then
    parts = { { text = "Visit a trainer for " .. name } }
    npc, spot, says = ns.Sources.Trainer(rank.trainers, state, rank.level)
    where = personParts("Nearest: ", npc, spot, says)
  elseif rank.how == "book" then
    if rank.item and data and data.items and data.items[rank.item] then
      parts = { { text = "Buy " }, ns.Links.To("item", rank.item), { text = " to learn " .. name } }
      npc, spot = ns.Sources.Nearest(rank.vendors, state and state.zone, state and state.faction)
      where = personParts("Sold by ", npc, spot) or sellerParts(rank.item, state)
      -- beside a seller stands what he asks, not what the auction house does
      if where then cost = cost or ns.Prices.Vendor(rank.item, npc)
      else cost = cost or ns.Prices.Cost(rank.item) end
    else
      parts = { { text = "Learn " .. name .. " from a book" } }
    end
  elseif rank.how == "quest" then
    parts = { { text = rank.quest and ("Do the quest " .. rank.quest .. " to learn " .. name)
      or ("Learn " .. name .. " from a quest") } }
  else
    parts = { { text = "Learn " .. name .. " to go past " .. step.at } }
  end
  local lines, tooLow = {}, false
  local level = state and state.level
  if rank.level and type(level) == "number" and level > 0 and level < rank.level then
    tooLow = true
    lines[1] = { { text = "You need to be level " .. rank.level .. " first." } }
  end
  if cost and cost > 0 and rank.how ~= "quest" then
    local price = ns.Prices.Format(cost)
    where = where and append(where, { { text = DOT }, { text = "costs " .. price, whole = true } })
      or { { text = "Costs " .. price } }
  end
  if where then lines[#lines + 1] = where end
  return parts, lines, tooLow and rank.level or nil, standsAt(npc, spot)
end

local function chanceText(chance)
  return math.max(1, math.floor(chance * 100 + 0.5)) .. "% chance of a skill point each time."
end

-- Why the path stops here (Path's closing step) and what to do about it: the
-- sentence, and lines under it (link parts each).
function ProfessionView.EndWords(step, state)
  if step.kind == "trainer" then
    return { { text = "Visit a trainer to learn " }, recipePart(step.spell) },
      { (ns.RecipeView.LearnParts(step.spell, state)), { { text = "It has a " .. chanceText(step.chance) } } }
  end
  local lead = step.teach and "Your trainer has only green recipes here." or "Your trainer has nothing more here."
  local lines = {}
  if step.spell then
    lines[1] = append({ { text = "Next: " }, recipePart(step.spell), { text = ". " } },
      (ns.RecipeView.LearnParts(step.spell, state)))
    local items = ns.Recipes.Get(step.spell).recipeItems
    lines[2] = items and sellerParts(items[1], state)
  end
  local other = step.green or step.teach
  if other then
    local verb = step.green and (step.spell and "Or make " or "You can still make ")
      or (step.spell and "Or learn " or "You can learn ")
    lines[#lines + 1] = { { text = verb }, recipePart(other.spell), { text = ": " .. chanceText(other.chance) } }
  end
  if step.later then
    lines[#lines + 1] = { { text = "Your trainer teaches " }, recipePart(step.later.spell),
      { text = " at skill " .. step.later.learn .. "." } }
  end
  if #lines == 0 then lines[1] = { { text = NOT_RECORDED } } end
  return { { text = lead } }, lines
end

-- One step of the path as the page shows it: `parts` (joined: `text`), and the
-- lines under it, `lines` (link parts each). `sub` is a plain line after them.
local function stepRow(step, unknownLearn, state)
  if step.kind == "craft" then
    local name = recipeName(step.spell)
    local lead = step["from"] .. ARROW .. step.to .. GAP .. "Make " .. step.crafts .. TIMES
    local row = { kind = "craft", spell = step.spell, text = lead .. name, lines = {},
      parts = { { text = lead }, { text = name, page = "recipe", id = step.spell } } }
    if step.unknown then
      -- a recipe the character does not know yet: say how to learn it, with links
      row.unknown = true
      row.lines[1] = ProfessionView.LearnFirst(step.spell, state)
    end
    return row
  end
  local words = step.kind == "rank" and ProfessionView.RankWords or ProfessionView.EndWords
  local parts, lines = words(step, state)
  table.insert(parts, 1, { text = step.at .. GAP })
  local row = { kind = step.kind, text = joined(parts), parts = parts, lines = lines, classic = step.classic }
  -- nothing to offer: the pack may simply not know a recipe's learning skill
  if step.kind == "learn" and step.spell == nil and unknownLearn > 0 then
    row.sub = unknownLearn .. plural(unknownLearn, " recipe has", " recipes have") .. " no recorded learning skill yet"
  end
  return row
end

-- Is one of the steps a rank only Classic vouches for?
local function hasClassic(rows)
  for i = 1, #rows do
    if rows[i].classic then return true end
  end
  return false
end

local function knownKey(known)
  local ids = {}
  for spell in pairs(known) do ids[#ids + 1] = spell end
  table.sort(ids)
  return table.concat(ids, ",")
end

-- skillLine -> { key, steps, shop = { {item, need} ... }, costs = { [spell] = one craft's } }
local pathCache = {}
local cacheData

-- The path goes by auction prices, so each new set of them (a scan, or
-- whatever Auctionator learned before a profession window opened) makes the
-- paths worked out before it out of date.
local priceRound = 0
function ProfessionView.NewPrices() priceRound = priceRound + 1 end
ns.On("TRADE_SKILL_SHOW", function()
  if ns.Prices.Available() then ProfessionView.NewPrices() end
end)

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

-- The specialisations this profession's recipes ask for that the character
-- has, as text for the path's cache key.
local function specKey(skillLine)
  local seen, mine = {}, {}
  for _, r in ipairs(ns.Recipes.ForProfession(skillLine)) do
    if r.spec and not seen[r.spec] then
      seen[r.spec] = true
      if ns.State.Knows(r.spec) then mine[#mine + 1] = r.spec end
    end
  end
  table.sort(mine)
  return table.concat(mine, ",")
end

-- What the materials of one craft cost, as far as they have a price.
local function craftCost(spell, costOf)
  local r = ns.Recipes.Get(spell)
  local mats, sum = r and r.mats or {}, 0
  for m = 1, #mats, 2 do sum = sum + (mats[m + 1] or 1) * (costOf(mats[m]) or 0) end
  return sum
end

-- The recipe the last path told the character to make at this skill: still in
-- the middle of its step, they are on it now, and the new path stays with it
-- (see Path.Build). Nil when the skill has left every step, or when the
-- recipe's materials cost over half as much again as they did then: new
-- prices are a reason to think afresh.
local DEARER = 1.5
local function inHand(entry, skill, costOf)
  for _, step in ipairs(entry and entry.steps or {}) do
    if step.kind == "craft" and step["from"] <= skill and skill < step.to then
      if craftCost(step.spell, costOf) > DEARER * entry.costs[step.spell] then return nil end
      return step.spell
    end
  end
  return nil
end

local function pathFor(skillLine, skill, max, known, costMode, costOf, faction)
  local data = ns.Data
  if cacheData ~= data then pathCache, cacheData = {}, data end
  local key = table.concat({ skill, max, costMode, tostring(costLevel), priceRound, faction or "",
    specKey(skillLine), knownKey(known) }, "|")
  local hit = pathCache[skillLine]
  if hit and hit.key == key then return hit end
  ProfessionView._builds = ProfessionView._builds + 1
  local steps = ns.Path.Build(skillLine, skill, 300, known, costOf, max, inHand(hit, skill, costOf), faction)
  local entry = { key = key, steps = steps, shop = {}, costs = {} }
  for _, step in ipairs(steps) do
    if step.kind == "craft" then entry.costs[step.spell] = craftCost(step.spell, costOf) end
  end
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
    trainers = trainerRows(skillLine, state), gather = {} }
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
    -- the next rank, once it can be learned; the path of a crafting profession says it at the cap
    local rank, classic = ns.Path.RankAfter(skillLine, mine.max)
    if rank and not classic and rank["from"] and mine.skill >= rank["from"] then
      local parts, lines = ProfessionView.RankWords({ at = mine.max, name = rank.name, rank = rank }, state)
      view.nextRank = { parts = parts, lines = lines }
    end
    view.label = CLASSIC_LABEL
    view.fullLabel = CLASSIC_LABEL
    if skillLine == SKINNING then
      -- Classic rule: 10 + skill / 10 below skill 100, skill / 5 from 100
      local level = mine.skill < 100 and 10 + math.floor(mine.skill / 10) or math.floor(mine.skill / 5)
      view.gatherNote = "Skin beasts up to level " .. level
    elseif skillLine == FISHING then
      -- nothing from Classic is shown here, so no Classic label
      view.label, view.fullLabel = nil, nil
      view.fishing, view.gatherNote = true, "Farms & gold lists the waters and what is caught there."
    else
      view.label, view.fullLabel = NODE_LABEL, NODE_LABEL
      view.gather = gatherRows(skillLine, mine.skill, state)
    end
    return view
  end

  local known = ns.State.Known(skillLine)
  view.unknownLearn = unknownLearnCount(skillLine, known)
  local entry = pathFor(skillLine, mine.skill, mine.max, known, costMode, costOf, state.faction)
  for i, step in ipairs(entry.steps) do
    view.allSteps[i] = stepRow(step, view.unknownLearn, state)
  end
  for i = 1, math.min(SHOWN_STEPS, #view.allSteps) do view.steps[i] = view.allSteps[i] end
  for i, row in ipairs(entry.shop) do
    local have = ns.Counts.Have(row.item)
    view.shopping[i] = { item = row.item, name = ns.Recipes.ItemName(row.item),
      need = row.need, have = have.bags }
  end
  if hasClassic(view.allSteps) then view.fullLabel = CLASSIC_LABEL end
  if hasClassic(view.steps) then view.label = CLASSIC_LABEL end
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
  local entry = pathFor(skillLine, mine.skill, mine.max, ns.State.Known(skillLine), costMode, costOf, state.faction)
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
