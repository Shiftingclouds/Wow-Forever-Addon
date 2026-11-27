local ADDON, ns = ...

-- Wiki-style links: cuts a source's text into pieces so each name is a link,
-- and names the target of a link. Game-free; never raises when ns.Data is missing.
local Links = {}
ns.Links = Links

local NOT_RECORDED = "not recorded yet"

local function table_(name)
  local data = ns.Data
  return data and data[name] or nil
end

local function record(tableName, id)
  local t = table_(tableName)
  return id ~= nil and t and t[id] or nil
end

-- {text, page, id}: the display name of a link target.
function Links.To(page, id)
  local name
  if page == "recipe" then
    local r = ns.Recipes and ns.Recipes.Get(id)
    name = r and r.name
  elseif page == "item" then
    if record("items", id) then name = ns.Recipes.ItemName(id) end
  elseif page == "npc" then
    local r = record("npcs", id)
    name = r and r.name
  elseif page == "zone" then
    local r = record("maps", id)
    name = r and r.name
  elseif page == "profession" then
    local r = record("professions", id)
    name = r and r.name
  end
  if name == nil then return { text = NOT_RECORDED } end
  return { text = name, page = page, id = id }
end

-- The same fallback names Sources puts in its texts.
local function npcName(id)
  local r = record("npcs", id)
  return (r and r.name) or ("NPC " .. tostring(id))
end

local function mapName(id)
  local r = record("maps", id)
  return r and r.name or nil
end

-- Cuts `text` at the given spans {from, to, page, id} (sorted, not
-- overlapping). A span whose text is not what the link expects is skipped, so
-- the pieces always join back to `text`.
local function cut(text, spans)
  local out, pos = {}, 1
  for i = 1, #spans do
    local s = spans[i]
    if s.from >= pos and s.to <= #text and s.to >= s.from and s.name == text:sub(s.from, s.to) then
      if s.from > pos then out[#out + 1] = { text = text:sub(pos, s.from - 1) } end
      out[#out + 1] = { text = s.name, page = s.page, id = s.id }
      pos = s.to + 1
    end
  end
  if pos <= #text then out[#out + 1] = { text = text:sub(pos) } end
  if #out == 0 then out[1] = { text = text } end
  return out
end

local function span(name, from, page, id)
  return { name = name, from = from, to = from + #name - 1, page = page, id = id }
end

local PREFIX = { drop = "Dropped by ", skin = "Skinned from ", vendor = "Sold by " }

function Links.Parts(source)
  if type(source) ~= "table" then return {} end
  local text = source.text
  if type(text) ~= "string" then return {} end
  local kind, spans = source.kind, {}

  if (kind == "drop" or kind == "skin" or kind == "vendor") and source.npc ~= nil then
    local prefix = PREFIX[kind]
    local name = npcName(source.npc)
    if text:sub(1, #prefix) == prefix then
      spans[1] = span(name, #prefix + 1, "npc", source.npc)
      local mapAt = spans[1].to + 3  -- after ", "
      local mname = kind == "vendor" and source.map ~= nil and mapName(source.map)
      if mname and text:sub(mapAt - 2, mapAt - 1) == ", " then
        spans[2] = span(mname, mapAt, "zone", source.map)
      end
    end
  elseif kind == "craft" and source.recipe ~= nil then
    local r = ns.Recipes and ns.Recipes.Get(source.recipe)
    local name = (r and r.name) or ("Recipe " .. tostring(source.recipe))
    spans[1] = span(name, #text - #name + 1, "recipe", source.recipe)
  elseif kind == "gather" and type(source.maps) == "table" and #source.maps > 0 then
    local names = {}
    for i = 1, #source.maps do names[i] = mapName(source.maps[i]) or "" end
    local tail = table.concat(names, ", ")
    local pos = #text - #tail + 1
    for i = 1, #names do
      if names[i] ~= "" then spans[#spans + 1] = span(names[i], pos, "zone", source.maps[i]) end
      pos = pos + #names[i] + 2
    end
  end
  return cut(text, spans)
end
