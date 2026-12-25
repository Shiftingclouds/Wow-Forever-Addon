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
--
-- Everything is drawn on a sheet that holds the whole floor. Normally the sheet
-- is as large as the map; a map that has been given a size of its own (Fit)
-- shows the part of the sheet with the route on it, as large as it fits.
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
        local scale = m.sheet:GetWidth() / art.width
        local size = art.tileWidth * scale
        for i = 1, #art.tiles do
            local tile = m.tiles[i]
            if not tile then
                tile = m.sheet:CreateTexture(nil, "BACKGROUND")
                m.tiles[i] = tile
            end
            local col, row = (i - 1) % art.cols, math.floor((i - 1) / art.cols)
            tile:ClearAllPoints()
            tile:SetPoint("TOPLEFT", m.sheet, "TOPLEFT", col * size, -row * art.tileHeight * scale)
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
        local w, h = m.sheet:GetWidth(), m.sheet:GetHeight()
        for i = 1, #parts do
            local p, t = parts[i], m.minis[i]
            if not t then
                t = m.sheet:CreateTexture(nil, "BACKGROUND")
                m.minis[i] = t
            end
            -- clear beyond the picture's own edges, where it is turned
            t:SetTexture(p[1], "CLAMPTOBLACKADDITIVE", "CLAMPTOBLACKADDITIVE", "TRILINEAR")
            t:SetTexCoord(p[6], p[7], p[8], p[9], p[10], p[11], p[12], p[13])
            t:SetDrawLayer("BACKGROUND", math.max(-8, math.min(7, p[14] or 0)))
            t:ClearAllPoints()
            t:SetPoint("TOPLEFT", m.sheet, "TOPLEFT", p[2] * w, -p[3] * h)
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
    local w, h = m.sheet:GetWidth(), m.sheet:GetHeight()
    local used = 0
    for _, path in ipairs(view.paths) do
        if path.floor == floor then
            local main = path.kind == "main"
            local pts = path.pts
            for j = 1, #pts - 3, 2 do
                used = used + 1
                local line = m.lines[used]
                if not line then
                    line = m.sheet:CreateLine(nil, "ARTWORK")
                    m.lines[used] = line
                end
                line:SetStartPoint("TOPLEFT", m.sheet, pts[j] * w, -pts[j + 1] * h)
                line:SetEndPoint("TOPLEFT", m.sheet, pts[j + 2] * w, -pts[j + 3] * h)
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
    local m = k.map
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
    local k = CreateFrame("Button", nil, m.sheet)
    k.map = m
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
        step = step or ((x < on.x or on.x + 1.5 * MARKER > m.sheet:GetWidth()) and -MARKER or MARKER)
        x = on.x + step
    end
    taken[#taken + 1] = { x = x, y = y }
    return x
end

-- The places the tips of this floor speak of, lettered as in the list of tips.
local function drawTips(m, view, floor, taken)
    local W = ns.Widgets
    local w, h = m.sheet:GetWidth(), m.sheet:GetHeight()
    local used = 0
    for _, mark in ipairs(view.marks) do
        if mark.floor == floor then
            used = used + 1
            local k = m.tips[used]
            if not k then
                k = CreateFrame("Frame", nil, m.sheet)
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
            k:SetPoint("CENTER", m.sheet, "TOPLEFT", freeSpot(m, taken, mark.x * w, mark.y * h), -mark.y * h)
            k:SetFrameLevel(m.sheet:GetFrameLevel() + 1)   -- under the bosses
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
    local w, h = m.sheet:GetWidth(), m.sheet:GetHeight()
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
                k.shape:Color(m.names and "huePlace" or "accent", "white")   -- as its name beside it
                W.TextColor(k.label, "bg")
            else
                k.shape:Color("bg", "btnBorderHover")
                W.TextColor(k.label, "text")
            end
            k:ClearAllPoints()
            k:SetPoint("CENTER", m.sheet, "TOPLEFT", freeSpot(m, taken, step.x * w, step.y * h), -step.y * h)
            k:SetFrameLevel(m.sheet:GetFrameLevel() + 2)
            k:Show()
        end
    end
    for i = used + 1, #m.markers do m.markers[i]:Hide() end
end

-- Names beside the bosses ------------------------------------------------------------------------------

local PLATE = 18
-- where a name may stand from its marker, best first: to the right, left, below, above, and the corners
local SIDES = { { 1, 0 }, { -1, 0 }, { 0, -1 }, { 0, 1 }, { 1, -1 }, { -1, -1 }, { 1, 1 }, { -1, 1 } }

local function meets(a, b)
    return a.l < b.r and b.l < a.r and a.b < b.t and b.b < a.t
end

local function buildName(k)
    local W = ns.Widgets
    k.plate = CreateFrame("Frame", nil, k)
    k.plate:SetHeight(PLATE)
    k.plate.back = W.Fill(k.plate, "bg", "BACKGROUND")
    k.plate.back:SetAllPoints(k.plate)
    k.plate.back:SetAlpha(0.78)                   -- readable on a light map too
    k.name = W.Label(k.plate, "", "calmStrong", "popSmall", "text")
    k.name:SetWordWrap(false)
    k.name:SetPoint("CENTER", k.plate, "CENTER", 0, 0)
    k.plate:Hide()
end

-- Each boss's name on the first free place beside its marker, the next one first.
-- One that has no free place is left out: pointing at its marker still says it.
-- Returns true when the next boss has its name.
local function drawNames(m)
    local W, edge = ns.Widgets, 2
    local taken, queue = {}, {}
    local function box(f)
        local l, t = f:GetLeft() - m:GetLeft(), f:GetTop() - m:GetTop()
        return { l = l, t = t, r = l + f:GetWidth(), b = t - f:GetHeight() }
    end
    for _, list in ipairs({ m.markers, m.tips }) do
        for _, k in ipairs(list) do
            if k:IsShown() then taken[#taken + 1] = box(k) end
        end
    end
    for _, k in ipairs(m.markers) do
        if k.plate then k.plate:Hide() end
        if k:IsShown() then table.insert(queue, k.target and 1 or #queue + 1, k) end
    end
    if m.where:IsShown() then taken[#taken + 1] = { l = 0, r = m:GetWidth(), t = -m:GetHeight() + PLATE, b = -m:GetHeight() } end
    local said = false
    for _, k in ipairs(queue) do
        if not k.plate then buildName(k) end
        k.name:SetText((k.target and "Next: " or "") .. (k.step.name or ""))
        W.TextColor(k.name, k.target and "huePlace" or k.done and "good" or "white")
        local w, at = math.ceil(W.TextWidth(k.name)) + 8, box(k)
        for _, side in ipairs(SIDES) do
            local x = (at.l + at.r) / 2 + side[1] * ((at.r - at.l) / 2 + 2 + w / 2)
            local y = (at.t + at.b) / 2 + side[2] * ((at.t - at.b) / 2 + 1 + PLATE / 2)
            local want = { l = x - w / 2, r = x + w / 2, t = y + PLATE / 2, b = y - PLATE / 2 }
            local free = want.l >= edge and want.r <= m:GetWidth() - edge
                and want.t <= -edge and want.b >= edge - m:GetHeight()
            for _, other in ipairs(taken) do free = free and not meets(want, other) end
            if free then
                taken[#taken + 1] = want
                k.plate:SetWidth(w)
                k.plate:ClearAllPoints()
                k.plate:SetPoint("CENTER", m, "TOPLEFT", x, y)
                k.plate:Show()
                said = said or k.target
                break
            end
        end
    end
    return said
end

-- The part that is shown ---------------------------------------------------------------------------------

local ROOM, LARGEST = 24, 1700      -- around the route, for the markers; the widest a floor is drawn

-- The part of a floor with everything we draw on it, as fractions of the floor.
local function partOf(view, floor)
    local x0, y0, x1, y1
    local function add(x, y)
        if not (x and y) then return end
        x0, x1 = math.min(x0 or x, x), math.max(x1 or x, x)
        y0, y1 = math.min(y0 or y, y), math.max(y1 or y, y)
    end
    for _, path in ipairs(view.paths) do
        if path.floor == floor then
            for j = 1, #path.pts - 1, 2 do add(path.pts[j], path.pts[j + 1]) end
        end
    end
    for _, list in ipairs({ view.steps, view.marks }) do
        for _, p in ipairs(list) do
            if p.floor == floor then add(p.x, p.y) end
        end
    end
    if not x0 then return 0, 0, 1, 1 end
    return x0, y0, x1, y1
end

-- Where the sheet starts along one side: the part in the middle, nothing empty
-- beside the floor where that can be helped, and the part always in sight.
local function start(size, whole, from, to)
    local at = size / 2 - (from + to) / 2 * whole
    if whole >= size then
        at = math.min(0, math.max(size - whole, at))
    else
        at = (size - whole) / 2
    end
    return math.max(ROOM - from * whole, math.min(size - ROOM - to * whole, at))
end

local function fitSheet(m, view, floor)
    local w, h = m:GetWidth(), m:GetHeight()
    local x0, y0, x1, y1 = partOf(view, floor)
    local wide = math.min((w - 2 * ROOM) / math.max(x1 - x0, 0.01),
        (h - 2 * ROOM) / math.max((y1 - y0) * ASPECT, 0.01), math.max(LARGEST, w))
    local high = wide * ASPECT
    m.sheet:SetSize(wide, high)
    m.sheet:ClearAllPoints()
    m.sheet:SetPoint("TOPLEFT", m, "TOPLEFT", start(w, wide, x0, x1), -start(h, high, y0, y1))
end

-- Ask the game to draw the player and the group on this floor's map. True
-- when it is doing so.
local function drawPosition(m, floor)
    if not m.position and not m.positionFailed then
        local ok, layer = pcall(CreateFrame, "UnitPositionFrame", nil, m.sheet)
        if ok and layer then
            m.position = layer
            pcall(function()
                layer:SetAllPoints(m.sheet)
                layer:EnableMouse(false)
                layer:SetFrameLevel(m.sheet:GetFrameLevel() + 10)   -- over the route and the markers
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
    local art = known and not (m.topDown and info.minimap) and ns.Game.MapArt(floor) or nil
    local minimap = not art and info and info.minimap or nil
    if m.fitted then fitSheet(m, view, floor) end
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
    m.nextNamed = m.names and drawNames(m) or false
end

-- A map `width` wide (its height follows). Methods: Draw(view, floor).
-- Fields: floor, tiles, minis (minimap pictures), lines, markers, tips (lettered places), position (the
-- game's layer, or nil), where (the line shown when the position cannot be drawn); onMarker(index) is
-- called for a click on a boss, and markerHint is what pointing at one says a click does. names: the
-- bosses' names stand beside them; topDown: the picture from above rather than the game's map.
function Map.Create(parent, width)
    local W, S = ns.Widgets, ns.Theme.space
    local m = CreateFrame("Frame", nil, parent)
    m:SetSize(width, width * ASPECT)
    m:SetClipsChildren(true)
    m.card = CreateFrame("Frame", nil, m)
    m.card:SetAllPoints(m)
    m.card:SetFrameLevel(m:GetFrameLevel())       -- behind the pictures and the route
    m.sheet = CreateFrame("Frame", nil, m)
    m.sheet:SetFrameLevel(m:GetFrameLevel() + 1)
    m.sheet:SetPoint("TOPLEFT", m, "TOPLEFT", 0, 0)
    m.sheet:SetSize(width, width * ASPECT)
    local front = CreateFrame("Frame", nil, m)
    front:SetAllPoints(m)
    front:SetFrameLevel(m:GetFrameLevel() + 14)
    m.card.shape = W.Rounded(m.card, "card", "panel", "edgeTop")
    W.Rim(m.card, 8)
    m.tiles, m.minis, m.lines, m.markers, m.tips = {}, {}, {}, {}, {}
    m.where = W.Text(front, "", true)
    W.Font(m.where, "body", "small")
    m.where:SetPoint("BOTTOMLEFT", m, "BOTTOMLEFT", S.s, S.xs)
    m.where:SetPoint("BOTTOMRIGHT", m, "BOTTOMRIGHT", -S.s, S.xs)
    m.where:SetWordWrap(true)
    m.Draw = draw
    -- Another width (the height follows); the caller draws again afterwards.
    function m:Resize(newWidth)
        self:SetSize(newWidth, newWidth * ASPECT)
        self.sheet:SetSize(newWidth, newWidth * ASPECT)
    end
    -- A size of any shape: from now on it shows the part with the route.
    function m:Fit(newWidth, newHeight)
        self.fitted = true
        self:SetSize(newWidth, newHeight)
    end
    return m
end
