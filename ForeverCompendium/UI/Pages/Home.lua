local ADDON, ns = ...

-- The home page (navigation: Suggested), the Favourites and Recent lists,
-- and the search results. Home shows the suggestions as large cards above
-- the favourites and recents.
local UI = ns.UI

local KIND_LABEL = { recipe = "Recipe", item = "Item", profession = "Profession", npc = "Creature",
    zone = "Zone", dungeon = "Dungeon" }
local SEARCH_LIMIT = 100

-- Lua list of { page, id } entries -> link list items.
local function entryItems(entries)
    local items = {}
    for i = 1, #entries do
        local e = entries[i]
        items[i] = { text = UI.EntryName(e.page, e.id), page = e.page, id = e.id, note = KIND_LABEL[e.page] }
    end
    return items
end

-- A heading, an empty-list line and a link list filling the rest of column.
local function section(column, headingText, emptyText, page)
    local W, S = ns.Widgets, ns.Theme.space
    local heading = W.Heading(column, headingText)
    heading:SetPoint("TOPLEFT", column, "TOPLEFT", S.m, -S.m)
    local more = W.Chip(column, "View all", function() UI.Open(page) end)
    more:SetPoint("TOPRIGHT", column, "TOPRIGHT", -S.s, -S.s)
    local list = ns.List.Links(column)
    list.more = more
    list:SetPoint("TOPLEFT", column, "TOPLEFT", S.xs, -ns.Theme.layout.header)
    list:SetPoint("BOTTOMRIGHT", column, "BOTTOMRIGHT", -S.xs, -S.s)
    list.empty = W.Text(column, emptyText, true)
    list.empty:SetPoint("TOPLEFT", list, "TOPLEFT", S.s, -S.xs)
    -- held inside the column: the sentence wraps instead of running into the next one
    list.empty:SetPoint("RIGHT", list, "RIGHT", -S.s, 0)
    list.empty:SetWordWrap(true)
    list.explore = W.Button(column, page == "favourites" and "Browse recipes" or "Find a farm", function()
        if page == "favourites" then UI.Open("crafting") else UI.Farms.Open("farm") end
    end)
    list.explore:SetPoint("TOPLEFT", list, "TOPLEFT", S.s, -3 * ns.Theme.layout.line)
    return list
end

local function fill(list, items)
    list:SetItems(items)
    list.empty:SetShown(#items == 0)
    if list.explore then
        list.explore:SetShown(#items == 0)
        list.more:SetShown(#items > 0)
    end
end

local FAVOURITES_EMPTY = "No favourites yet. Use the Favourite button on a page to add it here."
local RECENT_EMPTY = "Nothing viewed yet."
local CARDS = 3

-- A large suggestion card: a panel with the suggestion's title; a click
-- opens its page.
local function card(parent)
    local W, S = ns.Widgets, ns.Theme.space
    local c = CreateFrame("Button", nil, parent)
    c.shape = W.Rounded(c, "card", "panel", "edgeTop")
    c:SetHeight(ns.Theme.layout.card)
    c:RegisterForClicks("LeftButtonUp")
    c.label = W.Heading(c, "")
    c.symbol = W.Symbol(c, "professions", 36, "accent")
    c.symbol:SetPoint("LEFT", c, "LEFT", S.s, 0)
    c.arrow = W.Symbol(c, "arrow", 15)
    c.arrow:SetPoint("RIGHT", c, "RIGHT", -S.s, 0)
    c.bar = W.Progress(c)
    c.bar:SetPoint("BOTTOMLEFT", c, "BOTTOMLEFT", 52, S.s)
    c.bar:SetPoint("BOTTOMRIGHT", c, "BOTTOMRIGHT", -S.m, S.s)
    c.bar:SetHeight(4)
    c.label:SetWordWrap(false)
    c.label:SetPoint("LEFT", c.symbol, "RIGHT", S.s, 4)
    c.label:SetPoint("RIGHT", c.arrow, "LEFT", -S.xs, 4)
    c:SetScript("OnEnter", function(self)
        self.shape:Color("panelAlt", "accent")
        W.VertexColor(self.arrow, "accent")
    end)
    c:SetScript("OnLeave", function(self)
        self.shape:Color("panel", "edgeTop")
        W.VertexColor(self.arrow, "textDim")
    end)
    c:SetScript("OnClick", function(self)
        if self.page then ns.UI.Open(self.page, self.id) end
    end)
    return c
end

-- The pin gets a permanent place above the suggestions. Only one action
-- competes for attention, and no button on this page performs a craft.
local function takeStep(p)
    local plan = p.plan
    local step = plan.next
    local source = step and step.source
    if p.waypoint then
        ns.Waypoint.Show(source.map, source.x, source.y, ns.Links.To("npc", source.npc).text)
    elseif source and source.recipe then
        UI.OpenComponent(source.recipe, step.count)
    elseif p.farmable then
        UI.Open("farms", step.item)
    elseif step and not (source and source.kind == "stock") then
        UI.Open("item", step.item)
    else
        UI.Open("recipe", plan.spell)
    end
end

local function planPanel(parent)
    local W, S, L = ns.Widgets, ns.Theme.space, ns.Theme.layout
    local p = W.Panel(parent, "panelAlt")
    p:SetPoint("TOPLEFT", parent, "TOPLEFT", 0, 0)
    p:SetPoint("TOPRIGHT", parent, "TOPRIGHT", 0, 0)
    p:SetHeight(L.plan)
    p.progress = W.Progress(p)
    p.progress:SetWidth(L.ruler + S.xl)
    p.progress:SetPoint("TOPRIGHT", p, "TOPRIGHT", -S.l, -(L.header + S.s))
    p.summary = W.Text(p, "")
    p.summary:SetPoint("BOTTOMRIGHT", p.progress, "TOPRIGHT", 0, S.s)
    p.open = CreateFrame("Button", nil, p)
    p.open:SetPoint("TOPLEFT", p, "TOPLEFT", S.l, -S.m)
    p.open:SetPoint("TOPRIGHT", p, "TOPRIGHT", -p.progress:GetWidth() - 2 * S.l, -S.m)
    p.open:SetHeight(L.header + S.s)
    p.open:SetScript("OnClick", function() UI.Open("recipe", p.plan.spell) end)
    p.icon = W.Icon(p.open, nil)
    p.icon:SetSize(L.header, L.header)
    p.icon:SetPoint("LEFT", p.open, "LEFT", 0, 0)
    p.caption = W.Text(p.open, "")
    W.Font(p.caption, "strong", "small")
    W.TextColor(p.caption, "accent")
    p.title = W.Heading(p.open, "")
    W.Font(p.title, "heading", "title")
    p.title:SetWordWrap(false)
    p.open:SetScript("OnEnter", function() W.TextColor(p.title, "accent") end)
    p.open:SetScript("OnLeave", function() W.TextColor(p.title, "text") end)

    local box = W.Panel(p, "bg")
    box:SetPoint("TOPLEFT", p, "TOPLEFT", S.s, -(L.header + S.xl + S.xs))
    box:SetPoint("BOTTOMRIGHT", p, "BOTTOMRIGHT", -S.s, S.s)
    box.shape:Color(nil, "border")
    p.action = W.RedButton(box, "", function() takeStep(p) end)
    p.action:SetPoint("RIGHT", box, "RIGHT", -S.m, 0)
    p.action.minWidth = L.professionCol
    p.tag = W.Tag(box)
    p.tag:SetPoint("TOPLEFT", box, "TOPLEFT", S.m, -S.m)
    p.item = W.ItemButton(box, nil)
    p.item:SetPoint("LEFT", p.tag, "RIGHT", S.s, 0)
    W.Font(p.item.name, "strong", "heading")
    p.ready = W.Heading(box, "")
    p.ready:SetPoint("TOPLEFT", box, "TOPLEFT", S.m, -S.m)
    W.TextColor(p.ready, "good")
    p.where = W.LinkText(box, nil)
    p.where:SetPoint("BOTTOMLEFT", box, "BOTTOMLEFT", S.m, S.s)
    p.where:SetPoint("RIGHT", p.action, "LEFT", -S.m, 0)
    return p
end

local function showPlan(p, plan)
    local W, S, L = ns.Widgets, ns.Theme.space, ns.Theme.layout
    p.plan = plan
    p:SetShown(plan ~= nil)
    if not plan then return end
    p.icon:SetShown(plan.makes ~= nil)
    if plan.makes then p.icon:SetItem(plan.makes) end
    local inset = plan.makes and L.header + S.m or 0
    p.caption:ClearAllPoints()
    p.caption:SetPoint("TOPLEFT", p.open, "TOPLEFT", inset, 0)
    p.title:ClearAllPoints()
    p.title:SetPoint("BOTTOMLEFT", p.open, "BOTTOMLEFT", inset, 0)
    p.title:SetPoint("RIGHT", p.open, "RIGHT", 0, 0)
    p.caption:SetText("PINNED  \194\183  " .. plan.crafts .. (plan.crafts == 1 and " CRAFT" or " CRAFTS"))
    p.title:SetText(plan.name)
    p.summary:SetText(plan.total == 0 and "No materials required"
        or (plan.ready .. " of " .. plan.total .. (plan.total == 1 and " material ready" or " materials ready")))
    p.progress:Set(plan.total > 0 and plan.ready / plan.total or 1)
    W.VertexColor(p.progress.fill, plan.next and "accent" or "good")
    local step = plan.next
    p.tag:SetShown(step ~= nil)
    p.item:SetShown(step ~= nil)
    p.ready:SetShown(step == nil)
    p.waypoint = false
    p.farmable = false
    if step then
        local source = step.source
        p.waypoint = source and source.map and source.x and source.y and source.npc
        p.farmable = not p.waypoint and not (source and (source.kind == "stock" or source.recipe))
            and ns.Data.farms and ns.Data.farms[step.item]
        p.action:SetLabel(p.waypoint and "Show on map" or
            (source and source.recipe and "How to make") or
            (p.farmable and "Find farms") or
            (source and source.kind == "stock" and "View recipe") or "View item")
        p.tag:Set(step.count .. " short", false)
        p.item:SetItem(step.item)
        p.item:SetMaxWidth(math.max(1, p:GetWidth() - p.action:GetWidth() - p.tag:GetWidth() - 4 * S.l))
        local parts = source and ns.Links.Parts(source) or { { text = "No source recorded yet." } }
        if source and source.kind == "vendor" and (source.price or 0) > 0 then
            parts[#parts + 1] = { text = "  \194\183  " .. ns.Prices.Format(source.price * step.count) .. " total" }
        end
        p.where:SetParts(parts)
    else
        p.ready:SetText(plan.total == 0 and "No materials required" or "All materials are in your bags")
        p.action:SetLabel(plan.known and "View recipe" or "How to learn")
        local profession = ns.Links.To("profession", plan.skillLine)
        p.where:SetParts(plan.known and profession.page and
            { { text = "Open " }, profession, { text = " in game to craft." } }
            or { { text = plan.known and "Open your profession window to craft." or "Check how to learn this recipe." } })
    end
end

-- The local guide occupies the pin's space until the player chooses a batch.
local function localPanel(parent)
    local W, S, L = ns.Widgets, ns.Theme.space, ns.Theme.layout
    local p = W.Panel(parent, "panelAlt")
    p:SetPoint("TOPLEFT", parent, "TOPLEFT", 0, 0)
    p:SetPoint("TOPRIGHT", parent, "TOPRIGHT", 0, 0)
    p:SetHeight(L.plan)
    p.picture = W.Symbol(p, "valley", L.plan - S.s, "accent")
    p.picture:SetPoint("RIGHT", p, "RIGHT", -S.m, 0)
    p.caption = W.Caption(p, "", "accent")
    p.caption:SetPoint("TOPLEFT", p, "TOPLEFT", S.l, -S.m)
    p.title = W.Heading(p, "")
    W.Font(p.title, "heading", "title")
    p.title:SetPoint("TOPLEFT", p.caption, "BOTTOMLEFT", 0, -S.xs)
    p.title:SetPoint("RIGHT", p.picture, "LEFT", -S.l, 0)
    p.title:SetWordWrap(false)
    p.detail = W.LinkText(p, nil)
    p.detail:SetPoint("TOPLEFT", p.title, "BOTTOMLEFT", 0, -S.s)
    p.detail:SetPoint("RIGHT", p.picture, "LEFT", -S.m, 0)
    p.main = W.RedButton(p, "Find farms", function()
        if p.dungeon then UI.Open("dungeon", p.dungeon)
        else UI.Farms.Open("farm", "", p.nearby) end
    end)
    p.main:SetPoint("BOTTOMLEFT", p, "BOTTOMLEFT", S.l, S.l)
    p.more = W.Button(p, "Zone guide", function()
        if p.dungeon then UI.DungeonGuide.Lost()
        elseif p.zone then UI.Open("zone", p.zone)
        else UI.Farms.Open("sell") end
    end)
    p.more:SetPoint("LEFT", p.main, "RIGHT", S.s, 0)
    return p
end

local function showLocal(p, state)
    local z = state.zone or {}
    local map = ns.Data.maps and ns.Data.maps[z.map]
    local nearby = not z.inInstance and ns.Farms.Nearby(z.map)
    p.dungeon = z.inInstance and ns.Dungeon.Current() or nil
    p.zone = map and z.map or nil
    p.nearby = nearby and nearby.count > 0 or false
    p.picture:SetSymbol(p.dungeon and "gate" or "valley")
    if p.dungeon then
        local run = ns.Dungeon.View()
        p.caption:SetText("IN THIS DUNGEON")
        p.title:SetText(run.title)
        local detail = run.step and ("Next   " .. run.step.name) or
            (run.complete and "Dungeon complete" or "Explore the floor maps")
        p.detail:SetParts({ { text = detail } })
        p.main:SetLabel("Dungeon map")
        p.more:SetLabel("I'm lost")
    else
        p.caption:SetText(p.nearby and ("IN THIS ZONE   /   " .. nearby.count
            .. (nearby.count == 1 and " MATERIAL" or " MATERIALS")) or "FARMS & GOLD")
        p.title:SetText(p.nearby and (map and map.name or z.name) or "Find a farming spot")
        local parts = {}
        if p.nearby then
            for i, id in ipairs(nearby.examples) do
                if i > 1 then parts[#parts + 1] = { text = "   \194\183   " } end
                parts[#parts + 1] = ns.Links.To("item", id)
            end
        else
            parts[1] = { text = "Search by material, creature or zone, then pin a spot on your map." }
        end
        p.detail:SetParts(parts)
        p.main:SetLabel(p.nearby and "Nearby farms" or "Browse farms")
        p.more:SetLabel(p.zone and "Zone guide" or "Sell materials")
    end
end

-- Only the cards in use share the width.
local function layoutCards(f)
    local S, L = ns.Theme.space, ns.Theme.layout
    local top = L.plan + S.s
    local count = math.max(1, f.count or 0)
    local width = math.max(1, (f:GetWidth() - (count - 1) * S.s) / count)
    for i, c in ipairs(f.cards) do
        c:ClearAllPoints()
        c:SetPoint("TOPLEFT", f, "TOPLEFT", (i - 1) * (width + S.s), -top)
        c:SetWidth(width)
        if c.fullTitle then
            c.label:SetText(c.fullTitle)
            if c.shortTitle and ns.Widgets.TextWidth(c.label) > c.label:GetWidth() then
                c.label:SetText(c.shortTitle)
            end
        end
        if c.bar:IsShown() then c.bar:Set(c.bar.fraction) end
    end
    if (f.count or 0) > 0 then top = top + L.card + S.m end
    f.hint:SetShown(not f.plan.plan)
    if not f.plan.plan then top = top + L.line + S.m end
    f.columns:ClearAllPoints()
    f.columns:SetPoint("TOPLEFT", f, "TOPLEFT", 0, -top)
    f.columns:SetPoint("BOTTOMRIGHT", f, "BOTTOMRIGHT", 0, 0)
end

UI.RegisterPage("home", {
    title = function() return "Suggested" end,
    build = function(parent)
        local S, L = ns.Theme.space, ns.Theme.layout
        local f = CreateFrame("Frame", nil, parent)
        f.plan = planPanel(f)
        f.localGuide = localPanel(f)
        f.cards = {}
        for i = 1, CARDS do f.cards[i] = card(f) end
        f.hint = ns.Widgets.LinkText(f, { { text = "Choose a recipe", page = "crafting" },
            { text = " and pin it to track materials here." } })
        f.hint:SetPoint("TOPLEFT", f, "TOPLEFT", 0, -(L.plan + S.s + L.card + S.m))
        f.hint:SetPoint("TOPRIGHT", f, "TOPRIGHT", 0, -(L.plan + S.s + L.card + S.m))
        local columns = CreateFrame("Frame", nil, f)
        f.columns = columns
        local left = ns.Widgets.Panel(columns)
        left:SetPoint("TOPLEFT", columns, "TOPLEFT", 0, 0)
        left:SetPoint("BOTTOMRIGHT", columns, "BOTTOM", -S.xs, 0)
        local right = ns.Widgets.Panel(columns)
        right:SetPoint("TOPLEFT", columns, "TOP", S.xs, 0)
        right:SetPoint("BOTTOMRIGHT", columns, "BOTTOMRIGHT", 0, 0)
        f.favourites = section(left, "Favourites", FAVOURITES_EMPTY, "favourites")
        f.recents = section(right, "Recent", RECENT_EMPTY, "recent")
        f:SetScript("OnSizeChanged", layoutCards)
        return f
    end,
    show = function(f)
        local list = ns.Suggest.For(ns.State.Get())
        local plan
        f.count = 0
        for _, s in ipairs(list) do
            if s.plan then
                plan = s.plan
            else
                f.count = f.count + 1
                local c = f.cards[f.count]
                c.page, c.id = s.page, s.id
                c.fullTitle, c.shortTitle = s.title, s.shortTitle
                c.symbol:SetSymbol(s.page, s.id)
                local prof = s.page == "profession" and ns.State.Profession(s.id)
                c.bar:SetShown(prof and prof.max > 0 or false)
                if prof and prof.max > 0 then c.bar:Set(prof.skill / prof.max) end
                c:Show()
            end
        end
        for i = f.count + 1, #f.cards do f.cards[i]:Hide() end
        showPlan(f.plan, plan)
        f.localGuide:SetShown(not plan)
        if not plan then showLocal(f.localGuide, ns.State.Get()) end
        layoutCards(f)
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
        f.filters = {}
        local prev
        for _, pair in ipairs({ {"all", "All"}, {"item", "Items"}, {"recipe", "Recipes"},
                {"profession", "Professions"}, {"npc", "Creatures"}, {"zone", "Zones"}, {"dungeon", "Dungeons"} }) do
            local key = pair[1]
            local tab = ns.Widgets.Tab(f, pair[2], function()
                f.filter = key
                f:Results(true)
            end)
            if prev then tab:SetPoint("LEFT", prev, "RIGHT", 3, 0)
            else tab:SetPoint("TOPLEFT", f, "TOPLEFT", 0, 0) end
            prev, f.filters[key] = tab, tab
        end
        f.count = ns.Widgets.Caption(f, "")
        f.count:SetPoint("TOPRIGHT", f, "TOPRIGHT", -8, -6)
        f.list = ns.List.Links(f)
        f.list:SetPoint("TOPLEFT", f, "TOPLEFT", 0, -34)
        f.list:SetPoint("BOTTOMRIGHT", f, "BOTTOMRIGHT", 0, 0)
        f.list.empty = ns.Widgets.Text(f, "", true)
        f.list.empty:SetPoint("TOPLEFT", f.list, "TOPLEFT", 8, -8)
        f.list.empty:SetPoint("TOPRIGHT", f.list, "TOPRIGHT", -8, -8)
        function f:Results(reset)
            local kind = self.filter ~= "all" and self.filter or nil
            local items = {}
            for i, hit in ipairs(ns.Search.Find(self.shownText, SEARCH_LIMIT + 1, kind)) do
                items[i] = { text = hit.name, note = KIND_LABEL[hit.kind], page = hit.kind, id = hit.id }
            end
            local more = #items > SEARCH_LIMIT
            if more then items[#items] = nil end
            self.count:SetText(more and (SEARCH_LIMIT .. "+") or tostring(#items))
            for key, tab in pairs(self.filters) do tab:MarkSelected(self.filter == key) end
            self.list.empty:SetText(kind and "No matches in this category. Try All or change the search."
                or ("Nothing matches \"" .. self.shownText .. "\"."))
            fill(self.list, items)
            if reset then self.list:ScrollToTop() end
        end
        return f
    end,
    show = function(f, text)
        local reset = f.shownText ~= text
        if reset then f.shownText, f.filter = text, "all" end
        if reset or f.source ~= ns.Data then
            f.source = ns.Data
            f:Results(true)
        else
            f.list:Refresh()
        end
    end,
})
