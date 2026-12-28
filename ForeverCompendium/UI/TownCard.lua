local ADDON, ns = ...

-- The town checklist on the screen: a small card that comes when the character walks into a town where
-- there is something to do, and goes when nothing is left or they leave. A click on a line pins the
-- place. The x puts it away until the next visit; /fc town brings it back. Never in a fight, a dungeon
-- or on a flight.
local UI = ns.UI
local Card = {}
UI.TownCard = Card

local LOOK = 2              -- seconds between two looks at where the character is
local FIRST_LOOK = 12       -- seconds after login before the data is read for it
local PICTURE = { handin = "favourites", take = "zone", train = "professions", buy = "gold", bank = "item",
    repair = "blacksmithing", sell = "recent" }

local town, dismissed, ready
local pin           -- the line pinned last

function Card.On() return not ns.DB().townOff end

local card = UI.Panel.New({ name = "ForeverCompendiumTownCard", pos = "townPos",
    anchor = function(frame) frame:SetPoint("LEFT", UIParent, "LEFT", ns.Theme.space.xl, 60) end,
    chosen = function(item) return pin ~= nil and pin == item.text end,
    onClose = function() dismissed = town and town.key end,
    -- left: pin it; right: its page in the Compendium
    onClick = function(item, button)
        if button == "RightButton" then
            if item.page then UI.Open(item.page, item.id) end
        elseif item.place and ns.Waypoint.Place(item.place.map, item.place.x, item.place.y, item.place.who or item.text) then
            pin = item.text
        end
    end })

local function draw(rows)
    for _, row in ipairs(rows) do row.art = PICTURE[row.kind] end
    local shown = math.min(ns.Option("townRows"), #rows)
    card:Draw("Before you leave " .. town.name, rows,
        #rows > shown and "And " .. #rows - shown .. " more once these are done" or "Click a line to pin the place", shown)
end

function Card.Hide() card:Hide() end

function Card.Refresh()
    if not Card.On() or not town or dismissed == town.key or ns.Game.OnTaxi() then
        card:Hide()
        return
    end
    -- one that is there stays in a fight, a new one waits for its end
    if ns.Game.InCombat() then
        if ns.Option("fightHide") then card:Hide() end
        return
    end
    local rows = ns.Town.List(town)
    if #rows == 0 then
        card:Hide()
        return
    end
    draw(rows)
end

-- Where is the character? A town they came into is a new visit.
function Card.Look()
    if not Card.On() or not ready or ns.Game.InCombat() then return end
    local now = ns.Town.At(ns.Game.Zone(), town)
    if (now and now.key) == (town and town.key) then return end
    if not now or now.key ~= dismissed then dismissed = nil end
    town, pin = now, nil
    Card.Refresh()
end

-- /fc town: the list for where the character stands, also after the x.
function Card.Show()
    if not UI.EnsureData() then return end
    ready, dismissed = true, nil
    if not Card.On() then
        ns.DB().townOff = nil
        Card.Watch()
    end
    town = ns.Town.At(ns.Game.Zone(), town)
    if not town then ns.Print("You are not in a town the Compendium knows.") return end
    Card.Refresh()
    if not card:Shown() then ns.Print("Nothing left to do in " .. town.name .. ".") end
end

function Card.Toggle()
    ns.DB().townOff = Card.On() or nil
    if Card.On() then ready = UI.EnsureData() and true or false end
    Card.Watch()
    town = nil
    Card.Look()
    Card.Refresh()
end

-- The data is read a moment after login, when nothing else is going on.
local function start()
    if ready or not Card.On() then return end
    local zone = ns.Game.Zone()
    if ns.Game.InCombat() or (zone and zone.inInstance) then return end
    ready = UI.EnsureData() and true or false
end

local watch, since = CreateFrame("Frame"), -FIRST_LOOK
local function look(_, elapsed)
    since = since + elapsed
    if since < LOOK then return end
    since = 0
    ns.Guarded("town checklist", function()
        start()
        Card.Look()
    end)
end
-- switched off it costs nothing
function Card.Watch() watch:SetScript("OnUpdate", Card.On() and look or nil) end
ns.On("PLAYER_LOGIN", Card.Watch)

local queued
local function changed()
    if queued or not town then return end
    queued = true
    C_Timer.After(.6, function()
        queued = false
        ns.Guarded("town checklist", Card.Refresh)
    end)
end
for _, event in ipairs({ "QUEST_ACCEPTED", "QUEST_TURNED_IN", "QUEST_REMOVED", "UNIT_QUEST_LOG_CHANGED", "BAG_UPDATE_DELAYED",
        "NEW_RECIPE_LEARNED", "SKILL_LINES_CHANGED", "UPDATE_INVENTORY_DURABILITY", "PLAYER_LEVEL_UP", "PLAYER_REGEN_ENABLED",
        "PLAYER_CONTROL_GAINED" }) do
    ns.On(event, changed)
end
