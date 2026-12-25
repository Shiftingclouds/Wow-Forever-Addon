local ADDON, ns = ...

-- Can this character farm it? Asked for by the owner on 2026-12-02: easily,
-- with effort, or near impossible without a group. Judged by the level of the
-- creatures (and whether they are elite), and for what is gathered by the skill
-- it asks for and the level of its zones. Game-free: reads ns.Data at call time.
local Reach = {}
ns.Reach = Reach

local DOT = " \194\183 "
local EASY, EFFORT, GROUP, SKILL = "easy", "effort", "group", "skill"
local ORDER = { easy = 1, effort = 2, group = 3, skill = 4 }
local WORDS = { easy = "easy", effort = "with effort", group = "not alone" }
Reach.WORDS = WORDS
Reach.TITLES = { easy = "Easy: ", effort = "With effort: ", group = "Near impossible without a group: ",
  skill = "Needs a gathering skill: " }

local ABOVE = 3                         -- an ordinary creature this many levels above can be managed
local ELITE_EASY, ELITE_EFFORT = 10, 5  -- how far below the character an elite has to be
local BOSS_MORE = 10                    -- and a boss so much further
local ELITE, RARE_ELITE, BOSS = 1, 2, 3
local MINING, HERBS, SKINNING, FISHING = 186, 182, 393, 356
local RARELY = 10                       -- a source this many times worse than the best is no way to farm
local WORTH = 20                        -- per cent a creature must give of what is gathered or skinned

local function levelOf(state)
  local level = state and state.level
  return type(level) == "number" and level > 0 and level or nil
end

local function skillOf(state, line)
  for _, p in ipairs(state and state.professions or {}) do
    if p.skillLine == line then return p.skill or 0 end
  end
  return 0
end

-- The grade of a creature of this level for a character of level `mine`; nil
-- when either is not known.
function Reach.Creature(level, rank, mine)
  if not level or not mine or mine <= 0 then return nil end
  if rank == ELITE or rank == RARE_ELITE or rank == BOSS then
    local below = mine - level - (rank == BOSS and BOSS_MORE or 0)
    return below >= ELITE_EASY and EASY or below >= ELITE_EFFORT and EFFORT or GROUP
  end
  return level <= mine and EASY or level <= mine + ABOVE and EFFORT or GROUP
end

local function creatureLevel(npc) return npc and (npc.max or npc.min) end

-- "needs Mining 65", or nil when the character has it.
local function lacks(state, line, skill)
  if skillOf(state, line) >= math.max(1, skill) then return nil end
  local p = ns.Data.professions and ns.Data.professions[line]
  return "needs " .. (p and p.name or "a skill") .. " " .. math.max(1, skill)
end

-- The skill that skins a creature of this level: the other way round of the rule
-- on the Skinning page (10 + skill / 10 below 100, skill / 5 from there).
local function skinSkill(level)
  if level <= 10 then return 1 end
  return level < 20 and (level - 10) * 10 or level * 5
end

local function creature(npc, state, skin)
  local level = creatureLevel(npc)
  local short = skin and level and lacks(state, SKINNING, skinSkill(level))
  if short then return SKILL, short end
  return Reach.Creature(level, npc and npc.rank, levelOf(state))
end

-- The skill line and skill of a node by its name, looked up once per pack.
local nodesFor, nodes
local function nodeSkill(name)
  if nodesFor ~= ns.Data then
    nodesFor, nodes = ns.Data, {}
    for _, line in ipairs({ MINING, HERBS }) do
      for _, n in ipairs(ns.Data.gather and ns.Data.gather[line] or {}) do nodes[n.name] = { line, n.skill or 1 } end
    end
  end
  return nodes[name]
end

-- The grade of the easiest of these zones, by the level each begins at.
local function zones(maps, mine)
  local best
  for _, map in ipairs(maps) do
    local rec = ns.Data.maps and ns.Data.maps[map]
    local grade = Reach.Creature(rec and rec.low, nil, mine)
    if grade and (not best or ORDER[grade] < ORDER[best]) then best = grade end
  end
  return best
end

-- What a node of this name asks for, standing in these zones: grade, and what is lacking.
function Reach.Node(name, maps, state)
  local need = nodeSkill(name)
  local short = need and lacks(state, need[1], need[2])
  if short then return SKILL, short end
  return zones(maps or {}, levelOf(state))
end

-- A source of ns.Sources.For in words: "level 7-8 · easy", "needs Mining 65"; nil when there is nothing to say.
function Reach.Source(source, state)
  local data = ns.Data
  if source.kind == "drop" or source.kind == "skin" then
    local npc = data.npcs and data.npcs[source.npc]
    local low, high = npc and npc.min, creatureLevel(npc)
    if not high then return nil end
    local text = "level " .. (low and low < high and (low .. "-") or "") .. high
      .. ((npc.rank == BOSS and " boss") or ((npc.rank == ELITE or npc.rank == RARE_ELITE) and " elite") or "")
    local grade, short = creature(npc, state, source.kind == "skin")
    if source.closed then return text end
    if grade then text = text .. DOT .. (short or WORDS[grade]) end
    return text, grade
  elseif source.kind == "gather" and source.obj then
    local obj = data.objs and data.objs[source.obj]
    local grade, short = Reach.Node(obj and obj.name, source.maps, state)
    return grade and (short or WORDS[grade]), grade
  elseif source.kind == "world" then
    local grade = Reach.Creature(source.level, nil, levelOf(state))
    return grade and WORDS[grade], grade
  end
  return nil
end

-- The same for a farm site (ns.Data.farms): grade, and what is lacking when that is a skill.
local GATHERS = { herb = HERBS, ore = MINING, skin = SKINNING, fish = FISHING }
function Reach.Site(site, state)
  local data, line = ns.Data, GATHERS[site.kind]
  local npc = site.npc and data.npcs and data.npcs[site.npc]
  local level = creatureLevel(npc)
  if line then
    local short = lacks(state, line, site.skill or (site.kind == "skin" and level and skinSkill(level)) or 1)
    if short then return SKILL, short end
  end
  if npc then return Reach.Creature(level, npc.rank, levelOf(state)) end
  return zones({ site.map }, levelOf(state))
end

Reach.Order = ORDER

-- The grade of the easiest way to farm an item that is worth the time, and what is
-- lacking when that is a skill; nil when it is not farmed or the level is not known.
function Reach.Item(itemID, state)
  local data = ns.Data
  local src = data and data.sources and data.sources[itemID]
  if not src or not levelOf(state) then return nil, nil end
  local best, lack
  local function offer(grade, short)
    if grade and (not best or ORDER[grade] < ORDER[best]) then best, lack = grade, short end
  end
  local function creatures(rows, skin, least)
    local top = 0
    for _, row in ipairs(rows) do top = math.max(top, row.pct or 0) end
    for _, row in ipairs(rows) do
      local npc, pct = data.npcs and data.npcs[row.npc], row.pct or 0
      if npc and not npc.closed and not npc.event and (skin or not npc.side or npc.side ~= state.faction)
        and pct * RARELY >= top and pct >= least then offer(creature(npc, state, skin)) end
    end
  end
  local node = src.nodes and src.nodes[1]
  if node then
    local maps, obj = {}, data.objs and data.objs[node.obj]
    for i, z in ipairs(src.zones or {}) do maps[i] = z.map end
    offer(Reach.Node(obj and obj.name, maps, state))
  end
  if src.skins then creatures(src.skins, true, 0) end
  if src.drops then creatures(src.drops, false, (node or src.skins) and WORTH or 0) end
  if src.world and not best then offer(Reach.Creature(src.world, nil, levelOf(state))) end
  return best, lack
end

-- The materials of a profession -------------------------------------------------------------------

local AHEAD = 75      -- recipes up to one rank above the present one
local DEPTH = 4       -- materials made of materials
local cache, cacheData = {}, nil

local function raw(item, seen, depth)
  if seen[item] or depth > DEPTH then return end
  seen[item] = true
  local src = ns.Data.sources and ns.Data.sources[item]
  if src and (src.nodes or src.skins) then return end
  for _, r in ipairs(ns.Recipes.Making(item)) do
    if not (r.name or ""):find("^Transmute") then
      seen[item] = nil
      for i = 1, #(r.mats or {}), 2 do raw(r.mats[i], seen, depth + 1) end
      return
    end
  end
end

-- item -> how many of the profession's recipes, up to one rank ahead, ask for it.
local function materials(line, top)
  local uses = {}
  if line == HERBS then return uses end   -- its page lists the herbs themselves
  if line == SKINNING then
    for item, src in pairs(ns.Data.sources or {}) do
      if src.skins then uses[item] = #src.skins end
    end
    return uses
  end
  for _, r in ipairs(ns.Recipes.ForProfession(line)) do
    if r.learn and r.learn <= top then
      local seen = {}
      for i = 1, #(r.mats or {}), 2 do raw(r.mats[i], seen, 1) end
      for item in pairs(seen) do uses[item] = (uses[item] or 0) + 1 end
    end
  end
  return uses
end

-- Groups { grade, items = { ids, most used first } }, easiest first; what a vendor always sells is
-- left out, and so is what nobody can farm. Remembered until the level or a skill changes.
function Reach.Materials(line, state)
  if not ns.Data or not levelOf(state) then return {} end
  if cacheData ~= ns.Data then cache, cacheData = {}, ns.Data end
  local top, key = 0, { state.level, state.faction or "" }
  for _, p in ipairs(state.professions or {}) do
    if p.skillLine == line then top = (p.max or p.skill or 0) + AHEAD end
    key[#key + 1] = p.skillLine .. ":" .. (p.skill or 0) .. ":" .. (p.max or 0)
  end
  key = table.concat(key, "|")
  if cache[line] and cache[line].key == key then return cache[line].groups end
  local by, groups = {}, {}
  local uses = materials(line, top)
  for item in pairs(uses) do
    local src = ns.Data.sources and ns.Data.sources[item]
    local grade = src and not src.vendors and Reach.Item(item, state)
    if grade then
      by[grade] = by[grade] or {}
      table.insert(by[grade], item)
    end
  end
  for _, grade in ipairs({ EASY, EFFORT, GROUP, SKILL }) do
    if by[grade] then
      table.sort(by[grade], function(a, b)
        if uses[a] ~= uses[b] then return uses[a] > uses[b] end
        return a < b
      end)
      groups[#groups + 1] = { grade = grade, items = by[grade] }
    end
  end
  cache[line] = { key = key, groups = groups }
  return groups
end
