local ADDON, ns = ...

-- "Where do I get this item": nearest vendor, recipes, gathering, drops.
-- Game-free: reads ns.Data at call time and never raises when it is missing.
local Sources = {}
ns.Sources = Sources

local floor = math.floor

local function npcName(id)
  local data = ns.Data
  local npc = data and data.npcs and data.npcs[id]
  return (npc and npc.name) or ("NPC " .. tostring(id))
end

local function mapRecord(map)
  local data = ns.Data
  if map == nil or not data or not data.maps then return nil end
  return data.maps[map]
end

local function spotsOf(id)
  local data = ns.Data
  local npc = data and data.npcs and data.npcs[id]
  return npc and npc.spots or nil
end

-- No decimals at 10 and above, one decimal below.
local function percent(pct)
  local tenth = floor(pct * 10 + 0.5) / 10
  if tenth >= 10 then return string.format("%d", floor(pct + 0.5)) end
  return string.format("%.1f", tenth)
end

Sources.Percent = percent

-- The ids whose creature serves `faction` ("A" or "H"): a creature with the
-- other side's `side` is left out. With no faction nothing is left out.
local function usable(npcIDs, faction)
  if faction == nil then return npcIDs end
  local data = ns.Data
  local npcs = data and data.npcs
  local out = {}
  for i = 1, #npcIDs do
    local rec = npcs and npcs[npcIDs[i]]
    local side = rec and rec.side
    if side == nil or side == faction then out[#out + 1] = npcIDs[i] end
  end
  return out
end

-- npcID|nil, spot|nil. Closest on the zone's map, else a sibling map (same
-- parent), else any spot, else the first NPC with no spot. With a faction,
-- creatures serving only the other side are never chosen.
function Sources.Nearest(npcIDs, zone, faction)
  if not npcIDs then return nil, nil end
  npcIDs = usable(npcIDs, faction)
  if #npcIDs == 0 then return nil, nil end
  zone = zone or {}
  local map, x, y = zone.map, zone.x, zone.y
  local located = x ~= nil and y ~= nil
  if map ~= nil then
    local best, bestSpot, bestDist
    for i = 1, #npcIDs do
      local spots = spotsOf(npcIDs[i])
      for j = 1, spots and #spots or 0 do
        local s = spots[j]
        if s[1] == map then
          local d = located and ((s[2] - x) ^ 2 + (s[3] - y) ^ 2) or 0
          if not best or d < bestDist then best, bestSpot, bestDist = npcIDs[i], s, d end
        end
      end
      if best and not located then return best, bestSpot end
    end
    if best then return best, bestSpot end
    local rec = mapRecord(map)
    local parent = rec and rec.parent
    if parent ~= nil then
      -- Without a local vendor, compare recorded spots in world yards.
      -- The first NPC in database order can be a continent's length away.
      local continent, north, west
      if located and ns.Travel then continent, north, west = ns.Travel.World(map, x, y) end
      for i = 1, #npcIDs do
        local spots = spotsOf(npcIDs[i])
        for j = 1, spots and #spots or 0 do
          local spot = spots[j]
          local other = mapRecord(spot[1])
          if other and other.parent == parent then
            if not continent then return npcIDs[i], spot end
            local there, n, w = ns.Travel.World(spot[1], spot[2], spot[3])
            local d = there == continent and ((north - n) ^ 2 + (west - w) ^ 2) or math.huge
            if not best or d < bestDist then best, bestSpot, bestDist = npcIDs[i], spot, d end
          end
        end
      end
      if best then return best, bestSpot end
    end
  end
  for i = 1, #npcIDs do
    local spots = spotsOf(npcIDs[i])
    if spots and spots[1] then return npcIDs[i], spots[1] end
  end
  return npcIDs[1], nil
end

-- The pack writes 0 for a chance it has no record of: treat it as missing.
local function recordedChance(pct)
  if type(pct) == "number" and pct > 0 then return pct end
  return nil
end

local function chanceText(prefix, id, pct)
  local text = prefix .. npcName(id)
  if pct then text = text .. " (" .. percent(pct) .. "%)" end
  return text
end

-- faction: "A", "H" or nil; vendors of the other side are not offered.
function Sources.For(itemID, zone, faction)
  local out = {}
  local data = ns.Data
  if not data or itemID == nil then return out end
  local src = data.sources and data.sources[itemID]

  if src and src.vendors and #src.vendors > 0 then
    local ids, byNpc = {}, {}
    for i = 1, #src.vendors do
      ids[i] = src.vendors[i].npc
      byNpc[ids[i]] = src.vendors[i]
    end
    local npc, spot = Sources.Nearest(ids, zone, faction)
    if npc then
      local entry = { kind = "vendor", npc = npc,
        price = src.vendorPrice or byNpc[npc].price }
      local text = "Sold by " .. npcName(npc)
      if spot then
        entry.map, entry.x, entry.y = spot[1], spot[2], spot[3]
        local rec = mapRecord(spot[1])
        if rec and rec.name then text = text .. ", " .. rec.name end
      end
      entry.text = text
      out[#out + 1] = entry
    end
  end

  local recipes = ns.Recipes and ns.Recipes.Making(itemID) or {}
  for i = 1, #recipes do
    local r = recipes[i]
    local prof = data.professions and data.professions[r.skillLine]
    out[#out + 1] = { kind = "craft", recipe = r.spell,
      text = "Made with " .. (prof and prof.name or "a profession") .. ": "
        .. (r.name or ("Recipe " .. tostring(r.spell))) }
  end

  if src then
    if src.nodes and src.nodes[1] then
      local obj = data.objs and data.objs[src.nodes[1].obj]
      local text = "Gathered from " .. (obj and obj.name or ("object " .. tostring(src.nodes[1].obj)))
      local names, maps = {}, {}
      for i = 1, src.zones and #src.zones or 0 do
        local rec = mapRecord(src.zones[i].map)
        if rec and rec.name and #names < 3 then
          names[#names + 1] = rec.name
          maps[#maps + 1] = src.zones[i].map
        end
      end
      if #names > 0 then text = text .. " in " .. table.concat(names, ", ") end
      out[#out + 1] = { kind = "gather", text = text, obj = src.nodes[1].obj, maps = maps }
    end
    for i = 1, src.skins and #src.skins or 0 do
      local s = src.skins[i]
      local pct = recordedChance(s.pct)
      out[#out + 1] = { kind = "skin", npc = s.npc, pct = pct, text = chanceText("Skinned from ", s.npc, pct) }
    end
    for i = 1, src.drops and #src.drops or 0 do
      local d = src.drops[i]
      local pct = recordedChance(d.pct)
      out[#out + 1] = { kind = "drop", npc = d.npc, pct = pct, text = chanceText("Dropped by ", d.npc, pct) }
    end
    if src.world then
      out[#out + 1] = { kind = "world", level = src.world, text = "World drop from enemies level " .. src.world .. " and up" }
    end
  end
  return out
end
