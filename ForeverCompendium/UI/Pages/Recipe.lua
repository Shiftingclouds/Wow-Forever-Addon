local ADDON, ns = ...

-- The recipe page: what it makes, the four skill numbers, each material with
-- how many you have and where to get it, how you learn it, and what uses the
-- product. Every item, recipe, creature and zone name is a link.
local UI = ns.UI

local DOT = " \194\183 "
local NOT_RECORDED = "Nothing recorded for this recipe yet."
local COLOURS = { "orange", "yellow", "green", "grey" }

local function known(id)
    return ns.Recipes.Get(id) ~= nil
end

local function haveText(m)
    local text = m.bags .. "/" .. m.need
    if m.bank > 0 then text = text .. " (+" .. m.bank .. " in bank)" end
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

-- The four skill numbers, right-aligned on the second header line; the one
-- for the character's current colour is in brackets.
local function showColours(f, view)
    for i, name in ipairs(COLOURS) do
        local fs, n = f.colourTexts[i], view.colours[name]
        if n == nil then
            fs:SetText("")
        else
            fs:SetText(view.yourColour == name and ("[" .. n .. "]") or tostring(n))
        end
    end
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
        f.itemButton = W.ItemButton(f.header, nil)
        f.itemButton:SetPoint("TOPLEFT", f.header, "TOPLEFT", S.s, 0)
        f.pinButton = W.Button(f.header, "Pin", function() pin(f) end)
        f.pinButton:SetPoint("TOPRIGHT", f.header, "TOPRIGHT", -S.s, 0)
        f.colourTexts = {}
        for i = 1, #COLOURS do
            local fs = W.Text(f.header, "")
            fs:SetTextColor(W.Color(COLOURS[i]))
            fs:SetWidth(L.numberCell)
            fs:SetJustifyH("RIGHT")
            fs:SetPoint("TOPRIGHT", f.header, "TOPRIGHT", -S.s - (#COLOURS - i) * L.numberCell, -L.line)
            f.colourTexts[i] = fs
        end
        f.lines[2]:Hide()   -- the sub line is drawn with links instead
        f.subLine = W.LinkText(f.header, nil)
        f.subLine:SetPoint("TOPLEFT", f.header, "TOPLEFT", S.s, -L.line)
        f.subLine:SetPoint("RIGHT", f.colourTexts[1], "LEFT", -S.s, 0)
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
        showColours(f, view)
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
