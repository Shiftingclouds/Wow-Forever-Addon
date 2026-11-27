local ADDON, ns = ...

-- The suggested row under the strip: up to three chips from Suggest.For,
-- each opening its page. A chip that does not fit the row's width is left
-- out rather than drawn over the edge. Chips are kept and reused.
-- The window builds it (SuggestRow.Create) and calls row:Refresh().
local UI = ns.UI or {}
ns.UI = UI
local SuggestRow = {}
UI.SuggestRow = SuggestRow

local function openChip(chip)
    if chip.page then ns.UI.Open(chip.page, chip.id) end
end

local function layout(row)
    local gap = ns.Theme.space.s
    local avail = row:GetWidth()
    local x = 0
    for i = 1, #row.chips do
        local chip = row.chips[i]
        if i > row.count then
            chip:Hide()
        else
            chip:ClearAllPoints()
            chip:SetPoint("LEFT", row, "LEFT", x, 0)
            chip:SetShown(avail <= 0 or x + chip:GetWidth() <= avail)
            x = x + chip:GetWidth() + gap
        end
    end
end

local function refresh(self)
    local list = ns.Suggest.For(ns.State.Get())
    self.count = #list
    for i = 1, #list do
        local chip = self.chips[i]
        if not chip then
            chip = ns.Widgets.Chip(self, "", openChip)
            self.chips[i] = chip
        end
        chip.page, chip.id = list[i].page, list[i].id
        chip:SetLabel(list[i].title)
    end
    layout(self)
end

function SuggestRow.Create(parent)
    local row = CreateFrame("Frame", nil, parent)
    row:SetHeight(ns.Theme.layout.button)
    row.chips, row.count = {}, 0
    row.Refresh = refresh
    row:SetScript("OnSizeChanged", layout)
    return row
end
