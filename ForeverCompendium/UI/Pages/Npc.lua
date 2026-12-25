local ADDON, ns = ...

-- The creature page: level and kind; where it is, what it drops, what can be
-- skinned from it, what it sells and what it teaches. Every name is a link.
-- A section with nothing in it is left out.
local UI = ns.UI

local NOT_RECORDED = "Nothing recorded for this creature yet."
local PRICE_NOT_RECORDED = "price not recorded yet"

local function known(id)
    local data = ns.Data
    return data and data.npcs and id ~= nil and data.npcs[id] ~= nil
end

-- label: the creature's name, for the Show on map buttons. Places in one zone
-- are told apart by their coordinates: "Duskwood (23, 39)".
local function placeRows(places, label)
    local rows, times = {}, {}
    for i = 1, #places do
        local map = places[i].map
        times[map] = (times[map] or 0) + 1
    end
    for i = 1, #places do
        local p = places[i]
        local link = ns.Links.To("zone", p.map)
        local parts = { link.page and link or { text = p.name } }
        if times[p.map] > 1 and p.x and p.y then
            parts[2] = { text = string.format(" (%.0f, %.0f)", p.x * 100, p.y * 100) }
        end
        rows[i] = { kind = "links", parts = parts, map = p.map, x = p.x, y = p.y, label = label }
    end
    return rows
end

local function itemRows(list, noteOf)
    local rows = {}
    for i = 1, #list do
        rows[i] = { kind = "item", item = list[i].item, note = noteOf(list[i]) }
    end
    return rows
end

local function chance(row) return row.text end
local function price(row) return row.price or PRICE_NOT_RECORDED end

UI.RegisterPage("npc", {
    title = function(id)
        local rec = known(id) and ns.Data.npcs[id]
        return rec and rec.name or ("NPC " .. tostring(id))
    end,
    build = function(parent)
        return ns.List.Page(parent)
    end,
    show = function(f, id)
        local view = ns.EntityView.Npc(id, ns.State.Get())
        if not view then
            f:Fill(id, nil, NOT_RECORDED)
            return
        end
        f.lines[1]:SetText(view.sub)
        f.lines[2]:SetText("")
        local items = {}
        -- real steps to the nearest place it is found (else the first one)
        local state = ns.State.Get()
        local place = view.places and view.places[1]
        local _, spot = ns.Sources.Nearest({ id }, state.zone)
        if spot then place = { map = spot[1], x = spot[2], y = spot[3] } end
        if place and place.map and place.x and place.y then
            for _, row in ipairs(ns.Travel.Rows({ map = place.map, x = place.x, y = place.y, name = view.title },
                state)) do
                items[#items + 1] = row
            end
        end
        ns.List.Section(items, "WHERE", placeRows(view.places, view.title))
        local drops = itemRows(view.drops, chance)
        if #drops > 0 and view.moreDrops then
            drops[#drops + 1] = { kind = "text", text = "And " .. view.moreDrops .. " more that "
                .. (view.moreDrops == 1 and "is" or "are") .. " not listed here." }
        end
        ns.List.Section(items, "DROPS", drops)
        ns.List.Section(items, "SKINNING", itemRows(view.skins, chance))
        ns.List.Section(items, "SELLS", itemRows(view.sells, price))
        if view.trains then
            ns.List.Section(items, "TEACHES", { { kind = "links", parts = {
                { text = view.trains, page = "profession", id = view.trainsLine } } } })
        end
        f:Fill(id, items)
    end,
    wowhead = function(id)
        if known(id) then return UI.WowheadURL("npc", id) end
        return nil
    end,
})
