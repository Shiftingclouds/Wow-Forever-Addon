local ADDON, ns = ...

-- Item prices: the cheaper of the data pack's vendor price and Auctionator's,
-- when it is installed. Only sellers who are always there and take gold count.
-- Game-free; nothing here raises when Auctionator is absent or misbehaves.
local Prices = {}
ns.Prices = Prices

local floor = math.floor

local function auctionFn()
  if not ns.Option("from_auctionator") then return nil end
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

-- Does anybody who sells it deal with this side? Yes when no seller or no side is known.
local function soldTo(src, faction)
  local vendors, npcs = src.vendors, ns.Data.npcs
  if faction == nil or not (vendors and vendors[1] and npcs) then return true end
  for i = 1, #vendors do
    local npc = npcs[vendors[i].npc]
    if not (npc and npc.side) or npc.side == faction then return true end
  end
  return false
end

local function vendorPrice(itemID, faction)
  local data = ns.Data
  local src = data and data.sources and data.sources[itemID]
  if not src or not soldTo(src, faction) then return nil end
  if validPrice(src.vendorPrice) and src.vendorPrice > 0 then return src.vendorPrice end
  local best
  for _, v in ipairs(src.vendors or {}) do
    local p = v.price
    if validPrice(p) and p > 0 and (not best or p < best) then best = p end
  end
  return best
end

-- What vendors ask for one of an item (a fraction for arrows), or nil: nobody
-- sells it for gold every day. With npcID, what that seller asks: his own
-- price when it was recorded clearly above everyone's (a recorded price a
-- little below is a reputation discount).
local DEARER = 1.2
function Prices.Vendor(itemID, npcID)
  local price = vendorPrice(itemID)
  if not price or npcID == nil then return price end
  for _, v in ipairs(ns.Data.sources[itemID].vendors or {}) do
    if v.npc == npcID and validPrice(v.price) and v.price > DEARER * price and v.price - price >= 1 then
      return v.price
    end
  end
  return price
end

-- "10c for 200" for what vendors sell by the stack (arrows), or nil.
function Prices.Stack(itemID)
  local data = ns.Data
  local src = data and data.sources and data.sources[itemID]
  return src and src.stack and src.stackPrice and (Prices.Format(src.stackPrice) .. " for " .. src.stack) or nil
end

local auctionPrice

-- copper|nil, "vendor"|"auction"|nil: whichever is cheaper, the vendor when equal.
-- With a faction, vendors who deal only with the other side do not count.
function Prices.Cost(itemID, faction)
  local v, a = vendorPrice(itemID, faction), auctionPrice(itemID)
  if v and not (a and a < v) then return v, "vendor" end
  if a then return a, "auction" end
  return nil, nil
end

-- What one of an item is worth as a crafting material, for comparing recipes.
-- copper|nil, "vendor"|"auction"|"crafted"|"estimate"|nil: the cheapest of
--   what vendors ask for it;
--   its auction price (when Auctionator is there);
--   what its own materials are worth (a bolt is worth its cloth);
--   for something skinned or gathered without a known auction price, an
--     estimate from what vendors pay for it, so it compares sensibly even
--     without Auctionator, and a dear seller does not set its price. When the
--     character's level is given and only creatures well above it drop the
--     item, that is several times more: it is not theirs to farm yet.
-- Something that only drops gets the estimate when nothing else is known.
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

auctionPrice = function(itemID)
  local fn = auctionFn()
  if not fn then return nil end
  local ok, p = pcall(fn, "ForeverCompendium", itemID)
  if ok and validPrice(p) and p > 0 then return p end   -- 0: no price
  return nil
end

-- The auction price of one of an item (copper), or nil: no Auctionator, or no price.
function Prices.Auction(itemID)
  return auctionPrice(itemID)
end

-- TradeSkillMaster, through the functions it offers other addons (TSM_API). Its desktop app
-- fetches the realm's prices about once an hour; the game reads them at login and at /reload.
local function tsmFn()
  if not ns.Option("from_tsm") then return nil end
  local api = _G.TSM_API
  local fn = type(api) == "table" and api.GetCustomPriceValue
  return type(fn) == "function" and fn or nil
end

function Prices.HasMarket()
  return tsmFn() ~= nil
end

-- The numbers stay the same until the next /reload, so each is asked for once. What it did not
-- know is asked again: TSM reads its data a moment after login.
local market = {}
local function tsm(fn, key, itemID)
  local known = market[key]
  if not known then known = {}; market[key] = known end
  if known[itemID] == nil then
    local ok, value = pcall(fn, key, "i:" .. itemID)
    if ok and validPrice(value) and value > 0 then known[itemID] = value end
  end
  return known[itemID]
end

-- What TSM says about an item, or nil:
--   price   what one is worth now: the lowest ask, or the market value when that is less (one
--           dear ask on an empty market is not a price)
--   ask     what one costs now
--   usual   the realm's price over the past weeks;  change  0.5 for half as much again
--   sold    how many are sold a day in the whole region
function Prices.Market(itemID)
  local fn = tsmFn()
  if not fn then return nil end
  local ask, worth = tsm(fn, "DBMinBuyout", itemID), tsm(fn, "DBMarket", itemID)
  if not ask and not worth then return nil end
  local price, usual = math.min(ask or worth, worth or ask), tsm(fn, "DBHistorical", itemID)
  return { price = price, ask = ask or worth, usual = usual, change = usual and price / usual - 1 or nil,
    sold = tsm(fn, "DBRegionSoldPerDay", itemID) }
end

-- What one sells for, how many calendar days old that is, what one costs, and "tsm" when TSM says
-- so. The player's own scan of today comes first, then TSM, then a scan up to two days old.
-- Unknown ages stay out of the market views.
Prices.MAX_AGE = 2
function Prices.Quote(itemID)
  local price, age = auctionPrice(itemID), nil
  if price then
    local fn = _G.Auctionator.API.v1.GetAuctionAgeByItemID
    local ok, days = false, nil
    if type(fn) == "function" then ok, days = pcall(fn, ADDON, itemID) end
    if ok and validPrice(days) and days <= Prices.MAX_AGE then age = days end
  end
  if age == 0 then return price, age, price end
  local now = Prices.Market(itemID)
  if now then return now.price, 0, now.ask, "tsm" end
  if age then return price, age, price end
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
  local best, how
  local function offer(price, kind)
    if price and (not best or price < best) then best, how = price, kind end
  end
  offer(vendorPrice(itemID), "vendor")
  local auction = auctionPrice(itemID)
  offer(auction, "auction")
  seen[itemID] = true
  offer(craftedCost(itemID, depth, seen, level), "crafted")
  seen[itemID] = nil
  -- what it is worth as something found in the world
  local data = ns.Data
  local src = data and data.sources and data.sources[itemID]
  local gathered = src and ((src.skins and #src.skins > 0) or (src.nodes and #src.nodes > 0))
  if best and (auction or not gathered) then return best, how end   -- a real price beats a guess
  local item = data and data.items and data.items[itemID]
  if item and validPrice(item.sell) and item.sell > 0 then
    local found = item.sell * SELL_FACTOR
    local lowest = level and lowestSource(itemID)
    if lowest and lowest > level + REACH then found = found * OUT_OF_REACH end
    offer(found, "estimate")
  end
  if not best then return nil end
  return best, how
end

-- level: the character's level, or nil to leave reach out of it.
function Prices.Estimate(itemID, level)
  return estimate(itemID, 0, {}, level)
end

-- copper|nil, complete. Sum over materials; complete is false when any
-- material had no price; nil when none had. faction: as in Prices.Cost.
function Prices.RecipeCost(recipe, faction)
  local mats = recipe and recipe.mats
  if not mats then return nil end
  local total, priced, complete = 0, 0, true
  for i = 1, #mats, 2 do
    local cost = Prices.Cost(mats[i], faction)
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
  if copper > 0 and copper < 0.5 then return "under 1c" end   -- one arrow of a stack
  copper = floor(copper + 0.5)
  if copper <= 0 then return "0c" end
  local g, s, c = floor(copper / 10000), floor(copper / 100) % 100, copper % 100
  local parts = {}
  if g > 0 then parts[#parts + 1] = g .. "g" end
  if s > 0 then parts[#parts + 1] = s .. "s" end
  if c > 0 then parts[#parts + 1] = c .. "c" end
  return table.concat(parts, " ")
end
