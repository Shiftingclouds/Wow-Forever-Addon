local ADDON, ns = ...

-- The cards beside the game's own windows: at the mailbox what to send to which character, at the bank
-- what to take for the crafts at hand, at a trainer what the guide needs now. And on the screen what is
-- being collected, and a word when no herbs or minerals are being tracked.
local UI = ns.UI
local Side = {}
UI.SideCards = Side

local FIND = { [2383] = true, [2580] = true }       -- Find Herbs, Find Minerals
local LINES = { [182] = "Find Herbs", [186] = "Find Minerals" }

-- The game's window, or Baganator's in its place (then the game's is there but never seen).
local function window(name, tag)
    return function()
        for f, tags in pairs(tag and UI.FrameLook.Windows() or {}) do
            if tags[tag] and f:IsVisible() then return f end
        end
        local f = _G[name]
        return type(f) == "table" and f.IsVisible and f:IsVisible() and f or nil
    end
end
-- Where a card is when another addon has a window of its own there that we do not know.
local function aside(frame) frame:SetPoint("LEFT", UIParent, "LEFT", ns.Theme.space.xl, 60) end

local open = {}             -- which of the game's windows is open

-- The mailbox ------------------------------------------------------------------------------------------

local mail = UI.Panel.New({ name = "ForeverCompendiumMailCard", pos = "mailPos", window = window("MailFrame"), anchor = aside,
    onClose = function() open.mail = nil end,
    onClick = function(item)
        local n = ns.Game.FillMail(item.to.name, "Materials", item.to.stacks)
        if n > 0 then ns.Print(("%d of %d stacks for %s are in the letter. Look it over and click Send."):format(n, #item.to.stacks, item.to.name))
        else ns.Print("The letter could not be filled in. Open the Send Mail tab and try again.") end
    end })

local function drawMail()
    if not open.mail or not ns.Option("mailCard") or not UI.EnsureData() then return mail:Hide() end
    local rows = {}
    for _, p in ipairs(ns.Crafters.ToSend()) do
        rows[#rows + 1] = { to = p, icon = p.items[1].item, text = "Write to " .. p.name, note = p.text }
    end
    if #rows == 0 then return mail:Hide() end
    mail:Draw("For your characters", rows, "A click fills in the letter; you send it", 6)
end

-- The bank -----------------------------------------------------------------------------------------------

local bank = UI.Panel.New({ name = "ForeverCompendiumBankCard", pos = "bankPos", window = window("BankFrame", "bank"), anchor = aside,
    fold = "bankFolded", art = "item", count = function(items) return items[1].all and #items - 1 or #items end,
    onClick = function(item)
        for _, row in ipairs(item.all or { item.row }) do ns.Game.TakeFromBank(row.item, row.count) end
    end })

local function drawBank()
    if not open.bank or not ns.Option("bankCard") or not UI.EnsureData() then return bank:Hide() end
    local found, rows = ns.Crafters.FromBank(), {}
    if #found == 0 then return bank:Hide() end
    if #found > 1 then rows[1] = { all = found, art = "item", text = "Take all of these", note = #found .. " materials" } end
    for _, row in ipairs(found) do
        rows[#rows + 1] = { row = row, icon = row.item, text = "Take " .. row.count .. " " .. ns.Recipes.ItemName(row.item), note = row.why }
    end
    bank:Draw("In your bank", rows, "A click takes whole stacks", 8)
end

-- The trainer ---------------------------------------------------------------------------------------------

local trainer = UI.Panel.New({ name = "ForeverCompendiumTrainerCard", pos = "trainerPos", window = window("ClassTrainerFrame"), anchor = aside,
    onClose = function() open.trainer = nil end,
    onClick = function(item) ns.Game.SelectService(item.index) end })

local function drawTrainer()
    if not open.trainer or not ns.Option("trainerCard") or not UI.EnsureData() then return trainer:Hide() end
    local found, others = ns.Crafters.LearnNow(ns.Game.TrainerServices())
    if #found == 0 then return trainer:Hide() end
    local rows = {}
    for _, r in ipairs(found) do
        local made = (ns.Recipes.Get(r.spell) or {}).makes
        rows[#rows + 1] = { index = r.index, icon = made, art = "recipe", text = "Learn " .. r.name,
            note = ("Your guide makes it from %d to %d"):format(r.from, r.to) .. (r.cost > 0 and ", " .. ns.Prices.Format(r.cost) or "") }
    end
    trainer:Draw("Learn this now", rows, others > 0 and others .. " more here can wait" or "A click selects it in the list", 6)
end

-- The vendor ------------------------------------------------------------------------------------------------

local vendor = UI.Panel.New({ name = "ForeverCompendiumSellCard", pos = "sellPos", window = window("MerchantFrame"), anchor = aside,
    onClose = function() open.vendor = nil end,
    onClick = function(item, button)
        if button == "RightButton" then
            ns.Selling.SetMark(item.offer.item, "keep")
            ns.Print(item.offer.name .. " is never sold from now on. /fc keep and its name undoes that.")
        else ns.Selling.Sell(item.offer.stacks) end
        Side.Refresh()
    end })

local function drawVendor()
    if not open.vendor or not ns.Option("sellCard") or not UI.EnsureData() then return vendor:Hide() end
    local rows = {}
    for _, o in ipairs(ns.Selling.Offers()) do
        rows[#rows + 1] = { offer = o, icon = o.item, text = (o.count > 1 and o.count .. " " or "") .. o.name, note = "Sell for " .. ns.Prices.Format(o.worth) }
    end
    if #rows == 0 then return vendor:Hide() end
    vendor:Draw("You could sell these too", rows, "Click: sell. Right-click: never", 7)
end

-- What is being collected -----------------------------------------------------------------------------------

local goalsHidden
local goals = UI.Panel.New({ name = "ForeverCompendiumGoalCard", pos = "goalPos",
    anchor = function(frame) frame:SetPoint("RIGHT", UIParent, "RIGHT", -ns.Theme.space.xl, -120) end,
    onClose = function() goalsHidden = true end,
    onClick = function(item) UI.Open("item", item.icon) end })

local function drawGoals()
    if #ns.State.Mine("goals") == 0 or not ns.Option("goalCard") or goalsHidden or not UI.EnsureData() then return goals:Hide() end
    local rows = {}
    for _, g in ipairs(ns.Goals.List()) do
        rows[#rows + 1] = { icon = g.item, text = g.name, note = g.done and ("Done: %d of %d"):format(g.have, g.want) or ("%d of %d"):format(g.have, g.want) }
    end
    goals:Draw("Collecting", rows, nil, 10)
end

local function goalNews()
    if #ns.State.Mine("goals") == 0 or not UI.EnsureData() then return end
    local news = ns.Goals.News()
    if #news > 0 then UI.Toast.Show("goal", "You have it all", table.concat(news, ", "), "favourites", function() UI.Tracker.Open("goals") end) end
end

-- /fc track: the card is back when something new is on it.
function Side.Collect(item, want)
    if not ns.Goals.Set(item, want) then
        ns.Print("Ten things at a time is the most. Take one off on the Tracker page first.")
        return false
    end
    goalsHidden = nil
    drawGoals()
    return true
end

-- Tracking ---------------------------------------------------------------------------------------------------

local hinted
local function trackHint()
    if not ns.Option("trackHint") or ns.Game.InCombat() or ns.Game.OnTaxi() or ns.Game.Resting() then return end
    local zone = ns.Game.Zone()
    if zone.inInstance or not zone.map or hinted == zone.map then return end
    local find
    for _, p in ipairs(ns.State.Get().professions) do
        if LINES[p.skillLine] and not find and ns.Game.KnowsSpell(p.skillLine == 182 and 2383 or 2580) then find = LINES[p.skillLine] end
    end
    if not find or ns.Game.Tracking(FIND) ~= false then return end
    hinted = zone.map
    UI.Toast.Show("track", find .. " is off", "Turn it on at the minimap", find == "Find Herbs" and "herbalism" or "mining")
end

-- What the game tells us ----------------------------------------------------------------------------------------

function Side.Refresh()
    drawMail()
    drawBank()
    drawTrainer()
    drawVendor()
    drawGoals()
end

local queued
local function soon()
    if queued then return end
    queued = true
    C_Timer.After(.4, function()
        queued = false
        ns.Guarded("the cards", function()
            Side.Refresh()
            goalNews()
        end)
    end)
end
local function follow(shows, hides, name)
    ns.On(shows, function() open[name] = true; soon() end)
    ns.On(hides, function() open[name] = nil; Side.Refresh() end)
end
follow("MAIL_SHOW", "MAIL_CLOSED", "mail")
follow("BANKFRAME_OPENED", "BANKFRAME_CLOSED", "bank")
follow("MERCHANT_SHOW", "MERCHANT_CLOSED", "vendor")
follow("TRAINER_SHOW", "TRAINER_CLOSED", "trainer")
for _, event in ipairs({ "BAG_UPDATE_DELAYED", "TRAINER_UPDATE", "NEW_RECIPE_LEARNED", "PLAYERBANKSLOTS_CHANGED" }) do
    ns.On(event, function()
        if open.mail or open.bank or open.trainer or open.vendor or #ns.State.Mine("goals") > 0 then soon() end
    end)
end
ns.On("PLAYER_LOGIN", soon)
-- a bag window opened, closed or changed its size: is there still room where the card is?
function Side.Moved() if open.mail or open.bank or open.trainer or open.vendor then soon() end end
for _, event in ipairs({ "ZONE_CHANGED_NEW_AREA", "PLAYER_UNGHOST", "PLAYER_CONTROL_GAINED", "PLAYER_UPDATE_RESTING" }) do
    ns.On(event, function()
        if event == "PLAYER_UNGHOST" then hinted = nil end      -- dying turns it off
        C_Timer.After(5, function() ns.Guarded("tracking hint", trackHint) end)
    end)
end
