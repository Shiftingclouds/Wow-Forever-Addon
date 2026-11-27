local ADDON, ns = ...

-- Content of the profession helper, the small panel beside the game's
-- profession window: what to make now, how many, what comes next, and where
-- each material comes from. Game-free; reads ns.Data and ns.Game at call time
-- and never raises when either is missing. The levelling path is the profession
-- page's cached one (ProfessionView.Steps), so only bag counts are read afresh.
local HelperView = {}
ns.HelperView = HelperView

local ARROW = " \226\134\146 "      -- " → "
local TIMES = " \195\151 "          -- " × "
local DOT = " \194\183 "            -- " · "
local NO_SOURCE = "No source recorded yet"
local TOTAL = "Materials still to buy: "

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

local function joined(parts)
  local out = {}
  for i = 1, #parts do out[i] = parts[i].text end
  return table.concat(out)
end

-- How many crafts the bags allow; a recipe with no materials is never short.
local function canMake(r, crafts)
  local mats = r and r.mats
  if not mats or #mats == 0 then return crafts end
  local times
  for i = 1, #mats, 2 do
    local n = math.floor(ns.Counts.Have(mats[i]).bags / (mats[i + 1] or 1))
    if times == nil or n < times then times = n end
  end
  return times or 0
end

local function nowStep(step, skill, state)
  if step == nil then
    local text = "Skill 300: nothing left to level"
    return { kind = "done", text = text, parts = { { text = text } } }
  end
  if step.kind == "rank" then
    local text = "Visit a trainer for " .. step.name
    return { kind = "rank", text = text, parts = { { text = text } } }
  elseif step.kind == "trainer" then
    local text = "Visit a trainer: nothing you know gives skill here"
    return { kind = "trainer", text = text, parts = { { text = text } } }
  end
  local r = ns.Recipes.Get(step.spell)
  local name = recipeName(step.spell)
  local colour = r and ns.Recipes.Colour(r, step["from"]) or "orange"
  local now = { kind = "craft", spell = step.spell, name = name, from = step["from"], to = step.to,
    crafts = step.crafts, colour = colour, enchant = (r and r.enchant) and true or false }
  local lead = "Make " .. step.crafts .. TIMES
  now.parts = { { text = lead }, { text = name, page = "recipe", id = step.spell } }
  now.text = joined(now.parts)
  local range = step["from"] .. ARROW .. step.to .. DOT .. colour .. DOT
  if step.unknown then
    -- the character does not know it yet: nothing to craft, say how to learn it
    now.unknown = true
    now.canMake, now.craftCount = 0, 0
    now.sub = range .. "learn it first: " .. joined((ns.RecipeView.LearnParts(step.spell, state)))
    return now
  end
  now.canMake = canMake(r, step.crafts)
  if now.enchant then
    now.craftCount = 0
    now.sub = range .. "cast it from the profession window"
  else
    -- Each craft gives at most one skill point, so a batch of (to - skill)
    -- can never run past the skill where this recipe stops being the best:
    -- no stop function is needed (the game may not have one).
    local plain = math.min(step.crafts, now.canMake)
    now.craftCount = math.max(0, math.min(now.canMake, step.to - skill))
    now.sub = range .. "you can make " .. now.canMake .. " now"
    if now.craftCount < plain then
      now.sub = now.sub .. DOT .. "crafts " .. now.craftCount .. " at a time so none are wasted"
    end
  end
  return now
end

local GATHER_NOW = "Nothing to craft for skill here: gather instead."
local GATHER_NEXT = "Next: gather to raise your skill"

local function nextStep(step, gather)
  if step == nil then return nil end
  local parts
  if step.kind == "craft" then
    parts = { { text = "Next: " .. step.crafts .. TIMES },
      { text = recipeName(step.spell), page = "recipe", id = step.spell },
      { text = " (" .. step["from"] .. ARROW .. step.to .. ")" } }
  elseif step.kind == "rank" then
    parts = { { text = "Next: visit a trainer for " .. step.name } }
  elseif gather then
    -- a gathering skill rises from nodes: never send a gatherer to a trainer for recipes
    parts = { { text = GATHER_NEXT } }
  else
    parts = { { text = "Next: visit a trainer" } }
  end
  return { kind = step.kind, spell = step.spell, text = joined(parts), parts = parts }
end

local PRICE_LABEL = { vendor = "Vendor: ", auction = "Auctionator: " }

local function detailRows(now, state)
  local rows = {}
  local r = ns.Recipes.Get(now.spell)
  local missing = ns.Counts.Missing(r, now.crafts)
  for i = 1, #missing do
    local m = missing[i]
    local source = ns.Sources.For(m.item, state and state.zone, state and state.faction)[1]
    local row = { item = m.item, name = ns.Recipes.ItemName(m.item), need = m.need, have = m.have,
      short = m.short, source = source, where = source and source.text or NO_SOURCE }
    local cost, kind = ns.Prices.Cost(m.item)
    if cost and PRICE_LABEL[kind] then
      row.cost = cost
      row.price = PRICE_LABEL[kind] .. ns.Prices.Format(cost) .. " each"
    end
    rows[#rows + 1] = row
  end
  return rows
end

local function totalLine(rows)
  local sum, short, unpriced = 0, false, false
  for i = 1, #rows do
    local row = rows[i]
    if row.short > 0 then
      short = true
      if row.cost then sum = sum + row.short * row.cost else unpriced = true end
    end
  end
  if not short then return nil end
  if unpriced then return TOTAL .. "some have no price" end
  return TOTAL .. ns.Prices.Format(sum)
end

function HelperView.Build(skillLine, state)
  local data = ns.Data
  if not data then return nil end
  local prof = data.professions and data.professions[skillLine]
  local mine = stateProfession(state, skillLine)
  if not prof or not mine then return nil end
  local steps, costMode = ns.ProfessionView.Steps(skillLine, state)
  if not steps then return nil end
  local kind = prof.kind or "craft"
  local view = { skillLine = skillLine, costMode = costMode, kind = kind }
  view.titleParts = { { text = prof.name or ("Profession " .. tostring(skillLine)), page = "profession", id = skillLine },
    { text = " " .. mine.skill .. " / " .. mine.max } }
  view.title = joined(view.titleParts)
  local gather = kind == "gather"
  if gather and steps[1] and steps[1].kind == "trainer" then
    view.now = { kind = "gather", text = GATHER_NOW, parts = { { text = GATHER_NOW } } }
  else
    view.now = nowStep(steps[1], mine.skill, state)
    view["next"] = nextStep(steps[2], gather)
  end
  view.details = view.now.kind == "craft" and detailRows(view.now, state) or {}
  view.total = totalLine(view.details)
  return view
end
