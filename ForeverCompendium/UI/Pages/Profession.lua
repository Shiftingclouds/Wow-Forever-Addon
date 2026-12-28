local ADDON, ns = ...

-- The profession page (a summary card with the character's skill and its
-- progress bar, then cards for the next steps, the shopping list, the whole
-- path, trainers, and for gathering professions the nodes and where they are)
-- and the index of all professions. Every name is a link.
local UI = ns.UI

local NOT_RECORDED = "Nothing recorded for this profession yet."
local NO_TRAINERS = "No trainers recorded yet."
local NO_STEPS = "Nothing more to level here."
local FULL_LABEL, SHORT_LABEL = "Full path 1-300", "Next steps only"

local function name(id)
    local p = ns.Data and ns.Data.professions and ns.Data.professions[id]
    return p and p.name or ("Profession " .. tostring(id))
end

-- Rows -----------------------------------------------------------------------------------

-- The steps, then the shopping list for the first craft step as its own
-- card: each material with a have/need tag.
local function stepRows(items, view, steps)
    local crafts = false
    for i = 1, #steps do
        local step = steps[i]
        items[#items + 1] = { kind = "links", wrap = true, parts = step.parts }
        -- "Learn it first: ..." and the like name the trainer and zone as links
        for _, parts in ipairs(step.lines) do items[#items + 1] = { kind = "links", wrap = true, parts = parts } end
        if step.sub then items[#items + 1] = { kind = "text", text = step.sub } end
        crafts = crafts or step.kind == "craft"
    end
    if #steps == 0 then items[#items + 1] = { kind = "text", text = NO_STEPS } end
    if crafts and #view.shopping > 0 then
        items[#items + 1] = { kind = "heading", text = "Shopping list" }
        for _, row in ipairs(view.shopping) do
            items[#items + 1] = { kind = "material", item = row.item,
                haveText = row.have .. "/" .. row.need, enough = row.have >= row.need }
        end
    end
end

local function gatherRows(view)
    local rows = {}
    for i = 1, #view.gather do
        local node = view.gather[i]
        -- the node's name links the item of the same name it gives, when there is one
        local parts = { { text = node.name, page = node.item and "item" or nil, id = node.item },
            { text = "   skill " .. node.skill .. "   " } }
        if #node.zoneParts == 0 then
            parts[3] = { text = "no zones recorded yet" }
        else
            for _, p in ipairs(node.zoneParts) do parts[#parts + 1] = p end
        end
        rows[i] = { kind = "links", wrap = true, parts = parts, note = node.note }
    end
    return rows
end

-- The rank a gatherer can learn now, and where; none until then.
local function rankRows(view)
    local rank = view.nextRank
    if not rank then return {} end
    local rows = { { kind = "links", wrap = true, parts = rank.parts } }
    for _, parts in ipairs(rank.lines) do rows[#rows + 1] = { kind = "links", wrap = true, parts = parts } end
    return rows
end

local function trainerRows(view)
    local rows = {}
    for i = 1, #view.trainers do
        local t = view.trainers[i]
        local parts = { { text = t.name, page = "npc", id = t.npc } }
        if t.map and t.where ~= "" then
            parts[2] = { text = ", " }
            parts[3] = { text = t.where, page = "zone", id = t.map }
        end
        if t.says then parts[#parts + 1] = { text = " · " .. t.says } end   -- "needs ... reputation"
        rows[i] = { kind = "links", wrap = true, parts = parts, map = t.map, x = t.x, y = t.y, label = t.name }
    end
    if #rows == 0 then rows[1] = { kind = "text", text = NO_TRAINERS } end
    return rows
end

-- The page ------------------------------------------------------------------------------------

-- Buttons sit left to right under the header lines; hidden ones leave no gap.
local function placeButtons(f, buttons)
    local S, L = ns.Theme.space, ns.Theme.layout
    local top = L.cardPad + 3 * L.line + S.xs
    local high = ns.Fit.Flow(f.header, buttons, S.s, top, f.header:GetWidth() - 2 * S.s, S.xs, L.button + S.xs, true)
    f.header:SetHeight(top + high - S.xs + L.cardPad)
    f.progress:SetWidth(math.min(L.linkWidth / 2, f.header:GetWidth() * .4))
end

local function render(f, skillLine)
    local view = ns.ProfessionView.Build(skillLine, ns.State.Get())
    if not view then
        f:Fill(skillLine, nil, NOT_RECORDED)
        return
    end
    local gather = view.kind == "gather"
    f.badge:SetSymbol("profession", skillLine)
    local tight = f:GetWidth() < 460               -- then the words need the room of the picture
    f.badge:SetShown(not tight)
    f:SetTextLeft(tight and ns.Theme.space.s or ns.Theme.space.s + 46 + ns.Theme.space.m)
    local mine = ns.State.Profession(skillLine)
    f.progress:SetShown(mine ~= nil and (mine.max or 0) > 0)
    if f.progress:IsShown() then f.progress:Set(mine.skill / mine.max) end
    local lines = f.lines
    lines[1]:SetText(view.header)
    local label = f.full and view.fullLabel or view.label
    if view.learned and not gather then
        lines[2]:SetText(label or view.costLine)
        lines[3]:SetText(label and view.costLine or "")
    else
        lines[2]:SetText(view.learned and label or "")
        lines[3]:SetText("")
    end
    local canFull = view.learned and not gather
    f.fullButton:SetLabel(f.full and SHORT_LABEL or FULL_LABEL)
    f.fullButton:SetShown(canFull)
    f.trainersButton:MarkSelected(f.trainers)
    f.fishButton:SetShown(view.fishing or false)
    placeButtons(f, canFull and { f.fullButton, f.allButton, f.trainersButton }
        or view.fishing and { f.fishButton, f.allButton, f.trainersButton } or { f.allButton, f.trainersButton })

    local items = {}
    if canFull then
        items[#items + 1] = { kind = "heading", text = f.full and "Full path to 300" or "Next steps" }
        stepRows(items, view, f.full and view.allSteps or view.steps)
    elseif view.learned then
        if view.gatherNote then items[#items + 1] = { kind = "text", text = view.gatherNote } end
        ns.List.Section(items, "Next rank", rankRows(view))
        ns.List.Section(items, "Nodes", gatherRows(view))
    end
    if view.learned then
        local rows = {}
        for i, parts in ipairs(ns.ProfessionView.Materials(skillLine, ns.State.Get())) do
            rows[i] = { kind = "links", wrap = true, parts = parts }
        end
        ns.List.Section(items, "Materials at your level", rows)
    end
    if f.trainers then ns.List.Section(items, "Trainers", trainerRows(view)) end
    f:Fill(skillLine, items)
end

-- The page with the whole path already shown, not only the next steps.
local openFull
UI.Profession = {}
function UI.Profession.OpenFull(skillLine)
    openFull = skillLine
    UI.Open("profession", skillLine)
end

UI.RegisterPage("profession", {
    title = function(id) return name(id) end,
    build = function(parent)
        local W, S, L = ns.Widgets, ns.Theme.space, ns.Theme.layout
        local f = ns.List.Page(parent)
        f.header:SetHeight(2 * L.cardPad + 3 * L.line + L.button + S.xs)
        f.progress = W.Progress(f.header)
        f.progress:SetPoint("TOPRIGHT", f.header, "TOPRIGHT", -S.s, -L.cardPad - S.xs)
        f.progress:SetWidth(L.linkWidth / 2)
        f.lines[3] = W.Text(f.header, "", true)
        f.lines[3]:SetWordWrap(false)
        f.badge = W.Symbol(f.header, "professions", 46, "accent")
        f.badge:SetPoint("TOPLEFT", f.header, "TOPLEFT", S.s, -L.cardPad)
        f:SetTextLeft(S.s + 46 + S.m)
        f.fullButton = W.Button(f.header, FULL_LABEL, function()
            f.full = not f.full
            render(f, f.skillLine)
        end)
        f.allButton = W.Button(f.header, "All recipes", function()
            ns.UI.Crafting.Choose(f.skillLine)
            ns.UI.Open("crafting")
        end)
        f.fishButton = W.Button(f.header, "Where to fish", function()
            UI.Farms.Open("farm", nil, nil, "fish")
        end)
        f.trainersButton = W.Button(f.header, "Trainers", function()
            f.trainers = not f.trainers
            render(f, f.skillLine)
        end)
        return f
    end,
    show = function(f, id)
        if f.skillLine ~= id then   -- a new profession starts with the short list
            f.skillLine = id
            f.full = false
            f.trainers = ns.State.Profession(id) == nil   -- nothing else to show before it is learned
        end
        if openFull == id then f.full = true end
        openFull = nil
        render(f, id)
    end,
})

-- The index of all professions ----------------------------------------------------------------

local function professionCard(list)
    local W, S = ns.Widgets, ns.Theme.space
    local c = CreateFrame("Button", nil, list)
    c.page = "profession"
    c.shape = W.Rounded(c, "card10", "panel", "border")
    c.icon = W.GlowIcon(c, 52)
    c.badge = c.icon.picture
    c.icon:SetPoint("LEFT", c, "LEFT", S.m, 0)
    c.arrow = W.Symbol(c, "arrow", 16)
    c.arrow:SetPoint("RIGHT", c, "RIGHT", -S.m, 0)
    c.label = W.Label(c, "", "story", "popItem", "text")
    c.label:SetPoint("LEFT", c.icon, "RIGHT", S.m, 10)
    c.label:SetPoint("RIGHT", c.arrow, "LEFT", -S.s, 10)
    c.label:SetWordWrap(false)
    c.note = W.Text(c, "", true)
    c.note:SetPoint("LEFT", c.icon, "RIGHT", S.m, -11)
    c.bar = W.Progress(c)
    c.bar:SetPoint("LEFT", c.note, "RIGHT", S.m, 0)
    c.bar:SetPoint("RIGHT", c.arrow, "LEFT", -S.m, -10)
    c.bar:SetHeight(4)
    c:RegisterForClicks("LeftButtonUp", "RightButtonUp")
    c:SetScript("OnClick", function(self, button)
        if button == "RightButton" then UI.ShowWowhead(self.page, self.id)
        else UI.Open(self.page, self.id) end
    end)
    c:SetScript("OnEnter", function(self)
        self.shape:Color("panelAlt", "accent")
        self.arrow:Tint("accent")
    end)
    c:SetScript("OnLeave", function(self)
        self.shape:Color("panel", "border")
        self.arrow:Tint("textDim")
    end)
    c.trim = W.Trim(c, 2, false, 10)
    W.Rim(c, 10)
    c.icon:Follow(c)
    return c
end

local function fillProfession(c, item)
    local link = item.parts[1]
    c.id = link.id
    c.icon:SetPainted(ns.Widgets.ProfessionArt(c.id))
    c.label:SetText(link.text)
    c.note:SetText(item.note or item.description)
    c.bar:SetShown(item.fraction ~= nil)
    if item.fraction then c.bar:Set(item.fraction) end
end

local function description(skillLine)
    local data = ns.Data
    if data.professions[skillLine].kind == "gather" then return "Gathering" end
    local recipes = data.byProfession and data.byProfession[skillLine]
    if not recipes or #recipes == 0 then return "Crafting" end
    return #recipes .. (#recipes == 1 and " recipe" or " recipes")
end

UI.RegisterPage("professions", {
    favourite = false,
    recent = false,
    title = function() return "Professions" end,
    build = function(parent)
        local f = CreateFrame("Frame", nil, parent)
        f.list = ns.List.Create(f, 76, professionCard, fillProfession, 2)
        f.list:SetAllPoints(f)
        -- two beside each other, or in a narrow page one
        local function arrange()
            f.list:Shape(76, f:GetWidth() < ns.Fit.NARROW and 1 or 2)
            f.list:Refresh()
        end
        f.Arrange = arrange
        ns.Fit.Live(f, arrange)
        return f
    end,
    show = function(f)
        local items = {}
        for _, row in ipairs(ns.ProfessionView.Index(ns.State.Get())) do
            items[#items + 1] = { kind = "links",
                parts = { { text = row.name, page = "profession", id = row.skillLine } },
                description = description(row.skillLine),
                fraction = row.skill and (row.max or 0) > 0 and row.skill / row.max or nil,
                note = row.skill and (row.skill .. " / " .. row.max) or nil }
        end
        f.list:SetItems(items)
        f:Arrange()
    end,
})
