local ADDON, ns = ...
local UI, W, Farms = ns.UI, ns.Widgets, ns.Farms
local money = ns.Prices.Format
local DOT = "   ·   "
local pending

UI.Farms = {}
-- kind: only sites of this kind ("fish"), or nil for all.
-- sort, mine: an order ("money") to start with, and "My level & skills" whatever the player chose.
function UI.Farms.Open(mode, text, here, kind, sort, mine)
    pending = { mode = mode, text = text or "", here = here, kind = kind, sort = sort, mine = mine }
    UI.Open("farms")
end

-- Once a day for each character, a moment after login: the best farms of today, in chat (owner's
-- request, "daily checks on best gold farms"). It waits for a quiet moment, because the data is
-- read for it, and says nothing without TSM's prices.
local TIP_DELAY, TIP_AGAIN = 20, 60
local function tip()
    local mine, day = ns.State.Mine("dailyTip"), date and date("%Y-%m-%d")
    if ns.DB().tipOff or not day or mine.day == day or not ns.Prices.HasMarket() then return end
    local zone = ns.Game.Zone()
    if (InCombatLockdown and InCombatLockdown()) or (zone and zone.inInstance) then
        C_Timer.After(TIP_AGAIN, function() ns.Guarded("tip of the day", tip) end)
        return
    end
    if not UI.EnsureData() then return end
    local lines = Farms.Tip()
    if #lines == 0 then return end
    mine.day = day
    ns.Print("Forever Compendium: best farms for you today. /fc today shows the list.")
    for _, text in ipairs(lines) do ns.Print("  " .. text) end
end
UI.Farms.Tip = tip
ns.On("PLAYER_LOGIN", function()
    C_Timer.After(TIP_DELAY, function() ns.Guarded("tip of the day", tip) end)
end)

-- "1 loot", "4 loots"
local function count(n, word)
    return n .. " " .. word .. (n == 1 and "" or "s")
end

local function age(days)
    return days == 0 and "today" or (days == 1 and "1 day ago" or days .. " days ago")
end

-- "AH today", or whose price it is
local function asked(q)
    return q.tsm and "TSM price" or "AH " .. age(q.age)
end

-- "+137% over usual", "12% under usual"; nothing on an ordinary day
local function trend(change)
    local percent = change and math.floor(100 * change + .5) or 0
    if percent >= 10 then return "+" .. percent .. "% over usual" end
    if percent <= -10 then return -percent .. "% under usual" end
end

local function clock()
    return GetTime and GetTime() or 0
end

local function status(p)
    local parts = { ns.Recipes.ItemName(p.item), ("%+d in bags"):format(p.net),
        ("%d:%02d"):format(math.floor(p.seconds / 60), math.floor(p.seconds % 60)) }
    if p.rate then parts[#parts + 1] = ("%.1f/hr"):format(p.rate) end
    if p.value then parts[#parts + 1] = "~" .. money(p.value) .. "/hr at AH asks" end
    return table.concat(parts, DOT)
end

local function line(parent, top, dim, right)
    local fs = W.Text(parent, "", dim)
    fs:SetWordWrap(false)
    fs:SetPoint("TOPLEFT", parent, "TOPLEFT", 8, -top)
    fs:SetPoint("TOPRIGHT", parent, "TOPRIGHT", -(right or 8), -top)
    return fs
end

local function displayPoint(row)
    local r = row.record
    local e, pos = r.e, row.point
    local s = e.site
    local x, y = s.points[pos * 2 - 1], s.points[pos * 2]
    row.action:SetLabel(#s.points > 2 and ("Pin " .. pos .. "/" .. #s.points / 2) or "Map pin")
    row.details:SetText(table.concat({ e.zone,
        ("%.1f, %.1f"):format(100 * x, 100 * y), e.source,
        s.npc and ("Lv " .. e.low .. ((e.high and e.high ~= e.low) and "-" .. e.high or ""))
            or Farms.names[s.kind] .. (s.skill and (" " .. s.skill) or "") }, DOT))
end

-- How often the material comes. What Forever's own loots show, when there are
-- enough of them; a chance from older tables is only "listed", and stands
-- beside a count that is too small or too poor to replace it.
local ENOUGH_LOOTS = 20
local function addChance(facts, s)
    local came = s.got and s.sample and s.got .. " from " .. count(s.sample, "loot")
    if s.recent then
        facts[#facts + 1] = "4 weeks · " .. s.recent[1] .. " from " .. count(s.recent[2], "loot")
    elseif came and s.got > 0 and s.sample >= ENOUGH_LOOTS then
        facts[#facts + 1] = came .. " (" .. ns.Sources.Percent(100 * s.got / s.sample) .. "%)"
    elseif not s.pct then
        facts[#facts + 1] = came and came .. ", chance not recorded" or "Chance not recorded"
    else
        facts[#facts + 1] = came
        -- a herb always gives itself: nothing to say
        if (s.npc or s.pct < 100) and not (came and s.got == s.sample and s.pct == 100) then
            facts[#facts + 1] = ("~%g%% listed"):format(s.pct)
        end
    end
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
    row.item = W.ItemButton(row, nil)
    W.Font(row.item.name, "strong", "heading")
    row.item:SetPoint("TOPLEFT", row, "TOPLEFT", 12, -5)
    row.action = W.Button(row, "Pin", function()
        local r = row.record
        if r.spell then UI.Open("recipe", r.spell) return end
        if r.run then
            ns.Waypoint.Show(r.run.map, r.run.x, r.run.y, ns.Recipes.ItemName(r.item) .. " - start")
            return
        end
        local s, pos = r.e.site, row.point * 2
        if ns.Waypoint.Show(s.map, s.points[pos - 1], s.points[pos], r.e.name .. " - " .. r.e.source) then
            f.pin = ("Pinned %s   /   %s   %.1f, %.1f"):format(r.e.name, r.e.zone,
                s.points[pos - 1] * 100, s.points[pos] * 100)
            f.note:SetText(f.pin)
            W.TextColor(f.note, "accent")
            row.point = row.point % (#s.points / 2) + 1
            displayPoint(row)
        end
    end)
    row.action.minWidth = 84
    row.action:SetPoint("TOPRIGHT", row, "TOPRIGHT", -10, -6)
    row.watch = W.Chip(row, "Save", function()
        Farms.Toggle(row.record.item)
        f:Apply(false)
    end)
    row.watch.minWidth = 60
    row.watch:SetPoint("RIGHT", row.action, "LEFT", -6, 0)
    row.timer = W.Chip(row, "Start run", function()
        if not Farms.Progress(clock()) then
            Farms.Start(row.record.item, clock())
            f:Apply(false)
        end
    end)
    row.timer:SetPoint("RIGHT", row.watch, "LEFT", -6, 0)
    row.check = W.Chip(row, "Check AH", function()
        local r = row.record
        ns.Prices.Check(r.terms or { ns.Recipes.ItemName(r.item) })
    end)
    row.check:SetPoint("BOTTOMRIGHT", row, "BOTTOMRIGHT", -10, 10)
    row.value = W.Caption(row, "", "text")
    row.value:SetPoint("LEFT", row.item, "RIGHT", 8, 0)
    row.value:SetJustifyH("RIGHT")
    row.value:SetWordWrap(false)
    row.details = line(row, 27, false, 106)
    row.grade = W.Grade(row)
    row.grade:SetPoint("TOPLEFT", row, "TOPLEFT", 8, -26)
    row.info = line(row, 45, true, 106)
    row.place = line(row, 6, false, 300)
    -- in a narrow list the words get the whole width, and the buttons a line of their own under them
    function row:Shape(narrow)
        if self.narrow == narrow then return end
        self.narrow = narrow
        for fs, inset in pairs({ [self.details] = 106, [self.info] = 106, [self.place] = 300 }) do
            local _, _, _, _, y = fs:GetPoint(1)
            fs:SetPoint("TOPRIGHT", self, "TOPRIGHT", -(narrow and 10 or inset), y)
        end
        self.action:ClearAllPoints()
        self.check:ClearAllPoints()
        self.action:SetPoint(narrow and "BOTTOMRIGHT" or "TOPRIGHT", self, narrow and "BOTTOMRIGHT" or "TOPRIGHT", -10, narrow and 10 or -6)
        self.grade:ClearAllPoints()
        if narrow then
            self.check:SetPoint("RIGHT", self.timer, "LEFT", -6, 0)
            self.grade:SetPoint("BOTTOMLEFT", self, "BOTTOMLEFT", 8, 12)
        else
            self.check:SetPoint("BOTTOMRIGHT", self, "BOTTOMRIGHT", -10, 10)
            self.grade:SetPoint("TOPLEFT", self, "TOPLEFT", 8, -26)
        end
        self.info:SetWordWrap(narrow)
        self.info:SetMaxLines(narrow and 2 or 1)
    end
    W.Font(row.place, "strong", "heading")
    W.Font(row.info, "body", "small")
    return row
end

local function fillRow(row, r)
    local f = row:GetParent():GetParent()
    -- "Closest to me" starts at the nearest of the spots; another one stays while its row does
    if row.record == nil or row.record.e ~= r.e or row.nearest ~= r.point then row.point = r.point or 1 end
    row.nearest = r.point
    row.record = r
    local narrow = row:GetParent().narrow or false
    row:Shape(narrow)
    row.surface.shape:Color(r.need and "missFill" or (r.saved and "well" or "panel"),
        r.need and "shortLine" or (r.saved and "selected" or "border"))
    row.surface.rim:Strong(r.saved or r.need)
    row.item:SetShown(not r.learned)
    row.place:SetShown(r.learned ~= nil)
    if r.learned then
        for _, b in ipairs({ row.watch, row.timer, row.action, row.check, row.grade }) do b:Hide() end
        local z = r.learned
        row.place:SetText(r.zone)
        row.value:ClearAllPoints()
        row.value:SetPoint("TOPRIGHT", row, "TOPRIGHT", -12, -9)
        W.TextColor(row.value, "good")
        row.value:SetText("~" .. money(z.rate) .. " an hour")
        row.details:SetPoint("TOPLEFT", row, "TOPLEFT", 12, -27)
        row.details:SetText(("Your own loot: %s in %d:%02d hours"):format(count(z.corpses, "corpse"),
            math.floor(z.seconds / 3600), math.floor(z.seconds / 60) % 60))
        row.info:SetText("Counted by itself while you play alone, at the prices of the moment, before fees")
        return
    end
    row.item:SetItem(r.item)
    row.item:SetMaxWidth(math.max(140, row:GetParent():GetWidth() - (narrow and 160 or 466)))
    row.watch:SetShown(not r.spell and not r.run)
    row.timer:SetShown(not r.spell and not r.run and not f.tracking)
    row.action:SetShown(not r.run or r.run.map ~= nil)
    row.check:SetShown(ns.Prices.Available() and (r.spell ~= nil or f.opt.mode == "sell" or f.opt.mode == "saved"))
    row.value:ClearAllPoints()
    row.value:SetPoint("LEFT", row.item, "RIGHT", 8, 0)
    local anchor = (r.spell or r.run) and row.action or (f.tracking and row.watch or row.timer)
    if narrow then
        row.value:ClearAllPoints()
        row.value:SetPoint("TOPRIGHT", row, "TOPRIGHT", -12, -9)
    else row.value:SetPoint("RIGHT", anchor, "LEFT", -10, 0) end
    W.TextColor(row.value, (r.value or r.worth) and "good" or r.far and "accent" or "text")
    row.grade:Set(r.grade, r.lack)
    row.details:SetPoint("TOPLEFT", row, "TOPLEFT", r.grade and not narrow and 8 + row.grade:GetWidth() + 8 or 8, -27)
    if r.run then
        local run = r.run
        row.action:SetLabel("Pin start")
        row.details:SetText(("Started in %s%s%s%s"):format(run.zone,
            run.map and ("  %.1f, %.1f"):format(run.x * 100, run.y * 100) or "", DOT, run.date))
        local rate = run.rate and (DOT .. ("%.1f/hr"):format(run.rate)) or ""
        row.value:SetText(r.value and ("~" .. money(r.value) .. "/hr") or "")
        row.info:SetText(("%+d in bags over %d:%02d"):format(run.net, math.floor(run.seconds / 60),
            run.seconds % 60) .. rate .. (r.quote and (DOT .. asked(r.quote)) or ""))
        return
    end
    if r.spell then
        row.action:SetLabel("Recipe")
        row.value:SetText("+" .. money(r.value) .. " per craft")
        row.details:SetText("Sell " .. r.yield .. " for " .. money(r.gross) .. DOT
            .. "Materials " .. money(r.cost) .. DOT .. (r.ready and "Ready in bags" or "Missing materials"))
        row.info:SetText((r.tsm and "TSM prices" or "Oldest ask " .. age(r.age)) .. DOT .. "Check AH searches the product and all materials")
        return
    end
    local s, q = r.e.site, r.quote
    row.watch:SetLabel(r.saved and "Saved" or "Save")
    row.watch:MarkSelected(r.saved or false)
    displayPoint(row)
    local label = q and (money(r.value or q.price) .. (r.bags and (" for " .. r.bags) or " each")) or ""
    row.value:SetText(r.far or r.worth and "~" .. money(r.worth) .. " a " .. Farms.one[s.kind] or label)
    local facts = { Farms.names[s.kind] }
    if r.worth then facts[1] = money(r.paid) .. " each" .. (not (q and q.price >= r.paid) and " from a vendor" or "")
    elseif r.far and q then facts[#facts + 1] = label end
    if r.worth then
        facts[#facts + 1] = trend(r.change)
        if r.sold then facts[#facts + 1] = r.slow and "Hardly sells" or ("%d sold a day"):format(r.sold) end
    end
    if r.longShot then facts[#facts + 1] = (s.sample or 10) < 10 and "Small sample" or "Rare" end
    local got, own = nil, nil
    if s.npc and s.kind == "drop" then got, own = ns.Learn.Drops(s.npc, r.item) end
    if own then table.insert(facts, 2, ("You: %d of %d"):format(got, own)) end
    if r.need then table.insert(facts, 1, "Need " .. r.need .. " for pin") end
    if s.event then facts[#facts + 1] = "Only during " .. s.event end
    addChance(facts, s)
    facts[#facts + 1] = count(s.n, "mapped point")
    if q then facts[#facts + 1] = asked(q)
    elseif ns.Prices.Available() or ns.Prices.HasMarket() then facts[#facts + 1] = "No fresh ask" end
    row.info:SetText(table.concat(facts, DOT))
end

-- "My level & skills" is on by itself (owner, 2026-12-28), and follows the character's level. Not
-- where it would hide the answer: a question about a material or a zone, what the player saved, and
-- the worth of what is in the bags. `levelOff` is the player's own choice to do without it;
-- opt.chosen is a choice for this one list.
local function goesByLevel(opt)
    return (opt.mode == "farm" or (opt.mode == "sell" and not opt.bags)) and not opt.exact
        and (opt.text or "") == "" and ns.State.Get().level > 0
end

local function automatic(opt)
    return goesByLevel(opt) and not ns.DB().levelOff
end

local function chooseLevel(opt)
    local want = not opt.mine
    if goesByLevel(opt) then ns.DB().levelOff = not want or nil end
    opt.chosen = nil
    if want ~= automatic(opt) then opt.chosen = want end
end

local function siteHint(f, rows)
    local opt = f.opt
    local date = (ns.Data.meta and ns.Data.meta.farmDate) or "undated"
    if opt.mode == "runs" then
        return "Last 20 runs" .. DOT .. "Net bag change" .. DOT .. "Rates after 1 minute at current AH asks, before fees"
    elseif opt.reports then
        return count(#rows, "site") .. DOT .. "Loot reports by source across zones" .. DOT .. "4 weeks ending " .. date
    elseif opt.mode == "craft" then
        return count(#rows, "margin") .. " before fees" .. DOT .. "All inputs at AH asks, including owned materials" .. DOT .. "Up to 2 days old"
    elseif opt.mode == "sell" then
        return count(#rows, "material") .. DOT .. (opt.bags and "Bag value" or "Unit price")
            .. " at AH asks up to 2 days old" .. DOT .. "Sites " .. date
    elseif opt.sort == "near" then
        if #rows > 0 and not rows[1].far then
            return "The game does not say where you are in here, so nothing can be sorted by distance"
        end
        return count(#rows, "site") .. DOT .. "Closest first, from where you stand" 
            .. (opt.mine and "" or DOT .. "What is too hard for you is last")
    elseif opt.sort == "money" then
        return count(#rows, "material") .. DOT .. "Most money first: price times how often it drops" .. DOT
            .. (ns.Prices.HasMarket() and "TSM or your scan of today" or ns.Prices.Available()
                and "AH up to 2 days old, or the vendor" or "Vendor prices: with Auctionator or TSM also the AH")
    elseif opt.sort == "rise" then
        return count(#rows, "material") .. DOT .. "Furthest above the usual price first" .. DOT .. "TSM prices, sold in the whole region"
    elseif opt.mode == "saved" then
        return count(#rows, "site") .. DOT .. "Saved materials and bag shortages for your pinned craft" .. DOT .. "Sites " .. date
    end
    return count(#rows, "site") .. DOT .. "ForeverDB " .. date .. DOT .. "Pin again to cycle through mapped spots"
end

local function hint(f, rows)
    local level = ns.State.Get().level
    return (f.opt.mine and level > 0 and "Level " .. level .. DOT or "") .. siteHint(f, rows)
end

local function emptyText(f)
    if f.opt.sort == "rise" and not ns.Prices.HasMarket() then
        return "Rising prices needs TradeSkillMaster and its desktop app: they know today's price and the usual one."
    elseif f.opt.sort == "rise" then
        return "Nothing here is well above its usual price. Clear filters, or type /reload to read the newest TSM prices."
    elseif f.opt.mode == "runs" then
        return "At your farming spot, choose Start run beside a material. Finish saves your starting location and net bag change. Clear the filter to see all runs."
    elseif f.opt.mode == "sell" or f.opt.mode == "craft" then
        if not ns.Prices.Available() and not ns.Prices.HasMarket() then
            return "Enable Auctionator and scan your auction house to compare prices. Farm sites work offline."
        end
        if f.opt.mode == "craft" then
            return "No matching known crafts with a positive margin. Scan the auction house for fresh prices on the product and every material."
        end
        return "No matching prices from the past two days. Clear filters or run an Auctionator scan, then refresh."
    elseif f.opt.mode == "saved" then
        return "Save a material in Farm sites or pin a recipe with missing farmable materials. Check your filters, too."
    elseif not ns.Data.farms then
        return "Install the matching ForeverCompendium_Data folder and restart the game to see farm sites."
    elseif f.opt.mine then
        return "Nothing here for your level and skills. Turn off My level & skills to see every site."
    end
    return "No recorded sites match. Clear filters or try a material, zone or creature name."
end

-- The zone you stand in, with some of what is found there (it was the top of Suggested until 2026-12-28).
local HERE_LINKS = { font = "calm", size = "popBody", color = "text", link = "link", over = "white", underline = "btnBorderHover", height = 20 }
local function hereCard(f)
    local S = ns.Theme.space
    local c = CreateFrame("Frame", nil, f)
    c.sky = W.Sky(c, "lit", 60, 96)
    W.Rim(c, 10)
    c.title = W.Label(c, "", "story", "popHead", "text")
    c.title:SetWordWrap(false)
    c.title:SetPoint("TOPLEFT", c, "TOPLEFT", S.m, -S.s)
    c.detail = W.Words(c, HERE_LINKS)
    c.guide = W.PopButton(c, "Zone guide", "quiet", function() UI.Open("zone", c.zone) end)
    c.only = W.PopButton(c, "Only this zone", "quiet", function()
        f.opt.here = not f.opt.here
        f:Apply(true)
    end)
    return c
end

-- "53 materials here, such as X, Y and Z.", with as many of the examples as asked for.
local function materialsHere(nearby, most)
    local examples = math.min(#nearby.examples, most)
    local parts = { { text = count(nearby.count, "material") .. " here"
        .. (examples == 0 and "." or examples == nearby.count and ": " or ", such as ") } }
    for i = 1, examples do
        if i > 1 then parts[#parts + 1] = { text = i == examples and " and " or ", " } end
        parts[#parts + 1] = ns.Links.To("item", nearby.examples[i])
    end
    if examples > 0 then parts[#parts + 1] = { text = "." } end
    return parts
end

-- Lays the card out in that width; returns how high it is, or 0 when there is nothing to say.
local function placeHere(c, f, width)
    local S = ns.Theme.space
    local z = ns.State.Get().zone or {}
    local map = ns.Data.maps and ns.Data.maps[z.map]
    local nearby = map and not z.inInstance and Farms.Nearby(z.map)
    local opt = f.opt
    local on = opt.mode == "farm" and nearby and nearby.count > 0 and not opt.exact and (opt.text or "") == "" or false
    c:SetShown(on)
    if not on then return 0 end
    c.zone = z.map
    c.title:SetText(map.name)
    c.only:SetLabel(opt.here and "Every zone" or "Only this zone")
    c.guide:ClearAllPoints()
    c.only:ClearAllPoints()
    c.detail:ClearAllPoints()
    local narrow = width < ns.Fit.NARROW
    local buttons = c.guide:GetWidth() + c.only:GetWidth() + S.s
    local room = width - 2 * S.m - (narrow and 0 or buttons + S.m)
    W.FitText(c.title, "story", { "popHead", "popButton", "popBody" }, room)
    c.detail:SetPoint("TOPLEFT", c, "TOPLEFT", S.m, -(S.s + 26))
    local most = 3
    while c.detail:Set(materialsHere(nearby, most), room) > 2 * HERE_LINKS.height and most > 0 do most = most - 1 end
    local high = S.s + 26 + c.detail:GetHeight() + S.s
    if narrow then
        c.only:SetPoint("BOTTOMLEFT", c, "BOTTOMLEFT", S.m, S.s)
        c.guide:SetPoint("LEFT", c.only, "RIGHT", S.s, 0)
        high = high + c.only:GetHeight() + S.xs
    else
        c.guide:SetPoint("RIGHT", c, "RIGHT", -S.m, 0)
        c.only:SetPoint("RIGHT", c.guide, "LEFT", -S.s, 0)
    end
    c:SetSize(width, high)
    return high
end

local function buildPage(parent)
    local f = CreateFrame("Frame", nil, parent)
    f.opt = { mode = "farm" }
    f.tabs, f.filters = {}, {}
    f.left = {}         -- material (0 for none) -> the tab and filters it was left with
    for _, spec in ipairs({ {"farm", "Farm sites", "pin"}, {"sell", "Sell materials", "gold"},
            {"craft", "Craft margins", "crafting"}, {"saved", "My list", "favourites"},
            {"runs", "My runs", "recent"} }) do
        local mode = spec[1]
        local b = W.Tab(f, spec[2], function() f:SetMode(mode) end, spec[3])
        b.mode = mode
        f.tabs[#f.tabs + 1] = b
    end
    f.refresh = W.Button(f, "Refresh", function() f:Apply(false) end)
    f.refresh:SetPoint("TOPRIGHT", f, "TOPRIGHT", 0, -2)
    f.unfold = W.Chip(f, "Filters", function()
        f.unfolded = not f.unfolded
        f:Arrange()
    end)
    f.reset = W.Chip(f, "Reset", function()
        f.opt = { mode = f.opt.mode }
        f.filterBox:SetText("")
        f.filterBox:ClearFocus()
        f:Apply(true)
    end)
    f.reset:SetPoint("RIGHT", f.refresh, "LEFT", -6, 0)
    f.filterBox = W.FilterBox(f, "Filter name or zone")
    f.filterBox:SetPoint("TOPRIGHT", f, "TOPRIGHT", 0, -34)
    f.filterBox:SetWidth(194)
    f.types = {}
    for _, pair in ipairs({ {"all", "All types"}, {"drop", "Drops"}, {"herb", "Herbs"},
            {"ore", "Mining"}, {"skin", "Skinning"}, {"fish", "Fishing"} }) do
        local kind = pair[1]
        local b = W.Chip(f, pair[2], function()
            f.opt.kind = kind ~= "all" and kind or nil
            f:Apply(true)
        end)
        b.kindID = kind
        f.types[#f.types+1] = b
    end
    for _, spec in ipairs({ {"here", "This zone"}, {"mine", "My level & skills"},
            {"reports", "Recent loot (4 wk)"}, {"bags", "In bags"} }) do
        local key = spec[1]
        local b = W.Chip(f, spec[2], function()
            if key == "mine" then chooseLevel(f.opt) else f.opt[key] = not f.opt[key] end
            f:Apply(true)
        end)
        f.filters[key] = b
    end
    -- the order of the list; pressed again it is the usual one
    f.orders = {}
    for _, spec in ipairs({ {"near", "Closest to me"}, {"money", "Most money now"}, {"rise", "Rising prices"} }) do
        local key = spec[1]
        f.orders[key] = W.Chip(f, spec[2], function()
            f.opt.sort = f.opt.sort ~= key and key or nil
            f:Apply(true)
        end)
    end
    f.note = line(f, 90, true)
    W.Font(f.note, "body", "small")
    f.list = ns.List.Create(f, 68, buildRow, fillRow)
    f.here = hereCard(f)
    f.empty = line(f.list, 8, true)
    f.empty:SetWordWrap(true)
    f.run = W.Panel(f, "panelAlt")
    f.run:SetPoint("BOTTOMLEFT", f, "BOTTOMLEFT", 0, 0)
    f.run:SetPoint("BOTTOMRIGHT", f, "BOTTOMRIGHT", 0, 0)
    f.run:SetHeight(34)
    f.progress = line(f.run, 10, false, 94)
    f.stop = W.Button(f.run, "Finish", function()
        local p = Farms.Finish(clock())
        if p then ns.Print(status(p)) end
        f:Apply(false)
    end)
    f.stop:SetPoint("RIGHT", f.run, "RIGHT", -6, 0)
    local elapsed = 0
    f.run:SetScript("OnUpdate", function(_, dt)
        elapsed = elapsed + dt
        if elapsed < 1 then return end
        elapsed = 0
        local p = Farms.Progress(clock())
        if p then f.progress:SetText(status(p)) end
    end)

    -- The head: tabs, kinds and filters. What does not fit beside each other goes under it.
    function f:Arrange()
        local Fit, w, gap = ns.Fit, self:GetWidth(), 4
        local corner = self.refresh:GetWidth() + 6 + (self.reset:IsShown() and self.reset:GetWidth() + 6 or 0)
        -- a low page keeps its kinds and filters behind one button
        local low = self:GetHeight() < Fit.LOW
        local open = not low or self.unfolded
        for _, b in ipairs(self.types) do b:SetShown(self.located and open) end
        for _, b in ipairs(self.chips) do b:SetShown(open) end
        self.unfold:SetShown(low)
        self.unfold:MarkSelected(open)
        self.note:SetShown(not low)
        local first, second = self.types, self.chips
        if not self.located then first, second = self.chips, {} end
        local y, box = 34, 194
        local top = 2                                                  -- where Refresh and Reset are
        if Fit.Wide(self.tabs, gap) + corner <= w then
            Fit.Flow(self, self.tabs, 0, 0, w, gap)
        else
            y = Fit.Flow(self, self.tabs, 0, 0, w, gap) + 6
            top = y
        end
        self.refresh:SetPoint("TOPRIGHT", self, "TOPRIGHT", 0, -top)
        self.filterBox:ClearAllPoints()
        self.unfold:SetPoint("TOPLEFT", self, "TOPLEFT", 0, -y)
        local left = low and self.unfold:GetWidth() + 6 or 0
        if not low and top == 2 and Fit.Wide(first, gap) + box + 8 <= w then
            self.filterBox:SetPoint("TOPRIGHT", self, "TOPRIGHT", 0, -y)
            self.filterBox:SetWidth(box)
        else
            self.filterBox:SetPoint("TOPLEFT", self, "TOPLEFT", left, -y)
            self.filterBox:SetWidth(math.max(80, (top == 2 and w or w - corner - 4) - left))
            y = y + Fit.ROW
        end
        y = y + math.max((Fit.Flow(self, first, 0, y, w, gap)), top == 2 and not low and Fit.ROW or 0)
        y = y + Fit.Flow(self, second, 0, y, w, gap)
        self.note:ClearAllPoints()
        self.note:SetPoint("TOPLEFT", self, "TOPLEFT", 2, -y)
        y = y + (low and 4 or math.max(20, Fit.Text(self.note, w - 4, 14, 3) + 6))
        -- the zone you stand in, where there is room for it above the list
        local high = not low and placeHere(self.here, self, w) or 0
        if high > 0 and self:GetHeight() - y - high < 160 then high = 0 end
        self.here:SetShown(high > 0)
        if high > 0 then
            self.here:ClearAllPoints()
            self.here:SetPoint("TOPLEFT", self, "TOPLEFT", 0, -y)
            y = y + high + 6
        end
        self.list.narrow = w < Fit.NARROW
        self.list:Shape(self.list.narrow and 110 or 68)
        self.list:ClearAllPoints()
        self.list:SetPoint("TOPLEFT", self, "TOPLEFT", 0, -y)
        self.list:SetPoint("BOTTOMRIGHT", self, "BOTTOMRIGHT", 0, self.tracking and 38 or 0)
        self.list:SetShown(self:GetHeight() - y > 40)
        self.list:Refresh()
    end
    ns.Fit.Live(f, f.Arrange)

    function f:SetMode(mode)
        self.opt = { mode = mode, text = self.opt.text, exact = self.opt.exact }
        self:Apply(true)
    end
    function f:SetFilter(text)
        self.opt.exact = nil
        self.opt.text = text:lower():match("^%s*(.-)%s*$")
        self:Apply(true)
    end
    function f:Apply(toTop)
        local opt = self.opt
        if opt.mode == "craft" or opt.mode == "runs" then opt.mine = false
        elseif opt.chosen ~= nil then opt.mine = opt.chosen
        else opt.mine = automatic(opt) end
        local p = Farms.Progress(clock())
        self.tracking = p ~= nil
        self.run:SetShown(self.tracking)
        if p then self.progress:SetText(status(p)) end
        for _, b in ipairs(self.tabs) do b:MarkSelected(b.mode == opt.mode) end
        local locations = opt.mode ~= "craft" and opt.mode ~= "runs"
        self.located = locations
        for _, b in ipairs(self.types) do
            b:SetShown(locations)
            b:MarkSelected((opt.kind or "all") == b.kindID)
        end
        self.reset:SetShown(opt.here or opt.kind ~= nil or opt.chosen ~= nil or opt.reports or opt.bags or opt.sort ~= nil
            or opt.exact ~= nil or (opt.text or "") ~= "")
        self.filterBox.hint:SetText(opt.mode == "craft" and "Filter recipes" or "Filter name or zone")
        self.filters.bags:SetLabel(opt.mode == "craft" and "Ready in bags" or "In bags")
        self.chips = {}
        for _, key in ipairs({ "near", "money", "rise", "here", "mine", "reports", "bags" }) do
            local order = self.orders[key]
            local b = order or self.filters[key]
            local show
            if order then
                show = opt.mode == "farm" or opt.mode == "saved"
            else
                show = (key == "bags" and (opt.mode == "sell" or opt.mode == "craft"))
                    or (key ~= "bags" and opt.mode ~= "craft" and opt.mode ~= "runs"
                        and (key ~= "reports" or opt.mode ~= "sell"))
            end
            b:SetShown(show)
            if show then
                b:MarkSelected(order and opt.sort == key or not order and opt[key] ~= nil and opt[key] ~= false)
                self.chips[#self.chips + 1] = b
            end
        end
        local rows = Farms.Build(opt)
        if toTop then self.pin = nil end
        self.note:SetText(self.pin or hint(self, rows))
        W.TextColor(self.note, self.pin and "accent" or "textDim")
        self.empty:SetText(emptyText(self))
        self.empty:SetShown(#rows == 0)
        self:Arrange()
        self.list:SetItems(rows)
        if toTop then self.list:ScrollToTop() end
    end
    local queued
    function f:Schedule()
        if queued or not self:IsVisible() then return end
        queued = true
        C_Timer.After(0.35, function()
            queued = false
            if self:IsVisible() then ns.Guarded("farm refresh", self.Apply, self, false) end
        end)
    end
    ns.On("BAG_UPDATE_DELAYED", function() f:Schedule() end)
    return f
end

UI.RegisterPage("farms", {
    favourite = false, recent = false,
    title = function() return "Farms & gold" end,
    build = buildPage,
    -- opened: the player asked for this page now (not Back, not a redraw), so a
    -- link to a material shows that material again whatever was set before.
    -- Back brings the list back with the tab and filters it was left with.
    show = function(f, id, opened)
        if not f.watching then f.watching = ns.Prices.Watch(function() f:Schedule() end) end
        local key = id or 0
        local moved = key ~= f.shownKey
        if moved and f.shownKey then f.left[f.shownKey] = { opt = f.opt, text = f.filterBox:GetText() } end
        f.shownKey = key
        local left = moved and not opened and not pending and f.left[key]
        local reset = pending or moved or (opened and id ~= nil)
        if left then
            f.opt = left.opt
            f.filterBox:SetText(left.text)
        elseif reset then
            local text = pending and pending.text or (id and ns.Recipes.ItemName(id)) or ""
            f.opt = { mode = pending and pending.mode or "farm", exact = id, text = text:lower(),
                here = pending and pending.here, kind = pending and pending.kind,
                sort = pending and pending.sort, chosen = pending and pending.mine }
            f.filterBox:SetText(text)
            pending = nil
        end
        f:Apply(reset)
    end,
})
