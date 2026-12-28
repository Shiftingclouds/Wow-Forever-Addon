-- UI stand-in, loaded on top of wowstub.lua. CreateFrame returns a widget whose
-- methods keep simple state (size, points, scripts, visibility, text).
--
-- Each widget type has its own method set, close to the real one (Frame,
-- Button, EditBox, ScrollFrame, GameTooltip; Texture and FontString regions),
-- so calling a method the real type does not have fails loudly ("attempt to
-- call method ... (a nil value)"). Setting a script the type does not have
-- raises, as in the game. SetText on a FontString or EditBox raises until a
-- font is set. Sizes are 0 until set, either directly or by anchoring two
-- opposite edges; positions are worked out from the anchors.
--
-- It proves the addon's own logic runs; it cannot prove a game function is
-- used the way the game expects.
-- UIStub.missingTextures[path] = true makes Texture:SetTexture(path) fail (it
-- returns false, as in the game); UIStub.missingFonts[path] = true does the
-- same for SetFont; UIStub.missingTemplates[name] = true makes CreateFrame
-- with that template raise. UIStub.TextureMethods is the texture method table, so a
-- test can take a method away to stand for an older client.
-- UIStub.Tick(seconds, times) lets time pass: it runs OnUpdate on every visible
-- frame that has one, `times` times.
-- UIStub.mouseOver = the frame at the mouse's place. IsMouseOver is true for it
-- even while it is hidden or covered: the game only compares places.
-- UIStub.mouseFocus = the frame that has the mouse, when that is another one: a
-- button on that frame, or a window in front of it. GetMouseFoci names it.
UIStub = { requested = {}, icons = {}, cursor = { 0, 0 }, onLoadData = nil, loadCalls = 0,
    missingTextures = {}, missingFonts = {}, missingTemplates = {} }

local function merge(...)
    local out = {}
    for i = 1, select("#", ...) do
        for k, v in pairs((select(i, ...))) do out[k] = v end
    end
    return out
end

local function set(...)
    local out = {}
    for i = 1, select("#", ...) do out[(select(i, ...))] = true end
    return out
end

-- Region: every widget, frames and layered regions alike ---------------------

local POINTS = set("TOPLEFT", "TOP", "TOPRIGHT", "LEFT", "CENTER", "RIGHT",
    "BOTTOMLEFT", "BOTTOM", "BOTTOMRIGHT")

local function checkPoint(p)
    if not POINTS[p] then error("bad anchor point " .. tostring(p), 3) end
end

local newWidget

local function sizeKey(self) return tostring(self.width) .. "x" .. tostring(self.height) end

local function tellSize(self)
    local fn = self.scripts and self.scripts.OnSizeChanged
    if fn then fn(self, self:GetWidth(), self:GetHeight()) end
    -- a child laid over the whole of this (SetAllPoints), or held by two points, has a new
    -- size too
    for _, c in ipairs(self.stubChildren or {}) do
        local p = c.points[1]
        local over = p and p[1] == "ALL" and (p[2] == nil or p[2] == self)
        if over or (c.points[2] and c.scripts) then tellSize(c) end
    end
end

local function sizeChanged(self, old)
    if old ~= sizeKey(self) then tellSize(self) end
end

local Region = { tell = tellSize }
function Region:GetObjectType() return self.kind end
function Region:IsObjectType(kind) return self.kind == kind end
function Region:GetName() return self.name end
function Region:SetSize(w, h)
    local old = sizeKey(self)
    self.width, self.height = w, h
    sizeChanged(self, old)
end
function Region:SetWidth(w)
    local old = sizeKey(self)
    self.width = w
    sizeChanged(self, old)
end
function Region:SetHeight(h)
    local old = sizeKey(self)
    self.height = h
    sizeChanged(self, old)
end
function Region:SetPoint(point, rel, relPoint, x, y)
    checkPoint(point)
    if type(rel) == "number" then rel, relPoint, x, y = nil, nil, rel, relPoint end
    if type(rel) == "string" then rel = _G[rel] end
    if relPoint ~= nil then checkPoint(relPoint) end
    self.points[#self.points + 1] = { point, rel, relPoint or point, x or 0, y or 0 }
    if #self.points == 2 and self.scripts then self.tell(self) end      -- held by two points: a size of its own
end
function Region:ClearAllPoints() self.points = {} end
function Region:SetAllPoints(rel) self.points = { { "ALL", rel } } end
function Region:GetPoint(i)
    local p = self.points[i or 1]
    local all = self.points[1]
    if all and all[1] == "ALL" then                         -- the game answers with two corners
        local corner = ({ "TOPLEFT", "BOTTOMRIGHT" })[i or 1]
        if not corner then return nil end
        return corner, all[2] or self:GetParent(), corner, 0, 0
    end
    if not p then return nil end
    return p[1], p[2], p[3], p[4], p[5]
end
function Region:GetNumPoints() return self.points[1] and self.points[1][1] == "ALL" and 2 or #self.points end
function Region:SetParent(p) self.parent = p end
function Region:GetParent() return self.parent end
function Region:SetAlpha(a) self.alpha = a end
function Region:GetAlpha() return self.alpha end
-- As in the game, OnShow and OnHide follow visibility: hiding a widget fires
-- OnHide on it and on every descendant that was visible; showing one fires
-- OnShow on it and on every descendant that becomes visible. Parents first.
local function visibleNow(root, out)
    if root:IsVisible() then
        out[root] = true
        for _, c in ipairs(root.stubChildren or {}) do visibleNow(c, out) end
    end
    return out
end

local function fireChanged(root, before, script, nowVisible)
    if (before[root] or false) ~= nowVisible and root:IsVisible() == nowVisible then
        local fn = root.scripts and root.scripts[script]
        if fn then fn(root) end
    end
    for _, c in ipairs(root.stubChildren or {}) do fireChanged(c, before, script, nowVisible) end
end

function Region:Show()
    local before = visibleNow(self, {})
    self.shown = true
    fireChanged(self, before, "OnShow", true)
end
function Region:Hide()
    local before = visibleNow(self, {})
    self.shown = false
    fireChanged(self, before, "OnHide", false)
end
function Region:SetShown(on) if on then self:Show() else self:Hide() end end
function Region:IsShown() return self.shown end
function Region:IsVisible()
    if not self.shown then return false end
    if self.parent and self.parent.IsVisible then return self.parent:IsVisible() end
    return true
end

-- Scripts and the mouse: frames and script regions (textures, font strings)
function Region:SetScript(kind, fn)
    if not self.scriptNames[kind] then
        error(self.kind .. ' doesn\'t have a "' .. tostring(kind) .. '" script', 2)
    end
    self.scripts[kind] = fn
end
function Region:GetScript(kind) return self.scripts[kind] end
function Region:HasScript(kind) return self.scriptNames[kind] or false end
function Region:EnableMouse(on) self.mouse = on end
function Region:EnableMouseMotion(on) self.mouseMotion = on end
function Region:IsMouseEnabled() return self.mouse or false end
function Region:IsMouseOver() return UIStub.mouseOver == self end
function Region:GetEffectiveScale()
    local parentScale = self.parent and self.parent.GetEffectiveScale and self.parent:GetEffectiveScale() or 1
    return parentScale * (self.scale or 1)
end
function Region:HookScript(kind, fn)
    local old = self.scripts[kind]
    self:SetScript(kind, function(...) if old then old(...) end fn(...) end)
end

-- Layout: the rectangle of a widget from its anchors and size -----------------

local function sides(point)
    local h = point:find("LEFT") and "L" or (point:find("RIGHT") and "R" or "C")
    local v = point:find("TOP") and "T" or (point:find("BOTTOM") and "B" or "C")
    return h, v
end

local rectOf

-- The size a widget has without anchors: set, or for a font string its text (a
-- width or height of 0 gives a font string its own back, as in the game).
local function ownSize(w)
    local width, height = w.width, w.height
    if w.kind == "FontString" then
        width = width and width > 0 and width or w:GetUnboundedStringWidth()
        height = height and height > 0 and height or (w.font and w.font[2]) or 0
    end
    return width or 0, height or 0
end

-- left, right, bottom, top, and whether both horizontal edges are anchored
-- `known`: what this one question has worked out already, as a widget held at two points asks for the
-- same one twice at every level. It ends with the question, so it is never out of date.
rectOf = function(w, depth, known)
    depth, known = (depth or 0) + 1, known or {}
    if depth > 64 then error("anchor loop", 2) end
    if w == UIParent then return 0, w.width, 0, w.height, true, true end
    local k = known[w]
    if k then return k[1], k[2], k[3], k[4], k[5], k[6] end
    local l, r, b, t, cx, cy
    for _, p in ipairs(w.points) do
        local rel = p[2] or w.parent or UIParent
        local rl, rr, rb, rt = rectOf(rel, depth, known)
        if p[1] == "ALL" then
            l, r, b, t = rl, rr, rb, rt
        else
            local rh, rv = sides(p[3])
            local ax = (rh == "L" and rl) or (rh == "R" and rr) or (rl + rr) / 2
            local ay = (rv == "B" and rb) or (rv == "T" and rt) or (rb + rt) / 2
            local h, v = sides(p[1])
            ax, ay = ax + p[4], ay + p[5]
            if h == "L" then l = ax elseif h == "R" then r = ax else cx = ax end
            if v == "B" then b = ay elseif v == "T" then t = ay else cy = ay end
        end
    end
    local bothH, bothV = l ~= nil and r ~= nil, b ~= nil and t ~= nil
    local width, height = ownSize(w)
    if bothH then width = r - l end
    if bothV then height = t - b end
    l = l or (r and r - width) or (cx and cx - width / 2) or 0
    b = b or (t and t - height) or (cy and cy - height / 2) or 0
    known[w] = { l, l + width, b, b + height, bothH, bothV }
    return l, l + width, b, b + height, bothH, bothV
end

function Region:GetWidth()
    local l, r = rectOf(self)
    return r - l
end
function Region:GetHeight()
    local _, _, b, t = rectOf(self)
    return t - b
end
function Region:GetSize() return self:GetWidth(), self:GetHeight() end
function Region:GetLeft() return (rectOf(self)) end
function Region:GetRight() local _, r = rectOf(self); return r end
function Region:GetBottom() local _, _, b = rectOf(self); return b end
function Region:GetTop() local _, _, _, t = rectOf(self); return t end
function Region:GetCenter()
    local l, r, b, t = rectOf(self)
    return (l + r) / 2, (b + t) / 2
end

-- Layered regions: textures and font strings ----------------------------------

local Layered = merge(Region)
function Layered:SetDrawLayer(layer) self.layer = layer end
function Layered:GetDrawLayer() return self.layer, self.sublevel or 0 end
function Layered:SetVertexColor(r, g, b, a) self.color, self.gradient = { r, g, b, a }, nil end

local Texture = merge(Layered)
function Texture:SetTexture(t)
    if t ~= nil and UIStub.missingTextures[t] then self.texture = nil; return false end
    self.texture, self.atlas = t, nil                 -- as in the game: a file takes the place of an atlas
    return true
end
function Texture:SetTextureSliceMargins(l, t, r, b) self.slice = { l, t, r, b } end
function Texture:SetTextureSliceMode(mode) self.sliceMode = mode end
function Texture:ClearTextureSlice() self.slice = nil end
UIStub.TextureMethods = Texture
function Texture:GetTexture() return self.texture end
function Texture:GetAtlas() return self.atlas end
function Texture:GetVertexColor() local c = self.color or {}; return c[1] or 1, c[2] or 1, c[3] or 1, c[4] or 1 end
function Texture:SetColorTexture(r, g, b, a) self.texture = "color"; self.color = { r, g, b, a } end
function Texture:SetTexCoord(...) self.texCoord = { ... } end
function Texture:SetAtlas(a) self.atlas, self.texture, self.texCoord = a, nil, nil end
function Texture:SetDesaturated(on) self.desaturated = on and true or false end
function Texture:SetDesaturation(k) if type(k) ~= "number" then error("SetDesaturation(desaturation)", 2) end; self.desaturated, self.desaturation = k > 0, k end
function Texture:SetBlendMode(m) self.blend = m end
function Texture:GetBlendMode() return self.blend or "BLEND" end
function Texture:GetTexCoord()
    local l, r, t, b = unpack(self.texCoord or { 0, 1, 0, 1 })
    return l, t, l, b, r, t, r, b                       -- the game answers with the four corners
end
-- The modern form: a direction and two colours made by CreateColor.
function Texture:SetGradient(orientation, from, to)
    if orientation ~= "HORIZONTAL" and orientation ~= "VERTICAL" then error("SetGradient(orientation, minColor, maxColor)", 2) end
    if type(from) ~= "table" or type(to) ~= "table" then error("SetGradient(orientation, minColor, maxColor)", 2) end
    self.gradient = { orientation, { from:GetRGBA() }, { to:GetRGBA() } }
end
function Texture:SetRotation(radians) if type(radians) ~= "number" then error("SetRotation(radians)", 2) end; self.rotation = radians end
function Texture:SetSnapToPixelGrid(on) self.snap = on end
function Texture:SetTexelSnappingBias(n) self.snapBias = n end

-- Masks: a mask cuts the textures it was added to; a texture takes at most three.
function Texture:AddMaskTexture(mask)
    if type(mask) ~= "table" or mask.kind ~= "MaskTexture" then error("AddMaskTexture(mask)", 2) end
    self.masks = self.masks or {}
    if #self.masks >= 3 then error("too many masks", 2) end
    self.masks[#self.masks + 1] = mask
end
function Texture:RemoveMaskTexture(mask)
    for i, m in ipairs(self.masks or {}) do if m == mask then return table.remove(self.masks, i) end end
end
local Mask = merge(Layered)
function Mask:SetTexture(t, wrapX, wrapY) self.texture, self.wrap = t, { wrapX, wrapY }; return true end

-- Font instance: font strings and edit boxes
local FontInstance = {}
function FontInstance:SetFont(path, size, flags)
    if type(path) ~= "string" or type(size) ~= "number" then error("SetFont(path, size, flags)", 2) end
    if UIStub.missingFonts[path] then return false end
    self.font = { path, size, flags }
    return true
end
function FontInstance:GetFont()
    local f = self.font
    if not f then return nil end
    return f[1], f[2], f[3]
end
function FontInstance:SetFontObject(obj) self.font = { "object", 12, "" }; self.fontObject = obj end
function FontInstance:SetTextColor(r, g, b, a) self.textColor = { r, g, b, a } end
function FontInstance:SetJustifyH(j) self.justifyH = j end
function FontInstance:SetJustifyV(j) self.justifyV = j end
function FontInstance:SetShadowColor(r, g, b, a) self.shadowColor = { r, g, b, a } end
function FontInstance:SetShadowOffset(x, y) self.shadowOffset = { x, y } end
function FontInstance:SetSpacing() end

local function setText(self, text)
    if not self.font then error(self.kind .. ":SetText(): Font not set", 3) end
    self.text = text
end

local FontString = merge(Layered, FontInstance)
function FontString:SetText(text) setText(self, text) end
function FontString:GetText() return self.text or "" end
function FontString:SetFormattedText(fmt, ...) setText(self, string.format(fmt, ...)) end
function FontString:SetWordWrap(on) self.wordWrap = on end
function FontString:GetWordWrap() return self.wordWrap end
function FontString:SetNonSpaceWrap(on) self.nonSpaceWrap = on end
function FontString:SetMaxLines(n) self.maxLines = n end
function FontString:GetStringHeight() return (self.font and self.font[2]) or 0 end
-- Like the modern client: GetStringWidth is the width as drawn, so text whose
-- region is pinned to two opposite edges is cut to that region's width;
-- GetUnboundedStringWidth is the full width of the text.
function FontString:GetUnboundedStringWidth() return #(self.text or "") * 7 end
function FontString:GetStringWidth()
    local full = self:GetUnboundedStringWidth()
    local l, r, _, _, bothH = rectOf(self)
    if bothH or (self.width or 0) > 0 then return math.max(0, math.min(full, r - l)) end
    return full
end
function FontString:IsTruncated() return self:GetStringWidth() < self:GetUnboundedStringWidth() end

-- Frames -----------------------------------------------------------------------

-- Textures and font strings are script regions in the modern client.
local REGION_SCRIPTS = set("OnShow", "OnHide", "OnEnter", "OnLeave", "OnMouseDown", "OnMouseUp", "OnUpdate")

local FRAME_SCRIPTS = set("OnShow", "OnHide", "OnEvent", "OnUpdate", "OnEnter", "OnLeave",
    "OnMouseDown", "OnMouseUp", "OnEnable", "OnDisable", "OnMouseWheel", "OnDragStart", "OnDragStop", "OnReceiveDrag",
    "OnSizeChanged", "OnLoad", "OnKeyDown", "OnKeyUp", "OnAttributeChanged")

local Frame = merge(Region)
function Frame:RegisterEvent(event)
    if WowStub.UnknownEvents[event] then error("unknown event " .. event) end
    self.events[event] = true
end
function Frame:UnregisterEvent(event) self.events[event] = nil end
function Frame:UnregisterAllEvents() self.events = {} end
function Frame:EnableMouseWheel(on) self.wheel = on end
function Frame:RegisterForDrag(...) self.drag = { ... } end
function Frame:SetScale(s) self.scale = s end
function Frame:GetScale() return self.scale end
function Frame:SetClampedToScreen(on) self.clamped = on end
function Frame:SetClampRectInsets(...) self.clampInsets = { ... } end
function Frame:SetMovable(on) self.movable = on end
function Frame:SetDontSavePosition(on) self.dontSave = on end
function Frame:StartMoving() self.moving = true end
function Frame:StopMovingOrSizing() self.moving, self.sizing = false, nil end
function Frame:SetResizable(on) self.resizable = on end
function Frame:SetResizeBounds(minW, minH, maxW, maxH) self.resizeBounds = { minW, minH, maxW, maxH } end
function Frame:StartSizing(point) self.sizing = point or "BOTTOMRIGHT" end
function Frame:SetFrameStrata(s) self.strata = s end
function Frame:GetFrameStrata() return self.strata or "MEDIUM" end
function Frame:SetFrameLevel(l) self.level = l end
function Frame:GetFrameLevel() return self.level or 1 end
function Frame:SetToplevel(on) self.toplevel = on end
function Frame:Raise() self.raised = true end
function Frame:SetHitRectInsets() end
function Frame:SetID(id) self.id = id end
function Frame:GetID() return self.id or 0 end
function Frame:CreateTexture(name, layer, template, sublevel)
    local t = newWidget("Texture", name, self)
    t.layer, t.sublevel = layer, sublevel or 0
    return t
end
function Frame:CreateMaskTexture(name, layer) return newWidget("MaskTexture", name, self) end
function Frame:CreateFontString(name, layer)
    local t = newWidget("FontString", name, self)
    t.layer = layer
    return t
end

function Frame:CreateLine(name, layer, template, sublevel)
    local t = newWidget("Line", name, self)
    t.layer, t.sublevel = layer, sublevel or 0
    return t
end
function Frame:SetClipsChildren(on) self.clips = on end

function Frame:RegisterUnitEvent(event, ...) self:RegisterEvent(event) end
function Frame:IsProtected() return self.protected or false end

-- A status bar. With SetTimerDuration the game moves it by itself: the length is an object of its own,
-- and a value set later takes its place.
local StatusBar = merge(Frame)
function StatusBar:SetStatusBarTexture(t)
    self.fill = self.fill or newWidget("Texture", nil, self)
    self.fill:SetTexture(t)
end
function StatusBar:GetStatusBarTexture() return self.fill end
function StatusBar:SetStatusBarColor(...) self.fillColor = { ... } end
function StatusBar:SetMinMaxValues(a, b) if type(a) ~= "number" or type(b) ~= "number" then error("SetMinMaxValues(min, max)", 2) end; self.min, self.max = a, b end
function StatusBar:SetValue(v) if type(v) ~= "number" then error("SetValue(value)", 2) end; self.value, self.duration = v, nil end
function StatusBar:SetTimerDuration(d, interpolation, direction)
    if type(d) ~= "table" then error("SetTimerDuration(duration)", 2) end
    self.duration, self.direction = d, direction
end

-- A line region: two end points given as offsets from an anchor.
local Line = merge(Layered)
function Line:SetStartPoint(point, rel, x, y) checkPoint(point); self.from = { point, rel, x or 0, y or 0 } end
function Line:SetEndPoint(point, rel, x, y) checkPoint(point); self.to = { point, rel, x or 0, y or 0 } end
for _, name in ipairs({ "SetTexture", "SetBlendMode", "SetTexCoord", "SetDesaturated" }) do Line[name] = Texture[name] end
UIStub.LineMethods = Line
function Line:SetThickness(n) self.thickness = n end
function Line:SetColorTexture(r, g, b, a) self.color = { r, g, b, a } end

-- The game's own position layer: it draws units on a map by itself. The stub
-- records what it was asked to show. UIStub.noPositionLayer = true makes
-- creating one fail, as on a client without it.
local UnitPosition = merge(Frame)
function UnitPosition:SetUiMapID(map) self.uiMap = map end
function UnitPosition:GetUiMapID() return self.uiMap end
function UnitPosition:ClearUnits() self.units, self.finalized = {}, false end
function UnitPosition:AddUnit(unit, texture, width, height, r, g, b, a, sublevel, showFacing)
    if type(unit) ~= "string" or type(width) ~= "number" then error("AddUnit(unit, texture, width, height, ...)", 2) end
    self.units = self.units or {}
    self.units[#self.units + 1] = { unit = unit, texture = texture, width = width, height = height,
        color = { r, g, b, a }, sublevel = sublevel, showFacing = showFacing }
end
function UnitPosition:FinalizeUnits() self.finalized = true end
function UnitPosition:IsProtected() return false end

local Backdrop = {}
function Backdrop:SetBackdrop(b) self.backdrop = b end
function Backdrop:SetBackdropColor(r, g, b, a) self.backdropColor = { r, g, b, a } end
function Backdrop:SetBackdropBorderColor(r, g, b, a) self.borderColor = { r, g, b, a } end

local Button = merge(Frame)
function Button:RegisterForClicks(...) self.clicks = { ... } end
function Button:Click(button)
    if self.enabled and self.scripts.OnClick then self.scripts.OnClick(self, button or "LeftButton", false) end
end
function Button:SetEnabled(on) self.enabled = on and true or false end
function Button:Enable() self.enabled = true end
function Button:Disable() self.enabled = false end
function Button:IsEnabled() return self.enabled end
function Button:SetHighlightTexture(t) self.highlight = t end
function Button:SetNormalTexture(t) self.normal = t end
function Button:SetPushedTexture(t) self.pushed = t end
function Button:LockHighlight() end
function Button:UnlockHighlight() end

-- The game's red button (UIPanelButtonTemplate): its own text, set with SetText.
local Font = {}
Font.__index = Font
function Font:CopyFontObject(other) self.copied, self.textColor, self.font = other, other.textColor, other.font end
function Font:SetFont(path, size, flags) self.font = { path, size, flags }; return true end
function Font:GetFont() if self.font then return self.font[1], self.font[2], self.font[3] end end
function Font:SetTextColor(r, g, b, a) self.textColor = { r, g, b, a } end
function Font:GetTextColor() return unpack(self.textColor or { 1, 1, 1, 1 }) end
function CreateFont(name)
    if type(name) ~= "string" then error("CreateFont(name)", 2) end
    _G[name] = _G[name] or setmetatable({ name = name }, Font)
    return _G[name]
end

local PanelButton = {}
function PanelButton:SetText(text)
    if not self.Text then
        self.Text = newWidget("FontString", nil, self)
        self.Text:SetFontObject("GameFontNormal")
    end
    self.Text:SetText(text)
end
function PanelButton:GetText() return self.Text and self.Text:GetText() or "" end
function PanelButton:GetFontString() return self.Text end
function PanelButton:GetTextWidth() return self.Text and self.Text:GetUnboundedStringWidth() or 0 end

local EditBox = merge(Frame, FontInstance)
function EditBox:SetText(text)
    setText(self, text)
    if self.scripts.OnTextChanged then self.scripts.OnTextChanged(self, false) end
end
function EditBox:GetText() return self.text or "" end
function EditBox:SetAutoFocus(on) self.autoFocus = on end
function EditBox:SetFocus() self.focused = true end
function EditBox:ClearFocus() self.focused = false end
function EditBox:HasFocus() return self.focused or false end
function EditBox:HighlightText() self.highlighted = true end
function EditBox:SetTextInsets(...) self.insets = { ... } end
function EditBox:SetMaxLetters(n) self.maxLetters = n end
function EditBox:SetCursorPosition(n) self.cursor = n end
function EditBox:SetMultiLine(on) self.multiLine = on end

local ScrollFrame = merge(Frame)
function ScrollFrame:SetScrollChild(child) self.scrollChild = child end
function ScrollFrame:GetScrollChild() return self.scrollChild end
function ScrollFrame:SetVerticalScroll(v) self.vertical = v end
function ScrollFrame:GetVerticalScroll() return self.vertical or 0 end
function ScrollFrame:GetVerticalScrollRange() return 0 end
function ScrollFrame:UpdateScrollChildRect() end

local GameTooltipType = merge(Frame)
UIStub.GameTooltipMethods = GameTooltipType
function GameTooltipType:SetOwner(owner, anchor) self.owner, self.item = owner, nil end
function GameTooltipType:GetOwner() return self.owner end
function GameTooltipType:IsOwned(frame) return self.owner == frame end
function GameTooltipType:SetItemByID(itemID) self.item = itemID end
function GameTooltipType:SetText(text) self.lines = { text } end
function GameTooltipType:AddLine(text) self.lines = self.lines or {}; self.lines[#self.lines + 1] = text end
function GameTooltipType:ClearLines() self.lines = {} end
function GameTooltipType:NumLines() return self.lines and #self.lines or 0 end

local TYPES = {
    Frame = { methods = Frame, scripts = FRAME_SCRIPTS },
    Button = { methods = Button, scripts = merge(FRAME_SCRIPTS, set("OnClick", "OnDoubleClick", "PreClick", "PostClick")) },
    EditBox = { methods = EditBox, scripts = merge(FRAME_SCRIPTS, set("OnTextChanged", "OnEnterPressed",
        "OnEscapePressed", "OnEditFocusGained", "OnEditFocusLost", "OnTabPressed", "OnChar",
        "OnSpacePressed", "OnCursorChanged", "OnTextSet")) },
    StatusBar = { methods = StatusBar, scripts = FRAME_SCRIPTS },
    ScrollFrame = { methods = ScrollFrame, scripts = merge(FRAME_SCRIPTS, set("OnVerticalScroll",
        "OnHorizontalScroll", "OnScrollRangeChanged")) },
    GameTooltip = { methods = GameTooltipType, scripts = merge(FRAME_SCRIPTS, set("OnTooltipCleared")) },
    Texture = { methods = Texture, scripts = REGION_SCRIPTS, region = true },
    MaskTexture = { methods = Mask, scripts = REGION_SCRIPTS, region = true },
    Line = { methods = Line, scripts = REGION_SCRIPTS, region = true },
    UnitPositionFrame = { methods = UnitPosition, scripts = FRAME_SCRIPTS },
    FontString = { methods = FontString, scripts = REGION_SCRIPTS, region = true },
}

-- SecureActionButtonTemplate: what a click does is set with attributes.
local Secure = {}
function Secure:SetAttribute(name, value)
    self.attributes = self.attributes or {}
    self.attributes[name] = value
end
function Secure:GetAttribute(name) return self.attributes and self.attributes[name] end

local metatables = {}
local function metatableFor(kind, template)
    local backdrop = template ~= nil and tostring(template):find("BackdropTemplate") ~= nil
    local panel = template ~= nil and tostring(template):find("UIPanelButtonTemplate") ~= nil
    if panel and kind ~= "Button" then error("UIPanelButtonTemplate is a Button template", 3) end
    local secure = template ~= nil and tostring(template):find("SecureActionButtonTemplate") ~= nil
    local key = kind .. (backdrop and "+Backdrop" or "") .. (panel and "+Panel" or "") .. (secure and "+Secure" or "")
    if not metatables[key] then
        local methods = TYPES[kind].methods
        if backdrop then methods = merge(methods, Backdrop) end
        if panel then methods = merge(methods, PanelButton) end
        if secure then methods = merge(methods, Secure) end
        metatables[key] = { __index = methods }
    end
    return metatables[key]
end

newWidget = function(kind, name, parent, template)
    local def = TYPES[kind]
    if not def then error("CreateFrame: unknown frame type " .. tostring(kind), 3) end
    local w = setmetatable({
        kind = kind, name = name, parent = parent, shown = true, points = {}, alpha = 1,
    }, metatableFor(kind, template))
    w.scripts, w.scriptNames, w.scale = {}, def.scripts, 1
    if not def.region then
        w.events, w.enabled = {}, true
    end
    if name then _G[name] = w end
    if parent then
        parent.stubChildren = parent.stubChildren or {}
        parent.stubChildren[#parent.stubChildren + 1] = w
    end
    return w
end

-- Test helpers: the visible font-string texts under a widget, and the visible
-- button under it whose label reads `text`.
function UIStub.Texts(root, out)
    out = out or {}
    for _, c in ipairs(root.stubChildren or {}) do
        if c:IsVisible() then
            if c.kind == "FontString" and (c.text or "") ~= "" then out[#out + 1] = c.text end
            UIStub.Texts(c, out)
        end
    end
    return out
end

function UIStub.FindButton(root, text)
    for _, c in ipairs(root.stubChildren or {}) do
        if c:IsVisible() then
            if c.kind == "Button" then
                for _, fs in ipairs(c.stubChildren or {}) do
                    if fs.kind == "FontString" and fs.text == text and fs:IsVisible() then return c end
                end
            end
            local found = UIStub.FindButton(c, text)
            if found then return found end
        end
    end
    return nil
end

function CreateFrame(frameType, name, parent, template)
    if frameType == "UnitPositionFrame" and UIStub.noPositionLayer then
        error("CreateFrame: Unknown frame type 'UnitPositionFrame'", 2)
    end
    if template ~= nil and UIStub.missingTemplates[template] then
        error("CreateFrame: Couldn't find inherited node " .. tostring(template), 2)
    end
    local w = newWidget(frameType, name, parent, template)
    w.template = template
    WowStub.frames[#WowStub.frames + 1] = w
    return w
end

function UIStub.Tick(seconds, times)
    for _ = 1, times or 1 do
        for _, f in ipairs(WowStub.frames) do
            local fn = f.scripts and f.scripts.OnUpdate
            if fn and (f.IsVisible == nil or f:IsVisible()) then fn(f, seconds) end
        end
    end
end

-- A colour object, as SetGradient takes them.
function CreateColor(r, g, b, a)
    local c = { r = r, g = g, b = b, a = a }
    function c:SetRGBA(r2, g2, b2, a2) self.r, self.g, self.b, self.a = r2, g2, b2, a2 end
    function c:GetRGBA() return self.r, self.g, self.b, self.a end
    return c
end

UIParent = newWidget("Frame", "UIParent")
UIParent:SetSize(1920, 1080)
Minimap = newWidget("Frame", "Minimap", UIParent)
Minimap:SetSize(140, 140)
function Minimap:SetMaskTexture(t) self.maskTexture = t end
GameTooltip = newWidget("GameTooltip", "GameTooltip", UIParent)
GameTooltip.shown = false
function GameTooltip_Hide() GameTooltip:Hide() end
UISpecialFrames = {}
tinsert = table.insert

function GetCursorPosition() return UIStub.cursor[1], UIStub.cursor[2] end
function GetMouseFoci()
    local f = UIStub.mouseFocus or UIStub.mouseOver
    return { f and f:IsVisible() and f or nil }
end

C_AddOns = {
    LoadAddOn = function(name)
        UIStub.loadCalls = UIStub.loadCalls + 1
        if name == "ForeverCompendium_Data" and UIStub.onLoadData then
            UIStub.onLoadData()
            return true
        end
        return false, "DISABLED"
    end,
}

C_Item = {
    GetItemIconByID = function(id) return UIStub.icons[id] end,
    RequestLoadItemDataByID = function(id) UIStub.requested[#UIStub.requested + 1] = id end,
}

-- Map pins (C_Map.OpenWorldMap and the global OpenWorldMap both exist): each call is recorded in UIStub.mapCalls as one string of its name
-- and arguments; UIStub.fail[name] = true makes that call raise.
UIStub.mapCalls, UIStub.fail, UIStub.canWaypoint, UIStub.inCombat = {}, {}, true, false

local function recordMap(name, ...)
    local parts = { name }
    for i = 1, select("#", ...) do parts[#parts + 1] = tostring((select(i, ...))) end
    UIStub.mapCalls[#UIStub.mapCalls + 1] = table.concat(parts, " ")
    if UIStub.fail[name] then error(name .. " failed") end
end

function InCombatLockdown() return UIStub.inCombat end

-- The Shift key (UIStub.shift) and the chat box: a link goes in only while it
-- is open (UIStub.chatOpen); UIStub.chatLinks lists what went in.
function IsShiftKeyDown() return UIStub.shift == true end
function ChatEdit_InsertLink(link)
    if not UIStub.chatOpen then return false end
    UIStub.chatLinks = UIStub.chatLinks or {}
    UIStub.chatLinks[#UIStub.chatLinks + 1] = link
    return true
end

-- The clipboard: UIStub.clipboard is what was copied last. As in the game, the
-- length of the copied text comes back.
function CopyToClipboard(text) UIStub.clipboard = text; return #text end

-- The game's panel manager: UIStub.panels[slot] = the window shown in that
-- slot ("left", "center", "right", "doublewide", "fullscreen").
UIStub.panels = {}
function GetUIPanel(slot) return UIStub.panels[slot] end

-- Dungeons. UIStub.instance = an instance ID while inside one; UIStub.subzone
-- = the room name under the minimap; UIStub.units[unit] = true for group
-- members that exist; UIStub.mapArt[uiMap] = { layerWidth, layerHeight,
-- tileWidth, tileHeight, tiles = { fileIDs } } for floors the game has a map of.
UIStub.instance, UIStub.subzone, UIStub.units, UIStub.mapArt, UIStub.bestMap = nil, "", {}, {}, nil
function IsInInstance() return UIStub.instance ~= nil, UIStub.instance and "party" or "none" end
function GetInstanceInfo()
    if not UIStub.instance then return "Azeroth", "none", 0, "", 0, 0, false, 0 end
    return "A Dungeon", "party", 1, "Normal", 5, 0, false, UIStub.instance
end
function GetSubZoneText() return UIStub.subzone end
function UnitExists(unit) return UIStub.units[unit] and true or false end
function OpenWorldMap(map) recordMap("OpenWorldMap", map) end
C_Map = {
    GetBestMapForUnit = function() return UIStub.bestMap end,
    GetMapArtLayers = function(map)
        local art = UIStub.mapArt[map]
        if not art then return {} end
        return { { layerWidth = art.layerWidth, layerHeight = art.layerHeight, tileWidth = art.tileWidth,
            tileHeight = art.tileHeight } }
    end,
    GetMapArtLayerTextures = function(map, layer)
        local art = UIStub.mapArt[map]
        return art and layer == 1 and art.tiles or {}
    end,
    OpenWorldMap = function(map) recordMap("C_Map.OpenWorldMap", map) end,
    CanSetUserWaypointOnMap = function(map)
        recordMap("CanSetUserWaypointOnMap", map)
        return UIStub.canWaypoint
    end,
    SetUserWaypoint = function(point)
        recordMap("SetUserWaypoint", point.uiMapID, point.position.x, point.position.y)
    end,
}
UiMapPoint = {
    CreateFromCoordinates = function(map, x, y)
        recordMap("UiMapPoint.CreateFromCoordinates", map, x, y)
        return { uiMapID = map, position = { x = x, y = y } }
    end,
}
C_SuperTrack = {
    SetSuperTrackedUserWaypoint = function(on) recordMap("SetSuperTrackedUserWaypoint", on) end,
}

-- The profession window (C_TradeSkillUI). UIStub.openProfession is the
-- profession GetBaseProfessionInfo reports. CraftRecipe and StopRecipeRepeat
-- are recorded in UIStub.tradeCalls as one string of name and arguments, with
-- the number of timers pending at that moment in UIStub.tradePending.
-- UIStub.fail[name] = true makes that call raise.
UIStub.tradeCalls, UIStub.tradePending, UIStub.openProfession = {}, {}, nil

local function recordTrade(name, ...)
    local parts = { name }
    for i = 1, select("#", ...) do parts[#parts + 1] = tostring((select(i, ...))) end
    UIStub.tradeCalls[#UIStub.tradeCalls + 1] = table.concat(parts, " ")
    UIStub.tradePending[#UIStub.tradePending + 1] = WowStub.PendingTimers()
    if UIStub.fail[name] then error(name .. " failed") end
end

C_TradeSkillUI = {
    GetBaseProfessionInfo = function()
        if UIStub.openProfession == nil then return nil end
        return { professionID = UIStub.openProfession }
    end,
    CraftRecipe = function(...) recordTrade("CraftRecipe", ...) end,
    StopRecipeRepeat = function(...) recordTrade("StopRecipeRepeat", ...) end,
}

-- A stand-in for the game's profession window: a shown frame named `name`
-- (ProfessionsFrame unless given) at a fixed place on the screen.
function UIStub.MakeProfessionFrame(name)
    local f = newWidget("Frame", name or "ProfessionsFrame", UIParent)
    f:SetSize(600, 500)
    f:SetPoint("TOPLEFT", UIParent, "TOPLEFT", 20, -100)
    return f
end

-- TomTom is optional: absent unless a test installs it.
function UIStub.InstallTomTom()
    TomTom = {}
    function TomTom:AddWaypoint(map, x, y, opts)
        if self ~= TomTom then error("AddWaypoint called without self") end
        local keys, parts = {}, {}
        for k in pairs(opts) do keys[#keys + 1] = k end
        table.sort(keys)
        for i, k in ipairs(keys) do parts[i] = k .. "=" .. tostring(opts[k]) end
        recordMap("TomTom:AddWaypoint", map, x, y, table.concat(parts, " "))
        return { map, x, y }
    end
end
