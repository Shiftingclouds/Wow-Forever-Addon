local ADDON, ns = ...

-- The dungeon pages: the list of every dungeon by level, and one dungeon's
-- page with every boss in order (which way each is from the one before, and
-- a tip), the map of each floor with the route, and the entrance on the
-- world map. Inside that dungeon the map also shows where you stand and
-- which bosses are done.
local UI = ns.UI

local DOT = " \194\183 "
local NOT_RECORDED = "Nothing recorded for this dungeon yet."
local KIND = { rare = " (rare)", optional = " (optional)" }

-- The levels are the ones the game's Group Finder suggests; without them
-- (suggested = false) the ones of the route data.
local function levels(low, high, suggested)
    if low == high then return (suggested and "Suggested level " or "Level ") .. low end
    return (suggested and "Suggested levels " or "Levels ") .. low .. "-" .. high
end

-- The list of dungeons ---------------------------------------------------------------------

UI.RegisterPage("dungeons", {
    favourite = false,
    recent = false,
    title = function() return "Dungeons" end,
    build = function(parent)
        local f = CreateFrame("Frame", nil, parent)
        f.list = ns.List.Entries(f)
        f.list:SetAllPoints(f)
        return f
    end,
    show = function(f)
        local items = {}
        for _, row in ipairs(ns.Dungeon.List()) do
            if row.suggested and #items == 0 then
                items[1] = { kind = "text", text = "The levels are the ones the game's Group Finder suggests." }
            end
            items[#items + 1] = { kind = "links",
                parts = { { text = row.name, page = "dungeon", id = row.key } },
                note = levels(row.low, row.high) }
        end
        if #items == 0 then items[1] = { kind = "text", text = "No dungeons recorded yet." } end
        f.list:SetItems(items)
    end,
})

-- One dungeon --------------------------------------------------------------------------------

local function stepRows(view)
    local rows = {}
    for _, step in ipairs(view.steps) do
        local text = step.index .. ". " .. step.name .. (KIND[step.kind] or "")
        if step.done then text = text .. DOT .. "done" end
        rows[#rows + 1] = { kind = "text", text = text }
        if step.go then rows[#rows + 1] = { kind = "text", text = "   Go: " .. step.go } end
        if not step.floor then
            rows[#rows + 1] = { kind = "text", text = "   The exact place is not recorded." }
        end
        if step.note then rows[#rows + 1] = { kind = "text", text = "   " .. step.note } end
    end
    return rows
end

-- The map takes just under half the page's width when the window has been
-- made bigger, as long as it still fits under the header; the steps take the
-- rest. At the window's first size it is MAP_WIDTH wide.
local MAP_WIDTH, MAP_SHARE = 330, 0.47
local STACK, STEPS_LEAST, MAP_LEAST = 640, 130, 150

local function layout(f)
    local S, L = ns.Theme.space, ns.Theme.layout
    -- a narrow page has the map over the steps, as wide as the page, and only where the steps keep a part
    if f:GetWidth() < STACK then
        local w = f:GetWidth() - L.scrollBar - S.xs
        local chips = ns.Fit.Flow(f, f.floorChips, 0, f.header:GetHeight() + S.s, w, S.xs, L.button + S.xs)
        local left = f:GetHeight() - f.header:GetHeight() - S.s - chips
        local mapWidth = math.floor(math.min(w, (left - math.max(STEPS_LEAST, left * .45)) / UI.DungeonMap.ASPECT))
        f.noMap = mapWidth < MAP_LEAST
        for _, chip in ipairs(f.floorChips) do chip:SetAlpha(f.noMap and 0 or 1) end
        f.map:SetShown(not f.noMap)
        f.list:ClearAllPoints()
        f.list:SetPoint("BOTTOMRIGHT", f, "BOTTOMRIGHT", 0, 0)
        if f.noMap then
            f.list:SetPoint("TOPLEFT", f.header, "BOTTOMLEFT", 0, 0)
            return
        end
        f.map:Resize(mapWidth)
        f.map:ClearAllPoints()
        f.map:SetPoint("TOP", f.header, "BOTTOM", 0, -(S.s + chips))
        f.list:SetPoint("TOPLEFT", f.header, "BOTTOMLEFT", 0, -(S.s + chips + f.map:GetHeight() + S.s))
        return
    end
    f.noMap = false
    for _, chip in ipairs(f.floorChips) do chip:SetAlpha(1) end
    local room = f:GetHeight() - L.pageHeader - L.button - 2 * S.s
    local width = math.min(f:GetWidth() * MAP_SHARE, room / UI.DungeonMap.ASPECT)
    width = math.floor(math.max(MAP_WIDTH, width))

    -- Keep the floor names in reading order. A wide, short window may
    -- have room for a wider row of buttons than for the map below it.
    local x, y = 0, 0
    for i = 1, #f.view.floors do
        local chip = f.floorChips[i]
        if x > 0 and x + chip:GetWidth() > width then
            x, y = 0, y + L.button + S.xs
        end
        chip:ClearAllPoints()
        chip:SetPoint("TOPLEFT", f.header, "BOTTOMRIGHT", x - width, -S.s - y)
        x = x + chip:GetWidth() + S.xs
    end
    local mapWidth = math.min(width, math.floor((room - y) / UI.DungeonMap.ASPECT))
    f.map:Resize(mapWidth)
    f.map:ClearAllPoints()
    f.map:SetPoint("TOPRIGHT", f.header, "BOTTOMRIGHT", (mapWidth - width) / 2, -(L.button + 2 * S.s + y))
    f.list:ClearAllPoints()
    f.list:SetPoint("TOPLEFT", f.header, "BOTTOMLEFT", 0, 0)
    f.list:SetPoint("BOTTOMRIGHT", f, "BOTTOMRIGHT", -(width + S.m), 0)
end

local function drawMap(f)
    local view = f.view
    local floor = view.floors[f.floorIndex] or view.floors[1]
    for i, chip in ipairs(f.floorChips) do chip:MarkSelected(i == f.floorIndex) end
    if floor then f.map:Draw(view, floor.map) end
end

UI.RegisterPage("dungeon", {
    title = function(id)
        local rec = ns.Dungeon.Get(id)
        return rec and rec.name or ("Dungeon " .. tostring(id))
    end,
    build = function(parent)
        local W, S, L = ns.Widgets, ns.Theme.space, ns.Theme.layout
        local f = ns.List.Page(parent)
        f.mapButton = W.MapButton(f.header)   -- the entrance, on the world map
        f.mapButton:SetPoint("TOPRIGHT", f.header, "TOPRIGHT", -S.s, -L.cardPad)
        -- forget the run of the dungeon you are in
        f.again = W.Chip(f.header, "Start over", function() UI.DungeonGuide.StartOver() end)
        f.again:SetPoint("BOTTOMRIGHT", f.header, "BOTTOMRIGHT", -S.s, L.cardPad)
        -- the steps on the left, the map on the right
        f.map = UI.DungeonMap.Create(f, MAP_WIDTH)
        f.floorChips = {}
        f.floorIndex = 1
        return f
    end,
    show = function(f, id)
        local view = ns.Dungeon.Preview(id)
        if not view then
            f.map:Hide()
            f.again:Hide()
            f.mapButton:SetPlace(nil, nil, nil, nil)
            for _, chip in ipairs(f.floorChips) do chip:Hide() end
            f:Fill(id, nil, NOT_RECORDED)
            return
        end
        local rec = ns.Dungeon.Get(id)
        local inside = ns.Dungeon.Current() == id
        f.view = view
        if f.shownID ~= id or f.floorFor ~= view.target then
            -- another dungeon, or another next stop: show the floor it is on. Until
            -- then the floor the player has picked stays.
            f.floorIndex, f.floorFor = 1, view.target
            for i, floor in ipairs(view.floors) do
                if floor.map == view.floor then f.floorIndex = i end
            end
        end
        local lv = rec.suggested or rec.levels or {}
        f.lines[1]:SetText(levels(lv[1] or 0, lv[2] or lv[1] or 0, rec.suggested ~= nil) .. DOT
            .. ns.Dungeon.Bosses(view.total))
        f.lines[2]:SetText(inside and (view.done .. " of " .. view.total .. " done this run")
            or (UI.DungeonGuide.Enabled() and "The guide opens by itself when you walk in."
                or "The dungeon guide is off in Settings."))
        f.again:SetShown(inside and view.started)
        local e = rec.entrance
        f.mapButton:SetPlace(e and e.map, e and e.x, e and e.y, rec.name .. " entrance")

        for i, floor in ipairs(view.floors) do
            local chip = f.floorChips[i]
            if not chip then
                chip = ns.Widgets.Chip(f, "", function(self)
                    f.floorIndex = self.index
                    drawMap(f)
                end)
                chip.index = i
                f.floorChips[i] = chip
            end
            chip:SetLabel((ns.Dungeon.FloorName(rec, floor.map)))
            chip:Show()
        end
        for i = #view.floors + 1, #f.floorChips do f.floorChips[i]:Hide() end
        f.map:Show()
        layout(f)
        drawMap(f)

        local items = {}
        -- real steps to the entrance, unless you are inside already
        if not inside then
            if e and e.map then
                for _, row in ipairs(ns.Travel.Rows({ map = e.map, x = e.x, y = e.y, name = "the entrance of " .. rec.name },
                    ns.State.Get())) do
                    items[#items + 1] = row
                end
            end
            local note = e and e.note or (not e and "The entrance is not recorded.")
            if note then
                if #items == 0 then items[1] = { kind = "heading", text = "Entrance" } end
                items[#items + 1] = { kind = "text", text = note }
            end
        end
        ns.List.Section(items, "Bosses, in order", stepRows(view))
        local hints = {}
        for _, tip in ipairs((ns.Dungeon.Tips(id))) do   -- lettered as on the map
            hints[#hints + 1] = { kind = "text", text = tip.letters .. ". " .. tip.text }
        end
        ns.List.Section(items, "Good to know", hints)
        f:Fill(id, items)
    end,
})
