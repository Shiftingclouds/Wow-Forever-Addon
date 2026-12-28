local ADDON, ns = ...

-- The home page (navigation: Suggested), the Favourites and Recent lists,
-- and the search results. Home shows, from top to bottom: one large card about
-- what you had open last or what you pinned, your professions with what to do next in
-- each, and tiles of the favourites and recents.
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

local FAVOURITES_EMPTY = "Nothing saved yet. Use the Favourite button on any page to keep it here."
local RECENT_EMPTY = "Pages you open will be listed here."
local CARDS = 3

-- A page's list: its rows, or the sentence and the button of an empty one.
local function fill(list, items)
    list:SetItems(items)
    list.empty:SetShown(#items == 0)
    if list.explore then
        list.explore:SetShown(#items == 0 and not list.folded)
        list.more:SetShown(#items > 0 and not list.folded)
    end
end

-- Favourites and Recent ---------------------------------------------------------------------

local HEAD = 34

-- A card of dim sky with a heading and tiles; empty, a sentence and a way on.
local function section(column, x, y, headingText, emptyText, page)
    local W, S, L = ns.Widgets, ns.Theme.space, ns.Theme.layout
    column.sky = W.Sky(column, "dim", x, y)
    W.Rim(column, 10)
    local grid = W.Tiles(column)
    grid.column = column
    grid.heading = W.Label(column, headingText, "story", "popHead", "text")
    grid.more = W.PopButton(column, "View all", "round", function() UI.Open(page) end)
    grid.more:SetPoint("TOPRIGHT", column, "TOPRIGHT", -L.tileGap, -S.xs)
    grid.empty = W.Label(column, emptyText, "calm", "popBody", "text")
    grid.empty:SetWordWrap(true)
    grid.explore = W.PopButton(column, page == "favourites" and "Browse recipes" or "Find a farm", "quiet", function()
        if page == "favourites" then UI.Open("crafting") else UI.Farms.Open("farm") end
    end)
    grid.explore:SetPoint("TOPLEFT", grid.empty, "BOTTOMLEFT", 0, -S.m)
    -- open: tiles under the heading; folded: small pictures beside it
    function grid:Arrange(folded)
        self:ClearAllPoints()
        self.heading:ClearAllPoints()
        self.empty:ClearAllPoints()
        if folded then
            self.heading:SetPoint("LEFT", column, "LEFT", S.m, 0)
            self:SetPoint("TOPLEFT", column, "TOPLEFT", 2 * S.m + math.ceil(W.TextWidth(self.heading)), -L.tileGap)
            self.empty:SetPoint("LEFT", self, "LEFT", 0, 0)
        else
            self.heading:SetPoint("TOPLEFT", column, "TOPLEFT", S.s + 2, -S.xs)
            self:SetPoint("TOPLEFT", column, "TOPLEFT", L.tileGap, -HEAD)
            self.empty:SetPoint("TOPLEFT", self, "TOPLEFT", S.l, -S.xl)
        end
        self:SetPoint("BOTTOMRIGHT", column, "BOTTOMRIGHT", -L.tileGap, L.tileGap)
        self.empty:SetPoint("RIGHT", self, "RIGHT", folded and 0 or -S.l, 0)
        self.empty:SetText(folded and "Nothing yet." or emptyText)
        self:Fold(folded)
    end
    grid:Arrange(false)
    return grid
end

-- The professions ------------------------------------------------------------------------------

local NARROW = 300        -- a card under this width has its number beside the bar

local function card(parent)
    local W, S, L = ns.Widgets, ns.Theme.space, ns.Theme.layout
    local c = CreateFrame("Button", nil, parent)
    c.shape = W.Rounded(c, "card10", "panel", "border")
    c:RegisterForClicks("LeftButtonUp")
    c.icon = W.GlowIcon(c, L.profIcon)
    c.symbol = c.icon.picture
    c.icon:SetPoint("LEFT", c, "LEFT", S.s, 0)
    c.label = W.Label(c, "", "story", "popItem", "text")
    c.label:SetWordWrap(false)
    c.number = W.Label(c, "", "calm", "popSmall", "textDim")
    c.number:SetWordWrap(false)
    c.step = W.Label(c, "", "calm", "popBody", "text")
    c.step:SetWordWrap(true)
    c.arrow = W.Symbol(c, "arrow", 15)
    c.arrow:SetPoint("TOPRIGHT", c, "TOPRIGHT", -S.m, -S.m)
    c.bar = W.Progress(c)
    c.bar:SetHeight(L.progress - 1)
    c:SetScript("OnEnter", function(self)
        self.shape:Color("panelAlt", "accent")
        W.VertexColor(self.arrow, "accent")
    end)
    local function rest(self)
        self.shape:Color("panel", "border")
        W.VertexColor(self.arrow, "textDim")
    end
    c:SetScript("OnLeave", rest)
    c:SetScript("OnHide", rest)
    c:SetScript("OnClick", function(self)
        if self.page then UI.Open(self.page, self.id) end
    end)
    c.trim = W.Trim(c, 2, false, 10)
    W.Rim(c, 10)
    c.icon:Follow(c)
    return c
end

-- Lay a card out for its width: name, number, what to do next and the bar, in the
-- middle of its height. Folded only the name, the number and the bar are left.
local function placeCard(c, width, folded)
    local W, S, L, size = ns.Widgets, ns.Theme.space, ns.Theme.layout, ns.Theme.size
    local height = folded and L.foldRow or L.card
    c:SetSize(width, height)
    local narrow = width < NARROW
    local icon = (folded and L.foldRow - S.m) or (narrow and L.foldRow) or L.profIcon
    c.icon:Resize(icon)
    c.arrow:SetShown(not narrow)
    local left = icon + (narrow and 2 or 2.5) * S.s
    local room = width - left - S.m
    local number = math.ceil(W.TextWidth(c.number)) + 1
    local bar = c.hasBar
    local nameRoom = narrow and room or room - number - S.s - 2 * S.m
    W.FitText(c.label, "story", { "popItem", "popButton" }, nameRoom)
    local rows = 0
    c.step:SetShown(not folded)
    if not folded then
        local stepRoom = narrow and room or room - S.s
        local lines, words = 0, c.step:GetText() or ""
        c.step:SetWidth(0)
        for _ in ipairs(ns.List.WrapText(words, stepRoom, function(text)
            c.step:SetText(text)
            return W.TextWidth(c.step)
        end)) do lines = lines + 1 end
        c.step:SetText(words)
        c.step:SetWidth(stepRoom)
        rows = math.min(lines, 2)
        c.step:SetHeight(rows * (size.popBody + 2))
    end
    -- beside the bar the number needs a row of its own height
    local barHigh = bar and (narrow and size.popSmall + S.xs or L.progress + S.xs) or 0
    local total = size.popItem + rows * (size.popBody + 2) + barHigh
    local y = math.max(1, math.floor((height - total) / 2))
    c.label:ClearAllPoints()
    c.label:SetPoint("TOPLEFT", c, "TOPLEFT", left, -y)
    c.step:ClearAllPoints()
    c.step:SetPoint("TOPLEFT", c, "TOPLEFT", left, -(y + size.popItem + 1))
    local barY = height - y - (narrow and (size.popSmall + L.progress) / 2 or L.progress)
    c.number:ClearAllPoints()
    c.bar:ClearAllPoints()
    if narrow then
        c.number:SetPoint("RIGHT", c, "TOPRIGHT", -S.s, -(barY + 2))
        c.bar:SetWidth(math.max(1, room - number - S.xs))
    else
        c.number:SetPoint("LEFT", c.label, "RIGHT", S.s, -2)
        c.bar:SetWidth(room)
    end
    c.bar:SetPoint("TOPLEFT", c, "TOPLEFT", left, -barY)
    c.bar:SetShown(bar)
    if bar then c.bar:Set(c.bar.fraction) end
end

local function fillCard(c, s, state)
    local prof = s.page == "profession" and ns.State.Profession(s.id)
    c.page, c.id = s.page, s.id
    c.icon:SetPainted(prof and ns.Widgets.ProfessionArt(s.id) or "crafting")
    c.label:SetText(prof and (ns.Links.To("profession", s.id).page and ns.Links.To("profession", s.id).text
        or prof.name) or s.title)
    c.hasBar = prof and prof.max > 0 or false
    c.number:SetText(c.hasBar and (prof.skill .. " of " .. prof.max) or "")
    if c.hasBar then c.bar.fraction = prof.skill / prof.max end
    c.step:SetText(prof and ns.Suggest.NextStep(s.id, state) or "Find something to make.")
end

-- The card at the top -----------------------------------------------------------------------------

-- The bright sky with an edge that always runs. The page you had open last is at the top (owner's wish,
-- 2026-12-28: "farming spots should not be the main thing"), what you pinned under it, and inside a dungeon its map.
local function topCard(parent)
    local W = ns.Widgets
    local p = CreateFrame("Frame", nil, parent)
    p:SetPoint("TOPLEFT", parent, "TOPLEFT", 0, 0)
    p:SetPoint("TOPRIGHT", parent, "TOPRIGHT", 0, 0)
    p:SetHeight(ns.Theme.layout.plan)
    p.sky = W.Sky(p, "lit", 60, 96)
    p.trim = W.Trim(p, 2, true, 10)
    return p
end

local LINKS = { font = "calm", size = "popBody", color = "text", link = "link", over = "white",
    underline = "btnBorderHover", height = 20 }
local function linkStyle()
    local style = {}
    for k, v in pairs(LINKS) do style[k] = v end
    return style
end

-- A pinned recipe ------------------------------------------------------------------------------------

-- The one thing to do now. No button on this page performs a craft.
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

local MOST_STARS, COUNT_WIDTH, STEP_HEIGHT = 8, 210, 62

-- Where to get it: up to three pieces beside each other, each with a small picture.
-- What is too long for that is one text of two rows. Method: Set(list of { art = a
-- painted picture, parts = link parts }, room) returns how many rows it takes.
local function whereLine(parent)
    local W, S, L = ns.Widgets, ns.Theme.space, ns.Theme.layout
    local line = CreateFrame("Frame", nil, parent)
    line.entries = {}
    local lead = L.mini + S.xs + 1
    local function entry(i, art, parts, room)
        local e = line.entries[i]
        if not e then
            e = CreateFrame("Frame", nil, line)
            e.icon = W.GlowIcon(e, L.mini)
            e.icon:SetPoint("TOPLEFT", e, "TOPLEFT", 0, 0)
            e.icon:Follow(e)
            e.text = W.Words(e, linkStyle())
            e.text:SetPoint("TOPLEFT", e, "TOPLEFT", lead, 0)
            line.entries[i] = e
        end
        e.icon:SetPainted(art)
        local high = e.text:Set(parts, room - lead)
        e:SetSize(lead + e.text.wide, high)
        e:Show()
        return e
    end
    function line:Set(list, room)
        local x, rows = 0, 1
        for i, piece in ipairs(list) do
            local e = entry(i, piece.art, piece.parts, room)
            e:ClearAllPoints()
            e:SetPoint("TOPLEFT", self, "TOPLEFT", x, 0)
            x = x + e:GetWidth() + S.l
            rows = math.max(rows, e:GetHeight() / LINKS.height)
        end
        local count = #list
        if count > 1 and (x - S.l > room or rows > 1) then
            local parts = {}
            for i, piece in ipairs(list) do
                if i > 1 then parts[#parts + 1] = { text = ", " } end
                for _, part in ipairs(piece.parts or { piece }) do parts[#parts + 1] = part end
            end
            count, rows = 1, entry(1, list[1].art, parts, room):GetHeight() / LINKS.height
        end
        for i = count + 1, #self.entries do self.entries[i]:Hide() end
        self:SetSize(room, rows * LINKS.height)
        return rows
    end
    return line
end

local SOURCE_ART = { drop = "npc", skin = "skinning", vendor = "npc", craft = "recipe", gather = "zone",
    stock = "item" }

local function whereEntries(step)
    local source = step.source
    if not source then return { { art = "search", parts = { { text = "No source recorded yet." } } } } end
    local list = {}
    if source.kind == "vendor" and source.npc then
        list[1] = { art = "npc", parts = { ns.Links.To("npc", source.npc) } }
        if source.map and ns.Links.To("zone", source.map).page then
            list[2] = { art = "zone", parts = { ns.Links.To("zone", source.map) } }
        end
        if (source.price or 0) > 0 then
            list[#list + 1] = { art = "gold",
                parts = { { text = ns.Prices.Format(source.price * step.count) .. " total" } } }
        end
    else
        list[1] = { art = SOURCE_ART[source.kind] or "item", parts = ns.Links.Parts(source) }
    end
    return list
end

local function planPanel(parent)
    local W, S, L = ns.Widgets, ns.Theme.space, ns.Theme.layout
    local p = topCard(parent)
    p.open = CreateFrame("Button", nil, p)
    p.open:SetPoint("TOPLEFT", p, "TOPLEFT", S.l + S.xs, -S.m)
    p.open:SetPoint("TOPRIGHT", p, "TOPRIGHT", -(COUNT_WIDTH + 2 * S.l), -S.m)
    p.open:SetHeight(L.stepIcon)
    p.icon = W.GlowIcon(p.open, L.stepIcon)
    p.icon:SetPoint("LEFT", p.open, "LEFT", 0, 0)
    p.icon:Follow(p.open)
    p.title = W.Label(p.open, "", "story", "pinTitle", "text")
    p.title:SetWordWrap(false)
    p.caption = W.Label(p.open, "", "calm", "popBody", "text")
    p.open:SetScript("OnClick", function() UI.Open("recipe", p.plan.spell) end)
    p.open:HookScript("OnEnter", function() W.TextColor(p.title, "missName") end)
    p.open:HookScript("OnLeave", function() W.TextColor(p.title, "text") end)

    p.summary = W.Label(p, "", "calm", "popBody", "text")
    p.summary:SetPoint("TOPRIGHT", p, "TOPRIGHT", -(S.xl - 1), -(S.m + S.xs))
    p.stars = {}
    for i = 1, MOST_STARS do
        p.stars[i] = W.Star(p, L.mini)
        p.stars[i]:SetPoint("TOPRIGHT", p, "TOPRIGHT", -(S.xl - 1) - (i - 1) * (L.mini + S.xs), -(S.m + S.xl + 2))
    end
    p.progress = W.Progress(p)
    p.progress:SetWidth(COUNT_WIDTH - S.l)
    p.progress:SetPoint("TOPRIGHT", p, "TOPRIGHT", -(S.xl - 1), -(S.m + S.xl + S.s))

    local box = CreateFrame("Frame", nil, p)
    p.box = box
    box:SetPoint("BOTTOMLEFT", p, "BOTTOMLEFT", S.l, S.m)
    box:SetPoint("BOTTOMRIGHT", p, "BOTTOMRIGHT", -S.l, S.m)
    box:SetHeight(STEP_HEIGHT)
    box.sky = W.Sky(box, "dim", 420, 30)
    box.sky.shape:Color(nil, "btnBorder")
    W.Rim(box, 10)
    p.stepIcon = W.GlowIcon(box, L.stepIcon)
    p.stepIcon:SetPoint("LEFT", box, "LEFT", S.s, 0)
    p.action = W.MainButton(box, "", function() takeStep(p) end)
    p.action:SetPoint("RIGHT", box, "RIGHT", -S.m, 0)
    p.item = W.ItemName(box)
    p.item:SetPoint("LEFT", box, "TOPLEFT", S.s + L.stepIcon + S.m, -(S.l + 2))
    p.stepIcon:Follow(p.item)
    p.need = W.NeedTag(box)
    p.need:SetPoint("LEFT", p.item, "RIGHT", S.m, 0)
    p.ready = W.Label(box, "", "story", "popHead", "starHave")
    p.ready:SetPoint("LEFT", box, "TOPLEFT", S.s + L.stepIcon + S.m, -(S.l + 2))
    p.where = whereLine(box)
    p.where:SetPoint("BOTTOMLEFT", box, "BOTTOMLEFT", S.s + L.stepIcon + S.m, S.s - 2)
    return p
end

-- In a narrow page the count goes under the name, and the button under the step.
local function shapePlan(p, narrow)
    local S, L = ns.Theme.space, ns.Theme.layout
    if p.narrow == narrow then return end
    p.narrow = narrow
    p.open:SetPoint("TOPRIGHT", p, "TOPRIGHT", narrow and -S.l or -(COUNT_WIDTH + 2 * S.l), -S.m)
    p.summary:ClearAllPoints()
    p.stepIcon:ClearAllPoints()
    p.action:ClearAllPoints()
    p.where:ClearAllPoints()
    local under = narrow and L.mainButton + S.s or 0
    p.where:SetPoint("BOTTOMLEFT", p.box, "BOTTOMLEFT", S.s + L.stepIcon + S.m, S.s - 2 + under)
    if narrow then
        p.summary:SetPoint("RIGHT", p.open, "BOTTOMRIGHT", 0, S.s)
        p.stepIcon:SetPoint("TOPLEFT", p.box, "TOPLEFT", S.s, -(S.s - 2))
        p.action:SetPoint("BOTTOMRIGHT", p.box, "BOTTOMRIGHT", -S.s, S.s)
    else
        p.summary:SetPoint("TOPRIGHT", p, "TOPRIGHT", -(S.xl - 1), -(S.m + S.xs))
        p.stepIcon:SetPoint("LEFT", p.box, "LEFT", S.s, 0)
        p.action:SetPoint("RIGHT", p.box, "RIGHT", -S.m, 0)
    end
end

local function showPlan(p, plan)
    local W, S, L = ns.Widgets, ns.Theme.space, ns.Theme.layout
    p.plan = plan
    p:SetShown(plan ~= nil)
    if not plan then return end
    local narrow = p:GetWidth() < ns.Fit.NARROW
    shapePlan(p, narrow)
    local beside = narrow and 0 or nil              -- what the button takes from the step's room
    -- the recipe
    if plan.makes then p.icon:SetItem(plan.makes) else p.icon:SetPainted(W.ProfessionArt(plan.skillLine)) end
    local left = L.stepIcon + S.m
    p.title:SetText(plan.name)
    W.FitText(p.title, "story", { "pinTitle", "popName", "navHead", "popButton" }, p.open:GetWidth() - left)
    p.title:ClearAllPoints()
    p.title:SetPoint("LEFT", p.open, "TOPLEFT", left, -S.l)
    p.caption:SetText("Pinned: making " .. plan.crafts)
    p.caption:ClearAllPoints()
    p.caption:SetPoint("LEFT", p.open, "BOTTOMLEFT", left, S.s)
    -- how much of it is there
    p.summary:SetText(plan.total == 0 and "No materials required"
        or (plan.ready .. " of " .. plan.total .. (plan.total == 1 and " material ready" or " materials ready")))
    local stars = plan.total <= MOST_STARS
    for i, star in ipairs(p.stars) do
        star:SetShown(stars and i <= plan.total and not narrow)
        -- they are placed from the right, and the full ones come first
        if stars and i <= plan.total then star:Set(plan.total - i < plan.ready and "have" or "lack") end
    end
    p.progress:SetShown(not stars and not narrow)
    p.progress:Set(plan.total > 0 and plan.ready / plan.total or 1)
    W.VertexColor(p.progress.fill, plan.next and "accent" or "good")
    -- the next thing to get
    local step = plan.next
    p.item:SetShown(step ~= nil)
    p.ready:SetShown(step == nil)
    p.need:Set(step and step.count or 0)
    p.waypoint = false
    p.farmable = false
    local rows
    if step then
        local source = step.source
        p.waypoint = source and source.map and source.x and source.y and source.npc
        p.farmable = not p.waypoint and ns.Sources.Farmed(step.item, source)
        p.action:SetPicture(p.waypoint and "pin" or nil)
        p.action:SetLabel(p.waypoint and "Show on map" or
            (source and source.recipe and "How to make") or
            (p.farmable and "Find farms") or
            (source and source.kind == "stock" and "View recipe") or "View item")
        p.stepIcon:SetItem(step.item)
        local room = p.box:GetWidth() - (beside or p.action:GetWidth()) - L.stepIcon - S.s - 3 * S.m
        p.item:Set(step.item, room - p.need:GetWidth() - S.m, { "popTitle", "popItem", "popButton", "popBody" })
        rows = p.where:Set(whereEntries(step), room)
    else
        p.stepIcon:SetPainted(W.ProfessionArt(plan.skillLine))
        p.ready:SetText(plan.total == 0 and "No materials required" or "All materials are in your bags")
        p.action:SetPicture(nil)
        p.action:SetLabel(plan.known and "View recipe" or "How to learn")
        local profession = ns.Links.To("profession", plan.skillLine)
        rows = p.where:Set({ { art = plan.known and "crafting" or "recipe", parts = plan.known and profession.page and
            { { text = "Open " }, profession, { text = " in game to craft." } }
            or { { text = plan.known and "Open your profession window to craft." or "Check how to learn this recipe." } }
        } }, p.box:GetWidth() - (beside or p.action:GetWidth()) - L.stepIcon - S.s - 3 * S.m)
    end
    local box = STEP_HEIGHT + (rows - 1) * LINKS.height + (narrow and L.mainButton + S.s or 0)
    p.box:SetHeight(box)
    p:SetHeight(math.max(L.plan, S.m + L.stepIcon + S.m + box + S.m))
end

-- Where you left off ---------------------------------------------------------------------------------

-- What a page is, in a few words.
local FACT = {}
local function levels(low, high)
    if not low then return nil end
    return low == (high or low) and "level " .. low or "levels " .. low .. "-" .. high
end
function FACT.recipe(id)
    local r = ns.Recipes.Get(id)
    local prof = r and ns.Links.To("profession", r.skillLine)
    return prof and prof.page and prof.text or nil
end
function FACT.item(id)
    local have = ns.Counts.Have(id)
    return have.bags + have.bank > 0 and have.bags .. " in your bags, " .. have.bank .. " in the bank" or nil
end
function FACT.profession(id)
    local p = ns.State.Profession(id)
    return p and p.max > 0 and p.skill .. " of " .. p.max or nil
end
function FACT.npc(id)
    local r = ns.Data.npcs[id]
    return levels(r.min, r.max)
end
function FACT.zone(id)
    local r = ns.Data.maps[id]
    return levels(r.low, r.high)
end
function FACT.dungeon(id)
    local r = ns.Data.dungeons[id]
    return r.levels and levels(r.levels[1], r.levels[2])
end

-- The last page that is still known; ours to show again.
local function lastEntry()
    for _, e in ipairs(ns.Nav.Recents()) do
        if ns.Related.Known(e.page, e.id) then return e end
    end
end

-- Names with a small picture each, on so many rows as asked for. Method: Set(entries, room, most) returns how
-- high they are; what does not fit is left out.
local ROW = 24
local function relatedLine(parent)
    local W, S, L = ns.Widgets, ns.Theme.space, ns.Theme.layout
    local line = CreateFrame("Frame", nil, parent)
    line.entries = {}
    local lead = L.mini + S.xs + 1
    function line:Set(entries, room, most)
        local x, row, n = 0, 1, 0
        for _, it in ipairs(entries) do
            local e = self.entries[n + 1]
            if not e then
                e = CreateFrame("Frame", nil, self)
                e.icon = W.GlowIcon(e, L.mini)
                e.icon:SetPoint("TOPLEFT", e, "TOPLEFT", 0, 0)
                e.icon:Follow(e)
                e.text = W.Words(e, linkStyle())
                e.text:SetPoint("TOPLEFT", e, "TOPLEFT", lead, 0)
                self.entries[n + 1] = e
            end
            local high = e.text:Set({ { text = UI.EntryName(it.page, it.id), page = it.page, id = it.id } }, room - lead)
            local wide = lead + e.text.wide
            local nx, nrow = x, row
            if x > 0 and x + wide > room then nx, nrow = 0, row + 1 end
            if high <= LINKS.height and nrow <= most then
                x, row, n = nx, nrow, n + 1
                e.page, e.id = it.page, it.id
                W.DressIcon(e.icon, it.page, it.id)
                e:SetSize(wide, LINKS.height)
                e:ClearAllPoints()
                e:SetPoint("TOPLEFT", self, "TOPLEFT", x, -(row - 1) * ROW)
                e:Show()
                x = x + wide + S.m
            end
        end
        for i = n + 1, #self.entries do self.entries[i]:Hide() end
        self.count = n
        local high = n > 0 and row * ROW or 0
        self:SetSize(room, math.max(1, high))
        return high
    end
    return line
end

-- The card with the painting: the page you had open last with what belongs to it, or, inside a dungeon
-- without a map, the dungeon.
local function leadPanel(parent)
    local W, S = ns.Widgets, ns.Theme.space
    local p = topCard(parent)
    p.scene = W.Scene(p)
    p.picture = p.scene.picture
    p.caption = W.Label(p, "Where you left off", "calm", "popSmall", "textDim")
    p.caption:SetPoint("TOPLEFT", p, "TOPLEFT", S.l + 2, -S.s)
    p.title = W.Label(p, "", "story", "heroTitle", "text")
    p.title:SetWordWrap(false)
    p.detail = W.Words(p, linkStyle())
    p.related = relatedLine(p)
    p.main = W.MainButton(p, "Open it again", function()
        if p.dungeon then UI.Open("dungeon", p.dungeon)
        elseif p.entry then UI.Open(p.entry.page, p.entry.id)
        else UI.Open("crafting") end
    end)
    p.more = W.PopButton(p, "Find farms", "quiet", function()
        if p.dungeon then UI.DungeonGuide.Lost()
        elseif p.entry then UI.Open("farms", p.entry.id)
        else UI.Open("leveling") end
    end)
    p.more:SetPoint("LEFT", p.main, "RIGHT", S.s + 2, 0)
    return p
end

local CAPTION = 14                              -- how much the name stands lower for the words over it

-- close: with a pinned recipe under it, so it has no painting and one row of related things.
local function showLead(p, entry, close)
    local W, S, L = ns.Widgets, ns.Theme.space, ns.Theme.layout
    p.dungeon = ns.State.Get().zone and ns.State.Get().zone.inInstance and ns.Dungeon.Current() or nil
    p.entry = not p.dungeon and entry or nil
    p.close = close
    p.scene:SetScene(p.dungeon and "gate" or "valley")
    -- beside the painting; in a narrow page in its place
    local narrow = p:GetWidth() < ns.Fit.NARROW
    p.scene:SetShown(not narrow and not p.low and not close)
    local room = p:GetWidth() - (p.scene:IsShown() and 2 * L.scene or 0) - 2 * S.l
    local down = p.entry and CAPTION or 0
    p.caption:SetShown(p.entry ~= nil)
    p.title:ClearAllPoints()
    p.title:SetPoint("LEFT", p, "TOPLEFT", S.l + 2, -(S.xl + S.s + down))
    local y = 2 * S.xl + S.xs + down
    p.detail:ClearAllPoints()
    p.detail:SetPoint("TOPLEFT", p, "TOPLEFT", S.l + 2, -y)
    local related = {}
    if p.dungeon then
        local run = ns.Dungeon.View()
        p.title:SetText(run.title)
        p.detail:Set({ { text = run.step and ("Next: " .. run.step.name) or
            (run.complete and "Dungeon complete" or "Explore the floor maps") } }, room)
        p.main:SetLabel("Full guide")
        p.more:SetLabel("I'm lost")
        p.more:Show()
    elseif p.entry then
        p.title:SetText(UI.EntryName(entry.page, entry.id))
        local fact = FACT[entry.page] and FACT[entry.page](entry.id)
        p.detail:Set({ { text = KIND_LABEL[entry.page] .. (fact and "  \194\183  " .. fact or "") } }, room)
        p.main:SetLabel("Open it again")
        p.more:SetLabel("Find farms")
        p.more:SetShown(entry.page == "item" and ns.Data.farms ~= nil and ns.Data.farms[entry.id] ~= nil)
        related = ns.Related.For(entry.page, entry.id, ns.State.Get())
    else
        p.title:SetText("Welcome")
        p.detail:Set({ { text = "What you open waits for you here, with what belongs to it." } }, room)
        p.main:SetLabel("Browse recipes")
        p.more:SetLabel("Leveling")
        p.more:Show()
    end
    W.FitText(p.title, "story", { "heroTitle", "pageTitle", "popHead", "popButton" }, room - (close and not narrow and p.main:GetWidth() + S.l or 0))
    y = y + p.detail:GetHeight() + S.xs
    p.related:ClearAllPoints()
    p.related:SetPoint("TOPLEFT", p, "TOPLEFT", S.l + 2, -y)
    local high = p.related:Set(related, room, close and not narrow and 1 or 2)
    p.related:SetShown(high > 0)
    y = y + (high > 0 and high + S.xs or 0)
    p.main:ClearAllPoints()
    if close and not narrow then                -- the button beside the name
        p.main:SetPoint("TOPRIGHT", p, "TOPRIGHT", -(p.more:IsShown() and p.more:GetWidth() + S.l + S.s + 2 or S.l), -S.m)
        p:SetHeight(y + S.xs)
    else
        p.main:SetPoint("BOTTOMLEFT", p, "BOTTOMLEFT", S.l + 2, S.m)
        p:SetHeight(math.max(L.plan, y + S.xs + L.mainButton + S.m))
    end
end

-- The dungeon you are in ------------------------------------------------------------------------------------

local STEP_ROW = 16
local MAP_TOP, MAP_EDGE = 72, 4                 -- the map inside its card
local HANDLE = 20                               -- between the card and what is under it, for the handle
local SMALL_MAP, SMALL_SHARE = 250, 0.42        -- the card with the sections open: at least, and of the page

local function dungeonPanel(parent, onHandle)
    local W, S = ns.Widgets, ns.Theme.space
    local p = topCard(parent)
    p.more = W.PopButton(p, "I'm lost", "quiet", function() UI.DungeonGuide.Lost() end)
    p.more:SetPoint("TOPRIGHT", p, "TOPRIGHT", -S.l, -S.m)
    p.main = W.MainButton(p, "Full guide", function() UI.Open("dungeon", p.key) end)
    p.main:SetPoint("RIGHT", p.more, "LEFT", -(S.s + 2), 0)
    p.title = W.Label(p, "", "story", "mapTitle", "text")
    p.title:SetWordWrap(false)
    p.title:SetPoint("LEFT", p, "TOPLEFT", S.l + 2, -(S.xl + S.xs))
    p.floorName = W.Label(p, "", "story", "popItem", "link")
    p.floorName:SetWordWrap(false)
    p.floorName:SetPoint("LEFT", p.title, "RIGHT", S.m, -3)
    p.step = W.Label(p, "", "calm", "popBody", "text")
    p.step:SetWordWrap(false)
    p.step:SetPoint("LEFT", p, "TOPLEFT", S.l + 2, -(2 * S.xl + S.s))
    p.map = UI.DungeonMap.Create(p, 1)
    p.map.names, p.map.topDown, p.map.markerHint = true, true, UI.DungeonGuide.PICK
    p.map.onMarker = UI.DungeonGuide.Pick
    p.map.card.shape:Color("bg", "bg")
    p.map:SetPoint("TOPLEFT", p, "TOPLEFT", MAP_EDGE, -MAP_TOP)
    p.handle = W.PopButton(p, "", "handle", onHandle)
    p.handle:SetFrameLevel(p:GetFrameLevel() + 20)
    p.handle:SetPoint("CENTER", p, "BOTTOM", 0, 0)
    return p
end

local function showDungeon(p, view, height)
    local W, S = ns.Widgets, ns.Theme.space
    p.key = view.key
    p:SetHeight(height)
    local narrow = p:GetWidth() < ns.Fit.NARROW
    local room = p:GetWidth() - p.main:GetWidth() - p.more:GetWidth() - 4 * S.l
    p.title:SetText(view.title)
    local wide = W.FitText(p.title, "story", { "mapTitle", "popHead" }, room)
    local floor = ns.Dungeon.FloorName(ns.Dungeon.Get(view.key), view.floor)
    p.floorName:SetText(floor or "")
    p.floorName:SetWidth(0)
    -- beside the name where there is room for it, and only when it says something new
    p.floorName:SetShown(floor ~= nil and floor ~= view.title and wide + S.m + W.TextWidth(p.floorName) <= room)
    local top = MAP_TOP + (narrow and STEP_ROW or 0)
    p.map:SetPoint("TOPLEFT", p, "TOPLEFT", MAP_EDGE, -top)
    p.map:Fit(p:GetWidth() - 2 * MAP_EDGE, height - top - MAP_EDGE)
    p.map:Draw(view, view.floor)
    local say = UI.DungeonGuide.Direction(view)
    if view.step and not p.map.nextNamed then say = "Next: " .. view.step.name .. ". " .. say end
    p.step:SetText(say)
    p.step:ClearAllPoints()
    if narrow then                      -- the whole width, on two rows if it has to be
        W.Font(p.step, "calm", "body")
        p.step:SetPoint("TOPLEFT", p, "TOPLEFT", S.l + 2, -(2 * S.xl - 1))
        ns.Fit.Text(p.step, p:GetWidth() - 2 * S.l, STEP_ROW - 1, 2)
    else
        p.step:SetHeight(0)
        p.step:SetWordWrap(false)
        p.step:SetPoint("LEFT", p, "TOPLEFT", S.l + 2, -(2 * S.xl + S.s))
        W.FitText(p.step, "calm", { "popBody", "body" }, room)
    end
end

-- The page ------------------------------------------------------------------------------------------------

local HINT = { { text = "Choose a recipe", page = "crafting" }, { text = " and pin it to track its materials here." } }

local function bigMap()
    return ns.DB().bigMap ~= false
end

local CARD_LEAST = 225                          -- a profession card narrower than this goes to the next row
local SECTION_LEAST = 150                       -- how high Favourites and Recent are at least

-- How many profession cards stand beside each other, and in how many rows.
local function across(f)
    local gap = ns.Theme.layout.gap
    local n = math.max(1, math.min(math.max(1, f.count), math.floor((f.body:GetWidth() + gap) / (CARD_LEAST + gap))))
    return n, math.ceil(f.count / n)
end

-- How high the map card is: what the folded sections leave, or its small size.
local function mapHeight(f)
    local L = ns.Theme.layout
    if not bigMap() then return math.max(SMALL_MAP, math.floor(f:GetHeight() * SMALL_SHARE)) end
    local _, rows = across(f)
    local below = HANDLE + L.foldRow + rows * (L.foldRow + L.gap)
    if f.body:GetWidth() < ns.Fit.NARROW then below = below + L.foldRow + L.gap end
    return math.max(SMALL_MAP, f:GetHeight() - below)
end

-- The sections one under the other; only the cards in use share the width. Returns how high it all is.
local function layoutPage(f)
    local L = ns.Theme.layout
    local gap = L.gap
    local inDungeon = f.dungeonCard:IsShown()
    local folded = inDungeon and bigMap()
    local top = inDungeon and f.dungeonCard:GetHeight() + HANDLE or 0
    for _, head in ipairs({ f.lead, f.plan }) do
        if head:IsShown() then
            head:SetPoint("TOPLEFT", f.body, "TOPLEFT", 0, -top)
            head:SetPoint("TOPRIGHT", f.body, "TOPRIGHT", 0, -top)
            top = top + head:GetHeight() + gap
        end
    end
    local count, rows = across(f)
    local width = math.max(1, (f.body:GetWidth() - (count - 1) * gap) / count)
    local high = folded and L.foldRow or L.card
    for i = 1, f.count do
        local c = f.cards[i]
        placeCard(c, width, folded)
        c:ClearAllPoints()
        c:SetPoint("TOPLEFT", f.body, "TOPLEFT", (i - 1) % count * (width + gap), -top - math.floor((i - 1) / count) * (high + gap))
    end
    top = top + rows * (high + gap)
    f.hint:SetShown(f.lead:IsShown() and not f.plan:IsShown() and not f.lead.dungeon)
    if f.hint:IsShown() then
        f.hint:ClearAllPoints()
        f.hint:SetPoint("TOPLEFT", f.body, "TOPLEFT", ns.Theme.space.xs, -top)
        top = top + f.hint:Set(HINT, f.body:GetWidth() - 2 * ns.Theme.space.xs) + gap
    end
    f.columns:ClearAllPoints()
    f.columns:SetPoint("TOPLEFT", f.body, "TOPLEFT", 0, -top)
    f.columns:SetPoint("TOPRIGHT", f.body, "TOPRIGHT", 0, -top)
    -- beside each other, or in a narrow page the one under the other
    local stacked = f.body:GetWidth() < ns.Fit.NARROW
    local least = folded and L.foldRow or SECTION_LEAST
    local room = math.max(stacked and 2 * least + gap or least, f:GetHeight() - top)
    f.columns:SetHeight(room)
    local left, right = f.favourites.column, f.recents.column
    left:ClearAllPoints()
    right:ClearAllPoints()
    left:SetPoint("TOPLEFT", f.columns, "TOPLEFT", 0, 0)
    right:SetPoint("BOTTOMRIGHT", f.columns, "BOTTOMRIGHT", 0, 0)
    if stacked then
        left:SetPoint("BOTTOMRIGHT", f.columns, "RIGHT", 0, gap / 2)
        right:SetPoint("TOPLEFT", f.columns, "LEFT", 0, -gap / 2)
    else
        left:SetPoint("BOTTOMRIGHT", f.columns, "BOTTOM", -gap / 2, 0)
        right:SetPoint("TOPLEFT", f.columns, "TOP", gap / 2, 0)
    end
    for _, grid in ipairs({ f.favourites, f.recents }) do
        if grid.folded ~= folded then grid:Arrange(folded) end
    end
    return top + room
end

local function draw(f)
    local state = ns.State.Get()
    local plan
    f.count = 0
    for _, s in ipairs(ns.Suggest.For(state)) do
        if s.plan then
            plan = s.plan
        else
            f.count = f.count + 1
            fillCard(f.cards[f.count], s, state)
            f.cards[f.count]:Show()
        end
    end
    for i = f.count + 1, #f.cards do f.cards[i]:Hide() end
    -- inside a dungeon that comes first; else what you had open last, then what you pinned (once, if it is the same)
    local run = state.zone and state.zone.inInstance and ns.Dungeon.Current() and ns.Dungeon.View()
    if run then plan = nil end
    local mapped = run and #run.floors > 0 or false
    f.dungeonCard:SetShown(mapped)
    local entry = lastEntry()
    local same = plan and (not entry or entry.page == "recipe" and entry.id == plan.spell)
    f.lead:SetShown(not mapped and not same)
    -- once with all the room, and where that is too high once more beside a scroll bar
    for _, low in ipairs({ false, true }) do
        f.body:SetWidth(f.area:Room(low))
        f.lead.low = low
        if mapped then
            f.dungeonCard.handle:SetLabel(bigMap() and "Show the sections below" or "Bigger map")
            showDungeon(f.dungeonCard, run, mapHeight(f))
        end
        showPlan(f.plan, plan)
        if f.lead:IsShown() then showLead(f.lead, entry, plan ~= nil) end
        if not f.area:Fit(layoutPage(f)) then break end
    end
    fill(f.favourites, entryItems(ns.Nav.Favourites()))
    fill(f.recents, entryItems(ns.Nav.Recents()))
end

UI.RegisterPage("home", {
    title = function() return "Suggested" end,
    build = function(parent)
        local W = ns.Widgets
        local f = CreateFrame("Frame", nil, parent)
        f.area = ns.Fit.Area(f, 40)                     -- the painting stands up out of its card
        f.body = f.area.body
        f.plan = planPanel(f.body)
        f.lead = leadPanel(f.body)
        f.dungeonCard = dungeonPanel(f.body, function()
            ns.DB().bigMap = not bigMap()
            draw(f)
        end)
        f.cards = {}
        for i = 1, CARDS do f.cards[i] = card(f.body) end
        local style = linkStyle()
        style.underline = nil
        f.hint = W.Words(f.body, style)
        f.columns = CreateFrame("Frame", nil, f.body)
        local left, right = CreateFrame("Frame", nil, f.columns), CreateFrame("Frame", nil, f.columns)
        f.favourites = section(left, 40, 60, "Favourites", FAVOURITES_EMPTY, "favourites")
        f.recents = section(right, 330, 20, "Recent", RECENT_EMPTY, "recent")
        ns.Fit.Live(f, function(self) if self.count then draw(self) end end)
        return f
    end,
    show = draw,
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
            f.list.empty:SetPoint("RIGHT", f, "RIGHT", -ns.Theme.space.s, 0)
            f.list.empty:SetWordWrap(true)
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
        f.filters, f.tabs = {}, {}
        for _, pair in ipairs({ {"all", "All"}, {"item", "Items"}, {"recipe", "Recipes"},
                {"profession", "Professions"}, {"npc", "Creatures"}, {"zone", "Zones"}, {"dungeon", "Dungeons"} }) do
            local key = pair[1]
            local tab = ns.Widgets.Tab(f, pair[2], function()
                f.filter = key
                f:Results(true)
            end)
            f.filters[key], f.tabs[#f.tabs + 1] = tab, tab
        end
        f.count = ns.Widgets.Caption(f, "")
        f.count:SetPoint("TOPRIGHT", f, "TOPRIGHT", -8, -6)
        f.list = ns.List.Links(f)
        local function arrange()
            local high = ns.Fit.Flow(f, f.tabs, 0, 0, f:GetWidth() - 40, 3)
            f.list:ClearAllPoints()
            f.list:SetPoint("TOPLEFT", f, "TOPLEFT", 0, -(high + 6))
            f.list:SetPoint("BOTTOMRIGHT", f, "BOTTOMRIGHT", 0, 0)
        end
        arrange()
        ns.Fit.Live(f, arrange)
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
