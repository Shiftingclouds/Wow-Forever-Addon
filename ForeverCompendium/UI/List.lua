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

local function putRow(list, row, i, inset)
    local rh = list.rowHeight
    row:ClearAllPoints()
    if list.paired then
        local top = -math.floor((i - 1) / list.columns) * rh
        local left = i % 2 == 1 or list.columns == 1
        row:SetHeight(rh - ns.Theme.space.s)
        row:SetPoint("TOPLEFT", list, left and "TOPLEFT" or "TOP", 0, top)
        row:SetPoint("TOPRIGHT", list, left and list.columns == 2 and "TOP" or "TOPRIGHT", -inset, top)
    else
        row:SetHeight(rh)
        row:SetPoint("TOPLEFT", list, "TOPLEFT", 0, -(i - 1) * rh)
        row:SetPoint("TOPRIGHT", list, "TOPRIGHT", -inset, -(i - 1) * rh)
    end
end

-- Another shape for all rows: how high they are, and for a list of pairs whether they stand beside
-- each other. True when that changed something.
function Proto:Shape(rowHeight, columns)
    columns = columns or self.columns
    if rowHeight == self.rowHeight and columns == self.columns then return false end
    self.rowHeight, self.columns = rowHeight, columns
    for i, row in ipairs(self.rows) do putRow(self, row, i, ns.Theme.layout.scrollBar + ns.Theme.space.xs) end
    return true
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
                putRow(self, row, i, inset)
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
    list.paired = list.columns == 2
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
    row.icon = W.GlowIcon(row, 22)
    row.icon:SetPoint("LEFT", row, "LEFT", space.s, 0)
    row.symbol = row.icon.picture
    row.note = W.Text(row, "", true)
    W.Font(row.note, "body", "small")
    row.note:SetPoint("RIGHT", row, "RIGHT", -space.s, 0)
    row.note:SetWordWrap(false)
    row.label = W.Text(row, "")
    row.label:SetWordWrap(false)
    row.label:SetPoint("LEFT", row.icon, "RIGHT", space.s, 0)
    row.label:SetPoint("RIGHT", row.note, "LEFT", -space.s, 0)
    row:SetScript("OnEnter", function(self) self.hover:Show() end)
    row:SetScript("OnLeave", function(self) self.hover:Hide() end)
    row:SetScript("OnClick", function(self, button)
        local item = self.item
        if not (item and item.page) then return end
        if button == "RightButton" then
            ns.UI.ShowWowhead(item.page, item.id)
        elseif not (item.page == "item" and ns.UI.ShiftLink(item.id)) then
            ns.UI.Open(item.page, item.id)
        end
    end)
    row.icon:Follow(row)
    return row
end

local function fillLinkRow(row, item)
    row.item = item
    ns.Widgets.DressIcon(row.icon, item.page, item.id)
    row.label:SetText(item.text or "")
    ns.Widgets.TextColor(row.label, "link")
    row.note:SetText(item.note or "")
end

function List.Links(parent)
    return List.Create(parent, ns.Theme.rowHeight, buildLinkRow, fillLinkRow)
end

-- The list of an entity page (item, creature, zone). Items:
--   { kind = "heading", text = ... }
--   { kind = "links", parts = Links parts, note = ... | nil, map, x, y, label = a place | nil,
--     wrap = true: a line too long for the row goes on in the rows below it, else it is cut }
--   { kind = "item", item = itemID, note = ... | nil }
--   { kind = "text", text = ... }
--   any with grade = how hard it is to farm (ns.Reach): its note, or its text, in that colour
--   { kind = "material", item = itemID, haveText = the text of the count tag, enough = bool,
--     parts = Links parts of where to get it (always wraps) | nil, map, x, y, label = a place | nil }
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
    row.missEdge = W.Fill(row, "bad", "ARTWORK")
    row.missEdge:SetWidth(L.missEdge)
    row.heading = W.Text(row, "", true)
    W.Font(row.heading, "heading", "heading")
    W.TextColor(row.heading, "text")
    row.heading:SetPoint("LEFT", row, "LEFT", space.s, -L.cardGap / 2 - 2)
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
    row.itemButton = W.ItemButton(row, nil)
    row.itemButton:SetPoint("LEFT", row, "LEFT", space.s, 0)
    -- material row: the have/need tag, the item, where to get it (the place
    -- button is at the right edge)
    row.tag = W.Tag(row)
    row.tag:SetPoint("LEFT", row, "LEFT", space.s + L.missEdge, 0)
    row.matItem = W.ItemButton(row, nil)
    row.matItem:SetPoint("LEFT", row.tag, "RIGHT", space.s, 0)
    row.where = W.LinkText(row, nil)
    return row
end

-- The red edge and wash of a missing material. The rows of one material that
-- goes on over several lines share one wash: no gap where they meet.
local function placeWash(row, item)
    local L, space = ns.Theme.layout, ns.Theme.space
    local top, bottom = item.more and 0 or 1, item.goesOn and 0 or 1
    row.miss:ClearAllPoints()
    row.miss:SetPoint("TOPLEFT", row, "TOPLEFT", L.border + L.missEdge, -2 * top)
    row.miss:SetPoint("BOTTOMRIGHT", row, "BOTTOMRIGHT", -(L.border + L.missEdge), 2 * bottom)
    row.missEdge:ClearAllPoints()
    row.missEdge:SetPoint("TOPLEFT", row, "TOPLEFT", L.border, -space.xs * top)
    row.missEdge:SetPoint("BOTTOMLEFT", row, "BOTTOMLEFT", L.border, space.xs * bottom)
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

-- The width a material's name takes. A name longer than its column pushes the
-- source of that one material to the right.
local function nameColumn(list, itemID)
    local L, measure = ns.Theme.layout, list.measure
    measure:SetText(itemID ~= nil and ns.Recipes.ItemName(itemID) or "")
    return math.max(L.itemCol, L.icon + ns.Theme.space.xs + math.ceil(ns.Widgets.TextWidth(measure)) + 1)
end

-- An item with `more` set is a later line of the one before it (see addLines):
-- its text only, without the button, the note, the tag and the item's name.
local function fillEntryRow(row, item, index)
    local S, L = ns.Theme.space, ns.Theme.layout
    local kind = item.kind
    local segments = row:GetParent().segments
    showSegment(row, segments and segments[index])
    row.heading:SetShown(kind == "heading")
    row.text:SetShown(kind == "text")
    row.links:SetShown(kind == "links")
    row.itemButton:SetShown(kind == "item")
    local material = kind == "material"
    row.tag:SetShown(material and not item.more)
    row.matItem:SetShown(material and not item.more)
    row.where:SetShown(material)
    local missing = material and not item.enough
    row.miss:SetShown(missing)
    row.missEdge:SetShown(missing)
    if missing then placeWash(row, item) end
    row.mapButton:SetPlace(item.map, item.x, item.y, item.label)
    -- the note (and the links ending at it) stop short of a shown map button
    row.note:ClearAllPoints()
    if row.mapButton:IsShown() then
        row.note:SetPoint("RIGHT", row.mapButton, "LEFT", -S.s, 0)
    else
        row.note:SetPoint("RIGHT", row, "RIGHT", -S.s, 0)
    end
    row.note:SetText(item.note or "")
    ns.Widgets.TextColor(row.note, ns.Widgets.GradeColor(item.grade))
    ns.Widgets.TextColor(row.text, ns.Widgets.GradeColor(item.grade))
    if kind == "heading" then
        row.heading:SetText(item.text or "")
    elseif kind == "text" then
        row.text:SetText(item.text or "")
    elseif kind == "links" then
        row.links:ClearAllPoints()
        row.links:SetPoint("LEFT", row, "LEFT", S.s + (item.more and S.m or 0), 0)
        row.links:SetPoint("RIGHT", row.note, "LEFT", -S.s, 0)
        row.links:SetParts(item.parts)
    elseif kind == "item" then
        row.itemButton:SetItem(item.item)
        local room = row:GetWidth() - 3 * S.s - ns.Widgets.TextWidth(row.note)
        row.itemButton:SetMaxWidth(math.max(0, room))
    elseif material then
        row.tag:Set(item.haveText or "", item.enough)
        local column = nameColumn(row:GetParent(), item.item)
        row.matItem:SetItem(item.item)
        row.matItem:SetMaxWidth(column)
        row.where:ClearAllPoints()
        row.where:SetPoint("LEFT", row.tag, "RIGHT", S.s + column + S.s, 0)
        if row.mapButton:IsShown() then
            row.where:SetPoint("RIGHT", row.mapButton, "LEFT", -S.s, 0)
        else
            row.where:SetPoint("RIGHT", row, "RIGHT", -S.s, 0)
        end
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

local MAX_LINES = 3       -- of one row of links, or of the source of one material
local SPACER = "\1"       -- stands before the first word and takes room on the first line only

-- Add an item to `out` on as many lines as its parts need, up to MAX_LINES;
-- what is left over stays at the end of the last line and is cut there. The
-- first line is the item with everything it has; the later ones hold only
-- their part of the text. first, later: the room on the first line and on the
-- others. pieceWidth(text) is the width one piece of a W.LinkText takes.
local function addLines(out, item, first, later, pieceWidth)
    local parts, need = item.parts or {}, 0
    local spaced = { { text = SPACER } }
    for i = 1, #parts do
        need = need + pieceWidth(parts[i].text or "")
        if parts[i].text then spaced[#spaced + 1] = parts[i] end
    end
    if first <= 0 or later <= 0 or need <= first then
        out[#out + 1] = item
        return
    end
    local lines = ns.HelperView.WrapParts(spaced, later, function(text)
        return text == SPACER and later - first or pieceWidth(text)
    end)
    table.remove(lines[1], 1)
    while #lines > MAX_LINES do
        local rest = table.remove(lines)
        local last = lines[#lines]
        last[#last + 1] = { text = " " }
        for i = 1, #rest do last[#last + 1] = rest[i] end
    end
    for i = 1, #lines do
        local line = {}
        if i == 1 then
            for name, value in pairs(item) do line[name] = value end
        else   -- a material's tag and name are not shown again, but hold its column
            line.kind, line.more = item.kind, true
            line.item, line.haveText, line.enough = item.item, item.haveText, item.enough
        end
        line.parts, line.goesOn = lines[i], i < #lines
        out[#out + 1] = line
    end
end

-- The items as they are drawn: a text, a row of links that wraps or the source
-- of a material too long for one row becomes several rows, so nothing is cut
-- off. Every other item is kept as it is.
local function wrapped(list, items)
    local space, L = ns.Theme.space, ns.Theme.layout
    local width = list:GetWidth() - (L.scrollBar + space.xs)   -- of a row
    local room = width - 2 * space.s - 2
    local measure = list.measure
    local function widthOf(text)
        measure:SetText(text)
        return ns.Widgets.TextWidth(measure)
    end
    local function pieceWidth(text) return math.ceil(widthOf(text)) + 1 end
    -- the room the Show on map button and the note take on the first line
    local function beside(item)
        local button = item.map ~= nil and item.x ~= nil and item.y ~= nil
        return (button and list.button:GetWidth() + space.s or 0) + (item.note and math.ceil(widthOf(item.note)) or 0)
    end
    local out = {}
    for i = 1, #items do
        local item = items[i]
        if item.kind == "links" and item.wrap then
            addLines(out, item, room - space.s - beside(item), room - space.s - space.m, pieceWidth)
        elseif item.kind == "material" then
            list.tag:Set(item.haveText or "", item.enough)
            local column = room - L.missEdge - list.tag:GetWidth() - 2 * space.s - nameColumn(list, item.item)
            addLines(out, item, column - beside(item), column, pieceWidth)
        elseif item.kind == "text" and room > 0 then
            local lines = List.WrapText(item.text, room, widthOf)
            if #lines == 1 then
                out[#out + 1] = item
            else
                for j = 1, #lines do out[#out + 1] = { kind = "text", text = lines[j], grade = item.grade } end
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

-- The thin edge round each card of the rows in view: one frame laid over its rows, from
-- the first that is seen to the last. A card that goes on below ends at the list's edge.
local function edgeCards(list)
    local segments, used, first = list.segments or {}, 0, nil
    local shown = math.min(list:Visible(), #list.items - list.offset)
    for i = 1, shown do
        local segment = segments[list.offset + i]
        if segment and (first == nil or segment == "top") then first = i end
        local after = i < shown and segments[list.offset + i + 1]
        if segment and (not after or after == "top") then
            used = used + 1
            local card = list.cards[used]
            if not card then
                card = CreateFrame("Frame", nil, list)
                ns.Widgets.Rim(card, 8)
                list.cards[used] = card
            end
            local gap = segments[list.offset + first] == "top" and ns.Theme.layout.cardGap or 0
            card:ClearAllPoints()
            card:SetPoint("TOPLEFT", list.rows[first], "TOPLEFT", 0, -gap)
            card:SetPoint("BOTTOMRIGHT", list.rows[i], "BOTTOMRIGHT", 0, 0)
            card:Show()
            card.rim:Resize()
            first = nil
        end
    end
    for i = used + 1, #list.cards do list.cards[i]:Hide() end
end

function List.Entries(parent)
    local list = List.Create(parent, ns.Theme.rowHeight, buildEntryRow, fillEntryRow)
    -- measures text in the rows' own font; never shown
    list.measure = ns.Widgets.Text(list, "", true)
    list.measure:Hide()
    -- the same for the parts of a row that take room from its text
    list.tag, list.button = ns.Widgets.Tag(list), ns.Widgets.MapButton(list)
    list.tag:Hide()
    list.cards = {}
    local refresh = list.Refresh
    function list:Refresh()
        refresh(self)
        edgeCards(self)
    end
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
    f.header.sky = W.Sky(f.header, "dim", 260, 40)
    f.header.shape = f.header.sky.shape
    W.Rim(f.header, 10)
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
