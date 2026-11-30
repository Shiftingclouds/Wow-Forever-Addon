local ADDON, ns = ...

-- The dungeon guide: a small panel shown while the character is inside a
-- dungeon (owner's request: "so i know exactly what to do and where to go",
-- and "i just want to see where i am on the map"). One instruction at a
-- time: the next boss, which way it is, a tip; under it the floor's map with
-- the route, the bosses and the player's position marker.
--
-- It follows the run by what the game reports: boss kills tick themselves
-- off, the room name is shown when the game names one, and the "Done, next
-- step" button moves on by hand. The x hides it until the next visit;
-- /fc dungeon turns it off or on for good. It never prints or plays a sound.
local UI = ns.UI or {}
ns.UI = UI
local Guide = {}
UI.DungeonGuide = Guide

local FIRST = "Follow the route from the entrance."
local COMPLETE = "Dungeon complete."

local frame
local dismissed = false

local function enabled()
    return ns.DB().dungeonGuide ~= false
end

local function savePosition()
    ns.DB().guidePos = { x = frame:GetLeft(), y = frame:GetTop() }
end

local function place()
    if frame.dragging then return end
    frame:ClearAllPoints()
    local pos = ns.DB().guidePos
    local x, y = type(pos) == "table" and tonumber(pos.x), type(pos) == "table" and tonumber(pos.y)
    if x and y then
        x, y = UI.ClampPosition(x, y, frame:GetWidth(), frame:GetHeight(), UIParent:GetWidth(), UIParent:GetHeight())
        frame:SetPoint("TOPLEFT", UIParent, "BOTTOMLEFT", x, y)
    else
        frame:SetPoint("RIGHT", UIParent, "RIGHT", -ns.Theme.space.xl * 8, 0)
    end
end

local function small(fs, colorName)
    ns.Widgets.Font(fs, "body", "small")
    ns.Widgets.TextColor(fs, colorName)
    fs:SetWordWrap(true)
    return fs
end

local function build()
    local T, W = ns.Theme, ns.Widgets
    local L, S = T.layout, T.space
    frame = CreateFrame("Frame", "ForeverCompendiumDungeonGuide", UIParent)
    frame.shape = W.Rounded(frame, "window", "bg")
    frame:SetWidth(L.helper)
    frame:SetFrameStrata("MEDIUM")
    frame:SetClampedToScreen(true)
    frame:SetMovable(true)
    frame:SetDontSavePosition(true)
    frame:EnableMouse(true)
    frame:RegisterForDrag("LeftButton")
    frame:SetScript("OnDragStart", function(self)
        self.dragging = true
        self:StartMoving()
    end)
    frame:SetScript("OnDragStop", function(self)
        self:StopMovingOrSizing()
        self.dragging = false
        savePosition()
    end)
    frame:Hide()

    -- the dungeon's name opens its page in the Compendium
    frame.pageButton = W.NavButton(frame, "", function()
        local key = ns.Dungeon.Current()
        if key then UI.Open("dungeon", key) end
    end)
    frame.close = W.Chip(frame, "x", function()
        dismissed = true
        frame:Hide()
    end)
    frame.progress = small(W.Text(frame, "", true), "textDim")
    frame.room = small(W.Text(frame, "", true), "textDim")
    frame.last = small(W.Text(frame, "", true), "textDim")
    frame.next = W.Heading(frame, "")
    frame.next:SetWordWrap(false)
    frame.go = W.Text(frame, "")
    frame.go:SetWordWrap(true)
    frame.tip = small(W.Text(frame, ""), "warn")
    frame.hints = {}
    frame.map = UI.DungeonMap.Create(frame, L.helper - 2 * S.s)
    frame.nextButton = W.RedButton(frame, "Done, next step", function() ns.Dungeon.Next() end)
    frame.backButton = W.Button(frame, "Back", function() ns.Dungeon.Back() end)
end

-- Anchor a full-width text at y (from the top); returns the y below it.
-- lines: how many lines of text to leave room for.
local function line(region, y, text, lines)
    local S, L = ns.Theme.space, ns.Theme.layout
    if text == nil or text == "" then
        region:Hide()
        return y
    end
    region:SetText(text)
    region:ClearAllPoints()
    region:SetPoint("TOPLEFT", frame, "TOPLEFT", S.s, y)
    region:SetPoint("TOPRIGHT", frame, "TOPRIGHT", -S.s, y)
    region:Show()
    return y - (lines or 1) * L.line
end

-- Long text wraps; leave room for two lines past this many characters.
local function linesFor(text)
    return (text and #text > 44) and 2 or 1
end

local function draw(view)
    local S, L = ns.Theme.space, ns.Theme.layout
    frame.close:ClearAllPoints()
    frame.close:SetPoint("TOPRIGHT", frame, "TOPRIGHT", -S.s, -S.s)
    frame.pageButton:SetLabel(string.upper(view.title))
    frame.pageButton:ClearAllPoints()
    frame.pageButton:SetPoint("TOPLEFT", frame, "TOPLEFT", S.xs, -S.s)
    local y = -S.s - L.navButton - S.xs
    y = line(frame.progress, y, view.done .. " / " .. view.total .. " bosses")
    y = line(frame.room, y, view.room and ("You are in: " .. view.room) or nil)
    y = line(frame.last, y, view.last and ("Last: " .. view.last) or nil)
    y = y - S.xs

    local step = view.step
    if step then
        y = line(frame.next, y, step.name, 1) - S.xs
        local go = step.go and ("Go: " .. step.go) or FIRST
        y = line(frame.go, y, go, linesFor(go))
        local tip = step.note and ("Tip: " .. step.note) or nil
        y = line(frame.tip, y, tip, linesFor(tip))
    else
        y = line(frame.next, y, COMPLETE, 1) - S.xs
        frame.go:Hide()
        frame.tip:Hide()
    end
    for i = 1, math.max(#view.hints, #frame.hints) do
        local hint = view.hints[i]
        local fs = frame.hints[i]
        if hint and not fs then
            fs = small(ns.Widgets.Text(frame, ""), "text")
            frame.hints[i] = fs
        end
        if fs then y = line(fs, y, hint and hint.text or nil, linesFor(hint and hint.text)) end
    end

    y = y - S.xs
    frame.map:ClearAllPoints()
    frame.map:SetPoint("TOPLEFT", frame, "TOPLEFT", S.s, y)
    if view.floor then frame.map:Draw(view, view.floor) end
    y = y - frame.map:GetHeight() - S.s

    frame.nextButton:SetShown(step ~= nil)
    frame.nextButton:ClearAllPoints()
    frame.nextButton:SetPoint("TOPLEFT", frame, "TOPLEFT", S.s, y)
    frame.backButton:ClearAllPoints()
    frame.backButton:SetPoint("TOPRIGHT", frame, "TOPRIGHT", -S.s, y)
    y = y - L.button - S.s
    frame:SetHeight(-y)
    place()
end

local function refresh()
    local view = enabled() and not dismissed and ns.Dungeon.View() or nil
    if not view then
        if frame then frame:Hide() end
        return
    end
    if not frame then build() end
    draw(view)
    frame:Show()
end

function Guide.Refresh()
    local ok, err = pcall(refresh)
    if not ok then
        if frame then frame:Hide() end
        ns.ReportOnce("dungeon guide|" .. tostring(err),
            "Forever Compendium: error drawing the dungeon guide: " .. tostring(err))
    end
end

-- Look at where the character is: inside a dungeon the data knows, the run
-- starts (or carries on) and the guide shows; anywhere else it goes away.
function Guide.Check()
    local instance = enabled() and ns.Game.Instance() or nil
    if instance and UI.EnsureData() then
        if ns.Dungeon.Enter(instance) then
            ns.Dungeon.Room(ns.Game.SubZone())
        end
    else
        dismissed = false   -- outside: the next visit shows it again
        ns.Dungeon.Leave()
    end
    Guide.Refresh()
end

ns.Dungeon.OnChange(Guide.Refresh)
ns.On("PLAYER_ENTERING_WORLD", Guide.Check)
ns.On("ZONE_CHANGED_NEW_AREA", Guide.Check)

-- The game reports the end of a boss fight: encounter ID, name, difficulty,
-- group size, and 1 when the boss died.
ns.On("ENCOUNTER_END", function(encounterID, _, _, _, success)
    if success == 1 or success == true then ns.Dungeon.BossKilled(encounterID) end
end)
ns.On("BOSS_KILL", function(encounterID) ns.Dungeon.BossKilled(encounterID) end)

local function roomChanged()
    if ns.Dungeon.Current() then ns.Dungeon.Room(ns.Game.SubZone()) end
end
ns.On("ZONE_CHANGED", roomChanged)
ns.On("ZONE_CHANGED_INDOORS", roomChanged)

-- someone joined or left: the map's group markers follow
ns.On("GROUP_ROSTER_UPDATE", function()
    if frame and frame:IsShown() then Guide.Refresh() end
end)

-- the dots on the map are drawn with colour numbers: draw again in a new theme
ns.Widgets.OnRepaint(function() Guide.Refresh() end)
