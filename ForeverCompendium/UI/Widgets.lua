local ADDON, ns = ...

-- Small building blocks every page uses. Flat panels and 1-pixel borders;
-- every colour, size and font comes from ns.Theme.
local Widgets = {}
ns.Widgets = Widgets

function Widgets.Color(name)
    local c = ns.Theme.color[name]
    return c[1], c[2], c[3], c[4]
end

-- Fill a BackdropTemplate frame with a theme colour and a 1-pixel border.
function Widgets.Backdrop(frame, colorName, borderName)
    local flat = ns.Theme.texture.flat
    frame:SetBackdrop({ bgFile = flat, edgeFile = flat, edgeSize = ns.Theme.layout.border })
    frame:SetBackdropColor(Widgets.Color(colorName or "panel"))
    frame:SetBackdropBorderColor(Widgets.Color(borderName or "border"))
end

-- A flat texture in a theme colour.
function Widgets.Fill(frame, colorName, layer)
    local tex = frame:CreateTexture(nil, layer or "BACKGROUND")
    tex:SetTexture(ns.Theme.texture.flat)
    tex:SetVertexColor(Widgets.Color(colorName))
    return tex
end

function Widgets.Font(fontString, fontName, sizeName)
    fontString:SetFont(ns.Theme.font[fontName], ns.Theme.size[sizeName], "")
end

function Widgets.Panel(parent, colorName)
    local frame = CreateFrame("Frame", nil, parent, "BackdropTemplate")
    Widgets.Backdrop(frame, colorName or "panel")
    return frame
end

local function label(parent, text, fontName, sizeName, colorName)
    local fs = parent:CreateFontString(nil, "OVERLAY")
    Widgets.Font(fs, fontName, sizeName)
    fs:SetTextColor(Widgets.Color(colorName))
    fs:SetJustifyH("LEFT")
    fs:SetText(text or "")
    return fs
end

function Widgets.Heading(parent, text)
    return label(parent, text, "heading", "heading", "text")
end

function Widgets.Text(parent, text, dim)
    return label(parent, text, "body", "body", dim and "textDim" or "text")
end

-- The full width of a font string's text, not cut to the region it is drawn in.
function Widgets.TextWidth(fontString)
    if fontString.GetUnboundedStringWidth then return fontString:GetUnboundedStringWidth() end
    return fontString:GetStringWidth()
end

-- A flat button with a text label. Methods: SetLabel(text), MarkSelected(on).
-- The label is anchored at one point only, so its width never depends on the
-- button's; the button is sized from the label (at least b.minWidth).
local function makeButton(parent, text, onClick, sizeName, colorName)
    local space = ns.Theme.space
    local b = CreateFrame("Button", nil, parent, "BackdropTemplate")
    b.colorName = colorName
    Widgets.Backdrop(b, colorName)
    b:SetHeight(ns.Theme.layout.button)
    b:RegisterForClicks("LeftButtonUp")
    b.label = label(b, "", "body", sizeName, "text")
    b.label:SetPoint("CENTER", b, "CENTER", 0, 0)
    b.label:SetJustifyH("CENTER")

    function b:SetLabel(newText)
        self.label:SetText(newText or "")
        local width = Widgets.TextWidth(self.label) + 2 * space.s + 2 * space.xs
        self:SetWidth(math.max(width, self.minWidth or 0))
    end

    function b:MarkSelected(on)
        self.selected = on and true or false
        self:SetBackdropBorderColor(Widgets.Color(on and "accent" or "border"))
        self.label:SetTextColor(Widgets.Color(on and "accent" or "text"))
    end

    b:SetScript("OnEnter", function(self)
        self:SetBackdropColor(Widgets.Color("panelAlt"))
        self:SetBackdropBorderColor(Widgets.Color("accent"))
    end)
    b:SetScript("OnLeave", function(self)
        self:SetBackdropColor(Widgets.Color(self.colorName))
        self:SetBackdropBorderColor(Widgets.Color(self.selected and "accent" or "border"))
    end)
    b:SetScript("OnClick", function(self, mouse)
        if onClick then onClick(self, mouse) end
    end)
    b:SetLabel(text)
    return b
end

function Widgets.Button(parent, text, onClick)
    return makeButton(parent, text, onClick, "body", "panel")
end

function Widgets.Chip(parent, text, onClick)
    return makeButton(parent, text, onClick, "small", "panelAlt")
end

-- Item icons: a blank square until the game has the item, then its icon.
local waiting = {}   -- itemID -> { [iconFrame] = true }

local function iconOf(itemID)
    if not (C_Item and C_Item.GetItemIconByID) then return nil end
    local ok, icon = pcall(C_Item.GetItemIconByID, itemID)
    if ok then return icon end
    return nil
end

local function fill(frame)
    local icon = frame.itemID and iconOf(frame.itemID)
    if icon then
        frame.texture:SetTexture(icon)
        frame.texture:Show()
        frame.blank:Hide()
        return true
    end
    frame.texture:Hide()
    frame.blank:Show()
    return false
end

local function setItem(frame, itemID)
    frame.itemID = itemID
    if itemID == nil or fill(frame) then return end
    local list = waiting[itemID]
    if not list then
        list = setmetatable({}, { __mode = "k" })
        waiting[itemID] = list
    end
    list[frame] = true
    if C_Item and C_Item.RequestLoadItemDataByID then
        pcall(C_Item.RequestLoadItemDataByID, itemID)
    end
end

local function itemArrived(itemID)
    local list = itemID and waiting[itemID]
    if not list then return end
    waiting[itemID] = nil
    for frame in pairs(list) do
        if frame.itemID == itemID then fill(frame) end
    end
end
ns.On("GET_ITEM_INFO_RECEIVED", itemArrived)
ns.On("ITEM_DATA_LOAD_RESULT", itemArrived)

function Widgets.Icon(parent, itemID)
    local frame = CreateFrame("Frame", nil, parent)
    local size = ns.Theme.layout.icon
    frame:SetSize(size, size)
    frame.blank = Widgets.Fill(frame, "panelAlt", "BACKGROUND")
    frame.blank:SetAllPoints(frame)
    frame.texture = frame:CreateTexture(nil, "ARTWORK")
    frame.texture:SetAllPoints(frame)
    frame.SetItem = setItem
    frame:SetItem(itemID)
    return frame
end

-- Links ------------------------------------------------------------------------

-- The width a piece of text needs, rounded up so it is never cut by a fraction.
local function fitWidth(fontString)
    return math.ceil(Widgets.TextWidth(fontString)) + 1
end

local function buildPiece(frame)
    local p = CreateFrame("Button", nil, frame)
    p:SetHeight(ns.Theme.layout.line)
    p:RegisterForClicks("LeftButtonUp")
    p.label = label(p, "", "body", "body", "text")
    p.label:SetWordWrap(false)
    p.label:SetPoint("LEFT", p, "LEFT", 0, 0)
    p.label:SetPoint("RIGHT", p, "RIGHT", 0, 0)
    p:SetScript("OnClick", function(self)
        if self.page then ns.UI.Open(self.page, self.id) end
    end)
    p:SetScript("OnEnter", function(self)
        if self.page then self.label:SetTextColor(Widgets.Color("text")) end
    end)
    p:SetScript("OnLeave", function(self)
        if self.page then self.label:SetTextColor(Widgets.Color("accent")) end
    end)
    return p
end

-- Place the pieces left to right; the piece that reaches the frame's right
-- edge is cut there and the rest are hidden. A width of 0 means not laid out
-- yet: nothing is cut, and OnSizeChanged lays the pieces out again.
local function layoutPieces(self)
    local avail = self:GetWidth()
    local x = 0
    for i = 1, self.count do
        local p = self.pieces[i]
        local w = fitWidth(p.label)
        if avail > 0 and x + w > avail then w = math.max(0, math.floor(avail - x)) end
        p:ClearAllPoints()
        p:SetPoint("LEFT", self, "LEFT", x, 0)
        p:SetWidth(w)
        p:SetShown(w > 0)
        x = x + w
    end
    for i = self.count + 1, #self.pieces do self.pieces[i]:Hide() end
end

local function setParts(self, parts)
    parts = parts or {}
    self.count = #parts
    for i = 1, #parts do
        local part = parts[i]
        local p = self.pieces[i]
        if not p then
            p = buildPiece(self)
            self.pieces[i] = p
        end
        p.page, p.id = part.page, part.id
        p.label:SetText(part.text or "")
        p.label:SetTextColor(Widgets.Color(part.page and "accent" or "text"))
        p:EnableMouse(part.page ~= nil)
    end
    layoutPieces(self)
end

-- The width all pieces need, uncut.
local function naturalWidth(self)
    local w = 0
    for i = 1, self.count do w = w + fitWidth(self.pieces[i].label) end
    return w
end

-- One line of text pieces (Links.Parts); a piece with a page is a link.
-- Methods: SetParts(parts), NaturalWidth(). Pieces are kept and reused.
function Widgets.LinkText(parent, parts)
    local frame = CreateFrame("Frame", nil, parent)
    frame:SetHeight(ns.Theme.layout.line)
    frame.pieces, frame.count = {}, 0
    frame.SetParts = setParts
    frame.NaturalWidth = naturalWidth
    frame:SetScript("OnSizeChanged", layoutPieces)
    frame:SetParts(parts)
    return frame
end

-- A single link to a page. Methods: SetLink(page, id), and SetParts.
function Widgets.Link(parent, page, id)
    local frame = Widgets.LinkText(parent, { ns.Links.To(page, id) })
    function frame:SetLink(newPage, newID) self:SetParts({ ns.Links.To(newPage, newID) }) end
    return frame
end

-- An item's icon and name. Hovering shows the hover card, clicking opens the
-- item page. Methods: SetItem(itemID), SetMaxWidth(width) (0: no limit).
local function sizeItemButton(b)
    local L = ns.Theme.layout
    local width = L.icon + ns.Theme.space.xs + fitWidth(b.name)
    if b.maxWidth and b.maxWidth > 0 then width = math.min(width, b.maxWidth) end
    b:SetWidth(width)
end

function Widgets.ItemButton(parent, itemID)
    local L, S = ns.Theme.layout, ns.Theme.space
    local b = CreateFrame("Button", nil, parent)
    b:SetHeight(L.icon)
    b:RegisterForClicks("LeftButtonUp")
    b.icon = Widgets.Icon(b, nil)
    b.icon:SetPoint("LEFT", b, "LEFT", 0, 0)
    b.name = label(b, "", "body", "body", "accent")
    b.name:SetWordWrap(false)
    b.name:SetPoint("LEFT", b.icon, "RIGHT", S.xs, 0)
    b.name:SetPoint("RIGHT", b, "RIGHT", 0, 0)

    -- A list scrolled under the mouse refills this same button with another
    -- item and the game sends no OnLeave/OnEnter, so a card it owns follows
    -- the new item (or goes when there is none).
    function b:SetItem(id)
        local changed = id ~= self.itemID
        self.itemID = id
        self.icon:SetItem(id)
        self.name:SetText(id ~= nil and ns.Recipes.ItemName(id) or "")
        sizeItemButton(self)
        if changed and ns.UI.HoverCard.Owner() == self then
            if id ~= nil then ns.UI.HoverCard.Show(self, id) else ns.UI.HoverCard.Hide() end
        end
    end
    function b:SetMaxWidth(width)
        self.maxWidth = width
        sizeItemButton(self)
    end

    b:SetScript("OnEnter", function(self)
        self.name:SetTextColor(Widgets.Color("text"))
        if self.itemID ~= nil then ns.UI.HoverCard.Show(self, self.itemID) end
    end)
    b:SetScript("OnLeave", function(self)
        self.name:SetTextColor(Widgets.Color("accent"))
        ns.UI.HoverCard.Hide()
    end)
    -- a row scrolled away under the mouse gets no OnLeave
    b:SetScript("OnHide", function(self)
        if ns.UI.HoverCard.Owner() == self then ns.UI.HoverCard.Hide() end
    end)
    b:SetScript("OnClick", function(self)
        if self.itemID ~= nil then ns.UI.Open("item", self.itemID) end
    end)
    b:SetItem(itemID)
    return b
end

-- "Show on map": shown only while it holds a place. Methods: SetPlace(map, x,
-- y, label), with label the name of what is there; a click pins it
-- (Waypoint.Show). The place is kept on the button: map, x, y, label.
function Widgets.MapButton(parent)
    local b = Widgets.Chip(parent, "Show on map", function(self)
        if self.map ~= nil then ns.Waypoint.Show(self.map, self.x, self.y, self.label) end
    end)
    b:Hide()
    function b:SetPlace(map, x, y, placeLabel)
        self.map, self.x, self.y, self.label = map, x, y, placeLabel
        self:SetShown(map ~= nil and x ~= nil and y ~= nil)
    end
    return b
end
