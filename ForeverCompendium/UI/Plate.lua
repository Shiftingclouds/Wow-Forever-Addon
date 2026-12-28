local ADDON, ns = ...

-- A dark ground and four thin lines that lie on a frame of the game or of another addon, in place of its
-- own pictures. The chat box, the tooltips, the quest list and the bag windows wear it. None of ours is
-- kept on the frame, and nothing of theirs is emptied, so all of it can be taken off again.
local UI, W = ns.UI, ns.Widgets
local Plate = {}
Plate.__index = Plate
UI.Plate = Plate

local LINE = 1.5
local SKY_WIDE, SKY_HIGH = 760, 380     -- how large the picture of stars is drawn at least

-- On `frame`, as large as `room`, less `dx` and `dy` at each side; sky: with room for stars on the ground.
function Plate.New(frame, room, dx, dy, sky)
    local p = setmetatable({ frame = frame, lines = {} }, Plate)
    p.ground = frame:CreateTexture(nil, "BACKGROUND", nil, -8)
    p.ground:SetTexture(ns.Theme.texture.flat)
    p.ground:SetPoint("TOPLEFT", room, "TOPLEFT", dx, -dy)
    p.ground:SetPoint("BOTTOMRIGHT", room, "BOTTOMRIGHT", -dx, dy)
    for i, at in ipairs({ { "TOPLEFT", "TOPRIGHT" }, { "BOTTOMLEFT", "BOTTOMRIGHT" }, { "TOPLEFT", "BOTTOMLEFT" }, { "TOPRIGHT", "BOTTOMRIGHT" } }) do
        local t = frame:CreateTexture(nil, "BORDER", nil, 7)
        t:SetTexture(ns.Theme.texture.flat)
        for _, point in ipairs(at) do t:SetPoint(point, p.ground, point, 0, 0) end
        if i < 3 then t:SetHeight(LINE) else t:SetWidth(LINE) end
        p.lines[i] = t
    end
    if sky then
        p.sky = frame:CreateTexture(nil, "BACKGROUND", nil, -7)
        p.sky:SetAllPoints(p.ground)
    end
    return p
end

function Plate:Show(yes)
    if self.ground then self.ground:SetShown(yes) end
    if self.sky then self.sky:SetShown(yes) end
    for _, t in ipairs(self.lines) do t:SetShown(yes) end
end

-- The part of the stars that fits the frame's shape, at the size they were painted.
function Plate:Stars(strength)
    if not self.sky then return end
    local wide, high = self.ground:GetWidth(), self.ground:GetHeight()
    local on = strength > 0 and wide > 0 and high > 0 and ns.Themes[ns.Theme.current].sky == true
        and self.sky:SetTexture(ns.Theme.texture.skyDim) ~= false
    self.sky:SetShown(on)
    if not on then return end
    local grow = math.max(1, wide / SKY_WIDE, high / SKY_HIGH)
    self.sky:SetTexCoord(0, wide / (SKY_WIDE * grow), 0, high / (SKY_HIGH * grow))
    self.sky:SetAlpha(strength)
end

-- one: a single colour, or nil for the rainbow, which is at `phase` now. moving: only that has changed.
function Plate:Paint(phase, one, ground, edge, moving)
    one = self.given or one                                 -- a colour that another addon gave this frame
    if moving and one then return end
    if self.ground and not moving then
        W.VertexColor(self.ground, self.tone or "bg")
        self.ground:SetAlpha(ground)
    end
    for i, t in ipairs(self.lines) do
        if one then W.VertexColor(t, one)
        elseif i < 3 then W.Gradient(t, "edge", -phase, .5 - phase, 1)
        else W.VertexColor(t, "edge", (i - 3) * .5 - phase) end
        t:SetAlpha(edge)
    end
end
