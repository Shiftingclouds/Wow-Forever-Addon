local ADDON, ns = ...

-- The Crafting page: one list of recipes, narrowed three ways.
--   Profession chips: the character's own professions, then "All professions".
--     It opens on the character's first profession.
--   View chips: "Gives skill" (every recipe you know that still gives a skill
--     point, what you can make first; the view it opens on), "Can make now",
--     "Recipes I know", "All recipes".
--   A name filter box.
-- Each row: the recipe (a link), how many the bags can make and how many more
-- the bank and alts would allow ("stored"), or "need materials" or "not
-- learned"; what one craft sells for, whether the product can be
-- disenchanted, and the skill numbers in the recipe's colour at the
-- character's skill. Rows come from Core/CraftList.lua.
local UI = ns.UI

local DOT = " \194\183 "
local ALL_PROFESSIONS = "All professions"
local NO_PROFESSIONS = "You have no crafting professions yet, so this lists every recipe."
local MODE_LABEL = { skill = "Gives skill", make = "Can make now", known = "Recipes I know", all = "All recipes" }
local EMPTY = {
    skill = "Nothing you know gives a skill point here any more. The profession page says what to learn next.",
    make = "Nothing you can make from your bags right now.",
    known = "You know no recipes here yet.",
    all = "No recipe matches.",
}
local COLS = { numbers = 130, de = 80, sell = 110, times = 110 }

-- The list ------------------------------------------------------------------------------

local function cell(row, width, anchorTo, dim)
    local S = ns.Theme.space
    local fs = ns.Widgets.Text(row, "", dim)
    if anchorTo then
        fs:SetPoint("RIGHT", anchorTo, "LEFT", -S.s, 0)
    else
        fs:SetPoint("RIGHT", row, "RIGHT", -S.s, 0)
    end
    fs:SetWidth(width)
    fs:SetJustifyH("RIGHT")
    fs:SetWordWrap(false)
    return fs
end

local function buildRow(list)
    local W, S, L = ns.Widgets, ns.Theme.space, ns.Theme.layout
    local row = CreateFrame("Frame", nil, list)
    row.numbers = cell(row, COLS.numbers)
    row.de = cell(row, COLS.de, row.numbers, true)
    row.sell = cell(row, COLS.sell, row.de)
    row.times = cell(row, COLS.times, row.sell)
    row.profession = W.LinkText(row, nil)
    row.profession:SetPoint("RIGHT", row.times, "LEFT", -S.s, 0)
    row.profession:SetWidth(L.professionCol)
    row.name = W.LinkText(row, nil)
    row.name:SetPoint("LEFT", row, "LEFT", S.s, 0)
    return row
end

local function sellText(e)
    if not e.sell then return "" end
    return ns.Prices.Format(e.sell) .. (e.sellHow == "auction" and " auction" or " vendor")
end

-- list.wide: every profession is listed, so each row names its profession.
local function fillRow(row, e)
    local W, S = ns.Widgets, ns.Theme.space
    local wide = row:GetParent().wide
    row.name:SetParts({ { text = e.name, page = "recipe", id = e.spell } })
    row.profession:SetShown(wide)
    if wide then row.profession:SetParts(e.professionParts) end
    row.name:ClearAllPoints()
    row.name:SetPoint("LEFT", row, "LEFT", S.s, 0)
    row.name:SetPoint("RIGHT", wide and row.profession or row.times, "LEFT", -S.s, 0)

    -- "stored" is what the bank and the player's other characters hold
    if e.times > 0 then
        row.times:SetText(e.times .. "x" .. (e.stored > 0 and (" (+" .. e.stored .. " stored)") or ""))
        row.times:SetTextColor(W.Color("good"))
    elseif e.stored > 0 then
        row.times:SetText("+" .. e.stored .. " stored")
        row.times:SetTextColor(W.Color("warn"))
    elseif e.known then
        row.times:SetText("need materials")
        row.times:SetTextColor(W.Color("textDim"))
    else
        -- a recipe of one of the character's professions that is not learned yet
        row.times:SetText(e.colour ~= nil and "not learned" or "")
        row.times:SetTextColor(W.Color("textDim"))
    end
    row.sell:SetText(sellText(e))
    row.de:SetText(e.de and "Disenchants" or "")
    local r = e.rec
    row.numbers:SetText(r.yellow .. DOT .. r.green .. DOT .. r.grey)
    row.numbers:SetTextColor(W.Color(e.colour or "textDim"))
end

-- Filter box ------------------------------------------------------------------------------

local function buildFilterBox(f)
    local T, W = ns.Theme, ns.Widgets
    local box = CreateFrame("EditBox", nil, f)
    box.shape = W.Rounded(box, "tag", "well", "border")
    box:SetSize(T.layout.search, T.layout.button)
    W.Font(box, "body", "body")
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

-- Chips ------------------------------------------------------------------------------------

local function hasRecipes(skillLine)
    local data = ns.Data
    return data and data.byProfession and data.byProfession[skillLine] ~= nil
end

local function professionName(skillLine)
    local data = ns.Data
    local p = data and data.professions and data.professions[skillLine]
    return p and p.name or ("Profession " .. tostring(skillLine))
end

-- The profession chips, left to right: the character's own professions, the
-- chosen one when it is not theirs, then "All professions". Chips are reused.
local function layoutProfessionChips(f, state)
    local S = ns.Theme.space
    local order, seen = {}, {}
    for _, p in ipairs(state.professions) do
        if hasRecipes(p.skillLine) and not seen[p.skillLine] then
            seen[p.skillLine] = true
            order[#order + 1] = p.skillLine
        end
    end
    if f.profession ~= nil and not seen[f.profession] and hasRecipes(f.profession) then
        order[#order + 1] = f.profession
    end
    order[#order + 1] = false   -- "All professions"
    local x = 0
    for i, skillLine in ipairs(order) do
        local chip = f.professionChips[i]
        if not chip then
            chip = ns.Widgets.Button(f.chipArea, "", function(self) f:SetProfession(self.skillLine) end)
            f.professionChips[i] = chip
        end
        chip.skillLine = skillLine or nil
        chip:SetLabel(skillLine and professionName(skillLine) or ALL_PROFESSIONS)
        chip:MarkSelected(chip.skillLine == f.profession)
        chip:ClearAllPoints()
        chip:SetPoint("TOPLEFT", f.chipArea, "TOPLEFT", x, 0)
        chip:Show()
        x = x + chip:GetWidth() + S.xs
    end
    for i = #order + 1, #f.professionChips do f.professionChips[i]:Hide() end
end

local function buildModeChips(f)
    local S, L = ns.Theme.space, ns.Theme.layout
    local x = 0
    for i, mode in ipairs(ns.CraftList.MODES) do
        local chip = ns.Widgets.Chip(f.chipArea, MODE_LABEL[mode], function() f:SetMode(mode) end)
        chip.mode = mode
        chip:SetPoint("TOPLEFT", f.chipArea, "TOPLEFT", x, -(L.button + S.xs))
        x = x + chip:GetWidth() + S.xs
        f.modeChips[i] = chip
    end
end

-- The page -----------------------------------------------------------------------------------

local function buildPage(parent)
    local W, T = ns.Widgets, ns.Theme
    local S, L = T.space, T.layout
    local f = CreateFrame("Frame", nil, parent)
    f.profession, f.mode, f.text = nil, "skill", ""
    f.professionChips, f.modeChips = {}, {}

    f.chipArea = CreateFrame("Frame", nil, f)
    f.chipArea:SetPoint("TOPLEFT", f, "TOPLEFT", 0, 0)
    f.chipArea:SetPoint("TOPRIGHT", f, "TOPRIGHT", 0, 0)
    f.chipArea:SetHeight(2 * L.button + S.xs)
    buildModeChips(f)
    f.filterBox = buildFilterBox(f)
    f.filterBox:SetPoint("TOPRIGHT", f, "TOPRIGHT", 0, -(L.button + S.xs))

    local y = 2 * L.button + 2 * S.xs
    f.note = W.Text(f, "", true)
    f.note:SetPoint("TOPLEFT", f, "TOPLEFT", S.s, -y)
    f.note:SetPoint("TOPRIGHT", f, "TOPRIGHT", -S.s, -y)
    f.note:SetWordWrap(false)

    -- column captions, over the columns of the rows
    local captions = CreateFrame("Frame", nil, f)
    f.captions = captions
    captions:SetHeight(L.line)
    local inset = L.scrollBar + S.xs
    local last
    for _, c in ipairs({ { COLS.numbers, "Yellow" .. DOT .. "green" .. DOT .. "grey" }, { COLS.de, "" },
        { COLS.sell, "One craft sells for" }, { COLS.times, "Can make (stored: bank, alts)" } }) do
        local fs = W.Text(captions, c[2], true)
        W.Font(fs, "body", "small")
        if last then
            fs:SetPoint("RIGHT", last, "LEFT", -S.s, 0)
        else
            fs:SetPoint("RIGHT", captions, "RIGHT", -S.s - inset, 0)
        end
        fs:SetWidth(c[1])
        fs:SetJustifyH("RIGHT")
        fs:SetWordWrap(false)
        last = fs
    end

    f.list = ns.List.Create(f, T.rowHeight, buildRow, fillRow)
    f.list:SetPoint("BOTTOMRIGHT", f, "BOTTOMRIGHT", 0, 0)
    f.empty = W.Text(f, "", true)
    f.empty:SetPoint("TOPLEFT", f.list, "TOPLEFT", S.s, -S.xs)
    f.empty:SetPoint("RIGHT", f.list, "RIGHT", -S.s, 0)
    f.empty:SetWordWrap(true)

    -- the note (shown only without professions) pushes the captions and the list down
    function f:Place(withNote)
        local top = y + (withNote and (L.line + S.xs) or 0)
        self.note:SetShown(withNote)
        self.captions:ClearAllPoints()
        self.captions:SetPoint("TOPLEFT", self, "TOPLEFT", 0, -top)
        self.captions:SetPoint("TOPRIGHT", self, "TOPRIGHT", 0, -top)
        self.list:ClearAllPoints()
        self.list:SetPoint("TOPLEFT", self, "TOPLEFT", 0, -top - L.line - S.xs)
        self.list:SetPoint("BOTTOMRIGHT", self, "BOTTOMRIGHT", 0, 0)
    end
    f:Place(false)

    -- fill the list for the chosen profession, view and filter; toTop starts it at the top
    function f:Apply(toTop)
        local state = ns.State.Get()
        layoutProfessionChips(self, state)
        for _, chip in ipairs(self.modeChips) do chip:MarkSelected(chip.mode == self.mode) end
        local items = ns.CraftList.Build(state, self.mode, self.profession, self.text)
        self.list.wide = self.profession == nil
        self.list:SetItems(items)
        if toTop then self.list:ScrollToTop() end
        self.empty:SetText(EMPTY[self.mode])
        self.empty:SetShown(#items == 0)
    end
    function f:SetProfession(skillLine)
        self.profession = skillLine
        if skillLine == nil then self.mode = "all" end   -- every profession: browse every recipe
        self:Apply(true)
    end
    function f:SetMode(mode)
        self.mode = mode
        self:Apply(true)
    end
    function f:SetFilter(text)
        self.text = (text or ""):match("^%s*(.-)%s*$"):lower()
        self:Apply(true)
    end
    return f
end

-- Other pages choose a profession before opening this page ("All recipes" on
-- a profession page): it opens on every recipe of that profession.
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
        local own
        for _, p in ipairs(state.professions) do
            if hasRecipes(p.skillLine) then
                own = own or p.skillLine
            end
        end
        f.note:SetText(own and "" or NO_PROFESSIONS)
        f:Place(own == nil)
        local toTop = false
        if not f.started then
            -- the first time: the character's first profession and what gives skill
            f.started = true
            f.profession, f.mode = own, own and "skill" or "all"
            toTop = true
        end
        if own == nil and f.mode ~= "all" then f.mode = "all" end
        if chosen ~= nil then
            f.profession, f.mode = chosen, "all"
            chosen = nil
            toTop = true
        end
        f:Apply(toTop)
    end,
})
