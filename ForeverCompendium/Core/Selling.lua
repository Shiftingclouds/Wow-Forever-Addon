local ADDON, ns = ...

-- Selling at a vendor (owner's request, 2026-12-28): grey junk and what the player put on the list goes
-- by itself, what is on the other list never does. The last twelve can be bought back, so the junk
-- goes first and the player's own list last.
local Selling = {}
ns.Selling = Selling

local AT_ONCE, PAUSE, ROUNDS = 5, .25, 40       -- stacks at a time, seconds between, and then it gives up
local EPIC = 4
local GOOD = { [2] = true, [4] = true, [7] = true, [9] = true, [15] = true }   -- gear, materials, recipes, the rest

local function marks()
    local db = ns.DB()
    if type(db.sellMarks) ~= "table" then db.sellMarks = {} end
    return db.sellMarks
end

-- "sell", "keep" or nil; for all characters
function Selling.Mark(item) return marks()[item] end
function Selling.SetMark(item, mark) marks()[item] = mark end
-- as usual -> always -> never -> as usual
function Selling.NextMark(item)
    local now = marks()[item]
    marks()[item] = now == nil and "sell" or now == "sell" and "keep" or nil
    return marks()[item]
end

-- { { item, name, mark } }
function Selling.List()
    local rows = {}
    for item, mark in pairs(marks()) do
        if type(item) == "number" then rows[#rows + 1] = { item = item, mark = mark, name = ns.Recipes.ItemName(item) } end
    end
    table.sort(rows, function(a, b)
        if a.mark ~= b.mark then return a.mark > b.mark end
        return a.name < b.name
    end)
    return rows
end

-- Copper for the stack, or nil when a vendor gives nothing.
local function worth(stack)
    if stack.noValue then return nil end
    local each = ns.Game.SellPrice(stack.item)
    return each and each > 0 and each * stack.count or nil
end

-- Does this stack go by itself? "grey", "list" or nil
function Selling.Judge(stack)
    local mark = marks()[stack.item]
    if mark == "keep" or stack.locked or stack.inSet or not worth(stack) then return nil end
    if ns.Goals.Want(stack.item) then return nil end
    if mark == "sell" and ns.Option("sellList") and (stack.quality or 0) < EPIC then return "list" end
    if stack.quality == 0 and ns.Option("sellGrey") then return "grey" end
    return nil
end

-- What goes now, the junk first and the cheapest of it before the rest.
function Selling.Waiting()
    local rows = {}
    for _, stack in ipairs(ns.Game.BagStacks()) do
        local why = Selling.Judge(stack)
        if why then
            stack.why, stack.worth = why, worth(stack)
            rows[#rows + 1] = stack
        end
    end
    table.sort(rows, function(a, b)
        if a.why ~= b.why then return a.why == "grey" end
        if a.worth ~= b.worth then return a.worth < b.worth end
        if a.bag ~= b.bag then return a.bag < b.bag end
        return a.slot < b.slot
    end)
    return rows
end

-- What the advice would sell too, for the player to click: { { item, name, count, worth, stacks } }.
-- Never food, potions, ammunition, quest things or bags: the advice cannot know what is still wanted.
function Selling.Offers()
    local rows, by = {}, {}
    if not ns.Data then return rows end
    for _, stack in ipairs(ns.Game.BagStacks()) do
        local value = worth(stack)
        if value and not stack.locked and not stack.inSet and marks()[stack.item] == nil and (stack.quality or 0) > 0 and stack.quality < EPIC then
            local row = by[stack.item]
            if row == nil then
                row = false
                local facts = ns.Game.ItemFacts(stack.item)
                if facts and GOOD[facts.class] and not ns.Game.IsPole(stack.item) and not ns.Town.IsTool(stack.item) then
                    local advice = ns.Verdict.For(stack.item, stack.link, stack.bound)
                    if advice and advice.kind == "vendor" then
                        row = { item = stack.item, name = ns.Recipes.ItemName(stack.item), count = 0, worth = 0, stacks = {} }
                        rows[#rows + 1] = row
                    end
                end
                by[stack.item] = row
            end
            if row then
                row.count, row.worth = row.count + stack.count, row.worth + value
                row.stacks[#row.stacks + 1] = stack
            end
        end
    end
    table.sort(rows, function(a, b)
        if a.worth ~= b.worth then return a.worth > b.worth end
        return a.item < b.item
    end)
    return rows
end

-- The open vendor. Every sale asks again whether the window is there: without it the same click would
-- use or wear the item.
local open = false
local visit = 0
function Selling.Open() return open and ns.Game.AtVendor() end

local last = { n = 0, copper = 0 }      -- this visit
function Selling.Last() return last end

local function key(stack) return stack.bag .. ":" .. stack.slot .. ":" .. stack.item end

-- Stacks the player clicked. How many were handed over.
function Selling.Sell(stacks)
    local n = 0
    for _, stack in ipairs(stacks) do
        if not Selling.Open() then break end
        if ns.Game.SellStack(stack) then n = n + 1 end
    end
    return n
end

local function told(sold, copper, repaired)
    local parts = {}
    if sold > 0 then parts[1] = ("Sold %d %s for %s."):format(sold, sold == 1 and "stack" or "stacks", ns.Prices.Format(copper)) end
    if repaired then parts[#parts + 1] = "Repaired for " .. ns.Prices.Format(repaired) .. "." end
    if #parts > 0 and ns.Option("sellLog") then ns.Print(table.concat(parts, " ")) end
end

-- All that waits, a few at a time; done(sold stacks, copper) at the end.
function Selling.Run(done)
    local mine, all, rounds = visit, {}, 0
    local function finish()
        for _, stack in ipairs(Selling.Waiting()) do all[key(stack)] = nil end     -- still there: not sold
        local sold, copper = 0, 0
        for _, value in pairs(all) do sold, copper = sold + 1, copper + value end
        last.n, last.copper = last.n + sold, last.copper + copper
        local db = ns.DB()
        db.sellTotal = (tonumber(db.sellTotal) or 0) + copper
        done(sold, copper)
    end
    local function step()
        if mine ~= visit then return finish() end          -- closed half-way: say what did go
        local list = Selling.Waiting()
        if #list == 0 or rounds >= ROUNDS or not Selling.Open() then return finish() end
        rounds = rounds + 1
        for i = 1, math.min(AT_ONCE, #list) do
            if Selling.Open() and ns.Game.SellStack(list[i]) then all[key(list[i])] = list[i].worth end
        end
        C_Timer.After(PAUSE, function() ns.Guarded("selling", step) end)
    end
    step()
end

ns.On("MERCHANT_SHOW", function()
    open, visit = true, visit + 1
    last = { n = 0, copper = 0 }
    local mine = visit
    C_Timer.After(.3, function()
        if mine ~= visit or not Selling.Open() then return end
        ns.Guarded("selling", function()
            local function after(sold, copper)
                told(sold, copper, ns.Option("autoRepair") and ns.Game.Repair() or nil)
                if ns.UI and ns.UI.SideCards then ns.UI.SideCards.Refresh() end
            end
            -- Shift held: not this time
            if ns.Game.ShiftDown() then return after(0, 0) end
            Selling.Run(after)
        end)
    end)
end)
ns.On("MERCHANT_CLOSED", function() open, visit = false, visit + 1 end)
