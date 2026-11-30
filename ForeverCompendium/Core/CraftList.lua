local ADDON, ns = ...

-- The rows of the Crafting page. Game-free: reads ns.Data at call time and
-- never raises when it is missing.
--
-- Four views of the recipes:
--   "skill"  every known recipe that still gives a skill point: first what the
--            bags can make now, then what the bank and alts could make, then
--            what there are no materials for
--   "make"   everything the bags can make right now
--   "known"  every recipe the character knows
--   "all"    every recipe, known or not
-- The first three are about the character, so they cover the character's own
-- professions; "all" covers every profession unless one is chosen.
local CraftList = {}
ns.CraftList = CraftList

CraftList.MODES = { "skill", "make", "known", "all" }

local RANK = { orange = 1, yellow = 2, green = 3, grey = 4 }

-- What never changes about a recipe, built once per data table.
local cacheFor, cache

local function entries()
  local data = ns.Data
  if cacheFor == data and cache then return cache end
  local byLine = {}
  for spell in pairs(data and data.recipes or {}) do
    local r = ns.Recipes.Get(spell)
    local prof = data.professions and data.professions[r.skillLine]
    local name = r.name or ("Recipe " .. tostring(spell))
    local item = r.makes and not r.enchant and data.items and data.items[r.makes] or nil
    local list = byLine[r.skillLine]
    if not list then
      list = {}
      byLine[r.skillLine] = list
    end
    list[#list + 1] = {
      spell = spell, name = name, lower = name:lower(), rec = r, skillLine = r.skillLine,
      profession = prof and prof.name or "",
      professionParts = { prof and { text = prof.name, page = "profession", id = r.skillLine } or { text = "" } },
      makes = item and r.makes or nil, makesCount = r.makesCount or 1,
      vendorValue = item and item.sell or nil, de = (item and item.de) and true or false,
    }
  end
  cacheFor, cache = data, byLine
  return byLine
end

-- How many times a recipe can be made from the bags, and how many more with
-- what is stored in the bank and on alts (0, 0 when it has no materials).
local function crafts(r)
  local mats = r.mats
  if not mats or #mats == 0 then return 0, 0 end
  local fromBags, fromAll
  for i = 1, #mats, 2 do
    local have, per = ns.Counts.Have(mats[i]), mats[i + 1] or 1
    local bags = math.floor(have.bags / per)
    local all = math.floor((have.bags + have.bank + (have.alts or 0)) / per)
    if fromBags == nil or bags < fromBags then fromBags = bags end
    if fromAll == nil or all < fromAll then fromAll = all end
  end
  return fromBags or 0, math.max(0, (fromAll or 0) - (fromBags or 0))
end

-- What one craft's products sell for: the auction price when Auctionator has
-- one, else what a vendor pays. copper|nil, "auction"|"vendor"|nil.
local function sellValue(e)
  if not e.makes then return nil, nil end
  local price, how = ns.Prices.Auction(e.makes), "auction"
  if not price then price, how = e.vendorValue, "vendor" end
  if not price then return nil, nil end
  return price * e.makesCount, how
end

local function byName(a, b)
  if a.lower ~= b.lower then return a.lower < b.lower end
  return a.spell < b.spell
end

-- What can be made from the bags first, then what the bank and alts could
-- make, then what there are no materials for; within each, skill-ups first
-- (orange, yellow, green, then grey), then the most crafts, then by name.
local function byUse(a, b)
  local ga = (a.times > 0 and 1) or (a.stored > 0 and 2) or 3
  local gb = (b.times > 0 and 1) or (b.stored > 0 and 2) or 3
  if ga ~= gb then return ga < gb end
  local ra, rb = RANK[a.colour] or 5, RANK[b.colour] or 5
  if ra ~= rb then return ra < rb end
  if a.times ~= b.times then return a.times > b.times end
  return byName(a, b)
end

-- Rows for one view. skillLine nil: the character's professions ("all": every
-- profession). text: lower-case name filter, "" for none. Each row:
--   spell, name, skillLine, profession, professionParts, rec (the recipe),
--   known (the character knows it), times (crafts the bags allow; 0 when not
--   known), stored (more crafts the bank and alts would allow),
--   colour at the character's skill (nil without the profession),
--   sell, sellHow (see sellValue), de (the product can be disenchanted).
function CraftList.Build(state, mode, skillLine, text)
  local rows = {}
  if not ns.Data then return rows end
  text = text or ""
  local byLine = entries()

  local mine = {}   -- skillLine -> skill, for the character's professions
  local profs = state and state.professions
  for i = 1, profs and #profs or 0 do mine[profs[i].skillLine] = profs[i].skill or 0 end

  local lines = {}
  if skillLine ~= nil then
    lines[1] = skillLine
  elseif mode == "all" then
    for line in pairs(byLine) do lines[#lines + 1] = line end
  else
    for i = 1, profs and #profs or 0 do lines[#lines + 1] = profs[i].skillLine end
  end

  for _, line in ipairs(lines) do
    local list, skill = byLine[line], mine[line]
    if list and (mode == "all" or skill ~= nil) then
      local known = skill ~= nil and ns.State.Known(line) or {}
      for i = 1, #list do
        local e = list[i]
        if text == "" or e.lower:find(text, 1, true) then
          local isKnown = known[e.spell] and true or false
          local colour = skill ~= nil and ns.Recipes.Colour(e.rec, skill) or nil
          local times, stored = 0, 0
          if isKnown then times, stored = crafts(e.rec) end
          local keep = mode == "all"
            or (mode == "known" and isKnown)
            or (mode == "make" and isKnown and times >= 1)
            or (mode == "skill" and isKnown and colour ~= nil and colour ~= "grey")
          if keep then
            local sell, sellHow = sellValue(e)
            rows[#rows + 1] = {
              spell = e.spell, name = e.name, lower = e.lower, skillLine = e.skillLine, rec = e.rec,
              profession = e.profession, professionParts = e.professionParts,
              known = isKnown, times = times, stored = stored, colour = colour,
              sell = sell, sellHow = sellHow, de = e.de,
            }
          end
        end
      end
    end
  end
  table.sort(rows, (mode == "skill" or mode == "make") and byUse or byName)
  return rows
end
