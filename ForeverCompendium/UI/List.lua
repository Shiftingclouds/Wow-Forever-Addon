local ADDON, ns = ...

-- A scrolling list that recycles its rows: only as many rows as fit are
-- built, and scrolling fills them with other items. Mouse wheel scrolls;
-- a thin bar on the right shows where you are.
local List = {}
ns.List = List

local WHEEL_ROWS = 3

local Proto = {}

function Proto:Visible()
    return math.max(1, math.floor(self:GetHeight() / self.rowHeight))
end

function Proto:MaxOffset()
    return math.max(0, math.ceil(#self.items / self.columns) - self:Visible())
end

-- A list already on screen keeps its place (clamped to the new length), so a
-- page re-shown after a state change does not jump; a hidden list starts at
-- the top. A page showing something new calls ScrollToTop.
function Proto:SetItems(items)
    self.items = items or {}
    if not self:IsVisible() then self.offset = 0 end
    self:Refresh()
end

function Proto:ScrollToTop()
    self.offset = 0
    self:Refresh()
end

function Proto:Scroll(rows)
    self.offset = math.min(math.max(self.offset + rows, 0), self:MaxOffset())
    self:Refresh()
end

function Proto:Refresh()
    local count, rh = self:Visible(), self.rowHeight
    local inset = ns.Theme.layout.scrollBar + ns.Theme.space.xs
    self.offset = math.min(self.offset, self:MaxOffset())
    -- Offset and scrollbar are measured in whole rows, even for paired cards.
    for i = 1, count * self.columns do
        local index = self.offset * self.columns + i
        local item, row = self.items[index], self.rows[i]
        if item then
            if not row then
                row = self.buildRow(self)
                if self.columns == 2 then
                    local top = -math.floor((i - 1) / 2) * rh
                    local left = i % 2 == 1
                    row:SetHeight(rh - ns.Theme.space.s)
                    row:SetPoint("TOPLEFT", self, left and "TOPLEFT" or "TOP", 0, top)
                    row:SetPoint("TOPRIGHT", self, left and "TOP" or "TOPRIGHT", -inset, top)
                else
                    row:SetHeight(rh)
                    row:SetPoint("TOPLEFT", self, "TOPLEFT", 0, -(i - 1) * rh)
                    row:SetPoint("TOPRIGHT", self, "TOPRIGHT", -inset, -(i - 1) * rh)
                end
                self.rows[i] = row
            end
            self.fillRow(row, item, index)
            row:Show()
        elseif row then
            row:Hide()
        end
    end
    for i = count * self.columns + 1, #self.rows do self.rows[i]:Hide() end

    local total = math.ceil(#self.items / self.columns)
    if total > count then
        local height = self:GetHeight()
        local thumb = math.max(rh / 2, height * count / total)
        local top = (height - thumb) * self.offset / self:MaxOffset()
        self.thumb:ClearAllPoints()
        self.thumb:SetPoint("TOPRIGHT", self, "TOPRIGHT", 0, -top)
        self.thumb:SetHeight(thumb)
        self.track:Show()
        self.thumb:Show()
    else
        self.track:Hide()
        self.thumb:Hide()
    end
end

-- buildRow(list) -> row frame; fillRow(row, item, index) shows one item.
function List.Create(parent, rowHeight, buildRow, fillRow, columns)
    local list = CreateFrame("Frame", nil, parent)
    for name, fn in pairs(Proto) do list[name] = fn end
    list.rowHeight, list.buildRow, list.fillRow = rowHeight, buildRow, fillRow
    list.columns = columns == 2 and 2 or 1
    list.items, list.rows, list.offset = {}, {}, 0
    local width = ns.Theme.layout.scrollBar
    list.track = ns.Widgets.Fill(list, "panelAlt", "BACKGROUND")
    list.track:SetPoint("TOPRIGHT", list, "TOPRIGHT", 0, 0)
    list.track:SetPoint("BOTTOMRIGHT", list, "BOTTOMRIGHT", 0, 0)
    list.track:SetWidth(width)
    list.thumb = ns.Widgets.Fill(list, "textDim", "ARTWORK")
    list.thumb:SetWidth(width)
    list:EnableMouseWheel(true)
    list:SetScript("OnMouseWheel", function(self, delta) self:Scroll(-delta * WHEEL_ROWS) end)
    list:SetScript("OnSizeChanged", function(self) self:Refresh() end)
    list:Refresh()
    return list
end

-- A list of links to pages. Items: { text = ..., note = ... | nil, page = ..., id = ... }.
local function buildLinkRow(list)
    local W, space = ns.Widgets, ns.Theme.space
    local row = CreateFrame("Button", nil, list)
    row:RegisterForClicks("LeftButtonUp", "RightButtonUp")
    row.hover = W.Fill(row, "panelAlt", "BACKGROUND")
    row.hover:SetAllPoints(row)
    row.hover:Hide()
    row.symbol = W.Symbol(row, "book", 21)
    row.symbol:SetPoint("LEFT", row, "LEFT", space.s, 0)
    row.note = W.Text(row, "", true)
    W.Font(row.note, "body", "small")
    row.note:SetPoint("RIGHT", row, "RIGHT", -space.s, 0)
    row.note:SetWordWrap(false)
    row.label = W.Text(row, "")
    row.label:SetWordWrap(false)
    row.label:SetPoint("LEFT", row.symbol, "RIGHT", space.s, 0)
    row.label:SetPoint("RIGHT", row.note, "LEFT", -space.s, 0)
    row:SetScript("OnEnter", function(self) self.hover:Show() end)
    row:SetScript("OnLeave", function(self) self.hover:Hide() end)
    row:SetScript("OnClick", function(self, button)
        local item = self.item
        if not (item and item.page) then return end
        if button == "RightButton" then
            ns.UI.ShowWowhead(item.page, item.id)
        else
            ns.UI.Open(item.page, item.id)
        end
    end)
    return row
end

local function fillLinkRow(row, item)
    row.item = item
    local page = item.page
    row.symbol:SetSymbol(({ recipe = true, item = true, zone = true, npc = true, profession = true,
        dungeon = true, crafting = true, farms = true })[page] and page or "book", item.id)
    row.label:SetText(item.text or "")
    ns.Widgets.TextColor(row.label, "accent")
    row.note:SetText(item.note or "")
end

function List.Links(parent)
    return List.Create(parent, ns.Theme.rowHeight, buildLinkRow, fillLinkRow)
end

-- The list of an entity page (item, creature, zone). Items:
--   { kind = "heading", text = ... }
--   { kind = "links", parts = Links parts, note = ... | nil, map, x, y, label = a place | nil }
--   { kind = "item", item = itemID, note = ... | nil }
--   { kind = "text", text = ... }
--   { kind = "material", item = itemID, haveText = the text of the count tag, enough = bool,
--     parts = Links parts of where to get it | nil, map, x, y, label = a place | nil }
-- A heading and the items under it are drawn as one rounded card.
-- Every row has a Show on map button (row.mapButton), shown when the item has
-- a place; label names what is there (a vendor, a trainer, a creature).
local function buildEntryRow(list)
    local W, space = ns.Widgets, ns.Theme.space
    local L = ns.Theme.layout
    local row = CreateFrame("Frame", nil, list)
    -- the part of a card this row is: its rounded top (under a gap), its
    -- middle (fill and two side lines), or its rounded bottom
    row.top = W.Rounded(row, "cardTop", "panel", "edgeTop", L.cardGap)
    row.bottom = W.Rounded(row, "cardBottom", "panel", "edgeTop")
    row.mid = W.Fill(row, "panel", "BACKGROUND")
    row.mid:SetAllPoints(row)
    row.midLeft = W.Fill(row, "border", "BORDER")
    row.midLeft:SetPoint("TOPLEFT", row, "TOPLEFT", 0, 0)
    row.midLeft:SetPoint("BOTTOMLEFT", row, "BOTTOMLEFT", 0, 0)
    row.midLeft:SetWidth(L.border)
    row.midRight = W.Fill(row, "border", "BORDER")
    row.midRight:SetPoint("TOPRIGHT", row, "TOPRIGHT", 0, 0)
    row.midRight:SetPoint("BOTTOMRIGHT", row, "BOTTOMRIGHT", 0, 0)
    row.midRight:SetWidth(L.border)
    -- a material the character is short of: a red edge and a faint red wash,
    -- kept inside the rounded corners of the card
    row.miss = W.Fill(row, "missFill", "ARTWORK")
    row.miss:SetPoint("TOPLEFT", row, "TOPLEFT", L.border + L.missEdge, -2)
    row.miss:SetPoint("BOTTOMRIGHT", row, "BOTTOMRIGHT", -(L.border + L.missEdge), 2)
    row.missEdge = W.Fill(row, "bad", "ARTWORK")
    row.missEdge:SetPoint("TOPLEFT", row, "TOPLEFT", L.border, -space.xs)
    row.missEdge:SetPoint("BOTTOMLEFT", row, "BOTTOMLEFT", L.border, space.xs)
    row.missEdge:SetWidth(L.missEdge)
    row.heading = W.Text(row, "", true)
    W.Font(row.heading, "strong", "small")
    row.heading:SetPoint("LEFT", row, "LEFT", space.s + space.xs, -L.cardGap / 2)
    row.heading:SetWordWrap(false)
    row.text = W.Text(row, "", true)
    row.text:SetPoint("LEFT", row, "LEFT", space.s, 0)
    row.text:SetPoint("RIGHT", row, "RIGHT", -space.s, 0)
    row.text:SetWordWrap(false)
    row.mapButton = W.MapButton(row)
    row.mapButton:SetPoint("RIGHT", row, "RIGHT", -space.s, 0)
    row.note = W.Text(row, "", true)
    row.note:SetPoint("RIGHT", row, "RIGHT", -space.s, 0)
    row.note:SetWordWrap(false)
    row.links = W.LinkText(row, nil)
    row.links:SetPoint("LEFT", row, "LEFT", space.s, 0)
    row.links:SetPoint("RIGHT", row.note, "LEFT", -space.s, 0)
    row.itemButton = W.ItemButton(row, nil)
    row.itemButton:SetPoint("LEFT", row, "LEFT", space.s, 0)
    -- material row: the have/need tag, the item, where to get it (the place
    -- button is at the right edge)
    row.tag = W.Tag(row)
    row.tag:SetPoint("LEFT", row, "LEFT", space.s + L.missEdge, 0)
    row.matItem = W.ItemButton(row, nil)
    row.matItem:SetPoint("LEFT", row.tag, "RIGHT", space.s, 0)
    row.matItem:SetMaxWidth(L.itemCol)
    row.where = W.LinkText(row, nil)
    row.where:SetPoint("LEFT", row.tag, "RIGHT", space.s + L.itemCol + space.s, 0)
    row.where:SetPoint("RIGHT", row.mapButton, "LEFT", -space.s, 0)
    return row
end

local function showSegment(row, segment)
    row.segment = segment
    row.top:SetShown(segment == "top")
    row.bottom:SetShown(segment == "bottom")
    local mid = segment == "mid"
    row.mid:SetShown(mid)
    row.midLeft:SetShown(mid)
    row.midRight:SetShown(mid)
end

local function fillEntryRow(row, item, index)
    local kind = item.kind
    local segments = row:GetParent().segments
    showSegment(row, segments and segments[index])
    row.heading:SetShown(kind == "heading")
    row.text:SetShown(kind == "text")
    row.links:SetShown(kind == "links")
    row.itemButton:SetShown(kind == "item")
    local material = kind == "material"
    row.tag:SetShown(material)
    row.matItem:SetShown(material)
    row.where:SetShown(material)
    local missing = material and not item.enough
    row.miss:SetShown(missing)
    row.missEdge:SetShown(missing)
    row.mapButton:SetPlace(item.map, item.x, item.y, item.label)
    -- the note (and the links ending at it) stop short of a shown map button
    row.note:ClearAllPoints()
    if row.mapButton:IsShown() then
        row.note:SetPoint("RIGHT", row.mapButton, "LEFT", -ns.Theme.space.s, 0)
    else
        row.note:SetPoint("RIGHT", row, "RIGHT", -ns.Theme.space.s, 0)
    end
    row.note:SetText(item.note or "")
    if kind == "heading" then
        row.heading:SetText(item.text or "")
    elseif kind == "text" then
        row.text:SetText(item.text or "")
    elseif kind == "links" then
        row.links:SetParts(item.parts)
    elseif kind == "item" then
        row.itemButton:SetItem(item.item)
        local room = row:GetWidth() - 3 * ns.Theme.space.s - ns.Widgets.TextWidth(row.note)
        row.itemButton:SetMaxWidth(math.max(0, room))
    elseif material then
        row.tag:Set(item.haveText or "", item.enough)
        row.matItem:SetItem(item.item)
        row.where:SetParts(item.parts)
    end
end

-- A line of text as the lines that fit maxWidth, broken between words; the
-- lines after the first keep the first one's indent. widthOf(text) measures. A
-- word wider than a line gets a line to itself; maxWidth 0 (a list not laid
-- out yet) leaves the text whole.
function List.WrapText(text, maxWidth, widthOf)
    text = text or ""
    if not maxWidth or maxWidth <= 0 or widthOf(text) <= maxWidth then return { text } end
    local indent, body = text:match("^(%s*)(.*)$")
    local lines, line = {}, nil
    for word in body:gmatch("%S+") do
        local longer = line and (line .. " " .. word) or (indent .. word)
        if line and widthOf(longer) > maxWidth then
            lines[#lines + 1] = line
            line = indent .. word
        else
            line = longer
        end
    end
    lines[#lines + 1] = line or text
    return lines
end

-- The items as they are drawn: a text item too long for one row becomes
-- several rows, so nothing is cut off. Every other item is kept as it is.
local function wrapped(list, items)
    local space = ns.Theme.space
    local room = list:GetWidth() - (ns.Theme.layout.scrollBar + space.xs) - 2 * space.s - 2
    local measure = list.measure
    local function widthOf(text)
        measure:SetText(text)
        return ns.Widgets.TextWidth(measure)
    end
    local out = {}
    for i = 1, #items do
        local item = items[i]
        if item.kind == "text" and room > 0 then
            local lines = List.WrapText(item.text, room, widthOf)
            if #lines == 1 then
                out[#out + 1] = item
            else
                for j = 1, #lines do out[#out + 1] = { kind = "text", text = lines[j] } end
            end
        else
            out[#out + 1] = item
        end
    end
    return out
end

-- Which part of a card each item is: a heading opens a card ("top"), the
-- items under it are its "mid" rows and the last one its "bottom". Items
-- before the first heading are in no card.
local function cardSegments(items)
    local segments, inCard = {}, false
    for i = 1, #items do
        if items[i].kind == "heading" then
            inCard = true
            segments[i] = "top"
        elseif inCard then
            local nextItem = items[i + 1]
            segments[i] = (nextItem == nil or nextItem.kind == "heading") and "bottom" or "mid"
        end
    end
    return segments
end

function List.Entries(parent)
    local list = List.Create(parent, ns.Theme.rowHeight, buildEntryRow, fillEntryRow)
    -- measures text in the rows' own font; never shown
    list.measure = ns.Widgets.Text(list, "", true)
    list.measure:Hide()
    local setItems = list.SetItems
    function list:SetItems(items)
        self.source = items or {}
        self.wrapWidth = self:GetWidth()
        local drawn = wrapped(self, self.source)
        self.segments = cardSegments(drawn)
        setItems(self, drawn)
    end
    -- a new width wraps the text anew; a new height only shows more rows.
    -- While the window's grip is being dragged the text waits: wrapping
    -- measures every line, and the page is laid out again on letting go.
    list:SetScript("OnSizeChanged", function(self)
        if self.source and self.wrapWidth ~= self:GetWidth() and not (ns.UI and ns.UI.sizing) then
            self:SetItems(self.source)
        else
            self:Refresh()
        end
    end)
    return list
end

-- items == nil: nothing is recorded, so only emptyText is shown. A new id
-- starts the list at the top; the same id (a refresh) keeps the place.
local function fillPage(f, id, items, emptyText)
    local known = items ~= nil
    f.header:SetShown(known)
    f.list:SetShown(known)
    f.empty:SetText(known and "" or (emptyText or ""))
    f.empty:SetShown(not known)
    if known then
        f.list:SetItems(items)
        if f.shownID ~= id then f.list:ScrollToTop() end
    end
    f.shownID = id
end

-- The frame of an entity page: a header card of two lines (f.lines[1], f.lines[2]),
-- the entry list, and the sentence shown when nothing is recorded.
-- Methods: Fill(id, items | nil, emptyText); SetTextLeft(x) moves the header
-- lines right (to make room for an icon).
function List.Page(parent)
    local W, T = ns.Widgets, ns.Theme
    local S, L = T.space, T.layout
    local f = CreateFrame("Frame", nil, parent)
    f.header = CreateFrame("Frame", nil, f)
    f.header:SetPoint("TOPLEFT", f, "TOPLEFT", 0, 0)
    -- as wide as the rows under it, which leave room for the scroll bar
    f.header:SetPoint("TOPRIGHT", f, "TOPRIGHT", -(L.scrollBar + S.xs), 0)
    f.header:SetHeight(L.pageHeader)
    f.header.shape = W.Rounded(f.header, "card", "panel", "edgeTop")
    f.lines = {}
    for i = 1, 2 do
        local fs = W.Text(f.header, "", i > 1)
        fs:SetWordWrap(false)
        f.lines[i] = fs
    end
    function f:SetTextLeft(x)
        for i, fs in ipairs(self.lines) do
            fs:ClearAllPoints()
            fs:SetPoint("TOPLEFT", self.header, "TOPLEFT", x, -L.cardPad - (i - 1) * L.line)
            fs:SetPoint("RIGHT", self.header, "RIGHT", -S.s, 0)
        end
    end
    f:SetTextLeft(S.s)
    f.list = List.Entries(f)
    f.list:SetPoint("TOPLEFT", f.header, "BOTTOMLEFT", 0, 0)
    f.list:SetPoint("BOTTOMRIGHT", f, "BOTTOMRIGHT", 0, 0)
    f.empty = W.Text(f, "", true)
    f.empty:SetPoint("TOPLEFT", f, "TOPLEFT", S.s, -S.xs)
    f.Fill = fillPage
    return f
end

-- Append a heading and its rows to items; nothing when rows is empty.
function List.Section(items, heading, rows)
    if #rows == 0 then return end
    items[#items + 1] = { kind = "heading", text = heading }
    for i = 1, #rows do items[#items + 1] = rows[i] end
end
