local ADDON, ns = ...

-- The zone page: levels and continent, directions from where you stand,
-- what can be gathered here and the people and creatures here. Every name is
-- a link. A section with nothing in it is left out. No Wowhead address.
local UI = ns.UI

local NOT_RECORDED = "Nothing recorded for this zone yet."

local function gatherRows(list)
    local rows = {}
    for i = 1, #list do
        rows[i] = { kind = "item", item = list[i].item, note = tostring(list[i].n) .. " nodes" }
    end
    return rows
end

local function npcRows(list)
    local rows = {}
    for i = 1, #list do
        local n = list[i]
        rows[i] = { kind = "links", parts = { { text = n.name, page = "npc", id = n.npc } }, note = n.note or n.role }
    end
    return rows
end

UI.RegisterPage("zone", {
    title = function(id)
        local data = ns.Data
        local rec = data and data.maps and id ~= nil and data.maps[id]
        return rec and rec.name or ("Map " .. tostring(id))
    end,
    build = function(parent)
        local S, L = ns.Theme.space, ns.Theme.layout
        local f = ns.List.Page(parent)
        f.mapButton = ns.Widgets.MapButton(f.header)
        f.mapButton:SetPoint("TOPRIGHT", f.header, "TOPRIGHT", -S.s, -L.cardPad)
        -- the header lines end where the button begins, so it never covers them
        for i, fs in ipairs(f.lines) do
            fs:ClearAllPoints()
            fs:SetPoint("TOPLEFT", f.header, "TOPLEFT", S.s, -L.cardPad - (i - 1) * L.line)
            fs:SetPoint("RIGHT", f.mapButton, "LEFT", -S.s, 0)
        end
        -- levels and continent, with the continent as a link
        f.lines[1]:Hide()
        f.subLine = ns.Widgets.LinkText(f.header, nil)
        f.subLine:SetPoint("TOPLEFT", f.header, "TOPLEFT", S.s, -L.cardPad)
        f.subLine:SetPoint("RIGHT", f.mapButton, "LEFT", -S.s, 0)
        return f
    end,
    show = function(f, id)
        local view = ns.EntityView.Zone(id, ns.State.Get())
        if not view then
            f.mapButton:SetPlace(nil, nil, nil, nil)
            f:Fill(id, nil, NOT_RECORDED)
            return
        end
        f.subLine:SetParts(view.subParts)
        f.lines[2]:SetText(view.directions)
        f.mapButton:SetPlace(id, view.center.x, view.center.y, view.title)
        local items = {}
        ns.List.Section(items, "GATHERING HERE", gatherRows(view.gather))
        ns.List.Section(items, "PEOPLE AND CREATURES", npcRows(view.npcs))
        f:Fill(id, items)
    end,
})
