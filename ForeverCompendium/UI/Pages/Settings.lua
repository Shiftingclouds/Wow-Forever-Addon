local ADDON, ns = ...

-- The Settings page: the theme, the size of the window, the things that can
-- be turned off, and two resets. Every change takes effect at once and is
-- shown on the button that made it; nothing is printed to chat. The same
-- settings have slash commands (/fc help lists them).
local UI = ns.UI

local SIZES = { 0.9, 1, 1.1, 1.25 }

local function percent(scale)
    return tostring(math.floor(scale * 100 + 0.5)) .. "%"
end

-- label, a line saying what it is, whether it is on, and what a click does
local OPTIONS = {
    {
        label = "Painted artwork",
        note = "Adds illustrated icons and books. High Contrast always uses outlines.",
        on = function(db) return db.paintedArt ~= false end,
        toggle = function(db)
            db.paintedArt = db.paintedArt == false
            ns.Widgets.Repaint()
        end,
    },
    {
        label = "Moving colours",
        note = "The running edges and rolling rainbows of Night Sky. Off leaves the colours still.",
        on = function() return ns.Widgets.Motion() end,
        toggle = function() ns.Widgets.SetMotion(not ns.Widgets.Motion()) end,
    },
    {
        label = "Profession helper",
        note = "The panel beside your profession window.",
        on = function(db) return db.helper ~= false end,
        toggle = function(db)
            db.helper = not db.helper
            if UI.Helper then UI.Helper.Refresh() end
        end,
    },
    {
        label = "Dungeon guide",
        note = "The map and the next step, shown inside a dungeon.",
        on = function(db) return db.dungeonGuide ~= false end,
        toggle = function(db)
            db.dungeonGuide = db.dungeonGuide == false
            if UI.DungeonGuide then UI.DungeonGuide.Check() end
        end,
    },
    {
        label = "Farms of the day",
        note = "The best farms for you, in chat, once a day. Needs TradeSkillMaster and its desktop app.",
        on = function(db) return not db.tipOff end,
        toggle = function(db) db.tipOff = not db.tipOff end,
    },
    {
        label = "Quest hints",
        note = "A word in chat when a quest giver offers one to skip, or one you should not miss.",
        on = function(db) return not db.questHintOff end,
        toggle = function(db) db.questHintOff = not db.questHintOff end,
    },
    {
        label = "Minimap button",
        note = "The book on the edge of the minimap.",
        on = function(db) return not db.minimapHidden end,
        toggle = function(db)
            if UI.ToggleMinimapButton then
                UI.ToggleMinimapButton()
            else
                db.minimapHidden = not db.minimapHidden
            end
        end,
    },
    {
        label = "Copy Wowhead addresses straight to the clipboard",
        note = "Turn it off again if nothing gets copied.",
        on = function(db) return db.copyDirect == true end,
        toggle = function(db) db.copyDirect = not db.copyDirect end,
    },
}

-- A small heading over a group of settings.
local function section(f, text, anchor, gap)
    local W = ns.Widgets
    local fs = W.Heading(f, text)
    if anchor then
        fs:SetPoint("TOPLEFT", anchor, "BOTTOMLEFT", 0, -gap)
    else
        fs:SetPoint("TOPLEFT", f, "TOPLEFT", 0, 0)
    end
    return fs
end

-- Buttons left to right under a heading; returns the first, to hang the next row on.
local function row(buttons, under, gap)
    local S = ns.Theme.space
    for i, b in ipairs(buttons) do
        if i == 1 then
            b:SetPoint("TOPLEFT", under, "BOTTOMLEFT", 0, -gap)
        else
            b:SetPoint("LEFT", buttons[i - 1], "RIGHT", S.xs, 0)
        end
    end
    return buttons[1]
end

UI.RegisterPage("settings", {
    title = function() return "Settings" end,
    favourite = false,
    recent = false,
    build = function(parent)
        local W, S = ns.Widgets, ns.Theme.space
        local f = CreateFrame("Frame", nil, parent)

        -- theme
        local heading = section(f, "Theme")
        f.themes = {}
        for i, id in ipairs(ns.Themes.order) do
            local b = W.Button(f, ns.Themes[id].name, function()
                W.SetTheme(id)
                UI.Refresh()
            end)
            b.theme = id
            f.themes[i] = b
        end
        local last = row(f.themes, heading, S.s)
        f.themeNote = W.Text(f, "", true)
        f.themeNote:SetPoint("TOPLEFT", last, "BOTTOMLEFT", 0, -S.s)

        -- size
        heading = section(f, "Size", f.themeNote, S.l)
        f.sizes = {}
        for i, scale in ipairs(SIZES) do
            local b = W.Chip(f, percent(scale), function()
                UI.SetScale(scale)
                UI.Refresh()
            end)
            b.scale = scale
            f.sizes[i] = b
        end
        last = row(f.sizes, heading, S.s)
        local sizeNote = W.Text(f, "The Compendium, its pop-ups and the profession helper.", true)
        sizeNote:SetPoint("LEFT", f.sizes[#f.sizes], "RIGHT", S.m, 0)

        -- options: one to a line, with what each one is
        heading = section(f, "Options", last, S.l)
        f.options = {}
        local under, gap = heading, S.s
        for i, option in ipairs(OPTIONS) do
            local b = W.Chip(f, option.label, function()
                option.toggle(ns.DB())
                UI.Refresh()
            end)
            b.option = option
            b:SetPoint("TOPLEFT", under, "BOTTOMLEFT", 0, -gap)
            local note = W.Text(f, option.note, true)
            note:SetPoint("LEFT", b, "RIGHT", S.m, 0)
            f.options[i] = b
            under, gap = b, S.xs
        end

        -- resets
        heading = section(f, "Reset", under, S.l)
        f.resets = {
            W.Button(f, "Reset window position and size", function() UI.ResetPosition() end),
            W.Button(f, "Reset helper position", function()
                ns.DB().helperPos = nil
                if UI.Helper then UI.Helper.Refresh() end
            end),
        }
        last = row(f.resets, heading, S.s)

        local more = W.Text(f, "Type /fc help in chat for the slash commands. Shift-click an item to link it in chat.", true)
        more:SetPoint("TOPLEFT", last, "BOTTOMLEFT", 0, -S.l)
        -- the addon's version, where the data comes from and which game build it was made for
        f.source = W.Text(f, "", true)
        f.source:SetPoint("BOTTOMLEFT", f, "BOTTOMLEFT", 0, 0)
        f.source:SetPoint("BOTTOMRIGHT", f, "BOTTOMRIGHT", 0, 0)
        f.source:SetWordWrap(true)
        return f
    end,
    show = function(f)
        local db = ns.DB()
        f.source:SetText("Forever Compendium " .. ns.VERSION .. ". " .. ns.Recipes.Footer())
        for _, b in ipairs(f.themes) do b:MarkSelected(b.theme == ns.Theme.current) end
        f.themeNote:SetText(ns.Themes[ns.Theme.current].note)
        local scale = UI.Scale()
        for _, b in ipairs(f.sizes) do b:MarkSelected(math.abs(b.scale - scale) < 0.005) end
        for _, b in ipairs(f.options) do
            local on = b.option.on(db) and true or false
            b:SetLabel(b.option.label .. (on and ": on" or ": off"))
            b:MarkSelected(on)
        end
    end,
})
