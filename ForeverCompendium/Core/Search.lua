local ADDON, ns = ...

-- Name search over recipes, items, professions, creatures, zones and dungeons.
-- Game-free; never raises when ns.Data is missing. The lowercased name list is
-- built once per data table; a search then only scans that list.
local Search = {}
ns.Search = Search
Search._builds = 0

local KIND_ORDER = { profession = 1, recipe = 2, item = 3, npc = 4, zone = 5, dungeon = 6 }

local function add(index, tbl, kind, needParent)
  if not tbl then return end
  for id, rec in pairs(tbl) do
    local name = type(rec) == "table" and rec.name
    if type(name) == "string" and (not needParent or rec.parent ~= nil) then
      index[#index + 1] = { kind = kind, id = id, name = name, lower = name:lower() }
    end
  end
end

local cachedFor, cachedIndex

local function indexOf(data)
  if cachedFor ~= data then
    local index = {}
    add(index, data.recipes, "recipe")
    add(index, data.items, "item")
    add(index, data.professions, "profession")
    add(index, data.npcs, "npc")
    add(index, data.maps, "zone", true)
    add(index, data.dungeons, "dungeon")
    cachedFor, cachedIndex = data, index
    Search._builds = Search._builds + 1
  end
  return cachedIndex
end

local function before(a, b)
  if a.starts ~= b.starts then return a.starts < b.starts end
  if a.lower ~= b.lower then return a.lower < b.lower end
  if a.kind ~= b.kind then return KIND_ORDER[a.kind] < KIND_ORDER[b.kind] end
  return a.id < b.id
end

function Search.Find(text, limit, kind)
  local data = ns.Data
  if not data or type(text) ~= "string" or #text < 2 then return {} end
  limit = limit or 30
  local needle = text:lower()
  local found = {}
  local index = indexOf(data)
  for i = 1, #index do
    local e = index[i]
    if (not kind or e.kind == kind) and e.lower:find(needle, 1, true) then
      found[#found + 1] = {
        kind = e.kind, id = e.id, name = e.name, lower = e.lower,
        starts = e.lower:sub(1, #needle) == needle and 0 or 1,
      }
    end
  end
  table.sort(found, before)
  local out = {}
  for i = 1, math.min(#found, limit) do
    local f = found[i]
    out[i] = { kind = f.kind, id = f.id, name = f.name }
  end
  return out
end
