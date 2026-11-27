local ADDON, ns = ...

-- The "You are here" strip: one line across the top of the page area with
-- the entries of Suggest.Strip (place, level, professions, quest, and what
-- the pinned recipe still needs). An entry with a page is a link, the rest
-- plain text; a thin divider separates entries. Text that does not fit is
-- cut at the right edge (the game ends a cut font string with an ellipsis),
-- never wrapped. Segments and dividers are kept and reused.
-- The window builds it (Strip.Create) and calls strip:Refresh().
local UI = ns.UI or {}
ns.UI = UI
local Strip = {}
UI.Strip = Strip

local DOT = " \194\183 "

-- One entry: a link text, and for the need entry an item button and a
-- second link text for where to get it.
local function buildSegment(strip)
    local W = ns.Widgets
    local seg = CreateFrame("Frame", nil, strip)
    seg:SetHeight(ns.Theme.layout.strip)
    seg.lead = W.LinkText(seg, nil)
    seg.item = W.ItemButton(seg, nil)
    seg.tail = W.LinkText(seg, nil)
    seg.children = { seg.lead, seg.item, seg.tail }
    return seg
end

local function fillSegment(seg, e)
    local used = { true, false, false }
    if e.key == "need" and e.item ~= nil then
        seg.lead:SetParts({ { text = "Need: " .. tostring(e.count or 1), page = e.page, id = e.id } })
        seg.item:SetItem(e.item)
        used[2] = true
        if e.source then
            local parts = { { text = DOT } }
            for _, p in ipairs(ns.Links.Parts(e.source)) do parts[#parts + 1] = p end
            seg.tail:SetParts(parts)
            used[3] = true
        end
    else
        seg.lead:SetParts({ { text = e.text or "", page = e.page, id = e.id } })
        seg.item:SetItem(nil)
    end
    seg.used = used
end

local function naturalWidth(child)
    if child.NaturalWidth then return child:NaturalWidth() end
    child:SetMaxWidth(0)   -- an item button: its full width
    return child:GetWidth()
end

-- Lay a segment's children out left to right inside width (nil: no limit);
-- returns the width used.
local function layoutSegment(seg, width)
    local x = 0
    for i, child in ipairs(seg.children) do
        if i == 2 and seg.used[2] then x = x + ns.Theme.space.xs end   -- room before the icon
        local w = 0
        if seg.used[i] then
            w = naturalWidth(child)
            if width and x + w > width then w = math.max(0, math.floor(width - x)) end
        end
        if w > 0 then
            child:ClearAllPoints()
            child:SetPoint("LEFT", seg, "LEFT", x, 0)
            if child.NaturalWidth then child:SetWidth(w) else child:SetMaxWidth(w) end
            child:Show()
            x = x + w
        else
            child:Hide()
        end
    end
    return x
end

-- A width of 0 means not laid out yet: nothing is cut, and OnSizeChanged
-- lays the strip out again.
local function layout(strip)
    local S, L = ns.Theme.space, ns.Theme.layout
    local avail = strip:GetWidth()
    local limit = avail > 0 and avail or nil
    local x = 0
    for i = 1, #strip.segments do
        local seg, div = strip.segments[i], strip.dividers[i - 1]
        if i > strip.count then
            seg:Hide()
            if div then div:Hide() end
        else
            if div then
                local room = not limit or x + 2 * S.s + L.divider < limit
                div:ClearAllPoints()
                div:SetPoint("LEFT", strip, "LEFT", x + S.s, 0)
                div:SetShown(room)
                x = x + 2 * S.s + L.divider
            end
            local left = limit and math.max(0, limit - x) or nil
            local w = left == 0 and 0 or layoutSegment(seg, left)
            seg:ClearAllPoints()
            seg:SetPoint("LEFT", strip, "LEFT", x, 0)
            seg:SetWidth(math.max(w, 1))
            seg:SetShown(w > 0)
            x = x + w
        end
    end
end

local function refresh(self)
    local entries = ns.Suggest.Strip(ns.State.Get())
    self.count = #entries
    for i = 1, #entries do
        local seg = self.segments[i]
        if not seg then
            seg = buildSegment(self)
            self.segments[i] = seg
        end
        if i > 1 and not self.dividers[i - 1] then
            local div = ns.Widgets.Fill(self, "border", "ARTWORK")
            div:SetSize(ns.Theme.layout.divider, ns.Theme.layout.line)
            div.isDivider = true
            self.dividers[i - 1] = div
        end
        fillSegment(seg, entries[i])
    end
    layout(self)
end

function Strip.Create(parent)
    local strip = CreateFrame("Frame", nil, parent)
    strip:SetHeight(ns.Theme.layout.strip)
    strip.segments, strip.dividers, strip.count = {}, {}, 0
    strip.Refresh = refresh
    strip:SetScript("OnSizeChanged", layout)
    return strip
end
