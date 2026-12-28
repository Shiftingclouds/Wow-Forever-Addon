local ADDON, ns = ...

-- What the player paid at the auction house for one of an item, on average over the latest purchases.
local Paid = {}
ns.Paid = Paid

local KEEP = 200            -- of so many the price is remembered; older ones count less and less

function Paid.Add(item, count, copper)
    if not ns.Option("paid") or type(item) ~= "number" or not (count and count > 0) or not (copper and copper > 0) then return end
    local db = ns.DB()
    if type(db.paid) ~= "table" then db.paid = {} end
    local p = type(db.paid[item]) == "table" and db.paid[item] or { n = 0, c = 0 }
    local old = math.min(p.n, math.max(0, KEEP - count))
    p.c = (p.n > 0 and p.c * old / p.n or 0) + copper
    p.n = old + count
    db.paid[item] = p
end

-- copper for one, or nil
function Paid.Each(item)
    local p = type(ns.DB().paid) == "table" and ns.DB().paid[item]
    if not ns.Option("paid") or type(p) ~= "table" or type(p.n) ~= "number" or type(p.c) ~= "number" or p.n <= 0 then return nil end
    return p.c / p.n
end

-- The materials of a recipe at what was paid; the vendor's or today's price for the others. Nil when
-- none of them was bought.
function Paid.Recipe(recipe, faction)
    local sum, any = 0, false
    for i = 1, #(recipe and recipe.mats or {}), 2 do
        local each = Paid.Each(recipe.mats[i])
        any = any or each ~= nil
        each = each or ns.Prices.Cost(recipe.mats[i], faction)
        if not each then return nil end
        sum = sum + each * (recipe.mats[i + 1] or 1)
    end
    return any and sum or nil
end

function Paid.Forget() ns.DB().paid = nil end

-- The auction house says what it costs in one event and that it went through in another.
local commodity, total      -- { item, count }, copper
local bids = {}             -- auction -> { item, count, copper }
local house = _G.C_AuctionHouse
local function hook(name, fn)
    if type(house) == "table" and type(house[name]) == "function" and type(hooksecurefunc) == "function" then
        hooksecurefunc(house, name, function(...) ns.Guarded("what you paid", fn, ...) end)
    end
end
hook("StartCommoditiesPurchase", function(item, count) commodity, total = { item, count }, nil end)
hook("ConfirmCommoditiesPurchase", function(item, count) commodity = { item, count } end)
hook("PlaceBid", function(auction, copper)
    local ok, info = pcall(house.GetAuctionInfoByID, auction)
    local item = ok and type(info) == "table" and type(info.itemKey) == "table" and info.itemKey.itemID
    -- a bid below the buyout has bought nothing yet
    if item and info.buyoutAmount and copper >= info.buyoutAmount then bids[auction] = { item, info.quantity or 1, copper } end
end)
ns.On("COMMODITY_PRICE_UPDATED", function(_, all) total = ns.Game.Plain(all) end)
ns.On("COMMODITY_PURCHASE_SUCCEEDED", function()
    if commodity and total then Paid.Add(commodity[1], commodity[2], total) end
    commodity, total = nil, nil
end)
ns.On("COMMODITY_PURCHASE_FAILED", function() commodity, total = nil, nil end)
ns.On("AUCTION_HOUSE_PURCHASE_COMPLETED", function(auction)
    local b = bids[ns.Game.Plain(auction) or 0]
    if b then
        Paid.Add(b[1], b[2], b[3])
        bids[auction] = nil
    end
end)
