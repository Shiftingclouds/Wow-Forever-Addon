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
-- is dragged), onClick(row's item, button), chosen(item) (drawn as selected), onClose(). A card of one of
-- the game's windows has window() too: it stands where there is room beside that one, in front. fold: the
-- key under which is saved whether it is folded to a square at the window's corner; art: what is on that.
function Panel.New(spec) return setmetatable({ spec = spec }, Card) end

-- Where there is room -----------------------------------------------------------------------------------

local GAP = 8
local TABS, SLOTS = 44, 42              -- what stands out of Baganator's windows: tabs at the right, bag slots on top
-- What a card must not cover, when it is open.
local OTHERS = { "BankFrame", "MailFrame", "MerchantFrame", "ClassTrainerFrame", "CharacterFrame", "ContainerFrameCombinedBags",
    "ContainerFrame1", "ContainerFrame2", "ContainerFrame3", "ContainerFrame4", "ContainerFrame5", "ContainerFrame6", "ForeverCompendiumFrame" }

-- left, right, top, bottom in the units of the screen; nil when it is not to be seen
local function edges(f)
    if type(f) ~= "table" or not f.IsVisible or not f:IsVisible() then return nil end
    local l, r, t, b = f:GetLeft(), f:GetRight(), f:GetTop(), f:GetBottom()
    if not (l and r and t and b) then return nil end
    local s = f:GetEffectiveScale() / UIParent:GetEffectiveScale()
    return { l = l * s, r = r * s, t = t * s, b = b * s }
end

local function shared(l, t, w, h, o)
    local x, y = math.min(l + w, o.r) - math.max(l, o.l), math.min(t, o.t) - math.max(t - h, o.b)
    return x > .5 and y > .5 and x * y or 0
end

-- The left and top edge of a place for w x h: on the screen, on none of the blocks, as near to `near` as
-- can be, its top level with that one's when it can. With no such place, the one that covers least.
function Panel.Room(w, h, near, blocks)
    local sw, sh = UIParent:GetWidth(), UIParent:GetHeight()
    local xs, ys = { GAP, sw - w - GAP, near.l }, { sh - GAP, h + GAP, near.t }
    for _, o in ipairs(blocks) do
        xs[#xs + 1], xs[#xs + 2] = o.r + GAP, o.l - GAP - w
        ys[#ys + 1], ys[#ys + 2] = o.b - GAP, o.t + GAP + h
        ys[#ys + 1] = o.t
    end
    local best, bx, by
    for _, x in ipairs(xs) do
        for _, y in ipairs(ys) do
            if x >= 0 and x + w <= sw + .5 and y <= sh + .5 and y - h >= -.5 then
                local covered = 0
                for _, o in ipairs(blocks) do covered = covered + shared(x, y, w, h, o) end
                local dx = math.max(near.l - (x + w), x - near.r, 0)
                local dy = math.max((y - h) - near.t, near.b - y, 0)
                local score = covered * 1000 + dx + dy + math.abs(y - near.t) * .1
                if not best or score < best then best, bx, by = score, x, y end
            end
        end
    end
    if not best then bx, by = UI.ClampPosition(near.l, near.t, w, h, sw, sh) end
    return bx, by
end

local function blocks(window, square)
    local list, seen = {}, {}
    local function take(f, beside, over)
        local e = f and not seen[f] and edges(f)
        if e then
            e.r, e.t = e.r + (beside or 0), e.t + (over or 0)
            seen[f] = true
            list[#list + 1] = e
        end
    end
    for f in pairs(UI.FrameLook.Windows()) do take(f, TABS, SLOTS) end
    take(window)
    take(square)
    for _, name in ipairs(OTHERS) do take(_G[name]) end
    return list
end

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
        return
    end
    local window = self.spec.window and self.spec.window()
    local at = edges(window)
    if not at then return self.spec.anchor(frame) end
    local scale = frame:GetScale()
    x, y = Panel.Room(frame:GetWidth() * scale, frame:GetHeight() * scale, at, blocks(window, self.square))
    -- to the window, so that it goes with it
    frame:SetPoint("TOPLEFT", window, "TOPLEFT", (x - at.l) / scale, (y - at.t) / scale)
end

-- Folded: a square at the corner of the window --------------------------------------------------------------

-- A tiny square with a picture and the running edge. Its words and its hint are said when it is pointed at.
function Panel.Square(name, hint, onClick)
    local W, L = ns.Widgets, ns.Theme.layout
    local b = CreateFrame("Button", name, UIParent)
    b:SetSize(L.knob, L.knob)
    b:SetFrameStrata("HIGH")
    UI.KeepInFront(b)
    b:SetClampedToScreen(true)
    b:RegisterForClicks("LeftButtonUp")
    b.shape = W.Rounded(b, "button", "bg", "btnBorderHover")
    b.icon = W.GlowIcon(b, L.knobIcon)
    b.icon:SetPoint("CENTER", b, "CENTER", 0, 0)
    b.label = b.icon                            -- what goes down when it is pressed
    W.Raise(b, 5)
    local function paint(over, down)
        b.shape:Color("bg", over and "accent" or "btnBorderHover")
        b:Lift(over, down)
    end
    b:SetScript("OnEnter", function(self)
        paint(true)
        local tip = _G.GameTooltip
        if not tip then return end
        local r, g, c = W.Color("text")
        tip:SetOwner(self, "ANCHOR_RIGHT")
        tip:SetText(self.words, r, g, c)
        tip:AddLine(self.hint or hint, W.Color("textDim"))
        tip:Show()
    end)
    local function leave(self)
        paint(false)
        local tip = _G.GameTooltip
        if tip and tip:IsOwned(self) then tip:Hide() end
    end
    b:SetScript("OnLeave", leave)
    b:SetScript("OnHide", leave)
    b:SetScript("OnMouseDown", function() paint(true, true) end)
    b:SetScript("OnMouseUp", function(self) paint(self:IsMouseOver()) end)
    b:SetScript("OnClick", function()
        W.ReleaseKeyboard()
        onClick()
    end)
    b.icon:Follow(b)
    b:Hide()
    UI.ScaleWith(b)
    return b
end

-- Folded until the player opens it, then as it was left.
function Card:Folded() return self.spec.fold ~= nil and ns.DB()[self.spec.fold] ~= false end

function Card:Fold(yes)
    ns.DB()[self.spec.fold] = yes
    if self.last then self:Draw(unpack(self.last, 1, 4)) end
end

-- Left of the window's upper left corner, in the row above it, where the bag slots begin.
function Card:PlaceSquare(title, count)
    local spec = self.spec
    local window = spec.window()
    local at = edges(window)
    if not at then
        if self.square then self.square:Hide() end
        return
    end
    local b = self.square
    if not b then
        b = Panel.Square(spec.name .. "Square", nil, function() self:Fold(not self:Folded()) end)
        b.icon:SetPainted(spec.art or "item")
        self.square = b
    end
    b.words = title .. "  \194\183  " .. count .. (count == 1 and " thing" or " things") .. " to take"
    b.hint = self:Folded() and "Click to see them." or "Click to fold them away."
    local scale = b:GetScale()
    local size = b:GetWidth() * scale
    local above, left = at.t + 2 + size <= UIParent:GetHeight(), at.l - 2 - size >= 0
    b:ClearAllPoints()
    if above and left then b:SetPoint("BOTTOMRIGHT", window, "TOPLEFT", -2 / scale, 2 / scale)
    elseif left then b:SetPoint("TOPRIGHT", window, "TOPLEFT", -2 / scale, 0)
    elseif above then b:SetPoint("BOTTOMRIGHT", window, "TOPRIGHT", 0, 2 / scale)       -- the bag slots have the left end
    else b:SetPoint("TOPLEFT", window, "TOPRIGHT", 2 / scale, 0) end
    b:Show()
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
    if spec.window then UI.KeepInFront(frame) end           -- not under the window it belongs to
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
        if spec.fold then return self:Fold(true) end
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
    if self.spec.fold then
        self.last = { title, items, foot, most }
        self:PlaceSquare(title, self.spec.count and self.spec.count(items) or #items)
        -- a window we cannot find has no corner for the square, so the card itself is all there is
        if self:Folded() and self.square and self.square:IsShown() then
            if self.frame then self.frame:Hide() end
            return
        end
    end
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
    if self.spec.window then frame:Raise() end
end

function Card:Shown() return self.frame ~= nil and self.frame:IsShown() end
function Card:Hide()
    if self.frame then self.frame:Hide() end
    if self.square then self.square:Hide() end
    self.last = nil
end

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
