local ADDON, ns = ...

-- What to do with an item, in one line, from everything that knows something about it (owner's request,
-- 2026-12-28: "compile all that data into one spot"). The other addons are asked through the functions
-- they offer to others, while the game runs: nothing of theirs is copied, changed or switched off.
-- Each can be left out in Settings.
local Verdict = {}
ns.Verdict = Verdict

local CUT = .95             -- what the auction house leaves
local WORTH_IT = 1.1        -- an auction has to bring this much more than a vendor
local AHEAD = 25            -- a recipe this far above the skill is still worth keeping things for
local QUEST = 12            -- the game's class of quest items
local BOUND, BOUND_QUEST = 1, 4

-- What a character can use an item for: { { skillLine, skill, n } }, the most recipes first. profs:
-- { [skill line] = skill }. Cloth is worked into bolts and ore into bars, so what such a recipe makes
-- is followed too, also into the character's other profession.
local STEPS = 2
local function uses(item, profs, faction)
    local found, seen, bySpell = {}, {}, {}
    local function follow(id, steps)
        if seen[id] then return end
        seen[id] = true
        for _, r in ipairs(ns.Recipes.UsedIn(id)) do
            local skill = profs[r.skillLine]
            if type(skill) == "number" and not bySpell[r.spell] and not ns.Recipes.OtherSide(r, faction) then
                if (r.learn or 1) <= skill + AHEAD and ns.Recipes.Colour(r, skill) ~= "grey" then
                    bySpell[r.spell] = true
                    found[r.skillLine] = (found[r.skillLine] or 0) + 1
                end
                if steps > 0 and r.makes and (r.learn or 1) <= skill then follow(r.makes, steps - 1) end
            end
        end
    end
    follow(item, STEPS)
    local list = {}
    for line, n in pairs(found) do list[#list + 1] = { skillLine = line, skill = profs[line], n = n } end
    table.sort(list, function(a, b)
        if a.n ~= b.n then return a.n > b.n end
        return a.skillLine < b.skillLine
    end)
    return list
end

local function recipes(n) return n .. (n == 1 and " recipe" or " recipes") end
local function professionName(line)
    local p = ns.Data.professions[line]
    return p and p.name or "a profession"
end

-- The other character with the most use for it: { name, skillLine, skill, n }. Same side and realm only.
local function altFor(item, state)
    local me, best = ns.Game.Character(), nil
    local realm = me and me:match("%-([^%-]*)$")
    for key, c in pairs(type(ns.DB().characters) == "table" and ns.DB().characters or {}) do
        if type(c) == "table" and type(c.profs) == "table" and key ~= me and c.side == state.faction
            and key:match("%-([^%-]*)$") == realm then
            local use, name = uses(item, c.profs, c.side)[1], key:match("^(.-)%-[^%-]*$") or key
            if use and (not best or use.n > best.n or use.n == best.n and name < best.name) then
                best = use
                best.name = name
            end
        end
    end
    return best
end

-- item: its number; link: the exact one, when it is at hand; bound: it can no longer be traded.
-- Returns { kind, text, value, lines = { { from, text } } }; nil when nothing is known.
function Verdict.For(item, link, bound)
    if not ns.Data or type(item) ~= "number" then return nil end
    local state, info = ns.State.Get(), ns.Game.ItemFacts(link or item)
    local lines, first = {}, nil
    local function say(from, text) lines[#lines + 1] = { from = from, text = text } end
    local function decide(kind, text) first = first or { kind = kind, text = text } end

    local quest = info.class == QUEST or info.bind == BOUND_QUEST
    if quest then decide("keep", "Keep: a quest item") end

    -- is it better than what is worn?
    local gain, pawn = ns.Game.UpgradeGain(item, link), ns.Game.PawnUpgrade(item, link)
    if gain then
        say("Leveling BiS", gain == 0 and "as good as what you wear"
            or ("%d%% %s than what you wear"):format(math.max(1, math.floor(math.abs(gain) * 100 + .5)), gain > 0 and "better" or "worse"))
    end
    if pawn ~= nil then say("Pawn", pawn and "an upgrade for you" or "no upgrade for you") end
    if gain and gain >= ns.Game.UpgradeLeast() then
        decide("wear", ("Wear it: %d%% better"):format(math.floor(gain * 100 + .5)) .. (pawn == false and ", but Pawn disagrees" or ""))
    elseif pawn then
        decide("wear", gain and "Maybe wear it: Pawn says yes, Leveling BiS no" or "Wear it: an upgrade")
    end

    -- does the player need it?
    for _, m in ipairs(ns.Counts.Missing(ns.Recipes.Get(state.pinned), state.pinnedCrafts)) do
        if m.item == item then
            local text = m.short > 0 and ("your pinned batch needs %d more"):format(m.short) or "your pinned batch needs it"
            say("Compendium", text)
            decide("keep", "Keep: " .. text)
        end
    end
    local mine = {}
    for _, p in ipairs(state.professions) do mine[p.skillLine] = p.skill end
    for _, use in ipairs(uses(item, mine, state.faction)) do
        say("Compendium", ("%s of your %s at your skill"):format(recipes(use.n), professionName(use.skillLine)))
        decide("keep", ("Keep: for your %s, %s"):format(professionName(use.skillLine), recipes(use.n)))
    end
    bound = bound or info.bind == BOUND
    local alt = not bound and altFor(item, state)
    if alt then
        say("Compendium", ("%s can use it: %s %d, %s"):format(alt.name, professionName(alt.skillLine), alt.skill, recipes(alt.n)))
        decide("send", ("Send to %s: %s, %s"):format(alt.name, professionName(alt.skillLine), recipes(alt.n)))
    end
    for i, c in ipairs(ns.Game.AltCounts(item)) do
        if i <= 3 then say("Syndicator", ("%s has %d"):format(c.name, c.count)) end
    end

    -- what is it worth?
    local money, sell = ns.Prices.Format, ns.Game.SellPrice(item)
    if sell and sell <= 0 then sell = nil end
    local price, value
    if not bound and not quest then
        local market, scan, quote = ns.Prices.Market(item), ns.Prices.Auction(item), ns.Prices.Quote(item)
        if market then
            local text = money(market.price) .. " each"
            if market.change and math.abs(market.change) >= .1 then
                text = text .. (", %d%% %s than usual"):format(math.floor(math.abs(market.change) * 100 + .5), market.change > 0 and "dearer" or "cheaper")
            end
            say("TradeSkillMaster", text .. (market.sold and market.sold < 1 and ", rarely sells" or ""))
        end
        if scan then say("Auctionator", money(scan) .. " each") end
        price = quote
        if price and info.quality ~= 0 and price * CUT > (sell or 0) * WORTH_IT then
            value = "~" .. money(price) .. " at auction" .. (sell and ", " .. money(sell) .. " at a vendor" or "")
            decide("sell", "Auction it: ~" .. money(price) .. " each" .. (market and market.sold and market.sold < 1 and ", but it rarely sells" or ""))
        end
    end
    if sell then
        say("Vendor", money(sell) .. " each")
        value = value or money(sell) .. " at a vendor"
        decide("vendor", "Vendor it: " .. money(sell) .. " each")
    end
    if not first then return nil end
    if first.kind == "vendor" or first.kind == "sell" and not sell then value = nil end
    return { kind = first.kind, text = first.text, value = value, lines = lines }
end

-- The line under the game's own tooltips, for whatever the mouse is on.
local function tooltip(tip, data)
    if not ns.Option("tipAdvice") or (tip ~= _G.GameTooltip and tip ~= _G.ItemRefTooltip) then return end
    local Game = ns.Game
    if ns.UI.HoverCard and ns.UI.HoverCard.Shown() then return end      -- the card beside it says it already
    local item = type(data) == "table" and Game.Plain(data.id)
    if type(item) ~= "number" then return end
    if not ns.Data and (Game.InCombat() or not ns.UI.EnsureData()) then return end
    local link, bound = Game.Plain(data.hyperlink), false
    for _, line in ipairs(type(data.lines) == "table" and data.lines or {}) do
        local text = Game.Plain(line.leftText)
        if text and (text == _G.ITEM_SOULBOUND or text == _G.ITEM_ACCOUNTBOUND) then bound = true end
    end
    local v = Verdict.For(item, type(link) == "string" and link or nil, bound)
    if not v then return end
    local W = ns.Widgets
    tip:AddLine(v.text, W.Color("accent"))
    if v.value then tip:AddLine(v.value, W.Color("textDim")) end
end

ns.On("PLAYER_LOGIN", function()
    local processor, kinds = _G.TooltipDataProcessor, _G.Enum and _G.Enum.TooltipDataType
    if type(processor) ~= "table" or type(processor.AddTooltipPostCall) ~= "function" or not kinds then return end
    pcall(processor.AddTooltipPostCall, kinds.Item, function(tip, data) ns.Guarded("item advice", tooltip, tip, data) end)
end)
