local ADDON, ns = ...

-- Item prices: the data pack's vendor price, else Auctionator when installed.
-- Game-free; nothing here raises when Auctionator is absent or misbehaves.
local Prices = {}
ns.Prices = Prices

local floor = math.floor

local function auctionFn()
  local a = _G.Auctionator
  if type(a) ~= "table" then return nil end
  local api = a.API
  if type(api) ~= "table" then return nil end
  local v1 = api.v1
  if type(v1) ~= "table" then return nil end
  local fn = v1.GetAuctionPriceByItemID
  if type(fn) ~= "function" then return nil end
  return fn
end

function Prices.Available()
  return auctionFn() ~= nil
end

local function validPrice(n)
  return type(n) == "number" and n == n and n >= 0 and n < math.huge
end

local function vendorPrice(itemID)
  local data = ns.Data
  local src = data and data.sources and data.sources[itemID]
  if not src then return nil end
  if validPrice(src.vendorPrice) and src.vendorPrice > 0 then return src.vendorPrice end
  local best
  for _, v in ipairs(src.vendors or {}) do
    local p = v.price
    if validPrice(p) and p > 0 and (not best or p < best) then best = p end
  end
  return best
end

-- copper|nil, "vendor"|"auction"|nil
function Prices.Cost(itemID)
  local v = vendorPrice(itemID)
  if v then return v, "vendor" end
  local fn = auctionFn()
  if fn then
    local ok, p = pcall(fn, "ForeverCompendium", itemID)
    if ok and validPrice(p) and p > 0 then return p, "auction" end   -- 0: no price
  end
  return nil, nil
end

-- What one of an item is worth as a crafting material, for comparing recipes.
-- copper|nil, "vendor"|"auction"|"crafted"|"estimate"|nil. In order:
--   a vendor sells it: the vendor price;
--   else the cheaper of its auction price (when Auctionator is there) and
--     what its own materials are worth (a bolt is worth its cloth);
--   else an estimate from what vendors pay for it, so gathered and dropped
--     materials compare sensibly even without Auctionator; and when the
--     character's level is given and only creatures well above it drop the
--     item, several times that: it is not theirs to farm yet;
--   else nothing.
local SELL_FACTOR = 4   -- gathered goods trade at a few times what a vendor pays
local MAX_DEPTH = 4     -- materials made of materials made of materials
local REACH = 3         -- creatures up to this many levels above the character can be farmed
local OUT_OF_REACH = 4  -- an item only higher creatures drop is taken to cost this many times more

-- The level of the lowest creature recorded as dropping (or being skinned
-- for) an item, or nil when none is recorded.
local function lowestSource(itemID)
  local data = ns.Data
  local src = data and data.sources and data.sources[itemID]
  local npcs = data and data.npcs
  if not src or not npcs then return nil end
  local lowest
  for _, list in ipairs({ src.drops or {}, src.skins or {} }) do
    for i = 1, #list do
      local npc = npcs[list[i].npc]
      local level = npc and npc.min
      if type(level) == "number" and (lowest == nil or level < lowest) then lowest = level end
    end
  end
  return lowest
end

local function auctionPrice(itemID)
  local fn = auctionFn()
  if not fn then return nil end
  local ok, p = pcall(fn, "ForeverCompendium", itemID)
  if ok and validPrice(p) and p > 0 then return p end
  return nil
end

-- The auction price of one of an item (copper), or nil: no Auctionator, or no price.
function Prices.Auction(itemID)
  return auctionPrice(itemID)
end

-- Auctionator counts calendar days. Unknown ages stay out of the market views.
Prices.MAX_AGE = 2
function Prices.Quote(itemID)
  local price = auctionPrice(itemID)
  if not price then return nil end
  local fn = _G.Auctionator.API.v1.GetAuctionAgeByItemID
  if type(fn) ~= "function" then return nil end
  local ok, age = pcall(fn, ADDON, itemID)
  if ok and validPrice(age) and age <= Prices.MAX_AGE then return price, age end
end

function Prices.Watch(callback)
  if not auctionFn() then return false end
  local fn = _G.Auctionator.API.v1.RegisterForDBUpdate
  return type(fn) == "function" and pcall(fn, ADDON, callback)
end

-- A player click starts a read-only search in the already open auction house.
function Prices.Check(names)
  local window = _G.AuctionFrame or _G.AuctionHouseFrame
  if not window or not window:IsShown() then
    ns.Print("Open the auction house first, then click Check AH.")
    return false
  end
  local fn = auctionFn() and _G.Auctionator.API.v1.MultiSearchExact
  if type(fn) == "function" and pcall(fn, ADDON, names) then return true end
  ns.Print("Auctionator could not start the search. Check that it is enabled and ready.")
  return false
end

local estimate

-- The cheapest way to make one of the item from its materials, or nil.
local function craftedCost(itemID, depth, seen, level)
  local data = ns.Data
  local makers = data and data.byProduct and data.byProduct[itemID]
  if not makers or depth >= MAX_DEPTH then return nil end
  local best
  for i = 1, #makers do
    local r = data.recipes and data.recipes[makers[i]]
    local mats = r and r.mats
    if mats and #mats > 0 then
      local total, complete = 0, true
      for m = 1, #mats, 2 do
        local c = estimate(mats[m], depth + 1, seen, level)
        if not c then
          complete = false
          break
        end
        total = total + c * (mats[m + 1] or 1)
      end
      if complete then
        local each = total / (r.makesCount or 1)
        if not best or each < best then best = each end
      end
    end
  end
  return best
end

estimate = function(itemID, depth, seen, level)
  if seen[itemID] then return nil end   -- a recipe that needs its own product
  local v = vendorPrice(itemID)
  if v then return v, "vendor" end
  seen[itemID] = true
  local auction = auctionPrice(itemID)
  local crafted = craftedCost(itemID, depth, seen, level)
  seen[itemID] = nil
  if auction and (not crafted or auction <= crafted) then return auction, "auction" end
  -- what it is worth as something found in the world
  local data = ns.Data
  local item = data and data.items and data.items[itemID]
  local found
  if item and validPrice(item.sell) and item.sell > 0 then
    found = item.sell * SELL_FACTOR
    local lowest = level and lowestSource(itemID)
    if lowest and lowest > level + REACH then found = found * OUT_OF_REACH end
  end
  if crafted then
    -- something that is also skinned or gathered (leather, which a
    -- leatherworker can make from scraps too) is worth the cheaper of the two
    local src = data and data.sources and data.sources[itemID]
    local gathered = src and ((src.skins and #src.skins > 0) or (src.nodes and #src.nodes > 0))
    if gathered and found and found < crafted then return found, "estimate" end
    return crafted, "crafted"
  end
  if found then return found, "estimate" end
  return nil
end

-- level: the character's level, or nil to leave reach out of it.
function Prices.Estimate(itemID, level)
  return estimate(itemID, 0, {}, level)
end

-- copper|nil, complete. Sum over materials; complete is false when any
-- material had no price; nil when none had.
function Prices.RecipeCost(recipe)
  local mats = recipe and recipe.mats
  if not mats then return nil end
  local total, priced, complete = 0, 0, true
  for i = 1, #mats, 2 do
    local cost = Prices.Cost(mats[i])
    if cost then
      total = total + cost * (mats[i + 1] or 1)
      priced = priced + 1
    else
      complete = false
    end
  end
  if priced == 0 then return nil end
  return total, complete
end

function Prices.Format(copper)
  if type(copper) ~= "number" or copper ~= copper then return "" end
  copper = floor(copper + 0.5)
  if copper <= 0 then return "0c" end
  local g, s, c = floor(copper / 10000), floor(copper / 100) % 100, copper % 100
  local parts = {}
  if g > 0 then parts[#parts + 1] = g .. "g" end
  if s > 0 then parts[#parts + 1] = s .. "s" end
  if c > 0 then parts[#parts + 1] = c .. "c" end
  return table.concat(parts, " ")
end
