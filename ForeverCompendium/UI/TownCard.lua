local ADDON, ns = ...

-- The town checklist on the screen: a small card that comes when the character walks into a town where
-- there is something to do, and goes when nothing is left or they leave. A click on a line pins the
-- place. The x puts it away until the next visit; /fc town brings it back. Never in a fight, a dungeon
-- or on a flight.
local UI = ns.UI
local Card = {}
UI.TownCard = Card

local ROW = 42
local LOOK = 2              -- seconds between two looks at where the character is
local FIRST_LOOK = 12       -- seconds after login before the data is read for it
local PICTURE = { handin = "favourites", take = "zone", train = "professions", buy = "gold", bank = "item",
    repair = "blacksmithing", sell = "recent" }

local frame, town, dismissed, ready
local pin           -- the line pinned last

function Card.On() return not ns.DB().townOff end

local function place()
    if frame.dragging then return end
    frame:ClearAllPoints()
    local pos = ns.DB().townPos
    local x, y = type(pos) == "table" and tonumber(pos.x), type(pos) == "table" and tonumber(pos.y)
    if x and y then
        local scale = frame:GetScale()      -- the place is in the units of the screen
        x, y = UI.ClampPosition(x, y, frame:GetWidth() * scale, frame:GetHeight() * scale, UIParent:GetWidth(), UIParent:GetHeight())
        frame:SetPoint("TOPLEFT", UIParent, "BOTTOMLEFT", x / scale, y / scale)
    else
        frame:SetPoint("LEFT", UIParent, "LEFT", ns.Theme.space.xl, 60)
    end
end

local function buildRow(i)
    local W, S = ns.Widgets, ns.Theme.space
    local row = CreateFrame("Button", nil, frame)
    row:SetHeight(ROW - 4)
    row:SetPoint("TOPLEFT", frame, "TOPLEFT", S.s, -38 - (i - 1) * ROW)
    row:SetPoint("TOPRIGHT", frame, "TOPRIGHT", -S.s, -38 - (i - 1) * ROW)
    row:RegisterForClicks("LeftButtonUp", "RightButtonUp")
    row.shape = W.Rounded(row, "card", "panel", "border")
    W.Rim(row, 8)
    row.icon = W.GlowIcon(row, 24)
    row.icon:SetPoint("LEFT", row, "LEFT", S.s, 0)
    row.icon:Follow(row)
    row.text = W.Text(row, "")
    W.Font(row.text, "strong", "body")
    row.note = W.Text(row, "", true)
    W.Font(row.note, "body", "small")
    for fs, y in pairs({ [row.text] = -4, [row.note] = -20 }) do
        fs:SetWordWrap(false)
        fs:SetPoint("TOPLEFT", row, "TOPLEFT", 2 * S.s + 26, y)
        fs:SetPoint("TOPRIGHT", row, "TOPRIGHT", -S.s, y)
    end
    local function paint(over)
        local on = pin ~= nil and row.item ~= nil and pin == row.item.text
        row.shape:Color(on and "selected" or over and "panelAlt" or "panel", on and "accent" or over and "btnBorderHover" or "border")
        row.rim:Strong(on)
    end
    row.Paint = paint
    row:SetScript("OnEnter", function() paint(true) end)
    row:SetScript("OnLeave", function() paint(false) end)
    -- left: pin it; right: its page in the Compendium
    row:SetScript("OnClick", function(self, button)
        local item = self.item
        if button == "RightButton" then
            if item.page then UI.Open(item.page, item.id) end
            return
        end
        if item.place and ns.Waypoint.Place(item.place.map, item.place.x, item.place.y, item.place.who or item.text) then
            pin = item.text
            for _, other in ipairs(frame.rows) do other.Paint(false) end
        end
    end)
    return row
end

local function build()
    local T, W = ns.Theme, ns.Widgets
    local S = T.space
    frame = CreateFrame("Frame", "ForeverCompendiumTownCard", UIParent)
    frame.shape = W.Rounded(frame, "window", "bg")
    W.Rim(frame, 11)
    W.Shadow(frame)
    frame:SetWidth(T.layout.helper)
    frame:SetFrameStrata("MEDIUM")
    UI.ScaleWith(frame, "townScale")
    frame:SetClampedToScreen(true)
    frame:SetMovable(true)
    frame:SetDontSavePosition(true)
    frame:EnableMouse(true)
    frame:RegisterForDrag("LeftButton")
    frame:SetScript("OnDragStart", function(self)
        if ns.Option("locked") then return end
        self.dragging = true
        self:StartMoving()
    end)
    frame:SetScript("OnDragStop", function(self)
        self:StopMovingOrSizing()
        self.dragging = false
        local scale = self:GetScale()
        ns.DB().townPos = { x = self:GetLeft() * scale, y = self:GetTop() * scale }
    end)
    frame:Hide()
    frame.close = W.Chip(frame, "x", function()
        dismissed = town and town.key
        frame:Hide()
    end)
    frame.close:SetPoint("TOPRIGHT", frame, "TOPRIGHT", -S.s, -S.s)
    frame.title = W.Heading(frame, "")
    frame.title:SetWordWrap(false)
    frame.title:SetPoint("TOPLEFT", frame, "TOPLEFT", S.m, -S.s - 2)
    frame.title:SetPoint("TOPRIGHT", frame.close, "TOPLEFT", -S.s, -2)
    frame.more = W.Text(frame, "", true)
    W.Font(frame.more, "body", "small")
    frame.more:SetWordWrap(false)
    frame.rows = {}
end

local function draw(rows)
    if not frame then build() end
    frame.title:SetText("Before you leave " .. town.name)
    local shown = math.min(ns.Option("townRows"), #rows)
    for i = 1, math.max(shown, #frame.rows) do
        local row, item = frame.rows[i], i <= shown and rows[i] or nil
        if item then
            if not row then
                row = buildRow(i)
                frame.rows[i] = row
            end
            row.item = item
            row.icon:SetPainted(PICTURE[item.kind])
            row.text:SetText(item.text)
            row.note:SetText(item.note)
            row.Paint(false)
        end
        row:SetShown(item ~= nil)
    end
    local y = -38 - shown * ROW
    frame.more:ClearAllPoints()
    frame.more:SetPoint("TOPLEFT", frame, "TOPLEFT", ns.Theme.space.m, y)
    frame.more:SetPoint("TOPRIGHT", frame, "TOPRIGHT", -ns.Theme.space.m, y)
    frame.more:SetText(#rows > shown and "And " .. #rows - shown .. " more once these are done" or "Click a line to pin the place")
    frame:SetHeight(-y + 24)
    place()
    frame:Show()
end

function Card.Hide()
    if frame then frame:Hide() end
end

function Card.Refresh()
    if not Card.On() or not town or dismissed == town.key or ns.Game.OnTaxi() then
        if frame then frame:Hide() end
        return
    end
    -- one that is there stays in a fight, a new one waits for its end
    if ns.Game.InCombat() then
        if frame and ns.Option("fightHide") then frame:Hide() end
        return
    end
    local rows = ns.Town.List(town)
    if #rows == 0 then
        if frame then frame:Hide() end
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
    if not frame or not frame:IsShown() then ns.Print("Nothing left to do in " .. town.name .. ".") end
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
