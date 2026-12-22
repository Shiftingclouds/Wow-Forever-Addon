local ADDON, ns = ...

-- Content of the recipe page and of "what you can make right now".
-- Game-free; reads ns.Data and ns.Game at call time and never raises when
-- either is missing or the spell is unknown.
local RecipeView = {}
ns.RecipeView = RecipeView

local DOT = " \194\183 "
local NO_SOURCE = "No source recorded yet"

local function professionName(skillLine)
  local data = ns.Data
  local p = data and data.professions and data.professions[skillLine]
  return p and p.name or nil
end

local function knowsSpell(spellID)
  local game = ns.Game
  local fn = game and game.KnowsSpell
  if fn == nil then return false end
  local ok, known = pcall(fn, spellID)
  return ok and known and true or false
end

local function has(list, kind)
  for i = 1, list and #list or 0 do
    if list[i] == kind then return true end
  end
  return false
end

-- how -> the words of the learn line. A phrase starting with "Recipe" names the
-- recipe item there instead (as an item link) when the pack has one.
local HOW = {
  { "trainer", "Trainer" },
  { "vendor", "Recipe", " sold by a vendor" },
  { "drop", "Recipe", " drops from enemies" },
  { "quest", "Recipe", " from a quest" },
}

local function mapName(map)
  local data = ns.Data
  local rec = map ~= nil and data and data.maps and data.maps[map]
  return rec and rec.name or nil
end

-- The nearest trainer of the recipe's profession for the character's zone and
-- faction: { npc, map, x, y } (no map when it has no recorded place), or nil.
local function nearestTrainer(r, state)
  local data = ns.Data
  local ids = data and data.trainers and data.trainers[r.skillLine]
  if not ids or #ids == 0 then return nil end
  local npc, spot = ns.Sources.Nearest(ids, state and state.zone, state and state.faction)
  if npc == nil then return nil end
  local t = { npc = npc }
  if spot then t.map, t.x, t.y = spot[1], spot[2], spot[3] end
  return t
end

-- The learn line as pieces {text, page, id}; the pieces joined are the line.
-- Second value: the nearest trainer ({ npc, map, x, y }) when a trainer teaches it.
local function learnParts(r, known, state)
  if known then return { { text = "Known" } }, nil end
  local parts = {}
  local item = r.recipeItems and r.recipeItems[1]
  for i = 1, #HOW do
    local how = HOW[i]
    if has(r.how, how[1]) then
      if #parts > 0 then parts[#parts + 1] = { text = " or " } end
      if how[3] and item then
        parts[#parts + 1] = { text = ns.Recipes.ItemName(item), page = "item", id = item }
        parts[#parts + 1] = { text = how[3] }
      else
        parts[#parts + 1] = { text = how[2] .. (how[3] or "") }
      end
    end
  end
  if #parts > 0 then
    local tail = ""
    if r.learn then tail = ", skill " .. r.learn end
    local trainer
    if has(r.how, "trainer") then
      if r.trainCost then tail = tail .. DOT .. "costs " .. ns.Prices.Format(r.trainCost) end
      trainer = nearestTrainer(r, state)
    end
    if trainer then
      parts[#parts + 1] = { text = tail .. DOT .. "nearest: " }
      parts[#parts + 1] = ns.Links.To("npc", trainer.npc)
      local zone = mapName(trainer.map)
      if zone then
        parts[#parts + 1] = { text = ", " }
        parts[#parts + 1] = { text = zone, page = "zone", id = trainer.map }
      end
    elseif tail ~= "" then
      parts[#parts + 1] = { text = tail }
    end
    return parts, trainer
  end
  if has(r.how, "auto") then return { { text = "Learned with the profession" } }, nil end
  if r.learnSrc == "item" and item then
    parts = { { text = "Taught by " }, { text = ns.Recipes.ItemName(item), page = "item", id = item } }
    if r.learn then parts[3] = { text = ", skill " .. r.learn } end
    return parts, nil
  end
  if r.learn then return { { text = "Skill " .. r.learn } }, nil end
  return { { text = "Skill needed to learn: not recorded yet" } }, nil
end

-- How the character learns a recipe it does not know: the learn line's parts
-- and the nearest trainer (or nil). The levelling path's "learn it first" uses it.
function RecipeView.LearnParts(spellID, state)
  local r = ns.Recipes.Get(spellID)
  if not r then return { { text = "Skill needed to learn: not recorded yet" } }, nil end
  return learnParts(r, false, state)
end

local function joined(parts)
  local out = {}
  for i = 1, #parts do out[i] = parts[i].text end
  return table.concat(out)
end

local function skillOf(state, skillLine)
  local list = state and state.professions
  for i = 1, list and #list or 0 do
    if list[i].skillLine == skillLine then return list[i].skill or 0 end
  end
  return nil
end

local function matRows(r, state, crafts)
  local rows = {}
  local zone = state and state.zone
  local mats = r.mats or {}
  for i = 1, #mats, 2 do
    local item, need = mats[i], (mats[i + 1] or 1) * crafts
    local have = ns.Counts.Have(item)
    local source = ns.Sources.For(item, zone, state and state.faction)[1]
    local row = {
      item = item, name = ns.Recipes.ItemName(item), need = need,
      bags = have.bags, bank = have.bank, alts = have.alts or 0, short = math.max(0, need - have.bags),
      source = source, where = source and source.text or NO_SOURCE,
    }
    if source then
      row.whereKind, row.npc, row.recipe = source.kind, source.npc, source.recipe
      row.map, row.x, row.y = source.map, source.x, source.y
    end
    local cost = ns.Prices.Cost(item)
    if cost then row.price = ns.Prices.Format(cost) end
    rows[#rows + 1] = row
  end
  return rows
end

function RecipeView.Build(spellID, state, crafts)
  local r = ns.Recipes.Get(spellID)
  if not r then return nil end
  crafts = ns.Recipes.BatchSize(crafts or (state and state.pinned == spellID and state.pinnedCrafts))
  local prof = professionName(r.skillLine)
  local view = { spell = spellID, title = r.name or ("Recipe " .. tostring(spellID)),
    skillLine = r.skillLine, profession = prof, enchant = r.enchant and true or false,
    makes = r.makes, makesCount = (r.makesCount or 1) * crafts, crafts = crafts }
  view.subParts = {
    prof and { text = prof, page = "profession", id = r.skillLine } or { text = "Profession" },
  }
  if r.enchant then
    view.subParts[2] = { text = DOT .. "enchantment" }
  elseif r.makes then
    view.subParts[2] = { text = DOT .. "makes " .. view.makesCount }
  end
  view.sub = joined(view.subParts)
  view.colours = { orange = r.learn, yellow = r.yellow, green = r.green, grey = r.grey }
  local skill = skillOf(state, r.skillLine)
  view.yourColour = skill and ns.Recipes.Colour(r, skill) or nil
  view.known = knowsSpell(spellID)
  view.mats = matRows(r, state, crafts)
  view.learnParts, view.learnTrainer = learnParts(r, view.known, state)
  view.learn = joined(view.learnParts)
  view.usedIn = {}
  if r.makes then
    local used = ns.Recipes.UsedIn(r.makes)
    for i = 1, #used do
      view.usedIn[i] = { spell = used[i].spell, name = used[i].name or ("Recipe " .. tostring(used[i].spell)) }
    end
  end
  local total, complete = ns.Prices.RecipeCost(r)
  if total then
    view.cost = ns.Prices.Format(total * crafts)
    view.costNote = complete and "Vendor and Auctionator prices" or "Some materials have no price"
  end
  return view
end

-- Recipes the character knows and has every material for in bags, most
-- crafts first. Asks the game about each recipe of the character's own
-- professions once.
function RecipeView.CanMake(state)
  local out = {}
  local profs = state and state.professions
  for p = 1, profs and #profs or 0 do
    local skillLine = profs[p].skillLine
    local known = ns.State.Known(skillLine)
    for spell in pairs(known) do
      local r = ns.Recipes.Get(spell)
      local mats = r and r.mats
      if mats and #mats > 0 then
        local times
        for i = 1, #mats, 2 do
          local crafts = math.floor(ns.Counts.Have(mats[i]).bags / (mats[i + 1] or 1))
          if times == nil or crafts < times then times = crafts end
        end
        if times and times >= 1 then
          out[#out + 1] = { spell = spell, name = r.name or ("Recipe " .. tostring(spell)),
            times = times, skillLine = skillLine }
        end
      end
    end
  end
  table.sort(out, function(a, b)
    if a.times ~= b.times then return a.times > b.times end
    if a.name ~= b.name then return a.name < b.name end
    return a.spell < b.spell
  end)
  return out
end
