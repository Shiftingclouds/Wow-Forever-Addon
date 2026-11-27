-- Permissive UI stand-in, loaded on top of wowstub.lua. CreateFrame returns a
-- widget whose methods keep simple state (size, points, scripts, visibility,
-- text). It proves the addon's own logic runs; it cannot prove a game
-- function is used the way the game expects. A method missing here fails
-- loudly ("attempt to call method ... (a nil value)"), so every widget method
-- the UI calls is listed in this file.
UIStub = { requested = {}, icons = {}, cursor = { 0, 0 }, onLoadData = nil, loadCalls = 0 }

local Widget = {}
Widget.__index = Widget

local function newWidget(kind, name, parent)
    local w = setmetatable({
        kind = kind, name = name, parent = parent, events = {}, scripts = {},
        shown = true, points = {}, scale = 1, enabled = true, alpha = 1,
    }, Widget)
    if name then _G[name] = w end
    return w
end

-- size and position
function Widget:SetSize(w, h) self.width, self.height = w, h end
function Widget:SetWidth(w) self.width = w end
function Widget:SetHeight(h) self.height = h end
function Widget:GetWidth() return self.width or 300 end
function Widget:GetHeight() return self.height or 300 end
function Widget:GetSize() return self:GetWidth(), self:GetHeight() end
function Widget:SetPoint(point, rel, relPoint, x, y)
    if type(rel) == "number" then rel, relPoint, x, y = nil, nil, rel, relPoint end
    self.points[#self.points + 1] = { point, rel, relPoint or point, x or 0, y or 0 }
end
function Widget:ClearAllPoints() self.points = {} end
function Widget:SetAllPoints(rel) self.points = { { "ALL", rel } } end
function Widget:GetPoint(i)
    local p = self.points[i or 1]
    if not p then return nil end
    return p[1], p[2], p[3], p[4], p[5]
end
function Widget:GetNumPoints() return #self.points end
function Widget:GetLeft()
    local p = self.points[1]
    return p and p[4] or 0
end
function Widget:GetTop()
    local p = self.points[1]
    return p and p[5] or 0
end
function Widget:GetCenter() return self:GetWidth() / 2, self:GetHeight() / 2 end
function Widget:SetScale(s) self.scale = s end
function Widget:GetScale() return self.scale end
function Widget:GetEffectiveScale() return self.scale end
function Widget:SetClampedToScreen(on) self.clamped = on end
function Widget:SetMovable(on) self.movable = on end
function Widget:SetDontSavePosition(on) self.dontSave = on end
function Widget:StartMoving() self.moving = true end
function Widget:StopMovingOrSizing() self.moving = false end
function Widget:SetFrameStrata(s) self.strata = s end
function Widget:SetFrameLevel(l) self.level = l end
function Widget:GetFrameLevel() return self.level or 1 end
function Widget:SetToplevel(on) self.toplevel = on end
function Widget:SetParent(p) self.parent = p end
function Widget:GetParent() return self.parent end
function Widget:SetAlpha(a) self.alpha = a end
function Widget:SetHitRectInsets() end

-- visibility
function Widget:Show()
    local was = self.shown
    self.shown = true
    if not was and self.scripts.OnShow then self.scripts.OnShow(self) end
end
function Widget:Hide()
    local was = self.shown
    self.shown = false
    if was and self.scripts.OnHide then self.scripts.OnHide(self) end
end
function Widget:SetShown(on) if on then self:Show() else self:Hide() end end
function Widget:IsShown() return self.shown end
function Widget:IsVisible()
    if not self.shown then return false end
    if self.parent and self.parent.IsVisible then return self.parent:IsVisible() end
    return true
end

-- scripts and events
function Widget:SetScript(kind, fn) self.scripts[kind] = fn end
function Widget:GetScript(kind) return self.scripts[kind] end
function Widget:HookScript(kind, fn)
    local old = self.scripts[kind]
    self.scripts[kind] = function(...) if old then old(...) end fn(...) end
end
function Widget:RegisterEvent(event)
    if WowStub.UnknownEvents[event] then error("unknown event " .. event) end
    self.events[event] = true
end
function Widget:UnregisterEvent(event) self.events[event] = nil end
function Widget:EnableMouse(on) self.mouse = on end
function Widget:EnableMouseWheel(on) self.wheel = on end
function Widget:RegisterForDrag(...) self.drag = { ... } end
function Widget:RegisterForClicks(...) self.clicks = { ... } end
function Widget:Click(button)
    if self.enabled and self.scripts.OnClick then self.scripts.OnClick(self, button or "LeftButton", false) end
end
function Widget:SetEnabled(on) self.enabled = on and true or false end
function Widget:Enable() self.enabled = true end
function Widget:Disable() self.enabled = false end
function Widget:IsEnabled() return self.enabled end

-- children
function Widget:CreateTexture(name, layer) local t = newWidget("Texture", name, self); t.layer = layer; return t end
function Widget:CreateFontString(name, layer) local t = newWidget("FontString", name, self); t.layer = layer; return t end

-- backdrop and textures
function Widget:SetBackdrop(b) self.backdrop = b end
function Widget:SetBackdropColor(r, g, b, a) self.backdropColor = { r, g, b, a } end
function Widget:SetBackdropBorderColor(r, g, b, a) self.borderColor = { r, g, b, a } end
function Widget:SetTexture(t) self.texture = t end
function Widget:GetTexture() return self.texture end
function Widget:SetColorTexture(r, g, b, a) self.texture = "color"; self.color = { r, g, b, a } end
function Widget:SetVertexColor(r, g, b, a) self.color = { r, g, b, a } end
function Widget:SetTexCoord(...) self.texCoord = { ... } end
function Widget:SetDrawLayer(layer) self.layer = layer end
function Widget:SetHighlightTexture(t) self.highlight = t end

-- text
function Widget:SetFont(path, size, flags) self.font = { path, size, flags }; return true end
function Widget:SetTextColor(r, g, b, a) self.textColor = { r, g, b, a } end
function Widget:SetJustifyH(j) self.justifyH = j end
function Widget:SetJustifyV(j) self.justifyV = j end
function Widget:SetWordWrap(on) self.wordWrap = on end
-- Like the modern client: GetStringWidth is the width as drawn, so text whose
-- region is pinned to two opposite edges is cut to that region's width;
-- GetUnboundedStringWidth is the full width of the text.
function Widget:GetUnboundedStringWidth() return #(self.text or "") * 7 end
local function edgeX(points, edge)
    for _, p in ipairs(points) do
        if p[1] == edge then return p end
    end
    return nil
end
function Widget:GetStringWidth()
    local full = self:GetUnboundedStringWidth()
    local left, right = edgeX(self.points, "LEFT"), edgeX(self.points, "RIGHT")
    if left and right and left[2] and left[2] == right[2] then
        local region = left[2].width or 0
        local inner = region - left[4] + right[4]
        return math.max(0, math.min(full, inner))
    end
    return full
end
function Widget:SetText(text)
    self.text = text
    if self.kind == "EditBox" and self.scripts.OnTextChanged then self.scripts.OnTextChanged(self, false) end
end
function Widget:GetText() return self.text or "" end

-- edit boxes
function Widget:SetAutoFocus(on) self.autoFocus = on end
function Widget:SetFocus() self.focused = true end
function Widget:ClearFocus() self.focused = false end
function Widget:HasFocus() return self.focused or false end
function Widget:HighlightText() self.highlighted = true end
function Widget:SetTextInsets(...) self.insets = { ... } end
function Widget:SetMaxLetters(n) self.maxLetters = n end
function Widget:SetCursorPosition(n) self.cursor = n end

-- tooltip
function Widget:SetOwner(owner, anchor) self.owner = owner end
function Widget:AddLine(text) self.lines = self.lines or {}; self.lines[#self.lines + 1] = text end

function CreateFrame(frameType, name, parent, template)
    local w = newWidget(frameType, name, parent)
    w.template = template
    WowStub.frames[#WowStub.frames + 1] = w
    return w
end

UIParent = newWidget("Frame", "UIParent")
UIParent:SetSize(1920, 1080)
Minimap = newWidget("Frame", "Minimap", UIParent)
Minimap:SetSize(140, 140)
GameTooltip = newWidget("GameTooltip", "GameTooltip", UIParent)
GameTooltip.shown = false
function GameTooltip_Hide() GameTooltip:Hide() end
UISpecialFrames = {}
tinsert = table.insert

function GetCursorPosition() return UIStub.cursor[1], UIStub.cursor[2] end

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
