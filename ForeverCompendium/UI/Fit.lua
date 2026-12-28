local ADDON, ns = ...

-- What lets a page take any shape the window is given (owner's request, 2026-12-28: "it doesnt reform
-- the text or shorten the sides or anything in order to fit inside whatever shape I make"): rows of
-- buttons that go on in the next row, words that wrap, and an area that scrolls once it is too low.
local W = ns.Widgets
-- A page under NARROW puts beside each other what fits, the rest under it; one under LOW leaves out what a list can do without.
local Fit = { NARROW = 560, ROW = 28, LOW = 300 }
ns.Fit = Fit

-- Things side by side from (left, top) of parent, going on in the next row where the room ends. Only the
-- shown ones, unless all is set. A thing may need more room than its own width (thing.takes). Returns how
-- far down they reach, counted from top in whole rows, and where the last row ends.
function Fit.Flow(parent, things, left, top, room, gap, pitch, all)
    local x, y, any = 0, 0, false
    for _, b in ipairs(things) do
        if all or b:IsShown() then
            local wide = b.takes or b:GetWidth()
            if x > 0 and x + wide > room + .5 then x, y = 0, y + (pitch or Fit.ROW) end
            b:ClearAllPoints()
            b:SetPoint("TOPLEFT", parent, "TOPLEFT", left + x, -(top + y))
            x, any = x + wide + gap, true
        end
    end
    return any and y + (pitch or Fit.ROW) or 0, math.max(0, x - gap)
end

-- How wide they are in one row.
function Fit.Wide(things, gap)
    local x = 0
    for _, b in ipairs(things) do
        if b:IsShown() then x = x + (b.takes or b:GetWidth()) + gap end
    end
    return math.max(0, x - gap)
end

-- How many rows a text needs in that room; it is left with its whole text.
function Fit.Rows(fontString, room)
    local text = fontString:GetText() or ""
    if text == "" or room <= 0 or W.TextWidth(fontString) <= room then return 1 end
    local rows = ns.List.WrapText(text, room - 1, function(words)
        fontString:SetText(words)
        return W.TextWidth(fontString)
    end)
    fontString:SetText(text)
    return #rows
end

-- A text with a room of its own, on up to `most` rows of `pitch`. Returns how high it is.
function Fit.Text(fontString, room, pitch, most)
    fontString:SetWidth(0)
    local rows = math.min(Fit.Rows(fontString, room), most or 99)
    fontString:SetWordWrap(rows > 1)
    fontString:SetWidth(room)
    if rows > 1 then
        fontString:SetHeight(rows * pitch)
        fontString:SetJustifyV("TOP")
    else fontString:SetHeight(0) end
    return rows * pitch
end

-- An area that scrolls when what is in it is higher than it. Put things on area.body. Methods:
-- Room() is how wide the body is; Fit(high) says how high it is now, and is true when it has to scroll;
-- ToTop(). `out`: how far things may stand out over the edges while nothing scrolls (a painting does).
local WHEEL = 46
function Fit.Area(parent, out)
    local L, S = ns.Theme.layout, ns.Theme.space
    local a = CreateFrame("ScrollFrame", nil, parent)
    a.holder = CreateFrame("Frame", nil, a)
    a.holder:SetSize(1, 1)
    a:SetScrollChild(a.holder)
    a.holder:SetPoint("TOPLEFT", a, "TOPLEFT", 0, 0)
    a.body = CreateFrame("Frame", nil, a.holder)
    a.body:SetSize(1, 1)
    a.at, a.most, a.out = 0, 0, out or 0
    a.track = W.Fill(parent, "panelAlt", "BACKGROUND")
    a.thumb = W.Fill(parent, "textDim", "ARTWORK")
    for _, t in ipairs({ a.track, a.thumb }) do
        t:SetWidth(L.scrollBar)
        t:Hide()
    end

    local function move(to)
        a.at = math.max(0, math.min(a.most, to))
        a:SetVerticalScroll(a.at)
        if a.most <= 0 then return end
        local high = a:GetHeight()
        local thumb = math.max(20, high * high / (high + a.most))
        a.thumb:SetHeight(thumb)
        a.thumb:ClearAllPoints()
        a.thumb:SetPoint("TOPRIGHT", parent, "TOPRIGHT", 0, -(a.top + (high - thumb) * a.at / a.most))
    end
    -- top, bottom: what of the parent is not the area's
    function a:Place(top, bottom)
        self.top, self.bottom = top, bottom
        local o = self.most > 0 and 0 or self.out
        self:ClearAllPoints()
        self:SetPoint("TOPLEFT", parent, "TOPLEFT", -o, o - top)
        self:SetPoint("BOTTOMRIGHT", parent, "BOTTOMRIGHT", o, bottom - o)
        self.body:ClearAllPoints()
        self.body:SetPoint("TOPLEFT", self.holder, "TOPLEFT", o, -o)
    end
    function a:High() return math.max(1, parent:GetHeight() - self.top - self.bottom) end
    function a:Room(scrolls) return math.max(1, parent:GetWidth() - (scrolls and L.scrollBar + S.s or 0)) end
    function a:Fit(high)
        local room = self:High()
        self.most = high > room + .5 and high - room or 0
        local scrolls = self.most > 0
        self:Place(self.top, self.bottom)
        self.body:SetSize(self:Room(scrolls), math.max(high, 1))
        self.holder:SetSize(parent:GetWidth() + 2 * self.out, math.max(high, 1) + (scrolls and 0 or 2 * self.out))
        self.track:SetShown(scrolls)
        self.thumb:SetShown(scrolls)
        self.track:ClearAllPoints()
        self.track:SetPoint("TOPRIGHT", parent, "TOPRIGHT", 0, -self.top)
        self.track:SetPoint("BOTTOMRIGHT", parent, "BOTTOMRIGHT", 0, self.bottom)
        self:EnableMouseWheel(scrolls)
        move(self.at)
        return scrolls
    end
    function a:ToTop() move(0) end
    a:SetScript("OnMouseWheel", function(_, way) move(a.at - way * WHEEL) end)
    a:EnableMouseWheel(false)
    a:Place(0, 0)
    return a
end

-- Lay a page out again while its window is being shaped, but not for every pixel.
local PAUSE = .06
local function clock() return GetTime and GetTime() or 0 end
function Fit.Live(frame, arrange)
    local last, waiting = -1, false
    local function run()
        waiting = false
        last = clock()
        if frame:IsVisible() then ns.Guarded("page layout", arrange, frame) end
    end
    frame:SetScript("OnSizeChanged", function()
        if not frame:IsVisible() or waiting then return end
        if not ns.UI.sizing or clock() - last >= PAUSE then return run() end
        waiting = true
        C_Timer.After(PAUSE, run)
    end)
end
