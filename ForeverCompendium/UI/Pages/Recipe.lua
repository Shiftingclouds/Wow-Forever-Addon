local ADDON, ns = ...

-- The recipe page. A summary card: what it makes, a tag saying how many
-- materials are missing, the skill ruler, and the Pin button. Then cards for
-- each material (a have/need tag, where to get it), how you learn it, and what
-- uses the product. Every item, recipe, creature and zone name is a link.
local UI = ns.UI

local DOT = " \194\183 "
local NOT_RECORDED = "Nothing recorded for this recipe yet."
local ALL_THERE = "You have every material"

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

local function costRows(view)
    local text = "Cost of materials: " .. (view.cost or "not recorded yet")
    if view.costNote then text = text .. DOT .. view.costNote end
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
    local db = ns.DB()
    if db.pinnedRecipe == f.recipeID then db.pinnedRecipe = nil else db.pinnedRecipe = f.recipeID end
    ns.State.Refresh()
    f.pinButton:SetLabel(db.pinnedRecipe == f.recipeID and "Unpin" or "Pin")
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
        f.pinButton = W.RedButton(f.header, "Pin", function() pin(f) end)
        f.pinButton:SetPoint("TOPRIGHT", f.header, "TOPRIGHT", -S.s, -L.cardPad)
        -- bottom line: the missing tag and the profession on the left, the ruler on the right
        f.ruler = W.SkillRuler(f.header)
        f.ruler:SetPoint("BOTTOMRIGHT", f.header, "BOTTOMRIGHT", -S.s, L.cardPad)
        f.badge = W.Tag(f.header)
        f.badge:SetPoint("BOTTOMLEFT", f.header, "BOTTOMLEFT", S.s, L.cardPad)
        f.lines[2]:Hide()   -- the sub line is drawn with links instead
        f.subLine = W.LinkText(f.header, nil)
        f.subLine:SetPoint("LEFT", f.badge, "RIGHT", S.s, 0)
        f.subLine:SetPoint("RIGHT", f.ruler, "LEFT", -S.s, 0)
        return f
    end,
    show = function(f, id)
        local view = ns.RecipeView.Build(id, ns.State.Get())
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
        f.pinButton:SetLabel(ns.State.Get().pinned == id and "Unpin" or "Pin")
        local items = {}
        ns.List.Section(items, "YOU NEED", materialRows(view.mats))
        -- a trainer teaches it: the nearest one's place on the Show on map button
        local t = view.learnTrainer
        ns.List.Section(items, "HOW YOU LEARN IT", { { kind = "links", parts = view.learnParts,
            map = t and t.map, x = t and t.x, y = t and t.y,
            label = t and ns.Links.To("npc", t.npc).text } })
        ns.List.Section(items, "USED IN", usedInRows(view.usedIn))
        items[#items + 1] = costRows(view)[1]
        f:Fill(id, items)
    end,
    wowhead = function(id)
        if known(id) then return UI.WowheadURL("spell", id) end
        return nil
    end,
})
