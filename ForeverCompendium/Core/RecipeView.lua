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
-- recipe item there instead (as an item link) when the pack has one; it is named
-- once, and the other ways follow it ("X drops from enemies or from a quest").
-- `phrase` below puts what the pack knows about this recipe into the words.
local HOW = {
  { "trainer", "Trainer" },
  { "vendor", "Recipe", " sold by a vendor" },
  { "drop", "Recipe", " drops from enemies" },
  { "quest", "Recipe", " from a quest" },
  { "fishing", "Recipe", " is fished up" },
  { "pickpocket", "Recipe", " is pickpocketed" },
  { "container", "Recipe", " is found in a container" },
  { "world_object", "Recipe", " is found lying in the world" },
  { "crafted", "Recipe", " is made by a player" },
}

local function mapName(map)
  local data = ns.Data
  local rec = map ~= nil and data and data.maps and data.maps[map]
  return rec and rec.name or nil
end

local SIDE = { A = "Alliance", H = "Horde" }
local AN = { A = "an ", H = "a " }

-- "A", "A or B", "A, B or C"
local function orList(names)
  if #names < 2 then return names[1] end
  return table.concat(names, ", ", 1, #names - 1) .. " or " .. names[#names]
end

-- Does the pack know anyone who sells the recipe item? What's Training calls a
-- few recipes "vendor" that no record of a vendor supports.
local function sellerKnown(r)
  local data = ns.Data
  local sources, items = data and data.sources, r.recipeItems
  if r.favor or not sources or not items then return true end
  for i = 1, #items do
    local src = sources[items[i]]
    if src and ((src.vendors and #src.vendors > 0) or src.special or src.currency) then return true end
  end
  return false
end

-- The words after the recipe item for one way of getting it.
local function phrase(r, how)
  local kind, side = how[1], nil
  if r.fromSide then side = r.fromSide[kind] end
  if kind == "vendor" then
    if not sellerKnown(r) then return " is reported as sold by a vendor (not confirmed)" end
    if side then return " sold by " .. AN[side] .. SIDE[side] .. " vendor" end
  elseif kind == "quest" and side then
    return " from " .. AN[side] .. SIDE[side] .. " quest"
  elseif (kind == "container" or kind == "world_object") and r.from then
    return " comes from " .. orList(r.from) .. (r.fromPlace and (" in " .. r.fromPlace) or "")
  elseif kind == "world_object" and r.fromPlace then
    return " is found lying in " .. r.fromPlace
  elseif kind == "crafted" and r.recipeItems then
    local maker = ns.Recipes.Making(r.recipeItems[1])[1]
    local prof = maker and professionName(maker.skillLine)
    if prof then return how[3] .. " (" .. prof .. ")" end
  end
  return how[3]
end

-- The trainer to go to for this recipe (see Sources.Trainers): { npc, map, x, y,
-- says } (no map when it has no recorded place; says: what is in the way), or nil.
-- One inside a dungeon has the dungeon's key and the place of its entrance.
-- Only a pack without a list for the recipe falls back to the profession's trainers.
local function nearestTrainer(r, state)
  local data = ns.Data
  local ids = r.trainers or (data and data.trainers and data.trainers[r.skillLine])
  if not ids or #ids == 0 then return nil end
  local npc, spot, says = ns.Sources.Trainer(ids, state)
  if npc == nil then return nil end
  local t = { npc = npc, says = says }
  if spot then
    t.map, t.x, t.y = spot[1], spot[2], spot[3]
    return t
  end
  local rec = data.npcs and data.npcs[npc]
  local dungeon = rec and rec.dungeon and data.dungeons and data.dungeons[rec.dungeon]
  if dungeon then
    t.dungeon, t.dungeonName, t.label = rec.dungeon, dungeon.name, dungeon.name .. ", entrance"
    local at = dungeon.entrance
    if at then t.map, t.x, t.y = at.map, at.x, at.y end
  end
  return t
end

-- What a recipe asks for besides skill and coin, one sentence each.
local function requirements(r, state)
  local out = {}
  local data = ns.Data
  local faction = state and state.faction
  if r.unlisted then out[#out + 1] = "Not known to be available in Forever yet" end
  if r.side then
    out[#out + 1] = SIDE[r.side] .. " only"
      .. (ns.Recipes.OtherSide(r, faction) and ". Your character cannot learn it." or "")
  end
  if r.spec then
    out[#out + 1] = "Needs " .. (data and data.specs and data.specs[r.spec] or "a specialisation")
  end
  local rep = ns.Recipes.Reputation(r, faction)
  if rep then out[#out + 1] = "Needs " .. rep end
  if r.quest then out[#out + 1] = "Needs the quest " .. r.quest end
  if r.favor then out[#out + 1] = "Costs " .. r.favor .. " Merchant's Favor" end
  return out
end

-- The same inside a line, first sentence only: " · needs X · costs 45 Merchant's Favor".
local INSIDE = { Not = "not", Needs = "needs", Costs = "costs" }
local function inside(needs)
  local out = {}
  for i = 1, #needs do
    out[i] = DOT .. (needs[i]:gsub("%. .*$", ""):gsub("^%a+", INSIDE))
  end
  return table.concat(out)
end

-- The learn line as pieces {text, page, id}; the pieces joined are the line.
-- `needs`: text put after the skill (see `inside`).
-- Second value: the nearest trainer ({ npc, map, x, y }) when a trainer teaches it.
local function learnParts(r, known, state, needs)
  if known then return { { text = "Known" } }, nil end
  local parts = {}
  local item = r.recipeItems and r.recipeItems[1]
  local named, last = false, nil
  needs = needs or ""
  for i = 1, #HOW do
    local how = HOW[i]
    local words = has(r.how, how[1]) and (phrase(r, how) or "")
    -- a chest and the thing lying beside it are one place: said once
    if words and (words == "" or words ~= last) then
      last = words
      if #parts > 0 then parts[#parts + 1] = { text = named and " or" or " or " } end
      if named then
        parts[#parts + 1] = { text = words }
      elseif how[3] and item then
        parts[#parts + 1] = { text = ns.Recipes.ItemName(item), page = "item", id = item }
        parts[#parts + 1] = { text = words }
      else
        parts[#parts + 1] = { text = how[2] .. words }
      end
      named = named or how[3] ~= nil
    end
  end
  if #parts > 0 then
    local tail = ""
    if r.learn then tail = ", skill " .. r.learn end
    tail = tail .. needs
    local trainer
    -- a price and a name only when there is a trainer this character can go to
    if has(r.how, "trainer") and not ns.Recipes.OtherSide(r, state and state.faction) then
      trainer = nearestTrainer(r, state)
      if trainer or not r.trainers then
        if r.trainCost then tail = tail .. DOT .. "costs " .. ns.Prices.Format(r.trainCost) end
      elseif #r.trainers > 0 then
        tail = tail .. DOT .. "taught only by " .. SIDE[state.faction == "A" and "H" or "A"] .. " trainers"
      end
    end
    if trainer then
      parts[#parts + 1] = { text = tail .. DOT .. "nearest: " }
      parts[#parts + 1] = ns.Links.To("npc", trainer.npc)
      local zone = not trainer.dungeon and mapName(trainer.map)
      if trainer.dungeon then
        parts[#parts + 1] = { text = ", " }
        parts[#parts + 1] = { text = trainer.dungeonName, page = "dungeon", id = trainer.dungeon }
      elseif zone then
        parts[#parts + 1] = { text = ", " }
        parts[#parts + 1] = { text = zone, page = "zone", id = trainer.map }
      end
      if trainer.says then parts[#parts + 1] = { text = DOT .. trainer.says } end
    elseif tail ~= "" then
      parts[#parts + 1] = { text = tail }
    end
    return parts, trainer
  end
  if has(r.how, "auto") then return { { text = "Learned with the profession" } }, nil end
  if item then
    parts = { { text = "Taught by " }, { text = ns.Recipes.ItemName(item), page = "item", id = item } }
    local tail = (r.learn and (", skill " .. r.learn) or "") .. needs
    if tail ~= "" then parts[3] = { text = tail } end
    return parts, nil
  end
  if r.learn then
    return { { text = "Skill " .. r.learn .. needs .. DOT .. "source not recorded yet" } }, nil
  end
  return { { text = "Skill needed to learn: not recorded yet" .. needs } }, nil
end

-- How the character learns a recipe it does not know: the learn line's parts, with
-- what it asks for in the line, and the nearest trainer (or nil). The levelling
-- path's "learn it first" uses it.
function RecipeView.LearnParts(spellID, state)
  local r = ns.Recipes.Get(spellID)
  if not r then return { { text = "Skill needed to learn: not recorded yet" } }, nil end
  return learnParts(r, false, state, inside(requirements(r, state)))
end

-- What making a recipe takes besides its materials, one sentence each.
local function makingLines(r)
  local out = {}
  if r.place then out[#out + 1] = "Made at: " .. r.place end
  if r.cooldown then
    local hours = math.floor(r.cooldown / 3600 + 0.5)
    out[#out + 1] = "Cooldown: " .. hours .. (hours == 1 and " hour" or " hours")
  end
  if r.noSkill then out[#out + 1] = "Making it gives no skill points" end
  return out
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
    local cost = ns.Prices.Cost(item, state and state.faction)
    if cost then row.price = ns.Prices.Format(cost) end
    rows[#rows + 1] = row
  end
  return rows
end

-- The recipes that use an item. The game's files hold some twice under one name: the one
-- nobody can learn, or that only the other side can, is left out beside its double.
local function usedInRows(item, faction)
  local used, usable, rows = ns.Recipes.UsedIn(item), {}, {}
  local function ours(r) return not r.unlisted and not ns.Recipes.OtherSide(r, faction) end
  for i = 1, #used do
    if used[i].name and ours(used[i]) then usable[used[i].name] = true end
  end
  for i = 1, #used do
    local r = used[i]
    if ours(r) or not usable[r.name or ""] then
      rows[#rows + 1] = { spell = r.spell, name = r.name or ("Recipe " .. tostring(r.spell)) }
    end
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
    -- the number can vary; makesCount is the average
    local made = r.low and r.high and ((r.low * crafts) .. "-" .. (r.high * crafts)) or view.makesCount
    view.subParts[2] = { text = DOT .. "makes " .. made }
  end
  view.sub = joined(view.subParts)
  view.colours = r.noSkill and {} or { orange = r.learn, yellow = r.yellow, green = r.green, grey = r.grey }
  local skill = skillOf(state, r.skillLine)
  view.yourColour = skill and ns.Recipes.Colour(r, skill) or nil
  view.known = knowsSpell(spellID)
  view.mats = matRows(r, state, crafts)
  view.learnParts, view.learnTrainer = learnParts(r, view.known, state)
  view.learn = joined(view.learnParts)
  view.needs = view.known and {} or requirements(r, state)
  view.making = makingLines(r)
  view.usedIn = r.makes and usedInRows(r.makes, state and state.faction) or {}
  local total, complete = ns.Prices.RecipeCost(r, state and state.faction)
  if total then
    view.cost = ns.Prices.Format(total * crafts)
    local paid = ns.Paid.Recipe(r, state and state.faction)
    if paid then view.paid = ns.Prices.Format(paid * crafts) end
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
