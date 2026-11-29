local ADDON, ns = ...

-- The item page: how many you have and the price; where to get it, the
-- recipes that make it and the recipes that use it. Every name is a link.
local UI = ns.UI

local DOT = " \194\183 "
local NOT_RECORDED = "Nothing recorded for this item yet."

local function recipeRows(recipes)
    local rows = {}
    for i = 1, #recipes do
        local r = recipes[i]
        local parts = { { text = r.name, page = "recipe", id = r.spell } }
        if r.profession then
            parts[2] = { text = DOT }
            parts[3] = { text = r.profession, page = "profession", id = r.skillLine }
        end
        rows[i] = { kind = "links", parts = parts }
    end
    return rows
end

local function sourceRows(sources)
    local rows = {}
    for i = 1, #sources do
        local s = sources[i]
        rows[i] = { kind = "links", parts = s.parts, map = s.map, x = s.x, y = s.y,
            label = s.npc and ns.Links.To("npc", s.npc).text }
    end
    if #rows == 0 then rows[1] = { kind = "text", text = "No source recorded yet." } end
    return rows
end

local function known(id)
    local data = ns.Data
    return data and data.items and id ~= nil and data.items[id] ~= nil
end

UI.RegisterPage("item", {
    title = function(id)
        if known(id) then return ns.Recipes.ItemName(id) end
        return "Item " .. tostring(id)
    end,
    build = function(parent)
        local S, L = ns.Theme.space, ns.Theme.layout
        local f = ns.List.Page(parent)
        f.icon = ns.Widgets.Icon(f.header, nil)
        f.icon:SetPoint("TOPLEFT", f.header, "TOPLEFT", S.s, -L.cardPad)
        f:SetTextLeft(S.s + L.icon + S.s)
        return f
    end,
    show = function(f, id)
        local view = ns.EntityView.Item(id, ns.State.Get())
        if not view.known then
            f:Fill(id, nil, NOT_RECORDED)
            return
        end
        f.icon:SetItem(id)
        f.lines[1]:SetText(view.haveText)
        local facts = { view.price or "Price not recorded yet" }
        if view.req then facts[2] = view.req end
        f.lines[2]:SetText(table.concat(facts, DOT))
        local items = {}
        ns.List.Section(items, "WHERE TO GET IT", sourceRows(view.sources))
        ns.List.Section(items, "MADE BY", recipeRows(view.madeBy))
        ns.List.Section(items, "USED IN", recipeRows(view.usedIn))
        f:Fill(id, items)
    end,
    wowhead = function(id)
        if known(id) then return UI.WowheadURL("item", id) end
        return nil
    end,
})
