local ADDON, ns = ...

-- The profession levelling path and its shopping list. Game-free: reads
-- ns.Data at call time and never raises when it is missing.
local Path = {}
ns.Path = Path

local ceil = math.ceil
local EPS = 1e-9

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

-- The recipe to craft at skill s, or nil when nothing learnable is useful.
-- recipes: the profession's recipe records (fetched once per Build).
local function pick(skillLine, s, known, costOf, recipes)
  local over = overrideAt(skillLine, s)
  if over then
    local r = ns.Recipes.Get(over)
    if r and ns.Recipes.Chance(r, s) > 0 then return r end
  end

  -- A material with no cost is charged the dearest unit cost among the
  -- candidates' materials (1 when none is priced), so priced and unpriced compare.
  local candidates, dearest, unit = {}, 0, {}
  for i = 1, #recipes do
    local r = recipes[i]
    local colour = ns.Recipes.Colour(r, s)
    if (colour == "orange" or colour == "yellow") and candidate(r, s, known) then
      candidates[#candidates + 1] = r
      local mats = r.mats or {}
      for m = 1, #mats, 2 do
        local item = mats[m]
        if unit[item] == nil then
          local c = costOf and costOf(item)
          unit[item] = c or false
          if c and c > dearest then dearest = c end
        end
      end
    end
  end
  if dearest == 0 then dearest = 1 end

  local isKnown = function(r) return (known and known[r.spell]) and true or false end
  local best, bestScore
  for i = 1, #candidates do
    local r = candidates[i]
    local mats, cost = r.mats or {}, 0
    for m = 1, #mats, 2 do
      cost = cost + (mats[m + 1] or 1) * (unit[mats[m]] or dearest)
    end
    local score = cost / ns.Recipes.Chance(r, s)
    local better = best == nil or score < bestScore - EPS
    if not better and score <= bestScore + EPS then
      -- exact tie: a known recipe first, then fewer kinds of material, then the lower id
      local rk, bk = isKnown(r), isKnown(best)
      if rk ~= bk then
        better = rk
      else
        local dn, bn = distinct(r), distinct(best)
        better = dn < bn or (dn == bn and r.spell < best.spell)
      end
    end
    if better then best, bestScore = r, score end
  end
  return best
end

-- Steps from skill `from` to `to`: { kind = "craft", from, to, spell, crafts,
-- unknown = true when the character does not know the recipe yet },
-- { kind = "rank", at, name }, and at most one closing { kind = "trainer", at }.
function Path.Build(skillLine, from, to, known, costOf, max)
  local recipes = ns.Recipes.ForProfession(skillLine)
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
    local r = pick(skillLine, s, known, costOf, recipes)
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

function Path.Shopping(steps)
  local need, order = {}, {}
  for _, step in ipairs(steps) do
    local r = step.kind == "craft" and ns.Recipes.Get(step.spell)
    if r and r.mats then
      for m = 1, #r.mats, 2 do
        local item = r.mats[m]
        if not need[item] then need[item] = 0; order[#order + 1] = item end
        need[item] = need[item] + (r.mats[m + 1] or 1) * step.crafts
      end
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
