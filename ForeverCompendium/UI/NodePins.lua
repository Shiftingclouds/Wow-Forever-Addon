local ADDON, ns = ...

-- Herbs and veins on the world map and round the minimap. The game's map must not be changed by an
-- addon, so the pictures lie on a frame of our own above it. With the addon OpenMap, which draws one
-- map of the whole world, the places come from the function it has for that.
local UI, W = ns.UI, ns.Widgets
local Pins = {}
UI.NodePins = Pins

local STEP, LOOK = .06, 1.5     -- seconds between two moves on the minimap, and two looks at what is near
local EDGE = .92                -- of the minimap's radius: further out a picture would hang over the rim
local NEAR = 60                 -- pictures on the minimap at most
local TWINS = 25                -- yards: of one kind closer together the minimap shows one
local SAME, OTHER = 2.2, .8     -- in pictures: how far apart they are kept on the world map
local CONTINENT = { [1415] = 0, [1414] = 1 }    -- the game's number of the Eastern Kingdoms and Kalimdor

local function iconOf(item)
    local ok, icon = pcall(function() return C_Item.GetItemIconByID(item) end)
    return ok and icon or nil
end

local function picture(owner, list, i, tip)
    local t = list[i]
    if not t then
        t = owner:CreateTexture(nil, "ARTWORK")
        t:SetTexCoord(.08, .92, .08, .92)
        if tip then
            t:EnableMouseMotion(true)
            t:SetScript("OnEnter", tip)
            t:SetScript("OnLeave", function() GameTooltip:Hide() end)
        end
        list[i] = t
    end
    return t
end

local function dress(t, node, size)
    if t.node ~= node then
        t.node = node
        t:SetTexture(node.item and iconOf(node.item) or ns.Theme.texture.flat)
        t:SetAlpha(node.own and 1 or .8)
    end
    t:SetSize(size, size)
end

-- The world map ------------------------------------------------------------------------------------------

local layer
local shown = {}

local function tip(t)
    local node = t.node
    if not node then return end
    GameTooltip:SetOwner(t, "ANCHOR_RIGHT")
    GameTooltip:SetText(node.name, W.Color("text"))
    GameTooltip:AddLine((node.kind == "herb" and "Herbalism " or "Mining ") .. node.skill, W.Color("textDim"))
    if node.own then GameTooltip:AddLine("You gathered here", W.Color("textDim")) end
    GameTooltip:Show()
end

local function stitched()
    local api = _G.OpenMapAPI
    if type(api) ~= "table" or type(api.IsStitched) ~= "function" or type(api.CanvasFromWorldPos) ~= "function" then return nil end
    local ok, on = pcall(api.IsStitched)
    return ok and on and api or nil
end

local function mapParts()
    local map = _G.WorldMapFrame
    local box = type(map) == "table" and map.ScrollContainer
    return map, box, type(box) == "table" and box.Child or nil
end

function Pins.DrawMap()
    local map, box, canvas = mapParts()
    if not canvas or not map:IsShown() then return end
    local n = 0
    if ns.Option("nodesMap") and Pins.hidden ~= true and ns.Nodes.Wanted() and UI.EnsureData() then
        if not layer then
            layer = CreateFrame("Frame", nil, canvas)
            layer:SetAllPoints(canvas)
        end
        local api = stitched()
        local above = api and type(api.ArtTopLevel) == "function" and select(2, pcall(api.ArtTopLevel))
        layer:SetFrameLevel((tonumber(above) or canvas:GetFrameLevel()) + 20)
        local ok, scale = pcall(box.GetCanvasScale, box)
        local size = ns.Option("nodeSize") / math.max(ok and tonumber(scale) or 1, .01)
        local width, height = canvas:GetWidth(), canvas:GetHeight()
        -- a zone can have more than a thousand: the closer the player zooms, the more of them show
        local room = ns.Nodes.Room(SAME * size, OTHER * size)
        for _, node in ipairs(ns.Nodes.On(ns.Game.Plain(map:GetMapID()))) do
            local x, y = node.x, node.y
            if api then
                local good, u, v = pcall(api.CanvasFromWorldPos, CONTINENT[node.c] or -1, node.n or 0, node.w or 0)
                x, y = good and u or nil, v
            end
            if x and y and room(node.name, x * width, y * height) then
                n = n + 1
                local t = picture(layer, shown, n, tip)
                dress(t, node, size)
                t:ClearAllPoints()
                t:SetPoint("CENTER", layer, "TOPLEFT", x * width, -y * height)
                t:Show()
            end
        end
    end
    for i = n + 1, #shown do shown[i]:Hide() end
end

local function resize()
    local _, box = mapParts()
    local ok, scale = pcall(box.GetCanvasScale, box)
    local size = ns.Option("nodeSize") / math.max(ok and tonumber(scale) or 1, .01)
    for _, t in ipairs(shown) do if t:IsShown() then t:SetSize(size, size) end end
end

-- While the map zooms the pictures keep their size; once it stands still there is room for more.
local zooms = 0
local function zoomed()
    resize()
    zooms = zooms + 1
    local mine = zooms
    C_Timer.After(.2, function()
        if mine == zooms then ns.Guarded("herbs and veins on the map", Pins.DrawMap) end
    end)
end

local drawing
local function drawSoon()
    if drawing then return end
    drawing = true
    C_Timer.After(0, function()
        drawing = nil
        ns.Guarded("herbs and veins on the map", Pins.DrawMap)
    end)
end

local hooked
local function hookMap()
    local map = mapParts()
    if hooked or not map or not map.HookScript then return end
    hooked = true
    map:HookScript("OnShow", drawSoon)
    if type(hooksecurefunc) == "function" then
        if map.OnMapChanged then hooksecurefunc(map, "OnMapChanged", drawSoon) end
        if map.OnCanvasScaleChanged then hooksecurefunc(map, "OnCanvasScaleChanged", function() ns.Guarded("herbs and veins on the map", zoomed) end) end
    end
    local api = _G.OpenMapAPI
    if type(api) ~= "table" then return end
    if type(api.RegisterCallback) == "function" then pcall(api.RegisterCallback, Pins, "OpenMap_StitchedChanged", drawSoon) end
    -- a switch in its menu too
    if type(api.RegisterMenuToggle) == "function" then
        pcall(api.RegisterMenuToggle, "ForeverCompendium", { id = "nodes", label = "Herbs and veins", get = function() return ns.Option("nodesMap") end,
            set = function(on)
                ns.Options.Set("nodesMap", on and true or false)
                Pins.Refresh()
            end })
    end
end

-- The minimap ------------------------------------------------------------------------------------------------

local ring = CreateFrame("Frame", nil, Minimap)
local round, near = {}, {}
local moved, looked = 0, LOOK
local waited, tried = 0, false      -- the data is loaded for a gatherer, but not in the rush of logging in
local CALM = 6

local function lookAround()
    near = {}
    local zone, radius = ns.Game.Zone(), ns.Game.MinimapView()
    local n, w = ns.Game.Position()
    if zone.inInstance or not radius or not n or not ns.Data then return end
    for _, node in ipairs(ns.Nodes.On(zone.map)) do
        if node.n then
            local away = (node.n - n) ^ 2 + (node.w - w) ^ 2
            if away < (radius * 1.4) ^ 2 then near[#near + 1] = { node = node, away = away } end
        end
    end
    table.sort(near, function(a, b) return a.away < b.away end)
    local room, kept = ns.Nodes.Room(TWINS, 0), {}
    for _, one in ipairs(near) do
        if #kept < NEAR and room(one.node.name, one.node.n, one.node.w) then kept[#kept + 1] = one end
    end
    near = kept
end

local function move()
    local shownNow = 0
    local radius, up = ns.Game.MinimapView()
    local n, w = nil, nil
    if #near > 0 and radius then n, w = ns.Game.Position() end
    if n then
        local half, size = Minimap:GetWidth() / 2, ns.Option("nodeSize") * .8
        local sin, cos = math.sin(up), math.cos(up)
        for _, one in ipairs(near) do
            local east, north = (w - one.node.w) / radius, (one.node.n - n) / radius
            if east * east + north * north <= EDGE * EDGE then
                shownNow = shownNow + 1
                local t = picture(ring, round, shownNow)
                dress(t, one.node, size)
                t:ClearAllPoints()
                t:SetPoint("CENTER", Minimap, "CENTER", (east * cos + north * sin) * half, (north * cos - east * sin) * half)
                t:Show()
            end
        end
    end
    for i = shownNow + 1, #round do round[i]:Hide() end
end
Pins.Move = function() lookAround(); move() end

local function tick(_, elapsed)
    moved, looked = moved + elapsed, looked + elapsed
    if moved < STEP then return end
    waited = waited + moved
    moved = 0
    ns.Guarded("herbs and veins on the minimap", function()
        if not ns.Data and not tried and waited > CALM and not ns.Game.InCombat() then
            tried = true
            UI.EnsureData()
        end
        if looked >= LOOK then
            looked = 0
            lookAround()
        end
        move()
    end)
end

-- Something changed: a setting, a profession, a node that was found.
function Pins.Refresh()
    hookMap()
    local on = ns.Option("nodesMini") and Pins.hidden ~= true and ns.Nodes.Wanted()
    looked = LOOK
    -- without a gathering profession it costs nothing
    ring:SetScript("OnUpdate", on and tick or nil)
    if not on then
        near = {}
        move()
    end
    drawSoon()
end

-- /fc nodes: away and back, on both maps, until the next login.
function Pins.Toggle()
    Pins.hidden = not Pins.hidden
    Pins.Refresh()
    return not Pins.hidden
end

ns.On("PLAYER_LOGIN", function()
    ring:SetAllPoints(Minimap)
    ring:SetFrameLevel(Minimap:GetFrameLevel() + 2)
    Pins.Refresh()
    ns.State.OnChange(function()
        local wanted = ns.Nodes.Wanted()
        if wanted ~= Pins.wanted then
            Pins.wanted = wanted
            Pins.Refresh()
        end
    end)
end)
ns.On("ADDON_LOADED", hookMap)      -- the game may load its map later
