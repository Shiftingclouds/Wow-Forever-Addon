local ADDON, ns = ...

-- The profession levelling path and its shopping list. Game-free: reads
-- ns.Data at call time and never raises when it is missing.
--
-- The path is planned as a whole, not one skill point at a time: it is the
-- cheapest way from the start to the end where changing recipe costs
-- something, so it stays with a recipe over a range of skill (as a levelling
-- guide does) and moves on only when the next recipe is clearly worth it.
local Path = {}
ns.Path = Path

local ceil = math.ceil
local EPS = 1e-9
local HUGE = math.huge

-- Changing recipe must save at least this many skill points' worth of the
-- cheapest craft at that skill, or the path stays where it is.
local SWITCH_POINTS = 4

-- Classic rank caps; the page labels these "from Classic, not rechecked".
local RANKS = { { 75, "Journeyman" }, { 150, "Expert" }, { 225, "Artisan" } }

local function rankAt(s, max)
  for i = 1, #RANKS do
    local cap = RANKS[i][1]
    if cap == s and (max == nil or cap >= max) then return RANKS[i][2] end
  end
  return nil
end

local function overrideAt(skillLine, s)
  local data = ns.Data
  local list = data and data.pathOverrides and data.pathOverrides[skillLine]
  if not list then return nil end
  for i = 1, #list do
    local o = list[i]
    if o["from"] <= s and s < o.to then return o.spell end
  end
  return nil
end

local function has(list, kind)
  for i = 1, list and #list or 0 do
    if list[i] == kind then return true end
  end
  return false
end

-- A recipe may be on the path at skill s when the character knows it, or when
-- it can be had without leaving the trainer: learned with the profession or
-- taught by a trainer, at a learn skill of s or less. Drops, vendors, quests
-- and recipes with no way of learning recorded count only when known.
local function candidate(recipe, s, known)
  if known and known[recipe.spell] then return true end
  if recipe.learn == nil or recipe.learn > s then return false end
  return has(recipe.how, "auto") or has(recipe.how, "trainer")
end

local function distinct(recipe)
  return recipe.mats and #recipe.mats / 2 or 0
end

-- Making a material ahead is only free skill when it is used soon: by a
-- recipe the character can make within this many skill points.
local SOON = 25

-- Does the recipe make a material (bolts of cloth, for a tailor) that
-- another recipe of the same profession, one the character knows or can
-- learn by skill s + SOON, needs?
local function makesAMaterialSoon(recipe, s, known)
  if recipe.makes == nil then return false end
  local users = ns.Recipes.UsedIn(recipe.makes)
  for i = 1, #users do
    local user = users[i]
    if user.skillLine == recipe.skillLine and user.spell ~= recipe.spell and candidate(user, s + SOON, known) then
      return true
    end
  end
  return false
end

-- Easiest, not only cheapest: every kind of material beyond the first that
-- has to be gathered, farmed or bought from players adds a quarter to what a
-- recipe is taken to cost. Vendor goods are not counted (they are a short
-- walk away); a material this profession makes counts as one kind; a
-- material only another profession can make counts as two.
local EXTRA_KIND = 0.25

-- A recipe is a last resort when one of its materials, with no auction price
-- to say what buying it costs, is either something only another crafting
-- profession can make (an alchemist's elixir in a tailor's gloves) or
-- something the data records no source for (fish, in an alchemist's oil:
-- the page could not say where to get it). It is taken to cost this many
-- times more, so it is on the path only when little else gives skill.
local LAST_RESORT = 10

local function vendorSold(item)
  local data = ns.Data
  local src = data and data.sources and data.sources[item]
  return src ~= nil and (src.vendorPrice ~= nil or (src.vendors ~= nil and #src.vendors > 0))
end

-- Who makes a material: "own" (this recipe's profession), "gather" (a
-- gathering profession: smelted bars), "other" (another crafting profession),
-- or nil when nobody makes it.
-- Is the item gathered from the world (skinned, or from a node)? Then it is
-- a raw material, whoever else can also make it.
local function gathered(item)
  local data = ns.Data
  local src = data and data.sources and data.sources[item]
  return src ~= nil and ((src.skins ~= nil and #src.skins > 0) or (src.nodes ~= nil and #src.nodes > 0))
end

-- Does the data record any way of getting the item from the world?
local function hasSource(item)
  local data = ns.Data
  local src = data and data.sources and data.sources[item]
  return src ~= nil and ((src.drops ~= nil and #src.drops > 0) or src.world ~= nil or gathered(item))
end

local function madeBy(item, skillLine)
  local makers = ns.Recipes.Making(item)
  if #makers == 0 or gathered(item) then return nil end
  local data = ns.Data
  local gathered = false
  for i = 1, #makers do
    local line = makers[i].skillLine
    if line == skillLine then return "own" end
    local prof = data and data.professions and data.professions[line]
    if prof and prof.kind == "gather" then gathered = true end
  end
  return gathered and "gather" or "other"
end

-- Is this material one that makes a recipe a last resort: not a vendor good,
-- no auction price (howOf(item) says how its cost is known), and either only
-- another crafting profession makes it or the data records no source for it?
-- What such a thing really costs the player is not known.
-- The same holds one step removed: something this profession makes, when
-- every way of making it needs such a material (an alchemist's oil, pressed
-- from a fish the data has no source for).
local AWKWARD_DEPTH = 3

local function awkward(item, skillLine, howOf, depth)
  if vendorSold(item) or howOf(item) == "auction" then return false end
  local maker = madeBy(item, skillLine)
  if maker == "other" then return true end
  if maker == nil then return not hasSource(item) end
  if maker ~= "own" or hasSource(item) then return false end
  depth = depth or 1
  if depth >= AWKWARD_DEPTH then return false end
  local makers = ns.Recipes.Making(item)
  for i = 1, #makers do
    if makers[i].skillLine == skillLine then
      local clean = true
      local mats = makers[i].mats or {}
      for m = 1, #mats, 2 do
        if awkward(mats[m], skillLine, howOf, depth + 1) then clean = false break end
      end
      if clean then return false end
    end
  end
  return true
end

-- kinds of material that are not vendor goods, and whether one of them makes
-- the recipe a last resort.
local function kindsOf(recipe, howOf)
  local kinds, lastResort = 0, false
  local mats = recipe.mats or {}
  for m = 1, #mats, 2 do
    local item = mats[m]
    if not vendorSold(item) then
      kinds = kinds + (madeBy(item, recipe.skillLine) == "other" and 2 or 1)
      if awkward(item, recipe.skillLine, howOf) then lastResort = true end
    end
  end
  return kinds, lastResort
end

-- What one craft of each recipe costs: the sum of its materials at
-- costOf(item). A material with no cost is charged the dearest unit cost
-- among the profession's materials (1 when none has one), so recipes with and
-- without known costs still compare.
local function craftCosts(recipes, costOf)
  local unit, how, dearest = {}, {}, 0
  local function unitOf(item)
    if unit[item] == nil then
      local c, known
      if costOf then c, known = costOf(item) end
      unit[item], how[item] = c or false, known
      if c and c > dearest then dearest = c end
    end
    return unit[item]
  end
  local function howOf(item)
    unitOf(item)
    return how[item]
  end
  for i = 1, #recipes do
    local mats = recipes[i].mats or {}
    for m = 1, #mats, 2 do unitOf(mats[m]) end
  end
  local cache, resort = {}, {}
  -- returns the cost of one craft, and whether the recipe is a last resort
  return function(recipe)
    local cost = cache[recipe.spell]
    if cost == nil then
      cost = 0
      local mats = recipe.mats or {}
      local unknown = dearest > 0 and dearest or 1
      for m = 1, #mats, 2 do
        -- an awkward material's estimate means little: charge it like one with no cost at all
        local unit = unitOf(mats[m])
        if not unit or awkward(mats[m], recipe.skillLine, howOf) then unit = unknown end
        cost = cost + (mats[m + 1] or 1) * unit
      end
      local kinds, lastResort = kindsOf(recipe, howOf)
      cost = cost * (1 + EXTRA_KIND * math.max(0, kinds - 1))
      if lastResort then cost = cost * LAST_RESORT end
      cache[recipe.spell], resort[recipe.spell] = cost, lastResort
    end
    return cost, resort[recipe.spell]
  end
end

-- The recipes that may be crafted for skill at s: an override when one is
-- set and still gives skill, else every orange or yellow candidate.
local function usableAt(skillLine, s, known, recipes)
  local over = overrideAt(skillLine, s)
  if over then
    local r = ns.Recipes.Get(over)
    if r and ns.Recipes.Chance(r, s) > 0 then return { r } end
  end
  local list = {}
  for i = 1, #recipes do
    local r = recipes[i]
    local colour = ns.Recipes.Colour(r, s)
    if (colour == "orange" or colour == "yellow") and candidate(r, s, known) then
      list[#list + 1] = r
    end
  end
  return list
end

-- Is recipe r at `score` a better choice than `best` at `bestScore`? On an
-- exact tie: a known recipe first, then fewer kinds of material, then the lower id.
local function better(r, score, best, bestScore, known)
  if best == nil or score < bestScore - EPS then return true end
  if score > bestScore + EPS then return false end
  local rk, bk = (known and known[r.spell]) and true or false, (known and known[best.spell]) and true or false
  if rk ~= bk then return rk end
  local dn, bn = distinct(r), distinct(best)
  return dn < bn or (dn == bn and r.spell < best.spell)
end

-- Plan skill points from..stop-1. point[s] = { list = usable recipes, cost =
-- { [spell] = expected cost of one skill point with that recipe } }.
-- Returns { [s] = recipe } minimising the total expected cost plus a penalty
-- for every change of recipe.
local function plan(from, stop, point, known)
  local total, least, penalty = {}, {}, {}
  for s = stop - 1, from, -1 do
    local p, t = point[s], {}
    -- the cheapest craft that costs something sets the size of the penalty
    -- (free crafts would make changing recipe free too)
    local cheapest = HUGE
    for i = 1, #p.list do
      local c = p.cost[p.list[i].spell]
      if c > 0 and c < cheapest then cheapest = c end
    end
    if cheapest == HUGE then cheapest = penalty[s + 1] and penalty[s + 1] / SWITCH_POINTS or 0 end
    penalty[s] = SWITCH_POINTS * cheapest
    local nextTotal, nextLeast = total[s + 1], least[s + 1]
    local best, bestScore
    for i = 1, #p.list do
      local r = p.list[i]
      local rest = 0
      if nextTotal then
        rest = math.min(nextTotal[r.spell] or HUGE, nextLeast.score + penalty[s + 1])
      end
      local score = p.cost[r.spell] + rest
      t[r.spell] = score
      if better(r, score, best, bestScore, known) then best, bestScore = r, score end
    end
    total[s], least[s] = t, { recipe = best, score = bestScore }
  end

  local chosen, current = {}, nil
  for s = from, stop - 1 do
    local keep = current and total[s][current.spell]
    if not (keep and keep <= least[s].score + penalty[s] + EPS) then current = least[s].recipe end
    chosen[s] = current
  end

  -- Never come back to a recipe: when the plan leaves one for a short bargain
  -- and returns, it stays with the recipe through the gap instead (as long as
  -- the recipe still gives skill there). A few crafts cost more; the advice
  -- reads as one run. The exception is a gap of free skill: materials the
  -- next recipes need anyway (a tailor's bolts) get made when they give
  -- points for nothing, and the recipe is picked up again after.
  local last = {}
  for s = from, stop - 1 do
    local spell = chosen[s].spell
    local before = last[spell]
    if before and before < s - 1 then
      local fits, free = true, true
      for g = before + 1, s - 1 do
        if point[g].cost[spell] == nil then fits = false break end
        if point[g].cost[chosen[g].spell] > 0 then free = false end
      end
      if fits and not free then
        for g = before + 1, s - 1 do
          last[chosen[g].spell] = nil
          chosen[g] = chosen[s]
        end
      end
    end
    last[spell] = s
  end
  return chosen
end

-- Steps from skill `from` to `to`: { kind = "craft", from, to, spell, crafts,
-- unknown = true when the character does not know the recipe yet },
-- { kind = "rank", at, name }, and at most one closing { kind = "trainer", at }.
-- costOf(item) -> what one of a material costs (nil: not known), and how
-- that is known ("vendor", "auction", "crafted", "estimate"; may be nil).
function Path.Build(skillLine, from, to, known, costOf, max)
  local recipes = ns.Recipes.ForProfession(skillLine)
  local costFor = craftCosts(recipes, costOf)

  -- what can be crafted at each skill, up to the first skill where nothing can
  local point, stop = {}, to
  for s = from, to - 1 do
    local list = usableAt(skillLine, s, known, recipes)
    if #list == 0 then
      stop = s
      break
    end
    -- The expected cost of one skill point. Making a material the next
    -- recipes need anyway (bolts, for a tailor) costs nothing while every
    -- craft is certain to give a point: the skill comes free with work that
    -- has to be done. Once it is no longer certain, the extra crafts are paid
    -- for; and a material nothing needs for a long while yet is paid for too.
    -- A last-resort recipe is never free: its own materials are the problem.
    local cost = {}
    for i = 1, #list do
      local r = list[i]
      local chance = ns.Recipes.Chance(r, s)
      local one, lastResort = costFor(r)
      if chance >= 1 - EPS and not lastResort and makesAMaterialSoon(r, s, known) then
        cost[r.spell] = 0
      else
        cost[r.spell] = one / chance
      end
    end
    point[s] = { list = list, cost = cost }
  end
  local chosen = plan(from, stop, point, known)

  local steps, current, sum = {}, nil, 0
  local function close()
    if current then
      current.crafts = ceil(sum - EPS)
      steps[#steps + 1] = current
      current, sum = nil, 0
    end
  end
  for s = from, to - 1 do
    local name = rankAt(s, max)
    if name then
      close()
      steps[#steps + 1] = { kind = "rank", at = s, name = name }
    end
    local r = chosen[s]
    if not r then
      close()
      steps[#steps + 1] = { kind = "trainer", at = s }
      return steps
    end
    if current and current.spell ~= r.spell then close() end
    if not current then
      current = { kind = "craft", ["from"] = s, spell = r.spell }
      if not (known and known[r.spell]) then current.unknown = true end
    end
    current.to = s + 1
    sum = sum + 1 / ns.Recipes.Chance(r, s)
  end
  close()
  return steps
end

-- What the steps need in all, largest first. What an earlier step makes is
-- taken off what a later step needs (the bolts made first are the bolts the
-- robes use), so the list is what has to be brought in from outside.
function Path.Shopping(steps)
  local need, order, made = {}, {}, {}
  for _, step in ipairs(steps) do
    local r = step.kind == "craft" and ns.Recipes.Get(step.spell)
    if r and r.mats then
      for m = 1, #r.mats, 2 do
        local item = r.mats[m]
        local wanted = (r.mats[m + 1] or 1) * step.crafts
        local fromEarlier = math.min(made[item] or 0, wanted)
        if fromEarlier > 0 then made[item] = made[item] - fromEarlier end
        wanted = wanted - fromEarlier
        if wanted > 0 then
          if not need[item] then need[item] = 0; order[#order + 1] = item end
          need[item] = need[item] + wanted
        end
      end
    end
    if r and r.makes then
      made[r.makes] = (made[r.makes] or 0) + step.crafts * (r.makesCount or 1)
    end
  end
  local rows = {}
  for i, item in ipairs(order) do rows[i] = { item = item, need = need[item] } end
  table.sort(rows, function(a, b)
    if a.need ~= b.need then return a.need > b.need end
    return a.item > b.item
  end)
  return rows
end
