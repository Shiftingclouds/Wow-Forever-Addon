local ADDON, ns = ...

-- The recipe page. A summary card: what it makes, a tag saying how many
-- materials are missing, the skill ruler, and the Pin button. Then cards for
-- each material (a have/need tag, where to get it), how you make it (a special
-- place, a cooldown), how you learn it and what that asks for, and what uses the
-- product. Every item, recipe, creature and zone name is a link.
local UI = ns.UI

local DOT = " \194\183 "
local NOT_RECORDED = "Nothing recorded for this recipe yet."
local ALL_THERE = "You have every material"

-- Follow a plan into a component recipe without replacing the original pin.
local requestedBatch
function UI.OpenComponent(spell, missing)
    local r = ns.Recipes.Get(spell)
    if not r then return end
    requestedBatch = { id = spell,
        crafts = ns.Recipes.BatchSize(math.ceil(missing / math.max(1, r.makesCount or 1))) }
    UI.Open("recipe", spell)
    requestedBatch = nil
end

local function known(id)
    return ns.Recipes.Get(id) ~= nil
end

local function haveText(m)
    local text = m.bags .. "/" .. m.need
    local alts = m.alts or 0
    if alts > 0 then
        text = text .. " (+" .. (m.bank + alts) .. " bank/alts)"
    elseif m.bank > 0 then
        text = text .. " (+" .. m.bank .. " in bank)"
    end
    return text
end

local function materialRows(mats)
    local rows = {}
    for i = 1, #mats do
        local m = mats[i]
        rows[i] = {
            kind = "material", need = m.need, item = m.item,
            haveText = haveText(m), enough = m.short == 0,
            parts = m.source and ns.Links.Parts(m.source) or { { text = m.where } },
            map = m.map, x = m.x, y = m.y, label = m.npc and ns.Links.To("npc", m.npc).text,
        }
    end
    return rows
end

local function usedInRows(list)
    local rows = {}
    for i = 1, #list do
        rows[i] = { kind = "links", parts = { { text = list[i].name, page = "recipe", id = list[i].spell } } }
    end
    return rows
end

local function textRows(lines)
    local rows = {}
    for i = 1, #lines do rows[i] = { kind = "text", text = lines[i] } end
    return rows
end

local function costRows(view)
    local text = "Cost of materials: " .. (view.cost or "not recorded yet")
    if view.costNote then text = text .. DOT .. view.costNote end
    if view.paid then text = text .. DOT .. view.paid .. " at what you paid" end
    return { { kind = "text", text = text } }
end

-- The tag in the summary card: how many materials the bags are short of, in
-- words, red; green when nothing is missing.
local function showBadge(f, view)
    local short = 0
    for i = 1, #view.mats do
        if view.mats[i].short > 0 then short = short + 1 end
    end
    f.badge:SetShown(#view.mats > 0)
    if short == 0 then
        f.badge:Set(ALL_THERE, true)
    else
        f.badge:Set(short .. (short == 1 and " material short" or " materials short"), false)
    end
end

-- The ruler is marked at the character's skill in the recipe's profession;
-- no mark when the profession is not learned.
local function showRuler(f, view)
    local mine = view.skillLine and ns.State.Profession(view.skillLine)
    f.ruler:Set(view.colours, mine and mine.skill or nil)
end

local function pin(f)
    if ns.State.Pin() == f.recipeID then
        ns.State.SetPin(nil)
    else
        ns.State.SetPin(f.recipeID, f.crafts)
    end
    ns.State.Refresh()
end

-- A planning control only. It never sends a craft to the game.
local function adjust(f, delta)
    if IsShiftKeyDown and IsShiftKeyDown() then delta = delta * 5 end
    f.crafts = ns.Recipes.BatchSize(f.crafts + delta)
    ns.Nav.Note(f.crafts)   -- so Back finds the page as it was left
    if ns.State.Pin() == f.recipeID then
        ns.State.SetPin(f.recipeID, f.crafts)
        ns.State.Refresh()
    else
        UI.Refresh()
    end
end

local function drawBatch(f, pinned)
    local S, W = ns.Theme.space, ns.Widgets
    f.pinButton:SetLabel(pinned and "Unpin" or "Pin")
    f.plan:SetShown(pinned)
    f.plus:ClearAllPoints()
    f.plus:SetPoint("RIGHT", pinned and f.plan or f.pinButton, "LEFT", -S.m, 0)
    f.count:SetText(f.crafts .. (f.crafts == 1 and " craft" or " crafts"))
    f.minus:SetEnabled(f.crafts > 1)
    f.plus:SetEnabled(f.crafts < ns.Recipes.MAX_CRAFTS)
    W.TextColor(f.minus.label, f.crafts == 1 and "textDim" or "text")
    W.TextColor(f.plus.label, f.crafts == ns.Recipes.MAX_CRAFTS and "textDim" or "text")
    local used = f.minus:GetWidth() + f.count:GetWidth() + f.plus:GetWidth() + f.pinButton:GetWidth()
        + 3 * S.s + S.m + (pinned and f.plan:GetWidth() + S.s or 0)
    -- in a narrow page: the item, what it is, the numbers and the buttons, each on a line of its own
    local L, room = ns.Theme.layout, f.header:GetWidth()
    local narrow = room < ns.Fit.NARROW
    local pitch = L.button + S.xs
    f.header:SetHeight(narrow and 2 * L.cardPad + 4 * pitch + S.m or L.pageHeader)
    f.itemButton:SetMaxWidth(math.max(1, narrow and room - 2 * S.s or room - used))
    f.pinButton:ClearAllPoints()
    f.ruler:ClearAllPoints()
    f.badge:ClearAllPoints()
    f.lines[1]:ClearAllPoints()
    f.lines[1]:SetPoint("TOPLEFT", f.header, "TOPLEFT", S.s, -L.cardPad)
    f.subLine:ClearAllPoints()
    f.subLine:SetPoint("LEFT", f.badge, "RIGHT", S.s, 0)
    if narrow then
        f.badge:SetPoint("TOPLEFT", f.header, "TOPLEFT", S.s, -L.cardPad - pitch)
        f.ruler:SetPoint("BOTTOMLEFT", f.header, "BOTTOMLEFT", S.s, L.cardPad + pitch + S.xs)
        f.pinButton:SetPoint("BOTTOMRIGHT", f.header, "BOTTOMRIGHT", -S.s, L.cardPad)
        f.lines[1]:SetPoint("RIGHT", f.header, "RIGHT", -S.s, 0)
        f.subLine:SetPoint("RIGHT", f.header, "RIGHT", -S.s, 0)
    else
        f.badge:SetPoint("BOTTOMLEFT", f.header, "BOTTOMLEFT", S.s, L.cardPad)
        f.ruler:SetPoint("BOTTOMRIGHT", f.header, "BOTTOMRIGHT", -S.s, L.cardPad)
        f.pinButton:SetPoint("TOPRIGHT", f.header, "TOPRIGHT", -S.s, -L.cardPad + (L.mainSmall - L.button) / 2)
        f.lines[1]:SetPoint("RIGHT", f.minus, "LEFT", -S.s, 0)
        f.subLine:SetPoint("RIGHT", f.ruler, "LEFT", -S.s, 0)
    end
end

UI.RegisterPage("recipe", {
    title = function(id)
        local r = known(id) and ns.Recipes.Get(id)
        return r and r.name or ("Recipe " .. tostring(id))
    end,
    build = function(parent)
        local S, L = ns.Theme.space, ns.Theme.layout
        local W = ns.Widgets
        local f = ns.List.Page(parent)
        -- top line: the product on the left, Pin (the one main action) on the right
        f.itemButton = W.ItemButton(f.header, nil)
        f.itemButton:SetPoint("TOPLEFT", f.header, "TOPLEFT", S.s, -L.cardPad)
        f.pinButton = W.MainButton(f.header, "Pin", function() pin(f) end, true)
        f.plan = W.Chip(f.header, "View plan", function() UI.Open("home") end)
        f.plan:SetPoint("RIGHT", f.pinButton, "LEFT", -S.s, 0)
        f.plus = W.Button(f.header, "+", function() adjust(f, 1) end)
        f.count = W.Text(f.header, "")
        f.count:SetWidth(L.tagWidth + 2 * S.m)
        f.count:SetJustifyH("CENTER")
        f.count:SetPoint("RIGHT", f.plus, "LEFT", 0, 0)
        f.minus = W.Button(f.header, "-", function() adjust(f, -1) end)
        f.minus:SetPoint("RIGHT", f.count, "LEFT", 0, 0)
        -- bottom line: the missing tag and the profession on the left, the ruler on the right
        f.ruler = W.SkillRuler(f.header)
        f.badge = W.Tag(f.header)
        f.lines[2]:Hide()   -- the sub line is drawn with links instead
        f.subLine = W.LinkText(f.header, nil)
        ns.Fit.Live(f, function(self)
            if self.recipeID and not UI.sizing then drawBatch(self, ns.State.Get().pinned == self.recipeID) end
        end)
        return f
    end,
    show = function(f, id)
        local state = ns.State.Get()
        local pinned = state.pinned == id
        if f.recipeID ~= id then f.crafts = ns.Nav.Noted() or 1 end
        if requestedBatch and requestedBatch.id == id then
            f.crafts = requestedBatch.crafts
            ns.Nav.Note(f.crafts)
        end
        if pinned then f.crafts = state.pinnedCrafts end
        local view = ns.RecipeView.Build(id, state, f.crafts)
        if not view then
            f:Fill(id, nil, NOT_RECORDED)
            return
        end
        f.recipeID = id
        local product = view.makes ~= nil and not view.enchant
        f.itemButton:SetShown(product)
        if product then f.itemButton:SetItem(view.makes) end
        f.lines[1]:SetText(product and "" or view.title)
        f.subLine:SetParts(view.subParts)
        showBadge(f, view)
        showRuler(f, view)
        drawBatch(f, pinned)
        local items = {}
        local heading = f.crafts == 1 and "You need" or ("You need for " .. f.crafts .. " crafts")
        ns.List.Section(items, heading, materialRows(view.mats))
        ns.List.Section(items, "How you make it", textRows(view.making))
        -- a trainer teaches it: the nearest one's place on the Show on map button
        local t = view.learnTrainer
        ns.List.Section(items, "How you learn it", { { kind = "links", wrap = true, parts = view.learnParts,
            map = t and t.map, x = t and t.x, y = t and t.y,
            label = t and (t.label or ns.Links.To("npc", t.npc).text) } })
        -- what else it asks for: rows of the same card, which wrap when they are long
        for _, row in ipairs(textRows(view.needs)) do items[#items + 1] = row end
        ns.List.Section(items, "Used in", usedInRows(view.usedIn))
        items[#items + 1] = costRows(view)[1]
        f:Fill(id, items)
    end,
    wowhead = function(id)
        if known(id) then return UI.WowheadURL("spell", id) end
        return nil
    end,
})
