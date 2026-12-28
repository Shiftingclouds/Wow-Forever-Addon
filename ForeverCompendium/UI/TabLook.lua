local ADDON, ns = ...

-- A tab of the game or of another addon in our look: a dark plate with the thin edge, bright and with a
-- broader line below on the chosen one, faint on the others. The chat box (ChatLook.lua) and the bag windows
-- (FrameLook.lua) use it. Theirs is made unseen by whoever dresses the tab; nothing of it is emptied.
local UI, W = ns.UI, ns.Widgets
local Tab = {}
Tab.__index = Tab
UI.TabLook = Tab

local REST_EDGE, REST_GROUND = .35, .7  -- of a tab that is not chosen
local THIN, BROAD = 1.5, 3

-- chosen(): is it the one that is open. The plate reaches from (left, top) at the upper left corner of the
-- tab to (right, bottom) at the lower right one.
function Tab.New(frame, chosen, left, top, right, bottom)
    local p = setmetatable({ frame = frame, chosen = chosen, plate = UI.Plate.New(frame, frame, 0, 0) }, Tab)
    local ground = p.plate.ground
    ground:ClearAllPoints()
    ground:SetPoint("TOPLEFT", frame, "TOPLEFT", left, top)
    ground:SetPoint("BOTTOMRIGHT", frame, "BOTTOMRIGHT", right, bottom)
    p.hover = frame:CreateTexture(nil, "HIGHLIGHT")
    p.hover:SetTexture(ns.Theme.texture.flat)
    p.hover:SetAllPoints(ground)
    p.hover:SetBlendMode("ADD")
    p.hover:SetAlpha(.5)
    for _, t in ipairs({ ground, p.hover, unpack(p.plate.lines) }) do t.ignoreInLayout = true end
    return p
end

function Tab:Show(yes)
    self.on = yes
    self.plate:Show(yes)
    self.hover:SetShown(yes)
end

function Tab:Paint(phase, one, ground, edge, moving)
    if not self.on then return end
    local open = self.chosen() and true or false
    if open ~= self.open then
        self.open, moving = open, false
        self.plate.lines[2]:SetHeight(open and BROAD or THIN)
    end
    if not moving then W.VertexColor(self.hover, "btnHover") end
    self.plate:Paint(phase, one, ground * (open and 1 or REST_GROUND), edge * (open and 1 or REST_EDGE), moving)
end
