local ADDON, ns = ...

-- The strip along the bottom of the window: where you are, your level, your
-- professions, and what the pinned recipe still needs (the entries of
-- Suggest.Strip). Each has a picture, a name in its own colour and a number, and
-- opens its page. They share the width evenly. When there is too little of it the
-- place loses its subzone first; then the least important entries stay away.
-- Segments are kept and reused. The window builds it (Strip.Create) and calls
-- strip:Refresh().
local UI = ns.UI or {}
ns.UI = UI
local Strip = {}
UI.Strip = Strip

local GAP, LEAST = 7, 14        -- between picture, name and number; between two entries
local PROFESSIONS = { "hueMint", "hueLilac" }
local HUES = { place = "huePlace", level = "hueLevel", need = "missName", ready = "starHave", quest = "textDim" }
local LEAVE_FIRST = { quest = 1, need = 2, ready = 2, prof = 3 }     -- the others always stay

local function buildSegment(strip)
    local W, L = ns.Widgets, ns.Theme.layout
    local seg = CreateFrame("Button", nil, strip)
    seg:SetHeight(L.strip)
    seg:RegisterForClicks("LeftButtonUp", "RightButtonUp")
    seg.icon = W.GlowIcon(seg, L.strip)
    seg.icon:SetPoint("LEFT", seg, "LEFT", 0, 0)
    seg.star = W.Star(seg, L.mini)
    seg.star:SetPoint("LEFT", seg, "LEFT", 0, 0)
    seg.name = W.Label(seg, "", "story", "stripName", "text")
    seg.name:SetWordWrap(false)
    seg.number = W.Label(seg, "", "calmStrong", "popItem", "white")
    seg.number:SetWordWrap(false)
    seg:SetScript("OnEnter", function(self)
        W.TextColor(self.name, "white")
        if self.itemID then UI.HoverCard.Show(self, self.itemID) end
    end)
    seg:SetScript("OnLeave", function(self)
        W.TextColor(self.name, self.hue)
        if self.itemID then UI.HoverCard.Hide() end
    end)
    seg:SetScript("OnClick", function(self, button)
        if not self.page then return end
        if button == "RightButton" then
            UI.ShowWowhead(self.page, self.id)
        elseif not (self.itemID and UI.ShiftLink(self.itemID)) then
            UI.Open(self.page, self.id)
        end
    end)
    seg.icon:Follow(seg)
    return seg
end

local function fillSegment(seg, e, hue)
    local W = ns.Widgets
    seg.entry, seg.page, seg.id, seg.itemID, seg.hue = e, e.page, e.id, e.item, hue
    seg:EnableMouse(e.page ~= nil)
    seg.icon:SetShown(e.key ~= "level")
    seg.star:SetShown(e.key == "level")
    if e.key == "level" then
        seg.star:Set(hue)
    elseif e.item then
        seg.icon:SetItem(e.item)
    else
        seg.icon:SetPainted(e.art or W.ProfessionArt(e.id))
    end
    W.TextColor(seg.name, hue)
    seg.number:SetText(e.number and tostring(e.number) or "")
    seg.number:SetShown(e.number ~= nil)
end

-- The width of a segment with this name.
local function measure(seg, name)
    local W, L = ns.Widgets, ns.Theme.layout
    seg.name:SetWidth(0)
    seg.name:SetText(name)
    seg.lead = (seg.entry.key == "level" and L.mini or L.strip) + GAP
    seg.words = math.ceil(W.TextWidth(seg.name)) + 1
    seg.tail = seg.entry.number and GAP + math.ceil(W.TextWidth(seg.number)) + 1 or 0
    return seg.lead + seg.words + seg.tail
end

-- A width of 0 means not laid out yet: OnSizeChanged lays the strip out again.
local function layout(strip)
    local avail = strip:GetWidth()
    if avail <= 0 then return end
    local shown, total = {}, 0
    for i = 1, #strip.segments do
        local seg = strip.segments[i]
        if i <= strip.count then
            seg.wide = measure(seg, seg.entry.name)
            shown[#shown + 1] = seg
            total = total + seg.wide
        else
            seg:Hide()
        end
    end
    local function fits() return total + #shown * LEAST <= avail end
    for _, seg in ipairs(shown) do
        if not fits() and seg.entry.short then
            total = total - seg.wide
            seg.wide = measure(seg, seg.entry.short)
            total = total + seg.wide
        end
    end
    while not fits() do
        local last, first
        for i, seg in ipairs(shown) do
            local order = LEAVE_FIRST[seg.entry.key]
            if order and (not first or order <= first) then last, first = i, order end
        end
        if not last then break end
        total = total - shown[last].wide
        shown[last]:Hide()
        table.remove(shown, last)
    end
    if not fits() and shown[1] then                      -- only a very long place is left: it is cut
        local over = total + #shown * LEAST - avail
        shown[1].words = math.max(1, shown[1].words - over)
        shown[1].wide = shown[1].lead + shown[1].words
        shown[1].name:SetWidth(shown[1].words)
        total = total - over
    end
    local gap = (avail - total) / math.max(#shown, 1)
    local x = gap / 2
    for _, seg in ipairs(shown) do
        seg.name:ClearAllPoints()
        seg.name:SetPoint("LEFT", seg, "LEFT", seg.lead, 0)
        seg.number:ClearAllPoints()
        seg.number:SetPoint("LEFT", seg, "LEFT", seg.lead + seg.words + GAP, 0)
        seg:ClearAllPoints()
        seg:SetPoint("LEFT", strip, "LEFT", x, 0)
        seg:SetWidth(seg.wide)
        seg:Show()
        x = x + seg.wide + gap
    end
end

local function refresh(self)
    local entries = ns.Suggest.Strip(ns.State.Get())
    self.count = #entries
    local professions = 0
    for i, e in ipairs(entries) do
        local seg = self.segments[i]
        if not seg then
            seg = buildSegment(self)
            self.segments[i] = seg
        end
        local hue = HUES[e.key]
        if e.key == "prof" then
            hue = PROFESSIONS[professions % #PROFESSIONS + 1]
            professions = professions + 1
        end
        fillSegment(seg, e, hue or "text")
    end
    layout(self)
end

function Strip.Create(parent)
    local strip = CreateFrame("Frame", nil, parent)
    strip:SetHeight(ns.Theme.layout.strip)
    strip.segments, strip.count = {}, 0
    strip.Refresh = refresh
    strip:SetScript("OnSizeChanged", layout)
    return strip
end
