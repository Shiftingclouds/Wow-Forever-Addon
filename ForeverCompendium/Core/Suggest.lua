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
  return professionName(p) .. " " .. p.skill .. " \194\183 " .. tail
end

local function shortCount(recipe)
  local n = 0
  local rows = ns.Counts.Missing(recipe, 1)
  for i = 1, #rows do
    if rows[i].short > 0 then n = n + 1 end
  end
  return n
end

function Suggest.For(state)
  local out, seen = {}, {}
  local function add(page, id, text)
    local key = page .. ":" .. tostring(id)
    if seen[key] or #out >= MAX then return end
    seen[key] = true
    out[#out + 1] = { page = page, id = id, title = text }
  end
  local profs = state.professions or {}

  if state.openProfession then
    for _, p in ipairs(profs) do
      if p.skillLine == state.openProfession then
        add("profession", p.skillLine, title(p, "next steps"))
      end
    end
  end

  local pinned = state.pinned and ns.Recipes.Get(state.pinned)
  if pinned then
    local n = shortCount(pinned)
    if n > 0 then
      add("recipe", pinned.spell, pinned.name .. " \194\183 " .. n .. (n == 1 and " material short" or " materials short"))
    end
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

local function knownMap(map)
  local data = ns.Data
  return map ~= nil and data and data.maps and data.maps[map] ~= nil
end

-- Entries { key, text, page|nil, id|nil }; text is the whole entry as one line.
-- The place links to the zone page outside instances when the pack knows the
-- map. The need entry also carries item, count and source (the record from
-- Sources.For) so the strip can draw the item and source names as links.
function Suggest.Strip(state)
  local out = {}
  local z = state.zone or {}
  local place, map
  if z.inInstance then
    place = z.instanceName
  elseif z.name and z.name ~= "" then
    place = z.name
    if z.subzone and z.subzone ~= "" then place = place .. " \194\183 " .. z.subzone end
    if knownMap(z.map) then map = z.map end
  end
  if place and place ~= "" then
    out[#out + 1] = { key = "place", text = place, page = map and "zone" or nil, id = map }
  end
  out[#out + 1] = { key = "level", text = "Level " .. (state.level or 0) }
  for _, p in ipairs(state.professions or {}) do
    out[#out + 1] = { key = "prof", text = professionName(p) .. " " .. p.skill, page = "profession", id = p.skillLine }
  end
  if state.quest and state.quest ~= "" then
    out[#out + 1] = { key = "quest", text = "On: " .. state.quest }
  end
  local pinned = state.pinned and ns.Recipes.Get(state.pinned)
  if pinned then
    for _, row in ipairs(ns.Counts.Missing(pinned, 1)) do
      if row.short > 0 then
        local text = "Need: " .. row.short .. " " .. ns.Recipes.ItemName(row.item)
        local source = ns.Sources.For(row.item, state.zone, state.faction)[1]
        if source and source.text then text = text .. " \194\183 " .. source.text end
        out[#out + 1] = { key = "need", text = text, page = "recipe", id = pinned.spell,
          item = row.item, count = row.short, source = source }
        break
      end
    end
  end
  return out
end
