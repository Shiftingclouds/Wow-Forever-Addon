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
        local n = list[i].n
        rows[i] = { kind = "item", item = list[i].item, note = n .. (n == 1 and " node" or " nodes") }
    end
    return rows
end

-- The way to the zone: rows of real steps (flight paths, boats, the last
-- walk), and the header line. A zone you simply walk to has no steps: the line
-- says already which way and how far, and gets the minutes.
local function wayThere(view, state)
    local place = { map = view.id, x = view.center.x, y = view.center.y, name = view.title }
    local route = not view.here and ns.Travel.To(place, state) or nil
    if not route then return {}, view.directions end
    local step = #route.steps == 1 and route.steps[1]
    if not (step and step.kind == "walk" and view.directions:find(" yards%.$")) then
        return ns.Travel.Rows(place, state, route), view.directions
    end
    if route.minutes == 0 then return {}, view.directions end
    local minutes = route.minutes .. (route.minutes == 1 and " minute" or " minutes")
    return {}, view.directions:gsub("%.$", "") .. " (" .. minutes .. " on foot)."
end

local GROUPS = {
    { key = "trainer", chip = "Trainers", heading = "Trainers" },
    { key = "vendor", chip = "Vendors", heading = "Vendors" },
    { key = "creature", chip = "Creatures", heading = "Creatures" },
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
        local function add(label, key)
            local c = ns.Widgets.Chip(f.header, label, function()
                f.filter = key
                ns.UI.Refresh()
            end)
            c.key = key
            f.chips[#f.chips + 1] = c
        end
        add("All", "all")
        for _, g in ipairs(GROUPS) do add(g.chip, g.key) end
        function f:Arrange()
            local top = L.cardPad + 2 * L.line + S.xs
            local high = ns.Fit.Flow(self.header, self.chips, S.s, top, self.header:GetWidth() - 2 * S.s, S.xs, L.button + S.xs)
            self.header:SetHeight(top + high - S.xs + L.cardPad)
        end
        f:Arrange()
        ns.Fit.Live(f, f.Arrange)
        return f
    end,
    show = function(f, id)
        if f.shownID ~= id then f.filter = "all" end   -- another zone starts on everything
        local state = ns.State.Get()
        local view = ns.EntityView.Zone(id, state)
        if not view then
            f.mapButton:SetPlace(nil, nil, nil, nil)
            f:Fill(id, nil, NOT_RECORDED)
            return
        end
        f.subLine:SetParts(view.subParts)
        local steps, directions = wayThere(view, state)
        f.lines[2]:SetText(directions)
        f.mapButton:SetPlace(id, view.center.x, view.center.y, view.title)
        for _, c in ipairs(f.chips) do c:MarkSelected(c.key == f.filter) end
        local items = {}
        if f.filter == "all" then
            for i = 1, #steps do items[#items + 1] = steps[i] end
            ns.List.Section(items, "Gathering here", gatherRows(view.gather))
        end
        for _, g in ipairs(GROUPS) do
            if f.filter == "all" or f.filter == g.key then
                ns.List.Section(items, g.heading .. " (" .. view.groups[g.key] .. ")", npcRows(view.npcs, g.key))
            end
        end
        if view.more > 0 and (f.filter == "all" or f.filter == "creature") then
            items[#items + 1] = { kind = "text", text = view.more
                .. (view.more == 1 and " more creature is" or " more creatures are") .. " recorded here and not listed." }
        end
        if #items == 0 then items[1] = { kind = "text", text = "Nothing of that kind is recorded here." } end
        f:Fill(id, items)
    end,
})
