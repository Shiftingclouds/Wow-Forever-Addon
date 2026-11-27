local ADDON, ns = ...

-- The crafting front page: what you can make right now from what is in your
-- bags, then every recipe, narrowed by a profession chip and a filter box.
local UI = ns.UI

local DOT = " \194\183 "
local NO_PROFESSIONS = "You have no crafting professions yet."
local NOTHING_NOW = "Nothing you can make from your bags right now."
local MAKE_ROWS = 4

-- Every recipe, by name. Built once per data table, then only filtered.
local cacheFor, cache

local function allRecipes()
    local data = ns.Data
    if cacheFor == data and cache then return cache end
    local list = {}
    for spell in pairs(data and data.recipes or {}) do
        local r = ns.Recipes.Get(spell)
        local prof = data.professions and data.professions[r.skillLine]
        local name = r.name or ("Recipe " .. tostring(spell))
        list[#list + 1] = { spell = spell, name = name, lower = name:lower(), rec = r,
            skillLine = r.skillLine, profession = prof and prof.name or "",
            professionParts = { prof and { text = prof.name, page = "profession", id = r.skillLine }
                or { text = "" } } }
    end
    table.sort(list, function(a, b)
        if a.lower ~= b.lower then return a.lower < b.lower end
        return a.spell < b.spell
    end)
    cacheFor, cache = data, list
    return list
end

local function filtered(skillLine, text)
    local all = allRecipes()
    if skillLine == nil and text == "" then return all end
    local out = {}
    for i = 1, #all do
        local e = all[i]
        if (skillLine == nil or e.skillLine == skillLine)
            and (text == "" or e.lower:find(text, 1, true)) then
            out[#out + 1] = e
        end
    end
    return out
end

-- The all-recipes list ------------------------------------------------------------

local function buildRow(list)
    local W, S, L = ns.Widgets, ns.Theme.space, ns.Theme.layout
    local row = CreateFrame("Frame", nil, list)
    row.numbers = W.Text(row, "")
    row.numbers:SetPoint("RIGHT", row, "RIGHT", -S.s, 0)
    row.numbers:SetWidth(L.numbersCol)
    row.numbers:SetJustifyH("RIGHT")
    row.numbers:SetWordWrap(false)
    row.profession = W.LinkText(row, nil)
    row.profession:SetPoint("RIGHT", row.numbers, "LEFT", -S.s, 0)
    row.profession:SetWidth(L.professionCol)
    row.name = W.LinkText(row, nil)
    row.name:SetPoint("LEFT", row, "LEFT", S.s, 0)
    row.name:SetPoint("RIGHT", row.profession, "LEFT", -S.s, 0)
    return row
end

-- Coloured by the character's skill in the recipe's profession (list.skills,
-- filled when the page is shown); plain text colour without the profession.
local function fillRow(row, e)
    local skill = row:GetParent().skills[e.skillLine]
    row.name:SetParts({ { text = e.name, page = "recipe", id = e.spell } })
    row.profession:SetParts(e.professionParts)
    local r = e.rec
    row.numbers:SetText(r.yellow .. DOT .. r.green .. DOT .. r.grey)
    local colour = skill and ns.Recipes.Colour(r, skill) or "text"
    row.numbers:SetTextColor(ns.Widgets.Color(colour))
end

-- Filter box ------------------------------------------------------------------------

local function buildFilterBox(f)
    local T, W = ns.Theme, ns.Widgets
    local box = CreateFrame("EditBox", nil, f, "BackdropTemplate")
    W.Backdrop(box, "bg")
    box:SetSize(T.layout.search, T.layout.button)
    box:SetFont(T.font.body, T.size.body, "")
    box:SetTextColor(W.Color("text"))
    box:SetTextInsets(T.space.s, T.space.s, 0, 0)
    box:SetAutoFocus(false)
    box:SetMaxLetters(60)
    local hint = W.Text(box, "Filter by name", true)
    hint:SetPoint("LEFT", box, "LEFT", T.space.s, 0)
    local function updateHint(self)
        hint:SetShown(self:GetText() == "" and not self:HasFocus())
    end
    local ticket, queued = 0, false   -- a queued filter runs only if no newer one replaced it
    local function apply()
        queued = false
        f:SetFilter(box:GetText())
    end
    box:SetScript("OnEditFocusGained", updateHint)
    box:SetScript("OnEditFocusLost", updateHint)
    box:SetScript("OnEscapePressed", function(self) self:ClearFocus() end)
    box:SetScript("OnEnterPressed", function(self)
        self:ClearFocus()
        ticket = ticket + 1
        apply()
    end)
    box:SetScript("OnTextChanged", function(self, userInput)
        updateHint(self)
        if not userInput or queued then return end
        queued = true
        local mine = ticket
        C_Timer.After(UI.SEARCH_DELAY, function()
            if mine == ticket then apply() end
        end)
    end)
    return box
end

-- Profession chips: All, the character's own professions, then the rest ------------

local function buildChips(f)
    local data = ns.Data
    f.chips = {}
    f.chipOrder = {}
    local lines = {}
    for skillLine, p in pairs(data and data.professions or {}) do
        if data.byProfession and data.byProfession[skillLine] then
            lines[#lines + 1] = { skillLine = skillLine, name = p.name or tostring(skillLine) }
        end
    end
    table.sort(lines, function(a, b) return a.name < b.name end)
    f.chips[0] = ns.Widgets.Chip(f.chipArea, "All", function() f:SetProfession(nil) end)
    for _, p in ipairs(lines) do
        f.chips[p.skillLine] = ns.Widgets.Chip(f.chipArea, p.name, function() f:SetProfession(p.skillLine) end)
        f.chipOrder[#f.chipOrder + 1] = p.skillLine
    end
end

-- Place the chips in rows that wrap at the page's width.
local function layoutChips(f, state)
    local S, L = ns.Theme.space, ns.Theme.layout
    local own, order = {}, { 0 }
    for _, p in ipairs(state.professions) do
        if f.chips[p.skillLine] and not own[p.skillLine] then
            own[p.skillLine] = true
            order[#order + 1] = p.skillLine
        end
    end
    for _, skillLine in ipairs(f.chipOrder) do
        if not own[skillLine] then order[#order + 1] = skillLine end
    end
    local avail = f:GetWidth()
    if avail <= 0 then avail = ns.Theme.window.width end
    local x, y = 0, 0
    for _, skillLine in ipairs(order) do
        local chip = f.chips[skillLine]
        local w = chip:GetWidth()
        if x > 0 and x + w > avail then x, y = 0, y + L.button + S.xs end
        chip:ClearAllPoints()
        chip:SetPoint("TOPLEFT", f.chipArea, "TOPLEFT", x, -y)
        x = x + w + S.xs
    end
end

local function markChips(f)
    for skillLine, chip in pairs(f.chips) do
        chip:MarkSelected((f.profession or 0) == skillLine)
    end
end

-- The page ------------------------------------------------------------------------------

local function buildPage(parent)
    local W, T = ns.Widgets, ns.Theme
    local S, L = T.space, T.layout
    local f = CreateFrame("Frame", nil, parent)
    f.profession, f.text = nil, ""
    f.skills = {}

    local y = 0
    f.makeHeading = W.Heading(f, "What you can make right now")
    f.makeHeading:SetPoint("TOPLEFT", f, "TOPLEFT", 0, -y)
    y = y + T.size.heading + S.s
    f.canMake = ns.List.Links(f)
    f.canMake:SetPoint("TOPLEFT", f, "TOPLEFT", 0, -y)
    f.canMake:SetPoint("TOPRIGHT", f, "TOPRIGHT", 0, -y)
    f.canMake:SetHeight(MAKE_ROWS * T.rowHeight)
    f.canMake.empty = W.Text(f, "", true)
    f.canMake.empty:SetPoint("TOPLEFT", f.canMake, "TOPLEFT", S.s, -S.xs)
    y = y + MAKE_ROWS * T.rowHeight + S.s

    f.allHeading = W.Heading(f, "All recipes")
    f.allHeading:SetPoint("TOPLEFT", f, "TOPLEFT", 0, -y)
    f.filterBox = buildFilterBox(f)
    f.filterBox:SetPoint("TOPRIGHT", f, "TOPRIGHT", 0, -y)
    y = y + L.button + S.xs

    f.chipArea = CreateFrame("Frame", nil, f)
    f.chipArea:SetPoint("TOPLEFT", f, "TOPLEFT", 0, -y)
    f.chipArea:SetPoint("TOPRIGHT", f, "TOPRIGHT", 0, -y)
    f.chipArea:SetHeight(2 * L.button + S.xs)
    y = y + 2 * L.button + 2 * S.xs
    buildChips(f)

    f.all = ns.List.Create(f, T.rowHeight, buildRow, fillRow)
    f.all.skills = f.skills
    f.all:SetPoint("TOPLEFT", f, "TOPLEFT", 0, -y)
    f.all:SetPoint("BOTTOMRIGHT", f, "BOTTOMRIGHT", 0, 0)
    f.all.empty = W.Text(f, "No recipe matches.", true)
    f.all.empty:SetPoint("TOPLEFT", f.all, "TOPLEFT", S.s, -S.xs)

    -- narrow the all-recipes list; a new filter starts it at the top
    function f:Apply(toTop)
        local items = filtered(self.profession, self.text)
        self.all:SetItems(items)
        self.all.empty:SetShown(#items == 0)
        if toTop then self.all:ScrollToTop() end
        markChips(self)
    end
    function f:SetProfession(skillLine)
        self.profession = skillLine
        self:Apply(true)
    end
    function f:SetFilter(text)
        self.text = (text or ""):match("^%s*(.-)%s*$"):lower()
        self:Apply(true)
    end
    return f
end

local function showMakeable(f, state)
    local items = {}
    for _, r in ipairs(ns.RecipeView.CanMake(state)) do
        items[#items + 1] = { text = r.name, page = "recipe", id = r.spell,
            note = r.times .. (r.times == 1 and " craft" or " crafts") }
    end
    f.canMake:SetItems(items)
    local note = ""
    if #state.professions == 0 then note = NO_PROFESSIONS elseif #items == 0 then note = NOTHING_NOW end
    f.canMake.empty:SetText(note)
    f.canMake.empty:SetShown(note ~= "")
end

-- Other pages choose a profession chip before opening this page.
local chosen
UI.Crafting = {
    Choose = function(skillLine) chosen = skillLine end,
}

UI.RegisterPage("crafting", {
    favourite = false,
    recent = false,
    title = function() return "Crafting" end,
    build = buildPage,
    show = function(f)
        local state = ns.State.Get()
        for k in pairs(f.skills) do f.skills[k] = nil end
        for _, p in ipairs(state.professions) do f.skills[p.skillLine] = p.skill end
        layoutChips(f, state)
        showMakeable(f, state)
        local picked = chosen
        chosen = nil
        if picked ~= nil then f.profession = picked end
        f:Apply(picked ~= nil)
    end,
})
