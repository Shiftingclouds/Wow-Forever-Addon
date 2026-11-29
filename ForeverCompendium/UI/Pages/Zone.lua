local ADDON, ns = ...

-- The zone page: levels and continent, directions from where you stand,
-- what can be gathered here, and the trainers, vendors and creatures here,
-- each with a line saying what it is for (what a vendor sells, what a
-- creature drops), those useful to the character's professions first. Chips
-- narrow the page to one group. Every name is a link. A section with nothing
-- in it is left out. No Wowhead address.
local UI = ns.UI

local NOT_RECORDED = "Nothing recorded for this zone yet."

local function gatherRows(list)
    local rows = {}
    for i = 1, #list do
        rows[i] = { kind = "item", item = list[i].item, note = tostring(list[i].n) .. " nodes" }
    end
    return rows
end

local GROUPS = {
    { key = "trainer", chip = "Trainers", heading = "TRAINERS" },
    { key = "vendor", chip = "Vendors", heading = "VENDORS" },
    { key = "creature", chip = "Creatures", heading = "CREATURES" },
}

-- The rows of one group: the name (a link), then what it is for.
local function npcRows(list, group)
    local rows = {}
    for i = 1, #list do
        local n = list[i]
        if n.group == group then
            local parts = { { text = n.name, page = "npc", id = n.npc } }
            if n.what and n.what ~= "" then parts[2] = { text = "   " .. n.what } end
            rows[#rows + 1] = { kind = "links", parts = parts }
        end
    end
    return rows
end

UI.RegisterPage("zone", {
    title = function(id)
        local data = ns.Data
        local rec = data and data.maps and id ~= nil and data.maps[id]
        return rec and rec.name or ("Map " .. tostring(id))
    end,
    build = function(parent)
        local S, L = ns.Theme.space, ns.Theme.layout
        local f = ns.List.Page(parent)
        f.mapButton = ns.Widgets.MapButton(f.header)
        f.mapButton:SetPoint("TOPRIGHT", f.header, "TOPRIGHT", -S.s, -L.cardPad)
        -- the header lines end where the button begins, so it never covers them
        for i, fs in ipairs(f.lines) do
            fs:ClearAllPoints()
            fs:SetPoint("TOPLEFT", f.header, "TOPLEFT", S.s, -L.cardPad - (i - 1) * L.line)
            fs:SetPoint("RIGHT", f.mapButton, "LEFT", -S.s, 0)
        end
        -- levels and continent, with the continent as a link
        f.lines[1]:Hide()
        f.subLine = ns.Widgets.LinkText(f.header, nil)
        f.subLine:SetPoint("TOPLEFT", f.header, "TOPLEFT", S.s, -L.cardPad)
        f.subLine:SetPoint("RIGHT", f.mapButton, "LEFT", -S.s, 0)
        -- chips: everything, or one group
        f.header:SetHeight(2 * L.cardPad + 2 * L.line + L.button + S.xs)
        f.chips, f.filter = {}, "all"
        local x = S.s
        local function add(label, key)
            local c = ns.Widgets.Chip(f.header, label, function()
                f.filter = key
                ns.UI.Refresh()
            end)
            c.key = key
            c:SetPoint("BOTTOMLEFT", f.header, "BOTTOMLEFT", x, L.cardPad)
            x = x + c:GetWidth() + S.xs
            f.chips[#f.chips + 1] = c
        end
        add("All", "all")
        for _, g in ipairs(GROUPS) do add(g.chip, g.key) end
        return f
    end,
    show = function(f, id)
        if f.shownID ~= id then f.filter = "all" end   -- another zone starts on everything
        local view = ns.EntityView.Zone(id, ns.State.Get())
        if not view then
            f.mapButton:SetPlace(nil, nil, nil, nil)
            f:Fill(id, nil, NOT_RECORDED)
            return
        end
        f.subLine:SetParts(view.subParts)
        f.lines[2]:SetText(view.directions)
        f.mapButton:SetPlace(id, view.center.x, view.center.y, view.title)
        for _, c in ipairs(f.chips) do c:MarkSelected(c.key == f.filter) end
        local items = {}
        if f.filter == "all" then
            -- real steps from where you stand: flight paths, boats, the last walk
            if not view.here then
                for _, row in ipairs(ns.Travel.Rows({ map = id, x = view.center.x, y = view.center.y, name = view.title },
                    ns.State.Get())) do
                    items[#items + 1] = row
                end
            end
            ns.List.Section(items, "GATHERING HERE", gatherRows(view.gather))
        end
        for _, g in ipairs(GROUPS) do
            if f.filter == "all" or f.filter == g.key then
                ns.List.Section(items, g.heading .. " (" .. view.groups[g.key] .. ")", npcRows(view.npcs, g.key))
            end
        end
        if #items == 0 then items[1] = { kind = "text", text = "Nothing of that kind is recorded here." } end
        f:Fill(id, items)
    end,
})
