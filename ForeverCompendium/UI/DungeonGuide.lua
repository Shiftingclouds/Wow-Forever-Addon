local ADDON, ns = ...

-- The dungeon guide: a small panel shown while the character is inside a
-- dungeon (owner's request: "so i know exactly what to do and where to go",
-- and "i just want to see where i am on the map"). One instruction at a
-- time: the next boss, which way it is, a tip; under it the floor's map with
-- the route, the bosses and the player's position marker.
--
-- It follows the run by what the game reports: boss kills tick themselves
-- off, the room name is shown when the game names one, and the "Done, next
-- step" button moves on by hand. A click on a boss on the map makes it the
-- next step. The x hides it until the next visit; /fc dungeon turns the panel
-- off or on for good, while the run is followed either way. It never prints
-- or plays a sound by itself.
local UI = ns.UI or {}
ns.UI = UI
local Guide = {}
UI.DungeonGuide = Guide

local FIRST = "Follow the route from the entrance."
local COMPLETE = "Dungeon complete."
local OFF = "The dungeon guide is off. Type /fc dungeon to turn it on."
local PICK = "Click to make this the next step."

local frame
local dismissed = false
local recovering, selected

local function clock()
    return GetTime and GetTime() or 0
end

-- The clock on the wall, for what is saved: the game's own starts again.
local function wall()
    return type(time) == "function" and time() or clock()
end

-- In a restricted dungeon the game can hide values from addons: hidden is none.
local plain = ns.Game.Plain

local function choose(index)
    selected = index
    frame.legIndex = 1
    Guide.Refresh()
end

local function closeRecovery()
    recovering, selected = nil, nil
    Guide.Refresh()
end

local function enabled()
    return ns.DB().dungeonGuide ~= false
end
Guide.Enabled = enabled

local function savePosition()
    local scale = frame:GetScale()
    ns.DB().guidePos = { x = frame:GetLeft() * scale, y = frame:GetTop() * scale }
end

local function place()
    if frame.dragging then return end
    frame:ClearAllPoints()
    local pos = ns.DB().guidePos
    local x, y = type(pos) == "table" and tonumber(pos.x), type(pos) == "table" and tonumber(pos.y)
    if x and y then
        local scale = frame:GetScale()      -- the place is in the units of the screen
        x, y = UI.ClampPosition(x, y, frame:GetWidth() * scale, frame:GetHeight() * scale, UIParent:GetWidth(), UIParent:GetHeight())
        frame:SetPoint("TOPLEFT", UIParent, "BOTTOMLEFT", x / scale, y / scale)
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
    W.Rim(frame, 11)
    W.Shadow(frame)
    frame:SetWidth(L.helper)
    frame:SetFrameStrata("MEDIUM")
    frame:SetClampedToScreen(true)
    frame:SetMovable(true)
    frame:SetDontSavePosition(true)
    frame:EnableMouse(true)
    frame:RegisterForDrag("LeftButton")
    UI.ScaleWith(frame, "guideScale")
    frame:SetScript("OnDragStart", function(self)
        if ns.Option("locked") then return end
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
        recovering, selected = nil, nil
        frame:Hide()
    end)
    frame.progress = small(W.Text(frame, "", true), "textDim")
    frame.room = small(W.Text(frame, "", true), "textDim")
    frame.last = small(W.Text(frame, "", true), "textDim")
    frame.next = W.Heading(frame, "")
    frame.next:SetWordWrap(true)
    frame.go = W.Text(frame, "")
    frame.go:SetWordWrap(true)
    frame.tip = small(W.Text(frame, ""), "warn")
    frame.hints = {}
    frame.map = UI.DungeonMap.Create(frame, L.helper - 2 * S.s)
    frame.nextButton = W.MainButton(frame, "Done, next step", function() ns.Dungeon.Next(wall()) end, true)
    frame.backButton = W.Button(frame, "Back", function() ns.Dungeon.Back(wall()) end)
    frame.again = W.Button(frame, "Start over", function() Guide.StartOver() end)
    frame.lost = W.Chip(frame, "I'm lost", function() Guide.Lost() end)
    frame.previous = W.Button(frame, "<", function() choose(frame.recovery.previous) end)
    frame.following = W.Button(frame, ">", function() choose(frame.recovery.following) end)
    frame.here = W.MainButton(frame, "I'm here", function()
        local r = frame.recovery
        if r.trail and #r.trail > 1 then
            frame.legIndex = frame.legIndex % #r.trail + 1
            Guide.Refresh()
        elseif r.matched and r.goalIndex and r.goalIndex ~= r.selected then
            choose(r.goalIndex)
        elseif r.matched then
            closeRecovery()
        else
            frame.legIndex = 1
            ns.Dungeon.Locate(recovering, r.selected)
        end
    end, true)
    frame.resume = W.Button(frame, "Resume", closeRecovery)
    frame.reference = small(W.Text(frame, ""), "accent")
    frame.goal = small(W.Text(frame, ""), "text")
    frame.map.onMarker = function(index)
        if recovering then choose(index) else ns.Dungeon.Choose(index, wall()) end
    end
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
    local height = math.max((lines or 1) * L.line, region:GetStringHeight() + S.xs)
    return y - height
end

-- Long text wraps; leave room for two lines past this many characters.
local function linesFor(text)
    return (text and #text > 44) and 2 or 1
end

local function drawRecovery(view, help, y)
    local S, L = ns.Theme.space, ns.Theme.layout
    local choice = help.choice
    frame.legIndex = help.trail and help.trail[frame.legIndex] and frame.legIndex or 1
    local leg = help.trail and help.trail[frame.legIndex]
    local intro = help.matched and "Starting landmark" or "Match a landmark"
    y = line(frame.progress, y, intro .. "  " .. help.selected .. " / " .. help.count)
    local room = view.room and ((view.roomCurrent and "Room  " or "Last room  ") .. view.room)
    y = line(frame.room, y, room or "No room name recorded")
    local kill = help.confirmed and ("Last confirmed kill  " .. help.confirmed.name) or "No confirmed kill yet"
    y = line(frame.last, y, kill, linesFor(kill)) - S.xs
    local title = (choice.stop and (choice.stop .. ". ") or "") .. choice.name
    y = line(frame.next, y, title, #title > 32 and 2 or 1)
    local level = choice.level
    if choice.stop and choice.name ~= view.steps[choice.stop].name then
        level = level .. "  /  " .. view.steps[choice.stop].name
    end
    if leg and #help.trail > 1 then
        level = "Map " .. frame.legIndex .. "/" .. #help.trail .. "   " .. leg.name
    end
    y = line(frame.reference, y, level, linesFor(level))
    y = line(frame.go, y, choice.detail, math.ceil(#choice.detail / 39))
    local goal = help.goal or (view.complete and COMPLETE or "No boss route recorded")
    y = line(frame.goal, y, goal, linesFor(goal))
    local note
    if leg then
        local nextMap = help.trail[frame.legIndex + 1]
        if leg.first == leg.last then   -- one point of the route: no line to follow
            note = nextMap and ("You are at the way to " .. nextMap.name .. ": go through.")
                or ("Marker " .. view.target .. " is right here.")
        else
            note = nextMap and ("Follow the bright route toward " .. nextMap.name .. ".")
                or ("Follow the bright route toward marker " .. view.target .. ".")
        end
    elseif help.matched and choice.stop and choice.stop == view.target then
        note = "This is the current goal. Progress is unchanged."
    elseif help.matched and view.step then
        note = choice.floor == view.step.floor and ("Follow the route toward marker " .. view.target .. ".")
            or "Show goal opens the destination floor."
    elseif view.landmark then
        local from = ns.Landmarks.Get(view.key, ns.Dungeon.Get(view.key), view.landmark)
        note = from and ("From  " .. from.name)
    else
        note = "Use < and > or select a numbered marker."
    end
    y = line(frame.tip, y, note, linesFor(note))
    for _, fs in ipairs(frame.hints) do fs:Hide() end
    frame.map:ClearAllPoints()
    frame.map:SetPoint("TOPLEFT", frame, "TOPLEFT", S.s, y - S.xs)
    frame.map.focusStop, frame.map.leg, frame.map.markerHint = choice.stop, leg, nil
    frame.map:Draw(view, leg and leg.floor or choice.floor)
    y = y - S.xs - frame.map:GetHeight() - S.s
    local label = "I'm here"
    if leg and #help.trail > 1 then
        label = frame.legIndex == #help.trail and "First map" or "Next map"
    elseif help.matched then
        label = help.goalIndex and help.goalIndex ~= help.selected and "Show goal" or "Return"
    end
    frame.here:SetLabel(label)
    frame.previous:SetEnabled(help.count > 1)
    frame.following:SetEnabled(help.count > 1)
    frame.previous:ClearAllPoints()
    frame.previous:SetPoint("TOPLEFT", frame, "TOPLEFT", S.s, y)
    frame.here:ClearAllPoints()
    frame.here:SetPoint("LEFT", frame.previous, "RIGHT", S.xs, 0)
    frame.following:ClearAllPoints()
    frame.following:SetPoint("LEFT", frame.here, "RIGHT", S.xs, 0)
    frame.resume:ClearAllPoints()
    frame.resume:SetPoint("TOPRIGHT", frame, "TOPRIGHT", -S.s, y)
    frame:SetHeight(-y + L.button + S.s)
    place()
end

-- Where to go now. The way from the last boss done where it is known; the
-- entrance only while nothing is done.
local function direction(view)
    if not view.started then return FIRST end
    if view.go then return "Go: " .. view.go end
    return "Follow the route on the map to marker " .. view.target .. "."
end

-- The same in one line for the page Suggested, whatever the state of the run.
function Guide.Direction(view)
    if view.step then return direction(view) end
    return view.complete and COMPLETE or "No boss route recorded"
end

-- A boss picked on a map is the next step.
function Guide.Pick(index)
    ns.Dungeon.Choose(index, wall())
end
Guide.PICK = PICK

local function draw(view)
    local S, L = ns.Theme.space, ns.Theme.layout
    frame.close:ClearAllPoints()
    frame.close:SetPoint("TOPRIGHT", frame, "TOPRIGHT", -S.s, -S.s)
    frame.pageButton:SetLabel(string.upper(view.title))
    frame.pageButton:SetWidth(math.min(frame.pageButton:GetWidth(), L.helper - frame.close:GetWidth() - 3 * S.s))
    frame.pageButton:ClearAllPoints()
    frame.pageButton:SetPoint("TOPLEFT", frame, "TOPLEFT", S.xs, -S.s)
    local y = -S.s - L.navButton - S.xs
    if recovering ~= view.key then recovering, selected = nil, nil end
    local help = recovering and ns.Landmarks.Build(view, selected)
    frame.recovery = help
    for _, b in ipairs({ frame.previous, frame.here, frame.following, frame.resume }) do
        b:SetShown(help ~= nil)
    end
    frame.lost:SetShown(not help and (#view.floors > 0 or #view.steps > 0))
    frame.nextButton:SetShown(not help and view.step ~= nil)
    frame.backButton:SetShown(not help)
    frame.again:SetShown(not help and view.complete)
    if help then return drawRecovery(view, help, y) end
    frame.reference:Hide()
    frame.goal:Hide()
    frame.map.focusStop, frame.map.leg, frame.legIndex, frame.map.markerHint = nil, nil, 1, PICK
    y = line(frame.progress, y, view.total > 0 and (view.done .. " / " .. ns.Dungeon.Bosses(view.total)) or nil)
    y = line(frame.room, y, view.room and ((view.roomCurrent and "You are in: " or "Last room  ") .. view.room) or nil)
    y = line(frame.last, y, view.last and ("Last: " .. view.last) or nil)
    y = y - S.xs

    local step = view.step
    if step then
        y = line(frame.next, y, step.name, 1) - S.xs
        local go = direction(view)
        y = line(frame.go, y, go, linesFor(go))
        local tip = step.note and ("Tip: " .. step.note) or nil
        y = line(frame.tip, y, tip, linesFor(tip))
    else
        y = line(frame.next, y, view.complete and COMPLETE or "No boss route recorded", 1) - S.xs
        frame.go:Hide()
        frame.tip:Hide()
        if view.complete then
            -- up here, not where "Done, next step" was: a second click on that must not start over
            frame.again:ClearAllPoints()
            frame.again:SetPoint("TOPLEFT", frame, "TOPLEFT", S.s, y)
            y = y - L.button - S.s
        end
    end
    for i = 1, math.max(#view.hints, #frame.hints) do
        local hint = view.hints[i]
        local fs = frame.hints[i]
        if hint and not fs then
            fs = small(ns.Widgets.Text(frame, ""), "text")
            frame.hints[i] = fs
        end
        local text = hint and (hint.letters .. ". " .. hint.text) or nil   -- the letters are on the map
        if fs then y = line(fs, y, text, linesFor(text)) end
    end

    y = y - S.xs
    frame.map:ClearAllPoints()
    frame.map:SetPoint("TOPLEFT", frame, "TOPLEFT", S.s, y)
    if view.floor then frame.map:Draw(view, view.floor) end
    y = y - frame.map:GetHeight() - S.s

    frame.nextButton:ClearAllPoints()
    frame.nextButton:SetPoint("TOPLEFT", frame, "TOPLEFT", S.s, y)
    frame.backButton:ClearAllPoints()
    frame.backButton:SetPoint("TOPRIGHT", frame, "TOPRIGHT", -S.s, y)
    frame.lost:ClearAllPoints()
    frame.lost:SetPoint("RIGHT", frame.backButton, "LEFT", -S.xs, 0)
    y = y - L.button - S.s
    frame:SetHeight(-y)
    place()
end

local function refresh()
    local view = enabled() and not dismissed and ns.Dungeon.View(clock()) or nil
    if not view then
        recovering, selected = nil, nil
        if frame then frame:Hide() end
        return
    end
    if not frame then build() end
    draw(view)
    frame:Show()
end

function Guide.Lost()
    local key = ns.Dungeon.Current()
    if not enabled() then
        ns.Print(OFF)
        return
    end
    if not key then
        ns.Print("Open the dungeon guide inside a supported dungeon to find a landmark.")
        return
    end
    dismissed = false
    recovering, selected = key, nil
    Guide.Refresh()
end

function Guide.Refresh()
    local ok, err = pcall(refresh)
    if not ok then
        if frame then frame:Hide() end
        ns.ReportOnce("dungeon guide|" .. tostring(err),
            "Forever Compendium: error drawing the dungeon guide: " .. tostring(err))
    end
end

-- Tell the run where the character is: the instance, and what the game shows
-- there, which can tell the wings of one instance apart.
local function locate(instance)
    local zone, text = ns.Game.Zone(), plain(ns.Game.SubZone())
    local key = ns.Dungeon.Enter(instance,
        { map = plain(zone.map), name = plain(zone.instanceName), room = text }, wall())
    if not key then return end
    local trail = recovering == key and frame and frame.recovery and frame.recovery.trail
    if trail then
        -- Auto-select only a uniquely named floor. In particular, the
        -- Courtyard can occur twice on a single route through Shadowfang.
        local match
        for i, leg in ipairs(trail) do
            if leg.name == text then
                if match then match = nil break end
                match = i
            end
        end
        if match then frame.legIndex = match end
    end
    if ns.Dungeon.Room(text, clock(), trail) then
        C_Timer.After(ns.Dungeon.ROOM_TTL, Guide.Refresh)
    end
end

local function roomChanged()
    local instance = ns.Dungeon.Current() and ns.Game.Instance()
    if instance then locate(instance) end
end

-- Look at where the character is: inside a dungeon the data knows, the run
-- starts (or carries on) and the guide shows; anywhere else it goes away. With
-- the panel turned off the run is followed all the same, for the window.
function Guide.Check()
    local instance = ns.Game.Instance()
    if instance and UI.EnsureData() then
        locate(instance)
    else
        dismissed = false   -- outside: the next visit shows it again
        ns.Dungeon.Leave(wall())
    end
    Guide.Refresh()
end

-- "Start over": a new run of the dungeon the character is in.
function Guide.StartOver()
    ns.Dungeon.Reset()
    Guide.Check()
end

ns.Dungeon.OnChange(Guide.Refresh)
ns.On("PLAYER_ENTERING_WORLD", Guide.Check)
ns.On("ZONE_CHANGED_NEW_AREA", Guide.Check)

-- The game reports the start and the end of a boss fight: encounter ID, name,
-- difficulty, group size, and at the end 1 when the boss died.
ns.On("ENCOUNTER_START", function(encounterID)
    roomChanged()   -- the map as it is now, before the boss confirms or disproves it
    ns.Dungeon.BossPulled(plain(encounterID), wall())
end)
ns.On("ENCOUNTER_END", function(encounterID, _, _, _, success)
    success = plain(success)
    if success == 1 or success == true then ns.Dungeon.BossKilled(plain(encounterID), wall()) end
end)
ns.On("BOSS_KILL", function(encounterID) ns.Dungeon.BossKilled(plain(encounterID), wall()) end)

-- "Deadmines has been reset."
ns.On("CHAT_MSG_SYSTEM", function(text) ns.Dungeon.SystemMessage(plain(text)) end)

ns.On("ZONE_CHANGED", roomChanged)
ns.On("ZONE_CHANGED_INDOORS", roomChanged)

-- someone joined or left: the map's group markers follow
ns.On("GROUP_ROSTER_UPDATE", function()
    if frame and frame:IsShown() then Guide.Refresh() end
end)

-- the dots on the map are drawn with colour numbers: draw again in a new theme
ns.Widgets.OnRepaint(function() Guide.Refresh() end)
