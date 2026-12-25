local ADDON, ns = ...

-- The suggested row and the "You are here" strip. Game-free: takes the
-- State.Get() table and reads ns.Data at call time; both survive a missing pack.
local Suggest = {}
ns.Suggest = Suggest

local MAX = 3

local function isGathering(skillLine)
  local data = ns.Data
  local p = data and data.professions and data.professions[skillLine]
  return p ~= nil and p.kind == "gather"
end

-- The game's name for the profession, else the pack's.
local function professionName(p)
  if p.name and p.name ~= "" then return p.name end
  local data = ns.Data
  local rec = data and data.professions and data.professions[p.skillLine]
  return (rec and rec.name) or ("Profession " .. tostring(p.skillLine))
end

local function title(p, tail)
  local short = professionName(p) .. " " .. p.skill
  return short .. " \194\183 " .. tail, short
end

-- The home page and footer agree about which material to get next.
-- What of `count` missing pieces lies in the bank, or else with another character:
-- "Take 2 from your bank. You'll still need 3 more."; nil when nothing does.
function Suggest.Stock(count, bank, alts)
  if bank <= 0 and alts <= 0 then return nil end
  local owned = math.min(count, bank > 0 and bank or alts)
  local text = bank > 0 and ("Take " .. owned .. " from your bank.")
    or ("Check your other characters for " .. owned .. ".")
  if owned < count then text = text .. " You'll still need " .. (count - owned) .. " more." end
  return text
end

-- Prefer stock the player already owns. Only bags count as ready.
function Suggest.Plan(state)
  local r = state.pinned and ns.Recipes.Get(state.pinned)
  if not r then return nil end
  local crafts = ns.Recipes.BatchSize(state.pinnedCrafts)
  local plan = { spell = r.spell, name = r.name, makes = r.makes, crafts = crafts,
    skillLine = r.skillLine, known = ns.State.Knows(r.spell), ready = 0, total = 0 }
  local mats = r.mats or {}
  local best = 0
  for i = 1, #mats, 2 do
    local id, need = mats[i], (mats[i + 1] or 1) * crafts
    local stock = ns.Counts.Have(id)
    plan.total = plan.total + 1
    if stock.bags >= need then
      plan.ready = plan.ready + 1
    else
      local priority = stock.bank > 0 and 3 or (stock.alts > 0 and 2 or 1)
      if priority > best then
        best = priority
        plan.next = { item = id, count = need - stock.bags, bank = stock.bank, alts = stock.alts }
      end
    end
  end
  local n = plan.next
  if n then
    local text = Suggest.Stock(n.count, n.bank, n.alts)
    if text then
      n.source = { kind = "stock", text = text }
    else
      n.source = ns.Sources.For(n.item, state.zone, state.faction)[1]
    end
  end
  return plan
end

function Suggest.For(state)
  local out, seen = {}, {}
  local function add(page, id, text, short)
    local key = page .. ":" .. tostring(id)
    if seen[key] or #out >= MAX then return end
    seen[key] = true
    out[#out + 1] = { page = page, id = id, title = text, shortTitle = short }
  end
  local profs = state.professions or {}

  if state.openProfession then
    for _, p in ipairs(profs) do
      if p.skillLine == state.openProfession then
        add("profession", p.skillLine, title(p, "next steps"))
      end
    end
  end

  local plan = Suggest.Plan(state)
  if plan then
    local n = plan.total - plan.ready
    local status = n == 0 and "materials ready" or n .. (n == 1 and " material short" or " materials short")
    add("recipe", plan.spell, plan.name .. " \194\183 " .. status)
    out[#out].plan = plan
  end

  for _, p in ipairs(profs) do
    if not isGathering(p.skillLine) then
      add("profession", p.skillLine, title(p, "next steps"))
    end
  end
  for _, p in ipairs(profs) do
    if isGathering(p.skillLine) then
      add("profession", p.skillLine, title(p, "where to gather"))
    end
  end

  if #out == 0 then
    out[1] = { page = "crafting", title = "Browse all recipes" }
  end
  return out
end

-- What to do next in a profession, in a few words: the first step of the same
-- levelling path that the profession page and the helper show.
function Suggest.NextStep(skillLine, state)
  local steps = ns.ProfessionView.Steps(skillLine, state)
  if not steps then
    return isGathering(skillLine) and "See where to gather" or "See its recipes"
  end
  local step = steps[1]
  if not step then return "Nothing left to level" end
  if step.kind == "rank" then return "Learn " .. step.name end
  local r = step.spell and ns.Recipes.Get(step.spell)
  if not r then return isGathering(skillLine) and "See where to gather" or "No better recipe yet" end
  if step.kind == "craft" and not step.unknown then return "Make " .. step.crafts .. " " .. r.name end
  return "Learn " .. r.name
end

local function knownMap(map)
  local data = ns.Data
  return map ~= nil and data and data.maps and data.maps[map] ~= nil
end

-- Entries { key, text, page|nil, id|nil }; text is the whole entry as one line.
-- The place links to the zone page outside instances when the pack knows the
-- map. For the strip, which draws a picture, a name and a number: art (one of our
-- painted pictures), name and number, and short: the place without its subzone.
-- The need entry also carries item, count and source (the record from
-- Sources.For).
function Suggest.Strip(state)
  local out = {}
  local z = state.zone or {}
  local place, short, map
  if z.inInstance then
    place, short = z.instanceName, z.instanceName
  elseif z.name and z.name ~= "" then
    place, short = z.name, z.name
    if z.subzone and z.subzone ~= "" then place = place .. " \194\183 " .. z.subzone end
    if knownMap(z.map) then map = z.map end
  end
  if place and place ~= "" then
    out[#out + 1] = { key = "place", text = place, name = place, short = short,
      art = z.inInstance and "dungeons" or "zone", page = map and "zone" or nil, id = map }
  end
  out[#out + 1] = { key = "level", text = "Level " .. (state.level or 0), name = "Level", number = state.level or 0 }
  for _, p in ipairs(state.professions or {}) do
    out[#out + 1] = { key = "prof", text = professionName(p) .. " " .. p.skill, name = professionName(p),
      number = p.skill, page = "profession", id = p.skillLine }
  end
  if state.quest and state.quest ~= "" then
    out[#out + 1] = { key = "quest", text = "On: " .. state.quest, name = "On: " .. state.quest, art = "recipe" }
  end
  local plan = Suggest.Plan(state)
  if plan and plan.next then
    local step = plan.next
    local text = "Need: " .. step.count .. " " .. ns.Recipes.ItemName(step.item)
    if step.source and step.source.text then text = text .. " \194\183 " .. step.source.text end
    out[#out + 1] = { key = "need", text = text, name = "Need", number = step.count,
      page = "recipe", id = plan.spell, item = step.item, count = step.count, source = step.source }
  elseif plan then
    out[#out + 1] = { key = "ready", text = "Materials ready for " .. plan.name, name = "Materials ready",
      art = "pin", page = "recipe", id = plan.spell }
  end
  return out
end
