local ADDON, ns = ...

-- The window: title bar with search, the menu on the left, page header (back,
-- title, Wowhead, favourite), the page area, and the "You are here" strip along
-- the bottom.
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
local LEAST = { width = 480, height = 360 }     -- as small as it can be dragged; it opens at Theme.window
local FOLD, RAIL = 800, 56                      -- narrower than that the menu shows only its pictures, on a rail
-- x, y: the part of the night sky behind the entry
local NAV = {
    { label = "Suggested", page = "home", x = 0, y = 0, group = "Explore" },
    { label = "Leveling", page = "leveling", art = "zone", x = 60, y = 100 },
    { label = "Crafting", page = "crafting", x = 300, y = 120 },
    { label = "Professions", page = "professions", x = 150, y = 60 },
    { label = "Dungeons", page = "dungeons", x = 210, y = 170 },
    { label = "Farms & gold", page = "farms", x = 20, y = 140 },
    { label = "Tracker", page = "tracker", art = "pin", x = 260, y = 40 },
    { label = "Favourites", page = "favourites", x = 340, y = 20, group = "Library" },
    { label = "Recent", page = "recent", x = 90, y = 210 },
    { label = "Settings", page = "settings", x = 390, y = 190, apart = true },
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

-- The size setting (1 is 100%).
function UI.Scale()
    local scale = tonumber(savedWindow().scale) or 1
    return math.min(math.max(scale, MIN_SCALE), MAX_SCALE)
end

-- The scale the window is shown at: the setting, or less where the window would
-- not fit the screen.
local function shownScale()
    local size, saved = ns.Theme.window, savedWindow()
    local w = math.max(LEAST.width, math.min(tonumber(saved.w) or size.width, size.width))
    local h = math.max(LEAST.height, math.min(tonumber(saved.h) or size.height, size.height))
    return math.min(UI.Scale(), UIParent:GetWidth() / w, UIParent:GetHeight() / h)
end

-- The window is never smaller than what its pages can still be laid out in, and
-- never bigger than the screen.
local function clampSize(w, h)
    local T = ns.Theme
    local scale = shownScale()
    local maxW = math.max(LEAST.width, UIParent:GetWidth() / scale)
    local maxH = math.max(LEAST.height, UIParent:GetHeight() / scale)
    w = math.min(math.max(tonumber(w) or T.window.width, LEAST.width), maxW)
    h = math.min(math.max(tonumber(h) or T.window.height, LEAST.height), maxH)
    return math.floor(w + 0.5), math.floor(h + 0.5)
end

local function restorePosition()
    local saved = savedWindow()
    frame:SetScale(shownScale())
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
    saved.x, saved.y, saved.scale = frame:GetLeft(), frame:GetTop(), UI.Scale()
end

-- Size ------------------------------------------------------------------------

-- The window, what pops out of it (the hover card,
-- the address box) and the profession helper follow the size setting; the dungeon
-- guide and the town checklist have sizes of their own.
local scaled = setmetatable({}, { __mode = "k" })

-- key: the option with its own size (ns.Options), for the panels on the screen.
local function sizeOf(key)
    local own = ns.Option(key)
    return own > 0 and own or UI.Scale()
end

UI.SizeOf = sizeOf

function UI.ScaleWith(other, key)
    scaled[other] = key or "popScale"
    other:SetScale(sizeOf(scaled[other]))
end

function UI.Rescale()
    for other, key in pairs(scaled) do other:SetScale(sizeOf(key)) end
    if UI.Helper then UI.Helper.Refresh() end    -- it finds its place beside the game's window again
    if UI.DungeonGuide then UI.DungeonGuide.Refresh() end
    if UI.TownCard then UI.TownCard.Refresh() end
    if UI.FishBar then UI.FishBar.Refresh() end
end

-- Show on map: the map comes to the front (owner's request). Our windows are in a layer above
-- the game's own. The game's map must not be changed by an addon, so it is ours that step behind
-- it. They come back when the map closes, or when the player clicks a part of them that shows.
local FRONT, BEHIND = "HIGH", "LOW"
local inFront = setmetatable({}, { __mode = "k" })
local behind, watched = false, nil

function UI.KeepInFront(other)
    inFront[other] = true
    other:SetFrameStrata(behind and BEHIND or FRONT)
end

local function step(back)
    if behind == back then return end
    behind = back
    for other in pairs(inFront) do other:SetFrameStrata(back and BEHIND or FRONT) end
end

function UI.StepBehindMap()
    local map = _G.WorldMapFrame
    if not map or not ns.Option("mapFront") then return end
    if watched ~= map then
        watched = map
        map:HookScript("OnHide", function() step(false) end)
    end
    step(true)
end

ns.On("GLOBAL_MOUSE_DOWN", function()
    if not behind or (watched and watched:IsShown() and watched:IsMouseOver()) then return end
    for other in pairs(inFront) do
        if other:IsShown() and other:IsMouseOver() then
            step(false)
            return
        end
    end
end)

-- Change the size; the window's top left corner stays where it is on screen.
function UI.SetScale(scale)
    scale = math.min(math.max(tonumber(scale) or 1, MIN_SCALE), MAX_SCALE)
    local saved = savedWindow()
    local old = shownScale()
    -- a window that was never dragged hangs from its middle: note where its
    -- corner is before it grows
    if frame and not (tonumber(saved.x) and tonumber(saved.y)) then savePosition() end
    local x, y = tonumber(saved.x), tonumber(saved.y)
    saved.scale = scale
    local new = shownScale()
    if x and y then saved.x, saved.y = x * old / new, y * old / new end
    if frame then restorePosition() end
    UI.Rescale()
end

-- Make the window w by h (kept between its least size and the screen's),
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

function UI.LabelTown()
    local on = UI.TownCard.On()
    UI.townButton:SetLabel("Before you leave: " .. (on and "on" or "off"))
    UI.townButton:MarkSelected(on)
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
    if page == "home" then
        UI.LabelTown()
        UI.townButton:Show()
    end
    if id ~= nil and def.favourite ~= false then
        updateStar(page, id)
        UI.starButton:Show()
    end
    -- the page's own address, else the one its kind of thing has
    local url = (def.wowhead and def.wowhead(id)) or UI.WowheadFor(page, id)
    if url and ns.Option("wowhead") then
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
    UI.townButton:Hide()
    UI.wowheadButton:Hide()
    currentURL = nil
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
    -- Wowhead and Favourite at the right, whichever of them the page has
    local right
    for _, b in ipairs({ UI.starButton, UI.wowheadButton }) do
        if b:IsShown() then
            b:ClearAllPoints()
            if right then b:SetPoint("RIGHT", right, "LEFT", -ns.Theme.space.s, 0)
            else b:SetPoint("RIGHT", UI.header, "RIGHT", 0, 0) end
            right = b
        end
    end
    if right then
        UI.title:SetPoint("RIGHT", right, "LEFT", -ns.Theme.space.m, 0)
    else
        UI.title:SetPoint("RIGHT", UI.header, "RIGHT", 0, 0)
    end
    -- beside the title: the painting of the page stands up into the right end of the header
    if UI.townButton:IsShown() then
        UI.townButton:ClearAllPoints()
        UI.townButton:SetPoint("LEFT", UI.title, "LEFT", ns.Widgets.TextWidth(UI.title) + ns.Theme.space.l, 0)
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
    box.shape = W.Rounded(box, "pill", "well", "btnBorder")
    box:SetSize(T.layout.searchTop, T.layout.popField)
    W.Font(box, "calm", "popBody")
    W.TextColor(box, "text")
    box:SetAutoFocus(false)
    box:SetMaxLetters(60)
    W.SearchField(box, "Search items, recipes, places...", function()
        cancelQueuedSearch()
        box:SetText("")
        if ns.Nav.Current() == "search" then UI.Back() end
        box:SetFocus()
    end, true)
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

-- The name of the addon: in Night Sky a picture, with stars in its letters.
local function drawTitle()
    local night = ns.Themes[ns.Theme.current].sky
        and UI.titlePicture:SetTexture(ns.Theme.texture.title) ~= false or false
    -- a narrow title bar keeps the book and the search box
    local room = UI.titleBar.roomy ~= false
    UI.titlePicture:SetShown(night and room)
    UI.name:SetShown(not night and room)
end

local HINT = "Right-click any name for its Wowhead page."
function UI.ShowHint()
    if UI.wowheadHint then UI.wowheadHint:SetText(ns.Option("wowhead") and HINT or "") end
end

-- Escape closes the window, unless that is switched off.
function UI.UseEscape()
    for i = #UISpecialFrames, 1, -1 do
        if UISpecialFrames[i] == "ForeverCompendiumFrame" then table.remove(UISpecialFrames, i) end
    end
    if ns.Option("escape") then tinsert(UISpecialFrames, "ForeverCompendiumFrame") end
end

local HINT_HIGH, SEARCH_LEAST, LOW = 62, 170, 460
-- The menu from top to bottom: the pages that are not switched off, a heading only over some of its own.
function UI.LayoutMenu()
    if not UI.navButtons then return end
    local L, S = ns.Theme.layout, ns.Theme.space
    local how = ns.Option("menuFold")
    local folded = how == "always" or how == "auto" and frame:GetWidth() < FOLD
    UI.nav:SetWidth(folded and RAIL or L.nav)
    -- all of it has to fit: first the hint goes, then the headings, then the entries get lower
    local count, high = 0, frame:GetHeight() - L.titleBar - 2 * S.m
    for _, entry in ipairs(NAV) do
        if entry.page == "settings" or ns.Option("menu_" .. entry.page) then count = count + 1 end
    end
    local bar, headed = L.menuBar, not folded
    local need = count * (bar + S.xs) + S.s
    if headed and need + #UI.navHeads * (L.navButton + S.xs + S.s) > high then headed = false end
    if need > high then bar = math.max(20, math.floor((high - S.s) / math.max(1, count)) - S.xs) end
    local y, head, heads = S.m, nil, 0
    for i, entry in ipairs(NAV) do
        if entry.group then
            heads = heads + 1
            head = UI.navHeads[heads]
            head:Hide()
        end
        local b, on = UI.navButtons[i], entry.page == "settings" or ns.Option("menu_" .. entry.page)
        b:SetShown(on)
        if on then
            if y > S.m and (entry.apart or headed and head and not head:IsShown()) then y = y + S.s end
            if headed and head and not entry.apart and not head:IsShown() then
                head:ClearAllPoints()
                head:SetPoint("TOPLEFT", UI.nav, "TOPLEFT", S.m + S.s, -y)
                head:Show()
                y = y + L.navButton + S.xs
            end
            b:ClearAllPoints()
            b:SetPoint("TOPLEFT", UI.nav, "TOPLEFT", folded and S.s or S.m, -y)
            b:Shape(folded and RAIL - 2 * S.s or L.nav - 2 * S.m, bar, folded)
            y = y + bar + S.xs
        end
    end
    if UI.wowheadHint then UI.wowheadHint:SetShown(not folded and y + HINT_HIGH <= high + 2 * S.m) end
end

-- The title bar and the menu for the size the window has now.
local shaped
local function shape()
    local L, S = ns.Theme.layout, ns.Theme.space
    local w, h = frame:GetWidth(), frame:GetHeight()
    if shaped and shaped.w == w and shaped.h == h then return end
    shaped = { w = w, h = h }
    local room = w - L.book - UI.closeButton:GetWidth() - 5 * S.m
    local roomy = room - L.brandWidth >= SEARCH_LEAST
    UI.searchBox:SetWidth(math.min(L.searchTop, roomy and room - L.brandWidth or room))
    if UI.titleBar.roomy ~= roomy then
        UI.titleBar.roomy = roomy
        drawTitle()
    end
    UI.LayoutMenu()
    -- a low window gives the room of the strip to the page
    local low = h < LOW
    UI.statusBar:SetShown(not low)
    UI.content:ClearAllPoints()
    UI.content:SetPoint("TOPLEFT", UI.header, "BOTTOMLEFT", 0, -S.xs)
    UI.content:SetPoint("TOPRIGHT", UI.header, "BOTTOMRIGHT", 0, -S.xs)
    if low then UI.content:SetPoint("BOTTOM", frame, "BOTTOM", 0, S.l)
    else UI.content:SetPoint("BOTTOM", UI.statusBar, "TOP", 0, S.s - L.border) end
end

local function build()
    local T, W = ns.Theme, ns.Widgets
    local L, S = T.layout, T.space
    W.UseSavedTheme()

    frame = CreateFrame("Frame", "ForeverCompendiumFrame", UIParent)
    frame.shape = W.Rounded(frame, "window", "bg")   -- solid black inside the metal rim
    W.Rim(frame, 11)
    W.Shadow(frame)
    frame:SetSize(T.window.width, T.window.height)
    -- the corner grip resizes it; the game keeps it inside these bounds while dragging
    frame:SetResizable(true)
    if frame.SetResizeBounds then
        frame:SetResizeBounds(LEAST.width, LEAST.height, UIParent:GetWidth(), UIParent:GetHeight())
    end
    UI.KeepInFront(frame)
    frame:SetToplevel(true)
    frame:SetClampedToScreen(true)
    frame:SetMovable(true)
    frame:SetDontSavePosition(true)
    frame:EnableMouse(true)
    frame:Hide()
    UI.UseEscape()
    restorePosition()
    UI.frame = frame

    -- title bar: drag to move; search box and close button on the right.
    -- Nothing is drawn across it; a thin line runs under it.
    local bar = CreateFrame("Frame", nil, frame)
    bar:SetPoint("TOPLEFT", frame, "TOPLEFT", 0, 0)
    bar:SetPoint("TOPRIGHT", frame, "TOPRIGHT", 0, 0)
    bar:SetHeight(L.titleBar)
    bar:EnableMouse(true)
    bar:RegisterForDrag("LeftButton")
    bar:SetScript("OnDragStart", function() if not ns.Option("locked") then frame:StartMoving() end end)
    bar:SetScript("OnDragStop", function()
        frame:StopMovingOrSizing()
        savePosition()
    end)
    UI.titleBar = bar
    bar.line = W.RunningLine(bar)
    bar.emblem = W.GlowIcon(bar, L.book)
    bar.emblem:SetPainted("book")
    bar.emblem:SetPoint("LEFT", bar, "LEFT", S.m + 2, 0)
    bar.emblem:Follow(bar.emblem)
    UI.titlePicture = bar:CreateTexture(nil, "ARTWORK")
    UI.titlePicture:SetSize(L.brandWidth, L.brandHeight)
    UI.titlePicture:SetPoint("LEFT", bar.emblem, "RIGHT", S.m - 2, 0)
    UI.name = W.Label(bar, "Forever Compendium", "story", "brand", "text")
    UI.name:SetPoint("LEFT", bar.emblem, "RIGHT", S.m, 0)
    drawTitle()
    W.OnRepaint(drawTitle)
    local close = W.PopButton(bar, "Close", "pill", function() frame:Hide() end)
    close:SetPoint("RIGHT", bar, "RIGHT", -S.m, 0)
    UI.closeButton = close
    UI.searchBox = buildSearchBox(bar)
    UI.searchBox:SetPoint("RIGHT", close, "LEFT", -S.m, 0)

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
    UI.navButtons, UI.navHeads = {}, {}
    for i, entry in ipairs(NAV) do
        if entry.group then UI.navHeads[#UI.navHeads + 1] = W.Shimmer(nav, entry.group, "navHead") end
        local b = W.MenuBar(nav, entry.label, entry.art or entry.page, entry.x, entry.y, function() UI.Open(entry.page) end)
        b.page = entry.page
        UI.navButtons[i] = b
    end
    -- how to reach Wowhead from anything on a page; UI.Notice speaks here too
    UI.wowheadHint = W.Label(nav, "", "calm", "body", "textDim")
    UI.ShowHint()
    UI.wowheadHint:SetPoint("BOTTOMLEFT", nav, "BOTTOMLEFT", S.m + S.s, S.m)
    UI.wowheadHint:SetPoint("BOTTOMRIGHT", nav, "BOTTOMRIGHT", -S.m, S.m)
    UI.wowheadHint:SetWordWrap(true)
    UI.wowheadHint:SetJustifyV("BOTTOM")

    -- page header: back, title, the page's Wowhead address, favourite
    local header = CreateFrame("Frame", nil, frame)
    header:SetPoint("TOPLEFT", nav, "TOPRIGHT", S.l, -S.s)
    header:SetPoint("TOPRIGHT", bar, "BOTTOMRIGHT", -S.l, -S.s)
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
    UI.wowheadButton = W.Chip(header, "Wowhead", function()
        if currentURL then UI.GiveAddress(currentURL) end
    end)
    UI.wowheadButton:SetPoint("RIGHT", UI.starButton, "LEFT", -S.s, 0)
    -- on Suggested: the town checklist on or off (owner's request, 2026-12-28)
    UI.townButton = W.Chip(header, "", function()
        UI.TownCard.Toggle()
        UI.LabelTown()
    end)
    UI.townButton:SetFrameLevel(frame:GetFrameLevel() + 30)      -- in front of the painting in a narrow window
    UI.title = W.Label(header, "", "story", "pageTitle", "text")
    UI.title:SetWordWrap(false)
    UI.title:SetPoint("LEFT", UI.backButton, "RIGHT", S.m, 0)
    UI.title:SetPoint("RIGHT", UI.starButton, "LEFT", -S.m, 0)

    -- the strip along the bottom, on its own band of sky inside the window's rim
    local status = CreateFrame("Frame", nil, frame)
    status:SetPoint("BOTTOMLEFT", nav, "BOTTOMRIGHT", 0, L.border)
    status:SetPoint("BOTTOMRIGHT", frame, "BOTTOMRIGHT", -L.border, L.border)
    status:SetHeight(L.footer)
    status.sky = W.Sky(status, "dim", 260, 150)
    status.sky:Band("bottomright")
    status.divider = W.Fill(status, "listLine", "ARTWORK")
    status.divider:SetPoint("TOPLEFT", status, "TOPLEFT", 0, 0)
    status.divider:SetPoint("TOPRIGHT", status, "TOPRIGHT", 0, 0)
    status.divider:SetHeight(L.border)
    UI.statusBar = status
    UI.strip = UI.Strip.Create(status)
    UI.strip:SetPoint("LEFT", status, "LEFT", S.s, 0)
    UI.strip:SetPoint("RIGHT", status, "RIGHT", -(S.l + S.xs), 0)     -- clear of the corner grip

    -- page area: right under the title, down to the status bar
    content = CreateFrame("Frame", nil, frame)
    UI.content = content
    shape()
    frame:HookScript("OnSizeChanged", function() ns.Guarded("window layout", shape) end)
    UI.message = W.Label(content, "", "calm", "popBody", "text")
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
        if button ~= "LeftButton" or ns.Option("locked") then return end
        UI.sizing = true
        frame:StartSizing("BOTTOMRIGHT")
    end)
    grip:SetScript("OnMouseUp", function()
        if not UI.sizing then return end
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
    local usable = not dataMissing() and ns.Option("strip")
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
    if opening then step(false) end
    frame:Show()
    if opening then drawAwareness() end
end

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
        UI.ShowHint()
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
    if behind and frame and frame:IsShown() then    -- behind the map it looks closed: bring it back
        step(false)
        return
    end
    if frame and frame:IsShown() then
        frame:Hide()
        return
    end
    ensureWindow()
    readCharacter()
    local start = ns.Option("startPage")
    if start ~= "last" and ns.Nav.Current() ~= start and not dataMissing() then
        ns.Nav.Push(start, nil, pages[start] and pages[start].recent == false)
    end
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

-- Out of the way in a fight, if the player wants that, and back after it.
local away = false
ns.On("PLAYER_REGEN_DISABLED", function()
    if not ns.Option("fightHide") then return end
    if frame and frame:IsShown() then
        away = true
        frame:Hide()
    end
    if UI.Helper then UI.Helper.Hide() end
    if UI.TownCard then UI.TownCard.Hide() end
end)
ns.On("PLAYER_REGEN_ENABLED", function()
    if not ns.Option("fightHide") then return end
    if UI.Helper then UI.Helper.Refresh() end
    if away then
        ensureWindow()
        UI.Refresh()
    end
    away = false
end)

-- Everything as the settings say, after all of them changed.
function UI.ApplyOptions()
    ns.Widgets.UseSavedTheme()
    ns.Widgets.Restyle()
    UI.UseEscape()
    UI.LayoutMenu()
    UI.ShowHint()
    if UI.ShowMinimapButton then UI.ShowMinimapButton() end
    if UI.DungeonGuide then UI.DungeonGuide.Check() end
    if UI.TownCard then UI.TownCard.Watch() end
    if UI.SideCards then UI.SideCards.Refresh() end
    if UI.NodePins then UI.NodePins.Refresh() end
    if UI.FishBar then UI.FishBar.Refresh() end
    if UI.BarSkin then UI.BarSkin.Refresh() end
    if UI.CastBar then UI.CastBar.Refresh() end
    if UI.XpBar then UI.XpBar.Refresh() end
    if UI.CursorFx then UI.CursorFx.Refresh() end
    if UI.Hud then UI.Hud.Refresh() end
    UI.Rescale()
end

-- Key binding (Bindings.xml) and the AddOns compartment entry call these.
function ForeverCompendium_Toggle()
    UI.Toggle()
end
