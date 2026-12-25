local ADDON, ns = ...

-- The window: title bar with search, left navigation (the data source under
-- it), page header (back, title, favourite), the page area, and a status bar
-- along the bottom with the "You are here" strip and the Wowhead button.
-- Pages register with UI.RegisterPage and are built the first time they are
-- shown.
local UI = ns.UI or {}
ns.UI = UI

local DATA_ADDON = "ForeverCompendium_Data"
local MISSING_TEXT = "The data addon (ForeverCompendium_Data) is not installed or is turned off. "
    .. "Enable it in the AddOns list and reload."
local NOT_BUILT_TEXT = "This page is not built yet."
local BROKEN_TEXT = "This page could not be shown."
local SEARCH_DELAY = 0.2
UI.SEARCH_DELAY = SEARCH_DELAY   -- pages with a filter box throttle the same way
local MIN_SCALE, MAX_SCALE = 0.5, 2
local NAV = {
    { label = "Suggested", page = "home" },
    { label = "Crafting", page = "crafting" },
    { label = "Professions", page = "professions" },
    { label = "Dungeons", page = "dungeons" },
    { label = "Farms & gold", page = "farms" },
    { label = "Favourites", page = "favourites" },
    { label = "Recent", page = "recent" },
    { label = "Settings", page = "settings" },
}

BINDING_HEADER_FOREVERCOMPENDIUM = "Forever Compendium"
BINDING_NAME_FOREVERCOMPENDIUM_TOGGLE = "Open or close the Compendium"

local pages, pageFrames = {}, {}
local frame, content, currentURL

-- name -> { title = fn(id), build = fn(parent) -> frame, show = fn(frame, id),
--           wowhead = fn(id) -> url|nil, favourite = false, recent = false }
function UI.RegisterPage(name, def)
    pages[name] = def
end

function UI.PageFrame(name)
    return pageFrames[name]
end

function UI.Current()
    return ns.Nav.Current()
end

local function labelFor(page)
    for _, entry in ipairs(NAV) do
        if entry.page == page then return entry.label end
    end
    return page
end

-- What to call a page entry in lists such as Recent.
function UI.EntryName(page, id)
    local def = pages[page]
    if def and def.title then
        local ok, text = pcall(def.title, id)
        if ok and type(text) == "string" then return text end
    end
    if id == nil then return labelFor(page) end
    return labelFor(page) .. " " .. tostring(id)
end

-- Keep a TOPLEFT position (x, y from the screen's bottom left) on a sw x sh screen.
function UI.ClampPosition(x, y, w, h, sw, sh)
    x = math.min(math.max(x, 0), math.max(sw - w, 0))
    y = math.max(math.min(y, sh), math.min(h, sh))
    return x, y
end

local function savedWindow()
    local db = ns.DB()
    if type(db.window) ~= "table" then db.window = {} end
    return db.window
end

-- The window is never smaller than the size it was designed at, and never
-- bigger than the screen.
local function clampSize(w, h)
    local T = ns.Theme
    local scale = math.min(math.max(tonumber(savedWindow().scale) or 1, MIN_SCALE), MAX_SCALE)
    local maxW = math.max(T.window.width, UIParent:GetWidth() / scale)
    local maxH = math.max(T.window.height, UIParent:GetHeight() / scale)
    w = math.min(math.max(tonumber(w) or T.window.width, T.window.width), maxW)
    h = math.min(math.max(tonumber(h) or T.window.height, T.window.height), maxH)
    return math.floor(w + 0.5), math.floor(h + 0.5)
end

local function restorePosition()
    local saved = savedWindow()
    local scale = tonumber(saved.scale)
    if scale then frame:SetScale(math.min(math.max(scale, MIN_SCALE), MAX_SCALE)) end
    frame:SetSize(clampSize(saved.w, saved.h))
    frame:ClearAllPoints()
    local x, y = tonumber(saved.x), tonumber(saved.y)
    if x and y then
        local s = frame:GetScale()
        x, y = UI.ClampPosition(x, y, frame:GetWidth(), frame:GetHeight(),
            UIParent:GetWidth() / s, UIParent:GetHeight() / s)
        frame:SetPoint("TOPLEFT", UIParent, "BOTTOMLEFT", x, y)
    else
        frame:SetPoint("CENTER", UIParent, "CENTER", 0, 0)
    end
end

local function savePosition()
    local saved = savedWindow()
    saved.x, saved.y, saved.scale = frame:GetLeft(), frame:GetTop(), frame:GetScale()
end

-- Size ------------------------------------------------------------------------

-- The size setting (1 is 100%). The window, what pops out of it (the hover card,
-- the address box) and the profession helper follow it; the dungeon guide keeps
-- its own size, so it stays where it was put.
local scaled = setmetatable({}, { __mode = "k" })

function UI.Scale()
    local scale = tonumber(savedWindow().scale) or 1
    return math.min(math.max(scale, MIN_SCALE), MAX_SCALE)
end

function UI.ScaleWith(other)
    scaled[other] = true
    other:SetScale(UI.Scale())
end

-- Change the size; the window's top left corner stays where it is on screen.
function UI.SetScale(scale)
    scale = math.min(math.max(tonumber(scale) or 1, MIN_SCALE), MAX_SCALE)
    local saved = savedWindow()
    local old = UI.Scale()
    -- a window that was never dragged hangs from its middle: note where its
    -- corner is before it grows
    if frame and not (tonumber(saved.x) and tonumber(saved.y)) then savePosition() end
    local x, y = tonumber(saved.x), tonumber(saved.y)
    if x and y then saved.x, saved.y = x * old / scale, y * old / scale end
    saved.scale = scale
    if frame then restorePosition() end
    for other in pairs(scaled) do other:SetScale(scale) end
    if UI.Helper then UI.Helper.Refresh() end    -- it finds its place beside the game's window again
end

-- Make the window w by h (kept between its first size and the screen's),
-- remember it, and lay the open page out again for the new room.
function UI.SetWindowSize(w, h)
    local saved = savedWindow()
    saved.w, saved.h = clampSize(w, h)
    if not frame then return end
    restorePosition()
    UI.Refresh()
end

-- Forget where the window was dragged, how big it was made and its size
-- setting: back to the middle of the screen at its first size and 100%.
function UI.ResetPosition()
    UI.SetScale(1)
    local saved = savedWindow()
    saved.x, saved.y, saved.w, saved.h = nil, nil, nil, nil
    if frame then
        restorePosition()
        UI.Refresh()
    end
end

-- Data ------------------------------------------------------------------------

-- Load the data addon if it is not loaded yet (the window and the profession
-- helper both use this); true when the data is there.
local function loadData()
    if ns.Data then return true end
    if C_AddOns and C_AddOns.LoadAddOn then pcall(C_AddOns.LoadAddOn, DATA_ADDON) end
    if FCData then
        ns.Data = FCData
        if ns.State then ns.State.Refresh() end
    end
    return ns.Data ~= nil
end
UI.EnsureData = loadData

local function dataMissing()
    return ns.Recipes.Status() == "missing"
end

-- Showing pages ----------------------------------------------------------------

local function showMessage(text)
    UI.message:SetText(text)
    UI.message:Show()
end

local function setChrome(usable)
    UI.nav:SetShown(usable)
    UI.searchBox:SetShown(usable)
    UI.backButton:SetShown(usable and ns.Nav.CanGoBack())
end

local function updateStar(page, id)
    local on = ns.Nav.IsFavourite(page, id)
    UI.starButton:SetLabel(on and "Favourited" or "Favourite")
    UI.starButton:MarkSelected(on)
end

local function showPage(def, page, id, opened)
    local f = pageFrames[page]
    if not f then
        f = def.build(content)
        f:ClearAllPoints()
        f:SetAllPoints(content)
        pageFrames[page] = f
    end
    UI.title:SetText(def.title and def.title(id) or labelFor(page))
    f:Show()
    def.show(f, id, opened)
    if id ~= nil and def.favourite ~= false then
        updateStar(page, id)
        UI.starButton:Show()
    end
    -- the page's own address, else the one its kind of thing has
    local url = (def.wowhead and def.wowhead(id)) or UI.WowheadFor(page, id)
    if url then
        currentURL = url
        UI.wowheadButton:Show()
    end
end

local function renderPage(page, id, opened)
    -- Keep focus, scroll position and hovered controls through a bag update.
    for name, f in pairs(pageFrames) do
        if name ~= page or dataMissing() then f:Hide() end
    end
    UI.message:Hide()
    UI.starButton:Hide()
    UI.wowheadButton:Hide()
    currentURL = nil
    UI.footer:SetText(ns.Recipes.Footer())
    if dataMissing() then
        setChrome(false)
        UI.title:SetText("Forever Compendium")
        showMessage(MISSING_TEXT)
        return
    end
    setChrome(true)
    local parent = ({ profession = "professions", recipe = "crafting", dungeon = "dungeons" })[page]
    for _, b in ipairs(UI.navButtons) do b:MarkSelected(b.page == (parent or page)) end
    local def = pages[page]
    if not def then
        UI.title:SetText(labelFor(page))
        showMessage(NOT_BUILT_TEXT)
        return
    end
    local ok, err = pcall(showPage, def, page, id, opened)
    UI.title:ClearAllPoints()
    if UI.backButton:IsShown() then
        UI.title:SetPoint("LEFT", UI.backButton, "RIGHT", ns.Theme.space.m, 0)
    else
        UI.title:SetPoint("LEFT", UI.header, "LEFT", 0, 0)
    end
    if UI.starButton:IsShown() then
        UI.title:SetPoint("RIGHT", UI.starButton, "LEFT", -ns.Theme.space.m, 0)
    else
        UI.title:SetPoint("RIGHT", UI.header, "RIGHT", 0, 0)
    end
    if not ok then
        if pageFrames[page] then pageFrames[page]:Hide() end
        showMessage(BROKEN_TEXT)
        ns.ReportOnce("page " .. tostring(page) .. "|" .. tostring(err),
            "Forever Compendium: error showing the " .. tostring(page) .. " page: " .. tostring(err))
    end
end

-- The hover card goes with the page, unless the page was only refreshed and
-- the mouse is still on the same item: then it is shown again with new counts.
local function render(page, id, opened)
    local card = UI.HoverCard
    local owner = card.Owner()
    local item = owner and owner.itemID
    card.Hide()
    renderPage(page, id, opened)
    if owner and owner:IsVisible() and owner.itemID == item and owner:IsMouseOver() then
        card.Show(owner, item)
    end
end

-- Search -----------------------------------------------------------------------

local TOO_SHORT = "Type at least two letters to search."
local queuedText, searchQueued
local searchTicket = 0   -- a queued search runs only if no newer one replaced it

local function runSearch(text)
    text = (text or ""):match("^%s*(.-)%s*$")
    if not ns.Search.Enough(text) or dataMissing() then return end
    if ns.Nav.Current() == "search" then
        ns.Nav.Replace("search", text)
    else
        ns.Nav.Push("search", text, true)
    end
    render("search", text)
end

-- Search.Find scans every name: run it at most once per SEARCH_DELAY while typing.
local function queueSearch(text)
    queuedText = text
    if searchQueued then return end
    searchQueued = true
    local ticket = searchTicket
    C_Timer.After(SEARCH_DELAY, function()
        if ticket ~= searchTicket then return end
        searchQueued = false
        runSearch(queuedText)
    end)
end

-- Drop the queued search (Enter runs the search at once).
local function cancelQueuedSearch()
    searchTicket = searchTicket + 1
    searchQueued = false
end

-- Building -----------------------------------------------------------------------

local function buildSearchBox(parent)
    local T, W = ns.Theme, ns.Widgets
    local box = CreateFrame("EditBox", "ForeverCompendiumSearchBox", parent)
    box.shape = W.Rounded(box, "tag", "well", "border")
    box:SetSize(T.layout.search + 56, T.layout.button + 2)
    W.Font(box, "body", "body")
    W.TextColor(box, "text")
    box:SetAutoFocus(false)
    box:SetMaxLetters(60)
    W.SearchField(box, "Search items, recipes, places...", function()
        cancelQueuedSearch()
        box:SetText("")
        if ns.Nav.Current() == "search" then UI.Back() end
        box:SetFocus()
    end)
    box:SetScript("OnEscapePressed", function(self) self:ClearFocus() end)
    box:SetScript("OnEnterPressed", function(self)
        self:ClearFocus()
        cancelQueuedSearch()
        runSearch(self:GetText())
        if self:GetText() ~= "" and not ns.Search.Enough(self:GetText()) then UI.Notice(TOO_SHORT, "warn") end
    end)
    -- the first search needs the list of all names: build it on the click into
    -- the box, not on the first letters typed
    box:HookScript("OnEditFocusGained", function() ns.Search.Prepare() end)
    box:SetScript("OnTextChanged", function(self, userInput)
        self:UpdateField()
        if not userInput then return end
        if not ns.Search.Enough(self:GetText()) then
            cancelQueuedSearch()
            if ns.Nav.Current() == "search" then UI.Back() end
        else
            queueSearch(self:GetText())
        end
    end)
    return box
end

local function build()
    local T, W = ns.Theme, ns.Widgets
    local L, S = T.layout, T.space
    W.UseSavedTheme()

    frame = CreateFrame("Frame", "ForeverCompendiumFrame", UIParent)
    frame.shape = W.Rounded(frame, "window", "bg")   -- solid black inside the metal rim
    frame:SetSize(T.window.width, T.window.height)
    -- the corner grip resizes it; the game keeps it inside these bounds while dragging
    frame:SetResizable(true)
    if frame.SetResizeBounds then
        frame:SetResizeBounds(T.window.width, T.window.height, UIParent:GetWidth(), UIParent:GetHeight())
    end
    frame:SetFrameStrata("HIGH")
    frame:SetToplevel(true)
    frame:SetClampedToScreen(true)
    frame:SetMovable(true)
    frame:SetDontSavePosition(true)
    frame:EnableMouse(true)
    frame:Hide()
    tinsert(UISpecialFrames, "ForeverCompendiumFrame")
    restorePosition()
    UI.frame = frame

    -- title bar: drag to move; search box and close button on the right.
    -- Nothing is drawn across it; a bright hairline runs under it.
    local bar = CreateFrame("Frame", nil, frame)
    bar:SetPoint("TOPLEFT", frame, "TOPLEFT", 0, 0)
    bar:SetPoint("TOPRIGHT", frame, "TOPRIGHT", 0, 0)
    bar:SetHeight(L.titleBar)
    bar:EnableMouse(true)
    bar:RegisterForDrag("LeftButton")
    bar:SetScript("OnDragStart", function() frame:StartMoving() end)
    bar:SetScript("OnDragStop", function()
        frame:StopMovingOrSizing()
        savePosition()
    end)
    UI.titleBar = bar
    bar.hairline = bar:CreateTexture(nil, "ARTWORK")
    bar.hairline:SetPoint("BOTTOMLEFT", bar, "BOTTOMLEFT", L.border, 0)
    bar.hairline:SetPoint("BOTTOMRIGHT", bar, "BOTTOMRIGHT", -L.border, 0)
    bar.hairline:SetHeight(L.border)
    if bar.hairline:SetTexture(T.texture.hairline) == false then
        bar.hairline:SetTexture(T.texture.flat)
        W.VertexColor(bar.hairline, "border")
    else
        W.VertexColor(bar.hairline, "hairline")
    end
    bar.emblem = W.Symbol(bar, "book", 26, "accent")
    bar.emblem:SetPoint("LEFT", bar, "LEFT", S.m, 0)
    local name = W.Heading(bar, "FOREVER COMPENDIUM")
    name:SetPoint("LEFT", bar.emblem, "RIGHT", S.s, 0)
    UI.name = name
    local close = W.Button(bar, "Close", function() frame:Hide() end)
    close:SetPoint("RIGHT", bar, "RIGHT", -S.s, 0)
    UI.closeButton = close
    UI.searchBox = buildSearchBox(bar)
    UI.searchBox:SetPoint("RIGHT", close, "LEFT", -S.s, 0)

    -- left navigation: no fill, a thin divider on its right
    local nav = CreateFrame("Frame", nil, frame)
    nav:SetPoint("TOPLEFT", bar, "BOTTOMLEFT", 0, 0)
    nav:SetPoint("BOTTOMLEFT", frame, "BOTTOMLEFT", 0, 0)
    nav:SetWidth(L.nav)
    nav.divider = W.Fill(nav, "border", "ARTWORK")
    nav.divider:SetPoint("TOPRIGHT", nav, "TOPRIGHT", 0, 0)
    nav.divider:SetPoint("BOTTOMRIGHT", nav, "BOTTOMRIGHT", 0, L.border)
    nav.divider:SetWidth(L.border)
    UI.nav = nav
    UI.navButtons = {}
    local navY = S.l
    for i, entry in ipairs(NAV) do
        local group = entry.page == "home" and "EXPLORE" or entry.page == "favourites" and "LIBRARY"
        if group then
            if i > 1 then navY = navY + S.l end
            local caption = W.Caption(nav, group)
            caption:SetPoint("TOPLEFT", nav, "TOPLEFT", S.l, -navY)
            navY = navY + L.line + S.xs
        elseif entry.page == "settings" then
            navY = navY + S.s
            local divider = W.Fill(nav, "border")
            divider:SetPoint("TOPLEFT", nav, "TOPLEFT", S.l, -navY)
            divider:SetPoint("TOPRIGHT", nav, "TOPRIGHT", -S.l, -navY)
            divider:SetHeight(1)
            navY = navY + S.m
        end
        local b = W.NavButton(nav, entry.label, function() UI.Open(entry.page) end)
        b.page = entry.page
        -- full nav width (wider if the text needs it); text on the left, one anchor only
        b.minWidth = L.nav - 2 * S.s
        b:SetHeight(L.navButton + S.xs)
        b.symbol = W.Symbol(b, entry.page, 25)
        b.symbol:SetPoint("LEFT", b, "LEFT", 6, 0)
        b.indicator = W.Fill(b, "accent", "ARTWORK")
        b.indicator:SetSize(2, L.line)
        b.indicator:SetPoint("LEFT", b, "LEFT", 0, 0)
        b.label:ClearAllPoints()
        b.label:SetPoint("LEFT", b.symbol, "RIGHT", S.s, 0)
        W.Font(b.label, "strong", "body")
        b.label:SetJustifyH("LEFT")
        b:SetLabel(entry.label)
        b:SetPoint("TOPLEFT", nav, "TOPLEFT", S.s, -navY)
        navY = navY + b:GetHeight() + S.xs / 2
        UI.navButtons[i] = b
    end
    -- where the data comes from and which game build it was made for
    UI.footer = W.Text(nav, "", true)
    W.Font(UI.footer, "body", "small")
    UI.footer:SetPoint("BOTTOMLEFT", nav, "BOTTOMLEFT", S.s + S.xs, S.m)
    UI.footer:SetPoint("BOTTOMRIGHT", nav, "BOTTOMRIGHT", -S.s, S.m)
    UI.footer:SetWordWrap(true)
    UI.footer:SetJustifyV("BOTTOM")
    -- how to reach Wowhead from anything on a page
    UI.wowheadHint = W.Text(nav, "Right-click any name for its Wowhead page.", true)
    W.Font(UI.wowheadHint, "body", "small")
    UI.wowheadHint:SetPoint("BOTTOMLEFT", UI.footer, "TOPLEFT", 0, S.m)
    UI.wowheadHint:SetPoint("BOTTOMRIGHT", UI.footer, "TOPRIGHT", 0, S.m)
    UI.wowheadHint:SetWordWrap(true)
    UI.wowheadHint:SetJustifyV("BOTTOM")

    -- page header: back, title, favourite
    local header = CreateFrame("Frame", nil, frame)
    header:SetPoint("TOPLEFT", nav, "TOPRIGHT", S.m, -S.s)
    header:SetPoint("TOPRIGHT", bar, "BOTTOMRIGHT", -S.m, -S.s)
    header:SetHeight(L.header)
    UI.header = header
    UI.backButton = W.Button(header, "Back", function() UI.Back() end)
    UI.backButton:SetPoint("LEFT", header, "LEFT", 0, 0)
    UI.starButton = W.Chip(header, "Favourite", function()
        local page, id = ns.Nav.Current()
        if page == nil or id == nil then return end
        ns.Nav.ToggleFavourite(page, id)
        updateStar(page, id)
    end)
    UI.starButton:SetPoint("RIGHT", header, "RIGHT", 0, 0)
    UI.title = W.Heading(header, "")
    UI.title:SetWordWrap(false)
    W.Font(UI.title, "heading", "title")
    UI.title:SetPoint("LEFT", UI.backButton, "RIGHT", S.m, 0)
    UI.title:SetPoint("RIGHT", UI.starButton, "LEFT", -S.m, 0)

    -- status bar along the bottom: the "You are here" strip, and the Wowhead
    -- button when the page has an address
    local status = CreateFrame("Frame", nil, frame)
    status:SetPoint("BOTTOMLEFT", nav, "BOTTOMRIGHT", S.m, S.xs)
    status:SetPoint("BOTTOMRIGHT", frame, "BOTTOMRIGHT", -S.m, S.xs)
    status:SetHeight(L.footer)
    status.divider = W.Fill(status, "border", "ARTWORK")
    status.divider:SetPoint("TOPLEFT", status, "TOPLEFT", -S.m, 0)
    status.divider:SetPoint("TOPRIGHT", status, "TOPRIGHT", S.m - L.border, 0)
    status.divider:SetHeight(L.border)
    UI.statusBar = status
    UI.wowheadButton = W.Button(status, "Wowhead", function()
        if currentURL then UI.GiveAddress(currentURL) end
    end)
    UI.wowheadButton:SetPoint("RIGHT", status, "RIGHT", -S.s, 0)   -- clear of the corner grip
    UI.strip = UI.Strip.Create(status)
    UI.strip:SetPoint("LEFT", status, "LEFT", 0, 0)
    UI.strip:SetPoint("RIGHT", UI.wowheadButton, "LEFT", -S.s, 0)

    -- page area: right under the title, down to the status bar
    content = CreateFrame("Frame", nil, frame)
    content:SetPoint("TOPLEFT", header, "BOTTOMLEFT", 0, -S.xs)
    content:SetPoint("TOPRIGHT", header, "BOTTOMRIGHT", 0, -S.xs)
    content:SetPoint("BOTTOM", status, "TOP", 0, S.s)
    UI.content = content
    UI.message = W.Text(content, "")
    UI.message:SetPoint("TOPLEFT", content, "TOPLEFT", 0, 0)
    UI.message:SetPoint("TOPRIGHT", content, "TOPRIGHT", 0, 0)
    UI.message:SetWordWrap(true)
    UI.message:Hide()

    -- the grip in the bottom right corner: drag it to resize the window
    local grip = CreateFrame("Frame", nil, frame)
    grip:SetSize(L.grip, L.grip)
    grip:SetPoint("BOTTOMRIGHT", frame, "BOTTOMRIGHT", -S.xs, S.xs)   -- inside the rounded corner
    grip:SetFrameLevel(frame:GetFrameLevel() + 20)
    grip:EnableMouse(true)
    grip.lines = {}
    for i = 1, 3 do
        local line = grip:CreateLine(nil, "OVERLAY")
        local d = i * L.grip / 4
        line:SetStartPoint("BOTTOMRIGHT", grip, -d, 2)
        line:SetEndPoint("BOTTOMRIGHT", grip, -2, d)
        line:SetThickness(1)
        W.LineColor(line, "textDim")
        grip.lines[i] = line
    end
    grip:SetScript("OnEnter", function(self)
        for _, line in ipairs(self.lines) do W.LineColor(line, "text") end
    end)
    grip:SetScript("OnLeave", function(self)
        for _, line in ipairs(self.lines) do W.LineColor(line, "textDim") end
    end)
    grip:SetScript("OnMouseDown", function(_, button)
        if button ~= "LeftButton" then return end
        UI.sizing = true
        frame:StartSizing("BOTTOMRIGHT")
    end)
    grip:SetScript("OnMouseUp", function()
        frame:StopMovingOrSizing()
        UI.sizing = false
        local w, h = frame:GetWidth(), frame:GetHeight()
        savePosition()
        UI.SetWindowSize(w, h)
    end)
    UI.sizeGrip = grip

    frame:SetScript("OnHide", function()
        cancelQueuedSearch()
        ns.Widgets.ReleaseKeyboard()
        UI.HoverCard.Hide()
    end)
    if ns.Nav.Current() == nil then ns.Nav.Push("home") end
end

-- Draw the strip from the character's state; hidden while the data addon is
-- missing. (Suggestions are the cards of the Suggested page.)
local function drawAwareness()
    local usable = not dataMissing()
    UI.strip:SetShown(usable)
    if not usable then return end
    local ok, err = pcall(UI.strip.Refresh, UI.strip)
    if not ok then
        ns.ReportOnce("awareness|" .. tostring(err),
            "Forever Compendium: error drawing the strip: " .. tostring(err))
    end
end

-- Build on first use, load the data addon if it is not loaded, show the
-- window; the strip is drawn when it opens.
local function ensureWindow()
    if not frame then build() end
    loadData()
    local opening = not frame:IsShown()
    frame:Show()
    if opening then drawAwareness() end
end

local HINT = "Right-click any name for its Wowhead page."
local NOTICE_SECONDS = 4
local noticeTicket = 0

-- Say something short where the Wowhead hint is, for a few seconds, in a
-- theme colour ("good" unless another is named). The profession helper is used
-- with the window closed: chat then answers the click instead.
function UI.Notice(text, colorName)
    if not (UI.wowheadHint and UI.wowheadHint:IsVisible()) then
        ns.Print(text)
        return
    end
    noticeTicket = noticeTicket + 1
    local mine = noticeTicket
    UI.wowheadHint:SetText(text)
    ns.Widgets.TextColor(UI.wowheadHint, colorName or "good")
    C_Timer.After(NOTICE_SECONDS, function()
        if mine ~= noticeTicket then return end
        UI.wowheadHint:SetText(HINT)
        ns.Widgets.TextColor(UI.wowheadHint, "textDim")
    end)
end

-- Public -------------------------------------------------------------------------

-- Read the character again before a page is drawn: walking from one end of a
-- zone to the other is no game event, and directions start from where they
-- stand now. The page shown until now is about to go, so only the strip follows.
local reading, changed = false, false
local function readCharacter()
    reading, changed = true, false
    ns.Guarded("state refresh", ns.State.Refresh)
    reading = false
    if changed then drawAwareness() end
end

function UI.Open(page, id)
    cancelQueuedSearch()
    ensureWindow()
    readCharacter()
    ns.Widgets.ReleaseKeyboard()
    if not dataMissing() then
        local def = pages[page]
        ns.Nav.Push(page, id, def and def.recent == false)
    end
    local current, currentID = ns.Nav.Current()
    render(current, currentID, true)
end

function UI.Toggle()
    if frame and frame:IsShown() then
        frame:Hide()
        return
    end
    ensureWindow()
    readCharacter()
    render(ns.Nav.Current())
end

function UI.Back()
    cancelQueuedSearch()
    if not frame or dataMissing() then return end
    readCharacter()
    local page, id = ns.Nav.Back()
    if page == "search" then UI.searchBox:SetText(id or "") end
    if page ~= nil then render(page, id) end
end

-- Redraw the strip and the current page (the character changed while the
-- window is open). Nothing is drawn while it is closed.
function UI.Refresh()
    if not (frame and frame:IsShown()) then return end
    drawAwareness()
    render(ns.Nav.Current())
end

-- Open the window on the search results for text (/fc <text>).
function UI.Search(text)
    cancelQueuedSearch()
    ensureWindow()
    UI.searchBox:SetText(text or "")
    if dataMissing() then
        render(ns.Nav.Current())
        return
    end
    if ns.Search.Enough(text) then
        runSearch(text)
        return
    end
    -- too short to search for: show a page, but not the results of another
    -- search, and say why
    if ns.Nav.Current() == "search" then UI.Back() else render(ns.Nav.Current()) end
    UI.Notice(TOO_SHORT, "warn")
end

ns.State.OnChange(function()
    if reading then changed = true else UI.Refresh() end
end)

-- Bag counts and known recipes are not part of the state's change check: when
-- the bags change or a recipe is learned, the open window redraws itself (strip
-- included), once per burst like the state refresh. Nothing runs while it is
-- closed.
local REDRAW_DELAY = 0.2
local redrawPending = false
local function scheduleRedraw()
    if redrawPending or not (frame and frame:IsShown()) then return end
    redrawPending = true
    C_Timer.After(REDRAW_DELAY, function()
        redrawPending = false
        ns.Guarded("window redraw", function() UI.Refresh() end)
    end)
end
ns.On("BAG_UPDATE_DELAYED", scheduleRedraw)
ns.On("NEW_RECIPE_LEARNED", scheduleRedraw)
ns.Dungeon.OnChange(scheduleRedraw)   -- a boss died: the dungeon pages and the card on Suggested move on

-- Key binding (Bindings.xml) and the AddOns compartment entry call these.
function ForeverCompendium_Toggle()
    UI.Toggle()
end
