local ADDON, ns = ...

-- Where the player has been in the window: the back history (this session
-- only), recently viewed pages and favourites (both saved). Game-free.
local Nav = {}
ns.Nav = Nav

local MAX_RECENTS = 20

local history = {}

-- A saved list; an entry that is no page (a damaged file) is taken out.
local function savedList(key)
    local db = ns.DB()
    if type(db[key]) ~= "table" then db[key] = {} end
    local list = db[key]
    for i = #list, 1, -1 do
        if type(list[i]) ~= "table" or type(list[i].page) ~= "string" then table.remove(list, i) end
    end
    return list
end

local function copy(list)
    local out = {}
    for i = 1, #list do
        out[i] = { page = list[i].page, id = list[i].id }
    end
    return out
end

local function indexOf(list, page, id)
    for i = 1, #list do
        if list[i].page == page and list[i].id == id then return i end
    end
    return nil
end

local function results(entry)
    if not entry then return nil end
    if entry.id == nil then return entry.page end
    return entry.page, entry.id
end

local function remember(page, id)
    local recents = savedList("recents")
    local at = indexOf(recents, page, id)
    if at then table.remove(recents, at) end
    table.insert(recents, 1, { page = page, id = id })
    while #recents > MAX_RECENTS do table.remove(recents) end
end

-- Record a visit. Pages with an id go into the recents unless noRecent is set.
function Nav.Push(page, id, noRecent)
    local top = history[#history]
    if not (top and top.page == page and top.id == id) then
        history[#history + 1] = { page = page, id = id }
    end
    if id ~= nil and not noRecent then remember(page, id) end
end

-- Change the current entry in place (a search being refined).
function Nav.Replace(page, id)
    if #history == 0 then
        history[1] = { page = page, id = id }
    else
        history[#history] = { page = page, id = id }
    end
end

-- page, id of the entry shown now, or nil.
function Nav.Current()
    return results(history[#history])
end

-- Something the page shown now wants back when Back returns to it (how many
-- crafts a recipe page was set to). It goes with the visit, not with the page.
function Nav.Note(value)
    local top = history[#history]
    if top then top.note = value end
end

function Nav.Noted()
    local top = history[#history]
    return top and top.note
end

-- Leave the current entry; returns the one before it, or nil when there is none.
function Nav.Back()
    if #history < 2 then return nil end
    history[#history] = nil
    return results(history[#history])
end

-- True when Back has an entry to return to.
function Nav.CanGoBack()
    return #history >= 2
end

function Nav.Recents()
    return copy(savedList("recents"))
end

function Nav.IsFavourite(page, id)
    return indexOf(savedList("favourites"), page, id) ~= nil
end

-- Returns true when the entry is now a favourite, false when it was removed.
function Nav.ToggleFavourite(page, id)
    local favourites = savedList("favourites")
    local at = indexOf(favourites, page, id)
    if at then
        table.remove(favourites, at)
        return false
    end
    favourites[#favourites + 1] = { page = page, id = id }
    return true
end

function Nav.Favourites()
    return copy(savedList("favourites"))
end
