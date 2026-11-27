local ADDON, ns = ...

-- The window: title bar with search, left navigation, page header (back,
-- title, favourite), the page area and the footer. Pages register with
-- UI.RegisterPage and are built the first time they are shown.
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
    { label = "Favourites", page = "favourites" },
    { label = "Recent", page = "recent" },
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

local function restorePosition()
    local saved = savedWindow()
    local scale = tonumber(saved.scale)
    if scale then frame:SetScale(math.min(math.max(scale, MIN_SCALE), MAX_SCALE)) end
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

local function showPage(def, page, id)
    local f = pageFrames[page]
    if not f then
        f = def.build(content)
        f:ClearAllPoints()
        f:SetAllPoints(content)
        pageFrames[page] = f
    end
    UI.title:SetText(def.title and def.title(id) or labelFor(page))
    f:Show()
    def.show(f, id)
    if id ~= nil and def.favourite ~= false then
        updateStar(page, id)
        UI.starButton:Show()
    end
    local url = def.wowhead and def.wowhead(id)
    if url then
        currentURL = url
        UI.wowheadButton:Show()
    end
end

local function renderPage(page, id)
    for _, f in pairs(pageFrames) do f:Hide() end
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
    for _, b in ipairs(UI.navButtons) do b:MarkSelected(b.page == page) end
    local def = pages[page]
    if not def then
        UI.title:SetText(labelFor(page))
        showMessage(NOT_BUILT_TEXT)
        return
    end
    local ok, err = pcall(showPage, def, page, id)
    if not ok then
        if pageFrames[page] then pageFrames[page]:Hide() end
        showMessage(BROKEN_TEXT)
        ns.ReportOnce("page " .. tostring(page) .. "|" .. tostring(err),
            "Forever Compendium: error showing the " .. tostring(page) .. " page: " .. tostring(err))
    end
end

-- The hover card goes with the page, unless the page was only refreshed and
-- the mouse is still on the same item: then it is shown again with new counts.
local function render(page, id)
    local card = UI.HoverCard
    local owner = card.Owner()
    local item = owner and owner.itemID
    card.Hide()
    renderPage(page, id)
    if owner and owner:IsVisible() and owner.itemID == item and owner:IsMouseOver() then
        card.Show(owner, item)
    end
end

-- Search -----------------------------------------------------------------------

local queuedText, searchQueued
local searchTicket = 0   -- a queued search runs only if no newer one replaced it

local function runSearch(text)
    text = (text or ""):match("^%s*(.-)%s*$")
    if #text < 2 or dataMissing() then return end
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
    local box = CreateFrame("EditBox", "ForeverCompendiumSearchBox", parent, "BackdropTemplate")
    W.Backdrop(box, "bg")
    box:SetSize(T.layout.search, T.layout.button)
    box:SetFont(T.font.body, T.size.body, "")
    box:SetTextColor(W.Color("text"))
    box:SetTextInsets(T.space.s, T.space.s, 0, 0)
    box:SetAutoFocus(false)
    box:SetMaxLetters(60)
    local hint = W.Text(box, "Search", true)
    hint:SetPoint("LEFT", box, "LEFT", T.space.s, 0)
    local function updateHint(self)
        hint:SetShown(self:GetText() == "" and not self:HasFocus())
    end
    box:SetScript("OnEditFocusGained", updateHint)
    box:SetScript("OnEditFocusLost", updateHint)
    box:SetScript("OnEscapePressed", function(self) self:ClearFocus() end)
    box:SetScript("OnEnterPressed", function(self)
        self:ClearFocus()
        cancelQueuedSearch()
        runSearch(self:GetText())
    end)
    box:SetScript("OnTextChanged", function(self, userInput)
        updateHint(self)
        if userInput then queueSearch(self:GetText()) end
    end)
    return box
end

local function build()
    local T, W = ns.Theme, ns.Widgets
    local L, S = T.layout, T.space

    frame = CreateFrame("Frame", "ForeverCompendiumFrame", UIParent, "BackdropTemplate")
    W.Backdrop(frame, "bg")
    frame:SetSize(T.window.width, T.window.height)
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

    -- title bar: drag to move; search box and close button on the right
    local bar = W.Panel(frame, "panel")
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
    local name = W.Heading(bar, "Forever Compendium")
    name:SetPoint("LEFT", bar, "LEFT", S.m, 0)
    local close = W.Button(bar, "Close", function() frame:Hide() end)
    close:SetPoint("RIGHT", bar, "RIGHT", -S.s, 0)
    UI.closeButton = close
    UI.searchBox = buildSearchBox(bar)
    UI.searchBox:SetPoint("RIGHT", close, "LEFT", -S.s, 0)

    -- left navigation
    local nav = W.Panel(frame, "panel")
    nav:SetPoint("TOPLEFT", bar, "BOTTOMLEFT", 0, 0)
    nav:SetPoint("BOTTOMLEFT", frame, "BOTTOMLEFT", 0, 0)
    nav:SetWidth(L.nav)
    UI.nav = nav
    UI.navButtons = {}
    for i, entry in ipairs(NAV) do
        local b = W.Button(nav, entry.label, function() UI.Open(entry.page) end)
        b.page = entry.page
        -- full nav width (wider if the text needs it); text on the left, one anchor only
        b.minWidth = L.nav - 2 * S.s
        b.label:ClearAllPoints()
        b.label:SetPoint("LEFT", b, "LEFT", S.s, 0)
        b.label:SetJustifyH("LEFT")
        b:SetLabel(entry.label)
        b:SetPoint("TOPLEFT", nav, "TOPLEFT", S.s, -S.s - (i - 1) * (L.button + S.xs))
        UI.navButtons[i] = b
    end

    -- page header: back, title, favourite
    local header = CreateFrame("Frame", nil, frame)
    header:SetPoint("TOPLEFT", nav, "TOPRIGHT", S.m, -S.s)
    header:SetPoint("TOPRIGHT", bar, "BOTTOMRIGHT", -S.m, -S.s)
    header:SetHeight(L.header)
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
    W.Font(UI.title, "heading", "title")
    UI.title:SetPoint("LEFT", UI.backButton, "RIGHT", S.m, 0)
    UI.title:SetPoint("RIGHT", UI.starButton, "LEFT", -S.m, 0)

    -- footer: data source and build; Wowhead button when the page has an address
    local footer = CreateFrame("Frame", nil, frame)
    footer:SetPoint("BOTTOMLEFT", nav, "BOTTOMRIGHT", S.m, S.xs)
    footer:SetPoint("BOTTOMRIGHT", frame, "BOTTOMRIGHT", -S.m, S.xs)
    footer:SetHeight(L.footer)
    UI.wowheadButton = W.Button(footer, "Wowhead", function()
        if currentURL then UI.ShowLink(currentURL) end
    end)
    UI.wowheadButton:SetPoint("RIGHT", footer, "RIGHT", 0, 0)
    UI.footer = W.Text(footer, "", true)
    W.Font(UI.footer, "body", "small")
    UI.footer:SetPoint("LEFT", footer, "LEFT", 0, 0)
    UI.footer:SetPoint("RIGHT", UI.wowheadButton, "LEFT", -S.s, 0)

    -- "You are here" strip and the suggested row, above the open page
    UI.strip = UI.Strip.Create(frame)
    UI.strip:SetPoint("TOPLEFT", header, "BOTTOMLEFT", 0, -S.xs)
    UI.strip:SetPoint("TOPRIGHT", header, "BOTTOMRIGHT", 0, -S.xs)
    UI.suggestRow = UI.SuggestRow.Create(frame)
    UI.suggestRow:SetPoint("TOPLEFT", UI.strip, "BOTTOMLEFT", 0, -S.xs)
    UI.suggestRow:SetPoint("TOPRIGHT", UI.strip, "BOTTOMRIGHT", 0, -S.xs)

    -- page area
    content = CreateFrame("Frame", nil, frame)
    content:SetPoint("TOPLEFT", UI.suggestRow, "BOTTOMLEFT", 0, -S.s)
    content:SetPoint("BOTTOMRIGHT", footer, "TOPRIGHT", 0, S.s)
    UI.content = content
    UI.message = W.Text(content, "")
    UI.message:SetPoint("TOPLEFT", content, "TOPLEFT", 0, 0)
    UI.message:SetPoint("TOPRIGHT", content, "TOPRIGHT", 0, 0)
    UI.message:SetWordWrap(true)
    UI.message:Hide()

    frame:SetScript("OnHide", function()
        UI.searchBox:ClearFocus()
        UI.HoverCard.Hide()
    end)
    if ns.Nav.Current() == nil then ns.Nav.Push("home") end
end

-- Draw the strip and the suggested row from the character's state; hidden
-- while the data addon is missing.
local function drawAwareness()
    local usable = not dataMissing()
    UI.strip:SetShown(usable)
    UI.suggestRow:SetShown(usable)
    if not usable then return end
    for _, part in ipairs({ UI.strip, UI.suggestRow }) do
        local ok, err = pcall(part.Refresh, part)
        if not ok then
            ns.ReportOnce("awareness|" .. tostring(err),
                "Forever Compendium: error drawing the strip: " .. tostring(err))
        end
    end
end

-- Build on first use, load the data addon if it is not loaded, show the
-- window; the strip and suggested row are drawn when it opens.
local function ensureWindow()
    if not frame then build() end
    loadData()
    local opening = not frame:IsShown()
    frame:Show()
    if opening then drawAwareness() end
end

-- Public -------------------------------------------------------------------------

function UI.Open(page, id)
    ensureWindow()
    if not dataMissing() then
        local def = pages[page]
        ns.Nav.Push(page, id, def and def.recent == false)
    end
    render(ns.Nav.Current())
end

function UI.Toggle()
    if frame and frame:IsShown() then
        frame:Hide()
        return
    end
    ensureWindow()
    render(ns.Nav.Current())
end

function UI.Back()
    if not frame or dataMissing() then return end
    local page, id = ns.Nav.Back()
    if page ~= nil then render(page, id) end
end

-- Redraw the strip, the suggested row and the current page (the character
-- changed while the window is open). Nothing is drawn while it is closed.
function UI.Refresh()
    if not (frame and frame:IsShown()) then return end
    drawAwareness()
    render(ns.Nav.Current())
end

-- Open the window on the search results for text (/fc <text>).
function UI.Search(text)
    ensureWindow()
    UI.searchBox:SetText(text or "")
    if dataMissing() then
        render(ns.Nav.Current())
        return
    end
    runSearch(text)
end

ns.State.OnChange(function() UI.Refresh() end)

-- Bag counts and known recipes are not part of the state's change check: when
-- the bags change or a recipe is learned, the open window redraws itself (strip
-- and suggested row included), once per burst like the state refresh. Nothing
-- runs while it is closed.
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

-- Key binding (Bindings.xml) and the AddOns compartment entry call these.
function ForeverCompendium_Toggle()
    UI.Toggle()
end
