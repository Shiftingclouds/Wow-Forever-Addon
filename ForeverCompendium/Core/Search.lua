local ADDON, ns = ...

-- Name search over recipes, items and professions. Game-free; never raises
-- when ns.Data is missing.
local Search = {}
ns.Search = Search

local KIND_ORDER = { profession = 1, recipe = 2, item = 3 }

local function collect(tbl, kind, needle, found)
  if not tbl then return end
  for id, rec in pairs(tbl) do
    local name = type(rec) == "table" and rec.name
    if type(name) == "string" then
      local lower = name:lower()
      if lower:find(needle, 1, true) then
        found[#found + 1] = {
          kind = kind, id = id, name = name, lower = lower,
          starts = lower:sub(1, #needle) == needle and 0 or 1,
        }
      end
    end
  end
end

local function before(a, b)
  if a.starts ~= b.starts then return a.starts < b.starts end
  if a.lower ~= b.lower then return a.lower < b.lower end
  if a.kind ~= b.kind then return KIND_ORDER[a.kind] < KIND_ORDER[b.kind] end
  return a.id < b.id
end

function Search.Find(text, limit)
  local data = ns.Data
  if not data or type(text) ~= "string" or #text < 2 then return {} end
  limit = limit or 30
  local needle = text:lower()
  local found = {}
  collect(data.recipes, "recipe", needle, found)
  collect(data.items, "item", needle, found)
  collect(data.professions, "profession", needle, found)
  table.sort(found, before)
  local out = {}
  for i = 1, math.min(#found, limit) do
    local f = found[i]
    out[i] = { kind = f.kind, id = f.id, name = f.name }
  end
  return out
end
