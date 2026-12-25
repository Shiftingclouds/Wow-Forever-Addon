local ADDON, ns = ...

-- A dungeon floor drawn as a map: the game's own map art, the route, the
-- bosses as numbered markers, and where the player and the group stand.
--
-- Where the game has no map art for a floor (the dungeons new in WoW: Forever
-- have none), the map is made of the game's minimap pictures of it instead:
-- the data pack says which of the game's files they are and where each lies
-- (a table from Forever Dungeon Routes, GPL-3.0-or-later; no picture is shipped).
--
-- An addon cannot read the player's position inside a dungeon. The game can
-- draw it, though: a "UnitPositionFrame" is a map layer of the game's own
-- that shows units where they stand on a given map. One is laid exactly over
-- this map, so the marker appears on our route without the addon ever
-- learning where it is. (The technique is the one OpenMap uses, MIT licence.)
-- It needs the game to have a map of the floor; where it has none, or the
-- layer cannot be made, the map says so and the route is still drawn.
local UI = ns.UI or {}
ns.UI = UI
local Map = {}
UI.DungeonMap = Map

local ASPECT = 668 / 1002                       -- height / width of every floor map
Map.ASPECT = ASPECT
local DOT = "Interface\\WorldMap\\WorldMapPartyIcon"   -- a round marker, not a pointing arrow
local PLAYER_SIZE, GROUP_SIZE, MARKER, TIP = 18, 12, 16, 14
local NO_MAP = "The game has no map picture of this floor: only the route is drawn, and your position cannot be shown."
local NO_LAYER = "The game will not draw your position here: follow the steps."
local NO_POSITION = "The game cannot show where you are on this floor: follow the steps."

local function floorInfo(view, floor)
    for i = 1, #view.floors do
        if view.floors[i].map == floor then return view.floors[i] end
    end
    return nil
end

-- The game's map art, as a grid of tiles scaled to the map's width.
local function drawArt(m, art)
    local count = 0
    if art then
        local scale = m:GetWidth() / art.width
        local size = art.tileWidth * scale
        for i = 1, #art.tiles do
            local tile = m.tiles[i]
            if not tile then
                tile = m:CreateTexture(nil, "BACKGROUND")
                m.tiles[i] = tile
            end
            local col, row = (i - 1) % art.cols, math.floor((i - 1) / art.cols)
            tile:ClearAllPoints()
            tile:SetPoint("TOPLEFT", m, "TOPLEFT", col * size, -row * art.tileHeight * scale)
            tile:SetSize(size, art.tileHeight * scale)
            tile:SetTexture(art.tiles[i])
            tile:Show()
            count = i
        end
    end
    for i = count + 1, #m.tiles do m.tiles[i]:Hide() end
    m.card:SetShown(art == nil)   -- a plain card behind the route when there is no art
end

-- The game's minimap pictures of the floor, each placed by fractions of the
-- map: { file, x, y, width, height, eight texture coordinates, draw level }.
-- Higher parts of a building are drawn over lower ones.
local function drawMinimap(m, parts)
    local count = 0
    if parts then
        local w, h = m:GetWidth(), m:GetHeight()
        for i = 1, #parts do
            local p, t = parts[i], m.minis[i]
            if not t then
                t = m:CreateTexture(nil, "BACKGROUND")
                m.minis[i] = t
            end
            -- clear beyond the picture's own edges, where it is turned
            t:SetTexture(p[1], "CLAMPTOBLACKADDITIVE", "CLAMPTOBLACKADDITIVE", "TRILINEAR")
            t:SetTexCoord(p[6], p[7], p[8], p[9], p[10], p[11], p[12], p[13])
            t:SetDrawLayer("BACKGROUND", math.max(-8, math.min(7, p[14] or 0)))
            t:ClearAllPoints()
            t:SetPoint("TOPLEFT", m, "TOPLEFT", p[2] * w, -p[3] * h)
            t:SetSize(p[4] * w, p[5] * h)
            t:Show()
            count = i
        end
    end
    for i = count + 1, #m.minis do m.minis[i]:Hide() end
end

-- The route lines of this floor: the main route bright, side paths dim.
local function drawRoute(m, view, floor)
    local W = ns.Widgets
    local w, h = m:GetWidth(), m:GetHeight()
    local used = 0
    for _, path in ipairs(view.paths) do
        if path.floor == floor then
            local main = path.kind == "main"
            local pts = path.pts
            for j = 1, #pts - 3, 2 do
                used = used + 1
                local line = m.lines[used]
                if not line then
                    line = m:CreateLine(nil, "ARTWORK")
                    m.lines[used] = line
                end
                line:SetStartPoint("TOPLEFT", m, pts[j] * w, -pts[j + 1] * h)
                line:SetEndPoint("TOPLEFT", m, pts[j + 2] * w, -pts[j + 3] * h)
                local lit = main
                if m.leg then
                    lit = path == m.leg.path and j >= m.leg.first and j < m.leg.last
                end
                line:SetThickness(lit and (m.leg and 3 or 2) or 1)
                W.LineColor(line, lit and "accent" or "textDim")
                line:Show()
            end
        end
    end
    for i = used + 1, #m.lines do m.lines[i]:Hide() end
end

-- Pointing at a marker names its boss and gives the tip from the step list.
local function showStep(k)
    local tip, step = _G.GameTooltip, k.step
    if not (tip and step) then return end
    local W = ns.Widgets
    local r, g, b = W.Color("text")
    tip:SetOwner(k, "ANCHOR_RIGHT")
    tip:SetText(step.index .. ". " .. (step.name or ""), r, g, b)
    if step.note then
        r, g, b = W.Color("textDim")
        tip:AddLine(step.note, r, g, b, true)
    end
    local m = k:GetParent()
    if m.markerHint and not (k.done or k.target) then
        r, g, b = W.Color("accent")
        tip:AddLine(m.markerHint, r, g, b, true)
    end
    tip:Show()
end

local function showTip(k)
    local tip = _G.GameTooltip
    if not tip then return end
    local r, g, b = ns.Widgets.Color("text")
    tip:SetOwner(k, "ANCHOR_RIGHT")
    tip:SetText(k.letter .. ". " .. k.text, r, g, b, 1, true)
    tip:Show()
end

local function hideStep(k)
    local tip = _G.GameTooltip
    if tip and tip:IsOwned(k) then tip:Hide() end
end

local function buildMarker(m)
    local W = ns.Widgets
    local k = CreateFrame("Button", nil, m)
    k:SetSize(MARKER, MARKER)
    k.shape = W.Rounded(k, "tag", "bg", "btnBorder")
    k.label = W.Text(k, "")
    W.Font(k.label, "strong", "small")
    k.label:SetPoint("CENTER", k, "CENTER", 0, 0)
    k:EnableMouse(true)
    k:SetScript("OnEnter", showStep)
    k:SetScript("OnLeave", hideStep)
    k:SetScript("OnClick", function(self)
        if m.onMarker and self.step then m.onMarker(self.step.index) end
    end)
    k:SetScript("OnHide", hideStep)
    return k
end

-- Where a marker for x, y goes: there, or beside one that it would mostly cover, on the
-- side it leans to. taken: the places given out so far on this floor.
local COVERS = MARKER * 2 / 3
local function freeSpot(m, taken, x, y)
    local step
    for _ = 1, 10 do
        local on
        for _, t in ipairs(taken) do
            if math.abs(t.x - x) < COVERS and math.abs(t.y - y) < COVERS then on = t break end
        end
        if not on then break end
        step = step or ((x < on.x or on.x + 1.5 * MARKER > m:GetWidth()) and -MARKER or MARKER)
        x = on.x + step
    end
    taken[#taken + 1] = { x = x, y = y }
    return x
end

-- The places the tips of this floor speak of, lettered as in the list of tips.
local function drawTips(m, view, floor, taken)
    local W = ns.Widgets
    local w, h = m:GetWidth(), m:GetHeight()
    local used = 0
    for _, mark in ipairs(view.marks) do
        if mark.floor == floor then
            used = used + 1
            local k = m.tips[used]
            if not k then
                k = CreateFrame("Frame", nil, m)
                k:SetSize(TIP, TIP)
                k.shape = W.Rounded(k, "tag", "panel", "edgeTop")
                k.label = W.Text(k, "", true)
                W.Font(k.label, "strong", "small")
                k.label:SetPoint("CENTER", k, "CENTER", 0, 0)
                k:EnableMouse(true)
                k:SetScript("OnEnter", showTip)
                k:SetScript("OnLeave", hideStep)
                k:SetScript("OnHide", hideStep)
                m.tips[used] = k
            end
            k.letter, k.text = mark.letter, mark.text
            k.label:SetText(mark.letter)
            k:ClearAllPoints()
            k:SetPoint("CENTER", m, "TOPLEFT", freeSpot(m, taken, mark.x * w, mark.y * h), -mark.y * h)
            k:SetFrameLevel(m:GetFrameLevel() + 1)   -- under the bosses
            k:Show()
        end
    end
    for i = used + 1, #m.tips do m.tips[i]:Hide() end
end

-- The stops on this floor, numbered as in the step list: done ones green,
-- the next one bright, the rest plain. A boss summoned where another one
-- stood is marked beside that one, or its marker would cover it.
local function drawStops(m, view, floor, taken)
    local W = ns.Widgets
    local w, h = m:GetWidth(), m:GetHeight()
    local used = 0
    for _, step in ipairs(view.steps) do
        if step.floor == floor then
            used = used + 1
            local k = m.markers[used]
            if not k then
                k = buildMarker(m)
                m.markers[used] = k
            end
            k.done, k.target = step.done, step.index == view.target
            k.step = step
            k.label:SetText(tostring(step.index))
            k.focused = k.step.index == m.focusStop
            if k.focused then
                k.shape:Color("warn", "white")
                W.TextColor(k.label, "bg")
            elseif k.done then
                k.shape:Color("bg", "okLine")
                W.TextColor(k.label, "good")
            elseif k.target then
                k.shape:Color("accent", "white")
                W.TextColor(k.label, "bg")
            else
                k.shape:Color("bg", "btnBorderHover")
                W.TextColor(k.label, "text")
            end
            k:ClearAllPoints()
            k:SetPoint("CENTER", m, "TOPLEFT", freeSpot(m, taken, step.x * w, step.y * h), -step.y * h)
            k:SetFrameLevel(m:GetFrameLevel() + 2)
            k:Show()
        end
    end
    for i = used + 1, #m.markers do m.markers[i]:Hide() end
end

-- Ask the game to draw the player and the group on this floor's map. True
-- when it is doing so.
local function drawPosition(m, floor)
    if not m.position and not m.positionFailed then
        local ok, layer = pcall(CreateFrame, "UnitPositionFrame", nil, m)
        if ok and layer then
            m.position = layer
            pcall(function()
                layer:SetAllPoints(m)
                layer:EnableMouse(false)
                layer:SetFrameLevel(m:GetFrameLevel() + 10)   -- over the route and the markers
            end)
        else
            m.positionFailed = true
        end
    end
    local layer = m.position
    if not layer then return false end
    local W = ns.Widgets
    local ok = pcall(function()
        layer:SetUiMapID(floor)
        layer:ClearUnits()
        local r, g, b = W.Color("warn")
        layer:AddUnit("player", DOT, PLAYER_SIZE, PLAYER_SIZE, r, g, b, 1, 7, false)
        r, g, b = W.Color("accent")
        for i = 1, 4 do
            local unit = "party" .. i
            if ns.Game.UnitExists(unit) then
                layer:AddUnit(unit, DOT, GROUP_SIZE, GROUP_SIZE, r, g, b, 1, 6, false)
            end
        end
        layer:FinalizeUnits()
        layer:Show()
    end)
    if not ok then
        pcall(layer.Hide, layer)
        m.position, m.positionFailed = nil, true
    end
    return ok
end

-- Draw floor `floor` of a Dungeon view (Dungeon.View or Dungeon.Preview).
local function draw(m, view, floor)
    m.floor = floor
    local info = floorInfo(view, floor)
    -- a "picture" floor is one the game has no map of at all: no art, and no
    -- map the game could draw a position on
    local known = info and not info.picture
    local art = known and ns.Game.MapArt(floor) or nil
    local minimap = not art and info and info.minimap or nil
    drawArt(m, art)
    drawMinimap(m, minimap)
    drawRoute(m, view, floor)
    local taken = {}
    drawStops(m, view, floor, taken)
    drawTips(m, view, floor, taken)      -- beside the bosses, whose places are more exact
    local shown = false
    if known then
        shown = drawPosition(m, floor)
    elseif m.position then
        m.position:Hide()
    end
    m.where:SetText(known and NO_LAYER or (minimap and NO_POSITION or NO_MAP))
    m.where:SetShown(not shown)
end

-- A map `width` wide (its height follows). Methods: Draw(view, floor).
-- Fields: floor, tiles, minis (minimap pictures), lines, markers, tips (lettered places), position (the
-- game's layer, or nil), where (the line shown when the position cannot be drawn); onMarker(index) is
-- called for a click on a boss, and markerHint is what pointing at one says a click does.
function Map.Create(parent, width)
    local W, S = ns.Widgets, ns.Theme.space
    local m = CreateFrame("Frame", nil, parent)
    m:SetSize(width, width * ASPECT)
    m:SetClipsChildren(true)
    m.card = CreateFrame("Frame", nil, m)
    m.card:SetAllPoints(m)
    m.card.shape = W.Rounded(m.card, "card", "panel", "edgeTop")
    m.tiles, m.minis, m.lines, m.markers, m.tips = {}, {}, {}, {}, {}
    m.where = W.Text(m, "", true)
    W.Font(m.where, "body", "small")
    m.where:SetPoint("BOTTOMLEFT", m, "BOTTOMLEFT", S.s, S.xs)
    m.where:SetPoint("BOTTOMRIGHT", m, "BOTTOMRIGHT", -S.s, S.xs)
    m.where:SetWordWrap(true)
    m.Draw = draw
    -- Another width (the height follows); the caller draws again afterwards.
    function m:Resize(newWidth)
        self:SetSize(newWidth, newWidth * ASPECT)
    end
    return m
end
