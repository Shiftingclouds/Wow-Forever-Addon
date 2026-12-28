local ADDON, ns = ...
local UI, W = ns.UI, ns.Widgets
local DOT = "   \194\183   "
local STEP = 5              -- one click on More or Fewer

-- The Tracker page: what the player's characters are waiting for and can make, what is being collected,
-- what was caught, and the herbs and veins of the zone. Each is a tab with the same kind of row.
local Tracker = {}
UI.Tracker = Tracker

local MODES = { { "cooldowns", "Cooldowns", "recent" }, { "characters", "Characters", "npc" }, { "goals", "Collecting", "favourites" },
    { "nodes", "Herbs & veins", "herbalism" }, { "fishing", "Fishing log", "fishing" },
    { "selling", "Selling", "gold" } }
local HINT = {
    cooldowns = "Transmutes, Mooncloth and the like, for all your characters. A notice tells you when one is ready.",
    characters = "Type a recipe in the filter to see who can make it. Log in once on each character to add it.",
    goals = "Bags and bank count together. Add more with /fc track 20 copper ore, or on the page of an item.",
    nodes = "The herbs and veins of the zone you are in. Pin shows the way to the nearest one.",
    selling = "What you always or never sell, for all characters. Add more with /fc sell or /fc keep and a name.",
    fishing = "Everything you caught since this version, by water, at today's prices.",
}
local EMPTY = {
    cooldowns = "None of your characters knows a recipe with a long cooldown yet.",
    characters = "Log in once on each of your characters to see them here.",
    goals = "Nothing yet. Type /fc track 20 copper ore, or use Collect 20 on the page of an item.",
    nodes = "No herbs or veins on record here.",
    selling = "Nothing on your lists. Grey junk is sold by itself. /fc sell or /fc keep and a name adds something.",
    fishing = "No catch yet. Take a fishing pole in hand, or type /fc fish.",
}

local function count(n, word) return n .. " " .. word .. (n == 1 and "" or "s") end
local function who(key) return key:match("^(.-)%-[^%-]*$") or key end
local function professionName(line)
    local p = ns.Data.professions[line]
    return p and p.name or "?"
end

-- The rows of each tab: { item or art, name, details, right, find (more words for the filter), one, two
-- = { label, click } }

local build = {}

function build.cooldowns()
    local rows = {}
    for _, c in ipairs(ns.Cooldowns.List(time and time() or 0)) do
        local recipe = ns.Recipes.Get(c.spell)
        rows[#rows + 1] = { item = c.n == 1 and recipe.makes or nil, art = "alchemy", name = c.name,
            details = c.who .. (c.me and " (you)" or "") .. DOT .. professionName(c.skillLine),
            right = c.left <= 0 and "Ready" or "in " .. ns.Cooldowns.Words(c.left), good = c.left <= 0,
            one = { "Open", function() UI.Open("recipe", c.spell) end } }
    end
    return rows
end

-- Everybody whose recipes are known, this character first.
local function people()
    local me, list = ns.Game.Character(), {}
    ns.Crafters.Learn()
    for key, lines in pairs(type(ns.DB().recipesKnown) == "table" and ns.DB().recipesKnown or {}) do
        if type(lines) == "table" then list[#list + 1] = { key = key, me = key == me, lines = lines } end
    end
    table.sort(list, function(a, b)
        if a.me ~= b.me then return a.me end
        return a.key < b.key
    end)
    return list
end

local MOST = 60             -- recipes listed for a filter
function build.characters(text)
    local rows, list = {}, people()
    for _, p in ipairs(list) do
        local saved = type(ns.DB().characters) == "table" and ns.DB().characters[p.key]
        local skills, parts, lines = type(saved) == "table" and saved.profs or {}, {}, {}
        for line in pairs(p.lines) do if type(line) == "number" then lines[#lines + 1] = line end end
        table.sort(lines)
        for _, line in ipairs(lines) do
            local known = p.lines[line]
            parts[#parts + 1] = professionName(line) .. (skills[line] and " " .. skills[line] or "")
                .. (#known > 0 and " (" .. count(#known, "recipe") .. ")" or "")
        end
        rows[#rows + 1] = { art = "npc", name = who(p.key) .. (p.me and " (you)" or ""),
            details = #parts > 0 and table.concat(parts, DOT) or "No professions" }
    end
    if #text < 2 then return rows end
    -- who can make it
    local makers = {}
    for _, p in ipairs(list) do
        for line, spells in pairs(p.lines) do
            for _, spell in ipairs(type(line) == "number" and type(spells) == "table" and spells or {}) do
                local r = ns.Recipes.Get(spell)
                if r and r.name:lower():find(text, 1, true) then
                    makers[spell] = makers[spell] or {}
                    table.insert(makers[spell], who(p.key) .. (p.me and " (you)" or ""))
                end
            end
        end
    end
    local found = {}
    for spell, names in pairs(makers) do
        local r = ns.Recipes.Get(spell)
        found[#found + 1] = { item = r.makes, art = "recipe", name = r.name, details = "Made by " .. table.concat(names, ", "),
            right = professionName(r.skillLine), one = { "Open", function() UI.Open("recipe", spell) end } }
    end
    table.sort(found, function(a, b) return a.name < b.name end)
    for i = 1, math.min(MOST, #found) do rows[#rows + 1] = found[i] end
    return rows
end

function build.goals()
    local rows = {}
    for _, g in ipairs(ns.Goals.List()) do
        local function change(by) return function() UI.SideCards.Collect(g.item, g.want + by) end end
        rows[#rows + 1] = { item = g.item, name = g.name, details = ("%d of %d"):format(g.have, g.want), right = g.done and "Done" or g.want - g.have .. " to go",
            good = g.done, one = { "More", change(STEP) }, two = { g.want > STEP and "Fewer" or "Take off", change(-STEP) } }
    end
    return rows
end

function build.nodes()
    local zone, by, order = ns.Game.Zone(), {}, {}
    if zone.inInstance then return {} end
    local north, west = ns.Game.Position()
    for _, node in ipairs(ns.Nodes.All(zone.map)) do
        local g = by[node.name]
        if not g then
            g = { name = node.name, kind = node.kind, skill = node.skill, item = node.item, n = 0, own = 0 }
            by[node.name] = g
            order[#order + 1] = g
        end
        if node.own then g.own = g.own + 1 else g.n = g.n + 1 end
        if north and node.n then
            local away = (node.n - north) ^ 2 + (node.w - west) ^ 2
            if not g.away or away < g.away then g.away, g.near = away, node end
        end
    end
    table.sort(order, function(a, b)
        if a.kind ~= b.kind then return a.kind < b.kind end
        if a.skill ~= b.skill then return a.skill < b.skill end
        return a.name < b.name
    end)
    local rows = {}
    for _, g in ipairs(order) do
        local line = ns.Nodes.LINE[g.kind]
        local mine = ns.State.Profession(line)
        local parts = { professionName(line) .. " " .. g.skill, count(g.n, "place") }
        if g.own > 0 then parts[#parts + 1] = "you found " .. g.own end
        rows[#rows + 1] = { item = g.item, art = "mining", name = g.name, details = table.concat(parts, DOT),
            right = mine and (mine.skill >= g.skill and "You can gather it" or "Needs " .. g.skill - mine.skill .. " more skill") or "",
            good = mine ~= nil and mine.skill >= g.skill,
            one = g.near and { "Pin", function() ns.Waypoint.Show(zone.map, g.near.x, g.near.y, g.name) end } or nil }
    end
    return rows
end

function build.fishing()
    local rows = {}
    for _, w in ipairs(ns.Fishing.Log()) do
        local zone, parts = ns.Data.maps and ns.Data.maps[w.map], {}
        for i = 1, math.min(4, #w.items) do parts[i] = w.items[i].n .. " " .. ns.Recipes.ItemName(w.items[i].item) end
        rows[#rows + 1] = { item = w.items[1] and w.items[1].item, art = "fishing", name = (zone and zone.name or "?") .. ": " .. count(w.n, "catch"):gsub("catchs$", "catches"),
            details = table.concat(parts, ", "), right = w.worth > 0 and "~" .. ns.Prices.Format(w.worth) or "" }
    end
    return rows
end

function build.selling()
    local rows = {}
    for _, s in ipairs(ns.Selling.List()) do
        local always = s.mark == "sell"
        rows[#rows + 1] = { item = s.item, name = s.name, details = always and "Sold at every vendor" or "Never sold by the Compendium",
            right = always and "Always" or "Never", good = always,
            one = { "Take off", function() ns.Selling.SetMark(s.item, nil) end },
            two = { always and "Never" or "Always", function() ns.Selling.SetMark(s.item, always and "keep" or "sell") end } }
    end
    return rows
end

-- A row -------------------------------------------------------------------------------------------------

local function buildRow(list)
    local f = list:GetParent()
    local row = CreateFrame("Frame", nil, list)
    row.surface = CreateFrame("Frame", nil, row)
    row.surface:SetPoint("TOPLEFT", row, "TOPLEFT", 0, 0)
    row.surface:SetPoint("BOTTOMRIGHT", row, "BOTTOMRIGHT", 0, 4)
    row.surface:SetFrameLevel(row:GetFrameLevel())
    row.surface.shape = W.Rounded(row.surface, "card", "panel", "border")
    W.Rim(row.surface, 8)
    row.icon = W.GlowIcon(row, 28)
    row.icon:SetPoint("LEFT", row, "LEFT", 10, 2)
    row.name = W.Text(row, "")
    W.Font(row.name, "strong", "heading")
    row.details = W.Text(row, "", true)
    for fs, y in pairs({ [row.name] = -7, [row.details] = -28 }) do
        fs:SetWordWrap(false)
        fs:SetPoint("TOPLEFT", row, "TOPLEFT", 50, y)
        fs:SetPoint("TOPRIGHT", row, "TOPRIGHT", -330, y)
    end
    local function press(which)
        return function()
            row.record[which][2]()
            f:Apply(false)
        end
    end
    row.one = W.Button(row, "Open", press("one"))
    row.one.minWidth = 70
    row.one:SetPoint("RIGHT", row, "RIGHT", -10, 2)
    row.two = W.Chip(row, "Fewer", press("two"))
    row.two.minWidth = 70
    row.two:SetPoint("RIGHT", row.one, "LEFT", -6, 0)
    row.right = W.Caption(row, "", "good")
    row.right:SetWordWrap(false)
    row.right:SetJustifyH("RIGHT")
    return row
end

local function fillRow(row, r)
    row.record = r
    -- in a narrow list the words get the whole width, and the rest a line of its own under them
    local narrow = row:GetParent().narrow
    row.icon:ClearAllPoints()
    row.icon:SetPoint(narrow and "TOPLEFT" or "LEFT", row, narrow and "TOPLEFT" or "LEFT", 10, narrow and -10 or 2)
    row.one:ClearAllPoints()
    row.one:SetPoint(narrow and "BOTTOMRIGHT" or "RIGHT", row, narrow and "BOTTOMRIGHT" or "RIGHT", -10, narrow and 10 or 2)
    if r.item then row.icon:SetItem(r.item) else row.icon:SetPainted(r.art) end
    row.name:SetText(r.name)
    row.details:SetText(r.details)
    row.right:SetText(r.right or "")
    W.TextColor(row.right, r.good and "good" or "textDim")
    row.right:ClearAllPoints()
    if narrow then row.right:SetPoint("BOTTOMLEFT", row, "BOTTOMLEFT", 50, 14)
    elseif r.two then row.right:SetPoint("RIGHT", row.two, "LEFT", -12, 0)
    elseif r.one then row.right:SetPoint("RIGHT", row.one, "LEFT", -12, 0)
    else row.right:SetPoint("RIGHT", row, "RIGHT", -14, 2) end
    for key in pairs({ one = true, two = true }) do
        row[key]:SetShown(r[key] ~= nil)
        if r[key] then row[key]:SetLabel(r[key][1]) end
    end
    -- without buttons the words get their room
    for fs, y in pairs({ [row.name] = -7, [row.details] = -28 }) do
        fs:SetPoint("TOPRIGHT", row, "TOPRIGHT", narrow and -12 or (r.two or r.one and r.right) and -330 or -170, y)
    end
end

-- The page ------------------------------------------------------------------------------------------------

local mode = "cooldowns"

local function status()
    if mode == "nodes" then
        local zone = ns.Game.Zone()
        local map = ns.Data.maps and ns.Data.maps[zone.map]
        return (map and map.name or "Here") .. DOT .. "You found " .. count(ns.Nodes.Count(), "place") .. " in all zones"
    elseif mode == "fishing" then
        local today = ns.Fishing.Session()
        return "Since you logged in: " .. count(today.n, "catch"):gsub("catchs$", "catches") .. (today.worth > 0 and ", worth ~" .. ns.Prices.Format(today.worth) or "")
    end
    if mode == "selling" then return "Sold for you so far: " .. ns.Prices.Format(tonumber(ns.DB().sellTotal) or 0) end
    return ""
end

local function buildPage(parent)
    local f = CreateFrame("Frame", nil, parent)
    f.text, f.tabs = "", {}
    for _, spec in ipairs(MODES) do
        local b = W.Tab(f, spec[2], function() mode = spec[1]; f:Apply(true) end, spec[3])
        b.mode = spec[1]
        f.tabs[#f.tabs + 1] = b
    end
    f.filterBox = W.FilterBox(f, "Filter this list")
    f.status = W.Text(f, "")
    f.status:SetWordWrap(false)
    f.note = W.Text(f, "", true)
    W.Font(f.note, "body", "small")
    f.note:SetWordWrap(false)
    f.list = ns.List.Create(f, 56, buildRow, fillRow)
    f.empty = W.Text(f.list, "", true)
    f.empty:SetWordWrap(true)
    f.empty:SetPoint("TOPLEFT", f.list, "TOPLEFT", 8, -8)
    f.empty:SetPoint("TOPRIGHT", f.list, "TOPRIGHT", -8, -8)

    function f:Arrange()
        local Fit, w = ns.Fit, self:GetWidth()
        local y = Fit.Flow(self, self.tabs, 0, 0, w, 4) + 6
        local narrow = w < Fit.NARROW
        self.filterBox:ClearAllPoints()
        self.filterBox:SetPoint("TOPRIGHT", self, "TOPRIGHT", 0, -y)
        self.filterBox:SetWidth(narrow and w or 230)
        if narrow then y = y + Fit.ROW end
        self.status:SetPoint("TOPLEFT", self, "TOPLEFT", 2, -(y + (narrow and 0 or 6)))
        local said = (self.status:GetText() or "") ~= ""
        local high = Fit.Text(self.status, narrow and w - 4 or w - 240, 16, 2)
        y = y + (narrow and (said and high + 4 or 0) or math.max(32, high + 10))
        self.note:SetPoint("TOPLEFT", self, "TOPLEFT", 2, -y)
        local low = self:GetHeight() < Fit.LOW
        self.note:SetShown(not low)
        if not low then y = y + math.max(22, Fit.Text(self.note, w - 4, 14, 3) + 6) end
        self.list.narrow = narrow
        self.list:Shape(narrow and 82 or 56)
        self.list:ClearAllPoints()
        self.list:SetPoint("TOPLEFT", self, "TOPLEFT", 0, -y)
        self.list:SetPoint("BOTTOMRIGHT", self, "BOTTOMRIGHT", 0, 0)
        self.list:Refresh()
    end
    ns.Fit.Live(f, f.Arrange)

    function f:SetFilter(text)
        self.text = text:lower():match("^%s*(.-)%s*$")
        self:Apply(true)
    end
    function f:Apply(toTop)
        for _, b in ipairs(self.tabs) do b:MarkSelected(b.mode == mode) end
        self.note:SetText(HINT[mode])
        self.status:SetText(ns.Data and status() or "")
        local rows = {}
        for _, r in ipairs(ns.Data and build[mode](self.text) or {}) do
            if self.text == "" or (r.name .. " " .. r.details):lower():find(self.text, 1, true) then rows[#rows + 1] = r end
        end
        self.empty:SetText(not ns.Data and "Install the matching ForeverCompendium_Data folder and restart the game."
            or self.text ~= "" and "Nothing here matches. Clear the filter to see all." or EMPTY[mode])
        self.empty:SetShown(#rows == 0)
        self:Arrange()
        self.list:SetItems(rows)
        if toTop then self.list:ScrollToTop() end
    end
    return f
end

function Tracker.Open(which)
    mode = which or mode
    UI.Open("tracker")
end

UI.RegisterPage("tracker", {
    favourite = false, recent = false,
    title = function() return "Tracker" end,
    build = buildPage,
    show = function(f, _, opened) f:Apply(opened) end,
})
