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

-- The ranks of a profession and the skill each one stops at, for a pack that
-- does not record them (its `ranks` table); the pages label these "from
-- Classic, not rechecked".
local CLASSIC_RANKS = {
  { name = "Apprentice", cap = 75 },
  { name = "Journeyman", cap = 150, how = "trainer" },
  { name = "Expert", cap = 225, how = "trainer" },
  { name = "Artisan", cap = 300, how = "trainer" },
}
-- First Aid, Cooking and Fishing: no trainer teaches more than Journeyman, so
-- without the pack's word nothing is said about where the later ranks come from.
local JOURNEYMAN_ONLY = { [129] = true, [185] = true, [356] = true }
local CLASSIC_RANKS_NO_TRAINER = {
  CLASSIC_RANKS[1], CLASSIC_RANKS[2], { name = "Expert", cap = 225 }, { name = "Artisan", cap = 300 },
}

-- The rank that lifts a skill cap of `cap`: its record (name, cap, and as far
-- as the pack knows: from, level, cost, how, item, quest, trainers, vendors),
-- and true when it is only known from Classic. Nil when there is none.
function Path.RankAfter(skillLine, cap)
  local data = ns.Data
  local list = data and data.ranks and data.ranks[skillLine]
  local classic = not (list and #list > 0)
  if classic then list = JOURNEYMAN_ONLY[skillLine] and CLASSIC_RANKS_NO_TRAINER or CLASSIC_RANKS end
  for i = 2, #list do
    if (list[i - 1].cap or CLASSIC_RANKS[i - 1] and CLASSIC_RANKS[i - 1].cap) == cap then
      return list[i], classic
    end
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

-- Recipes the game lets a player make once in hours or days: the transmutes
-- and Mooncloth. The pack carries each recipe's `cooldown`; this list is for a
-- pack that does not. Times in the game's SpellCooldowns table for build
-- 1.60.1.71542: one hour (11479, 11480) to four days (18560).
local SLOW = { [11479] = true, [11480] = true, [17187] = true, [17559] = true, [17560] = true,
  [17561] = true, [17562] = true, [17563] = true, [17564] = true, [17565] = true, [17566] = true,
  [18560] = true, [1317279] = true }

-- Who the path is for: the recipes they know, their side ("A", "H" or nil),
-- and what was worked out about each recipe so far.
local function character(known, faction)
  return { known = known or {}, faction = faction, open = {}, taught = {}, specs = {} }
end

-- Can the recipe be made only once in hours?
local function slow(recipe)
  return recipe.cooldown ~= nil or SLOW[recipe.spell] == true
end

local function worksFor(recipe, who)
  -- no skill in it for anyone, or one craft and then a wait of hours
  if recipe.noSkill or slow(recipe) then return false end
  if who.known[recipe.spell] then return true end
  if recipe.unlisted then return false end   -- nobody can learn it today
  if recipe.side and who.faction and recipe.side ~= who.faction then return false end
  local spec = recipe.spec
  if spec then   -- only a Weaponsmith, say, is taught it
    if who.specs[spec] == nil then who.specs[spec] = ns.State.Knows(spec) end
    return who.specs[spec]
  end
  return true
end

-- Could the recipe be a levelling step for this character at some skill:
-- one they know, or could learn, that can be made again and again for skill?
local function open(recipe, who)
  local answer = who.open[recipe.spell]
  if answer == nil then
    answer = worksFor(recipe, who)
    who.open[recipe.spell] = answer
  end
  return answer
end

-- Does this trainer teach one of the profession's ranks?
local function teachesRank(npc, skillLine)
  local data = ns.Data
  local ranks = data and data.ranks and data.ranks[skillLine]
  for i = 1, ranks and #ranks or 0 do
    if has(ranks[i].trainers, npc) then return true end
  end
  return false
end

-- Is there a trainer among these whom the character visits anyway: one who serves
-- their side, asks for no standing, and is not inside a dungeon or raid? The
-- dungeon is no hindrance when the rank itself is taught there (Annora in Uldaman).
local function onTheWay(recipe, who)
  local ids = recipe.trainers
  if ids == nil or #ids == 0 then return true end
  local data = ns.Data
  local npcs = data and data.npcs or {}
  for i = 1, #ids do
    local npc = npcs[ids[i]] or {}
    local outside = not npc.dungeon or (npc.spots ~= nil and #npc.spots > 0)
    if not (npc.side and who.faction and npc.side ~= who.faction) and not npc.closed and not npc.needs
        and (outside or teachesRank(ids[i], recipe.skillLine)) then
      return true
    end
  end
  return false
end

-- Learned with the profession, or taught by a trainer on the way.
local function taught(recipe, who)
  local answer = who.taught[recipe.spell]
  if answer == nil then
    answer = has(recipe.how, "auto") or (has(recipe.how, "trainer") and onTheWay(recipe, who))
    who.taught[recipe.spell] = answer
  end
  return answer
end

-- A recipe may be on the path at skill s when the character knows it, or when
-- it can be had without leaving the trainer: learned with the profession or
-- taught by a trainer, at a learn skill of s or less. Drops, vendors, quests
-- and recipes with no way of learning recorded count only when known.
local function candidate(recipe, s, who)
  if not open(recipe, who) then return false end
  if who.known[recipe.spell] then return true end
  if recipe.learn == nil or recipe.learn > s then return false end
  return taught(recipe, who)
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
local function makesAMaterialSoon(recipe, s, who)
  if recipe.makes == nil then return false end
  local users = ns.Recipes.UsedIn(recipe.makes)
  for i = 1, #users do
    local user = users[i]
    if user.skillLine == recipe.skillLine and user.spell ~= recipe.spell and candidate(user, s + SOON, who) then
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

-- Does one of these creatures (rows of the pack's `drops` or `skins`) stand
-- somewhere open to players?
local function anyOpen(rows)
  local npcs = ns.Data.npcs or {}
  for i = 1, rows and #rows or 0 do
    local npc = npcs[rows[i].npc]
    if not (npc and npc.closed) then return true end
  end
  return false
end

-- Is the item gathered from the world (skinned, or from a node)? Then it is
-- a raw material, whoever else can also make it.
local function gathered(item)
  local data = ns.Data
  local src = data and data.sources and data.sources[item]
  return src ~= nil and (anyOpen(src.skins) or (src.nodes ~= nil and #src.nodes > 0))
end

-- Does the data record any way of getting the item from the world?
local function hasSource(item)
  local data = ns.Data
  local src = data and data.sources and data.sources[item]
  return src ~= nil and (anyOpen(src.drops) or src.world ~= nil or gathered(item))
end

-- Who makes a material: "own" (this recipe's profession), "gather" (a
-- gathering profession: smelted bars), "other" (another crafting profession),
-- or nil when nobody makes it.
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
-- from a fish the data has no source for) or can be used only once in hours
-- or days (Mooncloth: 88 of them for 22 robes take a year).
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
      local clean = not slow(makers[i])
      local mats = clean and makers[i].mats or {}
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
local function usableAt(skillLine, s, who, recipes)
  local over = overrideAt(skillLine, s)
  if over then
    local r = ns.Recipes.Get(over)
    if r and open(r, who) and ns.Recipes.Chance(r, s) > 0 then return { r } end
  end
  local list = {}
  for i = 1, #recipes do
    local r = recipes[i]
    local colour = ns.Recipes.Colour(r, s)
    if (colour == "orange" or colour == "yellow") and candidate(r, s, who) then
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
-- for every change of recipe. hand: the recipe the character is on already (or
-- nil), so leaving it at `from` counts as a change like any other.
local function plan(from, stop, point, known, hand)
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

  local chosen, current = {}, hand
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
  if hand then last[hand.spell] = from - 1 end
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

-- Can the recipe item be bought for gold from a vendor who serves this side?
local function onSale(recipe, who)
  if recipe.favor or recipe.rep then return false end
  local data = ns.Data
  local item = recipe.recipeItems and recipe.recipeItems[1]
  local src = item and data and data.sources and data.sources[item]
  local ids = {}
  for i = 1, src and src.vendors and #src.vendors or 0 do ids[i] = src.vendors[i].npc end
  local seller = ns.Sources.Nearest(ids, nil, who.faction)
  local rec = seller and data.npcs and data.npcs[seller]
  return seller ~= nil and not (rec and (rec.closed or rec.needs))
end

-- Is a raid that is not open yet the only place where the recipe item is to be had?
local function shutAway(recipe, who)
  local item = recipe.recipeItems and recipe.recipeItems[1]
  local ways, shut = ns.Sources.For(item, nil, who.faction), false
  for i = 1, #ways do
    if ways[i].closed then shut = true elseif ways[i].kind ~= "note" then return false end
  end
  return shut
end

-- Does a trainer inside a dungeon teach it to this character?
local function taughtInside(recipe, who)
  local npc = ns.Sources.Nearest(recipe.trainers, nil, who.faction)
  local rec = npc and ns.Data.npcs and ns.Data.npcs[npc]
  return rec ~= nil and rec.dungeon ~= nil and not (rec.closed or rec.needs)
end

-- How hard a recipe that is not taught on the way is to get: 1 a vendor has
-- it, 2 a quest, a reputation or a vendor the pack cannot name, 3 luck (a
-- drop, a chest) or a trainer inside a dungeon. Nil when no such way of getting
-- it is recorded, or only one through a raid that is not open yet.
local function effort(recipe, who)
  local how, luck = recipe.how or {}, nil
  local shut = shutAway(recipe, who)
  if has(how, "vendor") and not shut then return onSale(recipe, who) and 1 or 2 end
  if has(how, "quest") then return 2 end
  if has(how, "trainer") and taughtInside(recipe, who) then return 3 end
  if shut then return nil end
  for i = 1, #how do
    if how[i] ~= "trainer" and how[i] ~= "auto" then luck = 3 end
  end
  return luck
end

-- The step a path ends on, at the first skill where the character neither
-- knows an orange or yellow recipe nor can be taught one. What the steps
-- before it told them to learn counts as known by then:
--   { kind = "learn", at, spell = the best recipe to get from a vendor, a quest
--     or a drop (nil: none recorded),
--     green = { spell, chance } the best recipe they know that may still give skill,
--     teach = { spell, chance } the best green one a trainer would teach them,
--     later = { spell, learn } the next recipe a trainer has, when spell is nil }
--   { kind = "trainer", at, spell, chance } when all there is to do is to
--     learn that green recipe from a trainer.
local function ending(s, who, recipes, costFor, steps)
  local learned = {}
  for i = 1, #steps do
    if steps[i].spell then learned[steps[i].spell] = true end
  end
  local best, bestEffort, bestScore, green, greenScore, teach, teachScore, later
  for i = 1, #recipes do
    local r = recipes[i]
    if open(r, who) then
      local chance = ns.Recipes.Chance(r, s)
      local cost, lastResort = costFor(r)
      local score = chance > 0 and cost / chance or HUGE
      if who.known[r.spell] or learned[r.spell] then
        if chance > 0 and better(r, score, green, greenScore) then green, greenScore = r, score end
      elseif r.learn and r.learn > s then
        if (later == nil or r.learn < later.learn) and ns.Recipes.Chance(r, r.learn) > 0 and taught(r, who) then
          later = r
        end
      elseif r.learn and chance > 0 then
        if taught(r, who) then
          if better(r, score, teach, teachScore) then teach, teachScore = r, score end
        elseif s < r.green then
          -- learning one more recipe is worth it for a stretch of skill, so
          -- it is judged like a change of recipe spread over that stretch
          local hard = effort(r, who)
          if hard and lastResort then hard = hard + LAST_RESORT end
          score = score * (1 + SWITCH_POINTS / (r.green - s))
          if hard and (best == nil or hard < bestEffort
              or (hard == bestEffort and better(r, score, best, bestScore))) then
            best, bestEffort, bestScore = r, hard, score
          end
        end
      end
    end
  end
  local function option(r) return r and { spell = r.spell, chance = ns.Recipes.Chance(r, s) } or nil end
  if best == nil and green == nil and teach then
    return { kind = "trainer", at = s, spell = teach.spell, chance = ns.Recipes.Chance(teach, s) }
  end
  return { kind = "learn", at = s, spell = best and best.spell, green = option(green), teach = option(teach),
    later = best == nil and later and { spell = later.spell, learn = later.learn } or nil }
end

-- Steps from skill `from` to `to`: { kind = "craft", from, to, spell, crafts,
-- unknown = true at the first step of a recipe the character does not know yet },
-- { kind = "rank", at, name, rank = its record, classic = true when only
-- Classic says so }, and at most one closing step (see `ending`).
-- costOf(item) -> what one of a material costs (nil: not known), and how
-- that is known ("vendor", "auction", "crafted", "estimate"; may be nil).
-- hand: the spell of the recipe the character was told to make and is still
-- on, or nil. The path stays with it unless another is clearly worth it, so
-- the advice does not change halfway through a batch.
-- faction: "A", "H" or nil; recipes and trainers of the other side are left out.
function Path.Build(skillLine, from, to, known, costOf, max, hand, faction)
  local recipes = ns.Recipes.ForProfession(skillLine)
  local costFor = craftCosts(recipes, costOf)
  local who = character(known, faction)

  -- what can be crafted at each skill, up to the first skill where nothing can
  local point, stop = {}, to
  for s = from, to - 1 do
    local list = usableAt(skillLine, s, who, recipes)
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
      if chance >= 1 - EPS and not lastResort and makesAMaterialSoon(r, s, who) then
        cost[r.spell] = 0
      else
        cost[r.spell] = one / chance
      end
    end
    point[s] = { list = list, cost = cost }
  end
  local chosen = plan(from, stop, point, known, hand and ns.Recipes.Get(hand))

  local steps, current, sum = {}, nil, 0
  local told = {}   -- recipes an earlier step says to learn: known from there on
  local function close()
    if current then
      current.crafts = ceil(sum - EPS)
      steps[#steps + 1] = current
      current, sum = nil, 0
    end
  end
  for s = from, to - 1 do
    if max == nil or s >= max then
      local rank, classic = Path.RankAfter(skillLine, s)
      if rank then
        close()
        steps[#steps + 1] = { kind = "rank", at = s, name = rank.name, rank = rank, classic = classic or nil }
      end
    end
    local r = chosen[s]
    if not r then
      close()
      steps[#steps + 1] = ending(s, who, recipes, costFor, steps)
      return steps
    end
    if current and current.spell ~= r.spell then close() end
    if not current then
      current = { kind = "craft", ["from"] = s, spell = r.spell }
      if not (known and known[r.spell]) and not told[r.spell] then
        current.unknown, told[r.spell] = true, true
      end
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
