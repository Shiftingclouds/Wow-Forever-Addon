local ADDON, ns = ...

-- The Crafting page: one list of recipes, narrowed three ways.
--   Profession chips: the character's own professions, then "All professions".
--     It opens on the character's first profession that is about crafting.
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
-- "Gives skill" with nothing in it, for a profession that rises by gathering.
local GATHER = "This skill rises by %s. No recipe you know gives a skill point right now. The profession page has more."
local GATHER_BY = { [182] = "gathering herbs", [186] = "mining", [356] = "fishing", [393] = "skinning" }
local FULL = "This skill is full at %d. The profession page says how to learn the next rank."
local TOP, AT_TOP = 300, "This skill is at its highest: nothing here gives a point any more."
local SMALL_WORDS = { font = "body", size = "small", color = "text", link = "link" }
local COLS = { numbers = 114, de = 78, sell = 109, times = 103, profession = 89 }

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
    local W, S = ns.Widgets, ns.Theme.space
    local row = CreateFrame("Frame", nil, list)
    row.numbers = cell(row, COLS.numbers)
    row.de = cell(row, COLS.de, row.numbers, true)
    row.sell = cell(row, COLS.sell, row.de)
    row.times = cell(row, COLS.times, row.sell)
    row.profession = W.LinkText(row, nil, SMALL_WORDS)
    row.profession:SetPoint("RIGHT", row.times, "LEFT", -S.s, 0)
    row.profession:SetWidth(COLS.profession)
    row.name = W.LinkText(row, nil)
    row.name:SetPoint("LEFT", row, "LEFT", S.s, 0)
    return row
end

local function sellText(e)
    if not e.sell then return "" end
    return ns.Prices.Format(e.sell) .. (e.sellHow == "auction" and " auction" or " vendor")
end

-- The "Disenchants" column, or its room for the one to its left.
local function showDisenchant(sell, de, numbers, shown)
    de:SetShown(shown)
    sell:ClearAllPoints()
    sell:SetPoint("RIGHT", shown and de or numbers, "LEFT", -ns.Theme.space.s, 0)
end

-- list.wide: every profession is listed, so each row names its profession; the name of
-- the recipe gets the room of the "Disenchants" column, which its item's page says too.
local function fillRow(row, e)
    local W, S = ns.Widgets, ns.Theme.space
    local wide = row:GetParent().wide
    row.name:SetParts({ { text = e.name, page = "recipe", id = e.spell } })
    row.profession:SetShown(wide)
    if wide then row.profession:SetParts(e.professionParts) end
    showDisenchant(row.sell, row.de, row.numbers, not wide)
    row.name:ClearAllPoints()
    row.times:ClearAllPoints()
    row.numbers:ClearAllPoints()
    -- narrow: without the price and the like, and narrower still the name on a line of its own
    local shape = row:GetParent().form
    row.sell:SetShown(shape == "wide")
    if shape ~= "wide" then
        row.de:Hide()
        row.profession:Hide()
    end
    if shape == "two" then
        row.name:SetPoint("TOPLEFT", row, "TOPLEFT", S.s, -3)
        row.name:SetPoint("TOPRIGHT", row, "TOPRIGHT", -S.s, -3)
        row.times:SetPoint("BOTTOMLEFT", row, "BOTTOMLEFT", S.s, 4)
        row.numbers:SetPoint("BOTTOMRIGHT", row, "BOTTOMRIGHT", -S.s, 4)
    else
        row.numbers:SetPoint("RIGHT", row, "RIGHT", -S.s, 0)
        row.times:SetPoint("RIGHT", shape == "wide" and row.sell or row.numbers, "LEFT", -S.s, 0)
        row.name:SetPoint("LEFT", row, "LEFT", S.s, 0)
        row.name:SetPoint("RIGHT", wide and shape == "wide" and row.profession or row.times, "LEFT", -S.s, 0)
    end
    row.times:SetJustifyH(shape == "two" and "LEFT" or "RIGHT")

    -- "stored" is what the bank and the player's other characters hold
    if e.times > 0 then
        row.times:SetText(e.times .. "x" .. (e.stored > 0 and (" (+" .. e.stored .. " stored)") or ""))
        W.TextColor(row.times, "good")
    elseif e.stored > 0 then
        row.times:SetText("+" .. e.stored .. " stored")
        W.TextColor(row.times, "warn")
    elseif e.known then
        row.times:SetText("need materials")
        W.TextColor(row.times, "textDim")
    else
        -- a recipe of one of the character's professions that is not learned yet
        row.times:SetText(e.colour ~= nil and "not learned" or "")
        W.TextColor(row.times, "textDim")
    end
    row.sell:SetText(sellText(e))
    row.de:SetText(e.de and "Disenchants" or "")
    local r = e.rec
    row.numbers:SetText(r.yellow .. DOT .. r.green .. DOT .. r.grey)
    W.TextColor(row.numbers, e.colour or "textDim")
end

-- Chips ------------------------------------------------------------------------------------

local function hasRecipes(skillLine)
    local data = ns.Data
    return data and data.byProfession and data.byProfession[skillLine] ~= nil
end

-- The profession the page opens on: the character's first crafting profession.
-- Without one, the gathering profession with the most recipes (Mining smelts;
-- the others have three odd recipes each). nil without any.
local function firstProfession(state)
    local data, best, most = ns.Data, nil, 0
    for _, p in ipairs(state.professions) do
        if hasRecipes(p.skillLine) then
            local rec = data.professions and data.professions[p.skillLine]
            if not (rec and rec.kind == "gather") then return p.skillLine end
            local count = #data.byProfession[p.skillLine]
            if count > most then best, most = p.skillLine, count end
        end
    end
    return best
end

local function professionName(skillLine)
    local data = ns.Data
    local p = data and data.professions and data.professions[skillLine]
    return p and p.name or ("Profession " .. tostring(skillLine))
end

-- What an empty list says in this view. filter: what is typed in the box, which
-- may be all that keeps a recipe away.
local function emptyText(mode, skillLine, filter)
    local data = ns.Data
    local rec = mode == "skill" and data and data.professions and data.professions[skillLine]
    if filter ~= "" then return EMPTY.all end   -- the typed name hid them, not the skill
    if not (rec and rec.kind == "gather") then return EMPTY[mode] end
    local mine = ns.State.Profession(skillLine)
    if mine and mine.skill >= TOP then return AT_TOP end
    -- gathering gives nothing either until the next rank is learned
    if mine and mine.max and mine.skill >= mine.max then return FULL:format(mine.max) end
    return GATHER:format(GATHER_BY[skillLine] or "gathering")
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
    for i, skillLine in ipairs(order) do
        local chip = f.professionChips[i]
        if not chip then
            chip = ns.Widgets.Button(f.chipArea, "", function(self) f:SetProfession(self.skillLine) end)
            f.professionChips[i] = chip
        end
        chip.skillLine = skillLine or nil
        chip:SetLabel(skillLine and professionName(skillLine) or ALL_PROFESSIONS)
        chip:MarkSelected(chip.skillLine == f.profession)
        chip:Show()
    end
    for i = #order + 1, #f.professionChips do f.professionChips[i]:Hide() end
end

local function buildModeChips(f)
    for i, mode in ipairs(ns.CraftList.MODES) do
        local chip = ns.Widgets.Chip(f.chipArea, MODE_LABEL[mode], function() f:SetMode(mode) end)
        chip.mode = mode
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
    f.filterBox = W.FilterBox(f)

    f.note = W.Text(f, "", true)

    -- column captions, over the columns of the rows
    local captions = CreateFrame("Frame", nil, f)
    f.captions = captions
    captions:SetHeight(L.line)
    local inset = L.scrollBar + S.xs
    local last
    local shown = {}
    for i, c in ipairs({ { COLS.numbers, "Yellow" .. DOT .. "green" .. DOT .. "grey" }, { COLS.de, "" },
        { COLS.sell, "One craft sells for" }, { COLS.times, "Can make (stored)" } }) do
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
        shown[i], last = fs, fs
    end

    f.list = ns.List.Create(f, T.rowHeight, buildRow, fillRow)
    f.list:SetPoint("BOTTOMRIGHT", f, "BOTTOMRIGHT", 0, 0)
    f.empty = W.Text(f, "", true)
    f.empty:SetPoint("TOPLEFT", f.list, "TOPLEFT", S.s, -S.xs)
    f.empty:SetPoint("RIGHT", f.list, "RIGHT", -S.s, 0)
    f.empty:SetWordWrap(true)

    -- the note (shown only without professions) pushes the captions and the list down
    function f:Place(withNote)
        self.noted = withNote
        self:Arrange()
    end
    function f:Arrange()
        local Fit, w, pitch = ns.Fit, self:GetWidth(), L.button + S.xs
        local y = math.max((Fit.Flow(self.chipArea, self.professionChips, 0, 0, w, S.xs, pitch)), pitch)
        local modes, box = Fit.Wide(self.modeChips, S.xs), L.search
        self.filterBox:ClearAllPoints()
        if modes + box + S.s <= w then
            self.filterBox:SetPoint("TOPRIGHT", self, "TOPRIGHT", 0, -y)
            self.filterBox:SetWidth(box)
        else
            self.filterBox:SetPoint("TOPLEFT", self, "TOPLEFT", 0, -y)
            self.filterBox:SetWidth(w)
            y = y + pitch
        end
        y = y + Fit.Flow(self.chipArea, self.modeChips, 0, y, w, S.xs, pitch)
        self.chipArea:SetHeight(y - S.xs)
        self.note:SetPoint("TOPLEFT", self, "TOPLEFT", S.s, -y)
        local top = y
        self.note:SetShown(self.noted)
        if self.noted then top = top + Fit.Text(self.note, w - 2 * S.s, L.line, 2) + S.xs end
        local shape = w >= 700 and "wide" or w >= 460 and "one" or "two"
        self.list.form = shape
        self.list:Shape(shape == "two" and 42 or T.rowHeight)
        self.captions:SetShown(shape == "wide")
        self.captions:ClearAllPoints()
        self.captions:SetPoint("TOPLEFT", self, "TOPLEFT", 0, -top)
        self.captions:SetPoint("TOPRIGHT", self, "TOPRIGHT", 0, -top)
        self.list:ClearAllPoints()
        self.list:SetPoint("TOPLEFT", self, "TOPLEFT", 0, -top - (shape == "wide" and L.line + S.xs or 0))
        self.list:SetPoint("BOTTOMRIGHT", self, "BOTTOMRIGHT", 0, 0)
        self.list:Refresh()
    end
    f:Place(false)
    ns.Fit.Live(f, f.Arrange)

    -- fill the list for the chosen profession, view and filter; toTop starts it at the top
    function f:Apply(toTop)
        local state = ns.State.Get()
        layoutProfessionChips(self, state)
        for _, chip in ipairs(self.modeChips) do chip:MarkSelected(chip.mode == self.mode) end
        local items = ns.CraftList.Build(state, self.mode, self.profession, self.text)
        self.list.wide = self.profession == nil
        showDisenchant(shown[3], shown[2], shown[1], not self.list.wide)
        self:Arrange()
        self.list:SetItems(items)
        if toTop then self.list:ScrollToTop() end
        self.empty:SetText(emptyText(self.mode, self.profession, self.text))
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
        local own = firstProfession(state)
        f.note:SetText(own and "" or NO_PROFESSIONS)
        f:Place(own == nil)
        local toTop = false
        if not f.started then
            -- the first time: the character's own profession and what gives skill
            f.started = true
            f.profession, f.mode = own, own and "skill" or "all"
            toTop = true
        end
        if own == nil and f.mode ~= "all" then f.mode = "all" end
        if chosen ~= nil then
            -- every recipe of it: a name typed here earlier no longer counts
            f.profession, f.mode, f.text = chosen, "all", ""
            f.filterBox:SetText("")
            chosen = nil
            toTop = true
        end
        f:Apply(toTop)
    end,
})
