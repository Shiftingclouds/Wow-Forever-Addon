local ADDON, ns = ...

-- The small cards on the screen: a title, a few rows with a picture and two lines, a line at the foot.
-- The town checklist, the mail, bank and trainer cards, the collecting card and the notices are all
-- one of these. A card can be dragged; its place is saved.
local UI = ns.UI
local Panel = {}
UI.Panel = Panel

local ROW, HEAD = 42, 38

local Card = {}
Card.__index = Card

-- spec: name (of the frame), pos (the key its place is saved under), anchor(frame) (where it is until it
-- is dragged), onClick(row's item, button), chosen(item) (drawn as selected), onClose().
function Panel.New(spec) return setmetatable({ spec = spec }, Card) end

function Card:Place()
    local frame = self.frame
    if frame.dragging then return end
    frame:ClearAllPoints()
    local pos = ns.DB()[self.spec.pos]
    local x, y = type(pos) == "table" and tonumber(pos.x), type(pos) == "table" and tonumber(pos.y)
    if x and y then
        local scale = frame:GetScale()      -- the place is in the units of the screen
        x, y = UI.ClampPosition(x, y, frame:GetWidth() * scale, frame:GetHeight() * scale, UIParent:GetWidth(), UIParent:GetHeight())
        frame:SetPoint("TOPLEFT", UIParent, "BOTTOMLEFT", x / scale, y / scale)
    else
        self.spec.anchor(frame)
    end
end

function Card:BuildRow(i)
    local W, S, spec, frame = ns.Widgets, ns.Theme.space, self.spec, self.frame
    local row = CreateFrame("Button", nil, frame)
    row:SetHeight(ROW - 4)
    row:SetPoint("TOPLEFT", frame, "TOPLEFT", S.s, -HEAD - (i - 1) * ROW)
    row:SetPoint("TOPRIGHT", frame, "TOPRIGHT", -S.s, -HEAD - (i - 1) * ROW)
    row:RegisterForClicks("LeftButtonUp", "RightButtonUp")
    row.shape = W.Rounded(row, "card", "panel", "border")
    W.Rim(row, 8)
    row.icon = W.GlowIcon(row, 24)
    row.icon:SetPoint("LEFT", row, "LEFT", S.s, 0)
    row.icon:Follow(row)
    row.text = W.Text(row, "")
    W.Font(row.text, "strong", "body")
    row.note = W.Text(row, "", true)
    W.Font(row.note, "body", "small")
    for fs, y in pairs({ [row.text] = -4, [row.note] = -20 }) do
        fs:SetWordWrap(false)
        fs:SetPoint("TOPLEFT", row, "TOPLEFT", 2 * S.s + 26, y)
        fs:SetPoint("TOPRIGHT", row, "TOPRIGHT", -S.s, y)
    end
    local function paint(over)
        local on = row.item ~= nil and spec.chosen ~= nil and spec.chosen(row.item) or false
        row.shape:Color(on and "selected" or over and "panelAlt" or "panel", on and "accent" or over and "btnBorderHover" or "border")
        row.rim:Strong(on)
    end
    row.Paint = paint
    row:SetScript("OnEnter", function() paint(true) end)
    row:SetScript("OnLeave", function() paint(false) end)
    row:SetScript("OnClick", function(_, button)
        if spec.onClick then ns.Guarded("a card", spec.onClick, row.item, button) end
        for _, other in ipairs(frame.rows) do other.Paint(false) end
    end)
    return row
end

function Card:Build()
    local T, W, spec = ns.Theme, ns.Widgets, self.spec
    local S = T.space
    local frame = CreateFrame("Frame", spec.name, UIParent)
    self.frame = frame
    frame.shape = W.Rounded(frame, "window", "bg")
    W.Rim(frame, 11)
    W.Shadow(frame)
    frame:SetWidth(T.layout.helper)
    frame:SetFrameStrata(spec.strata or "MEDIUM")
    UI.ScaleWith(frame, "townScale")
    frame:SetClampedToScreen(true)
    frame:SetMovable(true)
    frame:SetDontSavePosition(true)
    frame:EnableMouse(true)
    frame:RegisterForDrag("LeftButton")
    frame:SetScript("OnDragStart", function(f)
        if ns.Option("locked") then return end
        f.dragging = true
        f:StartMoving()
    end)
    frame:SetScript("OnDragStop", function(f)
        f:StopMovingOrSizing()
        f.dragging = false
        local scale = f:GetScale()
        ns.DB()[spec.pos] = { x = f:GetLeft() * scale, y = f:GetTop() * scale }
    end)
    frame:Hide()
    frame.close = W.Chip(frame, "x", function()
        frame:Hide()
        if spec.onClose then spec.onClose() end
    end)
    frame.close:SetPoint("TOPRIGHT", frame, "TOPRIGHT", -S.s, -S.s)
    frame.title = W.Heading(frame, "")
    frame.title:SetWordWrap(false)
    frame.title:SetPoint("TOPLEFT", frame, "TOPLEFT", S.m, -S.s - 2)
    frame.title:SetPoint("TOPRIGHT", frame.close, "TOPLEFT", -S.s, -2)
    frame.more = W.Text(frame, "", true)
    W.Font(frame.more, "body", "small")
    frame.more:SetWordWrap(false)
    frame.rows = {}
end

-- items: { text, note, art (a painted picture) or icon (an item) }; most: rows at most.
function Card:Draw(title, items, foot, most)
    if not self.frame then self:Build() end
    local frame, S = self.frame, ns.Theme.space
    frame.title:SetText(title)
    local shown = math.min(most or #items, #items)
    for i = 1, math.max(shown, #frame.rows) do
        local row, item = frame.rows[i], i <= shown and items[i] or nil
        if item then
            if not row then
                row = self:BuildRow(i)
                frame.rows[i] = row
            end
            row.item = item
            if item.icon then row.icon:SetItem(item.icon) else row.icon:SetPainted(item.art or "item") end
            row.text:SetText(item.text)
            row.note:SetText(item.note or "")
            row.Paint(false)
        end
        row:SetShown(item ~= nil)
    end
    local y = -HEAD - shown * ROW
    frame.more:ClearAllPoints()
    frame.more:SetPoint("TOPLEFT", frame, "TOPLEFT", S.m, y)
    frame.more:SetPoint("TOPRIGHT", frame, "TOPRIGHT", -S.m, y)
    frame.more:SetText(foot or "")
    frame:SetHeight(-y + (foot and 24 or S.s))
    self:Place()
    frame:Show()
end

function Card:Shown() return self.frame ~= nil and self.frame:IsShown() end
function Card:Hide() if self.frame then self.frame:Hide() end end

-- Notices: something the player asked to be told, at the top of the screen for a few seconds.
local Toast = {}
UI.Toast = Toast
local LASTS, MOST = 10, 3
local notices, turn = {}, 0
local toast

local function drawNotices()
    if #notices == 0 then return toast:Hide() end
    toast:Draw("Forever Compendium", notices, nil, MOST)
end

-- key: a newer notice with it takes the place of the older one; click: what a click on it does.
function Toast.Show(key, text, note, art, click)
    toast = toast or Panel.New({ name = "ForeverCompendiumNotice", pos = "toastPos", strata = "HIGH",
        anchor = function(frame) frame:SetPoint("TOP", UIParent, "TOP", 0, -140) end,
        onClose = function() notices = {} end,
        onClick = function(item)
            Toast.Drop(item.key)
            if item.click then item.click() end
        end })
    Toast.Drop(key)
    turn = turn + 1
    local mine = turn
    table.insert(notices, 1, { key = key, text = text, note = note, art = art, click = click, turn = mine })
    while #notices > MOST do table.remove(notices) end
    drawNotices()
    C_Timer.After(LASTS, function() Toast.Drop(key, mine) end)
end

function Toast.Drop(key, only)
    for i = #notices, 1, -1 do
        if notices[i].key == key and (not only or notices[i].turn == only) then table.remove(notices, i) end
    end
    if toast then drawNotices() end
end
