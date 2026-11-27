local ADDON, ns = ...

-- The profession page (the character's skill, the next steps with a shopping
-- list, the whole path, trainers, and for gathering professions the nodes and
-- where they are) and the index of all professions. Every name is a link.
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

local function stepRows(items, view, steps)
    local shown = false
    for i = 1, #steps do
        local step = steps[i]
        items[#items + 1] = { kind = "links", parts = step.parts }
        if step.subParts then
            -- "Learn it first: ..." names the trainer and zone as links
            items[#items + 1] = { kind = "links", parts = step.subParts }
        elseif step.sub then
            items[#items + 1] = { kind = "text", text = step.sub }
        end
        if step.kind == "craft" and not shown and #view.shopping > 0 then
            shown = true
            items[#items + 1] = { kind = "heading", text = "SHOPPING LIST" }
            for _, row in ipairs(view.shopping) do
                items[#items + 1] = { kind = "item", item = row.item,
                    note = "have " .. row.have .. " / need " .. row.need }
            end
        end
    end
    if #steps == 0 then items[#items + 1] = { kind = "text", text = NO_STEPS } end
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
        rows[i] = { kind = "links", parts = parts }
    end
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
        rows[i] = { kind = "links", parts = parts, map = t.map, x = t.x, y = t.y, label = t.name }
    end
    if #rows == 0 then rows[1] = { kind = "text", text = NO_TRAINERS } end
    return rows
end

-- The page ------------------------------------------------------------------------------------

-- Buttons sit left to right under the header lines; hidden ones leave no gap.
local function placeButtons(f, buttons)
    local S, L = ns.Theme.space, ns.Theme.layout
    local x = S.s
    for _, b in ipairs(buttons) do
        b:ClearAllPoints()
        b:SetPoint("TOPLEFT", f.header, "TOPLEFT", x, -(3 * L.line + S.xs))
        x = x + b:GetWidth() + S.xs
    end
end

local function render(f, skillLine)
    local view = ns.ProfessionView.Build(skillLine, ns.State.Get())
    if not view then
        f:Fill(skillLine, nil, NOT_RECORDED)
        return
    end
    local gather = view.kind == "gather"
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
    placeButtons(f, canFull and { f.fullButton, f.allButton, f.trainersButton }
        or { f.allButton, f.trainersButton })

    local items = {}
    if canFull then
        items[#items + 1] = { kind = "heading", text = f.full and "FULL PATH TO 300" or "NEXT STEPS" }
        stepRows(items, view, f.full and view.allSteps or view.steps)
    elseif view.learned and view.gatherNote then
        items[#items + 1] = { kind = "text", text = view.gatherNote }
    elseif view.learned then
        ns.List.Section(items, "NODES", gatherRows(view))
    end
    if f.trainers then ns.List.Section(items, "TRAINERS", trainerRows(view)) end
    f:Fill(skillLine, items)
end

UI.RegisterPage("profession", {
    title = function(id) return name(id) end,
    build = function(parent)
        local W, S, L = ns.Widgets, ns.Theme.space, ns.Theme.layout
        local f = ns.List.Page(parent)
        f.header:SetHeight(3 * L.line + L.button + S.s)
        f.lines[3] = W.Text(f.header, "", true)
        f.lines[3]:SetWordWrap(false)
        f:SetTextLeft(S.s)
        f.fullButton = W.Button(f.header, FULL_LABEL, function()
            f.full = not f.full
            render(f, f.skillLine)
        end)
        f.allButton = W.Button(f.header, "All recipes", function()
            ns.UI.Crafting.Choose(f.skillLine)
            ns.UI.Open("crafting")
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
        render(f, id)
    end,
})

-- The index of all professions ----------------------------------------------------------------

UI.RegisterPage("professions", {
    favourite = false,
    recent = false,
    title = function() return "Professions" end,
    build = function(parent)
        local f = CreateFrame("Frame", nil, parent)
        f.list = ns.List.Entries(f)
        f.list:SetAllPoints(f)
        return f
    end,
    show = function(f)
        local items = {}
        for _, row in ipairs(ns.ProfessionView.Index(ns.State.Get())) do
            items[#items + 1] = { kind = "links",
                parts = { { text = row.name, page = "profession", id = row.skillLine } },
                note = row.skill and (row.skill .. " / " .. row.max) or nil }
        end
        f.list:SetItems(items)
    end,
})
