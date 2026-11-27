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
    return math.max(0, #self.items - self:Visible())
end

function Proto:SetItems(items)
    self.items = items or {}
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
    for i = 1, count do
        local index = self.offset + i
        local item, row = self.items[index], self.rows[i]
        if item then
            if not row then
                row = self.buildRow(self)
                row:SetHeight(rh)
                row:SetPoint("TOPLEFT", self, "TOPLEFT", 0, -(i - 1) * rh)
                row:SetPoint("TOPRIGHT", self, "TOPRIGHT", -inset, -(i - 1) * rh)
                self.rows[i] = row
            end
            self.fillRow(row, item, index)
            row:Show()
        elseif row then
            row:Hide()
        end
    end
    for i = count + 1, #self.rows do self.rows[i]:Hide() end

    local total = #self.items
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
function List.Create(parent, rowHeight, buildRow, fillRow)
    local list = CreateFrame("Frame", nil, parent)
    for name, fn in pairs(Proto) do list[name] = fn end
    list.rowHeight, list.buildRow, list.fillRow = rowHeight, buildRow, fillRow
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
    row:RegisterForClicks("LeftButtonUp")
    row.hover = W.Fill(row, "panelAlt", "BACKGROUND")
    row.hover:SetAllPoints(row)
    row.hover:Hide()
    row.note = W.Text(row, "", true)
    W.Font(row.note, "body", "small")
    row.note:SetPoint("RIGHT", row, "RIGHT", -space.s, 0)
    row.label = W.Text(row, "")
    row.label:SetPoint("LEFT", row, "LEFT", space.s, 0)
    row.label:SetPoint("RIGHT", row.note, "LEFT", -space.s, 0)
    row:SetScript("OnEnter", function(self) self.hover:Show() end)
    row:SetScript("OnLeave", function(self) self.hover:Hide() end)
    row:SetScript("OnClick", function(self)
        local item = self.item
        if item and item.page then ns.UI.Open(item.page, item.id) end
    end)
    return row
end

local function fillLinkRow(row, item)
    row.item = item
    row.label:SetText(item.text or "")
    row.note:SetText(item.note or "")
end

function List.Links(parent)
    return List.Create(parent, ns.Theme.rowHeight, buildLinkRow, fillLinkRow)
end
