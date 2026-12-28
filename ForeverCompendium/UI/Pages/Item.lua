local ADDON, ns = ...

-- The item page: how many you have and the price; where to get it, the
-- recipes that make it and the recipes that use it. Every name is a link.
-- The "used in" list knows the character: each recipe says whether they know
-- it, can learn it, or need more skill, and two chips switch between the uses
-- at their skill (shown first) and every use.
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

-- Rows for the recipes that use the item; onlyMine keeps those the character
-- knows or can learn at their skill.
local function useRows(recipes, onlyMine)
    local rows = {}
    for i = 1, #recipes do
        local r = recipes[i]
        if r.atMySkill or not onlyMine then
            local parts = { { text = r.name, page = "recipe", id = r.spell } }
            if r.profession then
                parts[2] = { text = DOT }
                parts[3] = { text = r.profession, page = "profession", id = r.skillLine }
            end
            rows[#rows + 1] = { kind = "links", parts = parts, note = r.note }
        end
    end
    return rows
end

local function sourceRows(sources)
    local rows = {}
    for i = 1, #sources do
        local s = sources[i]
        local linked
        for j = 1, #s.parts do linked = linked or s.parts[j].page end
        if not linked then
            rows[i] = { kind = "text", text = s.text .. (s.reach and DOT .. s.reach or ""), grade = s.grade }
        else
            rows[i] = { kind = "links", wrap = true, parts = s.parts, note = s.reach, grade = s.grade, map = s.map, x = s.x, y = s.y,
                label = s.npc and ns.Links.To("npc", s.npc).text }
        end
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
        -- which uses to list: at the character's skill, or all of them
        f.chips = {}
        f.chips[2] = ns.Widgets.Chip(f.header, "All uses", function()
            f.onlyMine = false
            ns.UI.Refresh()
        end)
        f.chips[2]:SetPoint("BOTTOMRIGHT", f.header, "BOTTOMRIGHT", -S.s, L.cardPad)
        f.chips[1] = ns.Widgets.Chip(f.header, "At my skill", function()
            f.onlyMine = true
            ns.UI.Refresh()
        end)
        f.chips[1]:SetPoint("RIGHT", f.chips[2], "LEFT", -S.xs, 0)
        f.collect = ns.Widgets.Chip(f.header, "Collect 20", function()
            local id = f.shownID
            UI.SideCards.Collect(id, ns.Goals.Want(id) and 0 or 20)
            ns.UI.Refresh()
        end)
        f.collect:SetPoint("TOPRIGHT", f.header, "TOPRIGHT", -S.s, -L.cardPad)
        f.sell = ns.Widgets.Chip(f.header, "Vendor: as usual", function()
            ns.Selling.NextMark(f.shownID)
            ns.UI.Refresh()
        end)
        f.sell:SetPoint("RIGHT", f.collect, "LEFT", -S.xs, 0)
        return f
    end,
    show = function(f, id)
        local view = ns.EntityView.Item(id, ns.State.Get())
        if not view.known then
            for _, c in ipairs(f.chips) do c:Hide() end
            f.collect:Hide()
            f.sell:Hide()
            f:Fill(id, nil, NOT_RECORDED)
            return
        end
        -- another item starts on the uses at the character's skill, when there are any
        if f.shownID ~= id then f.onlyMine = true end
        local canNarrow = view.usedInMine > 0 and view.usedInMine < #view.usedIn
        local onlyMine = f.onlyMine and view.usedInMine > 0
        for i, c in ipairs(f.chips) do
            c:SetShown(canNarrow)
            c:MarkSelected((i == 1) == onlyMine)
        end
        local want = ns.Goals.Want(id)
        f.collect:Show()
        f.collect:SetLabel(want and "Collecting " .. want or "Collect 20")
        f.collect:MarkSelected(want ~= nil)
        local mark = ns.Selling.Mark(id)
        f.sell:Show()
        f.sell:SetLabel(mark == "sell" and "Vendor: always" or mark == "keep" and "Vendor: never" or "Vendor: as usual")
        f.sell:MarkSelected(mark ~= nil)
        f.icon:SetItem(id)
        f.lines[1]:SetText(view.haveText)
        local facts = { view.price or "Price not recorded yet" }
        if view.req then facts[2] = view.req end
        f.lines[2]:SetText(table.concat(facts, DOT))
        local items = {}
        -- what every addon says about it, in one place
        local advice = ns.Verdict.For(id)
        if advice then
            local rows = { { kind = "text", text = advice.text } }
            for _, line in ipairs(advice.lines) do rows[#rows + 1] = { kind = "text", text = line.from .. ": " .. line.text } end
            ns.List.Section(items, "What to do with it", rows)
        end
        local sources = sourceRows(view.sources)
        if ns.Data.farms and ns.Data.farms[id] then
            table.insert(sources, 1, { kind = "links", parts = {
                { text = "Compare farming spots", page = "farms", id = id },
            } })
        end
        if view.reach then table.insert(sources, 1, { kind = "text", text = view.reach, grade = view.grade }) end
        ns.List.Section(items, "Where to get it", sources)
        ns.List.Section(items, "Made by", recipeRows(view.madeBy))
        local heading = "Used in (" .. #view.usedIn .. ")"
        if onlyMine and canNarrow then
            heading = "Used in, at your skill (" .. view.usedInMine .. " of " .. #view.usedIn .. ")"
        end
        ns.List.Section(items, heading, useRows(view.usedIn, onlyMine and canNarrow))
        f:Fill(id, items)
    end,
    wowhead = function(id)
        if known(id) then return UI.WowheadURL("item", id) end
        return nil
    end,
})
