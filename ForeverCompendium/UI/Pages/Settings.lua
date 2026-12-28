local ADDON, ns = ...

-- The Settings page: everything that can be switched off or adjusted, on tabs. Every change takes effect
-- at once and is shown on the button that made it; nothing is printed to chat. The oldest settings have
-- slash commands too (/fc help lists them). The values are in Core/Options.lua.
local UI = ns.UI

local ROW = 27              -- from one row of buttons to the next, in one line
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
    hud()                           -- and so may the bags and the buffs
end
local function xpBar() UI.XpBar.Refresh() end
local function units() UI.UnitLook.Refresh() UI.Hud.Refresh() end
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
        option("titleMove", "Moving title", "Nebula and falling stars in the letters at the top of the window.", looks),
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
        option("lagWatch", "Freeze watch", "Notes which addon was busy when the game stops for a moment. /fc lag shows it.", function() ns.Lag.Refresh() end),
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
        option("barLook", "Shaped buttons", "Off: the game's own buttons, as they always were.", bars),
        choice("barShape", "Shape", bars),
        choice("barEdge", "Edge", bars),
        choice("barColour", "Its colour", bars),
        choice("barGlow", "Its brightness", bars),
        option("barShine", "Shine", "A soft light on the upper half.", bars),
        option("barSmall", "Stance and pet buttons too", "Off: these stay the game's own.", bars),
    } },
    { "xp", "Experience bar", {
        { heading = "Its colours" },
        some("xpLook", "Colours", 1, 6, nil, xpBar),
        some("xpLook", "", 7, 11, nil, xpBar),
        choice("xpGlow", "Brightness", xpBar),
        choice("xpSpeed", "How fast they run", xpBar),
        { heading = "On it" },
        option("xpStar", "Star at the end", "Where your experience stands now. It breathes a little.", xpBar),
        choice("xpStarSize", "Its size", xpBar),
        option("xpDust", "Star dust", "Small stars that drift along the filled part.", xpBar),
        option("xpRest", "Rested part", "As far as your rested experience reaches, in the same colours, fainter.", xpBar),
        choice("xpText", "Words", xpBar, "The game's own numbers still show under the mouse."),
        choice("xpTextSize", "Their size", xpBar),
        choice("xpShade", "Dark behind them", xpBar),
    } },
    { "units", "Health & target", {
        { heading = "The frames" },
        some("unitColour", "Metal", 1, 5, nil, hud),
        some("unitColour", "", 6, 10, nil, hud),
        option("unitPlayer", "Your own", "Your frame at the top left, with its bars.", units),
        option("unitTarget", "Your target", "And the small one of whom it looks at.", units),
        option("unitOthers", "Pet, focus and bosses", "The other frames of the same kind.", units),
        { heading = "Health" },
        some("healthLook", "Colours", 1, 6, nil, units),
        some("healthLook", "", 7, 11, "Who it is: the class of a player, red to green for a creature.", units),
        choice("healthFx", "Effect", units),
        { heading = "Mana, rage and energy" },
        some("manaLook", "Colours", 1, 6, nil, units),
        some("manaLook", "", 7, 11, nil, units),
        choice("manaFx", "Effect", units),
        { heading = "Both bars" },
        choice("unitGlow", "Brightness", units),
        choice("unitSpeed", "How fast they run", units),
        option("unitStar", "Light at the end", "A small star where the bar ends now.", units),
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
        option("barBags", "Bags like my action buttons", "In the same shape. Off: the game's own.", bars),
    } },
    { "bagwin", "Bag window", {
        { heading = "The window of Baganator" },
        some("bagColour", "Edge", 1, 5, nil, hud),
        some("bagColour", "", 6, 10, nil, hud),
        choice("bagEdge", "Strength", hud),
        choice("bagGround", "Ground", hud),
        choice("bagSky", "Stars on it", hud),
        option("bagTabs", "Tabs too", "The tabs of the bank, in the same colours as the window.", hud),
        { text = function() return UI.FrameLook.HasBags() and "Bags, bank and guild bank. What is in them and how it is sorted stays Baganator's."
            or "Baganator is not there, so this has nothing to change." end },
    } },
    { "buffs", "Buffs", {
        { heading = "The icons of what helps you" },
        some("buffColour", "Edge", 1, 5, nil, hud),
        some("buffColour", "", 6, 10, nil, hud),
        choice("buffGlow", "Strength", hud),
        some("buffShape", "Shape", 1, 3, nil, hud),
        some("buffShape", "", 4, 6, nil, hud),
        { text = function() return "Debuffs keep the game's edge: its colour says what can take them off." end },
        { text = function() return "Size and place: the game's Edit Mode." end },
    } },
    { "buttons", "Buttons", {
        { heading = "The game's red and gold buttons" },
        some("btnColour", "Edge", 1, 5, nil, hud),
        some("btnColour", "", 6, 10, nil, hud),
        choice("btnEdge", "Strength", hud),
        choice("btnGround", "Ground", hud),
        option("btnWords", "Light words", "Off: they stay gold.", hud),
        option("btnCross", "The small ones too", "The red cross that closes a window, and those that make it larger or smaller.", hud),
        { text = function() return "In the game's windows and in those of addons that use the game's buttons." end },
    } },
    { "tips", "Tooltips", {
        { heading = "Tooltips" },
        some("tipColour", "Edge", 1, 5, nil, hud),
        some("tipColour", "", 6, 10, nil, hud),
        choice("tipEdge", "Strength", hud),
        choice("tipGround", "Ground", hud),
        { text = function() return "When another addon marks a tooltip with a colour, as Pawn does for an upgrade, that colour shows." end },
    } },
    { "quests", "Quest list", {
        { heading = "The quest list at the side" },
        some("trackColour", "Edge", 1, 5, nil, hud),
        some("trackColour", "", 6, 10, nil, hud),
        choice("trackEdge", "Strength", hud),
        choice("trackGround", "Dark behind it", hud),
        { text = function() return type(_G.Questie_BaseFrame) == "table" and "This is Questie's list. Its text, size and place are in Questie's own settings."
            or "Without Questie the headings of the game's own list take the colour." end },
    } },
    { "map", "Minimap", {
        { heading = "The ring round it" },
        some("hudMap", "Colour", 1, 5, nil, hud),
        some("hudMap", "", 6, 10, nil, hud),
        choice("hudRing", "Brightness", hud),
        { heading = "Beside it" },
        some("mapTrim", "Area name, calendar", 1, 5, nil, hud),
        some("mapTrim", "", 6, 10, nil, hud),
        some("mapIcons", "Rings of the icons", 1, 5, nil, hud),
        some("mapIcons", "", 6, 10, nil, hud),
        { heading = "The map" },
        choice("mapShape", "Shape", hud),
    } },
    { "chat", "Chat", {
        { heading = "The chat box" },
        some("chatColour", "Edge and buttons", 1, 5, nil, hud),
        some("chatColour", "", 6, 10, nil, hud),
        choice("chatGround", "Dark behind it", hud),
        choice("chatEdge", "Edge", hud),
        option("chatType", "The line you type in", "The same dark ground and edge.", hud),
        { heading = "Tabs" },
        option("chatTabs", "In our look", "A dark plate with the same edge, brightest on the one you read.", hud),
        choice("chatTabSeen", "How clear", hud, "While the mouse is elsewhere. The game lets them fade to almost nothing."),
        { heading = "Letters" },
        choice("chatFont", "Letters", hud, "What is said, the line you type in and the tabs."),
        option("chatOutline", "Dark line round them", "Easier to read when the ground behind the chat is light.", hud),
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
        { heading = "What follows the mouse" },
        kinds("On or off", 1, 2, "Surprise me: another one each time you log in."),
        kinds("Sky", 3, 6),
        kinds("Glitter", 7, 9),
        kinds("Soft", 10, 11),
        kinds("Magic", 12, 16),
        kinds("Cute", 17, 20),
        { heading = "How much of it" },
        choice("cursorSize", "Size", mouse),
        choice("cursorLong", "Length", mouse),
        choice("cursorSoft", "Brightness", mouse),
        choice("cursorMuch", "Stars, flakes, leaves", mouse),
        option("cursorCalm", "Not in a fight", "All of it waits until it is over.", mouse),
        option("cursorClick", "Burst on a click", "A few fly out.", mouse),
        choice("cursorWhen", "When", mouse, "It comes and goes softly."),
        { heading = "A light under the mouse" },
        some("cursorLight", "Shape", 1, 5),
        some("cursorLight", "", 6, 9),
        some("cursorTint", "Colour", 1, 5),
        some("cursorTint", "", 6, 10),
        choice("cursorLightSize", "Size", mouse),
        choice("cursorLightSoft", "Strength", mouse),
        option("cursorTurn", "Turns slowly", "The star, the rings, the rune circle and the flower.", mouse),
        { heading = "The symbol of Arcane" },
        option("cursorSign", "Arcane symbol", "A rune circle round the mouse, only with Arcane. The light above is something else.", mouse),
        choice("cursorSignSize", "Size", mouse),
        choice("cursorSignSoft", "Strength", mouse),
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
        choice("menuFold", "Only pictures", function() UI.LayoutMenu() end),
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

-- What a line does, after its last button or under it; how much room there is is known when it is laid out.
local function beside(tab, made)
    made.note = ns.Widgets.Text(tab, made.line.note, true)
    made.note:SetWordWrap(false)
end

local function buildTab(area, lines)
    local W = ns.Widgets
    local tab = CreateFrame("Frame", nil, area.body)
    tab:SetPoint("TOPLEFT", area.body, "TOPLEFT", 0, 0)
    tab:SetPoint("TOPRIGHT", area.body, "TOPRIGHT", 0, 0)
    tab.lines = {}
    for i, line in ipairs(lines) do
        local made = { line = line, row = {} }
        if line.heading then
            made.heading = W.Heading(tab, line.heading)
        elseif line.text then
            made.text = line.sample and W.Label(tab, "", line.sample, line.size, line.dim and "textDim" or "text") or W.Text(tab, "", true)
        elseif line.buttons then
            made.buttons = {}
            for n, b in ipairs(line.buttons) do
                made.buttons[n] = b.sure and sureButton(tab, b[1], b[2]) or W.Button(tab, b[1], function() b[2]() redraw() end)
                made.row[n] = made.buttons[n]
            end
        elseif line.values then
            if line.name then made.name = W.Text(tab, line.name) end
            made.values = {}
            for n, value in ipairs(line.values) do
                local b = W[line.big and "Button" or "Chip"](tab, value[2], function()
                    line.set(value[1])
                    redraw()
                end)
                b.value = value[1]
                made.values[n], made.row[n] = b, b
            end
            if line.slide then
                local range = line.slide
                made.slider = W.Slider(tab, SLIDER, range[1], range[2], range[3], function(value, done)
                    if line.late and not done then return end
                    line.set(value)
                    redraw()
                end)
                made.slider.takes = SLIDER + 46                 -- with the number behind it
                made.row[#made.row + 1] = made.slider
            end
            if line.note then beside(tab, made) end
        else
            made.switch = W.Chip(tab, line.label, function()
                line.toggle(ns.DB())
                redraw()
            end)
            made.row[1] = made.switch
            beside(tab, made)
        end
        tab.lines[i] = made
    end
    return tab
end

-- Every line at its place for a tab that wide. A row of buttons goes on in the next row, a name stands
-- over its buttons and a note under them where there is no room beside.
local function arrange(tab, wide)
    local S, Fit = ns.Theme.space, ns.Fit
    local y = 0
    local function put(text, x, top)
        text:ClearAllPoints()
        text:SetPoint("TOPLEFT", tab, "TOPLEFT", x, -top)
    end
    for i, made in ipairs(tab.lines) do
        if made.heading then
            if i > 1 then y = y + 5 end
            put(made.heading, 0, y + 1)
            y = y + math.max(27, made.heading:GetStringHeight() + 8)
        elseif made.text then
            put(made.text, 0, y + 2)
            local letters = math.ceil(made.text:GetStringHeight())      -- a sample may be larger than the rest
            y = y + math.max(Fit.Text(made.text, wide, math.max(16, letters + 2)), letters) + 8
        else
            local left = 0
            if made.name and wide >= Fit.NARROW then
                left = NAME
                put(made.name, 0, y + 4)
            elseif made.name then
                local said = made.line.name ~= ""
                made.name:SetShown(said)
                put(made.name, 0, y + 2)
                if said then y = y + 20 end
            end
            local high, last = Fit.Flow(tab, made.row, left, y, wide - left, S.xs, ROW)
            y = y + high - ROW
            if made.note then
                local x = left + last + S.m
                made.note:SetWidth(0)
                if x + ns.Widgets.TextWidth(made.note) <= wide then
                    Fit.Text(made.note, wide - x, 14, 1)
                    put(made.note, x, y + 4)
                else
                    y = y + ROW
                    put(made.note, left + S.xs, y - 2)
                    y = y + Fit.Text(made.note, wide - left - S.xs, 14) - ROW
                end
            end
            y = y + PITCH
        end
    end
    tab.high = y
    tab:SetHeight(math.max(1, y))
    return y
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
            f.tabs[i] = b
        end
        -- the addon's version, where the data comes from and which game build it was made for
        f.source = W.Text(f, "", true)
        f.source:SetPoint("BOTTOMLEFT", f, "BOTTOMLEFT", 0, 0)
        f.area = ns.Fit.Area(f)
        function f:Arrange()
            local tab, Fit = self.shown, ns.Fit
            if not tab then return end
            local wide = self:GetWidth()
            local top = Fit.Flow(self, self.tabs, 0, 0, wide, ns.Theme.space.xs, ROW) + ns.Theme.space.s
            self.area:Place(top, Fit.Text(self.source, wide, 14) + 6)
            if self.area:Fit(arrange(tab, wide)) then self.area:Fit(arrange(tab, self.area:Room(true))) end
        end
        ns.Fit.Live(f, f.Arrange)
        return f
    end,
    show = function(f)
        f.source:SetText("Forever Compendium " .. ns.VERSION .. ". " .. ns.Recipes.Footer())
        for i, def in ipairs(TABS) do
            local open = f.open == def[1]
            f.tabs[i]:MarkSelected(open)
            if open and not f.pages[i] then f.pages[i] = buildTab(f.area, type(def[3]) == "function" and def[3]() or def[3]) end
            if f.pages[i] then
                f.pages[i]:SetShown(open)
                if open then
                    fill(f.pages[i])
                    if f.shown ~= f.pages[i] then f.area:ToTop() end
                    f.shown = f.pages[i]
                end
            end
        end
        f:Arrange()
    end,
})
