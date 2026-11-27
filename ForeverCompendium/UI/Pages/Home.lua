local ADDON, ns = ...

-- The home page (navigation: Suggested), the Favourites and Recent lists,
-- and the search results. A later task adds the suggested row to home.
local UI = ns.UI

local KIND_LABEL = { recipe = "Recipe", item = "Item", profession = "Profession" }
local SEARCH_LIMIT = 100

-- Lua list of { page, id } entries -> link list items.
local function entryItems(entries)
    local items = {}
    for i = 1, #entries do
        local e = entries[i]
        items[i] = { text = UI.EntryName(e.page, e.id), page = e.page, id = e.id }
    end
    return items
end

-- A heading, an empty-list line and a link list filling the rest of column.
local function section(column, headingText, emptyText)
    local W, S = ns.Widgets, ns.Theme.space
    local heading = W.Heading(column, headingText)
    heading:SetPoint("TOPLEFT", column, "TOPLEFT", 0, 0)
    local list = ns.List.Links(column)
    list:SetPoint("TOPLEFT", column, "TOPLEFT", 0, -(ns.Theme.size.heading + S.s))
    list:SetPoint("BOTTOMRIGHT", column, "BOTTOMRIGHT", 0, 0)
    list.empty = W.Text(column, emptyText, true)
    list.empty:SetPoint("TOPLEFT", list, "TOPLEFT", S.s, -S.xs)
    return list
end

local function fill(list, items)
    list:SetItems(items)
    list.empty:SetShown(#items == 0)
end

local FAVOURITES_EMPTY = "No favourites yet. Use the Favourite button on a page to add it here."
local RECENT_EMPTY = "Nothing viewed yet."

UI.RegisterPage("home", {
    title = function() return "Suggested" end,
    build = function(parent)
        local S = ns.Theme.space
        local f = CreateFrame("Frame", nil, parent)
        local left = CreateFrame("Frame", nil, f)
        left:SetPoint("TOPLEFT", f, "TOPLEFT", 0, 0)
        left:SetPoint("BOTTOMRIGHT", f, "BOTTOM", -S.s, 0)
        local right = CreateFrame("Frame", nil, f)
        right:SetPoint("TOPLEFT", f, "TOP", S.s, 0)
        right:SetPoint("BOTTOMRIGHT", f, "BOTTOMRIGHT", 0, 0)
        f.favourites = section(left, "Favourites", FAVOURITES_EMPTY)
        f.recents = section(right, "Recent", RECENT_EMPTY)
        return f
    end,
    show = function(f)
        fill(f.favourites, entryItems(ns.Nav.Favourites()))
        fill(f.recents, entryItems(ns.Nav.Recents()))
    end,
})

local function listPage(titleText, entries, emptyText)
    return {
        title = function() return titleText end,
        build = function(parent)
            local f = CreateFrame("Frame", nil, parent)
            f.list = ns.List.Links(f)
            f.list:SetAllPoints(f)
            f.list.empty = ns.Widgets.Text(f, emptyText, true)
            f.list.empty:SetPoint("TOPLEFT", f, "TOPLEFT", ns.Theme.space.s, -ns.Theme.space.xs)
            return f
        end,
        show = function(f) fill(f.list, entryItems(entries())) end,
    }
end

UI.RegisterPage("favourites", listPage("Favourites", ns.Nav.Favourites, FAVOURITES_EMPTY))
UI.RegisterPage("recent", listPage("Recent", ns.Nav.Recents, RECENT_EMPTY))

UI.RegisterPage("search", {
    favourite = false,
    recent = false,
    title = function(text) return "Search: " .. tostring(text) end,
    build = function(parent)
        local f = CreateFrame("Frame", nil, parent)
        f.list = ns.List.Links(f)
        f.list:SetAllPoints(f)
        f.list.empty = ns.Widgets.Text(f, "", true)
        f.list.empty:SetPoint("TOPLEFT", f, "TOPLEFT", ns.Theme.space.s, -ns.Theme.space.xs)
        return f
    end,
    show = function(f, text)
        local items = {}
        for i, found in ipairs(ns.Search.Find(text, SEARCH_LIMIT)) do
            items[i] = { text = found.name, note = KIND_LABEL[found.kind], page = found.kind, id = found.id }
        end
        f.list.empty:SetText("Nothing matches \"" .. tostring(text) .. "\".")
        fill(f.list, items)
        if f.shownText ~= text then f.list:ScrollToTop() end
        f.shownText = text
    end,
})
