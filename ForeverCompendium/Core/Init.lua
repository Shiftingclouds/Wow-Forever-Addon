local ADDON, ns = ...

ns.VERSION = "0.2.0"

local handlers = {}

-- Print a message once per key per session (errors must not spam chat).
local reported = {}
function ns.ReportOnce(key, msg)
    if reported[key] then return end
    reported[key] = true
    ns.Print(msg)
end
-- Run fn(...) so an error is reported once in chat instead of escaping; the
-- event handlers and the timers that run later all go through here.
function ns.Guarded(label, fn, ...)
    local ok, err = pcall(fn, ...)
    if not ok then
        ns.ReportOnce(label .. "|" .. tostring(err),
            "Forever Compendium: error in " .. label .. ": " .. tostring(err))
    end
end

local frame = CreateFrame("Frame")
frame:SetScript("OnEvent", function(_, event, ...)
    local list = handlers[event]
    if not list then return end
    for i = 1, #list do
        ns.Guarded(event .. " handler", list[i], ...)
    end
end)

-- Register fn to run when the game fires event; fn gets the event's arguments only.
function ns.On(event, fn)
    if not handlers[event] then
        handlers[event] = {}
        -- an event name this client does not know raises; never let that stop loading
        pcall(frame.RegisterEvent, frame, event)
    end
    handlers[event][#handlers[event] + 1] = fn
end

function ns.Print(msg)
    print(msg)
end

-- The account-wide saved variables, created on first use.
function ns.DB()
    if ForeverCompendiumDB == nil then
        ForeverCompendiumDB = { version = 1, favourites = {}, recents = {}, window = {} }
    end
    local db = ForeverCompendiumDB
    -- the profession helper is on unless the player turned it off (owner's request)
    if db.helper == nil then db.helper = true end
    if db.helperDetails == nil then db.helperDetails = false end
    -- Night Sky became the look on 2026-12-21: everyone is moved to it once.
    -- A theme chosen after that stays, Black Glass too.
    if not db.nightSky then db.nightSky, db.theme = true, "night" end
    return db
end

-- The first time a new version runs, say so once: the player sees that the update and the
-- /reload worked (owner's request). Not for a first install.
ns.On("PLAYER_LOGIN", function()
    local db = ns.DB()
    if db.lastVersion and db.lastVersion ~= ns.VERSION and ns.Option("newsLine") then
        ns.Print("Forever Compendium is now version " .. ns.VERSION .. ".")
    end
    db.lastVersion = ns.VERSION
end)

-- Keep the character snapshot fresh: a burst of events schedules one refresh.
local refreshPending = false
local function scheduleRefresh()
    if refreshPending then return end
    refreshPending = true
    C_Timer.After(0.2, function()
        refreshPending = false
        if ns.State then ns.Guarded("state refresh", ns.State.Refresh) end
    end)
end
for _, event in ipairs({
    "PLAYER_ENTERING_WORLD", "PLAYER_LEVEL_UP", "ZONE_CHANGED", "ZONE_CHANGED_INDOORS",
    "ZONE_CHANGED_NEW_AREA", "SKILL_LINES_CHANGED", "NEW_RECIPE_LEARNED", "TRADE_SKILL_SHOW",
    "TRADE_SKILL_CLOSE", "TRADE_SKILL_LIST_UPDATE", "BAG_UPDATE_DELAYED", "SUPER_TRACKING_CHANGED",
}) do
    ns.On(event, scheduleRefresh)
end

-- A flight master's map is the only time the game lists the flight points
-- the character knows: remember them for travel routes.
ns.On("TAXIMAP_OPENED", function()
    if ns.Travel and ns.Game and ns.Game.TaxiNodes then
        local ids = ns.Game.TaxiNodes()
        if #ids > 0 then ns.Travel.Learn(ids) end
    end
end)

-- /fc help
local HELP = {
    "/fc  opens or closes the window",
    "/fc <text>  searches for text; /fc track 20 copper ore: counts what you collect; /fc sell or /fc keep <item>: always or never sell it",
    "/fc farm [text]  find a material, zone or creature; /fc level: the best quests for you",
    "/fc gold  compare fresh auction prices and crafting margins; /fc today: the best farms for you",
    "/fc settings  size, looks, text, and every feature on or off; /fc tracker: cooldowns, characters, herbs and fish",
    "/fc theme <name>  changes the theme",
    "/fc helper  turns the profession helper off or on (/fc helper reset puts it back beside the profession window)",
    "/fc dungeon  toggles the guide. Use /fc lost to find a landmark. /fc town: what to do in this town",
    "/fc minimap  hides or shows the minimap button; /fc nodes: the herbs and veins on your maps; /fc fish: the fishing bar; /fc cast: moves the cast bar",
    "/fc copy  makes a right-click copy a Wowhead address at once; /fc lag: the last freezes, and which addon caused them",
    "/fc help  shows this list",
}

-- The theme a player means by what they typed: its id, its name, or the start
-- of either. Nil when nothing fits.
local function themeNamed(typed)
    typed = (typed or ""):lower():match("^%s*(.-)%s*$")
    if typed == "" or not ns.Themes then return nil end
    for _, id in ipairs(ns.Themes.order) do
        if id == typed or ns.Themes[id].name:lower() == typed then return id end
    end
    for _, id in ipairs(ns.Themes.order) do
        if id:sub(1, #typed) == typed or ns.Themes[id].name:lower():sub(1, #typed) == typed then return id end
    end
    return nil
end

-- An item linked from the bags arrives inside the game's hidden codes
-- ("|cffffffff|Hitem:2589:...|h[Linen Cloth]|h|r"): keep the name in the brackets.
local function linkNames(text)
    text = text:gsub("|c[^|]*(|H[^|]*|h%[.-%]|h)|r", "%1")
    return (text:gsub("|H[^|]*|h%[(.-)%]|h", "%1"))
end

-- An open Settings page shows on its buttons what a command changed.
local function redraw()
    if ns.UI and ns.UI.Refresh then ns.UI.Refresh() end
end

SLASH_FOREVERCOMPENDIUM1 = "/fc"
-- /fc opens or closes the window; /fc minimap hides or shows the minimap
-- button; /fc helper turns the profession helper off or on; /fc helper reset
-- forgets where the helper was dragged, so it sits beside the profession window
-- again; /fc dungeon turns the dungeon guide off or on; /fc copy makes a
-- right-click copy a Wowhead address at once instead of showing it; /fc settings
-- opens the Settings page; /fc theme <name> changes the theme; /fc help (or
-- /fc ?) lists all of these; /fc <text> opens the search results for text.
-- Without the UI (it failed to load) /fc still answers with the version.
SlashCmdList["FOREVERCOMPENDIUM"] = function(msg)
    local text = linkNames(msg or ""):match("^%s*(.-)%s*$")
    if text:lower() == "helper" then
        local db = ns.DB()
        db.helper = not db.helper
        ns.Print(db.helper and "Profession helper is on." or "Profession helper is off.")
        if ns.UI and ns.UI.Helper then ns.UI.Helper.Refresh() end
        redraw()
    elseif text:lower():match("^helper%s+reset$") then
        ns.DB().helperPos = nil
        ns.Print("Profession helper position reset.")
        if ns.UI and ns.UI.Helper then ns.UI.Helper.Refresh() end
    elseif text:lower() == "copy" then
        local db = ns.DB()
        db.copyDirect = not db.copyDirect
        ns.Print(db.copyDirect
            and "Wowhead addresses now go straight to your clipboard when you right-click a name. If nothing is copied, type /fc copy again."
            or "Wowhead addresses are shown in a box again.")
        redraw()
    elseif text:lower() == "dungeon" then
        local db = ns.DB()
        db.dungeonGuide = db.dungeonGuide == false   -- on unless turned off
        ns.Print(db.dungeonGuide and "Dungeon guide is on." or "Dungeon guide is off.")
        if ns.UI and ns.UI.DungeonGuide then ns.UI.DungeonGuide.Check() end
        redraw()
    elseif text:lower() == "help" or text == "?" then
        ns.Print("Forever Compendium " .. ns.VERSION)
        for _, line in ipairs(HELP) do ns.Print(line) end
    elseif not ns.UI then
        ns.Print("Forever Compendium " .. ns.VERSION)
    elseif text == "" then
        ns.UI.Toggle()
    elseif text:lower() == "lost" and ns.UI.DungeonGuide then
        ns.UI.DungeonGuide.Lost()
    elseif text:lower() == "farm" or text:lower():match("^farm%s") then
        ns.UI.Farms.Open("farm", text:sub(5):match("^%s*(.-)%s*$"))
    elseif text:lower() == "today" then
        ns.UI.Farms.Open("farm", "", nil, nil, "money", true)
    elseif text:lower() == "level" or text:lower() == "leveling" or text:lower() == "quests" then
        ns.UI.Open("leveling")
    elseif text:lower() == "town" then
        ns.UI.TownCard.Show()
    elseif text:lower() == "tracker" or text:lower() == "cooldowns" then
        ns.UI.Tracker.Open(text:lower() == "cooldowns" and "cooldowns" or nil)
    elseif text:lower() == "track" or text:lower():match("^track%s") then
        if not ns.UI.EnsureData() then return end
        local typed = text:sub(6):match("^%s*(.-)%s*$")
        if typed == "" then return ns.UI.Tracker.Open("goals") end
        local item, want = ns.Goals.Read(typed)
        if not item then return ns.Print(want) end
        if ns.UI.SideCards.Collect(item, want) then
            ns.Print("Collecting " .. want .. " " .. ns.Recipes.ItemName(item) .. ". Change it with /fc track.")
        end
        redraw()
    elseif text:lower():match("^sell%s") or text:lower():match("^keep%s") or text:lower() == "sell" or text:lower() == "keep" then
        if not ns.UI.EnsureData() then return end
        local verb, typed = text:lower():match("^(%a+)%s*(.-)%s*$")
        if typed == "" then return ns.UI.Tracker.Open("selling") end
        -- a linked item says exactly which one it is
        local item, why = tonumber((msg or ""):match("|Hitem:(%d+)"))
        if not item then item, why = ns.Goals.Read(typed) end
        if not item then return ns.Print(why) end
        local off = ns.Selling.Mark(item) == verb
        ns.Selling.SetMark(item, not off and verb or nil)
        ns.Print(ns.Recipes.ItemName(item) .. (off and " is off your list." or verb == "sell" and " is sold at every vendor from now on." or " is never sold from now on."))
        redraw()
    elseif text:lower() == "lag" then
        ns.Lag.Print()
    elseif text:lower() == "cast" then
        ns.UI.CastBar.Test()
    elseif text:lower() == "fish" then
        ns.UI.FishBar.Toggle()
    elseif text:lower() == "nodes" then
        ns.Print(ns.UI.NodePins.Toggle() and "Herbs and veins are on the maps." or "Herbs and veins are off the maps until you log in again.")
    elseif text:lower() == "gold" then
        ns.UI.Farms.Open("sell")
    elseif text:lower() == "settings" or text:lower() == "theme" then
        ns.UI.Open("settings")
    elseif text:lower():match("^theme%s+") then
        local id = themeNamed(text:match("^%a+%s+(.+)$"))
        if id then
            ns.Widgets.SetTheme(id)
            ns.Print("Theme: " .. ns.Themes[id].name .. ".")
            ns.UI.Refresh()
        else
            local names = {}
            for i, known in ipairs(ns.Themes.order) do names[i] = ns.Themes[known].name end
            ns.Print("Themes: " .. table.concat(names, ", ") .. ". Type /fc theme and a name.")
        end
    elseif text:lower() == "minimap" and ns.UI.ToggleMinimapButton then
        local hidden = ns.UI.ToggleMinimapButton()
        ns.Print(hidden and "Minimap button is hidden." or "Minimap button is shown.")
        redraw()
    else
        ns.UI.Search(text)
    end
end
