local ADDON, ns = ...

-- The Settings page: everything that can be switched off or adjusted, on tabs. Every change takes effect
-- at once and is shown on the button that made it; nothing is printed to chat. The oldest settings have
-- slash commands too (/fc help lists them). The values are in Core/Options.lua.
local UI = ns.UI

local PITCH = 31            -- from one line to the next
local NAME = 190            -- where the buttons of a line with a name begin
local SLIDER = 110          -- how long a slider is
local SURE = 5              -- seconds in which a second click means yes

local function redraw() UI.Refresh() end
local function looks() ns.Widgets.Restyle() end
local function town() UI.TownCard.Refresh() end
local function pins() UI.NodePins.Refresh() end
local function mouse() UI.CursorFx.Refresh() end
local function hud() UI.Hud.Refresh() end
local function castBar() UI.CastBar.Refresh() end
local function bars()
    UI.BarSkin.Refresh()
    castBar()                       -- its icon has the same shape
end
local function cards() UI.SideCards.Refresh() end

-- One line of a tab: a switch, with what it does beside it ...
local function switch(label, note, on, toggle) return { label = label, note = note, on = on, toggle = toggle } end
-- ... the same for one of ns.Options ...
local function option(key, label, note, after)
    return switch(label, note, function() return ns.Option(key) end, function()
        ns.Options.Set(key, not ns.Option(key))
        if after then after() end
    end)
end
-- ... and a name with a button for each value.
-- late: a slider takes effect when it is let go, for what would move under the mouse.
local function choice(key, name, after, note, late)
    return { name = name, note = note, slide = ns.Options.Range(key), late = late, values = ns.Options.Choices(key), get = function() return ns.Option(key) end,
        set = function(value)
            ns.Options.Set(key, value)
            if after then after() end
        end }
end

-- Some of many choices, in a row with a name.
local function some(key, name, first, last, note, after)
    local line, some = choice(key, name, after or mouse), {}
    for i = first, last do some[#some + 1] = line.values[i] end
    line.values, line.note = some, note
    return line
end
local function kinds(...) return some("cursorFx", ...) end
local themes = {}
for i, id in ipairs(ns.Themes.order) do themes[i] = { id, ns.Themes[id].name } end

local TABS = {
    { "look", "Look", {
        { heading = "Theme" },
        { values = themes, big = true, get = function() return ns.Theme.current end, set = function(id) ns.Widgets.SetTheme(id) end },
        { text = function() return ns.Themes[ns.Theme.current].note end },
        { heading = "Size" },
        { name = "The window", values = ns.Options.Choices("guideScale"), get = function() return UI.Scale() end,
            set = function(scale) UI.SetScale(scale) end, slide = { .7, 1.5, .05 }, late = true },
        choice("popScale", "Pop-ups and helper", function() UI.Rescale() end, nil, true),
        choice("guideScale", "Dungeon guide", function() UI.Rescale() end, nil, true),
        choice("townScale", "Town checklist", function() UI.Rescale() end, nil, true),
        { heading = "Drawing" },
        choice("ground", "Background", looks),
        choice("edges", "Rainbow edges", looks),
        choice("speed", "Their speed", looks),
        switch("Moving colours", "The running edges and rolling rainbows of Night Sky. Off leaves the colours still.",
            function() return ns.Widgets.Motion() end, function() ns.Widgets.SetMotion(not ns.Widgets.Motion()) end),
        switch("Painted artwork", "Adds illustrated icons and books. High Contrast always uses outlines.",
            function(db) return db.paintedArt ~= false end, function(db)
                db.paintedArt = db.paintedArt == false
                ns.Widgets.Repaint()
            end),
    } },
    { "text", "Text", {
        { heading = "Text" },
        choice("textSize", "Size", looks),
        choice("font", "Letters", looks),
        option("brightText", "Brighter small text", "Notes and hints in nearly the colour of the main text.", looks),
        { heading = "How it looks" },
        { sample = "strong", size = "heading", text = function() return "Copper Bar: 12 in your bags" end },
        { sample = "body", size = "body", text = function() return "Smelt it at any forge, or buy it at the auction house for less than 2 silver." end },
        { sample = "body", size = "small", dim = true, text = function() return "Seen today, 5% cheaper than usual" end },
        { heading = "Good to know" },
        { text = function() return "To make everything larger, letters and pictures alike, use the sizes on the Look tab." end },
        { text = function() return "With large letters a long line can end in dots: drag the corner of the window to give it more room." end },
    } },
    { "features", "Features", {
        switch("Profession helper", "The panel beside your profession window.",
            function(db) return db.helper ~= false end, function(db)
                db.helper = not db.helper
                if UI.Helper then UI.Helper.Refresh() end
            end),
        switch("Dungeon guide", "The map and the next step, shown inside a dungeon.",
            function(db) return db.dungeonGuide ~= false end, function(db)
                db.dungeonGuide = db.dungeonGuide == false
                if UI.DungeonGuide then UI.DungeonGuide.Check() end
            end),
        switch("Town checklist", "What to do before you leave a town. The Town tab says what is on it.",
            function() return UI.TownCard.On() end, function() UI.TownCard.Toggle() end),
        switch("Learn from my play", "Your quest times and drops, for all your characters. Stays on this PC.",
            function(db) return not db.learnOff end, function(db) db.learnOff = not db.learnOff end),
        switch("Quest hints", "A word in chat when a quest giver offers one to skip, or one not to miss.",
            function(db) return not db.questHintOff end, function(db) db.questHintOff = not db.questHintOff end),
        switch("Quest guide", "Pins the next stop of the leveling route by itself. For this character.",
            function() return ns.State.Mine("questGuide").on and true or false end, function()
                local mine = ns.State.Mine("questGuide")
                mine.on = not mine.on or nil
                UI.Leveling.Guide(true)
            end),
        switch("Farms of the day", "The best farms for you, in chat, once a day. Needs TradeSkillMaster with its app.",
            function(db) return not db.tipOff end, function(db) db.tipOff = not db.tipOff end),
        option("strip", "Bottom line", "Your place, level and professions along the bottom of the window."),
        option("newsLine", "Update message", "One line in chat when a new version runs for the first time."),
        switch("Minimap button", "The book on the edge of the minimap. Without it, type /fc.",
            function(db) return not db.minimapHidden end, function(db)
                if UI.ToggleMinimapButton then UI.ToggleMinimapButton() else db.minimapHidden = not db.minimapHidden end
            end),
    } },
    { "items", "Items", {
        option("itemCard", "Item cards", "What an item is for and where it comes from, when you point at it."),
        option("cardAdvice", "Advice on the card", "What to do with an item you have: wear, keep, send or sell it."),
        option("tipAdvice", "Advice on every tooltip", "The same line wherever you point at an item: bags, loot, vendors, chat."),
        option("gameTip", "The game's tooltip", "The item's own stats, under the card."),
        option("dustAdvice", "Disenchanting in the advice", "For an enchanter: when dust and essence bring more than selling."),
        option("paid", "What you paid", "Remembers your auction house purchases, for the advice and recipe costs."),
        option("wowhead", "Wowhead links", "The button at the top of a page, and a right-click on any name.", function() UI.ShowHint() end),
        switch("Copy Wowhead addresses straight to the clipboard", "Turn it off again if nothing gets copied.",
            function(db) return db.copyDirect == true end, function(db) db.copyDirect = not db.copyDirect end),
    } },
    { "town", "Town", {
        { heading = "On the town checklist" },
        option("town_handin", "Quests to hand in", "Everything finished that somebody here waits for. The map shows these too.", town),
        option("town_take", "Quests to take", "New ones that are worth your time.", town),
        option("town_train", "Trainers", "New recipes and the next rank of your professions.", town),
        option("town_recipe", "Recipes for sale", "Patterns and plans a vendor here has that you do not know yet.", town),
        option("town_batch", "Pinned batch", "What it lacks and the bank or a vendor here has.", town),
        option("town_tool", "Missing tools", "A mining pick, skinning knife, hammer, spanner or pole you lack.", town),
        option("town_repair", "Repairs", "When a piece of your gear is worn.", town),
        option("town_sell", "Full bags", "When hardly any place is left.", town),
        { heading = "How much" },
        choice("townRows", "Lines at most", town),
        choice("townWorn", "Repair below", town, "Of the most worn piece"),
        choice("townFree", "Bags are full at", town, "Free places or fewer"),
    } },
    { "nodes", "Herbs & veins", {
        { heading = "Where they show" },
        option("nodesMap", "On the world map", "A small picture at every place.", pins),
        option("nodesMini", "On the minimap", "The ones around you.", pins),
        choice("nodeSize", "Size", pins),
        { heading = "Which ones" },
        choice("nodesFor", "Show", pins),
        option("nodesEasy", "Only what my skill allows", "Leaves out what you cannot gather yet.", pins),
        option("nodesKnown", "Places on record", "Off: only where you gathered yourself.", pins),
        option("nodesLearn", "Remember where I gather", "Adds your own finds, for all your characters."),
        { buttons = { { "Forget my own finds", function()
            ns.Nodes.Forget()
            pins()
        end, sure = true } } },
        { text = function() return "/fc nodes takes them off both maps, and puts them back." end },
    } },
    { "bars", "Bars", {
        { heading = "Action bars" },
        option("barLook", "Shaped buttons", "Off: /reload brings the game's own back.", bars),
        choice("barShape", "Shape", bars),
        choice("barEdge", "Edge", bars),
        choice("barColour", "Its colour", bars),
        choice("barGlow", "Its brightness", bars),
        option("barShine", "Shine", "A soft light on the upper half.", bars),
        option("barSmall", "Stance and pet buttons too", "Off: they keep their look after a /reload.", bars),
        choice("xpLook", "Experience bar", function() UI.XpBar.Refresh() end),
        choice("xpGlow", "Its brightness", function() UI.XpBar.Refresh() end),
    } },
    { "sell", "Selling", {
        { heading = "At a vendor" },
        option("sellGrey", "Sell grey junk", "By itself, when you open a vendor. Hold Shift to skip it once."),
        option("sellList", "Sell what I always sell", "Your own list: /fc sell and a name, or the page of an item."),
        option("sellCard", "Offer the rest", "A card with what else could go. Nothing leaves without a click.", cards),
        option("autoRepair", "Repair", "Everything, with your own money."),
        option("sellLog", "Say what was sold", "One line in chat."),
    } },
    { "hud", "Menu & bags", {
        { heading = "Colours of the game's own frames" },
        some("hudMenu", "Menu buttons", 1, 5, nil, hud),
        some("hudMenu", "", 6, 10, nil, hud),
        some("hudBags", "Bags", 1, 5, nil, hud),
        some("hudBags", "", 6, 10, nil, hud),
        some("hudTrim", "Metal of the bars", 1, 5, nil, hud),
        some("hudTrim", "", 6, 10, nil, hud),
        choice("hudDeep", "Intensity", hud),
        choice("hudLift", "Brightness", hud),
        option("barBags", "Bags like my action buttons", "In the same shape. Off: /reload brings the game's own back.", bars),
    } },
    { "map", "Minimap", {
        { heading = "The ring round it" },
        some("hudMap", "Colour", 1, 5, nil, hud),
        some("hudMap", "", 6, 10, nil, hud),
        choice("hudRing", "Brightness", hud),
        { heading = "The map" },
        choice("mapShape", "Shape", hud),
        option("mapButtons", "Addon buttons round it", "Their rings take the colour of the metal, see Menu & bags. Off: after a /reload.", hud),
    } },
    { "chat", "Chat", {
        { heading = "The chat box" },
        some("chatColour", "Edge and buttons", 1, 5, nil, hud),
        some("chatColour", "", 6, 10, nil, hud),
        choice("chatGround", "Dark behind it", hud),
        choice("chatEdge", "Edge", hud),
        option("chatType", "The line you type in", "The same dark ground and edge.", hud),
        option("chatTabs", "Tabs", "Without their frames, and a line under the one you read.", hud),
        { text = function() return "Text size and window colours: right-click a chat tab, as always." end },
    } },
    { "cast", "Cast bar", {
        option("castBar", "Nebula cast bar", "In place of the game's own, which comes back when this is off.", castBar),
        { buttons = { { "Show it, to move it", function() UI.CastBar.Test() end } } },
        { heading = "Looks" },
        choice("castShape", "Shape", castBar),
        choice("castColour", "Colours", castBar),
        choice("castWidth", "Width", castBar),
        choice("castHeight", "Height", castBar),
        option("castStars", "Shooting stars", "They chase the comet and cross the bar. Off: only the comet.", castBar),
        { heading = "On it" },
        option("castIcon", "Icon of the spell", "In the shape and edge of your action buttons.", castBar),
        option("castName", "Name of the spell", "On the left.", castBar),
        option("castTime", "Seconds left", "On the right.", castBar),
        { text = function() return "How fast it all moves, or that it stands still: the Look tab. /fc cast shows it as well." end },
    } },
    { "mouse", "Mouse", {
        { heading = "A ribbon behind the mouse" },
        kinds("On or off", 1, 2, "Surprise me: another one each time you log in."),
        kinds("Sky", 3, 6),
        kinds("Glitter", 7, 9),
        kinds("Soft", 10, 11),
        kinds("Magic", 12, 16),
        kinds("Cute", 17, 20),
        { heading = "How much of it" },
        choice("cursorSize", "Width", mouse),
        choice("cursorLong", "Length", mouse),
        choice("cursorSoft", "Colours", mouse),
        choice("cursorMuch", "Stars and such", mouse),
        option("cursorCalm", "Not in a fight", "The ribbon and the light both wait until it is over.", mouse),
        option("cursorClick", "Burst on a click", "A few fly out.", mouse),
    } },
    { "light", "Mouse light", {
        { heading = "A light under the mouse" },
        some("cursorLight", "Shape", 1, 5),
        some("cursorLight", "", 6, 9),
        some("cursorTint", "Colour", 1, 5),
        some("cursorTint", "", 6, 10),
        choice("cursorLightSize", "Size", mouse),
        choice("cursorLightSoft", "Strength", mouse),
        choice("cursorWhen", "When", mouse, "It comes and goes softly."),
        option("cursorTurn", "Turns slowly", "The star, the rings, the rune circle and the flower.", mouse),
        option("cursorCalm", "Not in a fight", "The same switch as for the ribbon.", mouse),
    } },
    { "helpers", "Helpers", {
        { heading = "Fishing" },
        option("fishBar", "Fishing bar", "Comes when you take a fishing pole in hand.", function() UI.FishBar.Refresh() end),
        option("fishLure", "Lures", "The button puts on the best lure you have before it casts.", function() UI.FishBar.Refresh() end),
        option("fishLoud", "Louder splash", "Music and wind are off while your line is out, then come back."),
        { heading = "Cards and notices" },
        option("cooldownAlert", "Cooldowns", "A notice when a transmute or the like is ready again."),
        option("mailCard", "At the mailbox", "What your other characters could use from your bags.", cards),
        option("bankCard", "At the bank", "Materials there for your pinned batch and your guides.", cards),
        option("trainerCard", "At a trainer", "Which recipes your guide needs now.", cards),
        option("goalCard", "Collecting", "The card with what you collect and how far you are.", cards),
        option("trackHint", "Tracking is off", "A notice when Find Herbs or Find Minerals is not on."),
        { buttons = {
            { "Forget the fishing log", function() ns.Fishing.Forget() end, sure = true },
            { "Forget what I paid", function() ns.Paid.Forget() end, sure = true },
        } },
    } },
    { "menu", "Menu", {
        { heading = "Open on" },
        choice("startPage"),
        { heading = "In the menu" },
        option("menu_home", "Suggested", "What to do next, for where you are.", function() UI.LayoutMenu() end),
        option("menu_leveling", "Leveling", "The best quests, and which to skip.", function() UI.LayoutMenu() end),
        option("menu_crafting", "Crafting", "Your recipes and what they need.", function() UI.LayoutMenu() end),
        option("menu_professions", "Professions", "The way from 1 to the top.", function() UI.LayoutMenu() end),
        option("menu_dungeons", "Dungeons", "Maps, bosses and loot.", function() UI.LayoutMenu() end),
        option("menu_farms", "Farms & gold", "Where to farm and what sells.", function() UI.LayoutMenu() end),
        option("menu_tracker", "Tracker", "Cooldowns, characters, collecting, herbs and fish.", function() UI.LayoutMenu() end),
        option("menu_favourites", "Favourites", "The pages you marked.", function() UI.LayoutMenu() end),
        option("menu_recent", "Recent", "The pages you had open.", function() UI.LayoutMenu() end),
        { text = function() return "A page that is off is only gone from the menu: search and /fc still find it." end },
    } },
    { "behaviour", "Behaviour", {
        option("escape", "Escape closes the window", "Off: only Close, /fc and the minimap button do.", function() UI.UseEscape() end),
        option("locked", "Lock everything in place", "Nothing can be dragged or resized by accident."),
        option("fightHide", "Out of the way in a fight", "The window, the helper and the town checklist go, and come back after it."),
        option("mapFront", "Map in front", "Show on map puts the Compendium behind the map until you close it."),
        option("helperOpen", "Open the helper at once", "The whole panel beside a profession window, not the small square."),
        switch("Farms for my level", "The farm list leaves out what is too hard for you.",
            function(db) return not db.levelOff end, function(db) db.levelOff = not db.levelOff or nil end),
        switch("Large dungeon map", "On Suggested, inside a dungeon: the map gets the room of the other cards.",
            function(db) return db.bigMap ~= false end, function(db) db.bigMap = db.bigMap == false end),
        { heading = "Reset" },
        { buttons = {
            { "Reset window position and size", function() UI.ResetPosition() end },
            { "Reset helper position", function()
                ns.DB().helperPos = nil
                if UI.Helper then UI.Helper.Refresh() end
            end },
            { "Reset the other panels", function()
                for _, key in ipairs({ "guidePos", "townPos", "mailPos", "bankPos", "trainerPos", "goalPos", "toastPos", "fishPos", "sellPos", "castPos" }) do ns.DB()[key] = nil end
                cards()
                UI.FishBar.Refresh()
                castBar()
                UI.DungeonGuide.Refresh()
                town()
            end },
        } },
        { buttons = {
            { "All settings as they came", function()
                ns.Options.Reset()
                UI.SetScale(1)
                UI.ApplyOptions()
            end, sure = true },
            { "Forget what was learned from my play", function() ns.Learn.Forget() end, sure = true },
        } },
        { text = function() return "Type /fc help in chat for the slash commands. Shift-click an item to link it in chat." end },
    } },
}

-- The other addons: which of them the Compendium asks, and which do the same job as a part of it.
local ASKED = {
    { "from_tsm", "TradeSkillMaster", "TradeSkillMaster", "fresh auction prices and how well things sell" },
    { "from_auctionator", "Auctionator", "Auctionator", "prices from your own auction scans" },
    { "from_bis", "Leveling BiS", "ForeverLevelingBiS", "how much better a piece of gear is for you" },
    { "from_pawn", "Pawn", "Pawn", "a second opinion on gear" },
    { "from_syndicator", "Syndicator", "Syndicator", "what your other characters have" },
    { "from_tomtom", "TomTom", "TomTom", "the arrow to a pinned place" },
}
local SAME_JOB = {
    { "Exquisite", "Exquisite: also restyles action bars and the cast bar. Use one of them: here, or in its own settings." },
    { "NightVend", "NightVend: also sells and keeps items. Use one of them: Selling, or its own settings." },
    { "Mastercraft", "Mastercraft: the Compendium now does its job too. You can turn it off in the game's AddOns list." },
    { "ProfessionShoppingList", "Profession Shopping List: also tracks materials for recipes, as a pinned batch does." },
    { "ForeverDungeonRoutes", "Forever Dungeon Routes: also shows a dungeon map. Keep one: Features > Dungeon guide, or its own settings." },
}
local function addonLines()
    local lines = { { heading = "Asked by the Compendium" } }
    for _, a in ipairs(ASKED) do
        local there = ns.Game.AddonLoaded(a[3])
        lines[#lines + 1] = option(a[1], a[2], there and "Running. Gives " .. a[4] .. "." or "Not running. Would give " .. a[4] .. ".",
            function() ns.ProfessionView.NewPrices() end)
    end
    lines[#lines + 1] = { text = function() return "They are only asked, never changed. Off means the Compendium does without that answer." end }
    local found
    for _, a in ipairs(SAME_JOB) do
        if ns.Game.AddonLoaded(a[1]) then
            if not found then lines[#lines + 1] = { heading = "Two addons for one job" } end
            found = true
            lines[#lines + 1] = { text = function() return a[2] end }
        end
    end
    return lines
end
table.insert(TABS, 5, { "addons", "Addons", addonLines })

-- A button that has to be clicked twice.
local function sureButton(f, label, act)
    local b
    b = ns.Widgets.Button(f, label, function()
        if b.asked and GetTime() - b.asked < SURE then
            b.asked = nil
            b:SetLabel(label)
            act()
            redraw()
            return
        end
        b.asked = GetTime()
        b:SetLabel("Click again to do it")
    end)
    b.idle = label
    return b
end

local function chain(buttons, f, x, y)
    for i, b in ipairs(buttons) do
        if i == 1 then b:SetPoint("TOPLEFT", f, "TOPLEFT", x, y)
        else b:SetPoint("LEFT", buttons[i - 1], "RIGHT", ns.Theme.space.xs, 0) end
    end
end

-- What a line does, after its last button; how wide it may be is known when the line is filled.
local function beside(tab, made, button)
    made.note, made.last = ns.Widgets.Text(tab, made.line.note, true), button
    made.note:SetWordWrap(false)
    made.note:SetPoint("LEFT", button, "RIGHT", ns.Theme.space.m, 0)
end

local function buildTab(f, lines)
    local W, S = ns.Widgets, ns.Theme.space
    local tab = CreateFrame("Frame", nil, f)
    tab:SetPoint("TOPLEFT", f.tabs[1], "BOTTOMLEFT", 0, -S.m)
    tab:SetPoint("BOTTOMRIGHT", f, "BOTTOMRIGHT", 0, 20)
    tab.lines = {}
    local y = 0
    for i, line in ipairs(lines) do
        local made = { line = line }
        if line.heading then
            if i > 1 then y = y - 5 end
            W.Heading(tab, line.heading):SetPoint("TOPLEFT", tab, "TOPLEFT", 0, y - 1)
            y = y - 27
        elseif line.text then
            made.text = line.sample and W.Label(tab, "", line.sample, line.size, line.dim and "textDim" or "text") or W.Text(tab, "", true)
            made.text:SetWordWrap(false)
            made.text:SetPoint("TOPLEFT", tab, "TOPLEFT", 0, y - 2)
            made.text:SetPoint("TOPRIGHT", tab, "TOPRIGHT", 0, y - 2)
            y = y - 24
        elseif line.buttons then
            made.buttons = {}
            for n, b in ipairs(line.buttons) do
                made.buttons[n] = b.sure and sureButton(tab, b[1], b[2]) or W.Button(tab, b[1], function() b[2]() redraw() end)
            end
            chain(made.buttons, tab, 0, y)
            y = y - PITCH
        elseif line.values then
            if line.name then
                local name = W.Text(tab, line.name)
                name:SetPoint("TOPLEFT", tab, "TOPLEFT", 0, y - 4)
            end
            made.values = {}
            for n, value in ipairs(line.values) do
                local b = W[line.big and "Button" or "Chip"](tab, value[2], function()
                    line.set(value[1])
                    redraw()
                end)
                b.value = value[1]
                made.values[n] = b
            end
            chain(made.values, tab, line.name and NAME or 0, y)
            local last = made.values[#made.values]
            if line.slide then
                local range = line.slide
                made.slider = W.Slider(tab, SLIDER, range[1], range[2], range[3], function(value, done)
                    if line.late and not done then return end
                    line.set(value)
                    redraw()
                end)
                made.slider:SetPoint("LEFT", last, "RIGHT", S.m, 0)
                last = made.slider.words
            end
            if line.note then beside(tab, made, last) end
            y = y - PITCH
        else
            made.switch = W.Chip(tab, line.label, function()
                line.toggle(ns.DB())
                redraw()
            end)
            made.switch:SetPoint("TOPLEFT", tab, "TOPLEFT", 0, y)
            beside(tab, made, made.switch)
            y = y - PITCH
        end
        tab.lines[i] = made
    end
    tab.high = -y
    return tab
end

local function same(a, b)
    if type(a) == "number" and type(b) == "number" then return math.abs(a - b) < .005 end
    return a == b
end

local function fill(tab)
    local db = ns.DB()
    for _, made in ipairs(tab.lines) do
        local line = made.line
        if made.text then made.text:SetText(line.text()) end
        for _, b in ipairs(made.values or {}) do b:MarkSelected(same(b.value, line.get())) end
        if made.slider then made.slider:SetValue(line.get()) end
        for _, b in ipairs(made.buttons or {}) do
            if b.asked and GetTime() - b.asked >= SURE then
                b.asked = nil
                b:SetLabel(b.idle)
            end
        end
        if made.switch then
            local on = line.on(db) and true or false
            made.switch:SetLabel(line.label .. (on and ": on" or ": off"))
            made.switch:MarkSelected(on)
        end
        if made.note then
            made.note:SetWidth(math.max(40, (tab:GetRight() or 0) - (made.last:GetRight() or 0) - ns.Theme.space.m))
        end
    end
end

UI.RegisterPage("settings", {
    title = function() return "Settings" end,
    favourite = false,
    recent = false,
    build = function(parent)
        local W = ns.Widgets
        local f = CreateFrame("Frame", nil, parent)
        f.tabs, f.pages, f.open = {}, {}, "look"
        for i, def in ipairs(TABS) do
            local b = W.Tab(f, def[2], function()
                f.open = def[1]
                redraw()
            end)
            b.tab = def[1]
            if i == 1 then b:SetPoint("TOPLEFT", f, "TOPLEFT", 0, 0)
            else b:SetPoint("LEFT", f.tabs[i - 1], "RIGHT", ns.Theme.space.xs, 0) end
            f.tabs[i] = b
        end
        -- the addon's version, where the data comes from and which game build it was made for
        f.source = W.Text(f, "", true)
        f.source:SetPoint("BOTTOMLEFT", f, "BOTTOMLEFT", 0, 0)
        f.source:SetPoint("BOTTOMRIGHT", f, "BOTTOMRIGHT", 0, 0)
        f.source:SetWordWrap(true)
        return f
    end,
    show = function(f)
        f.source:SetText("Forever Compendium " .. ns.VERSION .. ". " .. ns.Recipes.Footer())
        for i, def in ipairs(TABS) do
            local open = f.open == def[1]
            f.tabs[i]:MarkSelected(open)
            if open and not f.pages[i] then f.pages[i] = buildTab(f, type(def[3]) == "function" and def[3]() or def[3]) end
            if f.pages[i] then
                f.pages[i]:SetShown(open)
                if open then fill(f.pages[i]) end
            end
        end
    end,
})
