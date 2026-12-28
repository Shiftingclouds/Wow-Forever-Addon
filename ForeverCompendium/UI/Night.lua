local ADDON, ns = ...

-- The pieces of the "Night Sky" look: star fields behind cards, edges that run
-- like LED lights, icons a rainbow rolls over, the violet main button, and the
-- stars that say "have" and "missing". They belong to ns.Widgets, like the
-- building blocks in UI/Widgets.lua.
--
-- Sky and rainbow are for the theme with `sky` (Night Sky) alone. In the other
-- themes the same pieces are a panel, a plain edge and a plain icon in the
-- theme's own colours. With "Moving colours" off (db.motion) every colour stays
-- and stands still.
--
-- Whatever the game may not be able to do is asked for first, and each piece has
-- something plainer to fall back on. What fails all the same is caught by try().
local Widgets = ns.Widgets

local ART = "Interface\\AddOns\\ForeverCompendium\\Art\\Night\\"

local function starry()
    return ns.Themes[ns.Theme.current].sky == true
end

local function moving()
    return starry() and ns.DB().motion ~= false
end

-- The clock --------------------------------------------------------------------------

-- One clock for everything that moves. An effect is a table with
--   Step(self, seconds)   called at most Theme.motion.steps times a second, from
--                         Clock.Start(effect) until Clock.Stop(effect)
--   Update(self)          if it has one: the theme or "Moving colours" changed
--   Still(self)           if it has one: show yourself without moving. Called when
--                         the clock stops an effect of its own accord: after an
--                         error (it has `broken` then and never starts again), or
--                         because "Moving colours" was switched off.
-- An effect that is hidden has to stop itself. While nothing is moving the clock
-- does not run at all.
local Clock = { frame = CreateFrame("Frame") }
Widgets.Clock = Clock

local running = {}                                       -- the effects moving now
local turn = {}                                          -- those still to move in this step
local known = setmetatable({}, { __mode = "k" })         -- every effect there is
local since, waited = 0, 0
-- The thin edges (Widgets.Rim) run on the same clock, in a list of their own: there are
-- many, and they need fewer steps.
local rims, rimSince, rimWaited = {}, 0, 0

local function find(effect)
    for i = 1, #running do
        if running[i] == effect then return i end
    end
    return nil
end

-- Everything an effect draws goes through here. One that fails never moves again:
-- colours that stand still are better than an error thirty times a second.
local function try(effect, method, ...)
    local ok, err = pcall(effect[method], effect, ...)
    if ok then return end
    effect.broken = true
    Clock.Stop(effect)
    if effect.Still then pcall(effect.Still, effect) end
    ns.ReportOnce("moving colours|" .. tostring(err),
        "Forever Compendium: error in moving colours: " .. tostring(err))
end

local function stepRims(elapsed)
    rimSince, rimWaited = rimSince + elapsed, rimWaited + elapsed
    local step = 1 / ns.Theme.motion.rims
    if rimWaited < step then return end
    local seconds = rimSince
    rimSince, rimWaited = 0, rimWaited % step
    for i = #rims, 1, -1 do                              -- one that fails leaves the list
        if rims[i] then try(rims[i], "Step", seconds) end
    end
end

local function tick(_, elapsed)
    if #rims > 0 then stepRims(elapsed) end
    since, waited = since + elapsed, waited + elapsed
    local step = 1 / ns.Theme.motion.steps
    if waited < step then return end
    local seconds = since
    since, waited = 0, waited % step
    -- A step may stop its own effect and others: a pop-up that has faded out takes
    -- its edges with it. So the turns go through a copy of the list.
    local count = #running
    for i = 1, count do turn[i] = running[i] end
    for i = 1, count do
        local effect = turn[i]
        turn[i] = nil
        if find(effect) then try(effect, "Step", seconds) end
    end
end

function Clock.Start(effect)
    known[effect] = true
    if effect.broken or effect.at or find(effect) or not Widgets.Motion() then return end
    local list = effect.thin and rims or running
    list[#list + 1] = effect
    if effect.thin then effect.at = #list end            -- its place in the list
    if #list > 1 then return end
    if effect.thin then rimSince, rimWaited = 0, 0 else since, waited = 0, 0 end
    if #running + #rims == 1 then Clock.frame:SetScript("OnUpdate", tick) end
end

function Clock.Stop(effect)
    local i = effect.at or not effect.thin and find(effect)
    if not i then return end
    if effect.thin then                                  -- the last one takes its place
        local last = table.remove(rims)
        if last ~= effect then rims[i], last.at = last, i end
        effect.at = nil
    else
        table.remove(running, i)
    end
    if #running + #rims == 0 then Clock.frame:SetScript("OnUpdate", nil) end
end

-- How many effects are moving, and how many thin edges besides.
function Clock.Count()
    return #running
end

function Clock.Rims()
    return #rims
end

-- Every effect looks again at the theme and the setting.
function Clock.Refresh()
    local list = {}
    for effect in pairs(known) do list[#list + 1] = effect end
    for i = 1, #list do
        if list[i].Update then try(list[i], "Update") end
    end
    while #running + #rims > 0 and not Widgets.Motion() do       -- off is off, for every effect
        local effect = running[#running] or rims[#rims]
        Clock.Stop(effect)
        if effect.Still then try(effect, "Still") end
    end
end
Widgets.OnRepaint(Clock.Refresh)

-- "Moving colours" in Settings: on unless it was switched off.
function Widgets.Motion()
    return ns.DB().motion ~= false
end

function Widgets.SetMotion(on)
    ns.DB().motion = on and true or false
    Clock.Refresh()
end

-- Is the mouse on this frame, or on something inside it? IsMouseOver only compares
-- places: it is also true for a frame that is hidden or lies under another window.
-- So the game is asked which frame has the mouse, the topmost, where it can say.
local function holdsMouse(frame)
    local on = GetMouseFoci()[1]
    while on and on ~= frame do on = on:GetParent() end
    return on ~= nil
end

local function pointedAt(frame)
    if not (frame:IsVisible() and frame:IsMouseOver()) then return false end
    if not GetMouseFoci then return true end
    local ok, inside = pcall(holdsMouse, frame)          -- the game keeps some of its frames to itself
    return ok and inside
end

-- Tell an effect when the mouse is over a frame: effect:Hover(true or false).
-- The frame keeps the scripts it has; one set after this replaces ours.
local function follow(effect, frame)
    if not frame:IsMouseEnabled() then
        if frame.EnableMouseMotion then frame:EnableMouseMotion(true) else frame:EnableMouse(true) end
    end
    frame:HookScript("OnEnter", function() effect:Hover(true) end)
    frame:HookScript("OnLeave", function()
        -- Going over a name or a button on the frame is not leaving it. The
        -- game says nothing when the mouse then leaves, so each step looks.
        -- (An effect off the clock has no steps: for it the mouse has left.)
        if find(effect) and frame:IsMouseOver() then
            effect.leaving = frame
        else
            effect:Hover(false)
        end
    end)
end

local function hasLeft(effect)
    if not effect.leaving or pointedAt(effect.leaving) then return false end
    effect:Leave()
    return true
end

-- Whole pieces of a picture that move against each other must not each be
-- rounded to the nearest pixel: that would leave gaps between them.
local function freely(tex)
    if tex.SetSnapToPixelGrid then pcall(tex.SetSnapToPixelGrid, tex, false) end
    if tex.SetTexelSnappingBias then pcall(tex.SetTexelSnappingBias, tex, 0) end
end

-- The four corners of a frame, each showing the same top left corner picture,
-- turned to fit.
local function fourCorners(frame, layer, sublevel, size)
    local art = ns.Theme.layout.cornerArt
    local k = size / (size > art and 2 * art or art)     -- a large corner has a larger picture
    local corners = {}
    for name, turn in pairs({
        topleft = { "TOPLEFT", 0, k, 0, k }, topright = { "TOPRIGHT", k, 0, 0, k },
        bottomleft = { "BOTTOMLEFT", 0, k, k, 0 }, bottomright = { "BOTTOMRIGHT", k, 0, k, 0 },
    }) do
        local tex = frame:CreateTexture(nil, layer, nil, sublevel)
        tex:SetSize(size, size)
        tex:SetPoint(turn[1], frame, turn[1], 0, 0)
        tex.turn = turn
        corners[name] = tex
    end
    return corners
end

-- Give the corners their picture; false when it does not load.
local function cornerArt(corners, path)
    for _, tex in pairs(corners) do
        if tex:SetTexture(path) == false then return false end
        tex:SetTexCoord(tex.turn[2], tex.turn[3], tex.turn[4], tex.turn[5])
    end
    return true
end

-- The running edge --------------------------------------------------------------------

local SIDES = { "top", "right", "bottom", "left" }
local CORNERS = { "topright", "bottomright", "bottomleft", "topleft" }   -- where each side ends

local Trim = {}
Trim.__index = Trim

-- How thick it is now.
function Trim:Thick()
    return self.thickness
end

-- Lengths for the card's present size: a whole number of rainbows goes round,
-- so the colours meet without a seam. A card that has no room for a side between
-- two corners shows no edge: four loose corners would look broken.
function Trim:Place()
    local w, h = self.frame:GetWidth(), self.frame:GetHeight()
    local cut = self.square and 0 or self.radius
    -- the bold strip fades out over its own four rows; a plain side is as thick as it looks
    local sides, thick = self.sides, self:Thick()
    if thick > 2 and not self.plain then thick = ns.Theme.layout.trimBand end
    self.fits = w > 2 * cut and h > 2 * cut
    for _, tex in pairs(sides) do tex:SetShown(self.fits) end
    for _, tex in pairs(self.corners) do tex:SetShown(self.fits and not self.square) end
    if not self.fits then return end
    self.w, self.h = w, h
    local round, motion = 2 * (w + h), ns.Theme.motion
    -- a side is never longer than the strip less one rainbow
    local laps = math.min(math.max(math.floor(round / motion.lap + 0.5), 1), 2 * (motion.laps - 1))
    self.lap = round / laps
    for _, tex in pairs(sides) do tex:ClearAllPoints() end
    sides.top:SetPoint("TOPLEFT", self.frame, "TOPLEFT", cut, 0)
    sides.bottom:SetPoint("BOTTOMLEFT", self.frame, "BOTTOMLEFT", cut, 0)
    sides.left:SetPoint("TOPLEFT", self.frame, "TOPLEFT", 0, -cut)
    sides.right:SetPoint("TOPRIGHT", self.frame, "TOPRIGHT", 0, -cut)
    sides.top:SetSize(w - 2 * cut, thick)
    sides.bottom:SetSize(w - 2 * cut, thick)
    sides.left:SetSize(thick, h - 2 * cut)
    sides.right:SetSize(thick, h - 2 * cut)
end

-- Lay the strip along the four sides as far as it has run. The way round is
-- measured clockwise from the top left corner. The strip holds the rainbow
-- several times over, so the piece a side shows never runs off its end.
function Trim:Paint()
    if self.plain or not self.fits then return end
    local w, h, lap, laps = self.w, self.h, self.lap, ns.Theme.motion.laps
    local cut = self.square and 0 or self.radius
    local from = 0
    for i, name in ipairs(SIDES) do
        local length = (i % 2 == 1) and w or h
        local a = ((from + cut) / lap - self.phase) % 1
        local b = a + (length - 2 * cut) / lap
        a, b = a / laps, b / laps
        local tex = self.sides[name]
        if name == "top" then
            tex:SetTexCoord(a, b, 0, 1)
        elseif name == "bottom" then
            tex:SetTexCoord(b, a, 0, 1)
        elseif name == "right" then
            tex:SetTexCoord(a, 0, b, 0, a, 1, b, 1)      -- the strip on its end, running down
        else
            tex:SetTexCoord(b, 0, a, 0, b, 1, a, 1)      -- and up
        end
        from = from + length
        Widgets.VertexColor(self.corners[CORNERS[i]], "edge", from / lap - self.phase)
    end
end

function Trim:Step(seconds)
    if hasLeft(self) then return end
    local motion = ns.Theme.motion
    self.phase = (self.phase + seconds * (self.always and motion.slow or motion.run) / (self.lap or motion.lap)) % 1
    self:Paint()
end

-- The strip or, without sky or strip, one plain colour.
function Trim:Dress()
    local texture = ns.Theme.texture
    local thick = self:Thick()
    local bold = thick > 2
    self.square = not cornerArt(self.corners, texture["arc" .. self.radius .. "x" .. (bold and "225" or thick)])
    self.plain = self.broken or not starry()
    for _, tex in pairs(self.sides) do
        if not self.plain and tex:SetTexture(bold and texture.rainbow225 or texture.rainbow) == false then
            self.plain = true
        end
        Widgets.VertexColor(tex, "white")
    end
    if self.plain then
        local color = self.always and "tileLine" or "accent"
        for _, tex in pairs(self.sides) do
            tex:SetTexture(texture.flat)
            tex:SetTexCoord(0, 1, 0, 1)
            Widgets.VertexColor(tex, color)
        end
        for _, tex in pairs(self.corners) do Widgets.VertexColor(tex, color) end
    end
end

-- Moving, or standing still.
function Trim:Run()
    if self.fits and not self.plain and (self.always or self.on) and self.frame:IsVisible() and moving() then
        Clock.Start(self)
    else
        Clock.Stop(self)
        if self.leaving then self:Leave() end            -- no step will look for the mouse
    end
end

function Trim:Update()
    if self.gone then return end
    self:Dress()
    self:Place()
    self:Paint()
    local on = self.always or self.on
    if self.nightOnly and self.plain then on = false end
    self.frame:SetShown(on)
    self:Run()
end

function Trim:Resize()
    if self.gone then return end
    self:Place()
    self:Paint()
    self:Run()
end

-- After an error: the plain edge, or none when that cannot be drawn either.
function Trim:Still()
    if pcall(self.Update, self) then return end
    self.gone = true
    self.frame:Hide()
end

function Trim:Hover(on)
    self.leaving = nil
    if self.always or on == self.on then return end
    self.on = on
    try(self, "Update")
end

-- The mouse went from something on the card straight out of it.
function Trim:Leave()
    self:Hover(false)
end

local function newTrim(frame, thickness, always, radius)
    local trim = setmetatable({
        thickness = (thickness or 2) > 2 and 2.25 or 2, always = always and true or false,
        radius = ns.Theme.texture["arc" .. tostring(radius) .. "x2"] and radius or 10,
        on = false, phase = 0, sides = {},
    }, Trim)
    trim.frame = CreateFrame("Frame", nil, frame)
    trim.frame:SetAllPoints(frame)
    for _, name in ipairs(SIDES) do
        trim.sides[name] = trim.frame:CreateTexture(nil, "OVERLAY")
        freely(trim.sides[name])
    end
    trim.corners = fourCorners(trim.frame, "OVERLAY", 0, trim.radius)
    for _, tex in pairs(trim.corners) do freely(tex) end
    trim.frame:SetScript("OnSizeChanged", function() try(trim, "Resize") end)
    trim.frame:SetScript("OnShow", function()
        if frame.rim then frame.rim:Cover(true) end
        try(trim, "Update")
    end)
    trim.frame:SetScript("OnHide", function()
        Clock.Stop(trim)
        if frame.rim then frame.rim:Cover(false) end
        -- A card hidden under the mouse is never told that the mouse left it. (An
        -- edge that hides on its own, for the theme, is still pointed at.)
        if trim.on and not frame:IsVisible() then
            trim.on, trim.leaving = false, nil
            trim.frame:Hide()
        end
    end)
    known[trim] = true
    try(trim, "Update")
    return trim
end

-- The rainbow edge of a card, running clockwise like LED lights. thickness: 2,
-- or 2.25 for the boldest. always: it runs all the time, slowly; else only while
-- the card is pointed at. radius: the corners of the card, 8, 10 (unless said) or
-- 12. The card has to be higher and wider than twice that (21 for a radius of
-- 10), or it gets no edge. In the other themes a plain edge. Call it after the
-- card's own OnEnter and OnLeave are set. Method: Hover(on), for a card that
-- follows something else.
function Widgets.Trim(frame, thickness, always, radius)
    local trim = newTrim(frame, thickness, always, radius)
    if not always then follow(trim, frame) end
    return trim
end

-- The thin edge that runs everywhere ---------------------------------------------------------

-- Asked for by the owner on 2026-12-24: really thin outlines of moving rainbow light on
-- everything that has an outline. It is a Trim one pixel thick, off the mouse, with its
-- turn in the clock's second list, and it carries the light round a button or a card.
local Rim = setmetatable({}, { __index = Trim })
Rim.__index = Rim
local HOT, CHOSEN = 0.8, 0.4       -- how strong the light is: pointed at, and round the one chosen
local START = 0.23                 -- each edge starts this much further on in the rainbow

-- One pixel in the units of the theme, but never less than one of the screen: a line
-- thinner than that would come and go.
function Rim:Thick()
    if not GetPhysicalScreenSize then return 1 end
    local ok, _, high = pcall(GetPhysicalScreenSize)
    local scale = self.frame:GetEffectiveScale()
    return ok and high and high > 0 and scale > 0 and math.max(1, 768 / high / scale) or 1
end

function Rim:Place()
    local w, h = self.frame:GetWidth(), self.frame:GetHeight()
    local cut = self.square and 0 or self.radius
    -- round ends may meet: there is no side between them then
    self.fits = w >= 2 * cut and h >= 2 * cut and w > 0 and h > 0
    local sides, thick = self.sides, self:Thick()
    for i, name in ipairs(SIDES) do
        local long = (i % 2 == 1 and w or h) - 2 * cut
        sides[name]:SetShown(self.fits and long > 0)
        if i % 2 == 1 then sides[name]:SetSize(math.max(long, 1), thick) else sides[name]:SetSize(thick, math.max(long, 1)) end
    end
    for _, tex in pairs(self.corners) do tex:SetShown(self.fits and not self.square) end
    if not self.fits then return end
    self.w, self.h = w, h
    local round, motion = 2 * (w + h), ns.Theme.motion
    self.lap = round / math.min(math.max(math.floor(round / motion.lap + 0.5), 1), 2 * (motion.laps - 1))
end

function Rim:Step(seconds)
    self.phase = (self.phase + seconds * ns.Theme.motion.thin / (self.lap or ns.Theme.motion.lap)) % 1
    if not self.covered then self:Paint() end
    self:Shine()
end

-- The light: strong when pointed at, weaker round the one chosen or the main button.
function Rim:Shine()
    local halo, strength = self.halo, self.strength
    if halo and strength > 0 then Widgets.VertexColor(halo, "edge", -self.phase, strength) end
end

function Rim:Light()
    local lit = not self.plain and not self.broken
    self.strength = not lit and 0 or (self.covered or self.over) and HOT or self.strong and CHOSEN or self.base or 0
    self.frame:SetAlpha(self.covered and 0 or (self.strong or self.over) and 1 or ns.Theme.motion.soft)
    if self.strength > 0 and self.halo == nil then
        -- over the fill and the corners of a sky, under the words; its middle is empty
        local L, tex = ns.Theme.layout, self.card:CreateTexture(nil, "BACKGROUND", nil, 3)
        tex:SetPoint("TOPLEFT", self.card, "TOPLEFT", -L.haloOut, L.haloOut)
        tex:SetPoint("BOTTOMRIGHT", self.card, "BOTTOMRIGHT", L.haloOut, -L.haloOut)
        self.halo = Widgets.Sliced(tex, ns.Theme.texture.halo, L.haloCut) and tex or false
        if not self.halo then tex:Hide() end
    end
    if self.halo then self.halo:SetShown(self.strength > 0) end
    self:Shine()
end

function Rim:Update()
    if self.gone then return end
    for i, name in ipairs(SIDES) do                      -- from corner to corner; the length is Place's
        local at = ({ "TOPLEFT", "TOPRIGHT", "BOTTOMLEFT", "TOPLEFT" })[i]
        local cut = ns.Theme.texture["arc" .. self.radius .. "x1"] and self.radius or 0
        local tex = self.sides[name]
        tex:ClearAllPoints()
        tex:SetPoint(at, self.frame, at, i % 2 == 1 and cut or 0, i % 2 == 0 and -cut or 0)
    end
    self:Dress()
    self:Place()
    self:Paint()
    self:Light()
    self.frame:SetShown(not self.plain and not self.away)
    self:Run()
end

-- There, or away for now (a tab that is not the open one).
function Rim:Put(on)
    if self.away == not on then return end
    self.away = not on
    try(self, "Update")
end

function Rim:Run()
    if self.fits and not self.plain and self.frame:IsVisible() and moving() then Clock.Start(self) else Clock.Stop(self) end
end

function Rim:Still()
    self.gone, self.strength = true, 0
    self.frame:Hide()
    if self.halo then self.halo:Hide() end
end

local function set(rim, key, value)
    if rim[key] == value or rim.gone then return end
    rim[key] = value
    try(rim, "Light")
end

-- The bold edge of the same card is there now (its Trim says so).
function Rim:Cover(on) set(self, "covered", on and true or false) end

-- A button the mouse is on.
function Rim:Over(on) set(self, "over", on and true or false) end

-- The one chosen of several: as bright as it gets, with a soft light round it.
function Rim:Strong(on) set(self, "strong", on and true or false) end

-- A light that is always there, for the main button.
function Rim:Base(strength) set(self, "base", strength) end

local made = 0

-- Give a frame a really thin rainbow edge that runs slowly by itself. radius: that of its
-- corners, 5, 8, 9, 10, 11, 12, 13 or 17. Night Sky only; elsewhere the frame's own
-- outline is all there is. A card with a Trim as well shows that one while it is pointed
-- at. top: the edge starts so many pixels below the top of the frame. Returns the edge,
-- kept as frame.rim.
function Widgets.Rim(frame, radius, top)
    made = made + 1
    local rim = setmetatable({ card = frame, thin = true, always = true, thickness = 1, radius = radius or 10,
        strength = 0, covered = false, over = false, strong = false, phase = made * START % 1, sides = {} }, Rim)
    rim.frame = CreateFrame("Frame", nil, frame)
    rim.frame:SetPoint("TOPLEFT", frame, "TOPLEFT", 0, -(top or 0))
    rim.frame:SetPoint("BOTTOMRIGHT", frame, "BOTTOMRIGHT", 0, 0)
    for _, name in ipairs(SIDES) do
        rim.sides[name] = rim.frame:CreateTexture(nil, "OVERLAY")
        freely(rim.sides[name])
    end
    rim.corners = fourCorners(rim.frame, "OVERLAY", 0, rim.radius)
    for _, tex in pairs(rim.corners) do freely(tex) end
    frame.rim = rim
    rim.frame:SetScript("OnSizeChanged", function() try(rim, "Resize") end)
    rim.frame:SetScript("OnShow", function() try(rim, "Update") end)
    rim.frame:SetScript("OnHide", function() Clock.Stop(rim) end)
    known[rim] = true
    try(rim, "Update")
    return rim
end

-- Make a button look raised: light on its upper edge and shade on its lower one, the thin
-- edge, and a light round it while it is pointed at. radius: 5, 9, 10, 13 or 17; base: how
-- strong the light is at rest. Method b:Lift(over, down, off); pressed, the button goes
-- down with its words. Night Sky only.
function Widgets.Raise(b, radius, base)
    b.bevel = b:CreateTexture(nil, "BACKGROUND", nil, 2)
    b.bevel:SetPoint("TOPLEFT", b, "TOPLEFT", 0, 0)
    b.bevel:SetPoint("BOTTOMRIGHT", b, "BOTTOMRIGHT", 0, 0)
    local able = Widgets.Sliced(b.bevel, ns.Theme.texture["bevel" .. radius], radius)
    Widgets.VertexColor(b.bevel, "white")
    local rim = Widgets.Rim(b, radius)
    local isOff, isDown, up = false, false, nil          -- up: where the words stand when it is not pressed
    local function show() b.bevel:SetShown(able and starry() and not isDown and not isOff) end
    function b:Lift(over, down, off)
        isOff, down = off and true or false, down and true or false
        rim:Over(over and not off)
        rim:Base(not off and base or 0)
        if down ~= isDown then
            isDown = down
            if down then up = { self.label:GetPoint(1) } end
            if up and up[1] then
                self.label:ClearAllPoints()
                self.label:SetPoint(up[1], up[2], up[3], up[4], up[5] - (down and 1 or 0))
            end
        end
        show()
    end
    Widgets.OnRepaint(show)
    b:Lift(false, false, false)
end

-- A soft shadow under a frame that lies over the game: Night Sky only.
function Widgets.Shadow(frame)
    local L, tex = ns.Theme.layout, frame:CreateTexture(nil, "BACKGROUND", nil, -8)
    tex:SetPoint("TOPLEFT", frame, "TOPLEFT", -L.shadowOut, L.shadowOut - 6)
    tex:SetPoint("BOTTOMRIGHT", frame, "BOTTOMRIGHT", L.shadowOut, -L.shadowOut - 6)
    local able = Widgets.Sliced(tex, ns.Theme.texture.shadow, L.shadowCut)
    Widgets.VertexColor(tex, "white")
    local function show() tex:SetShown(able and starry()) end
    Widgets.OnRepaint(show)
    show()
    frame.shadow = tex
end

-- The icon a rainbow rolls over ----------------------------------------------------------

local CROP = 0.07        -- the game's own icons have a dull rim: it is left out
local GLOWS = 4          -- slices of the glow; it is soft, so a few will do
local WAVE, SHINE = 0.8, 0.7     -- how strong the wave is, and the light added to it
local TINT = 0.45        -- and the whole icon's tint, where there is no wave

local Glow = {}

-- What is shown: the file, the part of it (left, right, top, bottom), and its
-- glow; nothing while an item's picture is still on its way.
local function shownArt(icon)
    if icon.kind == "painted" then
        local picture = icon.picture
        local glow = picture.illustrated and ART .. "glow-" .. picture.art .. ".tga" or nil
        return picture.file, 0, 1, 0, 1, glow, 0
    end
    if icon.kind == "own" then return icon.file, 0, 1, 0, 1, ns.Theme.texture.glow, 0 end
    local file = icon.kind == "item" and icon.iconFile or icon.kind == "game" and icon.file or nil
    if file then return file, CROP, 1 - CROP, CROP, 1 - CROP, ns.Theme.texture.glow, 1 end
    return nil
end

-- Built the first time the icon is pointed at: upright slices of a grey copy to
-- take the colours, the same again as added light, one uncut copy for a game
-- that cannot shade a picture from side to side, and the glow behind.
local function buildWave(icon)
    local wave, shine, glow = {}, {}, {}
    icon.slices = math.min(math.max(math.floor(icon.size / 4 + 0.5), 5), 12)
    local function piece(layer, sublevel, blend)
        local tex = icon:CreateTexture(nil, layer, nil, sublevel)
        if blend and tex.SetBlendMode then tex:SetBlendMode(blend) end
        freely(tex)
        tex:Hide()
        return tex
    end
    for i = 1, icon.slices do
        wave[i] = piece("OVERLAY", 1)
        shine[i] = piece("OVERLAY", 2, "ADD")
    end
    icon.whole = piece("OVERLAY", 1)
    for i = 1, GLOWS do glow[i] = piece("BACKGROUND", -1) end
    icon.wave, icon.shine, icon.glow = wave, shine, glow     -- all of it, or nothing
end

local function slice(icon, tex, file, i, count, left, bottom, size, l, r, t, b)
    tex:SetTexture(file)
    tex:SetTexCoord(l + (r - l) * (i - 1) / count, l + (r - l) * i / count, t, b)
    tex:ClearAllPoints()
    tex:SetPoint("BOTTOMLEFT", icon, "BOTTOMLEFT", left + size * (i - 1) / count, bottom)
    tex:SetSize(size / count, size)
end

-- Put the picture shown now on every slice.
local function dressWave(icon)
    local file, l, r, t, b, glow, inset = shownArt(icon)
    icon.waveArt = file
    if not file then return end
    local size = icon.size - 2 * inset
    for i = 1, icon.slices do
        for _, tex in ipairs({ icon.wave[i], icon.shine[i] }) do
            slice(icon, tex, file, i, icon.slices, inset, inset, size, l, r, t, b)
            tex:SetDesaturated(true)
        end
    end
    slice(icon, icon.whole, file, 1, 1, inset, inset, size, l, r, t, b)
    icon.whole:SetDesaturated(true)
    local wide = icon.size * ns.Theme.layout.iconGlow
    local out = (icon.size - wide) / 2
    icon.glowArt = glow ~= nil
    for i = 1, GLOWS do
        local tex = icon.glow[i]
        if glow and tex:SetTexture(glow) ~= false then
            slice(icon, tex, glow, i, GLOWS, out, out, wide, 0, 1, 0, 1)
        else
            icon.glowArt = false
        end
    end
end

local function showWave(icon, on)
    if not icon.wave then return end
    for i = 1, icon.slices do
        icon.wave[i]:SetShown(on and not icon.uncut)
        icon.shine[i]:SetShown(on and not icon.uncut)
    end
    icon.whole:SetShown(on and icon.uncut or false)
    for i = 1, GLOWS do icon.glow[i]:SetShown(on and icon.glowArt) end
end

-- The colours along a row of slices; false when the game cannot shade them.
local function shade(icon, list, left, size, strength)
    local lap = icon.size * ns.Theme.motion.roll
    for i = 1, #list do
        local a = (left + size * (i - 1) / #list) / lap - icon.phase
        local b = (left + size * i / #list) / lap - icon.phase
        if not Widgets.Gradient(list[i], "icon", a, b, strength) then return false end
    end
    return true
end

local function paintWave(icon)
    local s = icon.strength
    if not icon.uncut then
        local _, l = shownArt(icon)
        local inset = l == 0 and 0 or 1
        local size = icon.size - 2 * inset
        local ok = shade(icon, icon.wave, inset, size, WAVE * s) and shade(icon, icon.shine, inset, size, SHINE * s)
        if not ok then
            icon.uncut = true
            showWave(icon, true)
        end
    end
    if icon.uncut then Widgets.VertexColor(icon.whole, "icon", -icon.phase, TINT * s) end
    if icon.glowArt then
        local wide = icon.size * ns.Theme.layout.iconGlow
        if icon.uncut or not shade(icon, icon.glow, (icon.size - wide) / 2, wide, s) then
            for i = 1, GLOWS do Widgets.VertexColor(icon.glow[i], "icon", -icon.phase, s) end
        end
    end
end

function Glow:Step(seconds)
    hasLeft(self)
    local motion = ns.Theme.motion
    self.phase = (self.phase + seconds / (self.uncut and motion.tint or self.beat)) % 1
    local change = seconds / motion.fade
    self.strength = self.on and math.min(1, self.strength + change) or math.max(0, self.strength - change)
    if self.strength == 0 then
        Clock.Stop(self)
        showWave(self, false)
    else
        paintWave(self)
    end
end

function Glow:Update()
    local able = starry() and not self.broken
    if self.leaving and not (able and moving()) then
        self.on, self.leaving = false, nil               -- no step will look for the mouse
    end
    for _, edge in pairs(self.edges) do Widgets.VertexColor(edge, self.on and "accent" or "iconLine") end
    local file = shownArt(self)
    local wanted = file and self.on and able and self:IsVisible()
    if wanted and not self.wave then buildWave(self) end
    if not self.wave then return end
    if wanted then dressWave(self) end
    if able and moving() and file and self:IsVisible() and (wanted or self.strength > 0) then
        if wanted or self.waveArt == file then
            Clock.Start(self)
            showWave(self, true)
            paintWave(self)
            return
        end
    end
    -- at rest, or still colours
    Clock.Stop(self)
    self.strength = wanted and 1 or 0
    if wanted then paintWave(self) end
    showWave(self, wanted and true or false)
end

-- After an error: the plain icon.
function Glow:Still()
    self.strength = 0
    showWave(self, false)
    if self.leaving then self:Leave() end
end

function Glow:Hover(on)
    on = on and true or false
    self.leaving = nil
    if on == self.on then return end
    self.on = on
    try(self, "Update")
end

function Glow:Leave()
    self:Hover(false)
end

function Glow:Follow(frame)
    follow(self, frame)
end

-- Another size, for an icon that is used again.
function Glow:Resize(size)
    if size == self.size then return end
    self.size = size
    self:SetSize(size, size)
    self.picture:SetSize(size, size)
    try(self, "Update")
end

-- Show what kind of picture the icon has now, and let the wave follow.
local function present(icon, kind, file)
    if file ~= nil and icon.texture:SetTexture(file) == false then file = nil end    -- the plain symbol instead
    icon.kind, icon.file = kind, file
    if kind ~= "item" then icon.itemID, icon.iconFile = nil, nil end
    local art = shownArt(icon)
    local framed = art ~= nil and (kind == "item" or kind == "game")
    icon.picture:SetShown(kind == "painted")
    icon.blank:SetShown(art == nil)
    icon.texture:SetShown(art ~= nil and kind ~= "painted")
    if art and kind ~= "painted" then
        local k, inset = framed and CROP or 0, framed and 1 or 0
        icon.texture:SetTexture(art)
        icon.texture:SetTexCoord(k, 1 - k, k, 1 - k)
        icon.texture:ClearAllPoints()
        icon.texture:SetPoint("TOPLEFT", icon, "TOPLEFT", inset, -inset)
        icon.texture:SetPoint("BOTTOMRIGHT", icon, "BOTTOMRIGHT", -inset, inset)
    end
    for _, edge in pairs(icon.edges) do edge:SetShown(framed) end
    if art == nil then icon.strength = 0 end
    try(icon, "Update")
end

-- An icon in full colour. Pointed at, a rainbow rolls across it in waves and
-- glows around it; beat is the seconds a wave takes (Theme.motion.beat; 1.1 in the
-- menu). In the other themes it only gets a brighter edge. The icon does not
-- take the mouse: tell it with Hover(on), or let it Follow(frame), the card or
-- button it is on. What it shows:
--   SetItem(itemID)     an item; a plain symbol until its picture arrives
--   SetPainted(name)    one of our painted pictures ("tailoring", "gold")
--   SetTexture(file)    any other: a game icon gets a frame, our own stands free
-- Resize(size) makes it larger or smaller.
function Widgets.GlowIcon(parent, size, beat)
    local icon = Widgets.Icon(parent, nil)
    local setItem = icon.SetItem
    icon:SetSize(size, size)
    icon.size, icon.beat = size, beat or ns.Theme.motion.beat
    icon.on, icon.phase, icon.strength = false, 0, 0
    icon.picture = Widgets.Symbol(icon, "item", size, "accent")
    icon.picture:SetPoint("CENTER", icon, "CENTER", 0, 0)
    icon.edges = Widgets.FlatEdges(icon)
    for name, fn in pairs(Glow) do icon[name] = fn end
    function icon:SetItem(itemID)
        setItem(self, itemID)
        if itemID == nil then self.iconFile = nil end
        present(self, "item")
    end
    function icon:OnArrived() present(self, "item") end
    function icon:SetPainted(name)
        self.picture:SetPainted(name)
        present(self, "painted")
    end
    function icon:SetTexture(file)
        local game = type(file) == "number" or tostring(file):lower():find("^interface\\icons\\") ~= nil
        present(self, game and "game" or "own", file)
    end
    icon:SetScript("OnShow", function(self) try(self, "Update") end)
    icon:SetScript("OnHide", function(self)
        Clock.Stop(self)
        self.on, self.leaving, self.strength = false, nil, 0
        try(self, "Update")
    end)
    known[icon] = true
    present(icon, "item")
    return icon
end

-- The sky ------------------------------------------------------------------------------------

-- The width and height a whole sky is drawn at.
local SKIES = {
    lit = { file = "skyLit", tint = "skyLit", width = 820, height = 410 },
    dim = { file = "skyDim", tint = "white", width = 760, height = 380 },
}
local skies = setmetatable({}, { __mode = "k" })

local Sky = {}
Sky.__index = Sky

-- Show the part of the sky that starts at x, y. A card that would look past the
-- end of the sky sees its last part, and one larger than the sky a larger sky.
function Sky:Place()
    local w, h = self.watch:GetWidth(), self.watch:GetHeight()
    if w <= 0 or h <= 0 then return end
    local def = SKIES[self.kind]
    local width = self.width or def.width
    local height = width * def.height / def.width
    local grow = math.max(1, w / width, h / height)
    width, height = width * grow, height * grow
    local x = math.max(0, math.min(self.x % width, width - w))
    local y = math.max(0, math.min(self.y % height, height - h))
    self.picture:SetTexCoord(x / width, (x + w) / width, y / height, (y + h) / height)
end

function Sky:Update()
    local def = SKIES[self.kind]
    local on = starry() and self.picture:SetTexture(ns.Theme.texture[def.file]) ~= false
    self.picture:SetShown(on)
    Widgets.VertexColor(self.picture, def.tint)
    local round = on and self.shape.rounded and cornerArt(self.corners, ns.Theme.texture.cut10)
    for name, tex in pairs(self.corners) do
        tex:SetShown(round and (not self.band or self.band == name) or false)
        Widgets.VertexColor(tex, self.ground)
    end
    if on then self:Place() end
end

-- Another part of the sky, or the other sky.
function Sky:Set(kind, x, y, width)
    self.kind, self.x, self.y, self.width = SKIES[kind] and kind or "dim", x or 0, y or 0, width
    self:Update()
end

-- The colour the card stands on, by its name, when it is not the window's.
function Sky:Behind(colorName)
    self.ground = colorName
    self:Update()
end

-- A band of sky along an edge of the window instead of a card: no outline, and
-- round only at this one corner ("bottomright").
function Sky:Band(corner)
    self.band = corner
    self.shape:SetShown(false)
    self:Update()
end

-- Make a frame a card with 10-pixel corners and a star field behind its content:
-- kind "lit" for the one card that matters, "dim" for the rest; x and y say which
-- part of the sky, so that two cards do not look the same; width is how wide the
-- whole sky is drawn (820 or 760; 460 suits small things). Only Night Sky has the
-- picture; the other themes show their panel colour. The outline is
-- sky.shape:Color(nil, name). Called again for the same frame it moves its sky.
-- Words on the lit sky: text, textDim, link, missName, missText, starHave, good,
-- warn, yellow and white. The brightest clouds are too bright for words in accent,
-- starLack, bad, orange or green (3.6 to 4.4 to 1): use those there for stars and
-- shapes. The dim sky takes them all, but grey is too dark for words on either.
function Widgets.Sky(frame, kind, x, y, width)
    local sky = frame.sky
    if not sky then
        sky = setmetatable({ ground = "bg" }, Sky)
        frame.sky = sky
        sky.shape = Widgets.Rounded(frame, "card10", "panel", "listLine")
        sky.picture = frame:CreateTexture(nil, "BACKGROUND", nil, 1)
        sky.picture:SetAllPoints(frame)
        -- the sky is square: its corners are covered in the colour behind the card
        sky.corners = fourCorners(frame, "BACKGROUND", 2, 10)
        sky.watch = CreateFrame("Frame", nil, frame)
        sky.watch:SetAllPoints(frame)
        sky.watch:SetScript("OnSizeChanged", function() sky:Place() end)
        sky.watch:SetScript("OnShow", function() sky:Place() end)
        skies[sky] = true
    end
    sky:Set(kind, x, y, width)
    return sky
end

Widgets.OnRepaint(function()
    for sky in pairs(skies) do sky:Update() end
end)

-- The line under the title ------------------------------------------------------------------------

local Line = {}
Line.__index = Line

function Line:Paint()
    if self.plain then return end
    local motion = ns.Theme.motion
    local from = -self.phase % 1
    local laps = math.min(self.frame:GetWidth() / motion.lap, motion.laps - 1)     -- it never runs off the strip
    self.tex:SetTexCoord(from / motion.laps, (from + laps) / motion.laps, 0, 1)
end

function Line:Step(seconds)
    if hasLeft(self) then return end
    local motion = ns.Theme.motion
    self.phase = (self.phase + seconds * motion.run / motion.lap) % 1
    self:Paint()
end

function Line:Update()
    local tex, texture = self.tex, ns.Theme.texture
    self.plain = self.broken or not starry() or tex:SetTexture(texture.rainbow) == false
    if self.plain then
        local soft = tex:SetTexture(texture.hairline) ~= false
        if not soft then tex:SetTexture(texture.flat) end
        tex:SetTexCoord(0, 1, 0, 1)
        Widgets.VertexColor(tex, soft and "hairline" or "border")
    else
        Widgets.VertexColor(tex, "white")
    end
    local on = self.on and not self.plain
    tex:SetHeight(on and 2 or ns.Theme.layout.border)
    self:Paint()
    if on and moving() and self.frame:IsVisible() then
        Clock.Start(self)
    else
        Clock.Stop(self)
        if self.leaving then self:Leave() end
    end
end

function Line:Hover(on)
    self.leaving = nil
    if on == self.on then return end
    self.on = on
    try(self, "Update")
end

function Line:Leave()
    self:Hover(false)
end

-- A thin rainbow along the bottom of a frame, inside the window's rim. It is a
-- little bolder and runs while the frame is pointed at. In the other themes, and
-- without its picture, a bright line that fades out at its ends.
function Widgets.RunningLine(frame)
    local line = setmetatable({ frame = frame, on = false, phase = 0 }, Line)
    local px = ns.Theme.layout.border
    line.tex = frame:CreateTexture(nil, "ARTWORK")
    line.tex:SetPoint("BOTTOMLEFT", frame, "BOTTOMLEFT", px, 0)
    line.tex:SetPoint("BOTTOMRIGHT", frame, "BOTTOMRIGHT", -px, 0)
    freely(line.tex)
    follow(line, frame)
    frame:HookScript("OnHide", function() line:Hover(false) end)
    frame:HookScript("OnSizeChanged", function() try(line, "Paint") end)
    known[line] = true
    try(line, "Update")
    return line
end

-- The painting that stands out of its card ---------------------------------------------------------------

local Scene = {}
Scene.__index = Scene

function Scene:Step(seconds)
    hasLeft(self)
    local motion = ns.Theme.motion
    self.phase = (self.phase + seconds / motion.tint) % 1
    local change = seconds / motion.fade
    self.strength = self.on and math.min(1, self.strength + change) or math.max(0, self.strength - change)
    self:Paint()
    if self.strength == 0 then Clock.Stop(self) end
end

function Scene:Paint()
    self.light:SetShown(self.strength > 0)
    if self.strength > 0 then Widgets.VertexColor(self.light, "edge", self.phase, self.strength) end
end

function Scene:Update()
    local L, picture = ns.Theme.layout, self.picture
    -- the outline picture is square and stays on the card
    local painted = picture.illustrated and true or false
    local high = painted and L.scene or L.plan - 4 * ns.Theme.space.m
    picture:SetSize(painted and 2 * high or high, high)
    picture:ClearAllPoints()
    if painted then picture:SetPoint("TOPRIGHT", self.card, "TOPRIGHT", 0, L.sceneUp)
    else picture:SetPoint("RIGHT", self.card, "RIGHT", -2 * ns.Theme.space.xl, 0) end
    local able = painted and starry() and not self.broken
        and self.light:SetTexture(ART .. "glow-" .. picture.art .. ".tga") ~= false
    if able and moving() and self.frame:IsVisible() and (self.on or self.strength > 0) then
        Clock.Start(self)
    else
        Clock.Stop(self)
        self.strength = able and self.on and self.frame:IsVisible() and 1 or 0
        if self.leaving then self:Leave() end
    end
    self:Paint()
end

function Scene:Hover(on)
    self.leaving = nil
    if on == self.on then return end
    self.on = on
    try(self, "Update")
end

function Scene:Leave()
    self:Hover(false)
end

-- The large painting at the right of a card (Theme.layout.plan high). It stands
-- above the card and in front of its running edge. Pointed at, the light behind it
-- fades from colour to colour; it is too large for anything quicker. Method of the
-- frame it returns: SetScene("valley" or "gate"). Its picture is frame.picture.
function Widgets.Scene(card)
    local L = ns.Theme.layout
    local frame = CreateFrame("Frame", nil, card)
    frame:SetFrameLevel(card:GetFrameLevel() + 5)
    frame:SetPoint("TOPRIGHT", card, "TOPRIGHT", 0, L.sceneUp)
    frame:SetSize(2 * L.scene, L.scene)
    frame.picture = Widgets.Symbol(frame, "valley", L.scene, "accent")
    frame.light = frame:CreateTexture(nil, "BACKGROUND")
    frame.light:SetPoint("TOPLEFT", frame, "TOPLEFT", -L.sceneGlow, L.sceneGlow)
    frame.light:SetPoint("BOTTOMRIGHT", frame, "BOTTOMRIGHT", L.sceneGlow, -L.sceneGlow)
    local scene = setmetatable({ frame = frame, card = card, picture = frame.picture, light = frame.light,
        on = false, phase = 0, strength = 0 }, Scene)
    function frame:SetScene(name)
        if name == self.scene then return end
        self.scene = name
        self.picture:SetSymbol(name)
        try(scene, "Update")
    end
    frame:SetScript("OnShow", function() try(scene, "Update") end)
    frame:SetScript("OnHide", function()
        scene.on, scene.leaving, scene.strength = false, nil, 0
        try(scene, "Update")
    end)
    follow(scene, frame)
    known[scene] = true
    try(scene, "Update")
    return frame
end

-- Shimmering words ------------------------------------------------------------------------------------

local Shimmer = {}
Shimmer.__index = Shimmer
local PER_LETTER, SHIMMERS = 0.07, 0.1      -- of the rainbow from letter to letter; seconds between two looks

-- The letters one by one, each in its own light colour of the rainbow.
function Shimmer:Paint()
    local out = {}
    local i = 0
    for letter in self.words:gmatch("[%z\1-\127\194-\244][\128-\191]*") do
        local r, g, b = Widgets.Color("edge", i * PER_LETTER - self.phase)
        i = i + 1
        out[i] = ("|cff%02x%02x%02x%s|r"):format(127 + r * 128, 127 + g * 128, 127 + b * 128, letter)
    end
    self.label:SetText(table.concat(out))
end

function Shimmer:Step(seconds)
    self.phase = (self.phase + seconds / ns.Theme.motion.shimmer) % 1
    self.waited = self.waited + seconds
    if self.waited < SHIMMERS then return end
    self.waited = 0
    self:Paint()
end

function Shimmer:Update()
    if starry() and not self.broken then self:Paint() else self.label:SetText(self.words) end
    if moving() and self.watch:IsVisible() then Clock.Start(self) else Clock.Stop(self) end
end

function Shimmer:Still()
    self.label:SetText(self.words)
end

-- A heading in title letters whose colours pass through it slowly, all the time it
-- is seen. In the other themes it is written in dim text. Returns the text, with
-- the plain words in label.words.
function Widgets.Shimmer(parent, words, sizeName)
    local text = Widgets.Label(parent, words, "story", sizeName, "textDim")
    text.words = words
    local shimmer = setmetatable({ label = text, words = words, phase = 0, waited = 0 }, Shimmer)
    shimmer.watch = CreateFrame("Frame", nil, parent)
    shimmer.watch:SetScript("OnShow", function() try(shimmer, "Update") end)
    shimmer.watch:SetScript("OnHide", function() Clock.Stop(shimmer) end)
    known[shimmer] = true
    try(shimmer, "Update")
    return text
end

-- A menu entry ------------------------------------------------------------------------------------------

local MENU_SKY, MENU_BEAT = 460, 1.1

-- A bar of night sky with a painted picture and a name; x and y: its part of the
-- sky. The chosen one has the bright sky, a star and a thin rainbow edge. Method:
-- MarkSelected(on).
function Widgets.MenuBar(parent, text, picture, x, y, onClick)
    local L, gap = ns.Theme.layout, ns.Theme.space.s + 2
    local b = CreateFrame("Button", nil, parent)
    b:SetHeight(L.menuBar)
    b:RegisterForClicks("LeftButtonUp")
    b.sky = Widgets.Sky(b, "dim", x, y, MENU_SKY)
    b.shape = b.sky.shape
    b.icon = Widgets.GlowIcon(b, L.menuIcon, MENU_BEAT)
    b.icon:SetPoint("LEFT", b, "LEFT", gap, 0)
    b.icon:SetPainted(picture)
    b.symbol = b.icon.picture
    b.label = Widgets.Label(b, text, "calm", "popPair", "text")
    b.label:SetPoint("LEFT", b.icon, "RIGHT", ns.Theme.space.s, 0)
    b.star = Widgets.Star(b, 12)
    b.star:Set("accent")
    b.star:SetPoint("RIGHT", b, "RIGHT", -ns.Theme.space.xs, 0)
    -- as high as the menu has room for; folded only its picture is left, and pointing at it says the rest
    function b:Shape(wide, high, folded)
        self:SetSize(wide, high)
        self.folded = folded
        local size = math.min(L.menuIcon, high - 6)
        self.icon:Resize(size)
        self.icon:ClearAllPoints()
        if folded then self.icon:SetPoint("CENTER", self, "CENTER", 0, 0)
        else self.icon:SetPoint("LEFT", self, "LEFT", gap, 0) end
        self.label:SetShown(not folded)
        self.star:SetShown(self.selected and not folded)
    end
    local over = false
    local function paint()
        b.shape:Color(b.selected and "selected" or over and "panelAlt" or "panel",
            b.selected and "accent" or over and "btnBorderHover" or "border")
    end
    function b:MarkSelected(on)
        on = on and true or false
        if on == self.selected then return end           -- said again at every refresh
        self.selected = on
        if on then self.sky:Set("lit", 118, 84) else self.sky:Set("dim", x, y, MENU_SKY) end
        Widgets.Font(self.label, on and "calmStrong" or "calm", "popPair")
        self.star:SetShown(on and not self.folded)
        self.rim:Strong(on)
        paint()
    end
    b:SetScript("OnEnter", function(self)
        over = true
        paint()
        if self.folded and GameTooltip then
            GameTooltip:SetOwner(self, "ANCHOR_RIGHT")
            GameTooltip:SetText(text)
            GameTooltip:Show()
        end
    end)
    local function leave(self)
        over = false
        paint()
        if GameTooltip and GameTooltip:IsOwned(self) then GameTooltip:Hide() end
    end
    b:SetScript("OnLeave", leave)
    b:SetScript("OnHide", leave)
    b:SetScript("OnClick", function(self, mouse)
        Widgets.ReleaseKeyboard()
        onClick(self, mouse)
    end)
    b.trim = Widgets.Trim(b, 2)
    Widgets.Rim(b, 10)
    b.icon:Follow(b)
    b:MarkSelected(false)
    return b
end

-- The main button -------------------------------------------------------------------------------

-- The one main action of a page or pop-up: violet with white letters in Night
-- Sky, the theme's own colours elsewhere. Methods:
-- SetLabel(text), SetEnabled(on), and minWidth; and Fit(width) for a button as
-- wide as its card. Switched off it is flat and dim, darker than an ordinary
-- button that works. small: for a row of ordinary buttons.
local MAIN_LIGHT = 0.3
function Widgets.MainButton(parent, text, onClick, small)
    local T = ns.Theme
    local b = CreateFrame("Button", nil, parent)
    b:SetHeight(small and T.layout.mainSmall or T.layout.mainButton)
    b:RegisterForClicks("LeftButtonUp")
    b.shape = Widgets.Rounded(b, "card10", "mainBottom", "mainEdge")
    -- the upper colour, fading out over the lower one
    b.shine = b:CreateTexture(nil, "BACKGROUND", nil, 1)
    b.shine:SetPoint("TOPLEFT", b, "TOPLEFT", 0, 0)
    b.shine:SetPoint("BOTTOMRIGHT", b, "BOTTOMRIGHT", 0, 0)
    local shines = b.shape.rounded and Widgets.Sliced(b.shine, T.texture.shine, T.shape.card10.slice)
    b.label = Widgets.Label(b, "", "calmStrong", small and "popBody" or "popButton", "mainText")
    b.label:SetPoint("CENTER", b, "CENTER", 0, 0)
    b.label:SetJustifyH("CENTER")
    local pictureRoom = 0
    Widgets.ShadowColor(b.label, "mainShade")
    b.trim = newTrim(b, 2, false, 10)
    b.trim.nightOnly = true
    Widgets.Raise(b, 10, MAIN_LIGHT)

    local function paint()
        local on, over = b:IsEnabled(), b.over and "Hover" or ""
        b.shape:Color(not on and "panel" or b.down and "mainDown" or "mainBottom" .. over,
            on and "mainEdge" or "border")
        Widgets.VertexColor(b.shine, "mainTop" .. over)
        b.shine:SetShown(on and shines and not b.down or false)
        Widgets.TextColor(b.label, on and "mainText" or "textDim")
        b.trim:Hover(on and b.over or false)
        b:Lift(b.over, b.down, not on)
    end
    local function set(over, down)
        b.over, b.down = over, down
        paint()
    end

    function b:SetLabel(newText)
        if newText == self.text then return end          -- said again at every refresh
        self.text = newText
        self.label:SetText(newText or "")
        self:SetWidth(math.max(Widgets.TextWidth(self.label) + 2 * (small and T.space.m or T.space.l) + pictureRoom, self.minWidth or 0))
    end
    -- A small painted picture before the words (nil: none).
    function b:SetPicture(name)
        if name == self.pictureName then return end
        self.pictureName = name
        if name and not self.picture then
            self.picture = Widgets.Symbol(self, name, T.layout.mini + 2, "mainText")
            self.picture:SetPoint("RIGHT", self.label, "LEFT", -T.space.s, 0)
        end
        if name then self.picture:SetPainted(name) end
        if self.picture then self.picture:SetShown(name ~= nil) end
        pictureRoom = name and T.layout.mini + 2 + T.space.s or 0
        self.label:ClearAllPoints()
        self.label:SetPoint("CENTER", self, "CENTER", pictureRoom / 2, 0)
        local words = self.text
        self.text = nil
        self:SetLabel(words)
    end
    -- Exactly this wide. A label too long for that takes a second row, and the
    -- button is as much higher. Returns its height.
    function b:Fit(width)
        local room = width - 2 * T.space.s
        local long = Widgets.TextWidth(self.label) > room
        local height = T.layout.mainButton + (long and T.layout.mainRow or 0)
        self.label:SetWidth(long and room or 0)
        self:SetSize(width, height)
        return height
    end
    function b.trim:Leave() set(false, false) end
    local setEnabled = b.SetEnabled
    function b:SetEnabled(on)
        on = on and true or false
        if on == (self:IsEnabled() and true or false) then return end    -- said again at every refresh
        setEnabled(self, on)
        -- While it is off the game says nothing about the mouse. If it is there
        -- now, the edge looks at each step whether it still is.
        set(on and pointedAt(self), false)
        if find(self.trim) then self.trim.leaving = self end
    end
    function b:Enable() self:SetEnabled(true) end
    function b:Disable() self:SetEnabled(false) end

    b:SetScript("OnEnter", function() set(true, false) end)
    b:SetScript("OnLeave", function() set(false, false) end)
    b:SetScript("OnMouseDown", function() set(b.over, true) end)
    b:SetScript("OnMouseUp", function() set(b.over, false) end)
    b:SetScript("OnHide", function() set(false, false) end)
    b:SetScript("OnClick", function(self, mouse)
        Widgets.ReleaseKeyboard()
        if onClick then onClick(self, mouse) end
    end)
    b:SetLabel(text)
    paint()
    return b
end

-- Stars ---------------------------------------------------------------------------------------------

-- A four-pointed star. Method: Set("have"), filled; Set("lack"), hollow; or
-- Set(colour name), filled in that colour (a recipe's skill colour).
function Widgets.Star(parent, size)
    local star = parent:CreateTexture(nil, "ARTWORK")
    size = size or ns.Theme.layout.star
    star:SetSize(size, size)
    function star:Set(kind)
        local texture = ns.Theme.texture
        if self:SetTexture(kind == "lack" and texture.starHollow or texture.star) == false then
            self:SetTexture("Interface\\AddOns\\ForeverCompendium\\Art\\Symbols\\favourites.tga")
        end
        Widgets.VertexColor(self, kind == "have" and "starHave" or kind == "lack" and "starLack" or kind)
    end
    return star
end

local MOST_STARS = 3

-- "Need 2 more", with a hollow star for each missing one, three at most; small:
-- with one star and a little lower, where a name stands beside it. Method:
-- Set(missing); it hides when nothing is. Its width is its own; place one side.
function Widgets.NeedTag(parent, small)
    local L, space = ns.Theme.layout, ns.Theme.space
    local most = small and 1 or MOST_STARS
    local left, gap, right = space.s, space.xs, space.m
    if small then left, gap, right = 7, 6, 11 end
    local t = CreateFrame("Frame", nil, parent)
    t:SetHeight(small and L.needTagSmall or L.needTag)
    t.shape = Widgets.Rounded(t, "card12", "missFill", "missLine")      -- 24 high: half circles at its ends
    t.stars = {}
    for i = 1, most do
        t.stars[i] = Widgets.Star(t, L.star)
        t.stars[i]:Set("lack")
        t.stars[i]:SetPoint("LEFT", t, "LEFT", left + (i - 1) * (L.star + 2), 0)
    end
    t.label = Widgets.Label(t, "", "calmStrong", small and "popSmall" or "popBody", "missText")
    t.label:SetWordWrap(false)
    function t:Set(missing)
        missing = math.floor(tonumber(missing) or 0)
        if missing == self.missing and self:IsShown() == (missing > 0) then return end
        self.missing = missing
        self:SetShown(missing > 0)
        if missing <= 0 then return end
        local count = math.min(missing, most)
        for i = 1, most do self.stars[i]:SetShown(i <= count) end
        self.label:SetText("Need " .. missing .. " more")
        self.label:ClearAllPoints()
        self.label:SetPoint("LEFT", self.stars[count], "RIGHT", gap, 0)
        local stars = count * (L.star + 2) - 2
        self:SetWidth(left + stars + gap + math.ceil(Widgets.TextWidth(self.label)) + right)
    end
    t:Hide()
    return t
end
