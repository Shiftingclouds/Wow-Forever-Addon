local ADDON, ns = ...

-- Adapted from Forever Dungeon Routes (Minimap.lua) by Checkov23, MIT licence.
-- Copyright (c) 2026 Checkov23; the licence text is in LICENSES/ForeverDungeonRoutes-MIT.txt.
--
-- Round button on the edge of the minimap: a left click opens or closes the
-- window, dragging moves it around the minimap. Its angle is saved.
local DEFAULT_ANGLE = 225

local button

local function place()
    local angle = math.rad(tonumber(ns.DB().minimapAngle) or DEFAULT_ANGLE)
    local radius = Minimap:GetWidth() / 2 + ns.Theme.layout.minimapOutside
    local x, y = math.cos(angle), math.sin(angle)
    if ns.UI.Hud and ns.UI.Hud.Square() then               -- along the sides of a square map
        local far = math.max(math.abs(x), math.abs(y))
        x, y = x / far, y / far
    end
    button:ClearAllPoints()
    button:SetPoint("CENTER", Minimap, "CENTER", x * radius, y * radius)
end

local function followCursor()
    local mx, my = Minimap:GetCenter()
    local px, py = GetCursorPosition()
    local scale = Minimap:GetEffectiveScale()
    ns.DB().minimapAngle = math.deg(math.atan2(py / scale - my, px / scale - mx)) % 360
    place()
end

local function showTooltip(self)
    local W = ns.Widgets
    local r, g, b = W.Color("text")
    local dr, dg, db = W.Color("textDim")
    GameTooltip:SetOwner(self, "ANCHOR_LEFT")
    GameTooltip:SetText("Forever Compendium", r, g, b)
    GameTooltip:AddLine("Click: open or close the window", dr, dg, db)
    GameTooltip:AddLine("Drag: move this button", dr, dg, db)
    GameTooltip:Show()
end

local function build()
    local L, tex = ns.Theme.layout, ns.Theme.texture
    button = CreateFrame("Button", "ForeverCompendiumMinimapButton", Minimap)
    button:SetSize(L.minimapButton, L.minimapButton)
    button:SetFrameStrata("MEDIUM")
    button:SetFrameLevel(Minimap:GetFrameLevel() + 8)
    button:RegisterForClicks("LeftButtonUp")
    button:RegisterForDrag("LeftButton")
    button:SetHighlightTexture(tex.minimapHighlight)
    local back = button:CreateTexture(nil, "BACKGROUND")
    back:SetTexture(tex.minimapBack)
    back:SetSize(L.minimapBack, L.minimapBack)
    back:SetPoint("CENTER", button, "CENTER", 0, 0)
    local icon = ns.Widgets.Symbol(button, "book", L.minimapIcon, "accent")
    button.emblem = icon
    icon:SetPoint("CENTER", button, "CENTER", 0, 0)
    local ring = button:CreateTexture(nil, "OVERLAY")
    ring:SetTexture(tex.minimapRing)
    ring:SetSize(L.minimapRing, L.minimapRing)
    ring:SetPoint("TOPLEFT", button, "TOPLEFT", 0, 0)
    button.ring = ring
    button:SetScript("OnClick", function() ns.UI.Toggle() end)
    button:SetScript("OnDragStart", function(self)
        GameTooltip:Hide()
        self:SetScript("OnUpdate", followCursor)
    end)
    button:SetScript("OnDragStop", function(self) self:SetScript("OnUpdate", nil) end)
    button:SetScript("OnEnter", showTooltip)
    button:SetScript("OnLeave", function() GameTooltip:Hide() end)
    ns.UI.minimapButton = button
end

-- PLAYER_LOGIN comes after every addon has loaded and the minimap has its size.
-- A button hidden with /fc minimap stays hidden.
ns.On("PLAYER_LOGIN", function()
    if button or not Minimap then return end
    build()
    place()
    button:SetShown(not ns.DB().minimapHidden)
end)

-- /fc minimap: hide the button, or show it again. Returns true when hidden.
function ns.UI.ToggleMinimapButton()
    local db = ns.DB()
    db.minimapHidden = not db.minimapHidden
    ns.UI.ShowMinimapButton()
    return db.minimapHidden
end

function ns.UI.ShowMinimapButton()
    if not button then return end
    place()
    button:SetShown(not ns.DB().minimapHidden)
end

-- The AddOns compartment (## AddonCompartmentFunc in the .toc) calls this.
function ForeverCompendium_OnCompartmentClick()
    ns.UI.Toggle()
end
