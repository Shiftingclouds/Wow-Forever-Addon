local ADDON, ns = ...

-- How many of an item the character has, and what a recipe is short of.
-- Game-free: reads ns.Game at call time; a missing Game or function means 0.
local Counts = {}
ns.Counts = Counts

local max = math.max

local function count(fnName, itemID)
  local game = ns.Game
  local fn = game and game[fnName]
  if fn == nil then return 0 end  -- pcall guards a non-callable
  local ok, n = pcall(fn, itemID)
  if ok and type(n) == "number" then return n end
  return 0
end

-- bags: in this character's bags; bank: in their bank; alts: on the player's
-- other characters (bags, bank and mail), when an inventory addon knows.
function Counts.Have(itemID)
  local bags = count("BagCount", itemID)
  local total = count("TotalCount", itemID)
  return { bags = bags, bank = max(0, total - bags), alts = count("AltCount", itemID) }
end

-- One row per material: { item, need, have, short }; have is bags only.
function Counts.Missing(recipe, crafts)
  local rows = {}
  local mats = recipe and recipe.mats
  if not mats then return rows end
  crafts = crafts or 1
  for i = 1, #mats, 2 do
    local item, per = mats[i], mats[i + 1] or 1
    local need = per * crafts
    local have = count("BagCount", item)
    rows[#rows + 1] = { item = item, need = need, have = have, short = max(0, need - have) }
  end
  return rows
end
