local ADDON, ns = ...
local UI, W, Leveling = ns.UI, ns.Widgets, ns.Leveling
local DOT = "   ·   "
local STOPS = 6
local number, count = Leveling.Number, Leveling.Count

UI.Leveling = {}

local MODES = { {"route", "Route", "pin"}, {"prizes", "Don't miss", "favourites"}, {"skips", "Skip", "recent"},
    {"dungeons", "Dungeon quests", "dungeons"}, {"characters", "My characters", "npc"} }
-- the look of a verdict: a colour of W.Grade, and the word
local VERDICT = { miss = { "easy", "Don't miss" }, best = { "easy", "Worth it" }, good = { "effort", "Fine" },
    skip = { "group", "Skip" } }

local function now() return time and time() or 0 end
local function clock() return GetTime and GetTime() or 0 end

-- What the page knows is worked out once, and again after something changed. ------------------------

local known
local function forget() known = nil end
UI.Leveling.Forget = forget

local function facts()
    if known and known.data == ns.Data and clock() - known.at < 60 then return known end
    local who = Leveling.Who()
    known = { data = ns.Data, at = clock(), who = who, route = Leveling.Route(who, STOPS) }
    known.log, known.ready = Leveling.Log(who)
    known.next = Leveling.Next(who, known.route)
    return known
end
UI.Leveling.Facts = facts

-- Words ---------------------------------------------------------------------------------------------

local function zoneName(map)
    local zone = ns.Data.maps and ns.Data.maps[map]
    return zone and zone.name or "?"
end

local function spot(p) return ("%s %.0f, %.0f"):format(zoneName(p.map), 100 * p.x, 100 * p.y) end

local function minutes(n)
    n = math.max(1, math.floor(n + .5))
    return n < 60 and n .. " min" or ("%d h %02d"):format(math.floor(n / 60), n % 60)
end

local function rewardWords(r)
    local name = ns.Recipes.ItemName(r.item)
    local how = r.bag and r.bag .. " slots" or r.gain and ("+%.0f%%"):format(100 * r.gain)
        or r.levels and ("+" .. count(r.levels, "item level")) or nil
    return name .. (how and " (" .. how .. ")" or "") .. (r.later and ", from level " .. r.later or "")
end

-- "Kill 15 Defias Trappers"... the data has only names and numbers: "15 Defias Trapper, 15 Defias Smuggler"
local function taskWords(q)
    local parts = {}
    for _, go in ipairs(q.go or {}) do
        if go.what then parts[#parts + 1] = (go.n and go.n > 1 and go.n .. " " or "") .. go.what end
    end
    return #parts > 0 and table.concat(parts, ", ") or nil
end

local function statusLine(f)
    local who = f.who
    if who.level >= 60 then return "Level 60: the other tabs still show rewards and your other characters." end
    local left = who.most - who.xp
    local parts = { ("Level %d"):format(who.level) }
    if who.most > 0 then parts[#parts + 1] = number(left) .. " XP to go" end
    if who.rested > 0 and who.most > 0 then parts[#parts + 1] = ("rested %.0f%%"):format(100 * who.rested / who.most) end
    local rate = Leveling.Rate(clock())
    if rate and who.most > 0 then
        parts[#parts + 1] = number(rate) .. " XP an hour, " .. minutes(60 * left / rate) .. " left"
    end
    if f.ready > 0 then parts[#parts + 1] = number(f.ready) .. " XP ready to hand in" end
    return table.concat(parts, DOT)
end
UI.Leveling.StatusLine = statusLine

-- The rows of each tab --------------------------------------------------------------------------------

local function head(rows, title, note, right, place, label)
    rows[#rows + 1] = { head = title, note = note, right = right, place = place, label = label }
end

local build = {}

function build.route(f, rows)
    if #f.log > 0 then
        head(rows, "In your log", f.ready > 0 and "Hand in what is ready on your way" or "Finish these first, the best at the top",
            f.ready > 0 and number(f.ready) .. " XP ready" or nil)
        for _, r in ipairs(f.log) do rows[#rows + 1] = r end
    end
    for i, stop in ipairs(f.route) do
        local note = { count(#stop.rows, "quest"), "about " .. minutes(stop.minutes) .. " there" }
        if stop.travel >= 1 then note[#note + 1] = minutes(stop.travel) .. " to get there" end
        note[#note + 1] = ("level %.1f to %.1f"):format(math.floor(stop.from * 10) / 10, math.floor(stop.to * 10) / 10)
        head(rows, i .. ". " .. stop.name, table.concat(note, DOT), number(stop.xp) .. " XP", stop.hub, stop.name)
        for _, r in ipairs(stop.rows) do rows[#rows + 1] = r end
    end
end

function build.prizes(f, rows)
    for _, r in ipairs(Leveling.Prizes(f.who)) do rows[#rows + 1] = r end
end

function build.skips(f, rows)
    for _, r in ipairs(Leveling.Skips(f.who)) do rows[#rows + 1] = r end
end

function build.dungeons(f, rows)
    for _, d in ipairs(Leveling.Dungeons(f.who)) do
        head(rows, d.name, count(#d.rows, "quest") .. DOT .. "Take them all before you go in", number(d.xp) .. " XP")
        for _, r in ipairs(d.rows) do rows[#rows + 1] = r end
    end
end

function build.characters(_, rows)
    for _, c in ipairs(Leveling.Characters(now())) do rows[#rows + 1] = { character = c } end
end

local HINT = {
    route = "The best XP for the time first, kills and the way there counted. Times are estimates.",
    prizes = "Upgrades, big bags and class quests, up to 4 levels ahead.",
    skips = "What you can take now and is not worth your time. Do it anyway puts one back on the route.",
    dungeons = "Dungeon quests pay a lot when you have them all before the run.",
    characters = "Most rested first: rested XP doubles what kills give. Log in once on each character to add it.",
}
local EMPTY = {
    route = "Nothing on record for this level. Look at Don't miss, or turn off your skips with Reset skips.",
    prizes = "No quest reward near your level beats what you wear.",
    skips = "Nothing here to skip right now.",
    dungeons = "No dungeon quests near your level.",
    characters = "Log in once on each of your characters to see them here.",
}

local function matches(r, text)
    if text == "" or r.head then return true end
    if r.character then return (r.character.name .. " " .. (r.character.zone or "")):lower():find(text, 1, true) ~= nil end
    local q = r.q
    local all = { q.name, q.start and q.start.who or "", q.start and zoneName(q.start.map) or "", zoneName(q.stop.map),
        q.dungeon or "", r.judge.reward and ns.Recipes.ItemName(r.judge.reward.item) or "" }
    return table.concat(all, " "):lower():find(text, 1, true) ~= nil
end

local function filtered(rows, text)
    if text == "" then return rows end
    local out = {}
    for _, r in ipairs(rows) do
        if r.head and out[#out] and out[#out].head then out[#out] = nil end     -- a heading with nothing under it
        if matches(r, text) then out[#out + 1] = r end
    end
    if out[#out] and out[#out].head then out[#out] = nil end
    return out
end

-- A row -----------------------------------------------------------------------------------------------

local function line(row, top, right, size, dim)
    local fs = W.Text(row, "", dim)
    if size then W.Font(fs, "body", size) end
    fs:SetWordWrap(false)
    fs:SetPoint("TOPLEFT", row, "TOPLEFT", 12, -top)
    fs:SetPoint("TOPRIGHT", row, "TOPRIGHT", -right, -top)
    return fs
end

local function buildRow(list)
    local f = list:GetParent()
    local row = CreateFrame("Frame", nil, list)
    row.surface = CreateFrame("Frame", nil, row)
    row.surface:SetPoint("TOPLEFT", row, "TOPLEFT", 0, 0)
    row.surface:SetPoint("BOTTOMRIGHT", row, "BOTTOMRIGHT", 0, 4)
    row.surface.shape = W.Rounded(row.surface, "card", "panel", "border")
    W.Rim(row.surface, 8)
    row.surface:SetFrameLevel(row:GetFrameLevel())
    row.name = line(row, 7, 220)
    W.Font(row.name, "strong", "heading")
    row.details = line(row, 29, 220)
    row.info = line(row, 47, 220, "small", true)
    row.item = W.ItemButton(row, nil)
    row.item:SetPoint("TOPLEFT", row, "TOPLEFT", 12, -44)
    row.action = W.Button(row, "Pin", function()
        local r = row.record
        local place = r.place
        if r.quest then place = Leveling.Place(r.quest, r.log) end
        if place then ns.Waypoint.Show(place.map, place.x, place.y, r.label or r.q and r.q.name or r.head) end
    end)
    row.action.minWidth = 92
    row.action:SetPoint("TOPRIGHT", row, "TOPRIGHT", -10, -6)
    row.mark = W.Chip(row, "Skip it", function()
        Leveling.Mark(row.record.quest, row.record.judge.verdict == "skip" and "do" or "skip")
        forget()
        f:Apply(false)
    end)
    row.mark.minWidth = 92
    row.mark:SetPoint("BOTTOMRIGHT", row, "BOTTOMRIGHT", -10, 10)
    row.verdict = W.Grade(row)
    row.verdict:SetPoint("TOPRIGHT", row, "TOPRIGHT", -112, -9)
    row.xp = W.Caption(row, "", "good")
    row.xp:SetWordWrap(false)
    row.xp:SetJustifyH("RIGHT")
    row.xp:SetPoint("TOPRIGHT", row, "TOPRIGHT", -112, -31)
    -- in a narrow list the words get the whole width, and the rest a line of its own under them
    function row:Shape(narrow)
        if self.narrow == narrow then return end
        self.narrow = narrow
        for fs, y in pairs({ [self.name] = -7, [self.details] = -29, [self.info] = -47 }) do
            fs:SetPoint("TOPRIGHT", self, "TOPRIGHT", -(narrow and 12 or 220), y)
        end
        for _, part in ipairs({ self.action, self.verdict, self.xp }) do part:ClearAllPoints() end
        if narrow then
            self.action:SetPoint("RIGHT", self.mark, "LEFT", -6, 0)
            self.verdict:SetPoint("BOTTOMLEFT", self, "BOTTOMLEFT", 12, 12)
            self.xp:SetPoint("BOTTOMLEFT", self, "BOTTOMLEFT", 84, 14)
            self.info:SetWordWrap(true)
            self.info:SetMaxLines(2)
        else
            self.info:SetWordWrap(false)
            self.info:SetMaxLines(1)
            self.action:SetPoint("TOPRIGHT", self, "TOPRIGHT", -10, -6)
            self.verdict:SetPoint("TOPRIGHT", self, "TOPRIGHT", -112, -9)
            self.xp:SetPoint("TOPRIGHT", self, "TOPRIGHT", -112, -31)
        end
    end
    return row
end

local function whereTo(r)
    local q = r.q
    if r.log == "ready" then return "Hand in: " .. (q.stop.who or "?") .. ", " .. spot(q.stop) end
    if r.log == "active" then
        return (taskWords(q) or "Then to " .. (q.stop.who or "?")) .. ", " .. spot(q.go and q.go[1] or q.stop)
    end
    if not q.start then return "Starts with an item: " .. (q.item and ns.Recipes.ItemName(q.item) or "a drop") end
    return (q.start.who or "?") .. ", " .. spot(q.start)
end

local function infoWords(r)
    local q, j, parts = r.q, r.judge, {}
    if j.verdict == "skip" then parts[#parts + 1] = "Skip: " .. j.why
    elseif j.why then parts[#parts + 1] = j.why:sub(1, 1):upper() .. j.why:sub(2) end
    if j.mine then parts[#parts + 1] = "Took you " .. minutes(j.mine / 60) end
    if r.soon then parts[#parts + 1] = "From level " .. r.soon
    elseif not r.open and not r.log then
        local before = q.any and q.any[1] or q.all and q.all[1]
        before = before and ns.Data.quests[before]
        parts[#parts + 1] = before and "After " .. before.name or "Not open yet"
    end
    if r.hard and not q.dungeon then parts[#parts + 1] = q.elite and "Elite: bring a friend" or "Hard for your level" end
    if j.opens then parts[#parts + 1] = "Leads to " .. rewardWords(j.opens.reward)
    elseif j.follows > 0 and j.verdict ~= "skip" then parts[#parts + 1] = "Opens " .. count(j.follows, "more quest") end
    if not r.log then parts[#parts + 1] = taskWords(q) end
    return table.concat(parts, DOT)
end

local function fillCharacter(row, c)
    row.name:SetText(c.name .. (c.me and " (you)" or ""))
    local class = c.class and c.class:sub(1, 1) .. c.class:sub(2):lower() or nil
    row.details:SetText(table.concat({ ("Level %d"):format(c.level) .. (class and " " .. class or ""),
        c.level < 60 and ("%.0f%% into the level"):format(100 * c.share) or "Done leveling",
        c.zone and (c.resting and "resting in " or "in ") .. c.zone or nil }, DOT))
    local parts = {}
    if c.next then parts[#parts + 1] = "Next stop: " .. c.next end
    if c.skills and c.skills ~= "" then parts[#parts + 1] = c.skills end
    row.info:SetText(table.concat(parts, DOT))
    row.xp:SetText(c.level < 60 and ("about %.0f%% rested"):format(100 * c.rested) .. (c.full and " (full)" or "") or "")
end

local function fillRow(row, r)
    row.record = r
    row:Shape(row:GetParent().narrow or false)
    local quest = r.quest ~= nil
    local reward = quest and r.judge.reward or nil
    row.surface.shape:Color(r.head and "well" or "panel", r.head and "selected" or "border")
    row.surface.rim:Strong(r.head ~= nil)
    row.action:SetShown(r.place ~= nil or quest and Leveling.Place(r.quest, r.log) ~= nil)
    row.mark:SetShown(quest)
    row.item:SetShown(reward ~= nil)
    row.verdict:SetShown(false)
    row.info:SetPoint("TOPLEFT", row, "TOPLEFT", 12, -47)
    row.details:SetWordWrap(r.head ~= nil)          -- a heading has nothing under it
    row.details:SetMaxLines(r.head and 2 or 1)
    if r.character then return fillCharacter(row, r.character) end
    if r.head then
        row.name:SetText(r.head)
        row.details:SetText(r.note or "")
        row.info:SetText("")
        row.xp:SetText(r.right or "")
        row.action:SetLabel("Map pin")
        return
    end
    local q, verdict = r.q, VERDICT[r.judge.verdict]
    row.name:SetText(("[%d] %s"):format(q.level, q.name))
    row.details:SetText(whereTo(r))
    row.info:SetText(infoWords(r))
    row.xp:SetText(number(r.judge.xp) .. " XP")
    row.action:SetLabel(select(2, Leveling.Place(r.quest, r.log)) or "Pin")
    row.mark:SetLabel(r.judge.verdict == "skip" and "Do it anyway" or "Skip it")
    row.verdict:Set(verdict[1], verdict[2])
    if reward then
        row.item:SetItem(reward.item)
        row.item:SetMaxWidth(math.max(120, math.min(260, (row:GetParent():GetWidth() - 240) / 2)))
        row.info:SetPoint("TOPLEFT", row, "TOPLEFT", 12 + row.item:GetWidth() + 10, -47)
        local how = rewardWords(reward):match("%s(%(.-%).*)$") or reward.later and "from level " .. reward.later or ""
        local rest = infoWords(r)
        row.info:SetText(how .. (how ~= "" and rest ~= "" and DOT or "") .. rest)
    end
end

-- The guide: always the next thing to do ----------------------------------------------------------------

local guided       -- what was pinned last, so it is said once
local function guide(again)
    if not ns.State.Mine("questGuide").on or not UI.EnsureData() then return end
    local zone = ns.Game.Zone()
    if zone and zone.inInstance then return end
    local step = facts().next
    local key = step and step.verb .. step.quest
    if not step or (key == guided and not again) then return end
    guided = key
    local q = ns.Data.quests[step.quest]
    ns.Waypoint.Place(step.place.map, step.place.x, step.place.y, q.name)
    ns.Print(("Next: %s: %s. %s, %s."):format(step.verb:lower(), q.name, step.place.who or step.place.what or "The spot", spot(step.place)))
end
UI.Leveling.Guide = guide

-- What the game tells us --------------------------------------------------------------------------------

local pending
local function changed()
    forget()
    if pending then return end
    pending = true
    C_Timer.After(1, function()
        pending = false
        ns.Guarded("leveling", function()
            Leveling.Remember(now())
            if InCombatLockdown and InCombatLockdown() then return end      -- the pin can wait
            guide(false)
            local page = UI.PageFrame("leveling")
            if page and page:IsVisible() then page:Apply(false) end
        end)
    end)
end
for _, event in ipairs({ "QUEST_ACCEPTED", "QUEST_TURNED_IN", "QUEST_REMOVED", "UNIT_QUEST_LOG_CHANGED", "PLAYER_LEVEL_UP",
        "PLAYER_EQUIPMENT_CHANGED", "ZONE_CHANGED_NEW_AREA" }) do
    ns.On(event, changed)
end
ns.On("PLAYER_REGEN_ENABLED", function() if ns.State.Mine("questGuide").on then changed() end end)
ns.On("PLAYER_XP_UPDATE", function() Leveling.Watch(clock()) end)
ns.On("PLAYER_ENTERING_WORLD", function() Leveling.Watch(clock()) end)
ns.On("PLAYER_UPDATE_RESTING", function() Leveling.Remember(now()) end)
ns.On("PLAYER_LOGOUT", function()
    Leveling.Remember(now(), known and (known.route[1] and known.route[1].name or false) or nil)
end)

-- A word in chat when a quest giver offers a quest to skip, or one not to miss.
local told = {}
ns.On("QUEST_DETAIL", function()
    if ns.DB().questHintOff or type(GetQuestID) ~= "function" then return end
    local id = ns.Game.Plain(GetQuestID())
    -- only when the data is there: a talk with an innkeeper is no reason to load it, the guide is
    if not id or told[id] or not (ns.Data or (ns.State.Mine("questGuide").on and UI.EnsureData())) then return end
    local q = ns.Data.quests and ns.Data.quests[id]
    if not q then return end
    told[id] = true
    local j = Leveling.Judge(id, facts().who)
    if j.verdict == "skip" then
        ns.Print(("%s: you can skip this one, %s."):format(q.name, j.why))
    elseif j.verdict == "miss" or j.opens then
        ns.Print(("%s: don't miss it, %s."):format(q.name, j.reward and "it gives " .. rewardWords(j.reward)
            or j.opens and "it leads to " .. rewardWords(j.opens.reward) or j.why))
    end
end)

-- The page ----------------------------------------------------------------------------------------------

local function buildPage(parent)
    local f = CreateFrame("Frame", nil, parent)
    f.mode, f.text, f.tabs = "route", "", {}
    for _, spec in ipairs(MODES) do
        local b = W.Tab(f, spec[2], function() f.mode = spec[1]; f:Apply(true) end, spec[3])
        b.mode = spec[1]
        f.tabs[#f.tabs + 1] = b
    end
    f.status = W.Text(f, "")
    f.status:SetWordWrap(false)
    f.bar = W.Progress(f)
    f.guide = W.Chip(f, "Guide me", function()
        local mine = ns.State.Mine("questGuide")
        mine.on = not mine.on or nil
        guided = nil
        guide(true)
        f:Apply(false)
    end)
    f.reset = W.Chip(f, "Reset skips", function()
        local marks = ns.State.Mine("questMarks")
        for id in pairs(marks) do marks[id] = nil end
        forget()
        f:Apply(true)
    end)
    f.reset:SetPoint("LEFT", f.guide, "RIGHT", 6, 0)
    f.filterBox = W.FilterBox(f, "Filter quest, zone or reward")
    f.note = W.Text(f, "", true)
    W.Font(f.note, "body", "small")
    f.note:SetWordWrap(false)
    f.list = ns.List.Create(f, 72, buildRow, fillRow)
    f.empty = W.Text(f.list, "", true)
    f.empty:SetWordWrap(true)
    f.empty:SetPoint("TOPLEFT", f.list, "TOPLEFT", 8, -8)
    f.empty:SetPoint("TOPRIGHT", f.list, "TOPRIGHT", -8, -8)

    function f:Arrange()
        local Fit, w = ns.Fit, self:GetWidth()
        local y = Fit.Flow(self, self.tabs, 0, 0, w, 4) + 8
        -- a low page leaves out the words and the bar: the game shows both elsewhere
        local low = self:GetHeight() < Fit.LOW
        self.status:SetShown(not low)
        self.bar:SetShown(not low)
        self.note:SetShown(not low)
        self.status:SetPoint("TOPLEFT", self, "TOPLEFT", 2, -y)
        if not low then y = y + Fit.Text(self.status, w - 4, 16, 2) + 4 end
        self.bar:SetPoint("TOPLEFT", self, "TOPLEFT", 0, -y)
        self.bar:SetPoint("TOPRIGHT", self, "TOPRIGHT", 0, -y)
        if not low then y = y + 12 end
        self.guide:SetPoint("TOPLEFT", self, "TOPLEFT", 0, -y)
        local left = self.guide:GetWidth() + 6 + (self.reset:IsShown() and self.reset:GetWidth() + 6 or 0)
        self.filterBox:ClearAllPoints()
        if left + 130 > w then
            y = y + Fit.ROW
            left = 0
        end
        self.filterBox:SetPoint("TOPRIGHT", self, "TOPRIGHT", 0, -(y - 2))
        self.filterBox:SetWidth(math.min(230, w - left))
        y = y + Fit.ROW
        self.note:SetPoint("TOPLEFT", self, "TOPLEFT", 2, -y)
        if not low then y = y + Fit.Text(self.note, w - 4, 14, 3) + 6 end
        self.list.narrow = w < Fit.NARROW
        self.list:Shape(self.list.narrow and 112 or 72)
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
        for _, b in ipairs(self.tabs) do b:MarkSelected(b.mode == self.mode) end
        local rows, has = {}, ns.Data and ns.Data.quests
        if has then
            local all = facts()
            self.status:SetText(statusLine(all))
            self.bar:Set(all.who.most > 0 and all.who.xp / all.who.most or 0)
            build[self.mode](all, rows)
        end
        self.guide:MarkSelected(ns.State.Mine("questGuide").on or false)
        self.reset:SetShown(next(ns.State.Mine("questMarks")) ~= nil)
        self.note:SetText(HINT[self.mode])
        rows = filtered(rows, self.text)
        self.empty:SetText(not has and "Install the matching ForeverCompendium_Data folder and restart the game to see quests."
            or self.text ~= "" and "Nothing here matches. Clear the filter to see all." or EMPTY[self.mode])
        self.empty:SetShown(#rows == 0)
        self:Arrange()
        self.list:SetItems(rows)
        if toTop then self.list:ScrollToTop() end
    end
    return f
end

UI.RegisterPage("leveling", {
    favourite = false, recent = false,
    title = function() return "Leveling" end,
    build = buildPage,
    show = function(f, _, opened)
        Leveling.Remember(now())
        if opened then forget() end
        f:Apply(opened)
    end,
})
