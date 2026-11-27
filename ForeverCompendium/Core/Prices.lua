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
