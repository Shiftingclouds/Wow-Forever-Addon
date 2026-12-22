local ADDON, ns = ...

-- Recipe lookups, difficulty colours and data status. Game-free: reads ns.Data
-- and ns.Game at call time, and never raises when either is missing.
local Recipes = {}
ns.Recipes = Recipes

local floor = math.floor

-- A batch counts uses of the recipe. Some recipes produce several items.
Recipes.MAX_CRAFTS = 999
function Recipes.BatchSize(n)
  if type(n) ~= "number" or n ~= n then return 1 end
  return math.max(1, math.min(Recipes.MAX_CRAFTS, floor(n)))
end

-- Lua list of recipe records for a list of spell ids; ids with no record are skipped.
local function recipeList(ids)
  local out = {}
  if ids then
    for i = 1, #ids do
      local r = Recipes.Get(ids[i])
      if r then out[#out + 1] = r end
    end
  end
  return out
end

-- The pack's record with `spell` and `green` set. They are cached on the
-- record itself (set once, same values every call), not on a copy.
function Recipes.Get(spellID)
  local data = ns.Data
  if not data or not data.recipes or spellID == nil then return nil end
  local r = data.recipes[spellID]
  if not r then return nil end
  if r.spell == nil then
    r.spell = spellID
    r.green = floor(((r.yellow or 0) + (r.grey or 0)) / 2)
  end
  return r
end

function Recipes.ForProfession(skillLine)
  local data = ns.Data
  return recipeList(data and data.byProfession and data.byProfession[skillLine])
end

function Recipes.Making(itemID)
  local data = ns.Data
  return recipeList(data and data.byProduct and data.byProduct[itemID])
end

function Recipes.UsedIn(itemID)
  local data = ns.Data
  return recipeList(data and data.usedIn and data.usedIn[itemID])
end

function Recipes.Colour(recipe, skill)
  local yellow, grey = recipe.yellow or 0, recipe.grey or 0
  local green = recipe.green or floor((yellow + grey) / 2)
  if skill < yellow then return "orange" end
  if skill < green then return "yellow" end
  if skill < grey then return "green" end
  return "grey"
end

function Recipes.Chance(recipe, skill)
  if Recipes.Colour(recipe, skill) == "orange" then return 1 end
  local yellow, grey = recipe.yellow or 0, recipe.grey or 0
  if skill >= grey or grey <= yellow then return 0 end
  return (grey - skill) / (grey - yellow)
end

function Recipes.ItemName(itemID)
  local data = ns.Data
  local item = data and data.items and data.items[itemID]
  if item and item.name then return item.name end
  return "Item " .. tostring(itemID)
end

local function gameBuild()
  local game = ns.Game
  if not game or not game.Build then return nil end
  local ok, build = pcall(game.Build)
  if ok then return build end
  return nil
end

-- "ok"|"missing"|"stale", packBuild|nil, gameBuild|nil
function Recipes.Status()
  local data = ns.Data
  local game = gameBuild()
  if not data then return "missing", nil, game end
  local pack = data.meta and data.meta.build
  if pack and game and pack ~= game then return "stale", pack, game end
  return "ok", pack, game
end

function Recipes.Footer()
  local status, pack, game = Recipes.Status()
  local text = "Source: game data + ForeverDB \194\183 build " .. (pack or "not recorded yet")
  if status == "stale" then
    text = text .. " \194\183 game is now " .. tostring(game)
  end
  return text
end
